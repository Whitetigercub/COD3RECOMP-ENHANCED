"""Build a separate read-only classifier trace, never part of the playback build."""
from pathlib import Path
src = Path(__file__).resolve().parent
dst = src.parent/'phase4c2probe'
dst.mkdir(exist_ok=True)
for name in ['enemy_wounds.cpp','rules.h','capture.h','bindings.inc','station.inc','relink.cmd','link.rsp','run.py']:
    (dst/name).write_text((src/name).read_text().replace(str(src),str(dst)))
gate = (src/'gameplay.inc').read_text()
key = 'void ObserveGameplayDeath('
assert gate.count(key)==1
gate = gate.replace(key, r'''void ReportCampaignDefinitions(const uint8_t* base)
{
    static bool logged{};
    if (!labActive || logged || !labHandle) return;
    auto* out = Phase3ALog();
    const auto list = ReadGameplayWord(base,0x82A2A2E0u);
    if (!Pointer(list) || !out) return;
    logged=true;
    for (unsigned id=1; id<160; ++id) {
        const auto def=ReadGameplayWord(base,list+4*id);
        if (!Pointer(def)) continue;
        char value[40]{};
        if (!ReadGameplayBytes(base,ReadGameplayWord(base,def+8),value,sizeof(value)-1)) continue;
        fprintf(out,"REGISTERED id=%u name=%s shotgun=%u\n",id,value,unsigned(GameplayShotgun(base,id)));
    }
    fflush(out);
}

void ObserveGameplayDeath(''')
(dst/'gameplay.inc').write_text(gate)
code = (dst/'enemy_wounds.cpp').read_text()
key = '    LabFrame(ctx, base);'
assert code.count(key)==1
(dst/'enemy_wounds.cpp').write_text(code.replace(key,key+'\n    EnemyWounds::ReportCampaignDefinitions(base);'))
