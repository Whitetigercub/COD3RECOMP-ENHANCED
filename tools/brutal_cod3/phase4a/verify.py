"""Verify the Phase 4A binary deltas against stock and a recorded animation pose."""
from pathlib import Path
import collections
import json
import struct
import sys
import numpy as np
from sources import outfit
from native import VERTEX, target, digest
from topology import groups

root,pose_path,rendered_assets=map(Path,sys.argv[1:])
manifest=json.loads((root/"manifest.json").read_text())
assert len(manifest)==6 and all(len(lods)==3 for lods in manifest.values())
pose_bytes=pose_path.read_bytes()
assert digest(pose_bytes)=="926c3f1e29d4738b28033c197e71b5db91992c5179f2b6781477ed76971c201d"
pose=np.frombuffer(pose_bytes,">f4").astype(float).reshape(92,4,4).transpose(0,2,1)
counts=collections.Counter()
max_gap=0.0

def cap_gap(b,rows,inds,caps):
    matrices=pose@b.inverse
    loc=np.array([v[:3]+[1] for v in rows])
    joints=np.array([[b.palette[i] for i in v[3:7]] for v in rows])
    weights=np.array([v[7:11] for v in rows])
    transformed=(np.einsum("nkij,nj->nki",matrices[joints],loc)*(
        weights/weights.sum(1,keepdims=True))[:,:,None]).sum(1)[:,:3]
    def key(i):return tuple(np.round(loc[i,:3],3))
    kept=collections.defaultdict(list)
    for i in set(inds[:-caps].ravel()):
        kept[key(i)].append(i)
    cap=set(inds[-caps:].ravel())
    gaps=[min(np.linalg.norm(transformed[i]-transformed[j]) for j in kept[key(i)])
          for i in cap if key(i) in kept]
    assert len(gaps)==caps,(len(gaps),caps)
    return max(gaps)

for lod,part,n,b in outfit():
    for region,lods in manifest.items():
        rec,=[r for r in lods[str(lod)] if r["part"]==part and r["surface"]==n]
        p=root/region/f"LOD{lod}"/f"{part}-{n}"
        assert rec["mesh"]==b.f["name"] and rec["material"]==b.material
        assert rec["skeleton_sha256"]==digest(b.p.cpu(b.sk))
        assert rec["palette"]==b.palette and rec["bones"]==len(b.names)==92
        assert rec["stock_indices"]==len(b.faces)*3
        counts[rec["mode"]]+=1
        if p.exists():
            assert digest((p/"body.glb").read_bytes())==digest((rendered_assets/p.relative_to(root)/"body.glb").read_bytes())
        if rec["mode"]=="stock":
            assert rec["stock_indices"]==rec["indices"]
            continue
        if rec["mode"]=="suppress":
            assert rec["indices"]==0 and not p.exists()
            continue
        assert rec["mode"]=="replace"
        decl=target(b.p,b.s["at"]+96)
        elements=target(b.p,decl+4)
        expected=b.p.d[decl:decl+4]+b.p.d[elements:elements+12*(len(b.s["elements"])+1)]
        assert (p/"declaration.bin").read_bytes()==expected
        appended=list(VERTEX.iter_unpack((p/"vertices.append.bin").read_bytes()))
        rows=b.rows+[list(r) for r in appended]
        assert len(appended)==rec["appended_vertices"]
        inds=np.frombuffer((p/"indices.bin").read_bytes(),dtype="<u2").reshape(-1,3)
        assert inds.size==rec["indices"] and inds.max()<len(rows)
        assert all(len(set(t))==3 for t in inds)
        assert np.isfinite(np.array(rows)[:,:3]).all()
        assert all(sum(r[7:11]) in (254,255,256) and max(r[3:7])<len(b.palette) for r in rows)
        pos=np.array([r[:3] for r in rows])
        new_groups=groups(pos,inds,np.ones(len(pos),dtype=bool))
        old_groups=groups(b.pos,b.faces,np.ones(len(b.pos),dtype=bool))
        assert len(new_groups)<=len(old_groups),(region,lod,part,n,len(new_groups),len(old_groups))
        if rec.get("cap_triangles"):
            max_gap=max(max_gap,cap_gap(b,rows,inds,rec["cap_triangles"]))
assert max_gap<.001, max_gap
print(json.dumps(dict(records=sum(counts.values()),**counts,max_recorded_pose_visible_cap_rim_gap_inches=max_gap),indent=2))
