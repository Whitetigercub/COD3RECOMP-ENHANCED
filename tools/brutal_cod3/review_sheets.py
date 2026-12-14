import os
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
if not os.environ.get("COD3_BRUTAL_ASSETS"):
    raise SystemExit("Set COD3_BRUTAL_ASSETS to a private directory outside the checkout.")
root = Path(os.environ["COD3_BRUTAL_ASSETS"]).resolve()
if root.is_relative_to(Path(__file__).resolve().parents[2]):
    raise SystemExit("COD3_BRUTAL_ASSETS must be outside the checkout.")
p=root/'renders'
def font(size):
    try:return ImageFont.truetype('arial.ttf',size)
    except OSError:return ImageFont.load_default(size=size)
def sheet(name,tiles,cols,width=380):
    height=int(width*720/680)
    out=Image.new('RGB',(cols*width,((len(tiles)+cols-1)//cols)*(height+38)),(31,35,39))
    draw=ImageDraw.Draw(out)
    for i,(stem,label) in enumerate(tiles):
        x=i%cols*width;y=i//cols*(height+38)
        out.paste(Image.open(p/(stem+'.png')).convert('RGB').resize((width,height),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+12,y+height+6),label,font=font(19),fill='white')
    out.save(p/(name+'.jpg'),quality=92)
guides=json.loads((root/'stock/LOD2/skeleton-projection.json').read_text())
im=Image.open(p/'stock-LOD2-weights.png').convert('RGB')
d=ImageDraw.Draw(im)
for name,(xy,parent) in guides.items():
    if parent:
        d.line([tuple(xy),tuple(guides[parent][0])], fill=(255,209,111) if name.startswith('bip01 l ') else (107,210,212),width=2)
for xy,parent in guides.values():
    x,y=xy
    d.ellipse((x-2,y-2,x+2,y+2),fill=(238,247,247))
im.save(p/'stock-LOD2-skeleton.png')
sheet('Before and after',[('stock-LOD2-outfit-front','Original Chambois outfit'),('damaged-LOD2-outfit-front','Missing left forearm'),('damaged-LOD2-elbow','Elbow close-up'),('damaged-LOD2-wire','Reconstructed boundary')],4,310)
sheet('LOD comparison',[(f'{s}-LOD{l}-outfit-front',f'{"Original" if s=="stock" else "Damaged"}  /  LOD{l}') for s in ('stock','damaged') for l in (2,3,4)],3,320)
sheet('Skinning and poses',[('stock-LOD2-skeleton','Stock skeleton and forearm weights'),('stock-LOD2-weights','Forearm subtree influence'),('damaged-LOD2-raised','Raised shoulder and flexed elbow'),('damaged-LOD2-folded','Rotated shoulder and elbow')],2)
sheet('Character views',[(f'{s}-LOD2-outfit-{v}',f'{"Original" if s=="stock" else "Damaged"}  /  {v}') for s in ('stock','damaged') for v in ('front','side','rear')],3,320)
