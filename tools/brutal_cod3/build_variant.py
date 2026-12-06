"""Build the three reviewed Chambois body variants in private copies."""
from collections import Counter, defaultdict
from export_body import *
from companion import companion

ROOT=private_root()
def blendweights(slotweights):
    top=sorted(slotweights.items(),key=lambda x:-x[1])[:4]
    scaled=np.array([v for _,v in top])*255/sum(v for _,v in top)
    quant=np.floor(scaled).astype(int)
    for i in np.argsort(quant-scaled)[:255-sum(quant)]: quant[i]+=1
    return ([i for i,_ in top]+[0]*4)[:4],(quant.tolist()+[0]*4)[:4]

def packed(v,word=0):
    return int(word)&0xc0000000 | sum((int(round(x*511))&1023)<<k for x,k in zip(unit(v),(0,10,20)))

def cut(b,lod):
    origin=b.bind[10][:3,3]
    axis=unit(b.bind[11][:3,3]-origin)
    distance=(b.pos-origin)@axis
    descendants=b.subtree(10)
    inf=(np.isin(b.joints,list(descendants))*b.weights).sum(1)
    tris=np.array(b.faces)
    inside=np.all(inf[tris]==b.weights.sum(1)[tris],axis=1)
    affected=np.any(inf[tris]>0,axis=1)
    counts=(int(sum(inside)),int(sum(affected&~inside)))
    assert counts=={2:(195,131),3:(40,33),4:(15,11)}[lod]
    rows=list(b.rows)
    faces=[]
    clipped=[]
    removed=[]
    edges=[]
    edgecache={}
    def cross(i,j):
        i,j=sorted((i,j))
        if (i,j) in edgecache:return edgecache[i,j]
        w=(.5-distance[i])/(distance[j]-distance[i])
        r=list(rows[i])
        pos=b.pos[i]*(1-w)+b.pos[j]*w
        r[:3]=pos.tolist()
        # One rigid upper-arm attachment for newly exposed sleeve intersections.
        r[3:11]=[b.palette.index(9),0,0,0,255,0,0,0]
        for k in (11,19,20):
            r[k]=packed(normal(rows[i][k])*(1-w)+normal(rows[j][k])*w,rows[i][k])
        for k in range(12,18):r[k]=rows[i][k]*(1-w)+rows[j][k]*w
        index=len(rows)
        rows.append(r)
        edgecache[i,j]=index
        return index
    for ti,(t,hit) in enumerate(zip(b.faces,affected)):
        if not hit or max(distance[list(t)])<=(2 if lod==4 else .5):
            faces.append(t)
            continue
        if lod==4 or min(distance[list(t)])>.5:
            removed.append(ti)
            continue
        poly=[]
        for i,j in zip(t,t[1:]+t[:1]):
            if distance[i]<=.5:poly.append(i)
            if (distance[i]<=.5)!=(distance[j]<=.5):poly.append(cross(i,j))
        faces.extend((poly[0],poly[j],poly[j+1]) for j in range(1,len(poly)-1))
        clipped.append(ti)
        seam=[(j,i) for i,j in zip(poly,poly[1:]+poly[:1]) if min(i,j)>=len(b.rows)]
        assert len(seam)==1
        edges.extend(seam)
    def key(i):return tuple(np.round(rows[i][:3],5))
    if lod==4:
        # Use the stock four-corner elbow ring of the lowest-detail sleeve.
        deleted={tuple(sorted((key(i),key(j)))) for ti in removed for t in [b.faces[ti]] for i,j in zip(t,t[1:]+t[:1])}
        edges=[(j,i) for t in faces for i,j in zip(t,t[1:]+t[:1]) if tuple(sorted((key(i),key(j)))) in deleted]
    bystart={key(i):(i,j) for i,j in edges}
    assert len(bystart)==len(edges)
    ring=[]
    i,j=edges[0]
    while i not in ring:
        ring.append(i)
        i,j=bystart[key(j)]
    assert len(ring)==len(edges) and i==ring[0]
    center=np.mean([rows[i][:3] for i in ring],axis=0)
    radial=unit(np.cross(axis,[0,0,1]))
    up=np.cross(axis,radial)
    caps=[]
    def capvert(row,v):
        r=list(row)
        r[:3]=v.tolist()
        uv=[.394+float((v-center)@radial)*.003,.496+float((v-center)@up)*.003]
        r[12:18]=uv*3
        r[11]=packed(axis)
        r[19]=packed(radial)
        r[20]=packed(up)
        rows.append(r)
        return len(rows)-1
    for i in ring:caps.append(capvert(rows[i],np.array(rows[i][:3])))
    c=capvert(rows[ring[0]],center-axis*.18)
    weights=defaultdict(float)
    for i in ring:
        for slot,w in zip(rows[i][3:7],rows[i][7:11]):
            if w:weights[slot]+=w
    rows[c][3:7],rows[c][7:11]=blendweights(weights)
    sidefaces=len(faces)
    for i,j in zip(caps,caps[1:]+caps[:1]):
        face=(i,j,c)
        v=np.array([rows[k][:3] for k in face])
        assert np.dot(np.cross(v[1]-v[0],v[2]-v[0]),axis)>0
        faces.append(face)
    used={i for t in faces for i in t}
    free=iter(sorted(set(range(len(b.rows)))-used))
    remap={i:next(free) for i in sorted(used) if i>=len(b.rows)}
    final=list(b.rows)
    for new,slot in remap.items():final[slot]=rows[new]
    faces=[tuple(remap.get(i,i) for i in t) for t in faces]
    s=b.s
    out=bytearray(b.p.d)
    for i in remap.values():
        VERTEX.pack_into(out,b.f["gpu"]+s["vstart"]+i*60,*final[i])
    assert len(faces)<=len(b.faces)
    for i,t in enumerate(faces):
        struct.pack_into(">3H",out,b.f["gpu"]+s["istart"]+6*i,*t)
    ib=target(b.p,s["at"]+0x50)
    for off,val in [(b.f["at"]+28,len(faces)),(s["at"]+0x58,3*len(faces)),(ib+28,6*len(faces))]:
        struct.pack_into(">I",out,off,val)
    info=dict(lod=lod,mesh=b.f["name"],block=lod+5,inside=counts[0],mixed=counts[1],
              original_triangles=len(b.faces),final_triangles=len(faces),source_vertices=len(b.rows),
              active_vertices=len(set(np.ravel(faces))),removed_source_triangles=removed,clipped_source_triangles=clipped,
              cap_start=sidefaces,cap_triangles=len(caps),ring=[remap.get(i,i) for i in ring],new_vertex_slots=list(remap.values()),
              skeleton_sha256=digest(b.p.cpu(b.sk)),material=b.material)
    return bytes(out),info

