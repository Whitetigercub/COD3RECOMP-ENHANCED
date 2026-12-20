"""Build five private geometry variants from the native skinned outfit."""
import copy
from collections import defaultdict
from pathlib import Path
import json
import struct
import numpy as np
from sources import outfit, source
from export_body import export, texture_png
from native import VERTEX, kapf, target, normal, unit, digest
from topology import groups

ROOT=Path(__file__).resolve().parent
REGIONS={"head":6,"left-arm":9,"right-arm":13,"left-leg":16,"right-leg":20}

def packed(v, old=0):
    return int(old)&0xc0000000 | sum((int(round(x*511))&1023)<<k for x,k in zip(unit(v),(0,10,20)))

def set_weights(row, mix):
    top=sorted(mix.items(),key=lambda x:(-x[1],x[0]))[:4]
    ideal=np.array([v for _,v in top])*255/sum(v for _,v in top)
    quant=np.floor(ideal).astype(int)
    for i in np.argsort(quant-ideal)[:255-sum(quant)]: quant[i]+=1
    row[3:11]=([i for i,_ in top]+[0]*4)[:4]+(quant.tolist()+[0]*4)[:4]

def clipping(b, field, eligible, axis):
    """Cut the selected triangles, weld UV splits for closure, and cap the open loops."""
    rows=[list(r) for r in b.rows]
    faces=[]; edges=[]; cache={}; changed=0
    def intersection(i,j):
        i,j=sorted((i,j))
        if (i,j) in cache: return cache[i,j]
        w=field[i]/(field[i]-field[j])
        a,z=rows[i],rows[j]
        r=list(a)
        for k in (*range(3),*range(12,18)): r[k]=a[k]*(1-w)+z[k]*w
        for k in (11,19,20): r[k]=packed(normal(a[k])*(1-w)+normal(z[k])*w,a[k])
        mix=defaultdict(float)
        for row,coef in ((a,1-w),(z,w)):
            for joint,weight in zip(row[3:7],row[7:11]):
                if weight and coef: mix[joint]+=weight*coef
        set_weights(r,mix)
        cache[i,j]=len(rows); rows.append(r)
        return cache[i,j]
    for tri,hit in zip(b.faces,eligible,strict=True):
        if not hit or all(field[i]<=0 for i in tri):
            faces.append(tri);continue
        changed+=1
        if all(field[i]>0 for i in tri): continue
        poly=[]
        for i,j in zip(tri,tri[1:]+tri[:1]):
            if field[i]<=0: poly.append(i)
            if (field[i]<=0)!=(field[j]<=0): poly.append(intersection(i,j))
        faces.extend((poly[0],poly[j],poly[j+1]) for j in range(1,len(poly)-1))
        seam=[(j,i) for i,j in zip(poly,poly[1:]+poly[:1]) if min(i,j)>=len(b.rows)]
        if len(seam)!=1: raise ValueError(f"invalid seam {tri}: {seam}")
        edges.extend(seam)
    def key(i): return tuple(np.round(rows[i][:3],3))
    pending=list(edges); loops=[]; open_edges=0
    while pending:
        i,j=pending.pop()
        ring=[i]; start=key(i)
        while key(j)!=start:
            ring.append(j)
            candidates=[n for n,e in enumerate(pending) if key(e[0])==key(j)]
            if len(candidates)!=1:
                open_edges+=len(ring);break
            _,j=pending.pop(candidates[0])
        else:
            loops.append(ring)
    caps=0; flipped=0
    tang=unit(np.cross(axis,[0,0,1] if abs(axis[2])<.9 else [0,1,0]))
    bitan=np.cross(axis,tang)
    for loop in loops:
        p=np.array([rows[i][:3] for i in loop])
        center=p.mean(0)
        center_weights=defaultdict(float)
        for i in loop:
            for j,w in zip(rows[i][3:7],rows[i][7:11]):
                if w:center_weights[j]+=w
        def add(i,pos,central=False):
            r=list(rows[i]);r[:3]=pos.tolist()
            r[11]=packed(axis);r[19]=packed(tang);r[20]=packed(bitan)
            r[12:18]=[.394+float((pos-center)@tang)*.003,.496+float((pos-center)@bitan)*.003]*3
            if central:set_weights(r,center_weights)
            rows.append(r);return len(rows)-1
        ring=[add(i,v) for i,v in zip(loop,p)]
        c=add(loop[0],center,True)
        for i,j in zip(ring,ring[1:]+ring[:1]):
            area=np.cross(np.array(rows[j][:3])-rows[i][:3],center-rows[i][:3])@axis
            if area<=1e-8: flipped+=1
            faces.append((i,j,c));caps+=1
    assert not open_edges and not flipped, (open_edges,flipped)
    return rows,faces,dict(changed=changed,loops=[len(x) for x in loops],open_edges=open_edges,
                         cap_triangles=caps,flipped_caps=flipped)

def variant(b,part,region):
    target_bones=b.subtree(REGIONS[region])
    influence=(np.isin(b.joints,list(target_bones))*b.weights).sum(1)
    tris=np.array(b.faces)
    rows=b.rows;faces=b.faces;stat={}
    if region=="head" and part=="helmet":
        faces=[]
    elif region=="head" and part=="head":
        # Remove the separate face/neck/eye islands and keep the hand islands.
        # The stock garment collar is already closed.
        removed=set()
        for g in groups(b.pos,b.faces,np.ones(len(b.pos),dtype=bool)):
            if np.any(influence[g]): removed.update(g)
        faces=[t for t in faces if not any(i in removed for i in t)]
    elif region.endswith("arm") and part=="head":
        faces=[t for t in faces if not any(influence[i] for i in t)]
    elif part=="body" and region!="head":
        axis=np.array([1.,0,0]) if region=="left-arm" else np.array([-1.,0,0]) if region=="right-arm" else np.array([0,0,-1.])
        if region.endswith("arm"):
            field=(b.pos-b.bind[REGIONS[region],:3,3])@axis-3.5
            eligible=np.any(influence[tris]>0,axis=1)
        else:
            field=33.0-b.pos[:,2]
            distal=groups(b.pos,b.faces,field>0)
            assert len(distal)==2
            g=max(distal,key=lambda g: influence[g].sum()/b.weights[g].sum())
            mask=np.zeros(len(b.pos),dtype=bool)
            mask[g]=True
            assert influence[g].sum() > .95*b.weights[g].sum()
            other=b.subtree(20 if region=="left-leg" else 16)
            cross_weight=(np.isin(b.joints[g],list(other))*b.weights[g]).sum()
            assert cross_weight < .05*b.weights[g].sum()
            eligible=np.any(mask[tris],axis=1)
            assert not np.any((field[tris]>0)&~mask[tris]&eligible[:,None])
        rows,faces,stat=clipping(b,field,eligible,axis)
    return rows,faces,stat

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
