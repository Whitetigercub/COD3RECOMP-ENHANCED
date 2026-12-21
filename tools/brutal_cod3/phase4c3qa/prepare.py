"""Build the private Test Lab sticker review from the prepared 7337e31 output."""
from pathlib import Path

out = Path(__file__).resolve().parent
src = out.parent / 'phase4c3'

def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Unexpected Phase 4C.3 source around {old!r}')
    return text.replace(old, new)

for name in ['rules.h', 'capture.h', 'bindings.inc', 'gameplay.inc', 'station.inc', 'link.rsp', 'relink.cmd']:
    text = (src / name).read_text().replace(str(src), str(out))
    (out / name).write_text(text)

code = (src / 'enemy_wounds.cpp').read_text()
code = edit(code, '    CharacterDecals::Update(ctx, base);', '''    CharacterDecals::LabSticker(ctx, base);
    CharacterDecals::Update(ctx, base);''')
(out / 'enemy_wounds.cpp').write_text(code)

decals = (src / 'character_decals.inc').read_text()
decals = edit(decals, '            bool reportedCorpsePose{};', '''            bool reportedCorpsePose{};
            bool labTest{};''')
decals = edit(decals, '    void Capture(uint8_t* base, const Hit& hit)', '''    void Capture(uint8_t* base, const Hit& hit, bool labTest = false)''')
decals = edit(decals, '            int32_t(Guest::Read32(base, entity + 776)) >= hit.health) return;', '''            (!labTest && int32_t(Guest::Read32(base, entity + 776)) >= hit.health)) return;''')
decals = edit(decals, 'Clock::now(), 235};', 'Clock::now(), 235, false, labTest};')
decals = edit(decals, 'BloodDiag::Log("character decal attached handle=%08X tree=%08X", hit.handle, tree);',
    '''BloodDiag::Log("character decal attached handle=%08X tree=%08X source=%s mask=%u",
                       hit.handle, tree, labTest ? "lab-button" : "native-damage", layer);''')
decals = edit(decals, '    void Update(PPCContext& ctx, uint8_t* base)', '''#include "lab_sticker.inc"

    void Update(PPCContext& ctx, uint8_t* base)''')
decals = edit(decals, '            wound.up = pose.WorldVector(wound.localUp);', '''            wound.up = pose.WorldVector(wound.localUp);
            if (sticker.labTest && poseTick % 120 == 0)
                BloodDiag::Log("lab sticker pose tick=%u handle=%08X type=%u center=%.2f,%.2f,%.2f normal=%.3f,%.3f,%.3f",
                    poseTick, sticker.handle, base[entity], wound.center.x, wound.center.y, wound.center.z,
                    Unit(Cross(wound.right, wound.up)).x, Unit(Cross(wound.right, wound.up)).y,
                    Unit(Cross(wound.right, wound.up)).z);''')
(out / 'character_decals.inc').write_text(decals)

overlay = (src / 'overlay.cpp').read_text()
overlay = edit(overlay, 'void Toggle(bool);', 'void Toggle(bool); bool LabStickerReady(); void RequestLabSticker();')
overlay = edit(overlay, '                        const bool woundsChanged',
    '''                        if (characterDecals && EnemyWounds::CharacterDecals::LabStickerReady() &&
                            ImGui::Button("Place Test Lab Blood Sticker"))
                            EnemyWounds::CharacterDecals::RequestLabSticker();
                        const bool woundsChanged''')
(out / 'overlay.cpp').write_text(overlay)
