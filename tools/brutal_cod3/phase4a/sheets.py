from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
w=Path(__file__).resolve().parent
cols=[("stock","Stock"),("head","Head"),("left-arm","Left arm"),("right-arm","Right arm"),
      ("left-leg","Left leg"),("right-leg","Right leg")]
out=w.parent.parent/"outputs"
out.mkdir(exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",23)
title=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",30)
posed="--posed" in sys.argv
for lod in (2,3,4):
    size=(6*284+56,411)
    board=Image.new("RGB",size,"#20232a")
    d=ImageDraw.Draw(board)
    d.text((25,15),f"Panzergrenadier  •  LOD{lod}  •  {'Recorded pose' if posed else 'Bind pose'}",font=title,fill="#f0f3f5")
    for i,(key,label) in enumerate(cols):
        x=25+i*284
        d.text((x+1,60),label,font=font,fill="#e5e9f1")
        im=Image.open(w/("posed-renders" if posed else "renders")/f"{key}-lod{lod}.png").convert("RGB")
        im.thumbnail((276,309))
        board.paste(im,(x,95))
    board.save(out/f"Phase4A-LOD{lod}{'-posed' if posed else ''}.jpg",quality=95)
