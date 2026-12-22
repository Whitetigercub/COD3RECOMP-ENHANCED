#pragma once

namespace CharacterDecalSettings
{
    constexpr int MaxPerCharacter=16, MaxTotal=60;
    struct Options
    {
        int seconds{}, perCharacter{5}, total{MaxTotal};
        float size{1.f};
        bool variation{};
    };
}

namespace EnemyWounds::CharacterDecals
{
    CharacterDecalSettings::Options OptionsForUI();
    void ApplyOptions(CharacterDecalSettings::Options options);
    bool HasSurfaceOwners();
    bool LabStickerReady();
    void RequestLabSticker();
}
