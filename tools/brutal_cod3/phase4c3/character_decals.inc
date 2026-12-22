#pragma once

// Included by both the normal and private campaign wound translation units.
namespace CharacterDecals
{
    namespace
    {
        using Clock = std::chrono::steady_clock;
        constexpr int Capacity = MaxEnemies * WoundsPerEnemy;
        struct Config
        {
            bool enabled{};
            int seconds{}, perCharacter{5}, total{Capacity};
        };

        Config Load()
        {
            Config config;
            std::ifstream file("character-blood-decals.cfg");
            int enabled{};
            if (file >> enabled >> config.seconds >> config.perCharacter >> config.total)
            {
                config.enabled = enabled == 1;
                config.seconds = std::clamp(config.seconds, 0, 600);
                config.perCharacter = std::clamp(config.perCharacter, 1, WoundsPerEnemy);
                config.total = std::clamp(config.total, 1, Capacity);
                return config;
            }
            return {};
        }

        Config& Options()
        {
            static Config config = Load();
            return config;
        }

        struct Sticker
        {
            Wound wound{};
            uint32_t handle{}, model{}, actor{}, tree{}, mask{};
            Clock::time_point created{};
            unsigned alpha{};
            bool reportedCorpsePose{};
        };

        std::mutex stickerMutex;
        std::array<Sticker, Capacity> stickers{};

        uint32_t Resolve(const uint8_t* base, uint32_t handle, uint32_t model, uint32_t actor)
        {
            if (const auto entity = ResolveOwner(base, handle, model, actor))
                return base[entity] == 11 ? entity : 0;
            const auto corpse = ResolveOwner(base, handle, model, 0);
            return corpse && base[corpse] == 13 ? corpse : 0;
        }

        bool OwnsTree(const uint8_t* base, uint32_t entity, uint32_t handle, uint32_t tree)
        {
            return Pointer(tree) && Guest::Read32(base, entity + 552) == tree &&
                Guest::Read32(base, tree + 12) == handle;
        }
    }

    bool Enabled()
    {
        std::lock_guard lock(stickerMutex);
        return Options().enabled;
    }

    void Toggle(bool enabled)
    {
        std::lock_guard lock(stickerMutex);
        auto& options = Options();
        options.enabled = enabled;
        if (!enabled) stickers = {};
        std::ofstream file("character-blood-decals.cfg");
        file << enabled << ' ' << options.seconds << ' ' << options.perCharacter << ' ' << options.total << '\n';
    }

    void Capture(uint8_t* base, const Hit& hit)
    {
        // Restrict anchors to the central torso to reduce overlap with cut surfaces.
        if (BloodMath::Dot(hit.point, hit.point) > 9.f * 9.f) return;
        std::lock_guard lock(stickerMutex);
        const auto& options = Options();
        if (!options.enabled) return;
        const auto entity = Resolve(base, hit.handle, hit.model, hit.actor);
        if (!entity) return;
        const auto tree = Guest::Read32(base, entity + 552);
        if (
            !OwnsTree(base,entity,hit.handle,tree) ||
            int32_t(Guest::Read32(base, entity + 776)) >= hit.health) return;
        auto last = stickers.begin() + options.total;
        auto available = last;
        auto oldest = stickers.begin();
        auto oldestOwned = last;
        int owned = 0;
        for (auto item = stickers.begin(); item != last; ++item)
        {
            if (!item->handle && available == last) available = item;
            if (item->created < oldest->created) oldest = item;
            if (item->handle != hit.handle) continue;
            ++owned;
            if (oldestOwned == last || item->created < oldestOwned->created) oldestOwned = item;
        }
        auto selected = owned >= options.perCharacter ? oldestOwned : available != last ? available : oldest;
        auto wound = MakeWound(hit);
        wound.localRight = wound.localRight * 0.62f;
        wound.localUp = wound.localUp * 0.62f;
        const unsigned layer = (std::bit_cast<uint32_t>(hit.point.y) ^ std::bit_cast<uint32_t>(hit.point.z)) % BloodMask::Layers;
        *selected = {wound, hit.handle, hit.model, hit.actor, tree, (layer + 1u) << 16, Clock::now(), 235};
        BloodDiag::Log("character decal attached handle=%08X tree=%08X", hit.handle, tree);
    }

    void Update(PPCContext& ctx, uint8_t* base)
    {
        std::lock_guard lock(stickerMutex);
        const auto& options = Options();
        if (!options.enabled) return;
        const auto now = Clock::now();
        for (auto& sticker : stickers)
        {
            if (!sticker.handle) continue;
            const auto entity = Resolve(base, sticker.handle, sticker.model, sticker.actor);
            const float remaining = float(options.seconds) - std::chrono::duration<float>(now - sticker.created).count();
            if (!entity || !OwnsTree(base, entity, sticker.handle, sticker.tree) ||
                (options.seconds && remaining <= 0))
            {
                BloodDiag::Log("character decal released handle=%08X reason=%s", sticker.handle,
                    entity && OwnsTree(base, entity, sticker.handle, sticker.tree) ? "lifetime" : "owner");
                sticker = {};
                continue;
            }
            Pose pose;
            auto& wound = sticker.wound;
            wound.visible = ReadPose(ctx, base, entity, wound.tag, pose);
            if (!wound.visible) continue;
            if (base[entity] == 13 && !sticker.reportedCorpsePose)
            {
                BloodDiag::Log("character decal corpse pose handle=%08X tree=%08X", sticker.handle, sticker.tree);
                sticker.reportedCorpsePose = true;
            }
            sticker.alpha = options.seconds ? unsigned(235 * std::clamp(remaining, 0.f, 1.f)) : 235;
            wound.center = pose.origin + pose.WorldVector(wound.point);
            wound.right = pose.WorldVector(wound.localRight);
            wound.up = pose.WorldVector(wound.localUp);
        }
    }

    void Clear()
    {
        std::lock_guard lock(stickerMutex);
        stickers = {};
    }

    int Append(Blood::WorldVertex* output, int capacity)
    {
        std::lock_guard lock(stickerMutex);
        if (!Options().enabled || Overlay::IsOpen()) return 0;
        int count = 0;
        for (const auto& sticker : stickers)
        {
            if (capacity - count < 6) break;
            if (!sticker.handle || !sticker.wound.visible || !sticker.alpha) continue;
            const auto& w = sticker.wound;
            const V corners[] = {w.center-w.right-w.up, w.center+w.right-w.up,
                                 w.center+w.right+w.up, w.center-w.right+w.up};
            constexpr uint32_t uv[] = {0, 255, 65535, 255 << 8};
            const uint32_t color = (sticker.alpha << 24) | 0x0C155B;
            for (const int index : {0, 1, 2, 0, 2, 3})
                output[count++] = {corners[index].x, corners[index].y, corners[index].z, color, sticker.mask | uv[index]};
        }
        return count;
    }
}
