#ifndef COD3_MP
#include <span>
#include "brutal_surface_limits.h"
#include "character_decal_options.h"
#include "brutal_assets.h"
#include <chrono>
#include <fstream>
#include <cstdio>
#include <charconv>
#include <vector>
#include <atomic>

#include <mutex>
#include "brutal_capture.h"
#include "brutal_corpse_state.h"
CorpseSelectionTable corpseSelections;
std::mutex corpseSelectionMutex;

void ResetBrutalDrawPackets();

namespace
{
void LogCorpseFailureRecord(const char* event, const CorpseFailureRecord& failure)
{
    if (FILE* file = fopen("brutal-cod3.log", "a"))
    {
        fprintf(file, "%s h=%08X entity=%08X epoch=%llu region=%s reason=%s context=%s\n",
                event, failure.handle, failure.entity, (unsigned long long)failure.epoch,
                RegionName(failure.region), failure.reason.c_str(), failure.context.c_str());
        fflush(file);
        fclose(file);
    }
}
}

void RevokeCorpseSelection(uint32_t handle)
{
    std::lock_guard lock(corpseSelectionMutex);
    corpseSelections.Revoke(handle);
}

void RevokeAllCorpseSelections()
{
    std::lock_guard lock(corpseSelectionMutex);
    corpseSelections.RevokeAll();
}

bool CorpseSelected(uint32_t handle)
{
    std::lock_guard lock(corpseSelectionMutex);
    return corpseSelections.IsSelected(handle);
}

uint64_t CorpseSelectionEpoch(uint32_t handle)
{
    uint64_t epoch{};
    Region region{};
    std::lock_guard lock(corpseSelectionMutex);
    return corpseSelections.Lookup(handle, epoch, region) ? epoch : 0;
}

bool CorpseHandleBlocked(uint32_t handle, uint32_t entity)
{
    if (!handle) return false;
    std::lock_guard lock(corpseSelectionMutex);
    return corpseSelections.Blocked(handle, entity);
}

void ReportCorpseFailureLocked(uint32_t handle, uint32_t entity, const char* reason,
                               const char* context)
{
    if (!handle) return;
    CorpseFailureRecord failure;
    const bool added = corpseSelections.Fail(handle, entity, reason ? reason : "corpse-failure",
                                             context ? context : "", &failure);
    if (added) LogCorpseFailureRecord("CORPSE-FAILED", failure);
}

void ReportCorpseFailure(uint32_t handle, uint32_t entity, const char* reason, const char* context)
{
    std::lock_guard lock(corpseSelectionMutex);
    ReportCorpseFailureLocked(handle, entity, reason, context);
}

void ReportCorpseGlobalFailureLocked(const char* reason, uint32_t handle, const char* context)
{
    CorpseFailureRecord failure;
    const bool added = corpseSelections.FailGlobal(reason ? reason : "shared-renderer-failure",
                                                   context ? context : "", handle, &failure);
    if (added) LogCorpseFailureRecord("GLOBAL-FAILURE", failure);
}

void ReportCorpseGlobalFailure(const char* reason, uint32_t handle, const char* context)
{
    std::lock_guard lock(corpseSelectionMutex);
    ReportCorpseGlobalFailureLocked(reason, handle, context);
}

void ClearCorpseFailures()
{
    std::lock_guard lock(corpseSelectionMutex);
    corpseSelections.ClearFailures();
}

#include <cstdlib>
#include <memory>
#include <unordered_map>
#include "enemy_wounds.h"
#include "blood_diag.h"
#include "blood_mask.h"
#include "coop.h"
#include "kernel.h"
#include "modules.h"
#include "brutal_capture.h"
#include "overlay.h"
#include "settings.h"
#include "brutal_rules.h"
#include <windows.h>

#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <mutex>

namespace EnemyWounds
{
namespace
{
    using namespace BloodMath;
    constexpr uint32_t BulletDamageReturn = 0x82565D14;
    constexpr uint32_t EntityHandles = 0x82A2DCD0;
    constexpr uint32_t Clients = 0x82A2AB40;
    constexpr uint32_t UpperSpineName = 0x8206921C, LowerSpineName = 0x8206922C;
    constexpr uint32_t InternString = 0x820CEBB8, WorldTagMatrix = 0x8254EC98;
    constexpr uint32_t TraceNormal = 16;
    constexpr float SurfaceOffset = 0.20f;

    struct Pose
    {
        V x, y, z, origin;
        V LocalVector(V v) const { return {Dot(v, x), Dot(v, y), Dot(v, z)}; }
        V WorldVector(V v) const { return x * v.x + y * v.y + z * v.z; }
    };

    struct Wound
    {
        uint32_t tag = 0;
        V point, localRight, localUp;
        V center, right, up;
        bool visible = false;
    };

    bool Pointer(uint32_t address) { return address >= 0x40000000u && address < 0xBFFFF800u; }
    V ReadVector(const uint8_t* base, uint32_t address)
    {
        return {
            std::bit_cast<float>(Guest::Read32(base, address)),
            std::bit_cast<float>(Guest::Read32(base, address + 4)),
            std::bit_cast<float>(Guest::Read32(base, address + 8))
        };
    }

    // Native handles carry the slot in the low 14 bits and a generation above it.
    uint32_t ResolveOwner(const uint8_t* base, uint32_t handle, uint32_t model, uint32_t actor)
    {
        const uint32_t slot = handle & 0x3FFF;
        if (!handle || slot >= 4096) return 0;
        const uint32_t entry = EntityHandles + slot * 8;
        if (Guest::Read32(base, entry + 4) != handle >> 14) return 0;
        const uint32_t entity = Guest::Read32(base, entry);
        return Pointer(entity) && Guest::Read32(base, entity + 500) == handle &&
               Guest::Read32(base, entity + 508) == model &&
               Guest::Read32(base, entity + 532) == actor ? entity : 0;
    }

    uint32_t Team(const uint8_t* base, uint32_t entity)
    {
        if (!Pointer(entity)) return 0;
        const uint32_t sentient = Guest::Read32(base, entity + 536);
        return Pointer(sentient) ? Guest::Read32(base, sentient + 4) : 0;
    }

    uint32_t Scratch()
    {
        // Used on the game's thread, including the native damage callback.
        static uint32_t buffer = 0;
        if (!buffer) buffer = Guest::AllocatePhysical(0x10000);
        return buffer;
    }

    uint32_t TorsoTag(PPCContext& ctx, uint8_t* base, bool upper)
    {
        static uint32_t tags[2]{};
        uint32_t& tag = tags[upper ? 0 : 1];
        if (tag) return tag;
        const uint32_t memory = Scratch();
        const auto intern = Guest::Lookup(InternString);
        if (!memory || !intern) return 0;
        PPCContext call = ctx;
        call.r1.u32 = memory + 0xE000;
        call.lr = 0;
        call.r3.u32 = upper ? UpperSpineName : LowerSpineName;
        intern(call, base);
        return tag = call.r3.u32;
    }

