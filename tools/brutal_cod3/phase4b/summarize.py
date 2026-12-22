from collections import Counter
import json
from pathlib import Path
import re
import sys

def lines(p):
    return p.read_text(errors="replace").splitlines() if p.exists() else []

for arg in sys.argv[1:]:
    root=Path(arg)
    draw=lines(root/"phase3f-draw.log")
    native=lines(root/"stock-corpse-pose.log")
    phase=lines(root/"phase3a.log")
    actions=lines(root/"actions.txt")
    counts=Counter()
    for line in lines(root/"CoD3.log"):
        if 'video: "map_restart"' in line:
            counts["restart"]+=1
        if "unhandled:" in line or "Host fault:" in line:
            counts["fault"]+=1
        if line.startswith("BDIAG create decal="):
            lifetime=re.search(r"expires=(\S+)",line)
            if lifetime:
                counts[f"decal_expires_{lifetime[1]}_after_restart_{bool(counts['restart'])}"]+=1
        if line.startswith("BDIAG destroy decal=") and "reason=lifetime" in line:
            counts["decal_lifetime_expired"]+=1
    print(json.dumps(dict(case=root.name,counts=counts,actions=actions,
        phase_events=[v for v in phase if any(k in v for k in ("REPLACED","REGION","RETIR","TREE-FREE","SAFETY-STOP","CONTROL experimental="))],
        color_draws=[v for v in draw if " pass=4 " in v],
        other=[v for v in draw if not (" pass=4 " in v or v.startswith(("substituted ","suppressed ")))],
        pose=[v for v in native if "PHASE3A-EVALUATED" in v],
        images=[p.name for p in root.rglob("*.png") if p.name.startswith(("review-","phase4-","phase2f-"))]),indent=2))
