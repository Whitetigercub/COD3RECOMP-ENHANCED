// Included in the private campaign observer after the existing pose diagnostics.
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

struct Phase2FActor
{
    uint32_t handle{}, entity{};
    std::array<uint32_t, 4> slots{};
    bool operator==(const Phase2FActor&) const = default;
};

std::atomic<uint32_t> phase2fTarget{};
std::atomic<unsigned> phase2fBoundTick{};
std::atomic<bool> phase2fAbort{};
Phase2FMatrices phase2fReference{};
std::mutex phase2fSeenMutex;
std::unordered_map<uint32_t, unsigned> phase2fSeenTick;
std::atomic<uint32_t> phase2fIntactCorpseColor{};
std::atomic<uint32_t> phase2fObservedModel{};
std::atomic<uint32_t> phase2fFirstPoseColor{};

constexpr std::array Phase2FStockBodies{
    "c_pnzgren1_lod2_multi4_1", Phase2FStockBody,
    "c_pnzgren1_lod2_multi4_3", "c_pnzgren1_lod2_multi4_4"};
constexpr std::array Phase2FDamagedBodies{
    "brutal_pnzgren_lod2_1", Phase2FDamagedBody,
    "brutal_pnzgren_lod2_3", "brutal_pnzgren_lod2_4"};

size_t Phase2FBody(const uint8_t* base, uint32_t entity)
{
    const auto name = Coop::ResName(base, Coop::ModelSlot(base, entity, 0));
    const auto found = std::find(Phase2FStockBodies.begin(), Phase2FStockBodies.end(), name);
    return size_t(found - Phase2FStockBodies.begin());
}