    bool ReadPose(PPCContext& ctx, uint8_t* base, uint32_t owner, uint32_t tag, Pose& pose)
    {
        const uint32_t memory = Scratch();
        const auto transform = Guest::Lookup(WorldTagMatrix);
        if (!memory || !transform || !tag) return false;
        const uint32_t result = memory + 0xF000;
        // The native wrapper can return success after finding the tag even if
        // the pose was unavailable. Require every output vector to be valid.
        for (uint32_t offset = 0; offset < 64; offset += 4)
            Guest::Write32(base, result + offset, 0x7FC00000);
        PPCContext call = ctx;
        call.r1.u32 = memory + 0xE000;
        call.lr = 0;
        call.r3.u32 = owner;
        call.r4.u32 = tag;
        call.r5.u32 = result;
        transform(call, base);
        pose = {ReadVector(base, result), ReadVector(base, result + 16),
                ReadVector(base, result + 32), ReadVector(base, result + 48)};
        const auto validAxis = [](V v) { return Finite(v) && std::abs(Dot(v, v) - 1.0f) < 0.12f; };
        if (!call.r3.u32 || !Finite(pose.origin) || !validAxis(pose.x) ||
            !validAxis(pose.y) || !validAxis(pose.z) ||
            std::abs(Dot(pose.x, pose.y)) >= 0.1f ||
            std::abs(Dot(pose.x, pose.z)) >= 0.1f ||
            std::abs(Dot(pose.y, pose.z)) >= 0.1f)
            return false;
        // Use the same rigid basis for capture and playback. Its transpose is
        // the inverse even when the native animation matrix has slight skew.
        pose.x = Unit(pose.x);
        pose.y = Unit(pose.y - pose.x * Dot(pose.y, pose.x));
        const V z = Cross(pose.x, pose.y);
        pose.z = Dot(z, pose.z) < 0 ? z * -1.0f : z;
        return true;
    }

unsigned poseTick;
bool inSupportedMap;
unsigned stockModelCount{};

FILE* PoseLog()
{
    static FILE* file = fopen("brutal-cod3.log", "a");
    return file ? file : stderr;
}

uint32_t ReadWord(const uint8_t* base, uint32_t address)
{
    return Guest::Read32(base, address);
}

constexpr const char* Phase2FStockBody = "c_pnzgren1_lod2_multi4_2";
constexpr const char* Phase2FStockHead = "c_pnzgren1_lod2_multi4_1_head";
constexpr const char* Phase2FStockHeadMace2 = "c_pnzgren1_m_lod2_multi4_1_head";
constexpr const char* Phase4StockHelmet = "c_pnzgren1_lod2_multi4_1_helmet";
constexpr const char* Phase4StockHelmetMace2 = "c_pnzgren1_m_lod2_multi4_1_helmet";

constexpr std::array Phase2FStockHeadsFallsh{
    "c_fallsh1_i_lod2_multi2_1_head", "c_fallsh1_i_lod2_multi2_2_head",
    "c_fallsh1_i_lod2_multi2_3_head"};
constexpr std::array Phase4StockHelmetsFallsh{
    "c_fallsh1_i_lod2_multi2_1_helmet", "c_fallsh1_i_lod2_multi2_2_helmet",
    "c_fallsh1_i_lod2_multi2_3_helmet"};
constexpr std::array Phase2FStockHeadsFuelplnt{
    "c_wrmcht2_lod2_multi3_1_head", "c_wrmcht2_lod2_multi3_2_head",
    "c_wrmcht2_lod2_multi3_3_head", "c_wrmcht2_lod2_multi3_4_head"};
constexpr std::array Phase4StockHelmetsFuelplnt{
    "c_wrmcht2_lod2_multi3_1_helmet", "c_wrmcht2_lod2_multi3_2_helmet",
    "c_wrmcht2_lod2_multi3_3_helmet", "c_wrmcht2_lod2_multi3_4_helmet"};
constexpr std::array Phase2FStockHeadsNightd{
    "c_wrmcht1_lod2_multi2_1_head", "c_wrmcht1_lod2_multi2_2_head",
    "c_wrmcht1_lod2_multi2_3_head"};
constexpr std::array Phase4StockHelmetsNightd{
    "c_wrmcht1_lod2_multi2_1_helmet", "c_wrmcht1_lod2_multi2_2_helmet",
    "c_wrmcht1_lod2_multi2_3_helmet"};
constexpr std::array Phase2FStockHeadsForest{
    "c_wrmcht1_lod2_multi3_1_head", "c_wrmcht1_lod2_multi3_2_head",
    "c_wrmcht1_lod2_multi3_3_head", "c_wrmcht1_lod2_multi3_4_head"};
constexpr std::array Phase4StockHelmetsForest{
    "c_wrmcht1_lod2_multi3_1_helmet", "c_wrmcht1_lod2_multi3_2_helmet",
    "c_wrmcht1_lod2_multi3_3_helmet", "c_wrmcht1_lod2_multi3_4_helmet"};
constexpr std::array Phase2FStockHeadsHostage{
    "c_wrmcht2_lod2_multi1_1_head"};
constexpr std::array Phase4StockHelmetsHostage{
    "c_wrmcht2_lod2_multi1_1_helmet"};

constexpr size_t Phase2FBones = 92;
using Phase2FMatrices = std::array<uint8_t, Phase2FBones * 64>;

struct Phase2FSnapshot
{
    uint32_t entity{}, model{}, tree{}, owner{}, animList{}, animBank{}, active{}, pose{};
    std::array<uint32_t, 4> slots{};
    std::array<uint32_t, 14> attachments{};
    std::array<uint32_t, 6> placement{};
    std::vector<uint16_t> animation;
    Phase2FMatrices matrices{};
    unsigned parts{}, bones{};
};

constexpr std::array Phase2FStockBodies{
    "c_pnzgren1_lod2_multi4_1", Phase2FStockBody,
    "c_pnzgren1_lod2_multi4_3", "c_pnzgren1_lod2_multi4_4",
    "c_pnzgren1_m_lod2_multi4_1", "c_pnzgren1_m_lod2_multi4_2",
    "c_pnzgren1_m_lod2_multi4_3", "c_pnzgren1_m_lod2_multi4_4",
    "c_fallsh1_i_lod2_multi2_1", "c_fallsh1_i_lod2_multi2_2",
    "c_fallsh1_i_lod2_multi2_3",
    "c_wrmcht2_lod2_multi3_1", "c_wrmcht2_lod2_multi3_2",
    "c_wrmcht2_lod2_multi3_3", "c_wrmcht2_lod2_multi3_4",
    "c_wrmcht1_lod2_multi2_1", "c_wrmcht1_lod2_multi2_2",
    "c_wrmcht1_lod2_multi2_3",
    "c_wrmcht1_lod2_multi3_1", "c_wrmcht1_lod2_multi3_2",
    "c_wrmcht1_lod2_multi3_3", "c_wrmcht1_lod2_multi3_4",
    "c_wrmcht2_lod2_multi1_1"};
size_t Phase2FBody(const uint8_t* base, uint32_t entity)
{
    const auto name = Coop::ResName(base, Coop::ModelSlot(base, entity, 0));
    const auto found = std::find(Phase2FStockBodies.begin(), Phase2FStockBodies.end(), name);
    return size_t(found - Phase2FStockBodies.begin());
}

bool Phase2FSupported(const uint8_t* base, uint32_t entity)
{
    const auto head = Coop::ResName(base, Coop::ModelSlot(base, entity, 2));
    return Pointer(entity) &&
        Phase2FBody(base, entity) < Phase2FStockBodies.size() &&
        (head == Phase2FStockHead || head == Phase2FStockHeadMace2 ||
         std::find(Phase2FStockHeadsFallsh.begin(), Phase2FStockHeadsFallsh.end(), head) !=
             Phase2FStockHeadsFallsh.end() ||
         std::find(Phase2FStockHeadsFuelplnt.begin(), Phase2FStockHeadsFuelplnt.end(), head) !=
             Phase2FStockHeadsFuelplnt.end() ||
         std::find(Phase2FStockHeadsNightd.begin(), Phase2FStockHeadsNightd.end(), head) !=
             Phase2FStockHeadsNightd.end() ||
         std::find(Phase2FStockHeadsForest.begin(), Phase2FStockHeadsForest.end(), head) !=
             Phase2FStockHeadsForest.end() ||
         std::find(Phase2FStockHeadsHostage.begin(), Phase2FStockHeadsHostage.end(), head) !=
             Phase2FStockHeadsHostage.end());
}

uint32_t Phase2FEntity(const uint8_t* base, uint32_t handle)
{
    if (!handle) return 0;
    const auto entity = Coop::FromRef(base, handle);
    return Pointer(entity) && ReadWord(base, entity + 500) == handle ? entity : 0;
}

bool Phase2FDead(const uint8_t* base, uint32_t entity)
{
    return Pointer(entity) && base[entity] == 13 && !ReadWord(base, entity + 532) &&
           int(ReadWord(base, entity + 776)) <= 0;
}

Phase2FSnapshot Phase2FReadCorpse(const uint8_t* base, uint32_t handle)
{
    Phase2FSnapshot result;
    result.entity = Phase2FEntity(base, handle);
    if (!Phase2FDead(base, result.entity)) return result;
    const auto entity = result.entity;
    result.model = ReadWord(base, entity + 508);
    result.tree = ReadWord(base, entity + 552);
    if (!Pointer(result.model) || !Pointer(result.tree)) return result;
    result.owner = ReadWord(base, result.tree + 12);
    if (result.owner != handle) return result;
    result.animList = ReadWord(base, result.tree + 8);
    result.animBank = ReadWord(base, result.tree + 16);
    result.active = ReadWord(base, result.tree + 20);
    const auto count = Pointer(result.animList) ? ReadWord(base, result.animList + 4) : 0;
    if (!count || count > 2048) return result;
    result.parts = base[result.model + 170];
    result.bones = base[result.model + 171];
    for (unsigned i = 0; i < count; ++i)
        result.animation.push_back(Guest::Read16(base, result.tree + 24 + 2 * i));
    for (unsigned i = 0; i < result.slots.size(); ++i)
        result.slots[i] = Coop::ModelSlot(base, entity, i);
    for (unsigned i = 0; i < result.attachments.size(); ++i)
        result.attachments[i] = ReadWord(base, entity + 928 + 4 * i);
    for (unsigned i = 0; i < result.placement.size(); ++i)
        result.placement[i] = ReadWord(base, entity + 336 + 4 * i);
    const auto allocation = ReadWord(base, result.model + 112);
    if (!Pointer(allocation) || base[result.model + 104] ||
        result.bones != Phase2FBones || !Pointer(allocation + 47 + result.matrices.size()))
        return result;
    result.pose = allocation + 48;
    memcpy(result.matrices.data(), base + result.pose, result.matrices.size());
    return result;
}

bool Phase2FSameOwner(const Phase2FSnapshot& before, const Phase2FSnapshot& after)
{
    return before.entity == after.entity && before.model == after.model && before.tree == after.tree &&
        before.owner == after.owner && before.animList == after.animList && before.animBank == after.animBank &&
        before.parts == after.parts && before.bones == after.bones && before.slots[1] == after.slots[1] &&
        before.slots[3] == after.slots[3] && before.attachments == after.attachments &&
        before.placement == after.placement;
}

unsigned bDiff(const Phase2FMatrices& a, const Phase2FMatrices& b)
{
    unsigned count = 0;
    for (size_t i = 0; i < Phase2FBones; ++i)
        count += memcmp(a.data() + i * 64, b.data() + i * 64, 64) != 0;
    return count;
}

constexpr unsigned Phase3AMatureTicks = 120;
constexpr unsigned Phase3APoseInterval = 4;
constexpr unsigned Phase3AStableSamples = 6;
constexpr unsigned Phase3ADrawAge = 75;

FILE* Phase3ALog() { return PoseLog(); }

struct Phase3AObservation
{
    unsigned lastStock{}, damagedLods{};
    bool bound{}, paletteSeen{};
    Phase2FMatrices reference{};
};

struct Phase3ACandidate
{
    unsigned observedAt{}, stable{};
    Phase2FSnapshot previous;
    bool skipped{};
    bool capacityLogged{};
};

struct Phase3ABound
{
    unsigned tick{};
    Phase2FSnapshot after;
    Phase2FMatrices reference;
    bool treeFreed{};
};

std::mutex phase3aDrawMutex;
std::unordered_map<uint32_t, Phase3AObservation> phase3aDraws;
std::unordered_map<uint32_t, Phase3ACandidate> phase3aPending;
std::unordered_map<uint32_t, Phase3ABound> phase3aBound;
bool phase3aEnabled{}, phase3aStopped{};
std::atomic<bool> phase3aCollectStock{};
void Phase3ATreeFree(uint8_t* base, uint32_t tree)
{
    for (const auto handle : MarkCorpseTreesFreed(phase3aBound, tree))
    {
        const auto epoch = CorpseSelectionEpoch(handle);
        RevokeCorpseSelection(handle);
        phase3aPending.erase(handle);
        {
            std::lock_guard lock(phase3aDrawMutex);
            phase3aDraws.erase(handle);
        }
        if (auto* file = Phase3ALog())
        {
            fprintf(file, "%u TREE-FREE h=%08X epoch=%llu tree=%08X owner=%08X\n",
                    poseTick, handle, (unsigned long long)epoch, tree, ReadWord(base, tree + 12));
            fflush(file);
        }
    }
}

bool Phase4HelmetReady(const uint8_t* base, uint32_t entity);
#include "brutal_gameplay.inc"

void DrainCorpseFailureCleanup(FILE* file)
{
    std::vector<CorpseFailureRecord> pending;
    {
        std::lock_guard lock(corpseSelectionMutex);
        pending = corpseSelections.Failures().TakePendingCleanup();
    }
    for (const auto& failure : pending)
    {
        const auto erasedBound = phase3aBound.erase(failure.handle);
        const auto erasedPending = phase3aPending.erase(failure.handle);
        const auto erasedGameplay = gameplayDeaths.erase(failure.handle);
        size_t erasedDraws{};
        {
            std::lock_guard lock(phase3aDrawMutex);
            erasedDraws = phase3aDraws.erase(failure.handle);
        }
        if (file)
        {
            fprintf(file,
                    "%u CORPSE-CLEANUP h=%08X epoch=%llu bound=%zu pending=%zu draws=%zu gameplay=%zu reason=%s\n",
                    poseTick, failure.handle, (unsigned long long)failure.epoch, erasedBound,
                    erasedPending, erasedDraws, erasedGameplay, failure.reason.c_str());
            fflush(file);
        }
    }
}

void Phase3AStop(FILE* file, uint32_t handle, const char* reason, const char* context = nullptr)
{
    if (!file) file = Phase3ALog();
    fprintf(file, "%u SAFETY-STOP h=%08X %s", poseTick, handle, reason ? reason : "");
    if (context && context[0]) fprintf(file, " context=%s", context);
    fprintf(file, "\n");
    fflush(file);
    phase3aEnabled = false;
    phase3aStopped = true;
    gameplayDeaths.clear();
    phase3aPending.clear();
    phase3aBound.clear();
    {
        std::lock_guard lock(phase3aDrawMutex);
        phase3aDraws.clear();
    }
    RevokeAllCorpseSelections();
    phase3aCollectStock.store(false);
}

void Phase3AFrame(PPCContext& context, uint8_t* base)
{
    auto* file = Phase3ALog();
    {
        CorpseFailureRecord global;
        bool haveGlobal = false;
        {
            std::lock_guard lock(corpseSelectionMutex);
            haveGlobal = corpseSelections.Failures().TakeGlobal(global);
        }
        if (haveGlobal)
            Phase3AStop(file, global.handle, global.reason.c_str(), global.context.c_str());
    }
    DrainCorpseFailureCleanup(file);
    if (!Settings::DismembermentEnabled() || !inSupportedMap
        || Coop::GetMode() != Coop::Mode::Off)
    {
        if (phase3aEnabled || !phase3aBound.empty())
        {
            RevokeAllCorpseSelections();
            phase3aCollectStock.store(false);
            gameplayDeaths.clear();
            phase3aPending.clear();
            phase3aBound.clear();
            std::lock_guard lock(phase3aDrawMutex);
            phase3aDraws.clear();
        }
        phase3aEnabled = false;
        return;
    }
    phase3aEnabled = !phase3aStopped;
    if (poseTick % 12 == 0)
        std::erase_if(gameplayDeaths, [&](const auto& entry) {
            return Phase2FEntity(base, entry.first) != entry.second.entity;
        });
    phase3aCollectStock.store(phase3aEnabled && !phase3aStopped);

    for (auto it = phase3aBound.begin(); it != phase3aBound.end();)
    {
        const auto handle = it->first;
        const auto& tracked = it->second;
        if (Phase2FEntity(base, handle) != tracked.after.entity)
        {
            const auto epoch = CorpseSelectionEpoch(handle);
            RevokeCorpseSelection(handle);
            fprintf(file, "%u RETIRED h=%08X epoch=%llu tree=%08X freeObserved=%u\n", poseTick,
                    handle, (unsigned long long)epoch, tracked.after.tree, unsigned(tracked.treeFreed));
            fflush(file);
            phase3aPending.erase(handle);
            gameplayDeaths.erase(handle);
            {
                std::lock_guard lock(phase3aDrawMutex);
                phase3aDraws.erase(handle);
            }
            it = phase3aBound.erase(it);
            continue;
        }
        const unsigned elapsed = poseTick - tracked.tick;
        if (!tracked.treeFreed && !phase3aStopped && (elapsed <= 4 || elapsed == 12 || elapsed == 120))
        {
            const auto now = Phase2FReadCorpse(base, handle);
            if (!now.pose || !Phase2FSameOwner(tracked.after, now) || now.slots != tracked.after.slots)
            {
                char context[224];
                snprintf(context, sizeof(context),
                         "bound tick=%u entity=%08X pose=%u entityMatch=%u ownerMatch=%u slotsMatch=%u",
                         tracked.tick, tracked.after.entity, unsigned(now.pose != 0),
                         unsigned(now.entity == tracked.after.entity),
                         unsigned(Phase2FSameOwner(tracked.after, now)),
                         unsigned(now.slots == tracked.after.slots));
                ReportCorpseFailure(handle, tracked.after.entity, "ownership-mismatch", context);
                it = phase3aBound.erase(it);
                continue;
            }
            if (now.matrices != tracked.reference)
            {
                char context[160];
                snprintf(context, sizeof(context), "bound tick=%u entity=%08X changedBones=%u",
                         tracked.tick, tracked.after.entity,
                         bDiff(tracked.reference, now.matrices));
                ReportCorpseFailure(handle, tracked.after.entity, "pose-diverged", context);
                it = phase3aBound.erase(it);
                continue;
            }
        }
        ++it;
    }
    DrainCorpseFailureCleanup(file);
    if (!phase3aEnabled || phase3aStopped || poseTick % Phase3APoseInterval) return;
    const std::string_view campaign = BrutalAssets::Campaign();

    std::vector<uint32_t> visible;
    {
        std::lock_guard lock(phase3aDrawMutex);
        std::erase_if(phase3aDraws, [](const auto& entry) {
            return !entry.second.bound && poseTick - entry.second.lastStock > Phase3AMatureTicks * 3;
        });
        for (const auto& [handle, draw] : phase3aDraws)
            if (!draw.bound && poseTick - draw.lastStock <= Phase3ADrawAge)
                visible.push_back(handle);
    }
    std::erase_if(phase3aPending, [&](const auto& entry) {
        const auto entity = Phase2FEntity(base, entry.first);
        return !Phase2FDead(base, entity) || CorpseHandleBlocked(entry.first, entity);
    });
    // Order independent of render-thread insertion order. Bind at most one per game frame.
    std::sort(visible.begin(), visible.end());
    for (const auto handle : visible)
    {
        const auto entity = Phase2FEntity(base, handle);
        if (CorpseHandleBlocked(handle, entity))
        {
            phase3aPending.erase(handle);
            std::lock_guard lock(phase3aDrawMutex);
            phase3aDraws.erase(handle);
            continue;
        }
        if (!Phase2FDead(base, entity) || !Phase2FSupported(base, entity)) continue;
        const auto region = GameplayRegion(handle, entity);
        if (region == Region::None || (region == Region::Head && !Phase4HelmetReady(base, entity))) continue;
        auto& pending = phase3aPending.try_emplace(handle, Phase3ACandidate{poseTick}).first->second;
        if (pending.skipped || poseTick - pending.observedAt < Phase3AMatureTicks) continue;
        auto before = Phase2FReadCorpse(base, handle);
        if (!before.pose || !before.active || before.parts>4)
        {
            pending.stable = 0;
            continue;
        }
        if (!pending.previous.pose || !Phase2FSameOwner(pending.previous, before) ||
            pending.previous.matrices != before.matrices)
            pending.stable = 0;
        else ++pending.stable;
        pending.previous = before;
        if (pending.stable < Phase3AStableSamples) continue;

        const auto age = poseTick - pending.observedAt;
        if (phase3aBound.contains(handle))
        {
            phase3aPending.erase(handle);
            continue;
        }
        uint64_t selectionEpoch{};
        CorpseSelectionTable::BindResult bound{};
        {
            std::lock_guard lock(corpseSelectionMutex);
            bound = corpseSelections.Bind(handle, campaign, region, selectionEpoch, entity);
        }
        if (bound != CorpseSelectionTable::BindResult::Ok)
        {
            if (bound == CorpseSelectionTable::BindResult::Full && !pending.capacityLogged)
            {
                pending.capacityLogged = true;
                fprintf(file, "%u SELECTION-CAPACITY-FULL h=%08X capacity=%zu region=%s\n",
                        poseTick, handle, CorpseSelectionTable::MaxCorpses, RegionName(region));
                fflush(file);
            }
            if (bound == CorpseSelectionTable::BindResult::Blocked)
            {
                phase3aPending.erase(handle);
                std::lock_guard lock(phase3aDrawMutex);
                phase3aDraws.erase(handle);
            }
            continue;
        }
        phase3aBound.emplace(handle, Phase3ABound{poseTick, before, before.matrices});
        phase3aPending.erase(handle);
        {
            std::lock_guard lock(phase3aDrawMutex);
            auto& draw = phase3aDraws[handle];
            draw.bound = true;
            draw.reference = before.matrices;
        }
        fprintf(file, "%u REPLACED h=%08X corpseObservedTicks=%u coexisting=%zu gear=%08X helmet=%08X epoch=%llu\n",
                poseTick, handle, age, phase3aBound.size(), before.slots[1], before.slots[3],
                (unsigned long long)selectionEpoch);
        fflush(file);
        return;
    }
}

Wound MakeWound(const Hit& hit)
    {
        const V n = hit.normal;
        const V tangent = Unit(Cross(n, std::abs(n.z) < 0.9f ? V{0, 0, 1} : V{0, 1, 0}));
        const V bitangent = Cross(n, tangent);
        uint32_t seed = hit.handle ^ std::bit_cast<uint32_t>(hit.point.x);
        seed = std::rotl(seed, 11) ^ std::bit_cast<uint32_t>(hit.point.y);
        seed = std::rotl(seed, 11) ^ std::bit_cast<uint32_t>(hit.point.z);
        seed = (seed ^ (seed >> 16)) * 0x7feb352du;
        const float angle = (float(seed & 255) / 255.0f - 0.5f) * 1.8f;
        const float scale = 2.25f * (0.87f + float((seed >> 8) & 255) / 255.0f * 0.26f);
        const float c = std::cos(angle), s = std::sin(angle);
        return {hit.tag, hit.point + n * SurfaceOffset,
                (tangent * c + bitangent * s) * (1.85f * scale),
                (bitangent * c - tangent * s) * (1.65f * scale)};
    }
}

#include "character_decals.inc"

Hit BeforeDamage(PPCContext& ctx, uint8_t* base)
{
    if (ctx.lr != BulletDamageReturn || !Settings::EnemyWoundsEnabled() ||
        Coop::GetMode() != Coop::Mode::Off || ctx.r8.s32 <= 0 ||
        (ctx.r10.u32 != 1 && ctx.r10.u32 != 2)) return {};

    const uint32_t entity = ctx.r3.u32, trace = ctx.r7.u32;
    const uint32_t location = Guest::Read32(base, ctx.r1.u32 + 84);
    if ((location != 4 && location != 5) || !Pointer(entity) || !Pointer(trace)) return {};

    const uint32_t clients = Guest::Read32(base, Clients);
    const uint32_t player = Pointer(clients) ? Guest::Read32(base, clients + 4) : 0;
    const uint32_t enemyTeam = Team(base, entity), playerTeam = Team(base, player);
    if (!enemyTeam || !playerTeam || enemyTeam == playerTeam) return {};

    Hit hit;
    hit.handle = Guest::Read32(base, entity + 500);
    hit.model = Guest::Read32(base, entity + 508);
    hit.actor = Guest::Read32(base, entity + 532);
    hit.health = int32_t(Guest::Read32(base, entity + 776));
    if (!Pointer(hit.model) || !Pointer(hit.actor) || hit.health <= 0 ||
        ResolveOwner(base, hit.handle, hit.model, hit.actor) != entity)
        return {};

    const V position = ReadVector(base, trace), normal = ReadVector(base, trace + TraceNormal);
    const float length = Dot(normal, normal);
    if (!Finite(position) || !Finite(normal) || length < 0.8f || length > 1.2f) return {};

    hit.tag = TorsoTag(ctx, base, location == 4);
    Pose pose;
    if (!ReadPose(ctx, base, entity, hit.tag, pose)) return {};
    const V offset = position - pose.origin;
    if (Dot(offset, offset) > 22.0f * 22.0f) return {};

    hit.point = pose.LocalVector(offset);
    hit.normal = Unit(pose.LocalVector(normal));
    return hit;
}

void AfterDamage(uint8_t* base, const Hit& hit)
{
    if (hit.handle) CharacterDecals::Capture(base,hit);
}

void Update(PPCContext& ctx, uint8_t* base)
{
    ++poseTick;
    const std::string_view level = Modules::LoadedName();
    inSupportedMap = BrutalAssets::Supports(level);
    stockModelCount = BrutalAssets::StockCount(level);
    BrutalAssets::NoteCampaign(level);
    Phase3AFrame(ctx, base);
    CharacterDecals::UpdateSurface(ctx,base);
}

void Clear()
{
    CharacterDecals::ClearSurface();
    if (FILE* file = Phase3ALog())
    {
        size_t draws{};
        {
            std::lock_guard lock(phase3aDrawMutex);
            draws = phase3aDraws.size();
        }
        fprintf(file, "%u CLEAR bound=%zu pending=%zu draws=%zu gameplay=%zu\n",
                poseTick, phase3aBound.size(), phase3aPending.size(), draws, gameplayDeaths.size());
        fflush(file);
    }
    RevokeAllCorpseSelections();
    ClearCorpseFailures();
    phase3aCollectStock.store(false);
    phase3aEnabled = false;
    gameplayDeaths.clear();
    phase3aPending.clear();
    phase3aBound.clear();
    {
        std::lock_guard lock(phase3aDrawMutex);
        phase3aDraws.clear();
    }
    ResetBrutalDrawPackets();
}

int Append(Blood::WorldVertex* output,int capacity)
{
    return CharacterDecals::AppendSurface(output,capacity);
}
}
extern "C" PPC_FUNC(__imp__sub_823E5828);
PPC_FUNC(sub_823E5828)
{
    if (!EnemyWounds::phase3aEnabled || !Settings::DismembermentEnabled())
    {
        __imp__sub_823E5828(ctx, base);
        return;
    }
    const auto victim = ctx.r3.u32;
    const auto handle = EnemyWounds::Pointer(victim) ? Guest::Read32(base,victim+500) : 0;
    EnemyWounds::ObserveGameplayDeath(ctx, base);
    __imp__sub_823E5828(ctx, base);
    using namespace EnemyWounds;
    if (GameplayRegion(handle, victim) != Region::None) {
        const auto component = Phase2FEntity(base,handle)==victim ? ReadGameplayWord(base,victim+520) : 0;
        const auto sim = Pointer(component) && ReadGameplayWord(base,component)==victim ?
            ReadGameplayWord(base,component+1384) : 0;
        if (!Pointer(sim)) gameplayDeaths.erase(handle);
        if (auto* file=Phase3ALog()) {
            fprintf(file,"%u NATIVE-PHYSICS h=%08X component=%08X sim=%08X eligible=%u\n",
                    poseTick,handle,component,sim,unsigned(Pointer(sim)));
            fflush(file);
        }
    }
}

