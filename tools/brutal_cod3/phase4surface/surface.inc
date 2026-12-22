    namespace
    {
        struct SurfaceWeight { unsigned tag{}; float amount{}; V position{}; };
        struct SurfaceVertex { SurfaceWeight weights[4]; };
        struct SurfaceCorner { unsigned indices[3]; float barycentric[3]; unsigned u, v; };
#include "surface_data.private.inc"

        static_assert(std::size(SurfaceCorners2) <= MaxVertices);
        static_assert(std::size(SurfaceCorners3) <= MaxVertices);
        static_assert(std::size(SurfaceCorners4) <= MaxVertices);
        std::atomic<uint32_t> surfaceOwner{};
        std::atomic<uint64_t> surfaceDraw{};
        std::mutex surfaceMutex;
        std::array<Blood::WorldVertex, MaxVertices> surfaceOutput{};
        unsigned surfaceCount{};
        uint32_t surfaceModel{}, surfaceTree{};
        Clock::time_point surfaceCreated{};

        uint32_t SurfaceTag(PPCContext& ctx, uint8_t* base, unsigned index)
        {
            static uint32_t tags[std::size(SurfaceTags)]{};
            auto& tag = tags[index];
            if (tag) return tag;
            const auto buffer = Scratch();
            const auto intern = Guest::Lookup(InternString);
            if (!buffer || !intern) return 0;
            const auto text = buffer + 0xF100;
            const auto name = SurfaceTags[index];
            memcpy(base + text, name, strlen(name) + 1);
            auto call = ctx;
            call.r1.u32 = buffer + 0xE000;
            call.lr = 0;
            call.r3.u32 = text;
            intern(call,base);
            return tag = call.r3.u32;
        }

        template<size_t N, size_t C>
        unsigned EvaluateSurface(PPCContext& ctx, uint8_t* base, uint32_t entity,
            const SurfaceVertex (&vertices)[N], const SurfaceCorner (&corners)[C])
        {
            Pose poses[std::size(SurfaceTags)]{};
            bool ready[std::size(SurfaceTags)]{};
            V positioned[N]{};
            for (size_t i = 0; i < N; ++i)
            {
                for (const auto& weight : vertices[i].weights)
                {
                    if (!weight.amount) continue;
                    auto& pose = poses[weight.tag];
                    if (!ready[weight.tag])
                    {
                        if (!ReadPose(ctx,base,entity,SurfaceTag(ctx,base,weight.tag),pose))
                            return 0;
                        ready[weight.tag] = true;
                    }
                    positioned[i] = positioned[i] +
                        (pose.origin + pose.WorldVector(weight.position)) * weight.amount;
                }
            }
            for (size_t i = 0; i < C; ++i)
            {
                const auto& c = corners[i];
                const auto point = positioned[c.indices[0]] * c.barycentric[0] +
                                   positioned[c.indices[1]] * c.barycentric[1] +
                                   positioned[c.indices[2]] * c.barycentric[2];
                if (!Finite(point)) return 0;
                surfaceOutput[i] = {point.x,point.y,point.z,0xEB0C155Bu,
                    ((BloodMask::WoundLayer + 1u) << 16) | (c.v << 8) | c.u};
            }
            return C;
        }
    }

    bool SurfaceRequested(uint32_t handle, unsigned role, unsigned lod, unsigned indices)
    {
        constexpr unsigned counts[]{10104,2634,918};
        return handle && handle == surfaceOwner.load() && role == 1 &&
            lod >= 2 && lod <= 4 && indices == counts[lod - 2];
    }

    void ReportSurfaceDraw(uint32_t handle, unsigned tick, unsigned lod)
    {
        surfaceDraw.store((uint64_t(handle) << 32) | (uint64_t(tick & 0x3FFFFFFF) << 2) | (lod - 2));
    }

    void ClearSurface()
    {
        surfaceOwner.store(0);
        surfaceDraw.store(0);
        std::lock_guard lock(surfaceMutex);
        surfaceCount = 0;
    }

    void UpdateSurface(PPCContext& ctx, uint8_t* base, uint32_t requested)
    {
        const auto candidate = requested && requested == labHandle && labActive ? Phase2FEntity(base,requested) : 0;
        if (candidate && base[candidate] == 11 && Phase2FSupported(base,candidate))
        {
            surfaceModel = ReadWord(base,candidate + 508);
            surfaceTree = ReadWord(base,candidate + 552);
            if (OwnsTree(base,candidate,requested,surfaceTree))
            {
                surfaceCreated = Clock::now();
                surfaceDraw.store(0);
                surfaceOwner.store(requested);
                BloodDiag::Log("surface patch attached handle=%08X tree=%08X",requested,surfaceTree);
            }
        }
        const auto handle = surfaceOwner.load();
        if (!handle) return;
        const auto entity = Phase2FEntity(base,handle);
        int seconds{};
        {
            std::lock_guard lock(stickerMutex);
            if (Options().enabled) seconds = Options().seconds;
            else seconds = -1;
        }
        if (!entity || !OwnsTree(base,entity,handle,surfaceTree) ||
            ReadWord(base,entity + 508) != surfaceModel || (base[entity] != 11 && base[entity] != 13) ||
            seconds < 0 || (seconds && Clock::now() - surfaceCreated >= std::chrono::seconds(seconds)))
        {
            ClearSurface();
            return;
        }
        const auto draw = surfaceDraw.load();
        const auto tick = uint32_t(draw) >> 2;
        std::lock_guard lock(surfaceMutex);
        surfaceCount = 0;
        if (uint32_t(draw >> 32) != handle || (poseTick & 0x3FFFFFFF) - tick > 12) return;
        const unsigned lod = unsigned(draw & 3) + 2;
        if (lod == 2) surfaceCount = EvaluateSurface(ctx,base,entity,SurfaceVertices2,SurfaceCorners2);
        else if (lod == 3) surfaceCount = EvaluateSurface(ctx,base,entity,SurfaceVertices3,SurfaceCorners3);
        else if (lod == 4) surfaceCount = EvaluateSurface(ctx,base,entity,SurfaceVertices4,SurfaceCorners4);
        if (poseTick % 120 == 0)
            BloodDiag::Log("surface patch frame tick=%u handle=%08X type=%u lod=%u vertices=%u",
                poseTick,handle,base[entity],lod,surfaceCount);
    }

    int AppendSurface(Blood::WorldVertex* output, int capacity)
    {
        if (Overlay::IsOpen() || !Enabled()) return 0;
        std::lock_guard lock(surfaceMutex);
        if (capacity < int(surfaceCount)) return 0;
        std::copy_n(surfaceOutput.begin(),surfaceCount,output);
        return int(surfaceCount);
    }
