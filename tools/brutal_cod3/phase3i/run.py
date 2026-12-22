"""Run one private diagnostic session. Never change the game installation."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess

parser=argparse.ArgumentParser()
parser.add_argument("work",type=Path)
parser.add_argument("case")
parser.add_argument("--timed",action="store_true")
args=parser.parse_args()
if not re.fullmatch(r"[a-z0-9-]+",args.case):
    parser.error("Use a new session name")
w=args.work.resolve()
root=w/"phase3i"
p=w/"phase3h/compatibility"
if hashlib.sha256((p/"game/sp/laison/chars.cod").read_bytes()).hexdigest()!="c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f":
    raise ValueError("unexpected character archive")
b=root/args.case
b.mkdir()
for name in ("saves","cache","roaming","screenshots"):
    (b/name).mkdir()
for name in ("avcodec-62.dll","avutil-60.dll","swresample-6.dll"):
    shutil.copy2(p/"bin"/name,b/name)
shutil.copy2(root/"CoD3.exe",b/"CoD3.exe")
(b/"game.path").write_text(str(p/"game"))
config=(p/"bin/CoD3Recomp.ini").read_bytes()
assert b"blood_persistence = 0" in config
if args.timed:
    config=config.replace(b"blood_persistence = 0",b"blood_persistence = 8")
(b/"CoD3Recomp.ini").write_bytes(config)
pad=("5:start 8:a 48:ly+/4 55:ly+/3.6 62:lx-/5 62:ly+28/5 70:lx-/5 70:ly+28/5 "
     "78:lx-/5 78:ly+28/5 84:ly+/0.65 84:lx-55/0.65 86:ly+/3.1 86:lx-/3.1 "
     "92:ly+80/2.5 99:lx-/2.1 104:lx-/2.3 111:lx-/2.3 119:lx-/2.0 126:lx-/1.2 "
     "131:lx-/1.4 139:rx-100/0.32 160:ly+/1.2 160:lx-/1.2 169:lx-/1.7 178:ly+/1.4 178:lx-/1.4")
env={k:v for k,v in os.environ.items() if not k.startswith("COD3_")}
env.update(LOCALAPPDATA=str(b/"cache"),APPDATA=str(b/"roaming"),COD3_SAVES=str(b/"saves"),
           COD3_SKIPFILMS="1",COD3_NOFILMS="1",COD3_BACKGROUND="1",COD3_COOP_HIDDEN="1",
           COD3_NOPAD="1",COD3_MAP="laison,24",COD3_PAD=pad,COD3_I1_STOCK="laison",
           COD3_DRAWTHREAD="0",COD3_BLOOD_DIAG="1",COD3_BLOOD_TRACE="1",
           COD3_COOP_SHOTS="61 108 136 148 161 182 231 255",
           COD3_CMD="47:god;196:map_restart;243:god;261:quit")
g=subprocess.Popen([str(b/"CoD3.exe")],cwd=b,env=env,creationflags=subprocess.DETACHED_PROCESS)
print(g.pid,flush=True)
try:
    g.wait(timeout=280)
except subprocess.TimeoutExpired:
    g.terminate()
    g.wait()
    raise
print("process exit",g.returncode)