extern "C" void CorpseTreeFree(uint8_t* base, uint32_t tree, uint32_t)
{
    EnemyWounds::Phase3ATreeFree(base, tree);
}

thread_local CapturedActor captureActor;

namespace EnemyWounds
{
namespace
{
struct AssetActor { unsigned tick; uint32_t entity, handle, model, tree, owner; unsigned type, bones; };
thread_local AssetActor actorDraw{};
struct DChoice{
 unsigned mesh{},part{},index{},placement{},lod{},role{},alias{},registry{},skeleton{},valid{},check{},eligible{},palette{},record{},nsub{},anSub{};
};
thread_local DChoice dNow;
unsigned DrawSlot(unsigned role) { return role==1?0:role==3?3:2; }

bool DRegistry(const uint8_t* base,DChoice& d){
 const auto mgr=ReadWord(base,0x82A2AB68);
 if(!Pointer(mgr)||!d.role||!d.lod)return false;
 char label[32]{};
 const auto c=d.role==1?'b':'h';
 snprintf(label,sizeof(label),"br_mesh_%c%u.brutal_pnz_%c%u",c,d.lod,c,d.lod);
 for(unsigned bank=0;bank<13;++bank){
  const auto reg=ReadWord(base,mgr+52+bank*4);
  if(!Pointer(reg)||ReadWord(base,reg)!=0x49494253u)continue;
  const auto rows=ReadWord(base,reg+12);
  if(!Pointer(rows))continue;
  const auto count=ReadWord(base,rows+120),list=ReadWord(base,rows+124);
  const unsigned stockCount=stockModelCount;
  if(count!=stockCount+6||!Pointer(list))continue;
  unsigned hit=0,alias=0,stock=0;
  for(unsigned i=0;i<count;i++){
   auto row=list+i*8;
   if(ReadWord(base,row+4)==d.mesh) {
       ++stock;
       if(d.role==3) d.record=row;
   }
   if(d.role==3) continue;
   if(i<stockCount)continue;
   auto name=ReadWord(base,row);
   if(Pointer(name)&&!memcmp(base+name,label,strlen(label)+1)){
    ++hit;alias=ReadWord(base,row+4);d.record=row;
   }
  }
  if(d.role==3) {
      if(stock!=1) continue;
      d.registry=reg;
      d.skeleton=ReadWord(base,d.mesh+16);
      d.nsub=ReadWord(base,d.mesh+8);
      return Pointer(d.skeleton)&&ReadWord(base,d.skeleton+4)==92&&d.nsub==1&&Pointer(ReadWord(base,d.mesh+12));
  }
  if(hit!=1||stock!=1||!Pointer(alias)||alias==d.mesh)continue;
  d.alias=alias; d.registry=reg;
  auto name=ReadWord(base,alias);
  if(!Pointer(name)||memcmp(base+name+4,label,strlen(label)))return false;
  d.skeleton=ReadWord(base,alias+16);
  d.nsub=ReadWord(base,d.mesh+8);d.anSub=ReadWord(base,alias+8);
  return Pointer(d.skeleton)&&ReadWord(base,d.mesh+16)==d.skeleton&&ReadWord(base,d.skeleton+4)==92&&
    d.nsub&&d.nsub==d.anSub&&Pointer(ReadWord(base,alias+12));
 }
 return false;
}

bool Phase4HelmetReady(const uint8_t* base, uint32_t entity)
{
    const auto slot=Coop::ModelSlot(base,entity,3);
    if(!Pointer(slot)) return false;
    const auto slotName=Coop::ResName(base,slot);
    if(slotName!=Phase4StockHelmet && slotName!=Phase4StockHelmetMace2 &&
       std::find(Phase4StockHelmetsFallsh.begin(),Phase4StockHelmetsFallsh.end(),slotName)==Phase4StockHelmetsFallsh.end() &&
       std::find(Phase4StockHelmetsFuelplnt.begin(),Phase4StockHelmetsFuelplnt.end(),slotName)==Phase4StockHelmetsFuelplnt.end() &&
       std::find(Phase4StockHelmetsNightd.begin(),Phase4StockHelmetsNightd.end(),slotName)==Phase4StockHelmetsNightd.end() &&
       std::find(Phase4StockHelmetsForest.begin(),Phase4StockHelmetsForest.end(),slotName)==Phase4StockHelmetsForest.end() &&
       std::find(Phase4StockHelmetsHostage.begin(),Phase4StockHelmetsHostage.end(),slotName)==Phase4StockHelmetsHostage.end()) return false;
    for(unsigned i=0;i<3;++i) {
        const auto place=ReadWord(base,slot+0x58+16*i);
        const auto table=Pointer(place)?ReadWord(base,place+44):0;
        const auto mesh=Pointer(table)?ReadWord(base,table):0;
        if(!Pointer(mesh)) return false;
        DChoice choice{};
        choice.role=3;
        choice.lod=i+2;
        choice.mesh=mesh;
        if(!DRegistry(base,choice)) return false;
    }
    return true;
}

DChoice DSubmit(const uint8_t* base,unsigned mesh,unsigned caller,unsigned placement){
 DChoice d{};
 auto& a=actorDraw;
 if(!a.handle||!Pointer(mesh))return d;
 d.mesh=mesh;d.part=caller;d.placement=placement;d.palette=ReadWord(base,a.model+112)+48;
 d.eligible=Phase2FSupported(base,a.entity)&&Phase2FDead(base,a.entity)&&a.owner==a.handle&&Phase2FEntity(base,a.handle)==a.entity&&a.bones==92;
 unsigned matches=0;
 for(unsigned role=1;role<=3;++role){
   auto slot=Coop::ModelSlot(base,a.entity,DrawSlot(role));
   if(role==3 && (!inSupportedMap ||
       (Coop::ResName(base,slot)!=Phase4StockHelmet && Coop::ResName(base,slot)!=Phase4StockHelmetMace2 &&
        std::find(Phase4StockHelmetsFallsh.begin(),Phase4StockHelmetsFallsh.end(),Coop::ResName(base,slot))==Phase4StockHelmetsFallsh.end() &&
         std::find(Phase4StockHelmetsFuelplnt.begin(),Phase4StockHelmetsFuelplnt.end(),Coop::ResName(base,slot))==Phase4StockHelmetsFuelplnt.end() &&
         std::find(Phase4StockHelmetsNightd.begin(),Phase4StockHelmetsNightd.end(),Coop::ResName(base,slot))==Phase4StockHelmetsNightd.end() &&
         std::find(Phase4StockHelmetsForest.begin(),Phase4StockHelmetsForest.end(),Coop::ResName(base,slot))==Phase4StockHelmetsForest.end() &&
         std::find(Phase4StockHelmetsHostage.begin(),Phase4StockHelmetsHostage.end(),Coop::ResName(base,slot))==Phase4StockHelmetsHostage.end()))) continue;
   if(!Pointer(slot))continue;
   for(unsigned i=0;i<3;i++){
     auto place=ReadWord(base,slot+0x58+16*i);
     if(!Pointer(place))continue;
     auto tab=ReadWord(base,place+44);
     if(!Pointer(tab)||ReadWord(base,tab)!=mesh)continue;
     ++matches;d.role=role;d.lod=i+2;d.index=place;
   }
 }
 if(matches!=1){d.role=0;d.lod=0;}
 if(d.eligible&&d.role) {
     d.valid=DRegistry(base,d);
 }
 return d;
}

struct AssetDraw { AssetActor actor; uint32_t command, submesh, indices; std::shared_ptr<Phase2FMatrices> palette; unsigned mesh,slot,storage,queue,count,diff,source; DChoice choice; CapturedActor capture; std::array<uint32_t,4> sent{}; unsigned emittedAt{}; };
std::mutex assetDrawMutex; unsigned observationPresent{};
std::unordered_map<uint64_t, AssetDraw> drawCommands; std::unordered_map<uint32_t, AssetDraw> nativePackets;
struct DepthPacket
{
    AssetDraw draw;
    std::array<uint32_t, 4> tail;
};
std::unordered_map<uint32_t, DepthPacket> depthPackets;
thread_local AssetDraw drawingAsset{};


unsigned CompanionLod(uint32_t indices)
{
    switch (indices)
    {
        case 7995: case 9258: return 2;
        case 1704: case 1998: return 3;
        case 864: case 1026: return 4;
        default: return 0;
    }
}
unsigned AssetLod(uint32_t indices)
{
    switch (indices)
    {
        case 9486: case 10104: return 2;
        case 2544: case 2634: return 3;
        case 876: case 918: return 4;
        default: return 0;
    }
}
}
}

