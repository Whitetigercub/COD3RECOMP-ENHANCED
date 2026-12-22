"""Build the consolidated private SP decal backend using the approved native objects."""
from pathlib import Path

out = Path(__file__).resolve().parent
src = out.parent/'phase4surface'
repo = out.parent/'COD3RECOMP-ENHANCED'

def edit(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f'Unexpected Phase 4C.3 input at {old!r}')
    return text.replace(old,new)

for name in ['rules.h','capture.h','bindings.inc','gameplay.inc','station.inc']:
    (out/name).write_text((src/name).read_text())

code=(src/'enemy_wounds.cpp').read_text()
code='#include <span>\n#include "surface_limits.h"\n#include "decal_settings.h"\n'+code
code=code.replace('trackPacketReplay','ActivePacketReplay()')
code=edit(code,'const bool ActivePacketReplay() = privateLaison || std::getenv("COD3_PHASE4_LAB") != nullptr;','''bool ActivePacketReplay()
{
    static const bool diagnostics=privateLaison || std::getenv("COD3_PHASE4_LAB") != nullptr;
    return diagnostics || CharacterDecals::HasSurfaceOwners();
}''')
code=edit(code,'(!Settings::EnemyWoundsEnabled() && !CharacterDecals::Enabled())','!Settings::EnemyWoundsEnabled()')
begin=code.index('void AfterDamage(uint8_t* base, const Hit& hit)')
end=code.index('void Update(PPCContext& ctx, uint8_t* base)',begin)
code=code[:begin]+'''void AfterDamage(uint8_t* base, const Hit& hit)
{
    if (hit.handle) CharacterDecals::Capture(base,hit);
}

'''+code[end:]
begin=code.index('    CharacterDecals::LabSticker(ctx, base);',begin)
end=code.index('extern "C" PPC_FUNC(__imp__sub_823E5828);',begin)
code=code[:begin]+'''    CharacterDecals::LabSticker(ctx,base);
    CharacterDecals::UpdateSurface(ctx,base);
}

void Clear()
{
    CharacterDecals::ClearSurface();
}

int Append(Blood::WorldVertex* output,int capacity)
{
    return CharacterDecals::AppendSurface(output,capacity);
}
}
'''+code[end:]
(out/'enemy_wounds.cpp').write_text(code)

overlay=(src/'overlay.cpp').read_text()
first,rest=overlay.split('\n',1)
if not first.startswith('namespace EnemyWounds::CharacterDecals'):
    raise ValueError(first)
overlay='#include "decal_settings.h"\n'+rest
begin=overlay.index('                        bool characterDecals =')
end=overlay.index('                        changed |= ImGui::Checkbox("Enable Blood"',begin)
overlay=overlay[:begin]+'''                        const bool woundsChanged = ImGui::Checkbox("Character Blood Decals", &g_edit.enemyWounds);
                        if (ImGui::IsItemHovered())
                            ImGui::SetTooltip("Campaign torso hits leave character decals. Independent of world decals.");
                        auto decalOptions=EnemyWounds::CharacterDecals::OptionsForUI();
                        ImGui::BeginDisabled(!g_edit.enemyWounds);
                        bool decalChanged=ImGui::SliderFloat("Character Blood Decal Size", &decalOptions.size, .5f, 3.f, "%.2fx");
                        decalChanged |= ImGui::Checkbox("Randomize Character Blood Decal Size", &decalOptions.variation);
                        decalChanged |= ImGui::SliderInt("Character Blood Decals Per Character", &decalOptions.perCharacter,
                            1, std::min(decalOptions.total, CharacterDecalSettings::MaxPerCharacter));
                        decalChanged |= ImGui::SliderInt("Character Blood Decals Global Limit", &decalOptions.total,
                            1, CharacterDecalSettings::MaxTotal);
                        decalChanged |= ImGui::SliderInt("Character Blood Decal Lifetime", &decalOptions.seconds,
                            0, 600, "%d seconds");
                        if (ImGui::IsItemHovered()) ImGui::SetTooltip("0 keeps decals until character retirement.");
                        if (decalChanged) EnemyWounds::CharacterDecals::ApplyOptions(decalOptions);
                        if (EnemyWounds::CharacterDecals::LabStickerReady() && ImGui::Button("Place Test Lab Blood Decal"))
                            EnemyWounds::CharacterDecals::RequestLabSticker();
                        ImGui::EndDisabled();
'''+overlay[end:]
(out/'overlay.cpp').write_text(overlay)

renderer=(repo/'CoD3Host/blood_render.cpp').read_text()
renderer='#include "surface_limits.h"\n'+renderer
renderer=edit(renderer,'Blood::MaxVertices+EnemyWounds::MaxVertices','Blood::MaxVertices+SurfaceDecalLimits::Vertices')
(out/'blood_render.cpp').write_text(renderer)

settings=(repo/'CoD3Host/settings.cpp').read_text()
if 'key == "character_blood_decals"' not in settings:
    settings=edit(settings,'else if (key == "enemy_wounds")','else if (key == "character_blood_decals" || key == "enemy_wounds")')
    settings=edit(settings,'fprintf(file, "enemy_wounds =','fprintf(file, "character_blood_decals =')
(out/'settings.cpp').write_text(settings)

lines=(src/'relink.cmd').read_text().replace(str(src),str(out)).splitlines()
overlay_cmd=next(line for line in lines if 'overlay.cpp' in line)
for name in ('blood_render','settings'):
    lines.insert(-1,overlay_cmd.replace('overlay.obj',name+'.obj').replace('overlay.cpp',name+'.cpp'))
(out/'relink.cmd').write_text('\n'.join(lines)+'\n')
response=(src/'link.rsp').read_text().replace(str(src),str(out))
for name in ('blood_render','settings'):
    response=edit(response,str(Path('CoD3Host/CMakeFiles/CoD3.dir')/(name+'.cpp.obj')),'"'+str(out/(name+'.obj'))+'"')
(out/'link.rsp').write_text(response)
