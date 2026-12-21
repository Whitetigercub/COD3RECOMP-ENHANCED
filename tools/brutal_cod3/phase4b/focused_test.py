"""Generate a focused WARP case from the existing lifetime test and Phase 4 reader."""
from pathlib import Path
w=Path(__file__).resolve().parents[1]
phase=w/"phase4b"
template=(w/"COD3RECOMP-ENHANCED/tools/brutal_cod3/phase3i2/cache_test.cpp").read_text()
if "struct OwnedSurface {" not in template:
    raise ValueError("unexpected test harness")
code=(phase/"render_d3d11.cpp").read_text()
reader=code[code.index("struct OwnedSurface\n{"):code.index('#include "live_geometry.inc"')]
start=template.index("struct OwnedSurface {")
end=template.index("namespace RenderState",start)
template=template[:start]+reader+"\n"+template[end:]
template=template[:template.index("int main()")]+'''int main()
{
    CHECK(SUCCEEDED(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_WARP,nullptr,0,nullptr,0,
                                    D3D11_SDK_VERSION,&g_device,nullptr,&g_context)));
    for (Region region : {Region::Head,Region::LeftArm,Region::RightArm,Region::LeftLeg,Region::RightLeg}) {
    corpseRegion=region;
    renderLocalCorpse.store(0x416e);
    ++corpseSelectionEpoch;
    CHECK(LoadCorpseGeometry(renderLocalCorpse.load(),corpseSelectionEpoch,region));
    const auto& surfaces=corpseGeometry.surfaces;
    auto& stockView=corpseGeometry.gpu[std::find_if(surfaces.begin(),surfaces.end(),[](auto& s) {
        return s.mode==1;
    })-surfaces.begin()].vertices;
    for(const auto& surface:surfaces) {
        CapturedActor actor{};
        actor.handle=renderLocalCorpse.load();actor.region=corpseRegion;
        actor.selectionEpoch=corpseSelectionEpoch;actor.mode=4;
        actor.lod=surface.lod;actor.part=surface.part;actor.indices=surface.stockIndices;
        actor.declarationWords=unsigned(surface.declaration.size()/4);
        memcpy(actor.declaration,surface.declaration.data(),surface.declaration.size());
        RenderState::DrawCommand command;
        command.indexCount=actor.indices;
        command.buffers[0].view=stockView.Get();
        CHECK(SuppressOrReplaceCorpseGeometry(command,actor)==(surface.mode==2));
        CHECK(command.indexCount==(surface.mode==1?surface.indexCount:surface.stockIndices));
        CHECK(!renderLocalFailed.load());
        command.indexCount=actor.indices;
        ++actor.selectionEpoch;
        CHECK(!SuppressOrReplaceCorpseGeometry(command,actor) && command.indexCount==actor.indices);
    }
    renderLocalCorpse.store(0);
    for(unsigned i=0;i<200&&(corpseGeometry.owner||!retiredCorpseGeometry.empty());++i) {
        RetireCorpseGeometry();
        Sleep(5);
    }
    CHECK(!corpseGeometry.owner&&retiredCorpseGeometry.empty());
    }
    puts("PASS: five packages, stock and suppression decisions, stale epoch and completed GPU retirement");
}
'''
template=template.replace("#include <algorithm>","#include <algorithm>\\n#include <memory>".replace("\\n","\n"))
template=template.replace("uint64_t corpseSelectionEpoch = 1;","uint64_t corpseSelectionEpoch = 1;\\nRegion corpseRegion{};".replace("\\n","\n"))
template=template.replace('#include "live_geometry.inc"', '#include "live_geometry.inc"')
(phase/"mode_test.cpp").write_text(template)