def make():
    a=kapf.Archive(ROOT/'original/char.cod')
    tex=texture_png(a,'of_c_pnzgren_body1_c')
    source=a.path.read_bytes()
    # Keep every untouched stored block and all header/directory bytes. Append aligned raw
    # replacement blocks for compressed sources, changing only placement and storage fields.
    result=bytearray(source)
    stats=[]
    for lod in (2,3,4):
        b=panzer(a,lod)
        cpu,gpu=reconstruct(ROOT/'stock'/f'LOD{lod}')
        assert cpu==b.p.cpu(b.f) and gpu==b.mesh.gpu
        raw,info=cut(b,lod)
        raw,info['head_and_hands']=companion(b.p,lod,raw)
        bi=lod+5
        off,used,bank,flags,stored=a.blocks()[bi][:5]
        assert len(raw)==used and used<=bank
        if stored:
            result.extend(bytes(-len(result)%65536))
            off=len(result)
            result.extend(raw)
            result.extend(bytes(-len(result)%65536))
            table=a.sections[0][3]+32*bi
            struct.pack_into('<I',result,table,off)
            struct.pack_into('<I',result,table+16,0)
        else:result[off:off+used]=raw
        stats.append(info)
    path=ROOT/'damaged/char.cod'
    path.write_bytes(result)
    archive=kapf.Archive(path)
    for lod in (2,3,4):
        export(panzer(archive,lod),ROOT/'damaged'/f'LOD{lod}',tex)
    (ROOT/'geometry.json').write_text(json.dumps(stats,indent=2))
    print([(s['lod'],s['final_triangles'],s['cap_triangles']) for s in stats])
if __name__=='__main__':make()


