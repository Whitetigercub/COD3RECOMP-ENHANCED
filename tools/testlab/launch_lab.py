"""Use the native local MP loader with isolated settings, saves and captures."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--session", type=Path, required=True)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    runtime, game, session = (path.resolve() for path in (args.runtime, args.game, args.session))
    if not (game/"enhanced-test-lab-v1.txt").is_file():
        parser.error("Build the private game directory first")
    session.mkdir(parents=True)
    for name in ("CoD3MP.exe", "avcodec-62.dll", "avutil-60.dll", "swresample-6.dll"):
        shutil.copyfile(runtime/name, session/name)
    ini = (runtime/"CoD3Recomp.ini").read_text(encoding="utf-8-sig")
    for key, value in {"resolution": "1280x720", "auto_update": "0"}.items():
        ini, matches = re.subn(rf"(?m)^{key}[ \t]*=.*$", f"{key} = {value}", ini)
        if not matches:
            ini += f"\n{key} = {value}\n"
    (session/"CoD3Recomp.ini").write_text(ini, encoding="utf-8")
    # One deterministic kit for every bot in this session: rifleman base (a
    # fixed look per side), no frags or smokes (no combat effects around the
    # station). bot_pose replaces the main weapon per bot anyway.
    (session/"bot_kits.txt").write_text(
        "# Test Lab station kit: one rifleman, no grenades. See tools/testlab/README.md.\n"
        "1 rifleman - 0 0\n", encoding="ascii")
    for directory in ("cache", "saves"):
        (session/directory).mkdir()
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("COD3_")}
    env.update(LOCALAPPDATA=str(session/"cache"), COD3_SAVES=str(session/"saves"))
    if args.verify:
        # Timeline from the log: the big test waits 20 s before devmap rouen,
        # the map is known at ~23 s and the side-selection menu is up by
        # ~30 s. Down+A cycles pick ALLIES (row 1) so the player spawns at
        # the south War pool (the Down+A pick landed Allies in one run and
        # Axis in another; the station works either way). Bots are added by
        # console (bot_add); observed assignment puts both on the host's
        # team at first (identical riflemen), with prematch rebalance after
        # map_restart able to move one bot to the other side. bot_pose
        # (bots.cpp, 0.5.206) holds
        # them still in a row in front of the host without firing; gun
        # assignment by slot gives the Allies bot the M1 Garand and the Axis
        # bot the Kar98. Distance/facing steps (each >=11 s apart, shots
        # >=7 s after the command) give close, medium, distant, front, side
        # and rear inspection: every bot_pose respawns the bots at their
        # side pools, and short settles put that respawn smoke/push on
        # camera (verify-station1/2 black and helmet-only frames). Pose
        # stays on through map_restart, which re-poses the same station.
        env.update(COD3_BACKGROUND="1", COD3_COOP_HIDDEN="1", COD3_NOPAD="1",
                   COD3_BIG_TEST="rouen", COD3_BIG_BOTS="0", COD3_BIG_MODE="war",
                   COD3_BIG_SECONDS="135", COD3_RENDER_STATS="1", COD3_BOT_EXTRA_GUN="0",
                   COD3_PAD=("30:down 32:a 35:down 37:a 40:down 42:a 45:down 47:a "
                             "124:ly+/2"),
                   COD3_SHOTS="58 70 82 94 106 118 148",
                   COD3_CMD=("36:bot_add 1;44:bot_add 2;48:cg_drawgun 0;49:cg_draw2D 0;"
                             "50:bot_pose m1garand,kar98 150 0;58:where;"
                             "62:bot_pose m1garand,kar98 150 90;70:where;"
                             "74:bot_pose m1garand,kar98 150 -90;82:where;"
                             "86:bot_pose m1garand,kar98 150 180;94:where;"
                             "98:bot_pose m1garand,kar98 100 90;106:where;"
                             "110:bot_pose m1garand,kar98 250 0;118:where;"
                             "122:bot_pose m1garand,kar98 150 0;127:where;"
                             "130:map_restart;148:where"))
    command = [str(session/"CoD3MP.exe"), "--game", str(game)]
    with subprocess.Popen(command, cwd=session, env=env, creationflags=subprocess.DETACHED_PROCESS) as process:
        try:
            process.wait(timeout=200 if args.verify else None)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            process.terminate()
            process.wait()
    print(f"Session output: {session}")


if __name__ == "__main__":
    main()
