"""Build the isolated sticker rasterization probe from the prepared QA build."""
from pathlib import Path
import re

out = Path(__file__).resolve().parent
src = out.parent/'phase4c3qa'
repo = out.parent/'COD3RECOMP-ENHANCED'

def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Unexpected source around {old!r}')
    return text.replace(old, new)

for name in ['rules.h','capture.h','bindings.inc','gameplay.inc','station.inc','lab_sticker.inc','overlay.cpp']:
    (out/name).write_text((src/name).read_text())

code = (src/'enemy_wounds.cpp').read_text()
code = edit(code, '    const auto selected = labActive && Phase2FDead(base, Phase2FEntity(base,labHandle))',
    '''    static const bool stickerCamera = std::getenv("COD3_LAB_STICKER_RENDER") != nullptr;
    const auto selected = labActive && (stickerCamera || Phase2FDead(base, Phase2FEntity(base,labHandle)))''')
code = edit(code, '    const auto stage = ((poseTick - selectedAt) / 120) % 4;',
    '''    const auto stage = stickerCamera ? 0u : ((poseTick - selectedAt) / 120) % 4;''')
code = edit(code, '    const auto target = origin + V{0,0,corpse ? 15.0f : 34.0f};',
    '''    const auto target = origin + V{0,0,corpse ? 15.0f : 40.0f};''')
code = edit(code, '    if (!focusActor.load() || (!inChambois && !inPrivateLaison)) return;',
'''    if (!focusActor.load() || (!inChambois && !inPrivateLaison)) return;''')
(out/'enemy_wounds.cpp').write_text(code)

decals = (src/'character_decals.inc').read_text()
decals = edit(decals, '            bool labTest{};',
    '''            bool labTest{};
            unsigned probeTick{};
            unsigned probeMode{};''')
decals = edit(decals, 'Clock::now(), 235, false, labTest};', 'Clock::now(), 235, false, labTest, poseTick, 0};')
decals = edit(decals, '            wound.up = pose.WorldVector(wound.localUp);', '''            wound.up = pose.WorldVector(wound.localUp);
            static const bool probe = std::getenv("COD3_LAB_STICKER_RENDER") != nullptr;
            if (probe && sticker.labTest)
            {
                const auto mode = ((poseTick - sticker.probeTick) / 240u) % 6u;
                if (sticker.probeMode != mode || poseTick % 120 == 0)
                    BloodDiag::Log("sticker probe phase=%u tick=%u handle=%08X type=%u",
                        mode, poseTick, sticker.handle, base[entity]);
                sticker.probeMode = mode;
                if (mode >= 3)
                    wound.center = wound.center + pose.WorldVector(Unit(Cross(wound.localRight,wound.localUp))) * 3.f;
                if (mode == 0 || mode == 5)
                {
                    wound.right = wound.right * 4.f;
                    wound.up = wound.up * 4.f;
                }
            }''')
decals = edit(decals, '            const uint32_t color = (sticker.alpha << 24) | 0x0C155B;',
    '''            static const bool probe = std::getenv("COD3_LAB_STICKER_RENDER") != nullptr;
            const bool diagnostic = probe && sticker.labTest;
            const bool magenta = diagnostic && sticker.probeMode < 4;
            const uint32_t color = magenta ? 0xFFFF00FFu : (sticker.alpha << 24) | 0x0C155B;
            const uint32_t mask = (magenta ? 0u : sticker.mask) |
                (diagnostic ? 0x80000000u | (sticker.probeMode << 28) : 0u);''')
decals = edit(decals, 'color, sticker.mask | uv[index]', 'color, mask | uv[index]')
(out/'character_decals.inc').write_text(decals)

renderer = (repo/'CoD3Host/blood_render.cpp').read_text()
renderer = edit(renderer, ' if(!count||!Initialize(device))return false;', ''' unsigned probeMode=0;
 int stickerStart=-1;
#ifndef COD3_MP
 const auto sticker=std::find_if(data.begin(),data.begin()+count,
     [](const auto& v){return (v.mask&0x80000000u)!=0;});
 if(sticker!=data.begin()+count && data.begin()+count-sticker>=6){
  probeMode=(sticker->mask>>28)&7u;
  std::rotate(sticker,sticker+6,data.begin()+count);
  stickerStart=count-6;
  for(int i=stickerStart;i<count;++i)data[i].mask&=0x00FFFFFFu;
  count=stickerStart;
 }
#endif
 if((!count&&stickerStart<0)||!Initialize(device))return false;''')
renderer = edit(renderer, ' memcpy(map.pData,data.data(),count*sizeof(data[0]));',
                ' memcpy(map.pData,data.data(),(count+(stickerStart>=0?6:0))*sizeof(data[0]));')
renderer = edit(renderer, ' if(!probed)context->Draw(count,0);', ''' if(!probed&&count)context->Draw(count,0);
 if(stickerStart>=0){
  static ComPtr<ID3D11DepthStencilState> disabledDepth;
  static ComPtr<ID3D11Query> stickerQuery;
  static unsigned submittedPhase=0;
  static bool waiting=false;
  static uint64_t last=0;
  if(!disabledDepth){
   D3D11_DEPTH_STENCIL_DESC d{};
   d.DepthFunc=D3D11_COMPARISON_ALWAYS;
   device->CreateDepthStencilState(&d,&disabledDepth);
  }
  if(!stickerQuery){
   D3D11_QUERY_DESC q{D3D11_QUERY_OCCLUSION,0};
   device->CreateQuery(&q,&stickerQuery);
  }
  if(waiting){
   UINT64 samples=0;
   if(context->GetData(stickerQuery.Get(),&samples,sizeof(samples),D3D11_ASYNC_GETDATA_DONOTFLUSH)==S_OK){
    BloodDiag::Log("sticker probe GPU phase=%u visible_samples=%llu",submittedPhase,samples);
    waiting=false;
   }
  }
  if(probeMode==2&&disabledDepth)context->OMSetDepthStencilState(disabledDepth.Get(),0);
  const bool measure=stickerQuery&&!waiting&&GetTickCount64()-last>=250;
  if(measure)context->Begin(stickerQuery.Get());
  context->Draw(6,stickerStart);
  if(measure){
   context->End(stickerQuery.Get());
   submittedPhase=probeMode;
   waiting=true;
   last=GetTickCount64();
  }
  if(probeMode==2)context->OMSetDepthStencilState(depth.Get(),0);
 }''')
(out/'blood_render.cpp').write_text(renderer)

command = (src/'relink.cmd').read_text().replace(str(src),str(out))
lines=command.splitlines()
overlay=next(line for line in lines if 'overlay.cpp' in line)
compile_probe=overlay.replace('overlay.obj','blood_render.obj').replace('overlay.cpp','blood_render.cpp')
lines.insert(-1,compile_probe)
(out/'relink.cmd').write_text('\n'.join(lines)+'\n')
response=(src/'link.rsp').read_text().replace(str(src),str(out))
response=edit(response,r'CoD3Host\CMakeFiles\CoD3.dir\blood_render.cpp.obj','"'+str(out/'blood_render.obj')+'"')
(out/'link.rsp').write_text(response)