thread_local uint32_t cMesh{};
extern "C" PPC_FUNC(__imp__sub_8214D140);
PPC_FUNC(sub_8214D140){
    const auto old=cMesh;
    cMesh=ctx.r3.u32;
    using namespace EnemyWounds;
    auto oldD=dNow;
    dNow=DSubmit(base,cMesh,uint32_t(ctx.lr),ctx.lr==0x82428028?ctx.r29.u32:ctx.lr==0x8242D7BC?ctx.r20.u32:0);
    __imp__sub_8214D140(ctx,base);
    dNow=oldD;
    cMesh=old;
}
extern "C" PPC_FUNC(__imp__sub_8242D080);
PPC_FUNC(sub_8242D080)
{
    using namespace EnemyWounds;
    if (!phase3aCollectStock.load() && !CharacterDecals::HasSurfaceOwners())
    {
        __imp__sub_8242D080(ctx,base);
        return;
    }
    const auto previous = actorDraw;
    auto oldChoice=dNow;dNow={};actorDraw={};
    const auto model = ctx.r3.u32, entity = ctx.r4.u32;
    if (Pointer(model) && Pointer(entity) && model == ReadWord(base,entity+508) && (inSupportedMap && Phase2FSupported(base,entity)) && (base[entity]==11 || base[entity]==13) && Phase2FBody(base,entity)<Phase2FStockBodies.size())
    {
        const auto tree = ReadWord(base,entity+552);
        actorDraw = {poseTick, entity, ReadWord(base,entity+500), model, tree,
                     Pointer(tree)?ReadWord(base,tree+12):0, base[entity],base[model+171]};
    }

    __imp__sub_8242D080(ctx,base);
    dNow=oldChoice;actorDraw = previous;
}

