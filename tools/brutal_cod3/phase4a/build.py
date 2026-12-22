"""Build five private geometry variants from the native skinned outfit."""
import copy
from pathlib import Path
import json
import struct
import numpy as np
from sources import outfit, source
from export_body import export, texture_png
from native import VERTEX, kapf, target, digest
from variants import REGIONS, variant

ROOT=Path(__file__).resolve().parent
def emit(output,lod,part,n,b,rows,faces,stat,tex):
    # Reuse the stock streams for unchanged draws. A fully empty surface needs
    # an explicit suppression decision at future renderer integration.
    name=f"{part}-{n}"
    if faces==b.faces and rows==b.rows:
        mode="stock"
    elif not faces:
        mode="suppress"
    else:
        mode="replace"
    record=dict(part=part,surface=n,mesh=b.f["name"],material=b.material,bones=len(b.names),
                skeleton_sha256=digest(b.p.cpu(b.sk)),palette=b.palette,stock_indices=len(b.faces)*3,
                indices=len(faces)*3,mode=mode,stock_vertices=len(b.rows),
                appended_vertices=len(rows)-len(b.rows),**stat)
    if mode=="replace" or output.name=="stock":
        assert len(b.names)==92 and b.s["stride"]==60
        if faces:
            inds=np.array(faces)
            assert inds.min()>=0 and inds.max()<len(rows) and len(rows)<65536
            assert np.isfinite(np.array(rows)[:,:3]).all()
            assert np.all(np.isin(np.array(rows)[:,3:7],np.arange(len(b.palette))))
            assert np.all(np.isin(np.array(rows)[:,7:11].sum(axis=1),[254,255,256]))
            assert all(a!=c and a!=d and c!=d for a,c,d in faces)
            assert all(VERTEX.pack(*r)==VERTEX.pack(*s) for r,s in zip(b.rows,rows))
        dest=output/f"LOD{lod}"/name
        dest.mkdir(parents=True,exist_ok=True)
        if mode=="replace":
            pos=target(b.p,target(b.p,b.s["at"]+96)+4)
            decl=b.p.d[target(b.p,b.s["at"]+96):target(b.p,b.s["at"]+96)+4]+b.p.d[pos:pos+12*(len(b.s["elements"])+1)]
            assert struct.unpack_from(">H",decl,len(decl)-12)[0]==255
            (dest/"declaration.bin").write_bytes(decl)
            (dest/"vertices.append.bin").write_bytes(b"".join(VERTEX.pack(*r) for r in rows[len(b.rows):]))
            (dest/"indices.bin").write_bytes(b"".join(struct.pack("<3H",*f) for f in faces))
        preview=copy.copy(b)
        preview.rows=rows; preview.faces=faces
        preview.pos=np.array([r[:3] for r in rows])
        preview.joints=np.array([[b.palette[i] for i in r[3:7]] for r in rows])
        preview.weights=np.array([r[7:11] for r in rows])
        export(preview,dest,tex,native=False)
    return record

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=ROOT/"assets")
    output=parser.parse_args().out.resolve()
    output.mkdir(parents=True,exist_ok=False)
    records={r:{i:[] for i in (2,3,4)} for r in ("stock",*REGIONS)}
    a=kapf.Archive(source)
    with a.f:
        textures={part:texture_png(a,name) for part,name in {
            "body":"of_c_pnzgren_body1_c","head":"of_c_pnzgren_head1_c",
            "gear":"of_c_pnzgren_body1_c","helmet":"of_c_pnzgren_helm1_c"}.items()}
    for lod,part,n,b in outfit():
        if lod==2 and part=="body":
            (output/"bones.json").write_text(json.dumps(b.names))
        for region in records:
            rows,faces,stat=(b.rows,b.faces,{}) if region=="stock" else variant(b,part,region)
            record=emit(output/region,lod,part,n,b,rows,faces,stat,textures[part])
            records[region][lod].append(record)
            if record["mode"]!="stock":
                print(region,lod,part,n,record["mode"],len(faces),stat,flush=True)
    (output/"manifest.json").write_text(json.dumps(records,indent=2))
    (output/"attachment-policy.json").write_text(json.dumps({
        "head":{"suppress":["helmet"]},
        "left-arm":{"weapon_tag_if_attached":"tag_weapon_left"},
        "right-arm":{"weapon_tag_if_attached":"tag_weapon_right"},
        "left-leg":{"suppress":[]},
        "right-leg":{"suppress":[]}
    },indent=2))
