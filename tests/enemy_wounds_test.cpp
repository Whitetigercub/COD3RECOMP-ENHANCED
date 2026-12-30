#include <Windows.h>
#include <cassert>
#include <cstdio>

#include "../CoD3Host/enemy_wounds.cpp"

namespace
{
    constexpr uint32_t Entity = 0x40010000, Model = 0x40020000, Actor = 0x40030000;
    constexpr uint32_t Stack = 0x40040000, Trace = 0x40050000, ScratchMemory = 0x40060000;
    constexpr uint32_t ClientArray = 0x40080000, Player = 0x40090000;
    constexpr uint32_t EnemySentient = 0x400A0000, PlayerSentient = 0x400B0000;
    constexpr uint32_t Handle = (7u << 14) | 12;
    constexpr uint32_t HandleEntry = 0x82A2DCD0 + 12 * 8;
    constexpr uint32_t SecondEntity = Entity + 0x1000, SecondHandle = (3u << 14) | 13;
    constexpr uint32_t ThirdHandle = (2u << 14) | 14;
    constexpr uint32_t Tree = 0x400C0000, OtherTree = 0x400D0000;
    bool enabled = false;
    Coop::Mode mode = Coop::Mode::Off;
    bool rotated = false, poseValid = true, skewed = false;
    int poseReads = 0;

    void Page(uint64_t address)
    {
        auto* page = Guest::Base + (address & ~0xFFFull);
        assert(VirtualAlloc(page, 0x1000, MEM_COMMIT, PAGE_READWRITE) == page);
    }

    void Word(uint32_t address, uint32_t value) { Guest::Write32(Guest::Base, address, value); }
    void Float(uint32_t address, float value) { Word(address, std::bit_cast<uint32_t>(value)); }
    void Vector(uint32_t address, BloodMath::V v)
    {
        Float(address, v.x);
        Float(address + 4, v.y);
        Float(address + 8, v.z);
    }

    PPC_FUNC(FakeIntern) { ctx.r3.u32 = ctx.r3.u32 == 0x8206921C ? 5 : 6; }
    PPC_FUNC(FakePose)
    {
        ++poseReads;
        if (!poseValid) return; // Simulate native success without an output matrix.
        Vector(ctx.r5.u32, rotated ? BloodMath::V{0, 1, 0} : BloodMath::V{skewed ? 1.03f : 1.0f, 0, 0});
        Vector(ctx.r5.u32 + 16, rotated ? BloodMath::V{-1, 0, 0} : BloodMath::V{skewed ? .05f : 0.0f, 1, 0});
        Vector(ctx.r5.u32 + 32, {0, 0, 1});
        Vector(ctx.r5.u32 + 48, rotated ? BloodMath::V{10, 20, 30} : BloodMath::V{0, 0, 0});
        ctx.r3.u32 = 1;
    }

    void Bind(uint32_t guest, PPCFunc* fn)
    {
        const uint64_t address = Guest::FuncTableBase + uint64_t(guest - PPC_CODE_BASE) * 2;
        Page(address);
        *reinterpret_cast<PPCFunc**>(Guest::Base + address) = fn;
    }

    void CheckCenter(const Blood::WorldVertex* verts, BloodMath::V expected)
    {
        BloodMath::V center;
        for (int i = 0; i < 6; ++i) center = center + BloodMath::V{verts[i].x, verts[i].y, verts[i].z};
        center = center * (1.0f / 6.0f);
        const auto delta = center - expected;
        assert(BloodMath::Dot(delta, delta) < 0.0001f);
    }
}

