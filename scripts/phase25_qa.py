"""Phase 2.5/2.6 runtime QA runner (real game process; no mocked evidence).

    python scripts/phase25_qa.py active chambois 150 --clean-exit [--shot-at 100]
    python scripts/phase25_qa.py capture chambois 300 --retries 2 --clean-exit
    python scripts/phase25_qa.py drain chambois 300

Modes: active (scripted timed run) | fallback (helper parked, restored after)
       capture (event-driven two-corpse screenshot capture)
       drain (WM_CLOSE immediately on first TREE-FREE, to exercise exit drain)
Extra scenario hooks pass through the environment unchanged, e.g.
COD3_PAD / COD3_CMD / COD3_WIN as documented in kernel_video.cpp / input.cpp.
Dismemberment must be enabled in the exe directory's CoD3Recomp.ini for
capture/drain modes to exercise the corpse pipeline.

Evidence per run lands in build/phase25-qa/ with a <runid>-manifest.json.
Stock archives are never written; saves are isolated per run under COD3_SAVES.
--clean-exit posts WM_CLOSE (window.cpp: DrainCorpseGeometryForExit -> ExitProcess(0))
instead of terminating the process, so GPU drain behavior is observable.
"""
import ctypes
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import time
import zlib

REPO = pathlib.Path(__file__).resolve().parent.parent
OUT = REPO / "build" / "phase25-qa"
BAD_EVENTS = ("SAFETY-STOP", "CORPSE-FAILED", "GLOBAL-FAILURE", "gpu-drain-timeout")
EVENTS = ("GAMEPLAY-DEATH", "REPLACED", "RETIRED", "TREE-FREE", "CLEAR",
          "CORPSE-CLEANUP", "geometry-cache-loaded", "geometry-cache-full",
          "gpu-retirement-pending", "gpu-release", "substituted", "suppressed",
          "CORPSE-RENDER-VALIDATED", "CORPSE-DRAW-SUBMITTED", "CORPSE-RENDER-FALLBACK",
          "stale-capture-stock", "blocked-capture-stock")
REPLACED_RE = re.compile(r"REPLACED h=([0-9A-Fa-f]+).*coexisting=(\d+).*epoch=(\d+)")
FREED_RE = re.compile(r"(?:TREE-FREE|RETIRED) h=([0-9A-Fa-f]+)")


def find_window(pid=None):
    user32 = ctypes.windll.user32
    found = []

    def callback(hwnd, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, title, 256)
        if title.value.startswith("Call of Duty 3 - recompiled"):
            if pid is None:
                found.append(hwnd)
            else:
                owner = ctypes.c_ulong()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
                if owner.value == pid:
                    found.append(hwnd)
        return True

    user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(callback), 0)
    return found[0] if found else 0


def post_close(hwnd):
    ctypes.windll.user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE


def post_f12(hwnd):
    user32 = ctypes.windll.user32
    user32.PostMessageW(hwnd, 0x100, 0x7B, (0x58 << 16) | 1)   # WM_KEYDOWN VK_F12
    user32.PostMessageW(hwnd, 0x101, 0x7B, (0x58 << 16) | 0xC0000001)


def post_key(hwnd, vk, scan, down):
    user32 = ctypes.windll.user32
    if down:
        user32.PostMessageW(hwnd, 0x100, vk, (scan << 16) | 1)
    else:
        user32.PostMessageW(hwnd, 0x101, vk, (scan << 16) | 0xC0000001)


