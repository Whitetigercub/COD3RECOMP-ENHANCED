"""Summarize live Phase 3F render, animation, cleanup, and blood traces."""
from collections import Counter
from pathlib import Path
import json
import re
import sys

case = Path(sys.argv[1])


def lines(name):
    with (case / name).open(encoding="utf-8", errors="replace") as stream:
        yield from stream


phase = [line.strip() for line in lines("phase3a.log")]
active = []
handles = set()
for line in phase:
    if " REPLACED h=" in line:
        tick, handle = re.match(r"([0-9]+) REPLACED h=([0-9A-F]+)", line).groups()
        active.append((int(tick), handle))
        handles.add(handle)

draws = [line.strip() for line in lines("phase3f-draw.log")] if (case / "phase3f-draw.log").is_file() else []
scope = Counter()
controls = Counter()
for line in lines("stock-corpse-pose.log"):
    match = re.match(r"([0-9]+) C-SCOPE h=([0-9A-F]+) .*stable=([0-9]+) diff=([0-9]+)", line)
    if match:
        tick, handle, stable, delta = match.groups()
        if any(handle == selected and int(tick) >= start for start, selected in active):
            scope[handle, int(stable), int(delta)] += 1
    elif " D-CHOICE " in line and "mode=4" in line:
        tick, handle = re.match(r"([0-9]+) D-CHOICE h=([0-9A-F]+)", line).groups()
        native = re.search(r"input=(\w+).* actual=(\w+)", line)
        if native and handle not in handles and native[1] == native[2] and any(int(tick) >= start for start, _ in active):
            controls[handle] += 1

blood = [Counter()]
for line in lines("CoD3.log"):
    if 'video: "map_restart" put on the title' in line:
        blood.append(Counter())
    if line.startswith("BDIAG player_impact "):
        blood[-1]["impacts"] += 1
    if line.startswith("BDIAG create decal="):
        blood[-1]["decals"] += 1
    if line.startswith("BDIAG destroy decal=") and "reason=lifetime" in line:
        blood[-1]["lifetime_expiry"] += 1

print(json.dumps(dict(
    selected=active,
    safety_and_cleanup=[line for line in phase if any(token in line for token in ("SAFETY-STOP", "TREE-FREE", "RETIRED", "LEVEL-EXIT"))],
    draws=draws,
    corpse_scope=[[*key, count] for key, count in sorted(scope.items())],
    other_stock_handles=len(controls),
    other_stock_draws=sum(controls.values()),
    blood_by_restart=blood,
), indent=2))
