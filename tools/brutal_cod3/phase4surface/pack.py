"""Emit private bone-local data for the lab prototype."""
import json
from pathlib import Path
import numpy as np
from patch import WORK, build_patch, verify_variant_triangles
from sources import outfit

OUT = Path(__file__).resolve().parent
root = WORK / "phase4a/review-assets"
manifest = json.loads((root / "manifest.json").read_text())
pieces_by_lod = {}
joint_names = set()
for lod, part, index, body in outfit():
    if part != "body" or index != 0:
        continue
    pieces = build_patch(body)
    verify_variant_triangles(lod, body, pieces, manifest, root)
    indices = sorted({i for piece in pieces for i in piece["source"]})
    data = {}
    for i in indices:
        point = np.append(body.pos[i], 1.)
        data[i] = []
        for joint, weight in zip(body.joints[i], body.weights[i], strict=True):
            if weight:
                name = body.names[joint]
                joint_names.add(name)
                local = body.inverse[joint] @ point
                data[i].append((name, weight / body.weights[i].sum(), local[:3]))
    pieces_by_lod[lod] = pieces, indices, data

def f(x):
    return f"{x:.8f}f"

names = sorted(joint_names)
with (OUT / "surface_data.private.inc").open("w") as file:
    print("constexpr const char* SurfaceTags[] = {"+",".join(f'"{name}"' for name in names)+"};", file=file)
    for lod, (pieces, indices, data) in pieces_by_lod.items():
        print(f"constexpr SurfaceVertex SurfaceVertices{lod}[] = {{", file=file)
        for i in indices:
            parts = []
            for name, weight, local in data[i]:
                parts.append("{"+str(names.index(name))+","+f(weight)+",{"+",".join(map(f,local))+"}}")
            print("    {{"+",".join(parts)+"}},", file=file)
        print("};", file=file)
        print(f"constexpr SurfaceCorner SurfaceCorners{lod}[] = {{", file=file)
        for piece in pieces:
            source = ",".join(str(indices.index(i)) for i in piece["source"])
            for bary,uv in zip(piece["barycentric"],piece["uv"],strict=True):
                print("    {{"+source+"},{"+",".join(map(f,bary))+"},"+
                      ",".join(str(round(x*255)) for x in uv)+"},",file=file)
        print("};", file=file)
