"""Stage the private Phase 4 runtime on the tested Phase 3I.3 build."""
from pathlib import Path
src=Path(__file__).resolve().parents[1]/"phase3i3"
dst=Path(__file__).resolve().parent

def edit(old,new):
    global code
    if code.count(old)!=1:
        raise ValueError(f"3I.3 template drift: {old}")
    code=code.replace(old,new)

for name in ("compile.cmd","link.rsp"):
    (dst/name).write_text((src/name).read_text().replace(str(src),str(dst)))
(dst/"bindings.inc").write_bytes((src/"bindings.inc").read_bytes())

code=(src/"capture.h").read_text()
edit("#include <cstdint>",'''#include <cstdint>
#include <string_view>
#include <initializer_list>

enum class Region : uint32_t { None, Head, LeftArm, RightArm, LeftLeg, RightLeg };
inline const char* RegionName(Region region)
{
    switch(region) {
    case Region::Head: return "head";
    case Region::LeftArm: return "left-arm";
    case Region::RightArm: return "right-arm";
    case Region::LeftLeg: return "left-leg";
    case Region::RightLeg: return "right-leg";
    default: return "stock";
    }
}
inline Region ParseRegion(std::string_view name)
{
    for (auto r : {Region::Head,Region::LeftArm,Region::RightArm,Region::LeftLeg,Region::RightLeg})
        if (name==RegionName(r)) return r;
    return Region::None;
}
extern Region corpseRegion; // protected by corpseSelectionMutex''')
edit("    uint64_t selectionEpoch{};","    uint64_t selectionEpoch{};\n    Region region{};")
(dst/"capture.h").write_text(code)

code=(src/"enemy_wounds.cpp").read_text()
edit('#include "modules.h"', '#include "modules.h"\n#include "capture.h"')
edit("void Phase3AControl(const uint8_t* base, FILE* file)",'''Region requestedRegion = Region::LeftArm;
uint32_t requestedHandle{};
bool Phase4HelmetReady(const uint8_t* base, uint32_t entity);

void Phase3AControl(const uint8_t* base, FILE* file)''')
edit('    if ((action == "on" || action == "off") && fields == 2)', '''    const auto region=ParseRegion(action);
    if(region!=Region::None && (fields==2 || fields==3))
    {
        RevokeCorpseSelection();
        requestedRegion=region;
        requestedHandle=fields==3?handle:0;
        phase3aBound.clear();
        phase3aPending.clear();
        {
            std::lock_guard lock(phase3aDrawMutex);
            phase3aDraws.clear();
        }
        phase3aEnabled=!phase3aStopped;
        phase3aCollectStock.store(phase3aEnabled);
        fprintf(file,"%u REGION region=%s requested=%08X enabled=%u\\n",poseTick,
                RegionName(region),requestedHandle,unsigned(phase3aEnabled));
    }
    else if ((action == "on" || action == "off") && fields == 2)''')
edit("            std::erase_if(phase3aDraws, [](const auto& entry) { return !entry.second.bound; });",
     "            phase3aDraws.clear();")
edit("    if ((!inChambois && !inPrivateLaison) || Coop::GetMode() != Coop::Mode::Off)",
     "    if (!inPrivateLaison || Coop::GetMode() != Coop::Mode::Off)")
edit("        auto& pending = phase3aPending.try_emplace(handle, Phase3ACandidate{poseTick}).first->second;",
     '''        if (requestedHandle && requestedHandle!=handle) continue;
        if (requestedRegion==Region::Head && !Phase4HelmetReady(base,entity)) continue;
        auto& pending = phase3aPending.try_emplace(handle, Phase3ACandidate{poseTick}).first->second;''')
edit("        if (!before.pose || !before.active)\n        {\n            pending.stable = 0;",
     "        if (!before.pose || !before.active || before.parts>4)\n        {\n            pending.stable = 0;")
edit("            ++corpseSelectionEpoch;\n            renderLocalCorpse.store(handle);",
     "            ++corpseSelectionEpoch;\n            corpseRegion=requestedRegion;\n            renderLocalCorpse.store(handle);")
edit('#include "capture.h"\nthread_local CapturedActor captureActor;',
     '#include "capture.h"\nRegion corpseRegion{};\nthread_local CapturedActor captureActor;')
edit("bool DRegistry(const uint8_t* base,DChoice& d){",'''unsigned DrawSlot(unsigned role) { return role==1?0:role==3?3:2; }

bool DRegistry(const uint8_t* base,DChoice& d){''')
edit("   if(ReadWord(base,row+4)==d.mesh)++stock;",'''   if(ReadWord(base,row+4)==d.mesh) {
       ++stock;
       if(d.role==3) d.record=row;
   }
   if(d.role==3) continue;''')
