constexpr const char* Phase2FStockBody = "c_pnzgren1_lod2_multi4_2";
constexpr const char* Phase2FStockHead = "c_pnzgren1_lod2_multi4_1_head";
constexpr const char* Phase2FDamagedBody = "brutal_pnzgren_lod2_2";
constexpr const char* Phase2FDamagedHead = "brutal_pnzgren_head1";

uint32_t Phase2FRead(const uint8_t* base, uint32_t address)
{
    return Guest::Read32(base, address);
}

PPCContext Phase2FCall(const PPCContext& context)
{
    auto call = context;
    call.lr = 0;
    call.r1.u32 = Scratch() + 0xE000;
    return call;
}

uint32_t Phase2FResolve(const PPCContext& context, uint8_t* base, uint32_t bank,
                        const char* label)
{
    const auto lookup = Guest::Lookup(0x8242F4A8);
    if (!lookup || !Scratch()) return 0;
    const auto name = Coop::GuestText(base, label);
    if (!Pointer(name)) return 0;
    const auto output = Scratch() + 0xF000;
    auto call = Phase2FCall(context);
    Guest::Write32(base, output, 0);
    call.r3.u32 = output;
    call.r4.u32 = Phase2FRead(base, 0x82A2ABB8);
    call.r5.u32 = bank;
    call.r6.u32 = name;
    lookup(call, base);
    return Phase2FRead(base, output);
}

void Phase2FRegistration(const PPCContext& context, uint8_t* base)
{
    static const bool enabled = [] {
        const char* value = std::getenv("COD3_PHASE2F_REGISTER");
        return value && std::string_view(value) == "1";
    }();
    static unsigned tick;
    static bool checked;
    if (!enabled || checked || Coop::GetMode() != Coop::Mode::Off ||
        Phase2FRead(base, 0x82A2A2A0) != 0x89235308 || ++tick % 120 || !Scratch())
        return;
    const auto player = Coop::EntityAt(base, 1);
    if (!Pointer(player) || int(Phase2FRead(base, player + 776)) <= 25) return;
    uint32_t body = 0, head = 0, bank = 0;
    for (unsigned index = 0; index < 4096; ++index)
    {
        const auto entity = Coop::EntityAt(base, index);
        if (!Pointer(entity) || base[entity] != 11) continue;
        const auto stockBody = Coop::ModelSlot(base, entity, 0);
        const auto stockHead = Coop::ModelSlot(base, entity, 2);
        if (Coop::ResName(base, stockBody) == Phase2FStockBody) body = stockBody;
        if (Coop::ResName(base, stockHead) == Phase2FStockHead) head = stockHead;
        bank = Phase2FRead(base, entity + 496);
        if (bank == 0xFFFFFFFFu)
        {
            const auto set = Phase2FRead(base, 0x82A2AB6C);
            if (!Pointer(set)) return;
            bank = Phase2FRead(base, set + 40);
        }
        if (body && head) break;
    }
    if (!body || !head) return;
    FILE* file = fopen("phase2f-registration.log", "w");
    if (!file) return;
    checked = true;
    bool complete = true;
    fprintf(file, "tick=%u bank=%u observed-stock body=%08X head=%08X\n", tick, bank, body, head);
    fflush(file);
    for (const auto* label : {Phase2FStockBody, Phase2FStockHead, Phase2FDamagedBody, Phase2FDamagedHead})
    {
        const auto resource = Phase2FResolve(context, base, bank, label);
        fprintf(file, "%s resolved=%08X name=%s", label, resource,
                Coop::ResName(base, resource).c_str());
        bool valid = Pointer(resource) && Coop::ResName(base, resource) == label;
        if (valid)
        {
            fprintf(file, " mask=%08X", Phase2FRead(base, resource + 76));
            for (unsigned i = 0; i < 3; ++i)
            {
                const auto part = resource + 0x50 + 16 * i;
                const auto name = Phase2FRead(base, part + 4);
                const auto nested = Phase2FRead(base, part + 8);
                const auto key = Pointer(nested) ? Phase2FRead(base, nested + 56) : 0;
                fprintf(file, " lod%u part=%08X nested=%08X key=%08X bundle=%s",
                        i + 2, part, nested, key, Pointer(name) ? reinterpret_cast<const char*>(base + name) : "-");
                valid &= Pointer(name) && Pointer(nested) && key;
            }
        }
        fprintf(file, "\n");
        fflush(file);
        complete &= valid;
    }
    fprintf(file, "registration %s\n", complete ? "resolved" : "incomplete");
    fclose(file);
}
