#!/usr/bin/env python3
"""Convert the Blender Santa hat OBJ into guest 60-byte skinned vertices.

Usage (from repo root):
  python -I tools/jolly/convert_hat.py \
      --obj tools/jolly/santa_hat_lod2.obj \
      --archive <private-game>/mp/rouen/rouen.cod --block 16 \
      --mesh-prefix c_uspriv_ng_helm1_lod2 --auto-fit \
      --out CoD3Host/jolly_hat_us1_lod2_data.h --name Us1Lod2

--auto-fit places the hat from the stock mesh's own bind box using the
approved US-Lod2 ratios (brim radius 0.9605 x half-width, brim base at
0.4075 of the box height, centred on the box), so every model/LOD keeps
the approved appearance relative to its own helmet. The skeleton is
resolved through the mesh's own SKEL reference (name-pool names are
truncated and collide). See tools/jolly/README.md for the full pipeline
and the per-model/LOD generation table.

The hat is fitted into the stock helmet's bind pose (position box, forward
axis, scale/height constants below, overridable for iteration). Skinning
(bone slots + weights) is transferred from the nearest stock helmet vertex,
so head tracking follows the helmet bone exactly as the stock mesh does.
Normals/tangents/binormals are computed from the hat geometry (DEC3N,
binormal = tangent x normal, matching stock). UVs are cylindrical into a
generated red-fabric / white-fur atlas (hat_atlas.png next to the header and
embedded in it). Indices are the Blender OBJ triangles (BE u16 in the
header as numeric u16 values). Output header is consumed by
CoD3Host/mp_fixes.cpp (Make Soldiers More Jolly).
"""
import argparse
import math
import os
import struct
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "kapf"))
sys.path.insert(0, str(REPO / "tools" / "brutal_cod3"))
import apkf  # noqa: E402
import kapf  # noqa: E402
import native  # noqa: E402

VERTEX = struct.Struct(">3f4B4BI6fIII")


def parse_obj(path):
    verts, faces = [], []  # faces: (a,b,c,material)
    material = "default"
    for line in Path(path).read_text().splitlines():
        if line.startswith("v "):
            verts.append(tuple(float(x) for x in line.split()[1:4]))
        elif line.startswith("usemtl "):
            material = line.split()[1]
        elif line.startswith("f "):
            idx = [int(t.split("/")[0]) - 1 for t in line.split()[1:4]]
            if len(idx) == 3:
                faces.append((idx[0], idx[1], idx[2], material))
    return np.array(verts, dtype=np.float64), faces


def load_body(archive_path, block, mesh_prefix):
    """Load a stock skinned surface, resolving its SKEL via the mesh's own
    reference (name-pool names are truncated to 28 chars and collide, so
    selecting the skeleton by name prefix is ambiguous)."""
    arch = kapf.Archive(archive_path)
    pack = apkf.read(arch.block(block))
    meshes = [f for f in pack.files if pack.types[f["type"]]["name"] == "MESH" and f["name"].startswith(mesh_prefix)]
    assert meshes, f"{mesh_prefix}: no MESH matches in block {block}"
    if len(meshes) > 1:
        # SP char.cod registers some helmets twice (identical entries; verified
        # in sp_helmets probe: same verts/box/bones). Use the first.
        print(f"note: {len(meshes)} MESH matches for {mesh_prefix} in block {block}; using the first")
    mesh = meshes[0]
    skel_at = native.target(pack, mesh["at"] + 16)
    skels = [f for f in pack.files if pack.types[f["type"]]["name"] == "SKEL" and f["at"] == skel_at]
    assert len(skels) == 1, f"{mesh_prefix}: skeleton ref {skel_at:#x} matched {len(skels)} SKEL"
    return native.Body(pack, mesh, skels[0])