extern "C" void FirstCorpseNativeDraw(uint8_t* base, uint32_t command, uint32_t submesh,
                                      uint32_t method, uint32_t, bool emitted)
{
    using namespace EnemyWounds;
    if(emitted||!actorDraw.handle||!Pointer(submesh)||!Pointer(command))return;
    if(method!=0x82145088)return;
    const auto indices = ReadWord(base, submesh+0x58);
    if (!AssetLod(indices) && !CompanionLod(indices) && !dNow.role) return;
    std::lock_guard lock(assetDrawMutex);
    if (drawCommands.size() > 8192) drawCommands.clear();
    auto& a=actorDraw;
    const auto skin=ReadWord(base,command+136);
    const auto queue=Pointer(skin)?ReadWord(base,skin+8):0;
    const auto count=Pointer(skin)?ReadWord(base,skin+4):0;
    const auto storage=ReadWord(base,a.model+112);
    const auto src=storage+48;
    const auto slot=Coop::ModelSlot(base,a.entity,DrawSlot(dNow.role));
    unsigned diff=999;
    if(Pointer(queue) && Pointer(storage) && count==92 && a.bones>=92 && !base[a.model+104]){
        Phase2FMatrices x,y;
        memcpy(x.data(),base+src,x.size());memcpy(y.data(),base+queue,y.size());
        diff=bDiff(x,y);
    }
    const auto mesh=ReadWord(base,command+128);
    drawCommands[(uint64_t(command)<<32)|submesh]={a,command,submesh,indices,{},mesh,slot,src,queue,count,diff,cMesh,dNow,{}};
    auto& recorded=drawCommands[(uint64_t(command)<<32)|submesh].capture;
    if((dNow.valid || (a.handle==a.owner &&
        CharacterDecals::SurfaceRequested(a.handle,dNow.role,dNow.lod,indices))) && diff==0){
        recorded={a.handle,a.tick,dNow.lod,dNow.role,0,0,indices,mesh,submesh,dNow.alias,slot};
        recorded.entity=a.entity;
        {
            std::lock_guard lock(corpseSelectionMutex);
            uint64_t epoch{};
            Region region{};
            if (!corpseSelections.Blocked(a.handle, a.entity) &&
                corpseSelections.Lookup(a.handle, epoch, region))
            {
                recorded.selectionEpoch = epoch;
                recorded.region = region;
            }
        }
        memcpy(recorded.palette,base+queue,sizeof recorded.palette);
        const auto vertex=ReadWord(base,submesh+0x60);
        if(Pointer(vertex)){
            const auto elements=ReadWord(base,vertex+4);
            if(Pointer(elements)){
                memcpy(recorded.declaration,base+vertex,4);
                for(unsigned i=0;i<32;++i){
                    memcpy(recorded.declaration+4+12*i,base+elements+12*i,12);
                    recorded.declarationWords=1+3*(i+1);
                    if(Guest::Read16(base,elements+12*i)==255)break;
                }
            }
        }

    }

}

