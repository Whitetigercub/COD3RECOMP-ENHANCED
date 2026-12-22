    namespace
    {
        std::atomic<uint32_t> labStickerTarget{};
        std::atomic<uint32_t> labStickerRequest{};
    }

    bool LabStickerReady() { return labStickerTarget.load()!=0; }
    void RequestLabSticker() { labStickerRequest.store(labStickerTarget.load()); }

    void LabSticker(PPCContext& ctx,uint8_t* base)
    {
        const auto entity=labActive?Phase2FEntity(base,labHandle):0;
        const auto handle=entity && base[entity]==11 && int32_t(ReadWord(base,entity+776))>0?labHandle:0;
        labStickerTarget.store(handle);
        auto requested=labStickerRequest.exchange(0);
        static const bool scripted=std::getenv("COD3_LAB_STICKER_REPLAY")!=nullptr;
        if (scripted && handle && poseTick%12==0)
        {
            int serial{}; float size{}; int perCharacter{},total{};
            static int consumed{};
            if (std::ifstream("lab-sticker-request.txt") >> serial >> size >> perCharacter >> total &&
                serial>consumed)
            {
                consumed=serial;
                auto options=OptionsForUI();
                options.size=size;
                options.perCharacter=perCharacter;
                options.total=total;
                ApplyOptions(options);
                requested=handle;
            }
        }
        if (!handle || handle!=requested || !Enabled()) return;
        const auto player=Coop::EntityAt(base,1);
        if (!Pointer(player)) return;
        Hit hit;
        hit.handle=handle;
        hit.actor=ReadWord(base,entity+532);
        hit.model=ReadWord(base,entity+508);
        hit.tag=TorsoTag(ctx,base,true);
        Pose pose;
        if (!ReadPose(ctx,base,entity,hit.tag,pose)) return;
        auto outward=ReadVector(base,player+336)-pose.origin;
        outward.z=0;
        if (!Finite(outward) || Dot(outward,outward)<1.f) return;
        hit.normal=Unit(pose.LocalVector(Unit(outward)));
        // Spread the test stamps around the torso. Gameplay uses the native hit.
        static unsigned number{};
        const float side=(float(number++%7)-3.f)*1.6f;
        const auto lateral=Unit(Cross(Unit(outward),V{0,0,1}));
        hit.point=hit.normal*8.5f+pose.LocalVector(lateral*side+V{0,0,side*.4f});
        Capture(base,hit,true);
    }
