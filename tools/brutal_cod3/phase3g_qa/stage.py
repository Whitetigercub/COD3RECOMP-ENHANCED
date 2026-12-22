"""Stage a private actor QA copy of the frozen V4 Chambois package."""
import argparse
from functools import partial
from hashlib import file_digest
import os
from pathlib import Path
import struct
import sys

TOOLS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(TOOLS / name) for name in ("kapf", "carentan")]
import scene

ZONE = Path("sp/chambois/zn01.cod")
PLACEMENTS = {
    "panzerschreck": ("actor_axis_pnzr_reg_pshreck", {"252": (-510, -4340, 484), "384": (-370, -4340, 484)}),
    "rifle": ("actor_axis_pnzr_reg_kar98", {"247": (-440, -4325, 484), "112": (-335, -4360, 484)}),
}
V4_ZONE = "5679f296f892d52edcf7755ac308f463bd95f2e674db9000421cf052aab6f763"


def move_actors(name, scn, actor_class, placements):
    if name.lower() != "chambois_zone01.scnb":
        return None
    found = set()
    for offset in scn.entities:
        if scn.string(scn.targets[offset + 4]) != actor_class:
            continue
        props = dict(scn.properties(offset))
        actor = props.get("export")
        if actor in placements:
            if actor in found:
                raise ValueError(f"Duplicate campaign export {actor}")
            found.add(actor)
            struct.pack_into(">3f", scn.data, offset + 8, *placements[actor])
            struct.pack_into(">3f", scn.data, offset + 80, 0, 90, 0)
    if found != placements.keys():
        raise ValueError(f"Campaign actors missing: {placements.keys() - found}")
    return scn


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pair", choices=PLACEMENTS, default="panzerschreck")
    args = parser.parse_args()
    base, output = args.game.resolve(), args.output.resolve()
    if not (base / "enhanced-test-lab-sp-v4.txt").is_file() or output.is_relative_to(base):
        parser.error("Use a V4 game and a separate, fresh output directory")
    with (base / ZONE).open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != V4_ZONE:
            parser.error("Expected the archived V4 zone")
    output.mkdir()
    for source in base.rglob("*"):
        relative = source.relative_to(base)
        if source.is_file() and relative != ZONE:
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, target)
    actor_class, placements = PLACEMENTS[args.pair]
    edit = partial(move_actors, actor_class=actor_class, placements=placements)
    if scene.edit_scenes(base / ZONE, output / ZONE, edit) != 1:
        raise ValueError("Expected exactly one zone scene")


if __name__ == "__main__":
    main()
