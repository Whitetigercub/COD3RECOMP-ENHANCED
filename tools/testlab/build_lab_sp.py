"""Generate original graybox geometry in a private native Chambois (SP) package."""
import argparse
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile


# Low curb instead of full walls (see OFFSET note): full-height walls
# around the start occlude the opening look-at beat in every build tried
# (verify-sp1..sp20 title-locked); testing whether sightlines pass over.
BOXES = (
    ((-400, -400, 0), (400, 400, 32)),
    ((-400, -400, 32), (-384, 400, 64)),
    ((384, -400, 32), (400, 400, 64)),
    ((-384, -400, 32), (384, -384, 64)),
    ((-384, 384, 32), (384, 400, 64)),
)

# The room sits on Chambois' original player start (-904,-4405,-261):
# sinking/relocating the opening actors left the mission intro waiting on
# its look-at beat forever (verify-sp1/sp2 title card at 85 s), while stock
# clears the title ~12 s after spmap. Floor top lands at the start z.
OFFSET = (-904, -4405, -293)
BOXES = tuple(
    (tuple(lo[i] + OFFSET[i] for i in range(3)), tuple(hi[i] + OFFSET[i] for i in range(3)))
    for lo, hi in BOXES)


def geometry():
    vertices, indices = bytearray(), []
    for lower, upper in BOXES:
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


def make_map(source, destination, temporary, tools):
    import apkf
    import cgb
    import cod2cells
    import kapf
    import scene

    vertices, indices = geometry()
    colors = {"labgray": (145, 145, 145), "labnormal": (128, 128, 255),
              "labspec": (24, 24, 24), "c2white": (230, 230, 230)}
    textures = {name: cod2cells.plain_texture(value) for name, value in colors.items()}
    os.environ.update(C2_ONE_CELL="1", C2_TEST="C")
    material = dict(shader="e_blend", overlay=False, tex="labgray", normal="labnormal", specular="labspec")
    cod2cells.write_cells(temporary, "chambois", [("labgray", 0, 1)],
                          [(0, 0, 0, len(vertices)//68, len(indices), 0)],
                          vertices, indices, {0: material}, textures, 0,
                          (OFFSET[0] - 400, OFFSET[1] - 400, OFFSET[2],
                           OFFSET[0] + 400, OFFSET[1] + 400, OFFSET[2] + 64))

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
        boxes = [(1, 0x500000, lo, hi) for lo, hi in BOXES] if first else []
        collision = temporary / (zone + ".cgb")
        collision.write_bytes(cgb.build(original[:0xD0], bounds.min, bounds.max, boxes, []))
        command = [sys.executable, "-B", str(tools/"kapf/merge_zone.py"), str(template),
                   str(destination/zone), f"chambois_zone{number:02d}", str(temporary/"cells.pkl"),
                   str(collision), "1" if first else ""]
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
        # Level scene untouched (instances included): every build that
        # disabled level instances or forced BSP cells stayed on the intro
        # title (verify-sp1..sp21); testing with both left stock.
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
        if source.is_file() and relative not in replaced:
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, target)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        make_map(game/"sp/chambois", output/"sp/chambois", Path(temp), tools)
    (output/"enhanced-test-lab-sp-v1.txt").write_text("Private Chambois graybox, SP V1\n", encoding="ascii")
    print(f"Native Test Lab staged at {output}")


if __name__ == "__main__":
    main()
