#pragma once

namespace CharacterDecals
{
    namespace
    {
        using Clock=std::chrono::steady_clock;
        using CharacterDecalSettings::Options;
        constexpr const char* ConfigPath="character-blood-decals.cfg";
        std::mutex configMutex;

        Options Clamp(Options value)
        {
            value.seconds=std::clamp(value.seconds,0,600);
            value.total=std::clamp(value.total,1,CharacterDecalSettings::MaxTotal);
            value.perCharacter=std::clamp(value.perCharacter,1,std::min(value.total,CharacterDecalSettings::MaxPerCharacter));
            value.size=std::isfinite(value.size)?std::clamp(value.size,.5f,3.f):1.f;
            return value;
        }

        Options Load()
        {
            Options value;
            std::ifstream file(ConfigPath);
            // The first field of older private configs was a second toggle.
            // The campaign setting is authoritative now.
            int legacyToggle{}, seconds{}, perCharacter{}, total{}, variation{};
            if (file >> legacyToggle >> seconds >> perCharacter >> total)
            {
                value.seconds=seconds;
                value.perCharacter=perCharacter;
                value.total=total;
                float size{};
                if (file >> size >> variation) { value.size=size; value.variation=variation==1; }
            }
            return Clamp(value);
        }

        Options& CurrentOptions()
        {
            static Options options=Load();
            return options;
        }

        struct Config : Options { bool enabled{}; };
        Config ReadConfig()
        {
            std::lock_guard lock(configMutex);
            return {CurrentOptions(),Settings::EnemyWoundsEnabled()};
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
    Options OptionsForUI()
    {
        std::lock_guard lock(configMutex);
        return CurrentOptions();
    }
    void ApplyOptions(Options value)
    {
        std::lock_guard lock(configMutex);
        CurrentOptions()=Clamp(value);
        const auto& c=CurrentOptions();
        std::ofstream file(ConfigPath);
        file << "0 " << c.seconds << ' ' << c.perCharacter << ' ' << c.total
             << ' ' << c.size << ' ' << int(c.variation) << '\n';
    }

#include "surface.inc"
#include "lab_sticker.inc"
}
