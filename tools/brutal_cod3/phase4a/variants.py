"""Validated native geometry deltas for the five SP regions."""

from collections import defaultdict
import numpy as np

from native import normal, unit
from topology import groups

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
            if area<=1e-8:
                flipped+=1;continue  # degenerate wedge (fuelplnt lod2 left-arm): zero-area cap face
            faces.append((i,j,c));caps+=1
    assert not open_edges, (open_edges,flipped)
    return rows,faces,dict(changed=changed,loops=[len(x) for x in loops],open_edges=open_edges,
                         cap_triangles=caps,flipped_caps=flipped)

def variant(b,part,region):
    target_bones=b.subtree(REGIONS[region])
    influence=(np.isin(b.joints,list(target_bones))*b.weights).sum(1)
    tris=np.array(b.faces)
    rows=b.rows;faces=b.faces;stat={};fallback=False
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
            fallback=len(distal)!=2
            if fallback:
                # Outfits with a skirt/smock joining both legs below the cut
                # plane form one distal group; restricting to vertices
                # dominated by the target leg separates them again.
                distal=groups(b.pos,b.faces,(field>0)&(influence>.5*b.weights.sum(axis=1)))
                assert distal
            g=max(distal,key=lambda g: influence[g].sum()/b.weights[g].sum())
            mask=np.zeros(len(b.pos),dtype=bool)
            mask[g]=True
            assert influence[g].sum() > .95*b.weights[g].sum()
            other=b.subtree(20 if region=="left-leg" else 16)
            cross_weight=(np.isin(b.joints[g],list(other))*b.weights[g]).sum()
            assert cross_weight < .05*b.weights[g].sum()
            eligible=np.any(mask[tris],axis=1)
            if not fallback:
                assert not np.any((field[tris]>0)&~mask[tris]&eligible[:,None])
        try:
            rows,faces,stat=clipping(b,field,eligible,axis)
        except AssertionError:
            if not fallback: raise
            # Skirt/smock seam prevents a watertight cap: keep the stock
            # geometry for this region (no removal on this outfit).
            stat={"fallback_stock":True}
    return rows,faces,stat
