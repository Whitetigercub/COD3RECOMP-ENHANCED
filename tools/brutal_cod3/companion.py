"""Resolve a stock head bundle and remove only its separately skinned left hand."""
from native import *
HEAD={2:'c_wrmchttth_head1_lod2.',3:'c_pnzgren_ng_lod3_head_1.',4:'c_pnzgren_ng_lod4_head_1.'}

def companion(p,lod,raw):
    f=next(f for f in p.files if f["name"].startswith(HEAD[lod]) and p.types[f["type"]]["name"]=="MESH")
    sk=next(f2 for f2 in p.files if f2["at"]==target(p,f["at"]+16) and p.types[f2["type"]]["name"]=="SKEL")
    bundle=next(f2 for f2 in p.files if f2["name"].startswith(f"c_pnzgren_ng_lod{lod}_head_1.x") and p.types[f2["type"]]["name"]=="MLTI")
    assert any(target(p,p.image+4*k)==f["at"] for k in p.tail_lists()[0] if bundle["at"]<=p.image+4*k<bundle["at"]+bundle["size"])
    mesh=xemesh.Mesh(p,f)
    # Repack every decoded attribute, triangle and CPU word before any hand edit.
    cpu=p.cpu(f)
    assert struct.pack(">%dI"%(len(cpu)//4),*struct.unpack(">%dI"%(len(cpu)//4),cpu))==cpu
    check=bytearray(mesh.gpu)
    records=[]
    total=0
    for s in mesh.submeshes:
        assert s["stride"]==60 and s["prim"]==4
        rows=[VERTEX.unpack_from(mesh.gpu,s["vstart"]+i*60) for i in range(s["vertices"])]
        faces=mesh.triangles(s)
        payload=b"".join(VERTEX.pack(*r) for r in rows)
        check[s["vstart"]:s["vstart"]+len(payload)]=payload
        indices=b"".join(struct.pack(">3H",*t) for t in faces)
        check[s["istart"]:s["istart"]+len(indices)]=indices
        records.append((s,rows,faces))
        total+=len(faces)
    assert bytes(check)==mesh.gpu and total==apkf.word(p.d,f["at"]+28)
    rec=target(p,sk["at"]+8)
    bones=set()
    for i in range(apkf.word(p.d,sk["at"]+4)):
        at=rec+i*144
        name=target(p,at+128)+4
        if p.d[name:name+15].startswith(b'bip01 l forearm') or struct.unpack_from('>i',p.d,at+132)[0] in bones:bones.add(i)
    assert 10 in bones and 11 in bones
    result=bytearray(raw)
    dropped=[]
    for s,rows,faces in records:
        palette=struct.unpack_from(">48H",p.d,target(p,s["at"]+56))
        keep=[]
        for t in faces:
            influences={palette[r[3+j]] for i in t for r in [rows[i]] for j in range(4) if r[7+j]}
            if influences & bones:
                assert influences<=bones and min(rows[i][0] for i in t)>25
            else:
                assert max(rows[i][0] for i in t)<10
                keep.append(t)
        dropped.append(len(faces)-len(keep))
        if len(keep)==len(faces):continue
        ib=target(p,s["at"]+0x50)
        for off,val in [(s["at"]+0x58,3*len(keep)),(ib+28,6*len(keep))]:struct.pack_into(">I",result,off,val)
        start=f["gpu"]+s["istart"]
        result[start:start+6*len(keep)]=b"".join(struct.pack(">3H",*t) for t in keep)
    assert sum(dropped)>0
    struct.pack_into(">I",result,f["at"]+28,total-sum(dropped))
    return bytes(result),dict(mesh=f["name"],bundle=bundle["name"],source_triangles=total,removed_by_surface=dropped,remaining_triangles=total-sum(dropped),skeleton_sha256=digest(p.cpu(sk)))
