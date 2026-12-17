"""Summarize private I.1 logs without treating absent draws as evidence."""
import collections
import json
from pathlib import Path
import re
import sys

def lines(path):
    if path.exists():
        with path.open(errors="replace") as stream:
            yield from stream

expected={(2,1,10104): (6,7), (2,2,9258):(5,6), (2,2,354):(5,6),
          (2,2,360):(4,5), (3,1,2634):(3,4), (3,2,1998):(3,4),
          (4,1,918):(3,4), (4,2,1026):(3,4)}
def summarize(folder):
    result=collections.Counter()
    interval="initial"
    for line in lines(folder/"CoD3.log"):
        if 'video: "map_restart"' in line:
            result["restart_requested"]+=1
            interval="after_request"
        if "Host fault:" in line or "unhandled:" in line:
            result["fault_lines"]+=1
        if "Quit in Com_Quit_f" in line:
            result["quit_requested"]+=1
        if line.startswith("BDIAG create decal="):
            match=re.search(r"expires=(\S+)",line)
            if match:
                result[interval+"_expires_"+match[1]]+=1
        if "reason=lifetime" in line and line.startswith("BDIAG destroy decal="):
            result[interval+"_expired"]+=1
        for key in ("player_impact","render_link"):
            if line.startswith("BDIAG "+key+" "):
                result[interval+"_"+key]+=1
    packets=collections.Counter()
    for line in lines(folder/"stock-corpse-pose.log"):
        if " I1 h=" not in line:
            continue
        row=dict(re.findall(r"(\w+)=(\w+)",line))
        if row.get("diff")=="0" and row.get("pass")=="4" and row.get("h")==row.get("owner"):
            packets[(line.split()[0],row["h"],row["lod"],row["part"],row["n"])]+=1
    result["color_packet_keys"]=len(packets)
    counts=collections.Counter()
    profiles=collections.Counter()
    ages=collections.Counter()
    for line in lines(folder/"stock-corpse-pose.log"):
        if ' pass=4 age=' in line:
            ages[line.split(' age=')[1].split()[0]]+=1
    for line in lines(folder/"i1-bindings.log"):
        if not line.endswith("\n"): continue
        row=dict(re.findall(r"(\w+)=(\w+)",line))
        key=tuple(row[k] for k in ("tick","h","lod","part","n"))
        surface=tuple(map(int,key[2:]))
        views=re.findall(r" [pv]\d+:[0-9A-Fa-f]+/\d+/s\d+:[a-f0-9]+/([01])",line)
        if key not in packets or surface not in expected:
            result["unjoined_or_unknown"]+=1
            continue
        if packets[key]!=1:
            result["ambiguous_packet_keys_skipped"]+=1
            continue
        counts[str(surface)]+=1
        profiles[(row["n"],row["vs"],row["ps"],row["views"],row["params"])]+=1
        if (int(row["views"]),int(row["params"]))!=expected[surface]:
            result["outside_chambois_counts"]+=1
        if "0" in views or len(views)!=int(row["views"]):
            result["binding_discrepancies"]+=1
    return dict(events=result, observed=counts, packet_ages=ages,
                profiles_n_vs_ps_views_params={" ".join(k):v for k,v in sorted(profiles.items())},
                missing=[list(s) for s in expected if not counts[str(s)]])
for arg in sys.argv[1:]:
    print(arg,json.dumps(summarize(Path(arg)),indent=2))
