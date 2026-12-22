"""Build the private surface patch from the prepared rendering probe checkout."""
from pathlib import Path

out = Path(__file__).resolve().parent
src = out.parent/'phase4c3qa'
view = out.parent/'phase4c3render'

def edit(text, old, new):
    if text.count(old)!=1:
        raise ValueError(f'Unexpected Phase 4C.3 source around {old!r}')
    return text.replace(old,new)

for name in ['rules.h','capture.h','bindings.inc','gameplay.inc','station.inc','relink.cmd','link.rsp']:
    (out/name).write_text((src/name).read_text().replace(str(src),str(out)))
overlay=(src/'overlay.cpp').read_text().replace("Place Test Lab Blood Sticker","Place Test Lab Surface Patch")
(out/'overlay.cpp').write_text(overlay)
decals = (src/'character_decals.inc').read_text().replace('#include "lab_sticker.inc"',
    '#include "surface.inc"\n#include "lab_sticker.inc"')
decals=edit(decals,'        stickers = {};\n    }\n\n    int Append','''        stickers = {};
        ClearSurface();
    }

    int Append''')
(out/'character_decals.inc').write_text(decals)
station=(src/'lab_sticker.inc').read_text()
station=station[:station.index('        if (!handle || requested != handle || !Enabled()) return;')] + '''        UpdateSurface(ctx,base,handle && requested == handle && Enabled() ? handle : 0);
    }
'''
(out/'lab_sticker.inc').write_text(station)
code=(src/'enemy_wounds.cpp').read_text()
viewcode=(view/'enemy_wounds.cpp').read_text()
begin='void AssetFrame(PPCContext& ctx, uint8_t* base)'
end='Wound MakeWound'
code=code[:code.index(begin)] + viewcode[viewcode.index(begin):viewcode.index(end)] + code[code.index(end):]
code=edit(code,'    const int living = AppendLivingWounds(output, capacity);\n    return living + CharacterDecals::Append(output + living, capacity - living);',
    '''    int used = CharacterDecals::AppendSurface(output, capacity);
    used += AppendLivingWounds(output + used, capacity - used);
    return used + CharacterDecals::Append(output + used, capacity - used);''')
code=edit(code,'    if((passive || dNow.valid) && diff==0){',
    '''    if((passive || dNow.valid || (a.handle==a.owner &&
        CharacterDecals::SurfaceRequested(a.handle,dNow.role,dNow.lod,indices))) && diff==0){''')
code=code.replace('trackPacketReplay && event.choice.check==2','trackPacketReplay && (event.choice.check==2 || CharacterDecals::SurfaceRequested(event.actor.handle,event.choice.role,event.choice.lod,event.indices))')
code=code.replace('trackPacketReplay && item->second.draw.choice.check==2','trackPacketReplay && (item->second.draw.choice.check==2 || CharacterDecals::SurfaceRequested(item->second.draw.actor.handle,item->second.draw.choice.role,item->second.draw.choice.lod,item->second.draw.indices))')
code=edit(code,'    if(passive && event.capture.handle) {','''    if (pass==4 && a.owner==a.handle && event.diff==0 && event.capture.handle &&
        CharacterDecals::SurfaceRequested(a.handle,d.role,d.lod,event.indices))
        CharacterDecals::ReportSurfaceDraw(a.handle,a.tick,d.lod);
    if(passive && event.capture.handle) {''')
(out/'enemy_wounds.cpp').write_text(code)
