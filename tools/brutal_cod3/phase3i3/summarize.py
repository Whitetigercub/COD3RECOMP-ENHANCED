"""Summarize private Phase 3I.3 evidence. Absence of data stays unverified."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

def read(path):
    if path.exists():
        return path.read_text(errors="replace").splitlines()
    return []

for arg in sys.argv[1:]:
    p=Path(arg)
    draw=read(p/"phase3f-draw.log")
    native=read(p/"stock-corpse-pose.log")
    phase=read(p/"phase3a.log")
    log=read(p/"CoD3.log")
    count=Counter()
    for line in log:
        if 'video: "map_restart"' in line:
            count["restart"]+=1
        if "unhandled:" in line or "Host fault:" in line:
            count["fault"]+=1
        if "phase3i2: renderer exit drain returned" in line:
            count["exit_drain_returned"]+=1
        if line.startswith("BDIAG create decal="):
            lifetime=re.search(r"expires=(\S+)",line)
            if lifetime:
                count[f"decal_expires_{lifetime[1]}_after_restart_{bool(count['restart'])}"]+=1
        if line.startswith("BDIAG destroy decal=") and "reason=lifetime" in line:
            count["decal_lifetime_expired"]+=1
    registry=sorted(set((v[1],v[2]) for line in native if (v:=re.search(r"part=(\d+) lod=(\d+) valid=1 ",line)) and line.startswith("I3-REG")))
    draws=Counter()
    retirement=[]
    for line in draw:
        row=dict(re.findall(r"(\w+)=(\w+)",line))
        if line.startswith("substituted ") and row.get("pass")=="4":
            draws[" ".join(row[k] for k in ("h","epoch","lod","part"))]+=1
        elif line.startswith("gpu-"):
            retirement.append(line)
    print(json.dumps(dict(case=p.name,events=count,verified_alias_pairs=registry,
                         selection_events=[l for l in phase if any(k in l for k in (" CONTROL "," REPLACED "," RETIRED "," TREE-FREE "," SAFETY-STOP "," LEVEL-EXIT "))],
                         color_by_handle_epoch_lod_part=draws,retirement=retirement,
                         screenshots=[s.name for s in sorted((p/"screenshots").glob("*.png"))]),indent=2))