extern "C" PPC_FUNC(__imp__sub_82143F70);
PPC_FUNC(sub_82143F70)
{
    using namespace EnemyWounds;
    const auto previous = drawingAsset;
    drawingAsset={};
    const auto node = ctx.r3.u32;
    if (Pointer(node))
    {
        std::lock_guard lock(assetDrawMutex);
        const auto item = drawCommands.find((uint64_t(ReadWord(base,node+12))<<32)|ReadWord(base,node+16));
        if (item != drawCommands.end() && item->second.submesh == ReadWord(base,node+16) &&
            poseTick-item->second.actor.tick < 13) drawingAsset = item->second;
        else drawingAsset = {};
    }
    auto& d=drawingAsset.choice;
    if(drawingAsset.actor.handle && d.valid){
        auto check=d;
        d.check=DRegistry(base,check)&&check.registry==d.registry&&check.alias==d.alias&&check.record==d.record&&check.skeleton==d.skeleton&&
         ReadWord(base,drawingAsset.command+128)==d.mesh&&drawingAsset.source==d.mesh;
    }
    __imp__sub_82143F70(ctx,base);
    drawingAsset = previous;
}

extern "C" void CorpseDrawPacket(uint8_t* base, uint32_t device, uint32_t before, uint32_t)
{
    using namespace EnemyWounds;
    if (!drawingAsset.actor.handle) return;
    const auto after = ReadWord(base,device+40);
    if (after == before || !Pointer(after)) return;
    std::lock_guard lock(assetDrawMutex);
    if (nativePackets.size() > 1024) nativePackets.clear();
    auto& d=drawingAsset.choice;
    const auto& a = drawingAsset.actor;
    const char* validationFailure = "packet-validation-failed";
    if(d.check){
        if (Phase2FEntity(base, a.handle) != a.entity) validationFailure = "handle-entity-mismatch";
        else if (!Phase2FDead(base, a.entity)) validationFailure = "entity-not-dead";
        else if (ReadWord(base, a.entity + 508) != a.model) validationFailure = "model-mismatch";
        else if (ReadWord(base, a.entity + 552) != a.tree || !Pointer(a.tree)) validationFailure = "tree-mismatch";
        else if (ReadWord(base, a.tree + 12) != a.handle) validationFailure = "tree-owner-mismatch";
        else if (!Phase2FSupported(base, a.entity)) validationFailure = "unsupported-entity";
        else if (Coop::ModelSlot(base, a.entity, DrawSlot(d.role)) != drawingAsset.slot)
            validationFailure = "attachment-slot-mismatch";
        else validationFailure = nullptr;
        if (validationFailure) d.check = 0;
    }
    if(d.check){
        auto check=d;
        if (DRegistry(base,check)&&check.registry==d.registry&&check.alias==d.alias&&check.record==d.record&&check.skeleton==d.skeleton&&
            ReadWord(base,drawingAsset.command+128)==d.mesh)
            d.check=2;
        else
        {
            d.check=0;
            validationFailure="registry-or-mesh-mismatch";
        }
    }
    const auto address = Guest::GpuOffset(after);
    depthPackets.erase(address);
    {
        bool selected = false;
        bool blocked = false;
        {
            std::lock_guard selectionLock(corpseSelectionMutex);
            selected = corpseSelections.IsSelected(a.handle);
            blocked = corpseSelections.Blocked(a.handle, a.entity);
        }
        if (selected && !blocked && (address < 12 || (d.role && (d.check != 2 || !drawingAsset.capture.handle))))
        {
            const char* reason = validationFailure ? validationFailure : "packet-validation-failed";
            if (address < 12) reason = "invalid-packet-address";
            else if (!drawingAsset.capture.handle && !validationFailure)
                reason = (drawingAsset.diff > 0 && drawingAsset.diff < 999) ? "pose-diverged"
                                                                            : "missing-capture";
            char context[256];
            snprintf(context, sizeof(context),
                     "packet=%08X tick=%u lod=%u part=%u stock=%u role=%u check=%u diff=%u capture=%08X",
                     address, a.tick, d.lod, d.part, drawingAsset.indices, d.role, d.check,
                     drawingAsset.diff, drawingAsset.capture.handle);
            if (nativePackets.erase(address))
            {
                static unsigned overwrites=0;
                if(overwrites++<12) fprintf(PoseLog(),"I1-OVERWRITE addr=%08X\n",address);
            }
            ReportCorpseFailure(a.handle, a.entity, reason, context);
            return;
        }
        if(nativePackets.erase(address)){
            static unsigned overwrites=0;
            if(overwrites++<12) fprintf(PoseLog(),"I1-OVERWRITE addr=%08X\n",address);
        }
        if(!drawingAsset.capture.handle || address<12) return;
        drawingAsset.emittedAt=observationPresent;
        static unsigned sent=0;
        if(sent++<20) fprintf(PoseLog(),"I1-SENT h=%08X addr=%08X\n",drawingAsset.actor.handle,address);
        for(unsigned i=0;i<4;i++) drawingAsset.sent[i]=Guest::Read32(base,address-4*i);
    }
    nativePackets[address] = drawingAsset;
}

