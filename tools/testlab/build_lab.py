"""Generate original graybox geometry in a private native Rouen package."""
import argparse
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile


BOXES = (
    ((-400, -400, 0), (400, 400, 32)),
    ((-400, -400, 32), (-384, 400, 160)),
    ((384, -400, 32), (400, 400, 160)),
    ((-384, -400, 32), (384, -384, 160)),
    ((-384, 384, 32), (384, 400, 160)),
)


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
    cod2cells.write_cells(temporary, "mp_rouen", [("labgray", 0, 1)],
                          [(0, 0, 0, len(vertices)//68, len(indices), 0)],
                          vertices, indices, {0: material}, textures, 0,
                          (-400, -400, 0, 400, 400, 160))

    for number in (1, 2, 3):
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
        boxes = [(1, 0x500000, lo, hi) for lo, hi in BOXES] if number == 1 else []
        collision = temporary / (zone + ".cgb")
        collision.write_bytes(cgb.build(original[:0xD0], bounds.min, bounds.max, boxes, []))
        command = [sys.executable, "-B", str(tools/"kapf/merge_zone.py"), str(template),
                   str(destination/zone), f"mp_rouen_zone{number:02d}", str(temporary/"cells.pkl"),
                   str(collision), "1" if number == 1 else "",
                   "--drop-source-cells", "--drop-assets"]
        if number == 1:
            command.append("--textures")
        subprocess.run(command, check=True)
        scene.zone([destination/zone])

    def relocate(name, original):
        if name.lower() != "mp_rouen.scnb":
            return None
        edited = original.with_instances_disabled()
        for entity in edited.entities:
            kind = edited.entity_info(entity)["class"]
            # V2: the War pools are separate so the player and the station
            # character have their own predictable spawns (Allies south,
            # Axis north facing back at the player). Every other pool
            # (deathmatch, team deathmatch, CTF, domination, HQ, single)
            # keeps the V1 point.
            if kind == "spawn_war_allies":
                struct.pack_into(">3f", edited.data, entity+8, 0, -260, 36)
                struct.pack_into(">3f", edited.data, entity+0x50, 0, 90, 0)
            elif kind == "spawn_war_axis":
                struct.pack_into(">3f", edited.data, entity+8, 0, 220, 36)
                struct.pack_into(">3f", edited.data, entity+0x50, 0, 270, 0)
            elif kind.startswith("spawn_") or kind == "info_player_start":
                struct.pack_into(">3f", edited.data, entity+8, 0, -180, 36)
                struct.pack_into(">3f", edited.data, entity+0x50, 0, 90, 0)
            elif kind in {"script_model", "script_origin"}:
                struct.pack_into(">f", edited.data, entity+16, -60000)
        return edited

    level = destination/"rouen.cod"
    if scene.edit_scenes(source/"rouen.cod", level, relocate) != 1:
        raise ValueError("Expected one Rouen level scene")
    scene.one_cell(level)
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
    replaced = {Path("mp/rouen") / name for name in ("rouen.cod", "zn01.cod", "zn02.cod", "zn03.cod")}
    for source in game.rglob("*"):
        relative = source.relative_to(game)
        if source.is_file() and relative not in replaced:
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, target)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        make_map(game/"mp/rouen", output/"mp/rouen", Path(temp), tools)
    (output/"enhanced-test-lab-v1.txt").write_text("Private Rouen graybox, V1\n", encoding="ascii")
    print(f"Native Test Lab staged at {output}")


if __name__ == "__main__":
    main()
