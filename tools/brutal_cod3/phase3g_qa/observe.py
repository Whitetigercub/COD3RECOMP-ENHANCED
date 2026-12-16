"""Run an observation-only Phase 3G Chambois session with private saves."""
import argparse
from hashlib import file_digest
import os
from pathlib import Path
import re
import shutil
import subprocess

CHECKPOINT_EXE = "f7555136b246cdeb7c452fd9056b9d152dff45900e2c91aa67b4a469bed78fd3"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--support", type=Path, required=True)
    parser.add_argument("--session", type=Path, required=True)
    parser.add_argument("--census", type=int, default=22, help="Seconds after mission entry")
    parser.add_argument("--map", default="chambois",
                        choices=("blkbrn", "chambois", "crssrds", "falaise", "forest", "fuelplnt",
                                 "hostage", "island", "laison", "mace2", "mayenne", "nightd", "saint_lo", "stbert"))
    parser.add_argument("--seconds", type=int, default=70)
    parser.add_argument("--pad", default="5:start 8:a")
    parser.add_argument("--restart-at", type=int, help="Queue the existing native map_restart command")
    parser.add_argument("--continue-from", type=Path, help="Copy a private save and use the Continue menu")
    parser.add_argument("--quit-at", type=int)
    args = parser.parse_args()
    game, exe, support, session = (p.resolve() for p in (args.game, args.exe, args.support, args.session))
    with exe.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != CHECKPOINT_EXE:
            parser.error("Use the preserved Phase 3G executable")
    session.mkdir()
    shutil.copyfile(exe, session / "CoD3.exe")
    for dll in ("avcodec-62.dll", "avutil-60.dll", "swresample-6.dll"):
        shutil.copyfile(support / dll, session / dll)
    config = (support / "CoD3Recomp.ini").read_text(encoding="utf-8-sig")
    for key, value in (("resolution", "1280x720"), ("auto_update", "0")):
        config, count = re.subn(rf"(?m)^{key}[ \t]*=.*$", f"{key} = {value}", config)
        if not count:
            config += f"\n{key} = {value}\n"
    (session / "CoD3Recomp.ini").write_text(config, encoding="utf-8")
    (session / "game.path").write_text(str(game), encoding="utf-8")
    for folder in ("cache", "saves"):
        (session / folder).mkdir()
    if args.continue_from:
        shutil.copytree(args.continue_from.resolve(), session / "saves", dirs_exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("COD3_")}
    env.update(LOCALAPPDATA=str(session / "cache"), COD3_SAVES=str(session / "saves"),
               COD3_MAP=f"{args.map},24", COD3_PAD=args.pad,
               COD3_BACKGROUND="1", COD3_COOP_HIDDEN="1", COD3_NOPAD="1",
               COD3_SKIPFILMS="1", COD3_NOFILMS="1", COD3_RENDER_STATS="1",
               COD3_PROBE40=str(args.census), COD3_COOP_SHOTS="39 48 57 66")
    if args.continue_from:
        env.pop("COD3_MAP")
    if args.map == "chambois":
        env["COD3_CMD"] = "34:god"
    if args.restart_at is not None:
        command = f"{args.restart_at}:map_restart"
        env["COD3_CMD"] = ";".join(filter(None, (env.get("COD3_CMD"), command)))
        env["COD3_COOP_SHOTS"] += f" {args.restart_at + 10} {args.restart_at + 22}"
    if args.quit_at is not None:
        env["COD3_CMD"] = ";".join(filter(None, (env.get("COD3_CMD"), f"{args.quit_at}:quit")))
    try:
        subprocess.run([str(session / "CoD3.exe")], cwd=session, env=env,
                       creationflags=subprocess.DETACHED_PROCESS, timeout=args.seconds, check=True)
    except subprocess.TimeoutExpired:
        # subprocess.run has terminated and reaped this private game process.
        pass


if __name__ == "__main__":
    main()
