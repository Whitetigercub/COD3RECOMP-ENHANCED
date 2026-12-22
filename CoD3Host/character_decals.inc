#pragma once

namespace CharacterDecals
{
    namespace
    {
        using Clock=std::chrono::steady_clock;
        using CharacterDecalSettings::Options;
        struct Config : Options { bool enabled{}; };
        Config ReadConfig()
        {
            const auto settings = Settings::Get();
            return {settings.characterDecals, settings.enemyWounds};
        }

        uint32_t Resolve(const uint8_t* base, uint32_t handle, uint32_t model, uint32_t actor)
        {
            if (const auto entity=ResolveOwner(base,handle,model,actor))
                return base[entity]==11 ? entity : 0;
            const auto corpse=ResolveOwner(base,handle,model,0);
            return corpse && base[corpse]==13 ? corpse : 0;
        }

        bool OwnsTree(const uint8_t* base,uint32_t entity,uint32_t handle,uint32_t tree)
        {
            return Pointer(tree) && ReadWord(base,entity+552)==tree && ReadWord(base,tree+12)==handle;
        }
    }

    bool Enabled() { return Settings::EnemyWoundsEnabled(); }
#include "character_decal_surface.inc"
}
