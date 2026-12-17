"""Generate a private observation build from the preserved 3F staging tree."""
import argparse
import shutil
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("work", type=Path)
work = parser.parse_args().work.resolve()
src, dst = work / "phase3f", work / "phase3i"
dst.mkdir(exist_ok=True)
here = Path(__file__).parent

def edit(old, new):
    global code
    if code.count(old) != 1:
        raise ValueError(f"3F template drift: {old}")
    code = code.replace(old, new)

for name in ("capture.h", "live_geometry.inc"):
    shutil.copyfile(src/name, dst/name)
shutil.copyfile(here/"bindings.inc", dst/"bindings.inc")
for name in ("compile.cmd", "link.rsp"):
    code = (src/name).read_text().replace(str(src),str(dst))
    code = code.replace(str(dst/"gpu.obj"),str(src/"gpu.obj"))
    (dst/name).write_text(code)

code = (src/"enemy_wounds.cpp").read_text()
edit('thread_local CapturedActor captureActor;', '''thread_local CapturedActor captureActor;
thread_local CapturedActor observed;
static const bool passive = [] {
    auto mode = getenv("COD3_I1_STOCK");
    return mode && !strcmp(mode,"laison");
}();''')
edit('&& inChambois && (base[entity]==11', '&& (inChambois || (passive && Phase2FSupported(base,entity))) && (base[entity]==11')
edit('if(d.eligible&&d.role)d.valid=', 'if(!passive && d.eligible&&d.role)d.valid=')
# Armed stock actors can queue the whole 96-slot palette. Compare only
# the first 92 transforms, with the offset and part guards below.
edit('&& count==92 && a.bones>=92', '&& (count==92 || (passive && a.type==11 && count==96 && a.bones==96)) && a.bones>=92')
edit('    const auto mesh=ReadWord(base,command+128);', '''    if(passive && dNow.role){
        static unsigned samples=0;
        if(samples++<200)
            fprintf(PoseLog(),"I1-QUEUE h=%08X type=%u owner=%08X bones=%u parts=%u off=%u count=%u diff=%u lod=%u n=%u mesh=%08X source=%08X\\n",
                a.handle,a.type,a.owner,a.bones,base[a.model+170],base[a.model+105],count,diff,dNow.lod,indices,ReadWord(base,command+128),cMesh);
    }
    const auto mesh=ReadWord(base,command+128);''')
edit('if(dNow.valid && diff==0){', '''if(passive && (!dNow.role || mesh!=dNow.mesh || mesh!=cMesh || a.owner!=a.handle ||
        !Pointer(a.tree) || (a.bones!=92 && !(a.type==11 && a.bones==96 && base[a.model+170]==2 && base[a.model+105]==92)) || !Phase2FSupported(base,a.entity) ||
        Phase2FEntity(base,a.handle)!=a.entity || !Pointer(slot))) return;
    if((passive || dNow.valid) && diff==0){''')
edit('const auto previous = drawingAsset;', '''const auto previous = drawingAsset;
    if(passive) drawingAsset={};''')
edit('if(drawingAsset.actor.handle && d.valid){', '''if(passive && drawingAsset.actor.handle){
        const auto& a=drawingAsset.actor;
        static unsigned dispatch=0;
        if(dispatch++<20) fprintf(PoseLog(),"I1-DISPATCH h=%08X recorded=%08X diff=%u\\n",a.handle,drawingAsset.capture.handle,drawingAsset.diff);
        if(!drawingAsset.capture.handle || !Pointer(a.tree) ||
           Phase2FEntity(base,a.handle)!=a.entity || ReadWord(base,a.entity+508)!=a.model ||
           ReadWord(base,a.entity+552)!=a.tree || ReadWord(base,a.tree+12)!=a.handle ||
           ReadWord(base,drawingAsset.command+128)!=d.mesh ||
           Coop::ModelSlot(base,a.entity,d.role==1?0:2)!=drawingAsset.slot ||
           !Phase2FSupported(base,a.entity)) drawingAsset={};
    }
    if(drawingAsset.actor.handle && d.valid){''')
