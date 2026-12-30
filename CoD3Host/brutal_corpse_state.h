#pragma once

#include "brutal_capture.h"

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

// Per-corpse failure records, keyed by the full native handle (slot plus
// generation) and entity identity. A failed handle stays blocked for the rest
// of the mission, but a new generation or a different entity reusing the slot
// does not inherit the failure.
struct CorpseFailureRecord
{
    uint32_t handle{};
    uint32_t entity{};
    uint64_t epoch{};
    Region region{};
    std::string reason;
    std::string context;
    bool cleanupPending{};
};

class CorpseFailureTable
{
public:
    static bool SameIdentity(const CorpseFailureRecord& failure, uint32_t handle, uint32_t entity)
    {
        if (!handle || failure.handle != handle) return false;
        return !entity || !failure.entity || failure.entity == entity;
    }

    bool IsBlocked(uint32_t handle, uint32_t entity = 0) const
    {
        if (!handle) return false;
        for (const auto& failure : failures_)
            if (SameIdentity(failure, handle, entity)) return true;
        return false;
    }

    bool Record(uint32_t handle, uint32_t entity, uint64_t epoch, Region region,
                std::string_view reason, std::string_view context,
                CorpseFailureRecord* output = nullptr)
    {
        if (!handle) return false;
        for (auto& failure : failures_)
        {
            if (!SameIdentity(failure, handle, entity)) continue;
            failure.cleanupPending = true;
            if (output) *output = failure;
            return false;
        }
        CorpseFailureRecord failure;
        failure.handle = handle;
        failure.entity = entity;
        failure.epoch = epoch;
        failure.region = region;
        failure.reason.assign(reason);
        failure.context.assign(context);
        failure.cleanupPending = true;
        failures_.push_back(failure);
        if (output) *output = std::move(failure);
        return true;
    }

    std::vector<CorpseFailureRecord> TakePendingCleanup()
    {
        std::vector<CorpseFailureRecord> pending;
        for (auto& failure : failures_)
        {
            if (!failure.cleanupPending) continue;
            failure.cleanupPending = false;
            pending.push_back(failure);
        }
        return pending;
    }

    bool RecordGlobal(std::string_view reason, std::string_view context, uint32_t handle = 0,
                      CorpseFailureRecord* output = nullptr)
    {
        if (globalPending_)
        {
            if (output) *output = globalFailure_;
            return false;
        }
        globalFailure_ = {};
        globalFailure_.handle = handle;
        globalFailure_.reason.assign(reason);
        globalFailure_.context.assign(context);
        globalPending_ = true;
        if (output) *output = globalFailure_;
        return true;
    }

    bool TakeGlobal(CorpseFailureRecord& failure)
    {
        if (!globalPending_) return false;
        failure = std::move(globalFailure_);
        globalFailure_ = {};
        globalPending_ = false;
        return true;
    }

    bool GlobalPending() const { return globalPending_; }

    void Clear()
    {
        failures_.clear();
        globalFailure_ = {};
        globalPending_ = false;
    }

    size_t Size() const { return failures_.size(); }
    const std::vector<CorpseFailureRecord>& Entries() const { return failures_; }

private:
    std::vector<CorpseFailureRecord> failures_;
    CorpseFailureRecord globalFailure_;
    bool globalPending_{};
};

// Bounded multi-corpse selection state. Callers hold corpseSelectionMutex.
class CorpseSelectionTable
{
public:
    static constexpr size_t MaxCorpses = 8;

    enum class BindResult
    {
        Ok,
        Duplicate,
        Full,
        Invalid,
        Blocked,
    };

    struct Entry
    {
        uint32_t handle{};
        uint64_t epoch{};
        Region region{};
        std::string campaign;
    };

    BindResult Bind(uint32_t handle, std::string_view campaign, Region region, uint64_t& epoch,
                    uint32_t entity = 0)
    {
        if (!handle || region == Region::None || campaign.empty()) return BindResult::Invalid;
        if (failures_.IsBlocked(handle, entity)) return BindResult::Blocked;
        Entry* free = nullptr;
        for (auto& entry : entries_)
        {
            if (entry.handle == handle) return BindResult::Duplicate;
            if (!entry.handle && !free) free = &entry;
        }
        if (!free) return BindResult::Full;
        free->handle = handle;
        free->epoch = NextEpoch();
        free->region = region;
        free->campaign.assign(campaign);
        epoch = free->epoch;
        return BindResult::Ok;
    }

