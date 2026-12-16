import argparse
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
w=Path(__file__).resolve().parents[4]
p=argparse.ArgumentParser()
p.add_argument('case')
p.add_argument('--map')
p.add_argument('--seed',type=Path)
p.add_argument('--pad',default='5:start 8:a')
p.add_argument('--shots',default='45 55 65 75')
p.add_argument('--commands',default='')
p.add_argument('--seconds',type=int,default=125)
p.add_argument('--redirect',action='store_true')
p.add_argument('--visible',action='store_true')
a=p.parse_args()
if Path(a.case).name != a.case or a.case in ('.', '..'):
 p.error('Use a single fresh session name')
r=w/'phase3g6'/a.case
r.mkdir()
support=w/'test-lab/verify-sp22'
for n in ('CoD3.exe','avcodec-62.dll','avutil-60.dll','swresample-6.dll','CoD3Recomp.ini'):
 shutil.copy2(support/n,r/n)
(r/'game.path').write_text(str(w/'test-lab/private-stock-capture'))
s=r/('redirected-saves' if a.redirect else 'saves')
s.mkdir()
if a.seed:
 shutil.copytree(a.seed,r/'seed-backup')
 shutil.copytree(r/'seed-backup',s,dirs_exist_ok=True)
e={k:v for k,v in os.environ.items() if not k.startswith('COD3_')}
e.update(LOCALAPPDATA=str(r/'cache'), COD3_PAD=a.pad, COD3_COOP_SHOTS=a.shots, COD3_CMD=a.commands,
 COD3_SKIPFILMS='1',COD3_NOFILMS='1',COD3_PROBE40='22',COD3_NOPAD='1')
if not a.visible:e.update(COD3_BACKGROUND='1',COD3_COOP_HIDDEN='1')
if a.redirect:e['COD3_SAVES']=str(s)
if a.map:e['COD3_MAP']=f'{a.map},24'
def snapshot():
 d={}
 for f in s.rglob('*'):
  if f.is_file():
   try:
    st=f.stat()
    d[str(f.relative_to(s))]=[st.st_size,st.st_mtime_ns,hashlib.sha256(f.read_bytes()).hexdigest()]
   except OSError:pass
 return d
probe=s/'qa-write-probe.tmp'
with probe.open('xb') as f:f.write(b'private save directory write test')
probe.unlink()
with (r/'filesystem.jsonl').open('w',encoding='utf-8') as log:
 def report(t,kind,files):
  log.write(json.dumps(dict(seconds=round(t,2),event=kind,files=files))+'\n');log.flush()
 last=snapshot();report(0,'before',last)
 start=time.monotonic()
 with subprocess.Popen([str(r/'CoD3.exe')],cwd=r,env=e,creationflags=subprocess.DETACHED_PROCESS) as g:
  while g.poll() is None and (dt:=time.monotonic()-start)<a.seconds:
   now=snapshot()
   if now!=last:report(dt,'change',now);last=now
   time.sleep(.25)
  if g.poll() is None:g.terminate();g.wait()
  report(time.monotonic()-start,f'exit_{g.returncode}',snapshot())
