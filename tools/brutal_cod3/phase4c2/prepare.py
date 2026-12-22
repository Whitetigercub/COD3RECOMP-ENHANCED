from pathlib import Path

out = Path(__file__).resolve().parent
src = out.parent / 'phase4c1'
for name in ['rules.h','capture.h','bindings.inc','relink.cmd','link.rsp','mp.cmd','mp.rsp']:
    content = (src/name).read_text().replace(str(src),str(out))
    (out/name).write_text(content.replace('..\\..\\phase4c1\\', '..\\..\\phase4c2\\'))
code = (src/'enemy_wounds.cpp').read_text()
# The lab also submits masked depth packets that are decoded again for color.
# Reuse Laison's identity, expiry and tail checks without changing map identity.
prefix, separator, packets = code.partition('    if (!passive && !privateLaison && !drawingAsset.actor.handle)')
if not separator or packets.count('privateLaison') != 5:
    raise RuntimeError('Unexpected packet implementation')
prefix = prefix.replace('FILE* PoseLog()', '''const bool trackPacketReplay = privateLaison || std::getenv("COD3_PHASE4_LAB") != nullptr;

FILE* PoseLog()''', 1)
code = prefix + (separator+packets).replace('privateLaison', 'trackPacketReplay')
# Keep the lab camera on the actual corpse even before binding and after off.
code = code.replace('const auto selected = renderLocalCorpse.load();\n    const auto entity = Phase2FEntity(base, selected);',
    '''const auto selected = labActive && Phase2FDead(base, Phase2FEntity(base,labHandle))
        ? labHandle : renderLocalCorpse.load();
    const auto entity = Phase2FEntity(base, selected);''', 1)
code = code.replace('const float range = 106.f;', 'const float range = labActive && stage == 2 ? 300.f : 106.f;')
(out/'enemy_wounds.cpp').write_text(code)
station = (src/'station.inc').read_text()
# Entry still requires standing on the room floor. A blast can lift the
# player off the floor without leaving the station or changing generation.
station = station.replace('std::abs(p.z - 480) < 2',
    '''(std::abs(p.z - 480) < 2 || (attempted && p.z >= 480 && p.z < 560 &&
           Phase2FEntity(base,labHandle)))''')
station = station.replace('bool labActive{};', '''bool labActive{};
Region LabRegion()
{
    const auto name = std::getenv("COD3_PHASE4_LAB_REGION");
    return labActive && name ? ParseRegion(name) : Region::None;
}''').replace('        const auto org = Scratch()', '''        if (LabRegion()==Region::Head && !Phase4HelmetReady(base,e)) continue;
        const auto org = Scratch()''')
(out/'station.inc').write_text(station)
gate = (src/'gameplay.inc').read_text()
key = 'region = regions[(handle ^ (handle >> 14)) % count];'
if gate.count(key)!=1:
    raise RuntimeError('Unexpected Phase 4C.1 gameplay selector')
gate = gate.replace(key, '''const auto requested = LabRegion();
        if (requested == Region::Head && count != regions.size()) return;
        region = requested == Region::None ? regions[(handle ^ (handle >> 14)) % count] : requested;''')
(out/'gameplay.inc').write_text(gate)
