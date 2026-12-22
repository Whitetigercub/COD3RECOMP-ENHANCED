"""Pack approved native surface deltas for the private Phase 4 runtime."""
import json
from pathlib import Path
import struct
import sys

stage=Path(__file__).resolve().parent
work=stage.parent
sys.path.insert(0,str(work/"phase4a"))
from sources import outfit
from native import VERTEX, target, digest

assets=work/"phase4a/review-assets"
manifest=json.loads((assets/"manifest.json").read_text())
regions=["head","left-arm","right-arm","left-leg","right-leg"]
role={"body":1,"head":2,"helmet":3}
staged=list(outfit())
out=stage/"payloads"
out.mkdir(exist_ok=True)
for region_id,region in enumerate(regions,1):
    packet=bytearray(struct.pack("<3I",0x34444243,region_id,11))
    keys=set()
    for lod,part,n,b in staged:
        if part not in role:continue
        row,=[r for r in manifest[region][str(lod)] if r["part"]==part and r["surface"]==n]
        p=assets/region/f"LOD{lod}"/f"{part}-{n}"
        key=(lod,role[part],len(b.faces)*3)
        assert key not in keys and key[-1]==row["stock_indices"]
        keys.add(key)
        assert row["material"]==b.material and row["palette"]==b.palette
        assert row["skeleton_sha256"]==digest(b.p.cpu(b.sk))
        state={"stock":0,"replace":1,"suppress":2}[row["mode"]]
        decl_addr=target(b.p,b.s["at"]+96)
        pos=target(b.p,decl_addr+4)
        declaration=b.p.d[decl_addr:decl_addr+4]+b.p.d[pos:pos+12*(len(b.s["elements"])+1)]
        vertices=indices=b""
        if state==1:
            assert (p/"declaration.bin").read_bytes()==declaration
            start=b.s["vstart"]
            prefix=b.mesh.gpu[start:start+len(b.rows)*VERTEX.size]
            appended=(p/"vertices.append.bin").read_bytes()
            assert len(appended)==row["appended_vertices"]*VERTEX.size
            vertices=prefix+appended
            indices=(p/"indices.bin").read_bytes()
            assert len(indices)==2*row["indices"]
            assert max(i[0] for i in struct.iter_unpack("<H",indices))<len(vertices)//VERTEX.size
        count=row["indices"]
        assert state!=0 or count==key[-1]
        assert state!=2 or count==0
        packet.extend(struct.pack("<8I",*key,state,count,len(declaration),len(vertices),len(indices)))
        packet.extend(declaration+vertices+indices)
    assert len(keys)==11
    path=out/f"phase4-{region}.bin"
    path.write_bytes(packet)
    print(path.name,len(packet),digest(packet))
