"""Adapt the verified private alias builder to the exact Laison stock archive."""
from pathlib import Path
import sys

work=Path(__file__).resolve().parents[1]
src=work/"phase2f/integrity_fixed.py"
code=src.read_text().split('if __name__ == "__main__":',1)[0]
def edit(old,new):
    global code
    if code.count(old)!=1:
        raise ValueError(f"template drift: {old}")
    code=code.replace(old,new)
edit('857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706','c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f')
edit('    for path, expected in ((stock, STOCK_HASH), (damaged, DAMAGED_HASH)):', '    for path, expected in ((stock, STOCK_HASH),):')
edit('touched = (5, 7, 8, 9)','touched = (3, 5, 7, 10, 12)')
begin=code.index('    candidate = kapf.Archive(damaged)')
end=code.index('    bundle_names',begin)
code=code[:begin]+'    modified = sources\n'+code[end:]
edit('    for i in (7, 8, 9):\n        src = sources[i]\n        lod = i - 5','    for lod, i in ((2,10),(3,12),(4,12)):\n        src = sources[i]')
edit('            if i == 8 or (i == 7 and kind == "head"):\n                move.update((i, j) for j in connected(src, [bundle]))','            if i == 10 and kind == "head":\n                move.update((i, j) for j in connected(src, [bundle]))')
begin=code.index('    # Its complete LOD3 group')
end=code.index('    replacements',begin)
code=code[:begin]+code[end:]
edit('    for i, extension in ((5, ".xmpb"), (7, ".xmbb"), (7, ".xenon.i")):', '    for i, extension in ((7, ".ng.x"), (3, ".ng.x"), (5, ".xeno")):')
edit('        if extension == ".xenon.i":','        if i == 5:')
edit('            categories["MESHFILE"].extend(bundle_names.values())','            assert len(categories["MESH"]) == 148 and len(categories["MESHFILE"]) == 76\n            categories["MESHFILE"].extend(bundle_names.values())')
edit('aliases = bundle_names if i == 5 else {**bundle_names, **SLOTS}','aliases = bundle_names if i == 7 else {**bundle_names, **SLOTS}')
edit('if i == 5 else None','if i == 7 else None')
edit('home = 9 if (i, j) in move else i','home = 10 if (i, j) in move_to_ten else 12 if (i, j) in move else i')
edit('    if probe_packing_only:\n        replacements.clear()', '''    move_to_ten = set()
    for i, index in replacements:
        group=connected(sources[i],[index])
        print("registry group",i,[(j,sources[i].p.files[j]["name"]) for j in sorted(group)])
        if i==3:
            move_to_ten.update((i,j) for j in group)
    if probe_packing_only:
        replacements.clear()''')
edit('        if len(block) > entry["bank"]:\n            raise ValueError(f"MAIN block {i} would exceed the original bank limit")','        pass')
edit('    verify_stock(sources, section, where, replacements, modified)','    assert all(len(b["data"])<=b["bank"] for b in section["blocks"]), "bank limits"\n    verify_stock(sources, section, where, replacements, modified)')
sys.path.insert(0,str(work/"phase2f/kapf-stable"))
import apkf, fli, iibs, kapf, repack
exec(compile(code,str(src),"exec"))
stock=work/"phase3h/compatibility/game/sp/laison/chars.cod"
output=Path(sys.argv[1]).resolve()
if output.parent!=Path(__file__).resolve().parent or output.exists():
    raise ValueError("use a fresh private output")
print(json.dumps(build(stock,stock,output),indent=2))