def dec3n(vec):
    word = 0
    for shift, comp in zip((0, 10, 20), vec):
        word |= (int(round(float(comp) * 511.0)) & 0x3FF) << shift
    return word


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def make_atlas(path):
    from PIL import Image
    rng = np.random.default_rng(1234)
    size = 512
    img = np.zeros((size, size, 3), dtype=np.float64)
    # texture v=0 is the TOP row; guest v small -> top of PNG.
    # red fabric: v in [0.02, 0.60]; white fur: v in [0.60, 0.98]
    red = np.array([176.0, 20.0, 20.0])
    fur = np.array([240.0, 236.0, 228.0])
    for y in range(size):
        v = y / size
        base = red if v < 0.60 else fur
        img[y, :, :] = base
    # fabric weave: fine checker + noise
    yy, xx = np.mgrid[0:size, 0:size]
    weave = ((xx // 3 + yy // 3) % 2) * 10.0 - 5.0
    noise = rng.normal(0, 9.0, (size, size))
    streak = rng.normal(0, 13.0, (size, size // 16 + 1))[:, :size].repeat(16, axis=1)[:, :size]
    red_mask = yy < int(0.60 * size)
    img[red_mask] += (weave[red_mask] + noise[red_mask])[:, None]
    img[~red_mask] += (streak[~red_mask] * 0.8 + noise[~red_mask] * 0.5)[:, None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    Image.fromarray(img, "RGB").save(path)
    return path.read_bytes()


def make_grey_png():
    from PIL import Image
    import io
    img = Image.new("RGB", (16, 16), (168, 168, 168))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--obj", required=True)
    ap.add_argument("--archive", required=True)
    ap.add_argument("--block", type=int, required=True)
    ap.add_argument("--mesh-prefix", required=True)
    ap.add_argument("--skel-prefix", default=None,
                    help="optional: only as a sanity hint; the SKEL is resolved via the mesh reference")
    ap.add_argument("--out", required=True)
    ap.add_argument("--forward", choices=("-y", "+y"), default="-y")
    ap.add_argument("--scale", type=float, default=32.0)
    ap.add_argument("--z0", type=float, default=69.0)
    ap.add_argument("--centre-x", type=float, default=0.0)
    ap.add_argument("--centre-y", type=float, default=-1.96)
    ap.add_argument("--auto-fit", action="store_true")
    ap.add_argument("--rear-clearance", type=float, default=0.0, metavar="UNITS",
                    help="extend the rear half in bind space, tapering to zero at the centre")
    ap.add_argument("--no-embed-textures", action="store_true",
                    help="omit the atlas/grey PNG arrays (shared from the US LOD2 header in the host)")
    ap.add_argument("--name", default="Us1Lod2")
    args = ap.parse_args()

    verts_b, faces_b = parse_obj(args.obj)
    print(f"blender: {len(verts_b)} verts, {len(faces_b)} tris")

    # Stock template first: --auto-fit derives the placement from its box.
    body = load_body(args.archive, args.block, args.mesh_prefix)
    stock_pos = body.pos
    if args.auto_fit:
        lo_s, hi_s = stock_pos.min(axis=0), stock_pos.max(axis=0)
        xhalf = (hi_s[0] - lo_s[0]) / 2.0
        zspan = hi_s[2] - lo_s[2]
        args.centre_x = float((lo_s[0] + hi_s[0]) / 2.0)
        args.centre_y = float((lo_s[1] + hi_s[1]) / 2.0)
        args.scale = 0.9605 * xhalf / 0.154
        args.z0 = float(lo_s[2] + 0.4075 * zspan)
        print(f"auto-fit from stock box {lo_s.round(2)}..{hi_s.round(2)}: centre "
              f"({args.centre_x:.3f},{args.centre_y:.3f}) scale {args.scale:.3f} z0 {args.z0:.3f}")

    # Fit transform: blender (x fwd, y lat, z up) -> bind space.
    # fwd = (0,-1,0) or (0,+1,0); lat = (+1,0,0); up = (0,0,1).
    fwd = np.array([0.0, -1.0 if args.forward == "-y" else 1.0, 0.0])
    lat = np.array([1.0, 0.0, 0.0])
    up = np.array([0.0, 0.0, 1.0])
    basis = np.stack([fwd, lat, up], axis=1)  # columns: blender axes in bind space
    det = np.linalg.det(basis)
    centre = np.array([args.centre_x, args.centre_y, args.z0])
    verts = (basis @ (verts_b * args.scale).T).T + centre
    if args.rear_clearance:
        rear = np.maximum(0.0, -(verts_b[:, 0] / np.max(np.abs(verts_b[:, 0]))))
        verts -= (args.rear_clearance * rear)[:, None] * fwd
    print(f"basis det {det:+.0f}; bind box min {verts.min(axis=0).round(2)} max {verts.max(axis=0).round(2)}")
    faces = []
    for a, b, c, mat in faces_b:
        if det < 0:
            b, c = c, b
        faces.append((a, b, c, mat))

    # Smooth normals from geometry.
    normals = np.zeros_like(verts)
    for a, b, c, _mat in faces:
        n = np.cross(verts[b] - verts[a], verts[c] - verts[a])
        normals[a] += n; normals[b] += n; normals[c] += n
    normals = np.array([unit(n) for n in normals])

    # Per-vertex material zone from Blender z (brim/pom fur below z=0.052 in
    # hat space; pompom is a separate object with z around the tip but its
    # faces are WhiteFur - use incident face materials).
    zone = np.full(len(verts), "fur", dtype=object)
    counts = {}
    for a, b, c, mat in faces:
        for i in (a, b, c):
            counts.setdefault(i, {})
            counts[i][mat] = counts[i].get(mat, 0) + 1
    for i, tally in counts.items():
        zone[i] = max(tally, key=tally.get)

    # Cylindrical UVs in Blender space (seam at back: angle from -fwd).
    theta = np.arctan2(verts_b[:, 1], verts_b[:, 0])  # 0 at blender +x (fwd)
    u_raw = (theta + math.pi) / (2 * math.pi)  # seam at back (theta=pi)
    vcoord = np.zeros(len(verts))
    for i in range(len(verts)):
        zb = verts_b[i, 2]
        if zone[i] == "SantaRed":
            # crown: z 0.052..0.226 -> v 0.56..0.06
            t = min(max((zb - 0.052) / (0.226 - 0.052), 0.0), 1.0)
            vcoord[i] = 0.56 - 0.50 * t
        else:
            # fur brim (z 0..0.066) and pompom (z ~0.19..0.25): fur band.
            # pompom verts are those whose incident faces are all fur and
            # z > 0.1 (they sit at the tip); map by local direction instead.
            if zb > 0.10:
                d = verts_b[i] - np.array([0.092, 0.0, 0.202])
                polar = math.atan2(math.hypot(d[0], d[1]), d[2]) / math.pi  # 0..1
                vcoord[i] = 0.62 + 0.34 * polar
            else:
                t = min(max(zb / 0.066, 0.0), 1.0)
                vcoord[i] = 0.98 - 0.36 * t
    uvs = np.stack([u_raw, vcoord], axis=1)

    # Tangents from UV derivatives (per original vertex, seam-aware unwrap
    # per face by shifting corner u by +-1 toward the first corner).
    tangents = np.zeros_like(verts)
    for a, b, c, _m in faces:
        pa, pb, pc = verts[a], verts[b], verts[c]
        ua = uvs[a].copy()
        def adj(idx):
            uv = uvs[idx].copy()
            while uv[0] - ua[0] > 0.5: uv[0] -= 1.0
            while uv[0] - ua[0] < -0.5: uv[0] += 1.0
            return uv
        ub, uc = adj(b), adj(c)
        e1, e2 = pb - pa, pc - pa
        du1, dv1 = ub - ua
        du2, dv2 = uc - ua
        detuv = du1 * dv2 - du2 * dv1
        if abs(detuv) < 1e-12:
            continue
        t = (e1 * dv2 - e2 * dv1) / detuv
        for i in (a, b, c):
            tangents[i] += t
    tangents_out = []
    binormals_out = []
    for i in range(len(verts)):
        t = tangents[i] - normals[i] * float(np.dot(tangents[i], normals[i]))
        if np.linalg.norm(t) < 1e-9:  # fallback: azimuthal direction
            t = np.cross(normals[i], np.array([0.0, 0.0, 1.0]))
            if np.linalg.norm(t) < 1e-9:
                t = np.cross(normals[i], np.array([0.0, 1.0, 0.0]))
        t = unit(t)
        b = unit(np.cross(t, normals[i]))  # stock: binormal ~ tangent x normal
        tangents_out.append(t)
        binormals_out.append(b)
    tangents_out = np.array(tangents_out)
    binormals_out = np.array(binormals_out)

    # Skinning transfer from stock helmet (nearest bind-space vertex).
    # (body/stock_pos already loaded above for --auto-fit.)
    slots = np.zeros((len(verts), 4), dtype=int)
    weights = np.zeros((len(verts), 4), dtype=int)
    for i, p in enumerate(verts):
        d = np.sum((stock_pos - p) ** 2, axis=1)
        j = int(np.argmin(d))
        row = body.rows[j]
        slots[i] = row[3:7]
        weights[i] = row[7:11]
    dom = {}
    for i in range(len(verts)):
        k = int(np.argmax(weights[i]))
        name = body.names[int(body.joints[i][k])] if False else body.names[int(body.palette[slots[i][k]])]
        dom[name] = dom.get(name, 0) + 1
    print("transferred dominant bones:", dom)
    print("weight sums:", weights.sum(axis=1).min(), weights.sum(axis=1).max())

    # Seam-split output vertices: cache (orig, u_adjust) per face corner.
    out_verts = []   # (orig_index, uv)
    indices = []
    cache = {}
    for a, b, c, _m in faces:
        tri = []
        ua = uvs[a]
        for idx in (a, b, c):
            adjv = 0
            while uvs[idx][0] + adjv - ua[0] > 0.5: adjv -= 1
            while uvs[idx][0] + adjv - ua[0] < -0.5: adjv += 1
            key = (idx, adjv)
            if key not in cache:
                cache[key] = len(out_verts)
                uv = uvs[idx].copy(); uv[0] += adjv
                out_verts.append((idx, uv))
            tri.append(cache[key])
        indices.extend(tri)
    print(f"output verts {len(out_verts)} (from {len(verts)} blender verts), indices {len(indices)}")

    # Signed volume sanity vs stock.
    def signed_volume(V, F):
        vol = 0.0
        for a, b, c in F:
            vol += float(np.dot(V[a], np.cross(V[b], V[c]))) / 6.0
        return vol
    hat_vol = signed_volume(verts, [(a, b, c) for a, b, c, _ in faces])
    stock_vol = signed_volume(stock_pos, body.faces)
    print(f"signed volume hat {hat_vol:.1f}, stock {stock_vol:.1f}")

    # Pack rows.
    rows = []
    for orig, uv in out_verts:
        p = verts[orig]
        row = (float(p[0]), float(p[1]), float(p[2]),
               *[int(x) for x in slots[orig]], *[int(x) for x in weights[orig]],
               dec3n(normals[orig]),
               float(uv[0]), float(uv[1]), float(uv[0]), float(uv[1]), float(uv[0]), float(uv[1]),
               0xFFFFFFFF, dec3n(tangents_out[orig]), dec3n(binormals_out[orig]))
        rows.append(row)
    words = []
    for row in rows:
        words.extend(struct.unpack(">15I", VERTEX.pack(*row)))
    lo = verts.min(axis=0); hi = verts.max(axis=0)

    out_path = Path(args.out)
    atlas_png = make_atlas(out_path.with_name("hat_atlas.png"))
    grey_png = make_grey_png()
    name = args.name
    with open(out_path, "w") as f:
        f.write("// GENERATED by tools/jolly/convert_hat.py - do not edit by hand.\n")
        f.write(f"// Santa hat ({args.obj}), fitted to stock {args.mesh_prefix} LOD2 bind pose.\n")
        f.write(f"static const uint32_t kJollyHat{name}Words[] = {{\n")
        for i in range(0, len(words), 8):
            f.write("    " + ", ".join(f"0x{w:08X}u" for w in words[i:i+8]) + ",\n")
        f.write("};\n")
        f.write(f"static const uint16_t kJollyHat{name}Indices[] = {{\n")
        for i in range(0, len(indices), 12):
            f.write("    " + ", ".join(str(x) for x in indices[i:i+12]) + ",\n")
        f.write("};\n")
        f.write(f"static const uint32_t kJollyHat{name}Vertices = {len(rows)};\n")
        f.write(f"static const uint32_t kJollyHat{name}IndexCount = {len(indices)};\n")
        f.write(f"static const float kJollyHat{name}BoxLo[3] = {{ {lo[0]:.4f}f, {lo[1]:.4f}f, {lo[2]:.4f}f }};\n")
        f.write(f"static const float kJollyHat{name}BoxHi[3] = {{ {hi[0]:.4f}f, {hi[1]:.4f}f, {hi[2]:.4f}f }};\n")
        for label, data in (() if args.no_embed_textures else (("AtlasPng", atlas_png), ("GreyPng", grey_png))):
            f.write(f"static const uint8_t kJollyHat{label}[] = {{\n")
            for i in range(0, len(data), 16):
                f.write("    " + ", ".join(str(x) for x in data[i:i+16]) + ",\n")
            f.write("};\n")
    print("wrote", out_path, "atlas png", len(atlas_png), "bytes")


if __name__ == "__main__":
    main()
