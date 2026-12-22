uint32_t labHandle{};
bool labActive{};

void LabFrame(PPCContext& context, uint8_t* base)
{
    static const bool enabled = std::getenv("COD3_PHASE4_LAB") != nullptr;
    static unsigned ready{};
    static bool attempted{};
    labActive = false;
    if (!enabled || !inChambois || Coop::GetMode() != Coop::Mode::Off) return;
    const auto player = Coop::EntityAt(base, 1);
    if (!player) return;
    const auto p = ReadVector(base, player + 336);
    if (!(std::abs(p.x + 440) < 370 && std::abs(p.y + 4190) < 370 &&
          std::abs(p.z - 480) < 2)) return;
    labActive = true;
    if (++ready < 120 || ready % 12) return;
    auto* log = Phase3ALog();
    if (!log) return;
    if (attempted) {
        const auto e = Phase2FEntity(base, labHandle);
        if (e && ready % 120 == 0) {
            const auto v = ReadVector(base, e + 336);
            fprintf(log, "%u LAB h=%08X type=%u hp=%d tree=%08X pos=%.1f,%.1f,%.1f\n",
                    poseTick, labHandle, base[e], int32_t(ReadWord(base,e+776)),
                    ReadWord(base,e+552), v.x,v.y,v.z);
            fflush(log);
        }
        // Mission navigation can lead the live actor through the elevated floor.
        // Return only this generation while healthy. Never reposition a death.
        static unsigned returns{};
        if (!e || base[e]!=11 || int32_t(ReadWord(base,e+776))<=0 || returns>=240) return;
        const auto v = ReadVector(base,e+336);
        if (std::abs(v.x+440)<24 && std::abs(v.y+4330)<24 && std::abs(v.z-480)<8) return;
        ++returns;
    }
    const auto teleport = Guest::Lookup(0x824B7C70);
    if (!teleport || !Scratch()) return;
    for (unsigned i=2; i<(attempted?3u:4096u); ++i) {
        const auto e = attempted ? Phase2FEntity(base,labHandle) : Coop::EntityAt(base,i);
        if (!e || base[e]!=11 || !Pointer(ReadWord(base,e+532)) ||
            !Pointer(ReadWord(base,e+552)) || int32_t(ReadWord(base,e+776))<=0 ||
            !Phase2FSupported(base,e)) continue;
        const auto handle = ReadWord(base,e+500);
        if (Phase2FEntity(base,handle)!=e) continue;
        const auto org = Scratch()+0xF000;
        constexpr float args[] = {-440,-4330,484,0,90,0};
        for (unsigned j=0;j<6;++j)
            Guest::Write32(base,org+4*j,std::bit_cast<uint32_t>(args[j]));
        auto call = Phase2FCall(context);
        call.r3.u64=handle;
        call.r4.u64=org;
        call.r5.u64=org+12;
        call.r6.u64=1;
        attempted=true;
        labHandle=handle;
        fprintf(log,"%u LAB source h=%08X tree=%08X gear=%08X helmet=%08X\n",
                poseTick,handle,ReadWord(base,e+552),Coop::ModelSlot(base,e,1),Coop::ModelSlot(base,e,3));
        fflush(log);
        teleport(call,base);
        fprintf(log,"%u LAB teleport result=%u\n",poseTick,call.r3.u32);
        fflush(log);
        return;
    }
}
