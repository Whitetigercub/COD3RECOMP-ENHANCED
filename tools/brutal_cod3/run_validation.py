"""Run the existing private Chambois harness with a pinned stock or alias archive."""

from pathlib import Path
import re
import sys

here = Path(__file__).resolve().parent
work = here.parent
phase2 = work / "phase2f"
stock = "--stock-archive" in sys.argv
if stock:
    sys.argv.remove("--stock-archive")
archive = (work / "private-playtest-game/sp/chambois/char.cod" if stock
           else phase2 / "integrity/phase2f2-committed.cod")
expected = ("857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706" if stock
            else "78ade44f28f4d88216ce1fd1d554947cc46a77dff4c33c071645149a4af1faaa")
case = sys.argv[sys.argv.index("--case") + 1]
if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", case):
    raise SystemExit("Use a single private case name containing letters, digits, hyphens or underscores")
sys.argv.insert(1, str(archive))
runner = phase2 / "integrity_replay.py"
code = runner.read_text().replace('game = here / "integrity" / source.stem',
                                 f'game = work / "phase3a" / "private-game" / {case!r}')
code = code.replace('env["COD3_PHASE2F_REGISTER"] = "1"', 'env["COD3_PHASE3A_DEBUG"] = "1"')
code = code.replace("stage(source)\nrunner", f'''if digest(source) != {expected!r}:
    raise ValueError("unexpected Chambois archive contents")
stage(source)
runner''')
exec(compile(code, str(runner), "exec"), {"__file__": str(runner), "__name__": "__main__"})
