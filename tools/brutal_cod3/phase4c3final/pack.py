"""Build private torso adjacency and skinning tables for the supported jacket."""
from collections import defaultdict
from pathlib import Path
import json
import sys
import numpy as np

OUT = Path(__file__).resolve().parent
WORK = OUT.parent
sys.path.insert(0, str(WORK / "phase4a"))
from sources import outfit

root = WORK / "phase4a/review-assets"
manifest = json.loads((root / "manifest.json").read_text())
tables = {}
joint_names = set()
for lod, part, index, body in outfit():
    if part != "body" or index != 0:
        continue
    common = set(body.faces)
    for name in ("head", "left-arm", "right-arm", "left-leg", "right-leg"):
        row, = [v for v in manifest[name][str(lod)] if v["part"] == part and v["surface"] == index]
        if row["mode"] == "stock":
            continue
        if row["mode"] != "replace":
            raise ValueError(f"{name} suppresses the jacket")
        changed = root / name / f"LOD{lod}" / "body-0" / "indices.bin"
        common &= set(map(tuple, np.fromfile(changed, dtype="<u2").reshape(-1, 3).tolist()))
    torso = np.isin(body.joints, [0,2,3,4,5,8,12])
    torso_weight = (body.weights * torso).sum(axis=1) / body.weights.sum(axis=1)
    faces = [f for f in body.faces if f in common and np.min(torso_weight[list(f)]) >= .75
             and np.max(body.pos[list(f),2]) >= 35 and np.min(body.pos[list(f),2]) <= 66]
    if not faces:
        raise ValueError(f"Empty retained torso at LOD{lod}")
    indices = sorted({i for face in faces for i in face})
    remap = {source: local for local,source in enumerate(indices)}
    local_faces = [tuple(remap[i] for i in face) for face in faces]
    edges = defaultdict(list)
    welded = [tuple(np.rint(body.pos[i] * 10000).astype(int)) for i in indices]
    for j,face in enumerate(local_faces):
        for k in range(3):
            edges[tuple(sorted((welded[face[k-1]],welded[face[k]])))].append(j)
    neighbors = [set() for _ in faces]
    for shared in edges.values():
        # A non-manifold edge gives no unambiguous continuation.
        if len(shared) == 2:
            a,b = shared
            neighbors[a].add(b)
            neighbors[b].add(a)
    data = []
    for i in indices:
        point = np.append(body.pos[i],1.)
        influences = []
        for j,w in zip(body.joints[i],body.weights[i],strict=True):
            if w:
                name = body.names[j]
                joint_names.add(name)
                local = (body.inverse[j] @ point)[:3]
                influences.append((name,w/body.weights[i].sum(),local))
        data.append((body.pos[i], influences))
    print(f"LOD{lod}: {len(faces)} retained torso triangles, {len(indices)} source vertices")
    tables[lod] = data,local_faces,neighbors

def fl(x):
    return f"{x:.8f}f"

names = sorted(joint_names)
with (OUT/"surface_data.private.inc").open("w") as file:
    print("constexpr const char* SurfaceTags[] = {"+",".join(json.dumps(n) for n in names)+"};",file=file)
    for lod,(vertices,faces,neighbors) in tables.items():
        print(f"constexpr SurfaceVertex Vertices{lod}[] = {{",file=file)
        for pos,influences in vertices:
            fields = ["{"+str(names.index(name))+","+fl(w)+",{"+",".join(map(fl,p))+"}}"
                      for name,w,p in influences]
            print("    {{"+",".join(map(fl,pos))+"},{"+",".join(fields)+"}},",file=file)
        print("};",file=file)
        print(f"constexpr SurfaceFace Faces{lod}[] = {{",file=file)
        for face,links in zip(faces,neighbors,strict=True):
            if len(links)>3 or len(faces)>32767:
                raise ValueError("Invalid adjacency")
            links = sorted(links)+[-1]*(3-len(links))
            print("    {{"+",".join(map(str,face))+"},{"+",".join(map(str,links))+"}},",file=file)
        print("};",file=file)