bool Phase2FSupported(const uint8_t* base, uint32_t entity)
{
    return Pointer(entity) &&
        Phase2FBody(base, entity) < Phase2FStockBodies.size() &&
        Coop::ResName(base, Coop::ModelSlot(base, entity, 2)) == Phase2FStockHead;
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

std::vector<Phase2FActor> Phase2FInventory(const uint8_t* base, uint32_t except)
{
    std::vector<Phase2FActor> result;
    for (unsigned index = 0; index < 4096; ++index)
    {
        const auto entity = Coop::EntityAt(base, index);
        if (!Pointer(entity) || entity == except ||
            (base[entity] != 7 && base[entity] != 11 && base[entity] != 13)) continue;
        const auto handle = ReadWord(base, entity + 500);
        if (Phase2FEntity(base, handle) != entity) continue;
        Phase2FActor row{handle, entity};
        for (unsigned slot = 0; slot < row.slots.size(); ++slot)
            row.slots[slot] = Coop::ModelSlot(base, entity, slot);
        result.push_back(row);
    }
    return result;
}

void Phase2FCompare(const char* stage, unsigned tick, uint32_t handle, const uint8_t* bytes,
                    const Phase2FMatrices& reference = phase2fReference)
{
    if (auto* file = PoseLog())
    {
        std::array<char, Phase2FBones + 1> mask{};
        unsigned changed = 0, changedTransforms = 0, nonfinite = 0, zeroed = 0, initialized = 0;
        for (unsigned bone = 0; bone < Phase2FBones; ++bone)
        {
            const auto offset = bone * 64;
            const auto* old = reference.data() + offset;
            const auto* now = bytes + offset;
            const bool mismatch = memcmp(old, now, 64) != 0;
            mask[bone] = mismatch ? 'x' : '.';
            changed += unsigned(mismatch);
            if (mismatch)
            {
                bool changedTransform = false;
                for (unsigned word = 0; word < 16; ++word)
                    if (word % 4 != 3 && memcmp(old + 4 * word, now + 4 * word, 4))
                        changedTransform = true;
                changedTransforms += changedTransform;
                const auto zero = [](const uint8_t* data) {
                    return std::all_of(data, data + 64, [](uint8_t value) { return value == 0; });
                };
                zeroed += zero(now);
                initialized += zero(old);
            }
            for (unsigned word = 0; word < 16; ++word)
            {
                const auto* p = bytes + offset + 4 * word;
                const auto value = uint32_t(p[0]) << 24 | uint32_t(p[1]) << 16 | uint32_t(p[2]) << 8 | p[3];
                nonfinite += !std::isfinite(std::bit_cast<float>(value));
            }
        }
        fprintf(file, "%u %s h=%08X compared=92 changed=%u transforms=%u zeroed=%u initialized=%u nonfinite=%u mask=%s\n",
                tick, stage, handle, changed, changedTransforms, zeroed, initialized, nonfinite, mask.data());
        fflush(file);
    }
}

bool Phase2FCompatible(const uint8_t* base, uint32_t stock, uint32_t alias)
{
    if (!Pointer(stock) || !Pointer(alias) || stock == alias ||
        ReadWord(base, stock + 76) != ReadWord(base, alias + 76) ||
        std::popcount(ReadWord(base, alias + 76)) != 1) return false;
    for (unsigned lod = 0; lod < 3; ++lod)
    {
        const auto a = ReadWord(base, stock + 0x58 + 16 * lod);
        const auto b = ReadWord(base, alias + 0x58 + 16 * lod);
        if (!Pointer(a) || !Pointer(b) || a == b || !ReadWord(base, a + 56) ||
            ReadWord(base, a + 56) != ReadWord(base, b + 56)) return false;
    }
    return true;
}

bool Phase2FMeshSelections(const uint8_t* base, uint32_t stock, uint32_t alias,
                           char part, uint32_t handle, FILE* file)
{
    for (unsigned lod = 0; lod < 3; ++lod)
    {
        const auto stockPlacement = ReadWord(base, stock + 0x58 + 16 * lod);
        const auto aliasPlacement = ReadWord(base, alias + 0x58 + 16 * lod);
        const auto stockTable = ReadWord(base, stockPlacement + 44);
        const auto aliasTable = ReadWord(base, aliasPlacement + 44);
        if (!Pointer(stockTable) || !Pointer(aliasTable) || stockTable == aliasTable) return false;
        const auto stockMesh = ReadWord(base, stockTable);
        const auto aliasMesh = ReadWord(base, aliasTable);
        if (!Pointer(stockMesh) || !Pointer(aliasMesh) || stockMesh == aliasMesh) return false;
        const auto nameRecord = ReadWord(base, aliasMesh);
        if (!Pointer(nameRecord) || !Pointer(nameRecord + 31)) return false;
        char expected[28]{};
        snprintf(expected, sizeof(expected), "br_mesh_%c%u.brutal_pnz_%c%u", part, lod + 2, part, lod + 2);
        const auto* name = reinterpret_cast<const char*>(base + nameRecord + 4);
        fprintf(file, "%u DRAW-SELECTION h=%08X part=%c lod=%u stock=%08X alias=%08X aliasName=%.28s\n",
                poseTick, handle, part, lod + 2, stockMesh, aliasMesh, name);
        if (strncmp(name, expected, 28) != 0) return false;
    }
    return true;
}

struct Phase2FBindResult
{
    const char* reason{};
    bool unsafe{};

    static Phase2FBindResult Unsafe(const char* reason) { return {reason, true}; }
};

Phase2FBindResult Phase2FTryBind(PPCContext& context, uint8_t* base, uint32_t handle,
                                const Phase2FSnapshot& before, Phase2FSnapshot& bound, FILE* file)
{
    const auto entity = before.entity;
    if (!Phase2FDead(base, entity) || Phase2FEntity(base, handle) != entity ||
        !before.pose || !before.active || !Phase2FSupported(base, entity))
        return {"target no longer has a supported evaluated corpse", false};
    const auto variant = Phase2FBody(base, entity);
    uint32_t bank = ReadWord(base, entity + 496);
    if (bank == 0xFFFFFFFFu)
    {
        const auto set = ReadWord(base, 0x82A2AB6C);
        if (!Pointer(set)) return {"missing level bank", true};
        bank = ReadWord(base, set + 40);
    }
    const auto newBody = Phase2FResolve(context, base, bank, Phase2FDamagedBodies[variant]);
    const auto newHead = Phase2FResolve(context, base, bank, Phase2FDamagedHead);
    if (Coop::ResName(base, newBody) != Phase2FDamagedBodies[variant] ||
        Coop::ResName(base, newHead) != Phase2FDamagedHead)
        return {"damaged resources unavailable; stock kept", false};
    if (!Phase2FCompatible(base, before.slots[0], newBody) ||
        !Phase2FCompatible(base, before.slots[2], newHead))
        return Phase2FBindResult::Unsafe("native LOD records, compatibility keys or skin selectors differ");
    if (!Phase2FMeshSelections(base, before.slots[0], newBody, 'b', handle, file) ||
        !Phase2FMeshSelections(base, before.slots[2], newHead, 'h', handle, file))
        return Phase2FBindResult::Unsafe("the native render tables did not resolve independent body and head meshes");

    const auto setter = Guest::Lookup(0x8254EE80);
    const auto refresh = Guest::Lookup(0x82554D60);
    if (!setter || !refresh) return Phase2FBindResult::Unsafe("native setter or refresh unavailable");
    auto select = [&](const char* name, unsigned slot, uint32_t expected) {
        const auto label = Coop::GuestText(base, name);
        if (!Pointer(label)) return false;
        auto call = Phase2FCall(context);
        call.r3.u32 = entity;
        call.r4.u32 = label;
        call.r5.u32 = bank;
        call.r6.u32 = slot;
        setter(call, base);
        return Coop::ModelSlot(base, entity, slot) == expected;
    };
    auto rebuild = [&] {
        auto call = Phase2FCall(context);
        call.r3.u32 = entity;
        refresh(call, base);
    };
    const auto otherActors = Phase2FInventory(base, entity);
    fprintf(file, "%u BIND-PRE h=%08X entity=%08X obj=%08X tree=%08X owner=%08X body=%08X head=%08X gear=%08X helmet=%08X actors=%zu\n",
            poseTick, handle, entity, before.model, before.tree, before.owner,
            before.slots[0], before.slots[2], before.slots[1], before.slots[3], otherActors.size());
    fflush(file);
    fprintf(file, "%u BIND-STATE h=%08X active=%u pose=%08X pos=%.2f,%.2f,%.2f\n",
            poseTick, handle, before.active, before.pose,
            std::bit_cast<float>(before.placement[0]), std::bit_cast<float>(before.placement[1]),
            std::bit_cast<float>(before.placement[2]));
    // Both native slot selections run before the sole composite rebuild.
    if (!select(Phase2FDamagedBodies[variant], 0, newBody) || !select(Phase2FDamagedHead, 2, newHead))
    {
        const bool restoredBody = select(Phase2FStockBodies[variant], 0, before.slots[0]);
        const bool restoredHead = select(Phase2FStockHead, 2, before.slots[2]);
        return Phase2FBindResult::Unsafe(restoredBody && restoredHead ? "slot setter rejected alias; restored stock before refresh" :
                     "slot setter rejected alias; native restore failed");
    }
    rebuild();
    bound = Phase2FReadCorpse(base, handle);
    if (!Phase2FSameOwner(before, bound))
        return Phase2FBindResult::Unsafe("composite refresh changed native ownership or placement");
    if (bound.animation != before.animation || bound.active != before.active ||
        bound.slots[0] != newBody || bound.slots[2] != newHead || ReadWord(base, bound.model + 128) != newBody)
    {
        const bool restoredBody = select(Phase2FStockBodies[variant], 0, before.slots[0]);
        const bool restoredHead = select(Phase2FStockHead, 2, before.slots[2]);
        if (!restoredBody || !restoredHead) return Phase2FBindResult::Unsafe("native restore could not select both stock slots");
        rebuild();
        const auto restored = Phase2FReadCorpse(base, handle);
        return Phase2FBindResult::Unsafe(Phase2FSameOwner(before, restored) && restored.slots == before.slots ?
                     "composite validation failed; restored stock slots" : "native stock refresh failed");
    }
    if (otherActors != Phase2FInventory(base, entity)) return Phase2FBindResult::Unsafe("other entity model slots changed");
    if (bound.pose) Phase2FCompare("REFRESH-CORPSE", poseTick, handle, bound.matrices.data(), before.matrices);
    fprintf(file, "%u BOUND h=%08X obj=%08X tree=%08X owner=%08X body=%08X head=%08X stockActorsEqual=%zu\n",
            poseTick, handle, bound.model, bound.tree, bound.owner, newBody, newHead, otherActors.size());
    fflush(file);
    return {};
}

void Phase2FFrame(PPCContext& context, uint8_t* base)
{
    static const bool enabled = [] {
        const char* value = getenv("COD3_PHASE2F_BIND");
        return value && std::string_view(value) == "1";
    }();
    if (!enabled || !inChambois || Coop::GetMode() != Coop::Mode::Off || phase2fAbort.load()) return;
    static Phase2FSnapshot previous, bound;
    static unsigned samples = 0;
    static unsigned selectedAt = 0, selections = 0;
    static bool automatic = false;
    static uint32_t consumed = 0;
    const auto handle = phase2fTarget.load();
    const auto tick = phase2fBoundTick.load();
    auto* file = PoseLog();
    if (!file) return;
    const auto abort = [&](const char* reason) {
        fprintf(file, "%u BIND-ABORT h=%08X %s\n", poseTick, handle, reason);
        fflush(file);
        phase2fAbort.store(true);
    };
    if (tick)
    {
        const auto now = Phase2FReadCorpse(base, handle);
        if (!now.entity)
        {
            fprintf(file, "%u BIND-RETIRED h=%08X tree=%08X\n", poseTick, handle, bound.tree);
            fflush(file);
            phase2fBoundTick.store(0);
            phase2fTarget.store(0);
            samples = 0;
            return;
        }
        if (!Phase2FSameOwner(bound, now) || now.slots != bound.slots)
            return abort("target ownership, slots or world transform changed");
        const auto elapsed = poseTick - tick;
        if (now.pose && (elapsed <= 4 || elapsed == 12 || elapsed == 120))
            Phase2FCompare("EVALUATED-CORPSE", poseTick, handle, now.matrices.data());
        if (elapsed == 120)
        {
            unsigned stockActors = 0, unexpected = 0;
            for (const auto& actor : Phase2FInventory(base, now.entity))
            {
                const auto body = Coop::ResName(base, actor.slots[0]);
                const auto head = Coop::ResName(base, actor.slots[2]);
                if (body.starts_with("brutal_pnzgren_") || head.starts_with("brutal_pnzgren_"))
                    ++unexpected;
                else
                    ++stockActors;
            }
            fprintf(file, "%u ISOLATION h=%08X stockActors=%u otherAliased=%u\n",
                    poseTick, handle, stockActors, unexpected);
            fflush(file);
            if (unexpected) return abort("another character acquired a damaged resource");
        }
        return;
    }
    if (poseTick % (handle ? 4 : 12)) return;
    if (!handle)
    {
        FILE* request = fopen("phase2f-bind.txt", "r");
        if (!request) return;
        char input[40]{};
        const bool read = fgets(input, sizeof(input), request) != nullptr;
        fclose(request);
        unsigned serial = 0, requested = 0;
        char command[10]{};
        if (!read || sscanf(input, "%u %9s", &serial, command) != 2 || !serial || serial == consumed) return;
        if (std::string_view(command) == "next" || std::string_view(command) == "corpse")
        {
            const auto player = Coop::EntityAt(base, 1);
            if (!Pointer(player) || int(ReadWord(base, player + 776)) <= 25) return;
            const auto position = ReadVector(base, player + 336);
            float nearest = 1650.0f * 1650.0f;
            const bool selectCorpse = std::string_view(command) == "corpse";
            automatic = selectCorpse;
            std::lock_guard lock(phase2fSeenMutex);
            for (unsigned i = 0; i < 4096; ++i)
            {
                const auto entity = Coop::EntityAt(base, i);
                if (!Phase2FSupported(base, entity)) continue;
                if (selectCorpse ? !Phase2FDead(base, entity) :
                    base[entity] != 11 || int(ReadWord(base, entity + 776)) <= 0) continue;
                const auto candidate = ReadWord(base, entity + 500);
                if (Phase2FEntity(base, candidate) != entity) continue;
                const auto drawn = phase2fSeenTick.find(candidate);
                if (drawn == phase2fSeenTick.end() || poseTick - drawn->second > 45) continue;
                const auto delta = ReadVector(base, entity + 336) - position;
                const auto distance = Dot(delta, delta);
                if (distance >= nearest) continue;
                nearest = distance;
                requested = candidate;
            }
            if (!requested) return;
        }
        else
        {
            automatic = false;
            const auto parsed = std::from_chars(command, command + strlen(command), requested, 16);
            if (parsed.ec != std::errc{} || *parsed.ptr) requested = 0;
            const auto entity = Phase2FEntity(base, requested);
            if (!Phase2FDead(base, entity) || !Phase2FSupported(base, entity))
            {
                fprintf(file, "%u BIND-REJECT serial=%u h=%08X invalid, living, already replaced or unsupported\n",
                        poseTick, serial, requested);
                fflush(file);
                consumed = serial;
                return;
            }
        }
        consumed = serial;
        selectedAt = poseTick;
        ++selections;
        phase2fFirstPoseColor.store(0);
        phase2fTarget.store(requested);
        fprintf(file, "%u BIND-TARGET h=%08X e=%08X serial=%u\n",
                poseTick, requested, Phase2FEntity(base, requested), serial);
        fflush(file);
        return;
    }
    const auto entity = Phase2FEntity(base, handle);
    if (!entity)
    {
        phase2fTarget.store(0);
        samples = 0;
        return;
    }
    phase2fObservedModel.store(ReadWord(base, entity + 508));
    if (automatic && selections < 4 && poseTick - selectedAt > 180)
    {
        std::lock_guard lock(phase2fSeenMutex);
        const auto seen = phase2fSeenTick.find(handle);
        if (seen == phase2fSeenTick.end() || poseTick - seen->second > 60)
        {
            fprintf(file, "%u BIND-RESELECT h=%08X expired camera visibility\n", poseTick, handle);
            phase2fTarget.store(0);
            consumed = 0;
            samples = 0;
            previous = {};
            return;
        }
    }
    if (!Phase2FDead(base, entity)) return;
    if (!Phase2FSupported(base, entity)) return abort("corpse lost the supported stock composition");
    if (phase2fIntactCorpseColor.load() != handle) return;
    const auto before = Phase2FReadCorpse(base, handle);
    if (!before.pose || !before.active) return;
    if (previous.pose && previous.entity == before.entity && previous.matrices != before.matrices)
        Phase2FCompare("STOCK-POSE-UPDATE", poseTick, handle, before.matrices.data(), previous.matrices);
    samples = before.entity == previous.entity && before.matrices == previous.matrices ? samples + 1 : 0;
    previous = before;
    if (samples < 6) return;
    {
        std::lock_guard lock(phase2fSeenMutex);
        const auto current = phase2fSeenTick.find(handle);
        if (current == phase2fSeenTick.end() || poseTick - current->second > 75) return;
    }

    const auto result = Phase2FTryBind(context, base, handle, before, bound, file);
    if (result.reason) return abort(result.reason);
    phase2fReference = before.matrices;
    if (auto* matrices = fopen("phase2f-prebind-92.bin", "wb"))
    {
        fwrite(phase2fReference.data(), 1, phase2fReference.size(), matrices);
        fclose(matrices);
    }
    phase2fBoundTick.store(poseTick);
}