bool Settings::EnemyWoundsEnabled() { return enabled; }
bool Settings::DismembermentEnabled() { return false; }
Settings::Values Settings::Get()
{
    Settings::Values settings;
    settings.enemyWounds = enabled;
    return settings;
}
bool BrutalAssets::Ready() { return false; }
bool BrutalAssets::Supports(std::string_view) { return false; }
unsigned BrutalAssets::StockCount(std::string_view) { return 0; }
void BrutalAssets::NoteCampaign(std::string_view) {}
std::string_view BrutalAssets::Campaign() { return {}; }
std::filesystem::path BrutalAssets::PayloadFor(std::string_view, std::string_view) { return {}; }
std::filesystem::path BrutalAssets::Payload(std::string_view) { return {}; }
const char* Modules::LoadedName() { return ""; }
uint32_t Coop::ModelSlot(const uint8_t*, uint32_t, int) { return 0; }
std::string Coop::ResName(const uint8_t*, uint32_t) { return {}; }
extern "C" PPC_FUNC(__imp__sub_823E5828) {}
extern "C" PPC_FUNC(__imp__sub_8214D140) {}
extern "C" PPC_FUNC(__imp__sub_8242D080) {}
extern "C" PPC_FUNC(__imp__sub_82143F70) {}
Coop::Mode Coop::GetMode() { return mode; }
bool Overlay::IsOpen() { return false; }
namespace Guest
{
    uint8_t* Base = nullptr;
    PPCFunc* LookupModule(uint32_t) { return nullptr; }
    uint32_t AllocatePhysical(uint32_t)
    {
        Page(ScratchMemory + 0xE000);
        Page(ScratchMemory + 0xF000);
        return ScratchMemory;
    }
}

