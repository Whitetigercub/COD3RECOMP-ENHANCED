"""Launch the private live integration and optionally exercise its existing toggle."""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
case = sys.argv[sys.argv.index("--case") + 1]
assert re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", case)
enabled = "--enable-at" in sys.argv
stock = "--stock-archive" in sys.argv
camera = "--close-camera" in sys.argv
if camera:
    sys.argv.remove("--close-camera")
if stock:
    sys.argv.remove("--stock-archive")
seconds = None
if enabled:
    index = sys.argv.index("--enable-at")
    seconds = int(sys.argv[index + 1])
    assert 0 < seconds < 90
    del sys.argv[index:index + 2]

archive = WORK / ("private-playtest-game/sp/chambois/char.cod" if stock else "phase2f/integrity/phase2f2-committed.cod")
digest = ("857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706" if stock
          else "78ade44f28f4d88216ce1fd1d554947cc46a77dff4c33c071645149a4af1faaa")
sys.argv.insert(1, str(archive))
runner = WORK / "phase2f/integrity_replay.py"
source = runner.read_text().replace('game = here / "integrity" / source.stem',
                                    f'game = work / "phase3a" / "private-game" / {case!r}')
source = source.replace("stage(source)\nrunner", f'assert digest(source) == {digest!r}\nstage(source)\nrunner')
before_launch = (
    '    env["COD3_PHASE3A_DEBUG"] = "1"\n'
    '    from hashlib import sha256\n'
    '    geometry = (WORKSPACE / "phase3e6/private-replay-geometry.bin").read_bytes()\n'
    '    assert sha256(geometry).hexdigest() == "4f1a3d423186e0cd22f43cabc84eadbf6910c50b077de68590466aa61124e9c8"\n'
    '    (folder / "private-replay-geometry.bin").write_bytes(geometry)\n'
    '    control = folder / "phase3a-control.txt"\n'
    '    control.unlink(missing_ok=True)\n'
)
if camera:
    before_launch += '    env["COD3_PHASE3F_CAMERA"] = "1"\n'
if enabled:
    before_launch += f'''    from threading import Timer
    def enable():
        temporary = control.with_suffix(".next")
        temporary.write_text("1 on\\n", encoding="ascii")
        temporary.replace(control)
    timer = Timer({seconds}, enable)
    timer.daemon = True
    timer.start()
'''
source = source.replace("try:\n    exec(compile(code",
                        'code = code.replace("    process = subprocess.Popen(", ' +
                        repr(before_launch) + ' + "    process = subprocess.Popen(", 1)\ntry:\n    exec(compile(code')
exec(compile(source, str(runner), "exec"), {"__file__": str(runner), "__name__": "__main__"})
