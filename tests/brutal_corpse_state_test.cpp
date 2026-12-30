#include "../CoD3Host/brutal_corpse_state.h"

#include <algorithm>
#include <cassert>
#include <cstdio>
#include <string>
#include <string_view>
#include <unordered_map>
#include <vector>

namespace
{
uint64_t g_highestEpoch = 0;

void CheckBindOk(CorpseSelectionTable& selections, uint32_t handle, std::string_view campaign,
                 Region region, uint64_t& epoch)
{
    assert(selections.Bind(handle, campaign, region, epoch) == CorpseSelectionTable::BindResult::Ok);
    assert(epoch != 0);
    assert(epoch > g_highestEpoch);
    g_highestEpoch = epoch;
}
}

int main()
{
    // Eight independent selections with independent regions and epochs.
    CorpseSelectionTable selections;
    std::vector<uint64_t> epochs(CorpseSelectionTable::MaxCorpses);
    std::vector<Region> regions(CorpseSelectionTable::MaxCorpses);
    for (size_t i = 0; i < CorpseSelectionTable::MaxCorpses; ++i)
    {
        const uint32_t handle = 0x1000 + uint32_t(i);
        regions[i] = static_cast<Region>(i % 5 + 1);
        CheckBindOk(selections, handle, "chambois", regions[i], epochs[i]);
    }
    assert(selections.Size() == CorpseSelectionTable::MaxCorpses);
    for (size_t i = 0; i < CorpseSelectionTable::MaxCorpses; ++i)
    {
        uint64_t epoch{};
        Region region{};
        std::string_view campaign;
        assert(selections.Lookup(0x1000 + uint32_t(i), epoch, region, &campaign));
        assert(epoch == epochs[i]);
        assert(region == regions[i]);
        assert(campaign == "chambois");
        assert(selections.Valid(0x1000 + uint32_t(i), epoch, region));
    }

    // A duplicate handle cannot take a second slot.
    uint64_t duplicateEpoch{};
    assert(selections.Bind(0x1000, "chambois", Region::Head, duplicateEpoch) ==
           CorpseSelectionTable::BindResult::Duplicate);
    assert(selections.Size() == CorpseSelectionTable::MaxCorpses);

    // The ninth corpse overflows to stock geometry; active selections stay put.
    uint64_t ninthEpoch{};
    assert(selections.Bind(0x1008, "chambois", Region::RightLeg, ninthEpoch) ==
           CorpseSelectionTable::BindResult::Full);
    assert(ninthEpoch == 0);
    assert(!selections.IsSelected(0x1008));
    assert(selections.Size() == CorpseSelectionTable::MaxCorpses);
    assert(selections.Failures().Size() == 0); // capacity exhaustion is stock, not a failure
    for (size_t i = 0; i < CorpseSelectionTable::MaxCorpses; ++i)
        assert(selections.Valid(0x1000 + uint32_t(i), epochs[i], regions[i]));

    // Revoking one selection leaves all other regions and epochs valid.
    assert(selections.Revoke(0x1002));
    assert(!selections.Revoke(0x1002));
    assert(!selections.IsSelected(0x1002));
    {
        uint64_t epoch{};
        Region region{};
        assert(!selections.Lookup(0x1002, epoch, region));
        assert(!selections.Valid(0x1002, epochs[2], regions[2]));
    }
    for (size_t i = 0; i < CorpseSelectionTable::MaxCorpses; ++i)
    {
        if (i == 2) continue;
        assert(selections.Valid(0x1000 + uint32_t(i), epochs[i], regions[i]));
    }

    // Reusing the freed slot or the same handle gives a new monotonic epoch, and
    // the revoked epoch can never match again.
    uint64_t reusedHandleEpoch{};
    CheckBindOk(selections, 0x1002, "chambois", Region::Head, reusedHandleEpoch);
    assert(reusedHandleEpoch != epochs[2]);
    assert(!selections.Valid(0x1002, epochs[2], regions[2]));
    assert(selections.Valid(0x1002, reusedHandleEpoch, Region::Head));

    assert(selections.Revoke(0x1000));
    uint64_t replacementEpoch{};
    CheckBindOk(selections, 0x2000, "laison", Region::LeftLeg, replacementEpoch);
    assert(!selections.Valid(0x1000, epochs[0], regions[0]));
    assert(!selections.IsSelected(0x1000));
    {
        uint64_t epoch{};
        Region region{};
        std::string_view campaign;
        assert(selections.Lookup(0x2000, epoch, region, &campaign));
        assert(epoch == replacementEpoch);
        assert(region == Region::LeftLeg);
        assert(campaign == "laison");
        assert(selections.AnyFor("chambois", Region::Head));
    }
    assert(selections.AnyFor("laison", Region::LeftLeg));
    assert(!selections.AnyFor("laison", Region::RightLeg));

    // Clear / mission-transition cleanup revokes everything, and a later bind
    // still cannot reuse a pre-clear epoch.
    assert(selections.RevokeAll());
    assert(!selections.RevokeAll());
    assert(selections.Size() == 0);
    for (uint32_t handle = 0x1000; handle < 0x1009; ++handle)
        assert(!selections.IsSelected(handle));
    assert(!selections.IsSelected(0x2000));
    uint64_t afterClearEpoch{};
    CheckBindOk(selections, 0x1002, "chambois", Region::Head, afterClearEpoch);
    assert(!selections.Valid(0x1002, reusedHandleEpoch, Region::Head));

    // Invalid requests do not consume slots or epochs.
    uint64_t invalidEpoch{};
    const auto beforeInvalid = g_highestEpoch;
    assert(selections.Bind(0, "chambois", Region::Head, invalidEpoch) ==
           CorpseSelectionTable::BindResult::Invalid);
    assert(selections.Bind(0x9000, "", Region::Head, invalidEpoch) ==
           CorpseSelectionTable::BindResult::Invalid);
    assert(selections.Bind(0x9000, "chambois", Region::None, invalidEpoch) ==
           CorpseSelectionTable::BindResult::Invalid);
    assert(g_highestEpoch == beforeInvalid && invalidEpoch == 0);
    assert(selections.Size() == 1);

    // Multiple bound corpses whose tree-free event matches the same tree are all
    // marked and returned; an already freed or unrelated tree is untouched.
    struct FakeBound
    {
        struct After { uint32_t tree{}; } after;
        bool treeFreed{};
    };
    std::unordered_map<uint32_t, FakeBound> bound;
    bound.emplace(0x11, FakeBound{{0xAA}, false});
    bound.emplace(0x22, FakeBound{{0xAA}, false});
    bound.emplace(0x33, FakeBound{{0xBB}, false});
    bound.emplace(0x44, FakeBound{{0xAA}, true});
    auto freed = MarkCorpseTreesFreed(bound, 0xAA);
    std::sort(freed.begin(), freed.end());
    assert((freed == std::vector<uint32_t>{0x11, 0x22}));
    assert(bound.at(0x11).treeFreed);
    assert(bound.at(0x22).treeFreed);
    assert(!bound.at(0x33).treeFreed);
    assert(bound.at(0x44).treeFreed);
    assert(MarkCorpseTreesFreed(bound, 0xAA).empty());

    // Geometry caches are keyed by campaign + region: corpses in the same
    // campaign/region share one cache, other regions/campaigns get their own.
    struct FakeCache
    {
        int id{};
        bool complete{};
    };
    CorpseGeometryRegistry<FakeCache> caches;
    auto* leftArm = caches.FindOrAdd("chambois", Region::LeftArm);
    assert(leftArm);
    leftArm->cache.id = 1;
    auto* shared = caches.FindOrAdd("chambois", Region::LeftArm);
    assert(shared == leftArm);
    auto* rightArm = caches.FindOrAdd("chambois", Region::RightArm);
    assert(rightArm && rightArm != leftArm);
    rightArm->cache.id = 2;
    auto* otherCampaign = caches.FindOrAdd("laison", Region::LeftArm);
    assert(otherCampaign && otherCampaign != leftArm && otherCampaign != rightArm);
    otherCampaign->cache.id = 3;
    assert(caches.ActiveCount() == 3);

    // Deferred GPU retirement: an unused cache moves to the retired queue and
    // stays there while its completion predicate is false.
    bool sawRetiringCache = false;
    const size_t moved = caches.RetireUnused(
        [](std::string_view campaign, Region region) {
            return campaign == "chambois" && region == Region::LeftArm;
        },
        [&](std::string_view campaign, Region region, FakeCache& cache) {
            assert(campaign == "chambois" && region == Region::LeftArm);
            sawRetiringCache = cache.id == 1;
        });
    assert(moved == 1);
    assert(sawRetiringCache);
    assert(caches.ActiveCount() == 2);
    assert(caches.RetiredCount() == 1);
    assert(!caches.Find("chambois", Region::LeftArm));
    assert(caches.Find("chambois", Region::RightArm) == rightArm);
    assert(caches.Find("laison", Region::LeftArm) == otherCampaign);
    assert(caches.ReleaseCompleted([](FakeCache& cache) { return cache.complete; }) == 0);
    assert(caches.RetiredCount() == 1);
    caches.Retired()[0].cache.complete = true;
    assert(caches.ReleaseCompleted([](FakeCache& cache) { return cache.complete; }) == 1);
    assert(caches.RetiredCount() == 0);

    // The deferred queue is bounded: when full, unused caches stay active and
    // are never released before completion. One completion frees a queue slot.
    CorpseGeometryRegistry<FakeCache> bounded;
    int nextId = 100;
    auto fill = [&] {
        size_t added = 0;
        while (added < CorpseGeometryRegistry<FakeCache>::MaxActive)
        {
            const std::string campaign = "c" + std::to_string(nextId++);
            if (auto* entry = bounded.FindOrAdd(campaign, Region::Head))
            {
                entry->cache.id = nextId;
                ++added;
            }
            else break;
        }
        return added;
    };
    const auto retireAll = [&] {
        return bounded.RetireUnused([](std::string_view, Region) { return true; });
    };
    assert(fill() == CorpseGeometryRegistry<FakeCache>::MaxActive);
    assert(retireAll() == CorpseGeometryRegistry<FakeCache>::MaxActive);
    assert(bounded.RetiredCount() == CorpseGeometryRegistry<FakeCache>::MaxActive);
    assert(fill() == CorpseGeometryRegistry<FakeCache>::MaxActive);
    assert(retireAll() == CorpseGeometryRegistry<FakeCache>::MaxActive);
    assert(bounded.RetiredCount() == CorpseGeometryRegistry<FakeCache>::MaxRetired);
    assert(fill() == CorpseGeometryRegistry<FakeCache>::MaxActive);
    assert(retireAll() == 0);
    assert(bounded.ActiveCount() == CorpseGeometryRegistry<FakeCache>::MaxActive);
    assert(bounded.RetiredCount() == CorpseGeometryRegistry<FakeCache>::MaxRetired);
    bounded.Retired()[0].cache.complete = true;
    assert(bounded.ReleaseCompleted([](FakeCache& cache) { return cache.complete; }) == 1);
    assert(bounded.RetiredCount() == CorpseGeometryRegistry<FakeCache>::MaxRetired - 1);
    assert(bounded.ActiveCount() == CorpseGeometryRegistry<FakeCache>::MaxActive);
    assert(retireAll() == 1);
    assert(bounded.RetiredCount() == CorpseGeometryRegistry<FakeCache>::MaxRetired);
    assert(bounded.ActiveCount() == CorpseGeometryRegistry<FakeCache>::MaxActive - 1);
    assert(fill() == 1);
    assert(fill() == 0);
    assert(bounded.ActiveCount() == CorpseGeometryRegistry<FakeCache>::MaxActive);

    // Per-corpse failure isolation: one failure revokes and blocks only that
    // handle, other selections/epochs/regions survive, and cleanup is queued.
    {
        g_highestEpoch = 0;
        CorpseSelectionTable isolated;
        uint64_t leftArmEpoch{}, rightArmEpoch{};
        CheckBindOk(isolated, 0x4000, "chambois", Region::LeftArm, leftArmEpoch);
        CheckBindOk(isolated, 0x4001, "chambois", Region::RightArm, rightArmEpoch);
        CorpseFailureRecord failure;
        assert(isolated.Fail(0x4000, 0x5000, "unsupported-command", "draw tick=1 lod=2", &failure));
        assert(failure.handle == 0x4000 && failure.entity == 0x5000);
        assert(failure.epoch == leftArmEpoch && failure.region == Region::LeftArm);
        assert(failure.reason == "unsupported-command");
        assert(failure.context == "draw tick=1 lod=2");
        assert(failure.cleanupPending);
        assert(!isolated.IsSelected(0x4000));
        assert(isolated.IsSelected(0x4001));
        assert(isolated.Valid(0x4001, rightArmEpoch, Region::RightArm));
        assert(isolated.Blocked(0x4000));
        assert(isolated.Blocked(0x4000, 0x5000));
        assert(!isolated.Blocked(0x4000, 0x6000)); // different entity identity
        assert(!isolated.Blocked(0x4001, 0x5001));

        // Failed handle cannot rebind in the same mission.
        uint64_t blockedEpoch{};
        assert(isolated.Bind(0x4000, "chambois", Region::Head, blockedEpoch) ==
               CorpseSelectionTable::BindResult::Blocked);
        assert(blockedEpoch == 0 && !isolated.IsSelected(0x4000));

        // A new generation in the same slot is not blocked.
        const uint32_t newGeneration = (0x20u << 14) | (0x4000 & 0x3FFFu);
        assert(newGeneration != 0x4000);
        assert(!isolated.Blocked(newGeneration, 0x5000));
        uint64_t newGenerationEpoch{};
        CheckBindOk(isolated, newGeneration, "chambois", Region::LeftArm, newGenerationEpoch);
        assert(isolated.Valid(newGeneration, newGenerationEpoch, Region::LeftArm));

        // Cleanup delivery is exactly once per failure event and duplicate
        // reports keep the original failure identity.
        auto pending = isolated.Failures().TakePendingCleanup();
        assert(pending.size() == 1 && pending[0].handle == 0x4000);
        assert(isolated.Failures().TakePendingCleanup().empty());
        CorpseFailureRecord duplicate;
        assert(!isolated.Fail(0x4000, 0x5000, "duplicate", "duplicate", &duplicate));
        assert(duplicate.epoch == leftArmEpoch && duplicate.reason == "unsupported-command");
        assert(isolated.Failures().TakePendingCleanup().size() == 1);
        assert(isolated.Failures().Size() == 1);

        // The same full handle may be selected by a different entity after the
        // old entity identity is gone.
        uint64_t reusedEntityEpoch{};
        assert(isolated.Bind(0x4000, "chambois", Region::Head, reusedEntityEpoch, 0x6000) ==
               CorpseSelectionTable::BindResult::Ok);
        assert(isolated.Valid(0x4000, reusedEntityEpoch, Region::Head));

        // Global failure revokes every selection and remains a distinct record.
        CorpseFailureRecord global;
        assert(isolated.FailGlobal("device-removed", "present", 0, &global));
        assert(global.handle == 0 && global.reason == "device-removed" &&
               global.context == "present");
        assert(isolated.Size() == 0);
        assert(!isolated.IsSelected(0x4001));
        assert(!isolated.IsSelected(newGeneration));
        assert(!isolated.IsSelected(0x4000));
        assert(isolated.Failures().GlobalPending());
        CorpseFailureRecord takenGlobal;
        assert(isolated.Failures().TakeGlobal(takenGlobal));
        assert(takenGlobal.reason == "device-removed" && takenGlobal.context == "present");
        assert(!isolated.Failures().GlobalPending());
        assert(!isolated.Failures().TakeGlobal(takenGlobal));

        // Mission cleanup clears blocked handles while epochs stay monotonic.
        assert(isolated.Blocked(0x4000, 0x5000));
        isolated.ClearFailures();
        assert(!isolated.Blocked(0x4000, 0x5000));
        uint64_t afterClearEpoch{};
        CheckBindOk(isolated, 0x4000, "chambois", Region::LeftArm, afterClearEpoch);
        assert(afterClearEpoch > reusedEntityEpoch && afterClearEpoch > newGenerationEpoch);

        // A stale captured epoch cannot substitute after revocation or rebind.
        const uint64_t capturedEpoch = afterClearEpoch;
        assert(CurrentCorpseSelection(isolated, 0x4000, capturedEpoch, Region::LeftArm));
        assert(isolated.Revoke(0x4000));
        assert(!CurrentCorpseSelection(isolated, 0x4000, capturedEpoch, Region::LeftArm));
        uint64_t reboundEpoch{};
        CheckBindOk(isolated, 0x4000, "chambois", Region::LeftArm, reboundEpoch);
        assert(reboundEpoch != capturedEpoch);
        assert(!CurrentCorpseSelection(isolated, 0x4000, capturedEpoch, Region::LeftArm));
        assert(CurrentCorpseSelection(isolated, 0x4000, reboundEpoch, Region::LeftArm));
        assert(isolated.Fail(0x4000, 0x5000, "stale-capture", "test"));
        assert(!CurrentCorpseSelection(isolated, 0x4000, reboundEpoch, Region::LeftArm));
    }

    // Shared campaign+region geometry cache survives one corpse's failure and
    // is retired only when no live selection references it. Capacity overflow
    // stays a stock fallback and does not add failure records.
    {
        CorpseSelectionTable corpseSelections;
        uint64_t firstEpoch{}, secondEpoch{};
        assert(corpseSelections.Bind(0x6000, "chambois", Region::LeftArm, firstEpoch) ==
               CorpseSelectionTable::BindResult::Ok);
        assert(corpseSelections.Bind(0x6001, "chambois", Region::LeftArm, secondEpoch) ==
               CorpseSelectionTable::BindResult::Ok);
        CorpseGeometryRegistry<FakeCache> shared;
        auto* sharedCache = shared.FindOrAdd("chambois", Region::LeftArm);
        assert(sharedCache);
        sharedCache->cache.id = 9;
        const auto retireUnused = [&] {
            return shared.RetireUnused([&](std::string_view campaign, Region region) {
                return !corpseSelections.AnyFor(campaign, region);
            });
        };
        assert(corpseSelections.Fail(0x6000, 0x7000, "unsupported-command", "first"));
        assert(corpseSelections.AnyFor("chambois", Region::LeftArm));
        assert(retireUnused() == 0);
        assert(shared.ActiveCount() == 1);
        assert(shared.Find("chambois", Region::LeftArm) == sharedCache);
        assert(!corpseSelections.IsSelected(0x6000));
        assert(corpseSelections.Valid(0x6001, secondEpoch, Region::LeftArm));
        assert(corpseSelections.Fail(0x6001, 0x7001, "pose-diverged", "second"));
        assert(!corpseSelections.AnyFor("chambois", Region::LeftArm));
        assert(retireUnused() == 1);
        assert(!shared.Find("chambois", Region::LeftArm));
        assert(shared.RetiredCount() == 1);
        assert(shared.ReleaseCompleted([](FakeCache& cache) { return cache.complete; }) == 0);
        shared.Retired()[0].cache.complete = true;
        assert(shared.ReleaseCompleted([](FakeCache& cache) { return cache.complete; }) == 1);

        int nextId = 500;
        while (shared.ActiveCount() < CorpseGeometryRegistry<FakeCache>::MaxActive)
        {
            auto* entry = shared.FindOrAdd("c" + std::to_string(nextId++), Region::Head);
            assert(entry);
        }
        assert(shared.FindOrAdd("overflow", Region::Head) == nullptr);
        assert(corpseSelections.Failures().Size() == 2);
    }

    // Phase 2.7: exit-drain integration tests. These exercise the production
    // CorpseGeometryRegistry, ClassifyCorpseRelease policy, and
    // DrainCorpseCachesUntilEmpty loop (the same code render_d3d11.cpp runs
    // at shutdown). Simulated: query outcomes, wall clock, and sleep. The
    // D3D11 End/GetData/Flush calls and log/global-report side effects are
    // represented by flags/counters, not live GPU calls.
    {
        using DrainDecision = CorpseReleaseDecision;
        // Full classification table (production policy function).
        assert(ClassifyCorpseRelease(CorpseQueryResult::Complete, false, false) == DrainDecision::Release);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Complete, true, false) == DrainDecision::Release);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Pending, false, false) == DrainDecision::Keep);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Pending, true, false) == DrainDecision::Keep);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Failed, false, false) == DrainDecision::KeepFailedReportGlobal);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Failed, true, false) == DrainDecision::ReleaseReportGlobal);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Complete, false, true) == DrainDecision::Keep);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Pending, false, true) == DrainDecision::Keep);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Failed, false, true) == DrainDecision::Keep);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Complete, true, true) == DrainDecision::ReleaseReportGlobal);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Pending, true, true) == DrainDecision::ReleaseReportGlobal);
        assert(ClassifyCorpseRelease(CorpseQueryResult::Failed, true, true) == DrainDecision::ReleaseReportGlobal);

        struct DrainCache
        {
            CorpseQueryResult query{CorpseQueryResult::Pending};
            bool completionFailed{};
            bool released{};
        };
        struct DrainHarness
        {
            CorpseGeometryRegistry<DrainCache> registry;
            long long nowMs{};
            long long completeAt{-1};  // fake-clock time at which pending queries complete
            bool deviceLost{};
            bool globalReported{};
            int globalReports{};

            void Seed(int count)
            {
                for (int i = 0; i < count; ++i)
                {
                    auto* entry = registry.FindOrAdd("c" + std::to_string(i), Region::LeftArm);
                    assert(entry);
                }
            }
            // One production-shaped retirement step: retire everything (the
            // closing path), then apply the production classification policy.
            bool Step()
            {
                registry.RetireUnused([](std::string_view, Region) { return true; });
                registry.ReleaseCompleted([&](DrainCache& cache) {
                    const auto decision = ClassifyCorpseRelease(cache.query, deviceLost, cache.completionFailed);
                    switch (decision)
                    {
                        case DrainDecision::Release:
                            cache.released = true;
                            return true;
                        case DrainDecision::Keep:
                            return false;
                        case DrainDecision::KeepFailedReportGlobal:
                            cache.completionFailed = true;
                            globalReported = true;
                            ++globalReports;
                            return false;
                        case DrainDecision::ReleaseReportGlobal:
                            cache.released = true;
                            globalReported = true;
                            ++globalReports;
                            return true;
                    }
                    return false;
                });
                return registry.ActiveCount() == 0 && registry.RetiredCount() == 0;
            }
            bool Drain(long long budgetMs)
            {
                return DrainCorpseCachesUntilEmpty(
                    budgetMs, [&] { return Step(); }, [&] { return nowMs; },
                    [&](long long ms) {
                        nowMs += ms;
                        if (completeAt >= 0 && nowMs >= completeAt)
                            for (auto& entry : registry.Retired())
                                if (entry.cache.query == CorpseQueryResult::Pending)
                                    entry.cache.query = CorpseQueryResult::Complete;
                    });
            }
        };

        // F: empty drain succeeds immediately.
        {
            DrainHarness h;
            assert(h.Drain(500));
            assert(h.nowMs == 0 && h.globalReports == 0);
        }
        // A: multiple pending caches with completed queries drain and release.
        {
            DrainHarness h;
            h.Seed(3);
            h.registry.ForEachActive([](std::string_view, Region, DrainCache& cache) {
                cache.query = CorpseQueryResult::Complete;
            });
            assert(h.Drain(500));
            assert(h.registry.ActiveCount() == 0 && h.registry.RetiredCount() == 0);
            assert(h.globalReports == 0);
        }
        // B: incomplete queries are retained, never released, drain times out.
        {
            DrainHarness h;
            h.Seed(2);  // queries default Pending, never complete
            assert(!h.Drain(500));
            assert(h.nowMs >= 500);
            assert(h.registry.RetiredCount() == 2);
            for (auto& entry : h.registry.Retired()) assert(!entry.cache.released);
        }
        // C: completion arriving mid-drain releases within the same drain;
        //    and a later drain after an earlier timeout also releases.
        {
            DrainHarness h;
            h.Seed(2);
            h.completeAt = 200;
            assert(h.Drain(500));
            assert(h.registry.RetiredCount() == 0);

            DrainHarness later;
            later.Seed(1);
            assert(!later.Drain(100));  // times out while pending
            later.completeAt = later.nowMs;  // query completes after the fact
            assert(later.Drain(500));
            assert(later.registry.RetiredCount() == 0);
        }
        // D: live-device query failure keeps resources deferred (never released).
        {
            DrainHarness h;
            h.Seed(1);
            h.registry.ForEachActive([](std::string_view, Region, DrainCache& cache) {
                cache.query = CorpseQueryResult::Failed;
            });
            assert(!h.Drain(500));
            assert(h.globalReported && h.globalReports >= 1);
            assert(h.registry.RetiredCount() == 1);
            assert(!h.registry.Retired()[0].cache.released);
            assert(h.registry.Retired()[0].cache.completionFailed);
            const int reportsAfterFirst = h.globalReports;
            assert(!h.Drain(100));  // stays deferred on later attempts too
            assert(h.registry.RetiredCount() == 1);
            assert(!h.registry.Retired()[0].cache.released);
            (void)reportsAfterFirst;
        }
        // E: device removal takes the global release path for failed and
        //    already-failed caches, and reports the global failure.
        {
            DrainHarness h;
            h.Seed(2);
            h.deviceLost = true;
            int index = 0;
            h.registry.ForEachActive([&](std::string_view, Region, DrainCache& cache) {
                cache.query = CorpseQueryResult::Failed;
                cache.completionFailed = index++ == 1;  // second cache already failed
            });
            assert(h.Drain(500));
            assert(h.registry.RetiredCount() == 0);
            assert(h.globalReported && h.globalReports >= 2);
        }
    }

    std::puts("PASS: bounded multi-corpse selections, failure isolation, epochs, tree-free, deferred geometry retirement and exit-drain policy");
}