extern "C" void CorpseDecodedPacket(uint32_t last, uint32_t mode, uint32_t opcode, uint32_t mask)
{
    captureActor={};
    using namespace EnemyWounds;
    if (!phase3aCollectStock.load() && !CharacterDecals::HasSurfaceOwners()) return;
    std::lock_guard lock(assetDrawMutex);
    const auto address = Guest::GpuOffset(last);
    const auto pass = mode & 7;
    const auto tail = [&] {
        std::array<uint32_t, 4> words{};
        for (unsigned i = 0; i < words.size(); ++i)
            words[i] = Guest::Read32(Guest::Base, address - 4 * i);
        return words;
    };
    AssetDraw event{};
    if (const auto item = nativePackets.find(address); item != nativePackets.end())
    {
        event = std::move(item->second);
        nativePackets.erase(item);
        // The depth prepass can decode the same indirect packet again under
        // color mode. Keep only selected-packet identity, for this present.
        if(address<12 || event.sent!=tail()){
            static unsigned misses=0;
            if(misses++<20) fprintf(PoseLog(),"I1-REJECT packet=%08X\n",address);
            if (CorpseSelected(event.actor.handle))
            {
                char context[224];
                snprintf(context, sizeof(context),
                         "packet=%08X addressValid=%u sentMatch=%u tick=%u lod=%u part=%u stock=%u role=%u check=%u",
                         address, unsigned(address >= 12), unsigned(event.sent == tail()),
                         event.actor.tick, event.choice.lod, event.choice.part, event.indices,
                         event.choice.role, event.choice.check);
                ReportCorpseFailure(event.actor.handle, event.actor.entity,
                                    address < 12 ? "stale-capture-address" : "stale-capture-tail",
                                    context);
            }
            return;
        }
        if ((event.choice.check==2 || CharacterDecals::SurfaceRequested(event.actor.handle,event.choice.role,event.choice.lod,event.indices) || CorpseSelected(event.actor.handle)) && pass == 5 && mask && event.capture.handle)
            depthPackets.insert_or_assign(address, DepthPacket{event, tail()});
    }
    else if (pass == 4)
    {
        const auto item = depthPackets.find(address);
        if (item == depthPackets.end()) return;
        const bool eligible = item->second.draw.choice.check==2 || CharacterDecals::SurfaceRequested(item->second.draw.actor.handle,item->second.draw.choice.role,item->second.draw.choice.lod,item->second.draw.indices) || CorpseSelected(item->second.draw.actor.handle);
        const bool tailMatches = item->second.tail == tail();
        const bool same = eligible && tailMatches;
        if (!same && !tailMatches && CorpseSelected(item->second.draw.actor.handle))
        {
            char context[224];
            snprintf(context, sizeof(context),
                     "packet=%08X depth=1 tick=%u lod=%u part=%u stock=%u role=%u check=%u",
                     address, item->second.draw.actor.tick, item->second.draw.choice.lod,
                     item->second.draw.choice.part, item->second.draw.indices,
                     item->second.draw.choice.role, item->second.draw.choice.check);
            ReportCorpseFailure(item->second.draw.actor.handle, item->second.draw.actor.entity,
                                "stale-depth-capture", context);
        }
        if (same) event = std::move(item->second.draw);
        depthPackets.erase(item);
        if (!same) return;
    }
    else return;
    const auto& a=event.actor;
    const auto& d=event.choice;
    if (pass==4 && a.owner==a.handle && event.diff==0 && event.capture.handle &&
        CharacterDecals::SurfaceRequested(a.handle,d.role,d.lod,event.indices))
        CharacterDecals::ReportSurfaceDraw(a.handle,a.tick,d.lod);
    bool selected = false;
    bool blocked = false;
    {
        std::lock_guard selectionLock(corpseSelectionMutex);
        selected = corpseSelections.IsSelected(a.handle);
        blocked = corpseSelections.Blocked(a.handle, a.entity);
    }
    if (selected && d.role && (d.check != 2 || !event.capture.handle))
    {
        const char* reason = !event.capture.handle ? "missing-capture" : "packet-validation-failed";
        char context[256];
        snprintf(context, sizeof(context),
                 "packet=%08X tick=%u lod=%u part=%u stock=%u role=%u check=%u mode=%u mask=%u capture=%08X",
                 address, a.tick, d.lod, d.part, event.indices, d.role, d.check, mode & 7, mask,
                 event.capture.handle);
        ReportCorpseFailure(a.handle, a.entity, reason, context);
        selected = false;
        blocked = true;
    }
    if(d.check==2 && event.capture.handle){
        if (!blocked && (mode & 7) == 4 && event.choice.role == 1 && a.type == 13 && phase3aCollectStock.load())
        {
            std::lock_guard drawLock(phase3aDrawMutex);
            phase3aDraws[a.handle].lastStock = a.tick;
        }
        if (selected && !blocked) captureActor=event.capture;
        if (captureActor.handle) {
            captureActor.mode=mode&7;
            captureActor.mask=mask;
        }
    }
}


void ResetBrutalDrawPackets()
{
    using namespace EnemyWounds;
    std::lock_guard lock(assetDrawMutex);
    drawCommands.clear();
    nativePackets.clear();
    depthPackets.clear();
}

void ClearBrutalDrawPackets()
{
    using namespace EnemyWounds;
    std::lock_guard lock(assetDrawMutex);
    depthPackets.clear();
    ++observationPresent;
    std::erase_if(nativePackets, [](const auto& pair) {
        return observationPresent - pair.second.emittedAt > 2;
    });
}
#endif