    // Revokes the handle (if selected) and records it as blocked for the mission.
    bool Fail(uint32_t handle, uint32_t entity, std::string_view reason, std::string_view context,
              CorpseFailureRecord* output = nullptr)
    {
        if (!handle) return false;
        uint64_t epoch{};
        Region region{};
        Lookup(handle, epoch, region);
        Revoke(handle);
        return failures_.Record(handle, entity, epoch, region, reason, context, output);
    }

    bool FailGlobal(std::string_view reason, std::string_view context, uint32_t handle = 0,
                    CorpseFailureRecord* output = nullptr)
    {
        RevokeAll();
        return failures_.RecordGlobal(reason, context, handle, output);
    }

    bool Blocked(uint32_t handle, uint32_t entity = 0) const
    {
        return failures_.IsBlocked(handle, entity);
    }

    CorpseFailureTable& Failures() { return failures_; }
    const CorpseFailureTable& Failures() const { return failures_; }

    bool Lookup(uint32_t handle, uint64_t& epoch, Region& region,
                std::string_view* campaign = nullptr) const
    {
        if (!handle) return false;
        for (const auto& entry : entries_)
        {
            if (entry.handle != handle) continue;
            epoch = entry.epoch;
            region = entry.region;
            if (campaign) *campaign = entry.campaign;
            return true;
        }
        return false;
    }

    bool Valid(uint32_t handle, uint64_t epoch, Region region) const
    {
        uint64_t current{};
        Region currentRegion{};
        return Lookup(handle, current, currentRegion) && current == epoch && currentRegion == region;
    }

    bool IsSelected(uint32_t handle) const
    {
        if (!handle) return false;
        for (const auto& entry : entries_)
            if (entry.handle == handle) return true;
        return false;
    }

    bool AnyFor(std::string_view campaign, Region region) const
    {
        for (const auto& entry : entries_)
            if (entry.handle && entry.region == region && std::string_view(entry.campaign) == campaign)
                return true;
        return false;
    }

    bool Revoke(uint32_t handle)
    {
        if (!handle) return false;
        for (auto& entry : entries_)
        {
            if (entry.handle != handle) continue;
            entry = {};
            return true;
        }
        return false;
    }

    bool RevokeAll()
    {
        bool changed = false;
        for (auto& entry : entries_)
        {
            if (!entry.handle) continue;
            entry = {};
            changed = true;
        }
        return changed;
    }

    void ClearFailures() { failures_.Clear(); }

    size_t Size() const
    {
        size_t count = 0;
        for (const auto& entry : entries_)
            count += entry.handle != 0;
        return count;
    }

    const std::array<Entry, MaxCorpses>& Entries() const { return entries_; }

private:
    uint64_t NextEpoch()
    {
        // Monotonic for the lifetime of the table, including across clears and slot reuse.
        do
        {
            ++nextEpoch_;
        } while (nextEpoch_ == 0);
        return nextEpoch_;
    }

    std::array<Entry, MaxCorpses> entries_{};
    uint64_t nextEpoch_{};
    CorpseFailureTable failures_;
};

// A captured selection is usable only while its handle is still selected with
// the same epoch and region. Revoked or rebound handles fall back to stock.
inline bool CurrentCorpseSelection(const CorpseSelectionTable& selections, uint32_t handle,
                                   uint64_t epoch, Region region)
{
    uint64_t currentEpoch{};
    Region currentRegion{};
    return selections.Lookup(handle, currentEpoch, currentRegion) &&
           currentEpoch == epoch && currentRegion == region;
}

// Marks every still-bound corpse owned by this tree and returns its handle.
template <typename BoundMap>
std::vector<uint32_t> MarkCorpseTreesFreed(BoundMap& bound, uint32_t tree)
{
    std::vector<uint32_t> freed;
    for (auto& [handle, tracked] : bound)
    {
        if (tracked.treeFreed || tracked.after.tree != tree) continue;
        tracked.treeFreed = true;
        freed.push_back(handle);
    }
    return freed;
}

// Active geometry caches keyed by campaign identity and region, plus resources
// retired from active use while their GPU completion query is still pending.
template <typename Cache>
class CorpseGeometryRegistry
{
public:
    static constexpr size_t MaxActive = 8;
    static constexpr size_t MaxRetired = 16;

    struct Entry
    {
        std::string campaign;
        Region region{};
        Cache cache;
    };

    Entry* Find(std::string_view campaign, Region region)
    {
        for (auto& slot : active_)
            if (slot && std::string_view(slot->campaign) == campaign && slot->region == region)
                return &*slot;
        return nullptr;
    }

    const Entry* Find(std::string_view campaign, Region region) const
    {
        for (const auto& slot : active_)
            if (slot && std::string_view(slot->campaign) == campaign && slot->region == region)
                return &*slot;
        return nullptr;
    }

