"""Generate original graybox geometry in a private native Chambois (SP) package."""
import argparse
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile


# V3.1 retains low curbs at the campaign start. V4 sits above terrain
# inside zn01, below the BSP sky boundary (704). Both use the stock BSP.
def room(v4):
    offset = (-440, -4190, 448) if v4 else (-904, -4405, -293)
    top = 192 if v4 else 64
    boxes = (
        ((-400, -400, 0), (400, 400, 32)),
        ((-400, -400, 32), (-384, 400, top)),
        ((384, -400, 32), (400, 400, top)),
        ((-384, -400, 32), (384, -384, top)),
        ((-384, 384, 32), (384, 400, top)),
    )
    return tuple(tuple(tuple(a+b for a, b in zip(point, offset)) for point in box)
                 for box in boxes)


def geometry(boxes):
    vertices, indices = bytearray(), []
    for lower, upper in boxes:
        for axis in range(3):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            for sign in (-1, 1):
                normal, tangent, binormal = [0] * 3, [0] * 3, [0] * 3
                normal[axis], tangent[u], binormal[v] = sign, 1, sign
                start = len(vertices) // 68
                for s, t in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    xyz = list(upper if sign > 0 else lower)
                    xyz[u] = (lower, upper)[s][u]
                    xyz[v] = (lower, upper)[t][v]
                    vertices.extend(struct.pack("<3f3fI2f2f3f3f", *xyz, *normal, 0xffffffff,
                                                s, t, s, t, *tangent, *binormal))
                indices.extend(start + i for i in (0, 1, 2, 0, 2, 3))
    return vertices, indices


def make_map(source, destination, temporary, tools, v4):
    import apkf
    import cgb
    import cod2cells
    import kapf
    import scene

    boxes = room(v4)
    cell = "9" if v4 else "1"
    vertices, indices = geometry(boxes)
    colors = {"labgray": (145, 145, 145), "labnormal": (128, 128, 255),
              "labspec": (24, 24, 24), "c2white": (230, 230, 230)}
    textures = {name: cod2cells.plain_texture(value) for name, value in colors.items()}
    os.environ.update(C2_ONE_CELL=cell, C2_TEST="C")
    material = dict(shader="e_blend", overlay=False, tex="labgray", normal="labnormal", specular="labspec")
    cod2cells.write_cells(temporary, "chambois", [("labgray", 0, 1)],
                          [(0, 0, 0, len(vertices)//68, len(indices), 0)],
                          vertices, indices, {0: material}, textures, 0,
                          (*boxes[0][0], *boxes[0][1][:2], boxes[-1][1][2]))

    zones = sorted(int(p.name[2:4]) for p in source.glob("zn??.cod"))
    if not zones:
        raise ValueError(f"No zone archives in {source}")
    for number in zones:
        zone = f"zn{number:02d}.cod"
        template = source / zone
        parts = kapf.decompose(kapf.Archive(template))
        collisions = []
        for block in parts["sections"][0]["blocks"]:
            data = block["data"]
            if data.startswith(b"APKF"):
                pack = apkf.read(data)
                collisions.extend(pack.cpu(f) for f in pack.files if f["name"].endswith(".cgb"))
        [original] = collisions
        bounds = cgb.Cgb(original)
        first = number == zones[0]
        solids = [(1, 0x500000, lo, hi) for lo, hi in boxes] if first else []
        collision = temporary / (zone + ".cgb")
        collision.write_bytes(cgb.build(original[:0xD0], bounds.min, bounds.max, solids, []))
        command = [sys.executable, "-B", str(tools/"kapf/merge_zone.py"), str(template),
                   str(destination/zone), f"chambois_zone{number:02d}", str(temporary/"cells.pkl"),
                   str(collision), cell if first else ""]
        # All zones keep their source cells and collision (renamed, still
        # loaded by the directory walk): with other zones emptied the
        # opening actors fall forever and the intro beat never fires
        # (verify-sp4/sp6/sp17). The room cell/collision is appended in
        # zn01 alongside the original ones.
        command.append("--keep-source-cgb")
        if first:
            command.append("--textures")
        subprocess.run(command, check=True)
        scene.zone([destination/zone])

    def relocate(name, original):
        if name.lower() != "chambois.scnb":
            return None
        if v4:
            # Chambois moves the player to a second marker during startup.
            # Require both unique stock coordinates before editing either.
            entities = [original.entity_info(e) for e in original.entities]
            markers = []
            for kind, xy in (("info_player_start", (-904, -4405)), ("script_origin", (-903, -4444))):
                [marker] = [e for e in entities if e["class"] == kind and e["origin"][:2] == xy]
                markers.append(marker["offset"])
            lo, hi = boxes[0]
            for at in markers:
                struct.pack_into(">3f", original.data, at + 8,
                                 (lo[0]+hi[0])/2, (lo[1]+hi[1])/2, hi[2]+4)
        return original

    level = destination/"chambois.cod"
    if scene.edit_scenes(source/"chambois.cod", level, relocate) != 1:
        raise ValueError("Expected one Chambois level scene")
    # No one_cell: forcing every BSP leaf to cell 1 is present in all
    # title-locked builds (verify-sp1..sp21); left stock for this variant.
    scene.drop(level, [".bgib"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools", type=Path, required=True, help="repository tools directory")
    parser.add_argument("--game", type=Path, required=True, help="locally owned extracted game")
    parser.add_argument("--output", type=Path, required=True, help="new private game directory")
    parser.add_argument("--v4", action="store_true", help="elevated playable room in native cell 9")
    args = parser.parse_args()
    tools, game, output = (p.resolve() for p in (args.tools, args.game, args.output))
    if output.is_relative_to(game) or game.is_relative_to(output):
        parser.error("Use a separate output directory")
    output.mkdir()
    sys.path[:0] = [str(tools / name) for name in ("kapf", "cod2import", "carentan")]
    level_dir = game / "sp/chambois"
    replaced = {Path("sp/chambois") / "chambois.cod"}
    replaced.update(Path("sp/chambois") / p.name for p in level_dir.glob("zn??.cod"))
    for source in game.rglob("*"):
        relative = source.relative_to(game)
        if relative.match("enhanced-test-lab-sp-*.txt"):
            continue
        if source.is_file() and relative not in replaced:
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, target)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        make_map(game/"sp/chambois", output/"sp/chambois", Path(temp), tools, args.v4)
    version = 4 if args.v4 else 1
    (output/f"enhanced-test-lab-sp-v{version}.txt").write_text(
        f"Private Chambois graybox, SP V{version}\n", encoding="ascii")
    print(f"Native Test Lab staged at {output}")


if __name__ == "__main__":
    main()
