from pathlib import Path
import re
import subprocess

out = Path(__file__).resolve().parent
work = out.parent
source = work / 'phase4c2'
repo = work / 'COD3RECOMP-ENHANCED'
build = repo / 'build'

def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Unexpected source around {old}')
    return text.replace(old, new)

def relocate(text):
    return text.replace(str(source), str(out)).replace('..\\..\\phase4c2\\', '..\\..\\phase4c3\\')

for name in ['rules.h', 'capture.h', 'bindings.inc', 'gameplay.inc', 'station.inc', 'mp.cmd', 'mp.rsp']:
    (out / name).write_text(relocate((source / name).read_text()))
code = (source / 'enemy_wounds.cpp').read_text()
code = '#include <chrono>\n#include <fstream>\n' + code
code = replace(code, 'Hit BeforeDamage(', '#include "character_decals.inc"\n\nHit BeforeDamage(')
code = replace(code, '|| !Settings::EnemyWoundsEnabled() ||',
               '|| (!Settings::EnemyWoundsEnabled() && !CharacterDecals::Enabled()) ||')
code = replace(code, '    if (!hit.handle) return;','''    if (!hit.handle) return;
    if (CharacterDecals::Enabled()) CharacterDecals::Capture(base, hit);
    if (!Settings::EnemyWoundsEnabled()) return;''')
code = replace(code, '    static bool wasEnabled = false;', '''    CharacterDecals::Update(ctx, base);
    static bool wasEnabled = false;''')
code = replace(code, '        if (wasEnabled) Clear();','''        if (wasEnabled)
        {
            std::lock_guard lock(mutex);
            enemies = {};
        }''')
code = replace(code, 'void Clear()\n{', 'void Clear()\n{\n    CharacterDecals::Clear();')
code = replace(code, 'int Append(Blood::WorldVertex* output, int capacity)', 'static int AppendLivingWounds(Blood::WorldVertex* output, int capacity)')
code = replace(code, '}\nextern "C" PPC_FUNC(__imp__sub_823E5828);', '''int Append(Blood::WorldVertex* output, int capacity)
{
    const int living = AppendLivingWounds(output, capacity);
    return living + CharacterDecals::Append(output + living, capacity - living);
}
}
extern "C" PPC_FUNC(__imp__sub_823E5828);''')
(out / 'enemy_wounds.cpp').write_text(code)

overlay = (work / 'phase2b-visual/overlay.cpp').read_text()
overlay = '''namespace EnemyWounds::CharacterDecals { bool Enabled(); void Toggle(bool); }
''' + overlay
overlay = replace(overlay, '                        const bool woundsChanged', '''                        bool characterDecals = EnemyWounds::CharacterDecals::Enabled();
                        if (ImGui::Checkbox("Character Blood Decals (Experimental)", &characterDecals))
                            EnemyWounds::CharacterDecals::Toggle(characterDecals);
                        const bool woundsChanged''')
(out / 'overlay.cpp').write_text(overlay)
cache = (build/'CMakeCache.txt').read_text()
ninja = re.search(r'^CMAKE_MAKE_PROGRAM:FILEPATH=(.*)$', cache, re.M)[1]
target = r'CoD3Host\CMakeFiles\CoD3.dir\overlay.cpp.obj'
cmd = subprocess.check_output([ninja, '-t', 'commands', target], cwd=build, text=True).splitlines()[-1]
cmd = cmd.replace('/Fo'+target, '/Fo"'+str(out/'overlay.obj')+'"')
cmd = cmd.replace(str(repo/'CoD3Host/overlay.cpp'), str(out/'overlay.cpp'))
# Ninja uses forward slashes for absolute sources.
cmd = cmd.replace((repo/'CoD3Host/overlay.cpp').as_posix(), (out/'overlay.cpp').as_posix())
cmd = cmd.replace('-c --', '/I"'+str(repo/'CoD3Host')+'" -c --')
if 'phase4c3' not in cmd or str(out/'overlay.obj') not in cmd or not any(p in cmd for p in (str(out/'overlay.cpp'), (out/'overlay.cpp').as_posix())):
    raise ValueError(cmd)
script = relocate((source/'relink.cmd').read_text()).splitlines()
script.insert(-1, cmd + ' || exit /b 1')
(out/'relink.cmd').write_text('\n'.join(script)+'\n')
response = relocate((source/'link.rsp').read_text())
(out/'link.rsp').write_text(replace(response, '"'+str(work/'phase2b-visual/overlay.obj')+'"', '"'+str(out/'overlay.obj')+'"'))
