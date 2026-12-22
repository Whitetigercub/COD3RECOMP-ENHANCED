"""Add the exact private Laison registry profile to the 3I.2 diagnostic build."""
from pathlib import Path
src=Path(__file__).resolve().parents[1]/"phase3i2"
dst=Path(__file__).resolve().parent

def edit(old,new):
    global code
    if code.count(old)!=1:
        raise ValueError(f"3I.2 template drift: {old}")
    code=code.replace(old,new)

for name in ("capture.h","bindings.inc"):
    (dst/name).write_bytes((src/name).read_bytes())
for name in ("link.rsp","compile.cmd"):
    code=(src/name).read_text().replace(str(src),str(dst))
    for obj in ("window.obj","table_trace.obj","render_d3d11.obj"):
        if obj!="render_d3d11.obj":
            code=code.replace(str(dst/obj),str(src/obj))
    if name=="compile.cmd":
        code="\n".join(line for line in code.splitlines() if not any(n in line for n in ("window.cpp","table_trace.cpp")))
    (dst/name).write_text(code+"\n")

code=(src/"enemy_wounds.cpp").read_text()
edit('#include "kernel.h"', '#include "kernel.h"\n#include "modules.h"')
edit("bool inChambois;",'''bool inChambois;
bool inPrivateLaison;
const bool privateLaison = [] {
    const auto* profile = getenv("COD3_I3_PROFILE");
    return profile && std::string_view(profile) == "laison-154";
}();''')
edit("    if (!inChambois) return;\n    for (auto& subject",'''    inPrivateLaison = privateLaison && std::string_view(Modules::LoadedName()) == "laison";
    if (!inChambois) return;
    for (auto& subject''')
edit("    if (!inChambois || Coop::GetMode() != Coop::Mode::Off)","    if ((!inChambois && !inPrivateLaison) || Coop::GetMode() != Coop::Mode::Off)")
edit("&& (inChambois || (passive && Phase2FSupported(base,entity)))", "&& (inChambois || ((passive || inPrivateLaison) && Phase2FSupported(base,entity)))")
edit("  if(count!=96||!Pointer(list))continue;",'''  const unsigned stockCount=inPrivateLaison?148:90;
  if(count!=stockCount+6||!Pointer(list))continue;''')
edit("   if(i<90)continue;","   if(i<stockCount)continue;")
edit("    if (!passive && !drawingAsset.actor.handle) return;", "    if (!passive && !privateLaison && !drawingAsset.actor.handle) return;")
edit("    if(passive) {\n        if(nativePackets.erase(address)){","    if(passive || privateLaison) {\n        if(nativePackets.erase(address)){")
edit("if(passive && (address<12 || event.sent!=tail()))","if((passive || privateLaison) && (address<12 || event.sent!=tail()))")
edit("        if(passive) {\n            // Guest submission","        if(passive || privateLaison) {\n            // Guest submission")
edit(" if(!passive && d.eligible&&d.role)d.valid=DRegistry(base,d);",''' if(!passive && d.eligible&&d.role) {
     d.valid=DRegistry(base,d);
     if (inPrivateLaison) {
         static unsigned attempts[2]{};
         if(attempts[!!d.valid]++<32)
             fprintf(PoseLog(),"I3-REG h=%08X part=%u lod=%u valid=%u registry=%08X alias=%08X skeleton=%08X\\n",
                 a.handle,d.role,d.lod,d.valid,d.registry,d.alias,d.skeleton);
     }
 }''')
edit("if ((passive || (selected && event.actor.handle == selected)) && pass == 5",
     "if ((passive || (privateLaison && event.choice.check==2) || (selected && event.actor.handle == selected)) && pass == 5")
edit("const bool same = (passive || (selected && item->second.draw.actor.handle == selected)) &&",
     "const bool same = (passive || (privateLaison && item->second.draw.choice.check==2) || (selected && item->second.draw.actor.handle == selected)) &&")
edit("    if (!inChambois || poseTick % 12) return;",
     "    if ((!inChambois && !inPrivateLaison) || poseTick % 12) return;")
edit("    if (!focusActor.load() || !inChambois) return;",
     "    if (!focusActor.load() || (!inChambois && !inPrivateLaison)) return;")
(dst/"enemy_wounds.cpp").write_text(code)
(dst/"render_d3d11.cpp").write_bytes((src/"render_d3d11.cpp").read_bytes())

code=(src/"live_geometry.inc").read_text()
edit("uint32_t indexCount = 0)","uint32_t indexCount = 0, uint64_t epoch = 0)")
edit('lod=%u part=%u stock=%u actual=%u\\n','lod=%u part=%u stock=%u actual=%u epoch=%llu\\n')
edit("actor.part, actor.indices, indexCount);","actor.part, actor.indices, indexCount, (unsigned long long)epoch);")
edit('CorpseDrawLog("gpu-retirement-pending", corpseGeometry.owner);','CorpseDrawLog("gpu-retirement-pending", corpseGeometry.owner, {}, 0, corpseGeometry.epoch);')
edit('CorpseDrawLog(result == S_OK ? "gpu-release" : "gpu-device-removed", retired.owner);','CorpseDrawLog(result == S_OK ? "gpu-release" : "gpu-device-removed", retired.owner, {}, 0, retired.epoch);')
edit('CorpseDrawLog("substituted", actor.handle, actor, command.indexCount);','CorpseDrawLog("substituted", actor.handle, actor, command.indexCount, actor.selectionEpoch);')
(dst/"live_geometry.inc").write_text(code)
