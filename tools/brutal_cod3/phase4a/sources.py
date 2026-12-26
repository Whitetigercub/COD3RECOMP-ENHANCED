from pathlib import Path
import sys
here=Path(__file__).resolve().parent
root=here.parent
w=root if (root/"COD3RECOMP-ENHANCED").is_dir() else root.parents[2]
tools=root if (root/"native.py").is_file() else w/"COD3RECOMP-ENHANCED/tools/brutal_cod3"
sys.path.insert(0,str(tools))
import numpy as np
from native import Body, apkf, digest, kapf, target, xemesh
from companion import HEAD
source=w/"phase3h/compatibility/game/sp/chambois/char.cod"
def outfit(archive=source, heads=None, body=None, gear=None, helmet=None):
    heads = HEAD if heads is None else heads
    body = "c_pnzgren_ng_body1_lod{lod}." if body is None else body
    gear = "c_pnzgren_ng_gear3_lod{lod}." if gear is None else gear
    helmet = "c_pnzgren_ng_helm1_lod{lod}." if helmet is None else helmet
    def resolve(spec, lod):
        return spec[lod] if isinstance(spec, dict) else spec.format(lod=lod)
    a=kapf.Archive(archive)
    with a.f:
        entries={}
        for i in range(len(a.blocks())):
            block=a.block(i)
            if not block.startswith(b"APKF"): continue
            pack=apkf.read(block)
            for item in pack.files:
                if pack.types[item["type"]]["name"]=="MESH":
                    entries[item["name"]]=(pack,item)
        for lod in (2,3,4):
            for part,prefix in {
                "body":resolve(body,lod),
                "head":resolve(heads,lod),
                "gear":resolve(gear,lod),
                "helmet":resolve(helmet,lod)}.items():
                name=min(k for k in entries if k.startswith(prefix))
                pack,item=entries[name]
                skel,=[v for v in pack.files if v["at"]==target(pack,item["at"]+16)]
                for i in range(len(xemesh.Mesh(pack,item).submeshes)):
                    yield lod,part,i,Body(pack,item,skel,i)

if __name__=="__main__":
    assert digest(source.read_bytes())=="857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706"
    for lod,part,i,b in outfit():
        if lod==2 and part=="body":
            for j,(name,parent) in enumerate(zip(b.names,b.parents)):
                print(j,name,parent,b.bind[j,:3,3].round(1))
        weights={j:int(b.weights[(b.joints==j)].sum()) for j in np.unique(b.joints)}
        print(lod,part,i,b.material,len(b.faces),[(j,v) for j,v in weights.items() if v])
