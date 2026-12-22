"""Build private references to a clipped chest patch. No copied mesh is emitted."""
from collections import defaultdict, deque
from pathlib import Path
import argparse
import json
import sys
import numpy as np

WORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORK / "phase4a"))
from sources import outfit

# Bind-space view of the front of the jacket, in native units.
CENTER = np.array([0., 53.])
HALF = 4.0
DEPTH_BAND = 3.0
WELD_SCALE = 10000
REGIONS = ("head", "left-arm", "right-arm", "left-leg", "right-leg")


def clip(points, weights, axis, boundary, sense):
    """Clip in projected bind space while retaining source-triangle coordinates."""
    distances = sense * (weights @ points[:, axis] - boundary)
    polygon = []
    for i, current in enumerate(weights):
        j = i - 1
        if (distances[i] >= 0) != (distances[j] >= 0):
            mix = distances[j] / (distances[j] - distances[i])
            polygon.append(weights[j] + mix * (current - weights[j]))
        if distances[i] >= 0:
            polygon.append(current)
    return np.array(polygon)


def build_patch(body):
    faces = np.array(body.faces)
    points = body.pos[faces]
    projected = points[:, :, (0, 2)] - CENTER
    edge = projected[:, 1:] - projected[:, :1]
    normal = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    determinant = edge[:, 0, 0] * edge[:, 1, 1] - edge[:, 0, 1] * edge[:, 1, 0]
    # The front of the chosen jacket is negative Y. Projected winding has
    # positive area for triangles facing that direction.
    front = normal[:, 1] < -1e-8
    seeds = []
    for face in np.flatnonzero(front & (abs(determinant) > 1e-8)):
        coords = np.linalg.solve(edge[face].T, -projected[face, 0])
        weights = np.array([1 - coords.sum(), *coords])
        if np.min(weights) >= -1e-7:
            seeds.append((float(weights @ points[face, :, 1]), int(face)))
    if not seeds:
        raise ValueError("The chest ray missed the front jacket surface")
    depth, seed = min(seeds)
    # Reject nearby back layers. The connected component below further limits
    # selection to the jacket panel hit by the ray.
    candidates = np.flatnonzero(
        front & (np.min(points[:, :, 1], axis=1) < depth + DEPTH_BAND)
        & (np.max(points[:, :, 1], axis=1) > depth - DEPTH_BAND)
        & np.all(np.min(projected, axis=1) <= HALF, axis=1)
        & np.all(np.max(projected, axis=1) >= -HALF, axis=1))
    by_edge = defaultdict(list)
    face_edges = {}
    welded = list(map(tuple, np.rint(body.pos * WELD_SCALE).astype(int)))
    for face in candidates:
        face = int(face)
        ids = [welded[i] for i in faces[face]]
        face_edges[face] = [tuple(sorted((ids[i-1], ids[i]))) for i in range(3)]
        for key in face_edges[face]:
            by_edge[key].append(face)
    if seed not in face_edges:
        raise ValueError("Seed is outside the patch selection")
    connected = {seed}
    queue = deque([seed])
    while queue:
        for edge_id in face_edges[queue.popleft()]:
            for face in by_edge[edge_id]:
                if face not in connected:
                    connected.add(face)
                    queue.append(face)

    pieces = []
    for face in sorted(connected):
        weights = np.eye(3)
        coords = np.column_stack((projected[face], points[face, :, 1] - depth))
        for axis in range(3):
            limit = HALF if axis < 2 else DEPTH_BAND
            weights = clip(coords, weights, axis, -limit, 1)
            if len(weights):
                weights = clip(coords, weights, axis, limit, -1)
            if len(weights) < 3:
                break
        for i in range(1, len(weights) - 1) if len(weights) >= 3 else ():
            barycentric = weights[[0, i, i+1]]
            uv = ((barycentric @ projected[face]) + HALF) / (2 * HALF)
            area = np.linalg.det(uv[1:] - uv[:1])
            if area <= 1e-9:
                continue
            pieces.append({"source": faces[face].tolist(), "barycentric": barycentric.tolist(),
                           "uv": uv.clip(0, 1).tolist()})
    if not pieces:
        raise ValueError("Empty chest patch")
    return pieces


def skin(body, palette):
    weights = body.weights / body.weights.sum(axis=1, keepdims=True)
    points = np.column_stack((body.pos, np.ones(len(body.pos))))
    skin_matrices = (palette @ body.inverse)[body.joints]
    return np.einsum("nkij,nj,nk->ni", skin_matrices, points, weights)[:, :3]


def evaluate(pieces, positions):
    """Skin the source vertices first. Evaluate each subdivision on that triangle."""
    indices = np.array([p["source"] for p in pieces])
    weights = np.array([p["barycentric"] for p in pieces])
    return np.einsum("nij,njk->nik", weights, positions[indices])


def verify_variant_triangles(lod, body, pieces, manifest, root):
    retained = {tuple(p["source"]) for p in pieces}
    stock = {tuple(f) for f in body.faces}
    assert retained <= stock
    for region in REGIONS:
        entry, = [v for v in manifest[region][str(lod)] if v["part"] == "body" and v["surface"] == 0]
        if entry["mode"] == "stock":
            faces = stock
        elif entry["mode"] == "replace":
            faces = set(map(tuple, np.fromfile(root / region / f"LOD{lod}" / "body-0" / "indices.bin",
                                              dtype="<u2").reshape(-1, 3).tolist()))
        else:
            raise ValueError(f"{region} suppresses the jacket")
        assert retained <= faces, (lod, region, retained - faces)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pose", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = WORK / "phase4a/review-assets"
    manifest = json.loads((root / "manifest.json").read_text())
    palettes = []
    for path in args.pose:
        data = np.frombuffer(path.read_bytes(), ">f4").astype(float).reshape(92, 4, 4).transpose(0, 2, 1)
        assert np.isfinite(data).all()
        palettes.append(data)
    result = {}
    for lod, part, submesh, body in outfit():
        if part != "body" or submesh != 0:
            continue
        pieces = build_patch(body)
        verify_variant_triangles(lod, body, pieces, manifest, root)
        weights = np.array([p["barycentric"] for p in pieces])
        assert weights.min() >= -1e-10
        assert np.max(abs(weights.sum(axis=2) - 1)) < 1e-12
        source = np.array([p["source"] for p in pieces])
        uv = np.array([p["uv"] for p in pieces])
        coverage = float(np.linalg.det(uv[:, 1:] - uv[:, :1]).sum() / 2)
        worst = 0.0
        for verts in [body.pos, *(skin(body, palette) for palette in palettes)]:
            triangles = verts[source]
            normal = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
            lengths = np.linalg.norm(normal, axis=1)
            assert lengths.min() > 1e-10
            unit = normal / lengths[:, None]
            patch = evaluate(pieces, verts)
            distance = np.abs(np.einsum("nvi,ni->nv", patch - triangles[:, :1], unit))
            worst = max(worst, float(np.max(distance)))
            assert np.max(distance) < 1e-9
            assert np.min(np.einsum("ni,ni->n", np.cross(patch[:,1]-patch[:,0], patch[:,2]-patch[:,0]), unit)) > 0
        print(f"LOD{lod}: {len(pieces)} patch triangles, {len(set(map(tuple, source)))} source triangles,"
              f" {coverage:.1%} mask footprint, max plane error {worst:.2e}, all five deltas retain every source triangle")
        result[lod] = pieces
    assert set(result) == {2, 3, 4}
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