edit("  if(hit!=1||stock!=1||!Pointer(alias)||alias==d.mesh)continue;",'''  if(d.role==3) {
      if(stock!=1) continue;
      d.registry=reg;
      d.skeleton=ReadWord(base,d.mesh+16);
      d.nsub=ReadWord(base,d.mesh+8);
      return Pointer(d.skeleton)&&ReadWord(base,d.skeleton+4)==92&&d.nsub==1&&Pointer(ReadWord(base,d.mesh+12));
  }
  if(hit!=1||stock!=1||!Pointer(alias)||alias==d.mesh)continue;''')
edit("DChoice DSubmit(const uint8_t* base,unsigned mesh,unsigned caller,unsigned placement){",'''bool Phase4HelmetReady(const uint8_t* base, uint32_t entity)
{
    const auto slot=Coop::ModelSlot(base,entity,3);
    if(!Pointer(slot) || Coop::ResName(base,slot)!="c_pnzgren1_lod2_multi4_1_helmet") return false;
    for(unsigned i=0;i<3;++i) {
        const auto place=ReadWord(base,slot+0x58+16*i);
        const auto table=Pointer(place)?ReadWord(base,place+44):0;
        const auto mesh=Pointer(table)?ReadWord(base,table):0;
        if(!Pointer(mesh)) return false;
        DChoice choice{};
        choice.role=3;
        choice.lod=i+2;
        choice.mesh=mesh;
        if(!DRegistry(base,choice)) return false;
    }
    return true;
}

DChoice DSubmit(const uint8_t* base,unsigned mesh,unsigned caller,unsigned placement){''')
edit(" for(unsigned role=1;role<=2;++role){\n   auto slot=Coop::ModelSlot(base,a.entity,role==1?0:2);",''' for(unsigned role=1;role<=3;++role){
   auto slot=Coop::ModelSlot(base,a.entity,DrawSlot(role));
   if(role==3 && (!inPrivateLaison ||
       Coop::ResName(base,slot)!="c_pnzgren1_lod2_multi4_1_helmet")) continue;''')
for old,new in (("dNow.role==1?0:2","DrawSlot(dNow.role)"),("d.role==1?0:2","DrawSlot(d.role)"),
                ("d.role == 1 ? 0 : 2","DrawSlot(d.role)")):
    edit(old,new)
edit("            if (a.handle == renderLocalCorpse.load())\n                recorded.selectionEpoch = corpseSelectionEpoch;",
     '''            if (a.handle == renderLocalCorpse.load()) {
                recorded.selectionEpoch = corpseSelectionEpoch;
                recorded.region = corpseRegion;
            }''')
edit('        snprintf(path, sizeof(path), "phase3f-%08X-native-lod%u.png", uint32_t(request >> 32), uint32_t(request));',
     '''        snprintf(path, sizeof(path), "phase4-%08X-%s-lod%u.png", uint32_t(request >> 32),
                 RegionName(Region((request>>8)&255)),uint32_t(request&255));''')
(dst/"enemy_wounds.cpp").write_text(code)

code=(src/"render_d3d11.cpp").read_text()
edit("    std::vector<uint8_t> declaration, vertices, indices;",
     "    std::vector<uint8_t> declaration, vertices, indices;\n    unsigned mode{};")
start=code.index("std::vector<OwnedSurface> ReplayGeometry()")
end=code.index('#include "live_geometry.inc"',start)
# The existing implementation closes the surrounding namespace after the reader.
code=code[:start]+'''std::vector<OwnedSurface> ReplayGeometry(Region region)
{
    std::vector<OwnedSurface> result;
    char path[64]{};
    snprintf(path,sizeof(path),"phase4-%s.bin",RegionName(region));
    std::unique_ptr<FILE,decltype(&fclose)> file(fopen(path,"rb"),fclose);
    if(!file) return {};
    uint32_t header[3]{};
    if(fread(header,4,3,file.get())!=3 || header[0]!=0x34444243 || header[1]!=uint32_t(region) || header[2]!=11) return {};
    std::set<std::tuple<unsigned,unsigned,unsigned>> keys;
    for(unsigned i=0;i<header[2];++i) {
        uint32_t h[8]{};
        if(fread(h,4,8,file.get())!=8 || h[0]<2 || h[0]>4 || h[1]<1 || h[1]>3 || !h[2] ||
           h[3]>2 || !h[5] || h[5]>512 || h[6]>(1u<<20) || h[7]>(1u<<20) ||
           !keys.emplace(h[0],h[1],h[2]).second) return {};
        if(h[3]==1 && (!h[4] || h[4]%3 || uint64_t(h[4])*2!=h[7] || !h[6] || h[6]%60)) return {};
        if(h[3]!=1 && (h[6] || h[7] || h[4]!=(h[3]==0?h[2]:0))) return {};
        OwnedSurface surface{h[0],h[1],h[2],h[4]};
        surface.mode=h[3];
        for(auto entry:{std::pair{&surface.declaration,h[5]},std::pair{&surface.vertices,h[6]},std::pair{&surface.indices,h[7]}}) {
            entry.first->resize(entry.second);
            if(entry.second && fread(entry.first->data(),1,entry.second,file.get())!=entry.second) return {};
        }
        for(size_t j=0;j<surface.indices.size();j+=2)
            if((unsigned(surface.indices[j])|unsigned(surface.indices[j+1])<<8)>=surface.vertices.size()/60) return {};
        result.push_back(std::move(surface));
    }
    return fgetc(file.get())==EOF?std::move(result):std::vector<OwnedSurface>{};
}
}
''' +code[end:]
edit("            UseCorpseGeometry(command, captureActor);",
     "            const bool suppress = !mirrored && SuppressOrReplaceCorpseGeometry(command, captureActor);")
