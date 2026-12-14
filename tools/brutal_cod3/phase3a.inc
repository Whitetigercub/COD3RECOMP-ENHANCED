// Private campaign debug build only. This file is included after the Phase 2F binder.
constexpr unsigned Phase3AMatureTicks = 120;
constexpr unsigned Phase3APoseInterval = 4;
constexpr unsigned Phase3AStableSamples = 6;
constexpr unsigned Phase3ADrawAge = 75;

bool Phase3ADebug()
{
    static const char* value = getenv("COD3_PHASE3A_DEBUG");
    static const bool enabled = value && std::string_view(value) == "1";
    return enabled;
}

FILE* Phase3ALog()
{
    static FILE* file = fopen("phase3a.log", "w");
    return file;
}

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
thread_local uint32_t phase3aPresentedHandle{};
thread_local unsigned phase3aPresentedLod{};

bool Phase3AWantsPalette(uint32_t handle, unsigned tick)
{
    if (!Phase3ADebug()) return false;
    std::lock_guard lock(phase3aDrawMutex);
    const auto item = phase3aDraws.find(handle);
    return item != phase3aDraws.end() && item->second.bound && !item->second.paletteSeen &&
           tick >= item->second.lastStock;
}

void Phase3AColor(uint32_t handle, unsigned tick, unsigned type, unsigned lod, unsigned indices,
                  bool body, bool damaged, const Phase2FMatrices* matrices)
{
    if (!Phase3ADebug() || lod < 2 || lod > 4) return;
    auto* file = Phase3ALog();
    if (!file) return;
    std::lock_guard lock(phase3aDrawMutex);
    static unsigned stockLods;
    const unsigned bit = 1u << (lod - 2 + (body ? 0 : 3));
    if (!damaged)
    {
        if (!(stockLods & bit))
        {
            fprintf(file, "%u STOCK-COLOR h=%08X part=%s lod=%u indices=%u\n",
                    tick, handle, body ? "body" : "head", lod, indices);
            stockLods |= bit;
            fflush(file);
        }
        if (body && type == 13 && phase3aCollectStock.load()) phase3aDraws[handle].lastStock = tick;
        return;
    }
    const auto item = phase3aDraws.find(handle);
    if (item == phase3aDraws.end() || !item->second.bound) return;
    auto& observed = item->second;
    if (!(observed.damagedLods & bit))
    {
        fprintf(file, "%u DAMAGED-COLOR h=%08X part=%s lod=%u indices=%u\n",
                tick, handle, body ? "body" : "head", lod, indices);
        observed.damagedLods |= bit;
        if (body)
        {
            phase3aPresentedHandle = handle;
            phase3aPresentedLod = lod;
        }
        fflush(file);
    }
    if (body && matrices && !observed.paletteSeen)
    {
        Phase2FCompare("PHASE3A-COLOR-MATRICES", tick, handle, matrices->data(), observed.reference);
        observed.paletteSeen = true;
    }
}

void Phase3ATreeFree(uint8_t* base, uint32_t tree)
{
    if (!Phase3ADebug()) return;
    for (auto& [handle, tracked] : phase3aBound)
    {
        if (tracked.treeFreed || tracked.after.tree != tree) continue;
        tracked.treeFreed = true;
        if (auto* file = Phase3ALog())
        {
            fprintf(file, "%u TREE-FREE h=%08X tree=%08X owner=%08X\n",
                    poseTick, handle, tree, ReadWord(base, tree + 12));
            fflush(file);
        }
        break;
    }
}