def decode_png_rgb(path):
    """Minimal 8-bit non-interlaced PNG decoder (color types 2/6). Returns rows of (r,g,b) or None."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos = 8
    idat = b""
    width = height = bpp = None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, ctype = struct.unpack(">IIBB", chunk[:10])
            if depth != 8 or ctype not in (2, 6):
                return None
            bpp = 3 if ctype == 2 else 4
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
        pos += 12 + length
    if width is None:
        return None
    raw = zlib.decompress(idat)
    stride = width * bpp
    rows = []
    prev = bytearray(stride)
    offset = 0
    for _ in range(height):
        filt = raw[offset]
        offset += 1
        line = bytearray(raw[offset:offset + stride])
        offset += stride
        if filt == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) // 2)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        rows.append(bytes(line))
        prev = line
    return width, height, bpp, rows


def frame_diff(a, b):
    """Fraction of pixels changed >16 per channel (conservative, whole-frame only)."""
    if not a or not b or a[0] != b[0] or a[1] != b[1] or a[2] != b[2]:
        return None
    _, height, bpp, rows_a = a
    _, _, _, rows_b = b
    changed = 0
    total = 0
    for ya, yb in zip(rows_a, rows_b):
        for x in range(0, len(ya), bpp):
            total += 1
            if abs(ya[x] - yb[x]) > 16 or abs(ya[x + 1] - yb[x + 1]) > 16 or abs(ya[x + 2] - yb[x + 2]) > 16:
                changed += 1
    return round(changed / total, 4) if total else None


def summarize(tag, paths):
    counts = {}
    for path in paths:
        if not path.exists():
            continue
        text = path.read_text(errors="replace")
        for event in EVENTS:
            counts[event] = counts.get(event, 0) + text.count(event)
    bad = []
    for path in paths:
        if path.exists():
            for line in path.read_text(errors="replace").splitlines():
                if any(event in line for event in BAD_EVENTS):
                    bad.append(line.strip())
    found = {k: v for k, v in counts.items() if v}
    print(f"{tag} events={found} badEvents={len(bad)}", flush=True)
    for line in bad[:5]:
        print(f"{tag} BAD {line}", flush=True)
    return found, bad


def read_new_lines(path, state):
    """state = [offset, leftover]. Returns completed new lines."""
    if not path.exists():
        return []
    with open(path, "rb") as handle:
        handle.seek(state[0])
        chunk = handle.read().decode(errors="replace")
        state[0] = handle.tell()
    text = state[1] + chunk
    lines = text.splitlines()
    state[1] = lines.pop() if lines and not text.endswith("\n") else ""
    return lines


def run_map(exe, mode, game_map, seconds, clean_exit, shot_at=0,
            capture=False, capture_count=3, capture_interval=3.0,
            retries=0, drain_test=False, run_id="", approach=False):
    work = OUT / f"work-{mode}-{game_map}"
    work.mkdir(parents=True, exist_ok=True)
    shots_dir = exe.parent / "screenshots"
    shots_dir.mkdir(parents=True, exist_ok=True)
    known_shots = {p.name for p in shots_dir.glob("*.png")}
    for stale in ("brutal-cod3.log", "phase3f-draw.log"):
        p = work / stale
        if p.exists():
            p.unlink()
    env = dict(os.environ)
    env["COD3_MAP"] = game_map
    env["COD3_LOG"] = str(OUT / f"{mode}-{game_map}.log")
    env["COD3_SAVES"] = str(OUT / f"saves-{mode}-{game_map}")
    (OUT / f"saves-{mode}-{game_map}").mkdir(parents=True, exist_ok=True)
    stdout_path = OUT / f"{mode}-{game_map}.stdout.txt"
    t0 = time.time()
    shot_done = False
    closing = False
    selected = {}          # handle -> epoch (from REPLACED/TREE-FREE lines)
    captures = []          # manifest entries
    capture_budget = capture_count
    next_shot_at = 0.0
    drain_posted = False
    approach_started = False
    approach_until = 0.0
    approach_hwnd = 0
    brutal_state = [0, ""]
    with open(stdout_path, "wb") as out:
        proc = subprocess.Popen([str(exe)], cwd=str(work), env=env,
                                stdout=out, stderr=subprocess.STDOUT)
        exited = False
        while time.time() - t0 < seconds:
            if proc.poll() is not None:
                exited = True
                break
            now = time.time() - t0
            if shot_at and not shot_done and now >= shot_at:
                hwnd = find_window(proc.pid)
                if hwnd:
                    post_f12(hwnd)
                    print(f"{mode} {game_map} screenshot requested", flush=True)
                shot_done = True
            if capture or drain_test:
                for line in read_new_lines(work / "brutal-cod3.log", brutal_state):
                    replaced = REPLACED_RE.search(line)
                    freed = FREED_RE.search(line)
                    if replaced:
                        handle = replaced.group(1).upper()
                        epoch = int(replaced.group(3))
                        first = handle not in selected
                        selected[handle] = epoch
                        print(f"{mode} {game_map} REPLACED h={handle} epoch={epoch} "
                              f"selected={sorted(selected.items())}", flush=True)
                        if capture and first and len(selected) == 1 and capture_budget > 0:
                            next_shot_at = now  # baseline frame at first selection
                    if freed and not replaced:
                        handle = freed.group(1).upper()
                        was_selected = handle in selected
                        selected.pop(handle, None)
                        print(f"{mode} {game_map} FREED h={handle} selected={sorted(selected.items())}", flush=True)
                        if drain_test and was_selected and not drain_posted:
                            hwnd = find_window(proc.pid)
                            if hwnd:
                                post_close(hwnd)
                                drain_posted = True
                                print(f"{game_map} drain-test WM_CLOSE on first TREE-FREE", flush=True)
                        elif capture and was_selected and selected and capture_budget > 0:
                            next_shot_at = now  # survivor frame
                if approach and len(selected) >= 2 and not approach_started:
                    approach_hwnd = find_window(proc.pid)
                    if approach_hwnd:
                        post_key(approach_hwnd, 0x57, 0x11, True)  # hold W: walk toward the fight
                        approach_until = now + 5.0
                        approach_started = True
                        print(f"{mode} {game_map} approach: W held toward corpses", flush=True)
                if approach_started and approach_hwnd and now >= approach_until:
                    post_key(approach_hwnd, 0x57, 0x11, False)
                    approach_hwnd = 0
                    print(f"{mode} {game_map} approach: W released", flush=True)
                if capture and len(selected) >= 2 and capture_budget > 0 and now >= next_shot_at:
                    next_shot_at = now
                if capture and capture_budget > 0 and now >= next_shot_at and (selected or drain_test is False) and now > 0:
                    if selected:
                        hwnd = find_window(proc.pid)
                        if hwnd:
                            post_f12(hwnd)
                            before = known_shots.copy()
                            deadline = time.time() + 5
                            got = None
                            while time.time() < deadline:
                                fresh = {p.name for p in shots_dir.glob("*.png")} - before
                                if fresh:
                                    got = sorted(fresh)[0]
                                    break
                                time.sleep(0.2)
                            entry = {"index": len(captures) + 1, "wall_s": round(now, 1),
                                     "selected": dict(selected), "file": got}
                            if got:
                                dest = OUT / "captures" / f"{run_id}-{len(captures)+1:02d}.png"
                                dest.parent.mkdir(parents=True, exist_ok=True)
                                src = shots_dir / got
                                # The game may still be writing the PNG: wait for
                                # a stable size, then copy (never move) it.
                                last_size = -1
                                stable_deadline = time.time() + 5
                                while time.time() < stable_deadline:
                                    try:
                                        size = src.stat().st_size
                                    except OSError:
                                        size = -1
                                    if size > 0 and size == last_size:
                                        break
                                    last_size = size
                                    time.sleep(0.3)
                                copied = False
                                for _ in range(10):
                                    try:
                                        shutil.copy2(src, dest)
                                        copied = True
                                        break
                                    except (PermissionError, OSError):
                                        time.sleep(0.5)
                                entry["file"] = str(dest.relative_to(OUT)) if copied else got
                                entry["copied"] = copied
                                known_shots.add(got)
                            captures.append(entry)
                            capture_budget -= 1
                            next_shot_at = now + capture_interval
                            print(f"{mode} {game_map} captured {entry}", flush=True)
            if drain_test and drain_posted:
                try:
                    proc.wait(timeout=20)
                    exited = True
                except subprocess.TimeoutExpired:
                    pass
                break
            time.sleep(0.05 if (capture or drain_test) else 1)
        if not exited and clean_exit and not drain_posted:
            hwnd = find_window(proc.pid)
            if hwnd:
                post_close(hwnd)
                print(f"{mode} {game_map} WM_CLOSE posted", flush=True)
            else:
                print(f"{mode} {game_map} WARNING window not found for WM_CLOSE", flush=True)
            try:
                proc.wait(timeout=20)
                exited = True
            except subprocess.TimeoutExpired:
                pass
        if not exited:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
    code = proc.returncode
    events, bad = summarize(f"{mode}-{game_map}", [stdout_path, work / "brutal-cod3.log",
                                                   work / "phase3f-draw.log"])
    diffs = []
    decoded = [decode_png_rgb(OUT / c["file"]) if c.get("file") and (OUT / c["file"]).exists() else None
               for c in captures]
    for i in range(1, len(decoded)):
        diffs.append({"from": i, "to": i + 1, "changedFraction": frame_diff(decoded[i - 1], decoded[i])})
    manifest = {
        "run_id": run_id, "mode": mode, "map": game_map, "exited": exited,
        "exit_code": code, "elapsed_s": round(time.time() - t0, 1),
        "clean_exit": clean_exit, "drain_test": drain_test, "drain_posted": drain_posted,
        "captures": captures, "frame_diffs": diffs, "events": events, "bad_events": bad,
        "selected_at_end": dict(selected),
        "two_corpse_seen": any(len(c["selected"]) >= 2 for c in captures),
    }
    if run_id:
        (OUT / f"{run_id}-manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"{mode} {game_map} exited={exited} code={code} elapsed={manifest['elapsed_s']}s "
          f"twoCorpse={manifest['two_corpse_seen']} captures={len(captures)} diffs={diffs}", flush=True)
    return manifest


def main():
    args = sys.argv[1:]
    clean_exit = "--clean-exit" in args
    capture = False
    drain_test = False
    approach = "--approach" in args
    retries = 0
    capture_count = 3
    capture_interval = 3.0
    shot_at = None
    exe = REPO / "build" / "CoD3Host" / "CoD3.exe"
    game = None
    positional = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--clean-exit" or arg == "--approach":
            pass
        elif arg == "--retry" or arg == "--retries":
            i += 1
            retries = int(args[i])
        elif arg == "--capture-count":
            i += 1
            capture_count = int(args[i])
        elif arg == "--capture-interval":
            i += 1
            capture_interval = float(args[i])
        elif arg == "--shot-at":
            i += 1
            shot_at = float(args[i])
        elif arg == "--exe":
            i += 1
            exe = pathlib.Path(args[i])
        elif arg == "--game":
            i += 1
            game = pathlib.Path(args[i])
        else:
            positional.append(arg)
        i += 1
    mode, maps = positional[0], positional[1].split(",")
    seconds = int(positional[2]) if len(positional) > 2 else 150
    if mode == "capture":
        capture = True
        clean_exit = True
    if mode == "drain":
        drain_test = True
    OUT.mkdir(parents=True, exist_ok=True)
    exe_dir = exe.parent
    if game is not None:
        (exe_dir / "game.path").write_text(str(game) + "\n")
    helper = exe_dir / "brutal-assets" / "prepare-brutal-assets.exe"
    parked = exe_dir / "brutal-assets" / "prepare-brutal-assets.exe.parked25"
    parked_now = False
    if mode == "fallback" and helper.exists() and not parked.exists():
        helper.rename(parked)
        parked_now = True
        print("helper parked for fallback", flush=True)
    try:
        for game_map in maps:
            run_id = f"{mode}-{game_map}-{time.strftime('%Y%m%d-%H%M%S')}"
            manifest = None
            for attempt in range(retries + 1):
                attempt_id = run_id if attempt == 0 else f"{run_id}-r{attempt}"
                manifest = run_map(exe, mode, game_map, seconds, clean_exit,
                                   shot_at=shot_at, capture=capture,
                                   capture_count=capture_count,
                                   capture_interval=capture_interval,
                                   retries=retries, drain_test=drain_test,
                                   run_id=attempt_id, approach=approach)
                if capture and manifest["two_corpse_seen"]:
                    break
                if drain_test and manifest["drain_posted"]:
                    break
                if attempt < retries:
                    print(f"{mode} {game_map} attempt {attempt + 1} NOT VERIFIED, retrying", flush=True)
            if capture and not manifest["two_corpse_seen"]:
                print(f"{mode} {game_map} RESULT NOT VERIFIED (no two-corpse window)", flush=True)
    finally:
        if parked_now and parked.exists():
            parked.rename(helper)
            print("helper restored", flush=True)
    print("DONE")


if __name__ == "__main__":
    main()