edit("            ExecuteDraw(command);\n            if (command.indexBuffer != stockIndex)",
     "            if (!suppress) ExecuteDraw(command);\n            if (command.indexBuffer != stockIndex)")
(dst/"render_d3d11.cpp").write_text(code)

code=(src/"live_geometry.inc").read_text()
edit("    uint64_t epoch{};","    uint64_t epoch{};\n    Region region{};")
edit("lod=%u part=%u stock=%u actual=%u epoch=%llu\\n","lod=%u part=%u stock=%u actual=%u epoch=%llu region=%s\\n")
edit("(unsigned long long)epoch);","(unsigned long long)epoch, RegionName(actor.region));")
edit("bool LoadCorpseGeometry(uint32_t owner, uint64_t epoch)","bool LoadCorpseGeometry(uint32_t owner, uint64_t epoch, Region region)")
edit("    next.epoch = epoch;","    next.epoch = epoch;\n    next.region = region;")
edit("    next.surfaces = ReplayGeometry();\n    if (next.surfaces.size() != 8) return false;","    next.surfaces = ReplayGeometry(region);\n    if (next.surfaces.size() != 11) return false;")
edit("        if (surface.vertices.size() % 4 || surface.indexCount % 3) return false;",
     "        if(surface.mode!=1) { next.gpu.emplace_back(); continue; }\n        if (surface.vertices.size() % 4 || surface.indexCount % 3) return false;")
edit("void UseCorpseGeometry(RenderState::DrawCommand& command, const CapturedActor& actor)","bool SuppressOrReplaceCorpseGeometry(RenderState::DrawCommand& command, const CapturedActor& actor)")
start=code.index("bool SuppressOrReplaceCorpseGeometry")
code=code[:start]+code[start:].replace("return;","return false;")
edit("        !actor.selectionEpoch || actor.selectionEpoch != corpseSelectionEpoch || renderLocalFailed.load())",
     "        !actor.selectionEpoch || actor.selectionEpoch != corpseSelectionEpoch ||\n        actor.region==Region::None || actor.region!=corpseRegion || renderLocalFailed.load())")
edit("        renderLocalFailed.store(true);\n    };","        renderLocalFailed.store(true);\n        return false;\n    };")
edit("corpseGeometry.epoch != actor.selectionEpoch))","corpseGeometry.epoch != actor.selectionEpoch || corpseGeometry.region!=actor.region))")
edit("LoadCorpseGeometry(actor.handle, actor.selectionEpoch)","LoadCorpseGeometry(actor.handle, actor.selectionEpoch, actor.region)")
edit("    if (found == surfaces.end() || actor.declarationWords * 4 != found->declaration.size()",
     "    if(found!=surfaces.end() && found->mode==0) return false;\n    if (found == surfaces.end() || actor.declarationWords * 4 != found->declaration.size()")
edit("    const auto& gpu = corpseGeometry.gpu[found - surfaces.begin()];",'''    const bool suppress=found->mode==2;
    if (corpseGeometry.reported.emplace(actor.mode, actor.mask, actor.part, actor.indices).second)
    {
        CorpseDrawLog(suppress?"suppressed":"substituted", actor.handle, actor, found->indexCount, actor.selectionEpoch);
        if(actor.mode==4 && !suppress)
            renderLocalScreenshot.store((uint64_t(actor.handle)<<32) | (uint64_t(actor.region)<<8) | actor.lod);
    }
    if(suppress) return true;
    const auto& gpu = corpseGeometry.gpu[found - surfaces.begin()];''')
guard_start=code.index("    if (!command.indexed || command.indexCount != actor.indices")
guard_end=code.index("    if (corpseGeometry.owner",guard_start)
guard=code[guard_start:guard_end]
code=code[:guard_start]+code[guard_end:]
edit("    if(found!=surfaces.end() && found->mode==0) return false;\n",
     "    if(found!=surfaces.end() && found->mode==0) return false;\n"+guard)
start=code.index("    command.triangles = command.indexCount / 3;")
code=code[:start]+"    command.triangles = command.indexCount / 3;\n    return false;\n}\n}\n"
(dst/"live_geometry.inc").write_text(code)