void Phase3AInspect(const uint8_t* base, uint32_t handle, FILE* file)
{
    const auto entity = Phase2FEntity(base, handle);
    if (!entity)
    {
        fprintf(file, "%u INSPECT h=%08X invalid or retired\n", poseTick, handle);
        return;
    }
    const auto body = Coop::ResName(base, Coop::ModelSlot(base, entity, 0));
    const auto head = Coop::ResName(base, Coop::ModelSlot(base, entity, 2));
    const auto pending = phase3aPending.find(handle);
    const char* state = phase3aBound.contains(handle) ? "modified" :
        !Phase2FSupported(base, entity) ? "unsupported" :
        !Phase2FDead(base, entity) ? "requires-native-death" :
        pending == phase3aPending.end() ? "awaiting-stock-draw" :
        pending->second.skipped ? "stock-resource-fallback" : "observing-maturity";
    fprintf(file, "%u INSPECT h=%08X state=%s body=%s head=%s gear=%s helmet=%s observedTicks=%u\n",
            poseTick, handle, state, body.c_str(), head.c_str(),
            Coop::ResName(base, Coop::ModelSlot(base, entity, 1)).c_str(),
            Coop::ResName(base, Coop::ModelSlot(base, entity, 3)).c_str(),
            pending == phase3aPending.end() ? 0 : poseTick - pending->second.observedAt);
}

void Phase3AControl(const uint8_t* base, FILE* file)
{
    static unsigned consumed;
    FILE* control = fopen("phase3a-control.txt", "r");
    if (!control) return;
    char input[80]{};
    const bool read = fgets(input, sizeof(input), control) != nullptr;
    fclose(control);
    unsigned serial{}, handle{};
    char command[12]{}, extra{};
    const int fields = read ? sscanf(input, "%u %11s %x %c", &serial, command, &handle, &extra) : 0;
    if (fields < 2 || !serial || serial <= consumed) return;
    consumed = serial;
    const std::string_view action(command);
    if ((action == "on" || action == "off") && fields == 2)
    {
        phase3aEnabled = action == "on" && !phase3aStopped;
        phase3aCollectStock.store(phase3aEnabled);
        if (!phase3aEnabled)
        {
            phase3aPending.clear();
            std::lock_guard lock(phase3aDrawMutex);
            std::erase_if(phase3aDraws, [](const auto& entry) { return !entry.second.bound; });
        }
        fprintf(file, "%u CONTROL experimental=%s safetyStop=%u\n", poseTick,
                phase3aEnabled ? "on" : "off", unsigned(phase3aStopped));
    }
    else if (action == "inspect" && fields == 3) Phase3AInspect(base, handle, file);
    else if (action == "status" && fields == 2)
    {
        fprintf(file, "%u STATUS experimental=%s safetyStop=%u pending=%zu modified=%zu\n", poseTick,
                phase3aEnabled ? "on" : "off", unsigned(phase3aStopped), phase3aPending.size(), phase3aBound.size());
        for (const auto& [id, _] : phase3aBound) Phase3AInspect(base, id, file);
        static std::unordered_map<uint64_t, bool> reported;
        for (const auto& actor : Phase2FInventory(base, 0))
        {
            if (Phase2FBody(base, actor.entity) >= Phase2FStockBodies.size()) continue;
            const auto pairing = uint64_t(actor.slots[0]) << 32 | actor.slots[2];
            if (Phase2FSupported(base, actor.entity) || !reported.try_emplace(pairing, true).second) continue;
            Phase3AInspect(base, actor.handle, file);
        }
    }
    else fprintf(file, "%u CONTROL invalid command. Use on, off, status or inspect HEX_HANDLE\n", poseTick);
    fflush(file);
}

void Phase3AStop(FILE* file, uint32_t handle, const char* reason)
{
    fprintf(file, "%u SAFETY-STOP h=%08X %s\n", poseTick, handle, reason);
    fflush(file);
    phase3aEnabled = false;
    phase3aStopped = true;
    phase3aCollectStock.store(false);
}

