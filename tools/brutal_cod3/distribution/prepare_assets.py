"""Prepare the validated V0.1 geometry payloads from the user's stock campaign data."""

import argparse
from collections import defaultdict
from hashlib import file_digest
from pathlib import Path
import struct
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
for directory in (HERE.parent, HERE.parent / "phase4a", HERE.parents[1] / "kapf"):
    sys.path.insert(0, str(directory))

from aliases import build as build_aliases
from native import VERTEX, VERTEX52, target
from sources import outfit
from variants import REGIONS, variant

STOCK_CHARACTERS = "857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706"
ROLES = {"body": 1, "head": 2, "helmet": 3}
FORMAT = 1


def write_variants(folder, surfaces, prefix="phase4"):
    retained = {}
    count = sum(1 for _, part, _, _ in surfaces if part in ROLES)
    for region_id, region in enumerate(REGIONS, 1):
        packet = bytearray(struct.pack("<3I", 0x34444243, region_id, count))
        keys = set()
        for lod, part, index, body in surfaces:
            if part not in ROLES:
                continue
            key = lod, ROLES[part], len(body.faces) * 3
            if len(body.names) != 92 or key in keys:
                raise ValueError(f"Incompatible skeleton or surface at {key}")
            keys.add(key)
            rows, faces, _ = variant(body, part, region)
            mode = 0 if faces == body.faces and rows == body.rows else 1 if faces else 2
            declaration_at = target(body.p, body.s["at"] + 96)
            elements_at = target(body.p, declaration_at + 4)
            declaration = (body.p.d[declaration_at:declaration_at + 4]
                           + body.p.d[elements_at:elements_at + 12 * (len(body.s["elements"]) + 1)])
            vertices = indices = b""
            if mode == 1:
                if len(rows) >= 65536 or not np.isfinite(np.array(rows)[:, :3]).all():
                    raise ValueError(f"Invalid vertex data for {region} at {key}")
                if any(min(face) < 0 or max(face) >= len(rows) or len(set(face)) != 3 for face in faces):
                    raise ValueError(f"Invalid triangle for {region} at {key}")
                if rows[:len(body.rows)] != body.rows or any(
                    not 254 <= sum(row[7:11]) <= 256 or not all(0 <= j < len(body.palette) for j in row[3:7])
                    for row in rows
                ):
                    raise ValueError(f"Invalid skin data for {region} at {key}")
                start = body.s["vstart"]
                stride = body.s["stride"]
                pack = (lambda row: VERTEX.pack(*row)) if stride == VERTEX.size else lambda row: VERTEX52.pack(*row[:19])
                vertices = (body.mesh.gpu[start:start + len(body.rows) * stride]
                            + b"".join(pack(row) for row in rows[len(body.rows):]))
                indices = b"".join(struct.pack("<3H", *face) for face in faces)
            packet.extend(struct.pack("<8I", *key, mode, 3 * len(faces),
                                      len(declaration), len(vertices), len(indices)))
            packet.extend(declaration + vertices + indices)
            if part == "body" and index == 0:
                common = retained.setdefault(lod, set(body.faces))
                common.intersection_update(faces)
        if len(keys) != count or not 9 <= count <= 32:
            raise ValueError(f"Incomplete variant {region}")
        (folder / f"{prefix}-{region}.bin").write_bytes(packet)
    return retained


def write_decal_mesh(folder, surfaces, retained):
    meshes = []
    names = set()
    for lod, part, index, body in surfaces:
        if part != "body" or index != 0:
            continue
        torso = np.isin(body.joints, [0, 2, 3, 4, 5, 8, 12])
        torso_weight = (body.weights * torso).sum(axis=1) / body.weights.sum(axis=1)
        faces = [f for f in body.faces if f in retained[lod] and np.min(torso_weight[list(f)]) >= .75
                 and np.max(body.pos[list(f), 2]) >= 35 and np.min(body.pos[list(f), 2]) <= 66]
        indices = sorted({i for face in faces for i in face})
        remap = {source: local for local, source in enumerate(indices)}
        faces = [tuple(remap[i] for i in face) for face in faces]
        edges = defaultdict(list)
        welded = [tuple(np.rint(body.pos[i] * 10000).astype(int)) for i in indices]
        for j, face in enumerate(faces):
            for k in range(3):
                edges[tuple(sorted((welded[face[k - 1]], welded[face[k]])))].append(j)
        neighbors = [set() for _ in faces]
        for shared in edges.values():
            if len(shared) == 2:
                a, b = shared
                neighbors[a].add(b)
                neighbors[b].add(a)
        vertices = []
        for i in indices:
            point = np.append(body.pos[i], 1.)
            influences = []
            for joint, weight in zip(body.joints[i], body.weights[i], strict=True):
                if weight:
                    name = body.names[joint]
                    names.add(name)
                    influences.append((name, weight / body.weights[i].sum(), (body.inverse[joint] @ point)[:3]))
            vertices.append((body.pos[i], influences))
        meshes.append((lod, vertices, faces, neighbors))

    if [m[0] for m in meshes] != [2, 3, 4] or len(names) > 32:
        raise ValueError("Incomplete decal skeleton")
    names = sorted(names)
    packet = bytearray(struct.pack("<4sII", b"CBD1", FORMAT, len(names)))
    for name in names:
        encoded = name.encode("ascii")
        if not 0 < len(encoded) < 32:
            raise ValueError("Invalid decal bone name")
        packet.extend(encoded.ljust(32, b"\0"))
    for lod, vertices, faces, neighbors in meshes:
        if not vertices or not faces or len(faces) > 32767:
            raise ValueError(f"Invalid decal LOD {lod}")
        packet.extend(struct.pack("<3I", lod, len(vertices), len(faces)))
        for position, influences in vertices:
            packet.extend(struct.pack("<3f", *position))
            for name, weight, local in influences:
                packet.extend(struct.pack("<I4f", names.index(name), weight, *local))
            packet.extend(bytes(20 * (4 - len(influences))))
        for face, links in zip(faces, neighbors, strict=True):
            if len(links) > 3:
                raise ValueError("Invalid decal adjacency")
            packet.extend(struct.pack("<3I3i", *face, *sorted(links), *([-1] * (3 - len(links)))))
    (folder / "character-decals.bin").write_bytes(packet)


