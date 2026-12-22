"""Launch isolated Phase 4 QA against the preserved private Laison package."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time

root=Path(__file__).resolve().parent
work=root.parent
regions=("head","left-arm","right-arm","left-leg","right-leg")
parser=argparse.ArgumentParser()
parser.add_argument("case")
parser.add_argument("--mode",choices=("stock","cycle","restart","active-close","single"),default="stock")
parser.add_argument("--region",choices=regions,default="head")
parser.add_argument("--timed",action="store_true")
parser.add_argument("--hold-view",action="store_true",help="Stop scripted player movement at the first fighting position")
parser.add_argument("--seconds",type=int)
args=parser.parse_args()
if not re.fullmatch(r"[a-z0-9][a-z0-9-]*",args.case):
    parser.error("Use a fresh private session name")
game=work/"phase3i3/game"
stock=work/"phase3h/compatibility/bin"
with (game/"sp/laison/chars.cod").open("rb") as f:
    assert hashlib.file_digest(f,"sha256").hexdigest()=="1518b39fc095dba53e52edd8bf15a4e84aa629ea1036a826bc821ebe4dcc94f3"
folder=root/args.case
folder.mkdir()
for name in ("saves","cache","roaming","screenshots"):
    (folder/name).mkdir()
for name in ("avcodec-62.dll","avutil-60.dll","swresample-6.dll"):
    shutil.copy2(stock/name,folder/name)
for name in regions:
    payload=f"phase4-{name}.bin"
    shutil.copy2(root/"payloads"/payload,folder/payload)
shutil.copy2(root/"CoD3.exe",folder/"CoD3.exe")
(folder/"game.path").write_text(str(game))
config=(stock/"CoD3Recomp.ini").read_bytes()
assert b"blood_persistence = 0" in config
(folder/"CoD3Recomp.ini").write_bytes(config.replace(b"blood_persistence = 0",b"blood_persistence = 8") if args.timed else config)

def control(serial,action,handle=""):
    tmp=folder/"phase3a-control.next"
    tmp.write_text(f"{serial} {action} {handle}\n",encoding="ascii")
    tmp.replace(folder/"phase3a-control.txt")

def color_draws():
    p=folder/"phase3f-draw.log"
    if not p.exists():return []
    rows=[]
    for line in p.read_text(errors="replace").splitlines():
        if line.startswith("substituted ") and " pass=4 " in line:
            rows.append(dict(re.findall(r"(\w+)=([^\s]+)",line)))
    return rows

def close_window(pid):
    user=ctypes.WinDLL("user32",use_last_error=True)
    callback_type=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    user.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    user.EnumWindows.argtypes=[callback_type,wintypes.LPARAM]
    posted=[]
    @callback_type
    def visit(hwnd,unused):
        owner=wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
        if owner.value==pid:
            posted.append(bool(user.PostMessageW(hwnd,0x0010,0,0)))
        return True
    user.EnumWindows(visit,0)
    return any(posted)

pad=("5:start 8:a 48:ly+/4 55:ly+/3.6 62:lx-/5 62:ly+28/5 70:lx-/5 70:ly+28/5 "
     "78:lx-/5 78:ly+28/5 84:ly+/0.65 84:lx-55/0.65 86:ly+/3.1 86:lx-/3.1 "
     "92:ly+80/2.5 99:lx-/2.1 104:lx-/2.3 111:lx-/2.3 119:lx-/2.0 126:lx-/1.2 "
     "131:lx-/1.4 139:rx-100/0.32 160:ly+/1.2 160:lx-/1.2 169:lx-/1.7 178:ly+/1.4 178:lx-/1.4")
if args.hold_view:
    pad=" ".join(event for event in pad.split() if float(event.split(":",1)[0])<=119)
if os.environ.get("COD3_PHASE4_PAD"):
    pad=os.environ["COD3_PHASE4_PAD"]
env={k:v for k,v in os.environ.items() if not k.startswith("COD3_")}
env.update(LOCALAPPDATA=str(folder/"cache"),APPDATA=str(folder/"roaming"),COD3_SAVES=str(folder/"saves"),
           COD3_SKIPFILMS="1",COD3_NOFILMS="1",COD3_BACKGROUND="1",COD3_COOP_HIDDEN="1",
           COD3_NOPAD="1",COD3_MAP="laison,24",COD3_PAD=pad,COD3_I3_PROFILE="laison-154",
           COD3_PHASE3A_DEBUG="1",COD3_DRAWTHREAD="0",COD3_BLOOD_DIAG="1",COD3_BLOOD_TRACE="1",
           COD3_COOP_SHOTS="61 108 136 148 161 182 194 215 231 255 271 280",
           COD3_CMD={"restart":"47:god;196:map_restart;243:god",
                     "cycle":"47:god;242:map_restart;275:god"}.get(args.mode,"47:god"))
if args.mode in ("cycle","single"): env["COD3_PHASE3F_CAMERA"]="1"
if args.mode not in ("stock","cycle"):control(1,args.region)
budget=args.seconds or (90 if args.mode=="stock" else 286 if args.mode=="cycle" else 261)
game_process=subprocess.Popen([str(folder/"CoD3.exe")],cwd=folder,env=env,creationflags=subprocess.DETACHED_PROCESS)
print(game_process.pid,flush=True)
start=time.monotonic()
triggers=folder/"actions.txt"

def action_log(msg):
    with triggers.open("a") as out: print(round(time.monotonic()-start,2),msg,file=out)

def cycle():
    # Keep the opening and the first gameplay capture on the default stock setting.
    time.sleep(65)
    if game_process.poll() is not None:return
    control(1,args.region)
    action_log(f"{args.region} after default-off stock capture")
    remaining=("left-arm","right-arm","left-leg","right-leg","head")
    sequence=(args.region,)+tuple(r for r in remaining if r!=args.region)
    serial=1
    pinned=""
    for region in sequence:
        target="" if region=="head" else pinned
        if serial!=1:
            control(serial,region,target)
            action_log(f"{region} {target}")
        until=min(start+budget-8,(start+194) if serial==1 else time.monotonic()+14)
        matched=None
        while game_process.poll() is None and time.monotonic()<until:
            phase_log=folder/"phase3a.log"
            if phase_log.exists() and "SAFETY-STOP" in phase_log.read_text(errors="replace"):
                action_log("safety fallback observed")
                return
            matched=next((d for d in color_draws() if d.get("region")==region and (not target or d.get("h")==target)),None)
            if matched:break
            time.sleep(.25)
        if matched:
            pinned=matched["h"]
            action_log(f'{region} color {pinned} epoch {matched["epoch"]}')
            matched_at=time.time()
            time.sleep(4)
            for directory in (folder,folder/"screenshots"):
                for png in directory.glob(f"phase2f-{pinned}-camera-stage*.png"):
                    if png.stat().st_mtime>=matched_at-1:
                        shutil.copy2(png,folder/"screenshots"/f"review-{region}-{png.name}")
        else:
            action_log(f"{region} no color draw observed")
        serial+=1
    control(serial,"off")
    action_log("off")

if args.mode=="cycle":
    threading.Thread(target=cycle,daemon=True).start()
try:
    while game_process.poll() is None and time.monotonic()-start<budget:
        if args.mode=="active-close" and color_draws():
            action_log("close after substituted color")
            break
        time.sleep(.25)
    if game_process.poll() is None:
        action_log(f"window close posted={close_window(game_process.pid)}")
        game_process.wait(timeout=15)
except subprocess.TimeoutExpired:
    game_process.terminate()
    game_process.wait()
    raise
action_log(f"process exit {game_process.returncode}")
print("process exit",game_process.returncode)
raise SystemExit(game_process.returncode)