void Phase3AFrame(PPCContext& context, uint8_t* base)
{
    if (!Phase3ADebug()) return;
    auto* file = Phase3ALog();
    if (!file) return;
    static const bool announced = (fprintf(file, "Phase 3A experimental corpse replacement is off by default\n"),
                                   fflush(file), true);
    (void)announced;
    if (!inChambois || Coop::GetMode() != Coop::Mode::Off)
    {
        phase3aCollectStock.store(false);
        phase3aPending.clear();
        if (!phase3aBound.empty())
        {
            fprintf(file, "%u LEVEL-EXIT retired=%zu\n", poseTick, phase3aBound.size());
            fflush(file);
            phase3aBound.clear();
            std::lock_guard lock(phase3aDrawMutex);
            phase3aDraws.clear();
        }
        return;
    }
    if (poseTick % 12 == 0) Phase3AControl(base, file);
    phase3aCollectStock.store(phase3aEnabled && !phase3aStopped);

    for (auto it = phase3aBound.begin(); it != phase3aBound.end();)
    {
        const auto handle = it->first;
        const auto& tracked = it->second;
        if (Phase2FEntity(base, handle) != tracked.after.entity)
        {
            fprintf(file, "%u RETIRED h=%08X tree=%08X freeObserved=%u\n", poseTick,
                    handle, tracked.after.tree, unsigned(tracked.treeFreed));
            fflush(file);
            std::lock_guard lock(phase3aDrawMutex);
            phase3aDraws.erase(handle);
            it = phase3aBound.erase(it);
            continue;
        }
        ++it;
        const unsigned elapsed = poseTick - tracked.tick;
        if (tracked.treeFreed || phase3aStopped || !(elapsed <= 4 || elapsed == 12 || elapsed == 120)) continue;
        const auto now = Phase2FReadCorpse(base, handle);
        if (!now.pose || !Phase2FSameOwner(tracked.after, now) || now.slots != tracked.after.slots)
        {
            Phase3AStop(file, handle, "retained corpse lost its original ownership, attachment or model state");
            continue;
        }
        Phase2FCompare("PHASE3A-EVALUATED", poseTick, handle, now.matrices.data(), tracked.reference);
        if (now.matrices != tracked.reference)
            Phase3AStop(file, handle, "evaluated mature-corpse pose changed; stopped further binds");
    }
    if (!phase3aEnabled || phase3aStopped || poseTick % Phase3APoseInterval) return;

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
        return !Phase2FDead(base, Phase2FEntity(base, entry.first));
    });
    // Order independent of render-thread insertion order. Bind at most one per game frame.
    std::sort(visible.begin(), visible.end());
    for (const auto handle : visible)
    {
        const auto entity = Phase2FEntity(base, handle);
        if (!Phase2FDead(base, entity) || !Phase2FSupported(base, entity)) continue;
        auto& pending = phase3aPending.try_emplace(handle, Phase3ACandidate{poseTick}).first->second;
        if (pending.skipped || poseTick - pending.observedAt < Phase3AMatureTicks) continue;
        auto before = Phase2FReadCorpse(base, handle);
        if (!before.pose || !before.active)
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

        Phase2FSnapshot after;
        const auto result = Phase2FTryBind(context, base, handle, before, after, file);
        if (result.reason)
        {
            pending.skipped = true;
            fprintf(file, "%u STOCK-KEPT h=%08X reason=%s\n", poseTick, handle, result.reason);
            fflush(file);
            if (result.unsafe) Phase3AStop(file, handle, result.reason);
            return;
        }
        const auto age = poseTick - pending.observedAt;
        phase3aBound.emplace(handle, Phase3ABound{poseTick, std::move(after), before.matrices});
        phase3aPending.erase(handle);
        {
            std::lock_guard lock(phase3aDrawMutex);
            auto& draw = phase3aDraws[handle];
            draw.bound = true;
            draw.reference = before.matrices;
        }
        fprintf(file, "%u REPLACED h=%08X corpseObservedTicks=%u coexisting=%zu gear=%08X helmet=%08X\n",
                poseTick, handle, age, phase3aBound.size(), before.slots[1], before.slots[3]);
        fflush(file);
        return;
    }
}