def prepare(game_root, destination):
    stock = game_root / "sp/chambois/char.cod"
    with stock.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != STOCK_CHARACTERS:
            raise ValueError("This game dump has an unsupported Chambois character archive")
    if destination.exists() or destination.is_relative_to(game_root):
        raise ValueError("Use a fresh cache directory outside the game assets")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="brutal-v01-", dir=destination.parent) as temp:
        staging = Path(temp) / "assets"
        staging.mkdir()
        surfaces = list(outfit(stock))
        retained = write_variants(staging, surfaces)
        write_decal_mesh(staging, surfaces, retained)
        build_aliases(stock, staging / "chambois.cod", "chambois")
        for campaign, relative in (
            ("laison", "sp/laison/chars.cod"),
            ("blkbrn", "sp/blkbrn/chars.cod"),
            ("falaise", "sp/falaise/chars.cod"),
            ("stbert", "sp/stbert/chars.cod"),
            ("crssrds", "sp/crssrds/chars.cod"),
            ("mace2", "sp/mace2/chars.cod"),
            ("island", "sp/island/chars.cod"),
            ("fuelplnt", "sp/fuelplnt/chars.cod"),
            ("forest", "sp/forest/chars.cod"),
            ("nightd", "sp/nightd/chars.cod"),
            ("hostage", "sp/hostage/chars.cod"),
        ):
            archive = game_root / relative
            if archive.is_file():
                try:
                    build_aliases(archive, staging / f"{campaign}.cod", campaign)
                except (OSError, ValueError) as error:
                    print(f"{campaign} uses the stock archive: {error}", file=sys.stderr)
                    (staging / f"{campaign}.cod").unlink(missing_ok=True)
        mace2 = game_root / "sp/mace2/chars.cod"
        if mace2.is_file():
            try:
                heads = {2: "c_wrmcht_head1_lod2.", 3: "c_pnzgren_ng_head1_lod3.",
                         4: "c_pnzgren_ng_head1_lod4."}
                write_variants(staging, list(outfit(mace2, heads)), "phase4-mace2")
            except (OSError, ValueError, AssertionError) as error:
                print(f"mace2 variants unavailable: {error}", file=sys.stderr)
                for region in ("head", "left-arm", "left-leg", "right-arm", "right-leg"):
                    (staging / f"phase4-mace2-{region}.bin").unlink(missing_ok=True)
        island = game_root / "sp/island/chars.cod"
        if island.is_file():
            try:
                heads = {2: "c_wrmcht_head1_lod2.", 3: "c_fallsh_i_ng_lod3_head_1.",
                         4: "c_fallsh_i_ng_lod4_head_1."}
                body = {2: "c_fallsh_ng_body1_lod2.", 3: "c_fallsh_ng_body_lod3.",
                        4: "c_fallsh_ng_body_lod4."}
                write_variants(staging, list(outfit(island, heads, body=body,
                                                    gear="c_fallsh_ng_gear1_lod{lod}.",
                                                    helmet="c_fallsh_ng_helm1_lod{lod}.")),
                               "phase4-island")
            except (OSError, ValueError, AssertionError) as error:
                print(f"island variants unavailable: {error}", file=sys.stderr)
                for region in ("head", "left-arm", "left-leg", "right-arm", "right-leg"):
                    (staging / f"phase4-island-{region}.bin").unlink(missing_ok=True)
        fuelplnt = game_root / "sp/fuelplnt/chars.cod"
        if fuelplnt.is_file():
            try:
                heads = {2: "c_wrmcht_tth_head1_lod2.", 3: "c_wrmcht2_ng_lod3_head_1.",
                         4: "c_wermcht2_ng_lod4_head_1."}
                body = {2: "c_wrmcht2_body_lod2.", 3: "c_wrmcht2_ng_lod3_body_1.",
                        4: "c_wermcht2_ng_lod4_body_1."}
                helmet = {2: "c_wrmcht2_helm1_lod2.", 3: "c_wrmcht2_ng_lod3_helm_1.",
                          4: "c_wermcht_ng_lod4_helm_1."}
                write_variants(staging, list(outfit(fuelplnt, heads, body=body,
                                                    gear="c_wrmcht2_ng_gear1_lod{lod}.",
                                                    helmet=helmet)),
                               "phase4-fuelplnt")
            except (OSError, ValueError, AssertionError) as error:
                print(f"fuelplnt variants unavailable: {error}", file=sys.stderr)
                for region in ("head", "left-arm", "left-leg", "right-arm", "right-leg"):
                    (staging / f"phase4-fuelplnt-{region}.bin").unlink(missing_ok=True)
        nightd = game_root / "sp/nightd/chars.cod"
        if nightd.is_file():
            try:
                heads = {2: "c_wrmcht_head1_lod2.", 3: "c_wrmcht_ng_lod3_head_1.",
                         4: "c_wermcht_ng_lod4_head_1."}
                body = {2: "c_wrmcht_body1_lod2.", 3: "c_wrmcht_ng_lod3_body_1.",
                        4: "c_wermcht_ng_lod4_body_1."}
                helmet = {2: "c_wrmcht_helm1_lod2.", 3: "c_wrmcht_ng_lod3_helm_1.",
                          4: "c_wermcht_ng_lod4_helm_1."}
                write_variants(staging, list(outfit(nightd, heads, body=body,
                                                    gear="c_wrmcht_ng_gear1_lod{lod}.",
                                                    helmet=helmet)),
                               "phase4-nightd")
            except (OSError, ValueError, AssertionError) as error:
                print(f"nightd variants unavailable: {error}", file=sys.stderr)
                for region in ("head", "left-arm", "left-leg", "right-arm", "right-leg"):
                    (staging / f"phase4-nightd-{region}.bin").unlink(missing_ok=True)
        forest = game_root / "sp/forest/chars.cod"
        if forest.is_file():
            try:
                heads = {2: "c_wrmcht_head1_lod2.", 3: "c_wrmcht_ng_lod3_head_1.",
                         4: "c_wermcht_ng_lod4_head_1."}
                body = {2: "c_wrmcht_body1_lod2.", 3: "c_wrmcht_ng_lod3_body_1.",
                        4: "c_wermcht_ng_lod4_body_1."}
                helmet = {2: "c_wrmcht_helm1_lod2.", 3: "c_wrmcht_ng_lod3_helm_1.",
                          4: "c_wermcht_ng_lod4_helm_1."}
                write_variants(staging, list(outfit(forest, heads, body=body,
                                                    gear="c_wrmcht_ng_gear1_lod{lod}.",
                                                    helmet=helmet)),
                               "phase4-forest")
            except (OSError, ValueError, AssertionError) as error:
                print(f"forest variants unavailable: {error}", file=sys.stderr)
                for region in ("head", "left-arm", "left-leg", "right-arm", "right-leg"):
                    (staging / f"phase4-forest-{region}.bin").unlink(missing_ok=True)
        hostage = game_root / "sp/hostage/chars.cod"
        if hostage.is_file():
            try:
                heads = {2: "c_wrmcht_tth_head1_lod2.", 3: "c_wrmcht2_ng_lod3_head_1.",
                         4: "c_wermcht2_ng_lod4_head_1."}
                body = {2: "c_wrmcht2_body_lod2.", 3: "c_wrmcht2_ng_lod3_body_1.",
                        4: "c_wermcht2_ng_lod4_body_1."}
                helmet = {2: "c_wrmcht2_helm1_lod2.", 3: "c_wrmcht2_ng_lod3_helm_1.",
                          4: "c_wermcht_ng_lod4_helm_1."}
                write_variants(staging, list(outfit(hostage, heads, body=body,
                                                    gear="c_wrmcht2_ng_gear1_lod{lod}.",
                                                    helmet=helmet)),
                               "phase4-hostage")
            except (OSError, ValueError, AssertionError) as error:
                print(f"hostage variants unavailable: {error}", file=sys.stderr)
                for region in ("head", "left-arm", "left-leg", "right-arm", "right-leg"):
                    (staging / f"phase4-hostage-{region}.bin").unlink(missing_ok=True)
        staging.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game_root", type=Path)
    parser.add_argument("cache_directory", type=Path)
    args = parser.parse_args()
    prepare(args.game_root.resolve(), args.cache_directory.resolve())
