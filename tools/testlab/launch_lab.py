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
    for directory in ("cache", "saves"):
        (session/directory).mkdir()
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("COD3_")}
    env.update(LOCALAPPDATA=str(session/"cache"), COD3_SAVES=str(session/"saves"))
    if args.verify:
        # Timeline from the log: the big test waits 20 s before devmap rouen,
        # the map is known at ~23 s and the side-selection menu is up by
        # ~30 s. Press A repeatedly from then (a scripted press is only spent
        # once the title reads it); the big test's own A taps are lost while
        # COD3_PAD holds exist, so the script carries the side pick. Movement
        # holds start after the expected spawn (~36 s): short legs (2 s at
        # ~200 u/s in an 800x800 room) forward, back and sideways, `where`
        # logging each leg. Legs stop at the walls: holding into a wall for
        # 2 s trips the host's unstick aid, which teleports the player back.
        # Four bots keep the deathmatch running: with zero bots the view
        # switched to the fixed letterboxed intermission camera ~26 s after
        # GO while the player record kept moving (verify-v2..v4 logs); with
        # bots the first-person view follows the player (verify-v6 shots at
        # 47 s and 52 s). No right-stick turn is scripted.
        env.update(COD3_BACKGROUND="1", COD3_COOP_HIDDEN="1", COD3_NOPAD="1",
                   COD3_BIG_TEST="rouen", COD3_BIG_BOTS="4", COD3_BIG_MODE="dm",
                   COD3_BIG_SECONDS="50", COD3_RENDER_STATS="1",
                   COD3_PAD=("30:a 32:a 34:a 36:a 38:a 40:a 42:a "
                             "48:ly+/2 52:ly-/2 56:lx+/2 62:lx-/2"),
                   COD3_SHOTS="47 52 58 64 70 76",
                   COD3_CMD=("41:cg_draw2D 0;47:where;52:where;58:where;64:where;"
                             "70:where;75:where;79:map_restart;87:where"))
    command = [str(session/"CoD3MP.exe"), "--game", str(game)]
    with subprocess.Popen(command, cwd=session, env=env, creationflags=subprocess.DETACHED_PROCESS) as process:
        try:
            process.wait(timeout=140 if args.verify else None)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            process.terminate()
            process.wait()
    print(f"Session output: {session}")


if __name__ == "__main__":
    main()
