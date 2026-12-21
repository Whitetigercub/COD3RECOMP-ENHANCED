from pathlib import Path

out = Path(__file__).resolve().parent
src = out.parent / 'phase4c'
for name in ['rules.h','capture.h','bindings.inc','relink.cmd','link.rsp']:
    (out/name).write_text((src/name).read_text().replace(str(src),str(out)))
code = (src/'enemy_wounds.cpp').read_text()
def edit(old,new):
    global code
    assert code.count(old)==1,old
    code=code.replace(old,new)

edit('#include "gameplay.inc"', '#include "station.inc"\n#include "gameplay.inc"')
edit('    Phase3AFrame(ctx, base);','    LabFrame(ctx, base);\n    Phase3AFrame(ctx, base);')
edit('if (!inPrivateLaison || Coop::GetMode()', 'if ((!inPrivateLaison && !labActive) || Coop::GetMode()')
edit('role==3 && (!inPrivateLaison ||','role==3 && ((!inPrivateLaison && !labActive) ||')
edit('    EnemyWounds::ObserveGameplayDeath(ctx, base);','''    const auto victim = ctx.r3.u32;
    const auto handle = EnemyWounds::Pointer(victim) ? Guest::Read32(base,victim+500) : 0;
    EnemyWounds::ObserveGameplayDeath(ctx, base);''')
edit('    __imp__sub_823E5828(ctx, base);','''    __imp__sub_823E5828(ctx, base);
    using namespace EnemyWounds;
    if (GameplayRegion(handle, victim) != Region::None) {
        const auto component = Phase2FEntity(base,handle)==victim ? ReadGameplayWord(base,victim+520) : 0;
        const auto sim = Pointer(component) && ReadGameplayWord(base,component)==victim ?
            ReadGameplayWord(base,component+1384) : 0;
        if (!Pointer(sim)) gameplayDeaths.erase(handle);
        if (auto* file=Phase3ALog()) {
            fprintf(file,"%u NATIVE-PHYSICS h=%08X component=%08X sim=%08X eligible=%u\\n",
                    poseTick,handle,component,sim,unsigned(Pointer(sim)));
            fflush(file);
        }
    }''')
(out/'enemy_wounds.cpp').write_text(code)
gate=(src/'gameplay.inc').read_text().replace('!inPrivateLaison ||','(!inPrivateLaison && !labActive) ||')
gate=gate.replace('if (Phase2FEntity(base, handle) != entity', 'if ((labActive && handle != labHandle) || Phase2FEntity(base, handle) != entity')
(out/'gameplay.inc').write_text(gate)
