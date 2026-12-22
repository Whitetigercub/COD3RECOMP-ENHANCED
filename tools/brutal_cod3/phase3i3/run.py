"""Stage the private alias package and run one bounded Laison QA route."""
from pathlib import Path
import hashlib
import os
import re
import shutil
import sys
import threading
import time

root=Path(__file__).resolve().parent
work=root.parent
stock=work/"phase3h/compatibility/game"
game=root/"game"
case=sys.argv[1]
if not re.fullmatch(r"[a-z0-9-]+",case):
    raise ValueError("use a fresh session name")
mode=sys.argv[2]
assert mode in ("stock","active","restart","disable")

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

relative=Path("sp/laison/chars.cod")
assert digest(stock/relative)=="c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f"
archive=root/"laison-alias.cod"
assert digest(archive)=="1518b39fc095dba53e52edd8bf15a4e84aa629ea1036a826bc821ebe4dcc94f3"
if not game.exists():
    for src in stock.rglob("*"):
        rel=src.relative_to(stock)
        dest=game/rel
        if src.is_dir():
            dest.mkdir(parents=True,exist_ok=True)
        elif rel==relative:
            shutil.copyfile(archive,dest)
        else:
            os.link(src,dest)  # Immutable game data only.
assert digest(game/relative)==digest(archive)
geom=work/"phase3e6/private-replay-geometry.bin"
assert digest(geom)=="4f1a3d423186e0cd22f43cabc84eadbf6910c50b077de68590466aa61124e9c8"

i2=work/"COD3RECOMP-ENHANCED/tools/brutal_cod3/phase3i2/run.py"
source=i2.read_text()

def edit(old,new):
    global source
    if source.count(old)!=1:
        raise ValueError(f"3I.2 launcher drift: {old}")
    source=source.replace(old,new)

edit('exec(compile(code, str(source), "exec"), globals())', '''edit('root=w/"phase3i2"', 'root=w/"phase3i3"') if False else None
code=code.replace('root=w/"phase3i2"', 'root=w/"phase3i3"')
if mode=="active":
    code=code.replace('shutil.copy2(root/"CoD3.exe",b/"CoD3.exe")',
                      'shutil.copy2(root/"laison-validated/CoD3.exe",b/"CoD3.exe")')
code=code.replace('(b/"game.path").write_text(str(p/"game"))','(b/"game.path").write_text(str(game))')
code=code.replace('g=subprocess.Popen', "setup(b,env)\\ng=subprocess.Popen")
code=code.replace('deadline=time.monotonic()+261', 'deadline=time.monotonic()+duration')
code=code.replace('while g.poll() is None and time.monotonic()<deadline:', 'while g.poll() is None and time.monotonic()<deadline and not close_active(b):')
exec(compile(code, str(source), "exec"), globals())'''.replace("""edit('root=w/"phase3i2"', 'root=w/"phase3i3"') if False else None
""",""))
def body_color_draw(folder):
    log=folder/"phase3f-draw.log"
    return log.is_file() and any(
        line.startswith("substituted ") and " pass=4 " in line and " part=1 " in line
        for line in log.read_text(errors="replace").splitlines())

def close_active(folder):
    return mode=="active" and body_color_draw(folder)

def setup(b,env):
    shutil.copyfile(geom,b/geom.name)
    env.update(COD3_I3_PROFILE="laison-154",COD3_PHASE3A_DEBUG="1",
               COD3_COOP_SHOTS="61 108 136 148 161 182 194 215 231 255")
    env["COD3_CMD"]="47:god;196:map_restart;243:god" if mode=="restart" else "47:god"
    if mode!="stock":
        (b/"phase3a-control.txt").write_text("1 on\n",encoding="ascii")
    if mode=="disable":
        env["COD3_PHASE3F_CAMERA"]="1"
        env["COD3_COOP_SHOTS"]+=" 171 176 179 185 188 191 198 201 204 208 211"
        def monitor():
            for _ in range(960):
                if body_color_draw(b):
                    time.sleep(5)
                    tmp=b/"phase3a-next.txt"
                    tmp.write_text("2 off\n",encoding="ascii")
                    tmp.replace(b/"phase3a-control.txt")
                    return
                time.sleep(.25)
        threading.Thread(target=monitor,daemon=True).start()

duration=85 if mode=="stock" else 261 if mode=="restart" else 222
sys.argv=[str(i2),str(work),case,*sys.argv[3:]]
exec(compile(source,str(i2),"exec"),globals())