    Entry* FindOrAdd(std::string_view campaign, Region region)
    {
        if (auto* existing = Find(campaign, region)) return existing;
        for (auto& slot : active_)
        {
            if (slot) continue;
            slot.emplace();
            slot->campaign.assign(campaign);
            slot->region = region;
            return &*slot;
        }
        return nullptr;
    }

    bool Erase(std::string_view campaign, Region region)
    {
        for (auto& slot : active_)
        {
            if (!slot || std::string_view(slot->campaign) != campaign || slot->region != region) continue;
            slot.reset();
            return true;
        }
        return false;
    }

    template <typename ForEach>
    void ForEachActive(ForEach&& fn)
    {
        for (auto& slot : active_)
            if (slot) fn(slot->campaign, slot->region, slot->cache);
    }

    template <typename ForEach>
    void ForEachActive(ForEach&& fn) const
    {
        for (const auto& slot : active_)
            if (slot) fn(slot->campaign, slot->region, slot->cache);
    }

    // Moves unused entries into the deferred-retirement list. Entries are kept
    // active while the deferred list is full rather than releasing resources early.
    template <typename Unused>
    size_t RetireUnused(Unused&& unused)
    {
        return RetireUnused(std::forward<Unused>(unused),
                            [](std::string_view, Region, Cache&) {});
    }

    template <typename Unused, typename BeforeRetire>
    size_t RetireUnused(Unused&& unused, BeforeRetire&& beforeRetire)
    {
        size_t retired = 0;
        for (auto& slot : active_)
        {
            if (!slot) continue;
            if (!unused(std::string_view(slot->campaign), slot->region)) continue;
            if (retired_.size() >= MaxRetired) continue;
            beforeRetire(std::string_view(slot->campaign), slot->region, slot->cache);
            retired_.push_back(std::move(*slot));
            slot.reset();
            ++retired;
        }
        return retired;
    }

    template <typename Complete>
    size_t ReleaseCompleted(Complete&& complete)
    {
        const auto before = retired_.size();
        std::erase_if(retired_, [&](Entry& entry) { return complete(entry.cache); });
        return before - retired_.size();
    }

    size_t ActiveCount() const
    {
        size_t count = 0;
        for (const auto& slot : active_)
            count += slot.has_value();
        return count;
    }

    size_t RetiredCount() const { return retired_.size(); }
    std::vector<Entry>& Retired() { return retired_; }
    const std::vector<Entry>& Retired() const { return retired_; }

private:
    std::array<std::optional<Entry>, MaxActive> active_{};
    std::vector<Entry> retired_;
};

// Completion-query outcome classification for deferred GPU retirement. Shared
// by the D3D11 renderer and the host tests so both exercise the same policy:
// a resource is released only on a completed query, or when the device is
// gone (in which case the global safety path is reported). A failed query on
// a live device keeps the resource deferred indefinitely.
enum class CorpseQueryResult
{
    Complete,
    Pending,
    Failed,
};

enum class CorpseReleaseDecision
{
    Release,
    Keep,
    KeepFailedReportGlobal,
    ReleaseReportGlobal,
};

inline CorpseReleaseDecision ClassifyCorpseRelease(CorpseQueryResult result, bool deviceLost,
                                                   bool alreadyFailed)
{
    if (alreadyFailed)
        return deviceLost ? CorpseReleaseDecision::ReleaseReportGlobal : CorpseReleaseDecision::Keep;
    switch (result)
    {
        case CorpseQueryResult::Complete:
            return CorpseReleaseDecision::Release;
        case CorpseQueryResult::Pending:
            return CorpseReleaseDecision::Keep;
        case CorpseQueryResult::Failed:
            return deviceLost ? CorpseReleaseDecision::ReleaseReportGlobal
                              : CorpseReleaseDecision::KeepFailedReportGlobal;
    }
    return CorpseReleaseDecision::Keep;
}

// The exit-drain loop used by the renderer at shutdown: repeatedly run one
// retirement step (which itself decides whether the registry is empty) until
// it reports drained or the budget expires. Time and sleeping are injected
// so host tests can drive the identical loop deterministically.
template <typename TryStep, typename NowFn, typename SleepFn>
bool DrainCorpseCachesUntilEmpty(long long budgetMs, TryStep&& tryStep, NowFn&& now, SleepFn&& sleep)
{
    const auto deadline = now() + budgetMs;
    do
    {
        if (tryStep()) return true;
        sleep(5);
    } while (now() < deadline);
    return false;
}