edit('DChoice choice; CapturedActor capture;', 'DChoice choice; CapturedActor capture; std::array<uint32_t,4> sent{}; unsigned emittedAt{};')
edit('std::mutex assetDrawMutex;', 'std::mutex assetDrawMutex; unsigned observationPresent{};')
edit('if (!drawingAsset.actor.handle) return;', 'if (!passive && !drawingAsset.actor.handle) return;')
edit('nativePackets[address] = drawingAsset;', '''if(passive) {
        if(nativePackets.erase(address)){
            static unsigned overwrites=0;
            if(overwrites++<12) fprintf(PoseLog(),"I1-OVERWRITE addr=%08X\\n",address);
        }
        if(!drawingAsset.capture.handle || address<12) return;
        drawingAsset.emittedAt=observationPresent;
        static unsigned sent=0;
        if(sent++<20) fprintf(PoseLog(),"I1-SENT h=%08X addr=%08X\\n",drawingAsset.actor.handle,address);
        for(unsigned i=0;i<4;i++) drawingAsset.sent[i]=Guest::Read32(base,address-4*i);
    }
    nativePackets[address] = drawingAsset;''')
edit('captureActor={};\n    using namespace EnemyWounds;', 'observed.handle=0;\n    captureActor={};\n    using namespace EnemyWounds;')
edit('if (selected && event.actor.handle == selected && pass == 5 && mask && event.capture.handle)', '''if(passive && (address<12 || event.sent!=tail())){
            static unsigned misses=0;
            if(misses++<20) fprintf(PoseLog(),"I1-REJECT packet=%08X\\n",address);
            return;
        }
        if ((passive || (selected && event.actor.handle == selected)) && pass == 5 && mask && event.capture.handle)''')
edit('const bool same = selected && item->second.draw.actor.handle == selected &&', 'const bool same = (passive || (selected && item->second.draw.actor.handle == selected)) &&')
edit('if (a.handle == renderLocalCorpse.load() && d.role', '''if(passive && event.capture.handle) {
        observed=event.capture;
        observed.mode=pass;
        observed.mask=mask;
        fprintf(PoseLog(),"%u I1 h=%08X type=%u tree=%08X owner=%08X model=%08X cmd=%08X packet=%08X lod=%u part=%u n=%u diff=%u pass=%u age=%u present=%u\\n",
            a.tick,a.handle,a.type,a.tree,a.owner,a.model,event.command,address,d.lod,d.role,event.indices,event.diff,pass,observationPresent-event.emittedAt,observationPresent);
        return;
    }
    if (a.handle == renderLocalCorpse.load() && d.role''')
edit('depthPackets.clear();', '''depthPackets.clear();
        if(passive) {
            // Guest submission can lead the consumer's presentation boundary.
            // Expire unconsumed tags separately from same-present depth replay.
            ++observationPresent;
            std::erase_if(nativePackets, [](const auto& pair) {
                return observationPresent-pair.second.emittedAt>2;
            });
        }''')
(dst/"enemy_wounds.cpp").write_text(code)

code=(src/"render_d3d11.cpp").read_text()
edit('    void ExecuteDraw(const RenderState::DrawCommand& command)', '''    #include "bindings.inc"
    void ExecuteDraw(const RenderState::DrawCommand& command)''')
edit('if (layerQuery != nullptr) LayerQueryEnd(layerQuery, command);','''if (activeObservation == &command) RecordBindings(command);
        if (layerQuery != nullptr) LayerQueryEnd(layerQuery, command);''')
edit('UseCorpseGeometry(command, captureActor);', '''UseCorpseGeometry(command, captureActor);
            if(observed.handle && !captureActor.handle) activeObservation=&command;''')
edit('            ExecuteDraw(command);\n        }\n    }\n    captureActor={};','''            ExecuteDraw(command);
            activeObservation=nullptr;
        }
    }
    observed.handle=0;
    captureActor={};''')
edit('#include "render.h"\n#include "capture.h"', '''#include "render.h"
#include "capture.h"
extern thread_local CapturedActor observed;''')
(dst/"render_d3d11.cpp").write_text(code)
