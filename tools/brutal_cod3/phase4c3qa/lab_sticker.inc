    namespace
    {
        std::atomic<uint32_t> labStickerTarget{};
        std::atomic<uint32_t> labStickerRequest{};
    }

    bool LabStickerReady()
    {
        return labStickerTarget.load() != 0;
    }

    void RequestLabSticker()
    {
        labStickerRequest.store(labStickerTarget.load());
    }

    void LabSticker(PPCContext& ctx, uint8_t* base)
    {
        const auto entity = labActive ? Phase2FEntity(base, labHandle) : 0;
        const auto handle = entity && base[entity] == 11 &&
            int32_t(ReadWord(base, entity + 776)) > 0 ? labHandle : 0;
        labStickerTarget.store(handle);
        auto requested = labStickerRequest.exchange(0);
        // The private replay invokes the same request as the F11 button.
        static const bool scripted = std::getenv("COD3_LAB_STICKER_REPLAY") != nullptr;
        if (scripted && handle && poseTick % 12 == 0 &&
            std::ifstream("lab-sticker-request.txt").peek() == '1')
        {
            std::ofstream("lab-sticker-request.txt", std::ios::trunc);
            requested = handle;
        }
        if (!handle || requested != handle || !Enabled()) return;
        const auto player = Coop::EntityAt(base, 1);
        if (!Pointer(player)) return;
        Hit hit;
        hit.handle = handle;
        hit.actor = ReadWord(base, entity + 532);
        hit.model = ReadWord(base, entity + 508);
        hit.tag = TorsoTag(ctx, base, true);
        Pose pose;
        if (!ReadPose(ctx, base, entity, hit.tag, pose)) return;
        auto outward = ReadVector(base, player + 336) - pose.origin;
        outward.z = 0;
        if (!Finite(outward) || Dot(outward, outward) < 1.f) return;
        hit.normal = Unit(pose.LocalVector(Unit(outward)));
        // A known lab-only starting point. Real hits still use their native trace.
        hit.point = hit.normal * 8.5f;
        Capture(base, hit, true);
    }