int main()
{
    using namespace EnemyWounds;
    Guest::Base = static_cast<uint8_t*>(VirtualAlloc(nullptr, 0xC0000000ull, MEM_RESERVE, PAGE_NOACCESS));
    assert(Guest::Base);
    for (uint32_t page : {Entity, SecondEntity, Stack, Trace, ClientArray, Player, EnemySentient,
                          PlayerSentient, HandleEntry, 0x82A2AB40u, Tree, OtherTree}) Page(page);
    Bind(0x820CEBB8, FakeIntern);
    Bind(0x8254EC98, FakePose);
    Word(HandleEntry, Entity);
    Word(HandleEntry + 4, 7);
    Word(Entity + 500, Handle);
    Word(Entity + 508, Model);
    Word(Entity + 532, Actor);
    Word(Entity + 536, EnemySentient);
    Word(Entity + 776, 120);
    Word(EnemySentient + 4, 1);
    Word(0x82A2AB40, ClientArray);
    Word(ClientArray + 4, Player);
    Word(Player + 536, PlayerSentient);
    Word(PlayerSentient + 4, 2);
    Word(Stack + 84, 4);
    Vector(Trace, {5, 2, 0});
    Vector(Trace + 16, {1, 0, 0});

    PPCContext ctx{};
    ctx.lr = 0x82565D14;
    ctx.r1.u32 = Stack;
    ctx.r3.u32 = Entity;
    ctx.r7.u32 = Trace;
    ctx.r8.s32 = 20;
    ctx.r10.u32 = 1;
    auto* base = Guest::Base;
    assert(!BeforeDamage(ctx, base).handle);
    enabled = true;
    mode = Coop::Mode::Host;
    assert(!BeforeDamage(ctx, base).handle);
    mode = Coop::Mode::Off;
    const auto first = BeforeDamage(ctx, base);
    assert(first.handle == Handle);
    AfterDamage(base, first);
    Update(ctx, base);
    Blood::WorldVertex verts[MaxVertices]{};
    assert(Append(verts, 12) == 0); // No confirmed health loss.

    Word(Entity + 776, 100);
    AfterDamage(base, first);
    Update(ctx, base);
    assert(Append(verts, 5) == 0);
    assert(Append(verts, 12) == 6);
    CheckCenter(verts, {5.20f, 2, 0});
    skewed = true;
    Update(ctx, base);
    assert(Append(verts, 12) == 6);
    CheckCenter(verts, {5.20f, 2, 0});
    rotated = true;
    Update(ctx, base);
    assert(Append(verts, 12) == 6);
    CheckCenter(verts, {8, 25.20f, 30});

    auto record = [&](uint32_t entity, BloodMath::V position, int health, uint32_t location = 4) {
        ctx.r3.u32 = entity;
        Word(Stack + 84, location);
        Vector(Trace, position);
        const auto hit = BeforeDamage(ctx, base);
        assert(hit.handle);
        Word(entity + 776, health);
        AfterDamage(base, hit);
    };
    record(Entity, {7, 26, 30}, 80);
    record(Entity, {7, 26, 34}, 60, 5);
    poseReads = 0;
    Update(ctx, base);
    assert(poseReads == 2);
    assert(Append(verts, MaxVertices) == 18);
    assert(Append(verts, 16) == 12);
    CheckCenter(verts, {8, 25.20f, 30});
    CheckCenter(verts + 6, {7.20f, 26, 30});
    CheckCenter(verts + 12, {7.20f, 26, 34});
    assert((verts[0].mask >> 16) == BloodMask::WoundLayer + 1);

    record(Entity, {7, 26, 36}, 40, 5);
    record(Entity, {7, 26, 38}, 30, 5);
    poseReads = 0;
    Update(ctx, base);
    assert(poseReads == 2);
    assert(Append(verts, MaxVertices) == 30);
    CheckCenter(verts, {8, 25.20f, 30});
    CheckCenter(verts + 24, {7.20f, 26, 38});

    record(Entity, {7, 26, 40}, 25);
    Update(ctx, base);
    assert(Append(verts, MaxVertices) == 30);
    CheckCenter(verts, {7.20f, 26, 30});
    CheckCenter(verts + 6, {7.20f, 26, 34});
    CheckCenter(verts + 12, {7.20f, 26, 36});
    CheckCenter(verts + 18, {7.20f, 26, 38});
    CheckCenter(verts + 24, {7.20f, 26, 40});

    Word(HandleEntry + 8, SecondEntity);
    Word(HandleEntry + 12, 3);
    Word(SecondEntity + 500, SecondHandle);
    Word(SecondEntity + 508, Model);
    Word(SecondEntity + 532, Actor);
    Word(SecondEntity + 536, EnemySentient);
    Word(SecondEntity + 776, 100);
    record(SecondEntity, {9, 27, 35}, 85);
    Update(ctx, base);
    assert(Append(verts, MaxVertices) == 36);
    CheckCenter(verts + 30, {9.20f, 27, 35});

    Word(HandleEntry + 4, 8);
    Word(Entity + 500, (8u << 14) | 12);
    record(Entity, {7, 24, 32}, 20);
    Update(ctx, base);
    assert(Append(verts, MaxVertices) == 12); // Recycled slot starts empty.
    CheckCenter(verts, {9.20f, 27, 35});
    CheckCenter(verts + 6, {7.20f, 24, 32});
    Word(Entity + 776, 0);
    Update(ctx, base);
    assert(Append(verts, MaxVertices) == 6);

    poseValid = false;
    Update(ctx, base);
    assert(Append(verts, MaxVertices) == 0); // Never draw a stale pose.
    ctx.r3.u32 = SecondEntity;
    assert(!BeforeDamage(ctx, base).handle);
    poseValid = true;
    Update(ctx, base);
    assert(Append(verts, MaxVertices) == 6);
    Word(SecondEntity + 508, Model + 0x1000);
    Update(ctx, base);
    assert(Append(verts, MaxVertices) == 0);
    record(SecondEntity, {9, 27, 35}, 70);

    Word(Tree + 12, Handle);
    Word(OtherTree + 12, ThirdHandle);
    uint64_t firstEpoch{}, secondEpoch{}, thirdEpoch{};
    assert(corpseSelections.Bind(Handle, "chambois", Region::RightLeg, firstEpoch) ==
           CorpseSelectionTable::BindResult::Ok);
    assert(corpseSelections.Bind(SecondHandle, "chambois", Region::LeftArm, secondEpoch) ==
           CorpseSelectionTable::BindResult::Ok);
    assert(corpseSelections.Bind(ThirdHandle, "chambois", Region::Head, thirdEpoch) ==
           CorpseSelectionTable::BindResult::Ok);
    phase3aBound.clear();
    {
        Phase3ABound first{}, second{}, third{};
        first.after.tree = Tree;
        second.after.tree = Tree;
        third.after.tree = OtherTree;
        phase3aBound.emplace(Handle, first);
        phase3aBound.emplace(SecondHandle, second);
        phase3aBound.emplace(ThirdHandle, third);
    }
    Phase3ATreeFree(base, Tree); // One tree-free event matches two bound corpses.
    assert(phase3aBound.at(Handle).treeFreed);
    assert(phase3aBound.at(SecondHandle).treeFreed);
    assert(!phase3aBound.at(ThirdHandle).treeFreed);
    assert(!corpseSelections.IsSelected(Handle));
    assert(!corpseSelections.IsSelected(SecondHandle));
    assert(corpseSelections.IsSelected(ThirdHandle));
    assert(corpseSelections.Valid(ThirdHandle, thirdEpoch, Region::Head));
    assert(!corpseSelections.Valid(Handle, firstEpoch, Region::RightLeg));
    assert(!corpseSelections.Valid(SecondHandle, secondEpoch, Region::LeftArm));

    Clear(); // The campaign reload and level transition hooks call this.
    assert(corpseSelections.Size() == 0);
    assert(!corpseSelections.IsSelected(ThirdHandle));
    assert(phase3aBound.empty());
    Update(ctx, base);
    assert(Append(verts, MaxVertices) == 0);

    // Phase 2.2: a corpse-specific failure revokes, blocks and cleans up only
    // that handle while another selection keeps its epoch and region.
    uint64_t localAEpoch{}, localBEpoch{};
    assert(corpseSelections.Bind(Handle, "chambois", Region::RightLeg, localAEpoch) ==
           CorpseSelectionTable::BindResult::Ok);
    assert(corpseSelections.Bind(SecondHandle, "chambois", Region::LeftArm, localBEpoch) ==
           CorpseSelectionTable::BindResult::Ok);
    phase3aBound.clear();
    phase3aPending.clear();
    {
        std::lock_guard lock(phase3aDrawMutex);
        phase3aDraws.clear();
    }
    {
        Phase3ABound first{}, second{};
        first.after.entity = Entity;
        first.after.tree = Tree;
        second.after.entity = SecondEntity;
        second.after.tree = Tree;
        phase3aBound.emplace(Handle, first);
        phase3aBound.emplace(SecondHandle, second);
        phase3aPending.emplace(Handle, Phase3ACandidate{poseTick});
        phase3aPending.emplace(SecondHandle, Phase3ACandidate{poseTick});
        std::lock_guard lock(phase3aDrawMutex);
        phase3aDraws[Handle].lastStock = poseTick;
        phase3aDraws[Handle].bound = true;
        phase3aDraws[SecondHandle].lastStock = poseTick;
        phase3aDraws[SecondHandle].bound = true;
    }
    ReportCorpseFailure(Handle, Entity, "unsupported-command", "draw tick=7 lod=2 part=1 stock=9486");
    assert(!corpseSelections.IsSelected(Handle));
    assert(corpseSelections.Blocked(Handle, Entity));
    assert(corpseSelections.IsSelected(SecondHandle));
    assert(corpseSelections.Valid(SecondHandle, localBEpoch, Region::LeftArm));
    uint64_t blockedEpoch{};
    assert(corpseSelections.Bind(Handle, "chambois", Region::RightLeg, blockedEpoch) ==
           CorpseSelectionTable::BindResult::Blocked);
    const uint32_t NewGenerationHandle = (9u << 14) | 12;
    assert(NewGenerationHandle != Handle);
    assert(!CorpseHandleBlocked(NewGenerationHandle, Entity));
    assert(!CurrentCorpseSelection(corpseSelections, Handle, localAEpoch, Region::RightLeg));
    assert(CurrentCorpseSelection(corpseSelections, SecondHandle, localBEpoch, Region::LeftArm));
    DrainCorpseFailureCleanup(nullptr);
    assert(!phase3aBound.contains(Handle));
    assert(!phase3aPending.contains(Handle));
    assert(phase3aBound.contains(SecondHandle));
    assert(phase3aPending.contains(SecondHandle));
    {
        std::lock_guard lock(phase3aDrawMutex);
        assert(!phase3aDraws.contains(Handle));
        assert(phase3aDraws.contains(SecondHandle));
    }

    // A shared renderer/device failure still revokes every selection, queues
    // the distinct global safety-stop path and preserves deferred retirement.
    uint64_t localCEpoch{};
    assert(corpseSelections.Bind(ThirdHandle, "chambois", Region::Head, localCEpoch) ==
           CorpseSelectionTable::BindResult::Ok);
    ReportCorpseGlobalFailure("device-removed", 0, "test-present");
    assert(!corpseSelections.IsSelected(SecondHandle));
    assert(!corpseSelections.IsSelected(ThirdHandle));
    assert(corpseSelections.Size() == 0);
    assert(corpseSelections.Failures().GlobalPending());
    Update(ctx, base);
    assert(phase3aStopped);
    assert(!corpseSelections.Failures().GlobalPending());
    Clear();
    assert(!CorpseHandleBlocked(Handle, Entity));
    assert(corpseSelections.Failures().Size() == 0);
    assert(VirtualFree(base, 0, MEM_RELEASE));
    std::puts("PASS: wound gates, five-hit limit, pose sharing, attachment, eviction, reuse, multi-tree-free, failure isolation and cleanup");
}
