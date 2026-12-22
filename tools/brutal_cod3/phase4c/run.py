"""Run a bounded private Laison campaign replay using the Phase 4B launcher."""
import os
from pathlib import Path

here = Path(__file__).resolve().parent
phase4b = here.parent / "phase4b"
source = (phase4b / "run.py").read_text()

edits = (
    ('root=Path(__file__).resolve().parent', f'root=Path({str(here)!r})'),
    ('("stock","cycle","restart","active-close","single")',
     '("stock","cycle","restart","active-close","single","gameplay","manual")'),
    ('root/"payloads"/payload', f'Path({str(phase4b)!r})/"payloads"/payload'),
    ('if args.mode in ("cycle","single"):',
     'if args.mode in ("cycle","single","gameplay"):'),
    ('if args.mode not in ("stock","cycle"):', 'if args.mode not in ("stock","cycle","gameplay","manual"):'),
    ('"cycle":"47:god;242:map_restart;275:god"',
     '"cycle":"47:god;242:map_restart;275:god",\n'
     '                     "gameplay":"47:god;182:map_restart;211:god"'),
    ('budget=args.seconds', 'if args.mode == "gameplay" and os.environ.get("COD3_PHASE4C_PROBE"):\n'
     '    env["COD3_PROBE40"] = os.environ["COD3_PHASE4C_PROBE"]\n'
     'budget=args.seconds'),
    ('game_process=subprocess.Popen', '''if args.mode == "manual":
    for key in ("COD3_COOP_SHOTS", "COD3_CMD", "COD3_PAD", "COD3_NOPAD", "COD3_BACKGROUND"):
        env.pop(key, None)
    if args.seconds is None:
        budget = float("inf")
game_process=subprocess.Popen'''),
    ('if args.mode=="cycle":\n    threading.Thread(target=cycle,daemon=True).start()',
     '''def play():
    for when, serial, action in ((65, 1, "gameplay"), (175, 2, "off"), (205, 3, "gameplay")):
        time.sleep(max(0, start + when - time.monotonic()))
        if game_process.poll() is not None:
            return
        control(serial, action)
        action_log(action)

if args.mode == "gameplay":
    threading.Thread(target=play, daemon=True).start()
elif args.mode == "cycle":
    threading.Thread(target=cycle, daemon=True).start()'''),
)

for old, new in edits:
    if source.count(old) != 1:
        raise ValueError(f"Phase 4B launcher changed at {old!r}")
    source = source.replace(old, new)

if "COD3_PHASE4_PAD" not in os.environ:
    os.environ["COD3_PHASE4_PAD"] = (
        "5:start 8:a 48:ly+/4 55:ly+/3.6 62:lx-/5 62:ly+28/5 "
        "70:lx-/5 70:ly+28/5 78:lx-/5 78:ly+28/5 "
        "84:ly+/0.65 84:lx-55/0.65 86:ly+/3.1 86:lx-/3.1 "
        "92:ly+80/2.5 94:rs 100:rs 107:rs 115:rs 126:rt/2"
    )

exec(compile(source, str(phase4b / "run.py"), "exec"), {"__name__": "__main__"})
