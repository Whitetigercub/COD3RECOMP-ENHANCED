"""Single-player counterpart of launch_lab.py: native SP loader, isolated session."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True, help="SP CoD3.exe (single-player build)")
    parser.add_argument("--support", type=Path, default=None, help="dir with ffmpeg dlls + CoD3Recomp.ini (default: exe dir)")
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--session", type=Path, required=True)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--seconds", type=int, default=70)
    parser.add_argument("--seed-saves", type=Path, default=None, help="saves dir copied into the session (checkpoint resume tests)")
    parser.add_argument("--checkpoint", action="store_true", help="frontend Continue-load path instead of fresh spmap")
    parser.add_argument("--station", choices=("dixon", "panzergrenadier"),
                        help="campaign character display (requires the V4.1 SP runtime)")
    args = parser.parse_args()
    exe, game, session = (path.resolve() for path in (args.exe, args.game, args.session))
    support = (args.support or exe.parent).resolve()
    v4 = (game/"enhanced-test-lab-sp-v4.txt").is_file()
    if args.station and not v4:
        parser.error("--station requires a V4 package")
    if v4 and (args.checkpoint or args.seed_saves):
        parser.error("V4 uses a fresh campaign start")
    if not v4 and not (game/"enhanced-test-lab-sp-v1.txt").is_file():
        parser.error("Build the private SP game directory first (build_lab_sp.py)")
    session.mkdir(parents=True)
    shutil.copyfile(exe, session/"CoD3.exe")
    for name in ("avcodec-62.dll", "avutil-60.dll", "swresample-6.dll"):
        shutil.copyfile(support/name, session/name)
    ini = (support/"CoD3Recomp.ini").read_text(encoding="utf-8-sig")
    for key, value in {"resolution": "1280x720", "auto_update": "0"}.items():
        ini, matches = re.subn(rf"(?m)^{key}[ \t]*=.*$", f"{key} = {value}", ini)
        if not matches:
            ini += f"\n{key} = {value}\n"
    (session/"CoD3Recomp.ini").write_text(ini, encoding="utf-8")
    (session/"game.path").write_text(str(game), encoding="ascii")
    for directory in ("cache", "saves"):
        (session/directory).mkdir()
    if args.seed_saves:
        shutil.copytree(args.seed_saves.resolve(), session/"saves", dirs_exist_ok=True)
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("COD3_")}
    env.update(LOCALAPPDATA=str(session/"cache"), COD3_SAVES=str(session/"saves"))
    if v4:
        env.update(COD3_MAP="chambois,14", COD3_PAD="5:start 8:a", COD3_SKIPFILMS="1",
                   COD3_NOFILMS="1", COD3_CMD="24:god")
        if args.verify:
            env.update(COD3_BACKGROUND="1", COD3_COOP_HIDDEN="1", COD3_NOPAD="1",
                       COD3_RENDER_STATS="1", COD3_PROBE40="9",
                       COD3_PAD="5:start 8:a 32:ly+/3 37:rx+100/1 41:ly+/3 47:ly-/2 53:lx-/3 60:ly-/3",
                       COD3_COOP_SHOTS="29 34 40 45 51 58 65 85 105 125")
    elif args.verify:
        # Proven SP harness pattern (work/run-campaign.py): spmap issued by
        # COD3_MAP at that clock second, menu driven by COD3_PAD, films
        # skipped. The graybox sits on the original player start; after
        # load, setviewpos faces the player south toward the opening
        # look-at triggers (the intro beat that blocked origin-room builds,
        # verify-sp1/sp2), scripted stick holds walk him, `where` logs
        # position where the SP console provides it.
        env.update(COD3_BACKGROUND="1", COD3_COOP_HIDDEN="1", COD3_NOPAD="1",
                   COD3_SKIPFILMS="1", COD3_NOFILMS="1", COD3_RENDER_STATS="1",
                   COD3_PAD="5:start 8:a 68:ly+/3 76:rx+100/1 78:ly+/2",
                   COD3_COOP_SHOTS="33 45 70 80 90 97")
        if args.checkpoint:
            # Checkpoint resume via the frontend: seeded saves hold a
            # post-intro checkpoint (CONTINUE row enabled, verify-sp7);
            # selecting it resumes past the mission-start intro beat
            # (which blocks fresh spmap starts on the graybox,
            # verify-sp1..sp6), then setviewpos puts the player in the
            # room. loadgame_restart at the menu did nothing (sp7).
            env.update(COD3_PAD="5:start 8:a 36:down 38:a 42:a 48:a "
                                "62:ly+/3 72:ly-/2",
                       COD3_COOP_SHOTS="62 67 72 77 82 87 92",
                       COD3_CMD=("60:noclip;"
                                 "61:setviewpos -904 -4405 -261 270 0;"
                                 "66:setviewpos -904 -4405 -261 270 0;"
                                 "71:setviewpos -904 -4405 -261 270 0;"
                                 "76:setviewpos -904 -3805 -261 180 0;"
                                 "81:setviewpos -904 -4405 -261 90 0;"
                                 "86:setviewpos -1204 -4405 -261 0 0;"
                                 "91:setviewpos -904 -4405 -261 270 0;100:quit"))
        else:
            env.update(COD3_MAP="chambois,14",
                       COD3_CMD=("24:god;65:setviewpos -904 -4405 -261 270 0;"
                                 "75:setviewpos -904 -4405 -261 270 0;"
                                 "85:setviewpos -904 -4405 -261 90 0;95:where;100:quit"))
    if args.station:
        env.update(COD3_TESTLAB_STATION=args.station, COD3_PROBE40="9")
        env["COD3_CMD"] += ";32:cg_drawgun 0;33:cg_draw2D 0"
        if args.verify:
            env.update(COD3_PAD="5:start 8:a 41:ly+/0.25 46:ly-/0.7 49:lx+/0.9 51:rx-62/1",
                       COD3_COOP_SHOTS="39 44 48 55 65")
    with subprocess.Popen([str(session/"CoD3.exe")], cwd=session, env=env,
                          creationflags=subprocess.DETACHED_PROCESS) as process:
        try:
            process.wait(timeout=args.seconds if args.verify else None)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            process.terminate()
            process.wait(timeout=12)
    print(f"Session output: {session}")


if __name__ == "__main__":
    main()
