"""Read-only validation of both archives and the exported native reconstruction."""
from collections import Counter
from native import *
from companion import HEAD
root=private_root()
def validate():
    a=kapf.Archive(root/'original/char.cod')
    z=kapf.Archive(root/'damaged/char.cod')
    manifest=json.loads((root/'geometry.json').read_text())
    checks=[]
    total=0
    assert a.sections==z.sections and a.version==z.version and a.name==z.name
    for si,section in enumerate(a.sections):
        assert a.files(si)==z.files(si)
        for bi in range(section[1]):
            ab,zb=a.blocks(si)[bi],z.blocks(si)[bi]
            assert ab[1:4]==zb[1:4] and ab[5:]==zb[5:]
            raw=a.block(bi,si)
            out=z.block(bi,si)
            if si or bi not in (7,8,9):
                assert ab==zb and raw==out
                if raw.startswith(b'APKF'):total+=len(apkf.read(raw).files)
                continue
            lod=bi-5
            info=manifest[lod-2]
            b,v=panzer(a,lod),panzer(z,lod)
            assert b.names==v.names and b.parents==v.parents and len(b.names)==92
            assert b.parents[0]==-1 and all(0<=p<i for i,p in enumerate(b.parents) if i)
            assert b.palette==v.palette and b.material==v.material
            assert target(v.p,v.f['at']+16)==v.sk['at']
            assert b.p.files==v.p.files and b.p.tail_lists()==v.p.tail_lists()
            original=bytearray(out)
            changes=[]
            for f in b.p.files:
                total+=1
                if b.p.cpu(f)==v.p.cpu(f) and b.p.gpu(f)==v.p.gpu(f):continue
                assert f['name'] in (b.f['name'],info['head_and_hands']['mesh'])
                changes.append(f['name'])
                for at,size in [(f['at'],f['size']),(f['gpu'],f['sizes'][1])]:
                    original[at:at+size]=raw[at:at+size]
                # Check that all CPU edits are confined to active draw counts.
                mesh=xemesh.Mesh(b.p,f)
                cpu=bytearray(v.p.cpu(f))
                allowed=[f['at']+28]
                for s in mesh.submeshes:
                    allowed.extend([s['at']+88,target(b.p,s['at']+80)+28])
                for off in allowed:
                    i=off-f['at']
                    cpu[i:i+4]=b.p.cpu(f)[i:i+4]
                assert cpu==b.p.cpu(f)
            assert len(changes)==2 and original==raw
            for state,body in [('stock',b),('damaged',v)]:
                folder=root/state/f'LOD{lod}'
                assert reconstruct(folder)==(body.p.cpu(body.f),body.mesh.gpu)
                assert (folder/'skeleton.bin').read_bytes()==body.p.cpu(body.sk)
                assert apkf.word(body.p.d,body.f['at']+28)==len(body.faces)
                assert body.s['ibytes']==6*len(body.faces)
                assert np.isfinite(np.array(body.rows)).all()
            # Independently determine exactly which original triangles should survive untouched.
            fore=b.subtree(10)
            weights=(np.isin(b.joints,list(fore))*b.weights).sum(1)
            axis=unit(b.bind[11][:3,3]-b.bind[10][:3,3])
            d=(b.pos-b.bind[10][:3,3])@axis
            preserve=[t for t in b.faces if not any(weights[list(t)]) or max(d[list(t)])<=(2 if lod==4 else .5)]
            assert not (Counter(preserve)-Counter(v.faces))
            for i in set(np.ravel(preserve)):
                assert b.rows[i]==v.rows[i]
            active=np.array(sorted(set(np.ravel(v.faces))))
            distal=(v.pos[active]-b.bind[10][:3,3])@axis
            sleeve=(v.pos[active,0]>12)&(v.pos[active,2]>45)
            assert max(distal[sleeve])<=(1.5 if lod==4 else .50001)
            cap=v.faces[info['cap_start']:]
            def vertexkey(i):
                # Include the weighted skeleton mapping to detect seams that open under animation.
                skin=tuple(sorted((int(j),int(w)) for j,w in zip(v.joints[i],v.weights[i]) if w))
                return (tuple(v.pos[i].round(5)),skin)
            def edges(t):return [(vertexkey(i),vertexkey(j)) for i,j in zip(t,t[1:]+t[:1])]
            graph=Counter(e for t in v.faces for e in edges(t))
            for t in cap:
                tri=v.pos[list(t)]
                assert np.dot(np.cross(tri[1]-tri[0],tri[2]-tri[0]),axis)>1e-7
                for i,j in edges(t):assert graph[i,j]==graph[j,i]==1
            hf=next(f for f in b.p.files if f['name'].startswith(HEAD[lod]) and b.p.types[f['type']]['name']=='MESH')
            hm,vm=xemesh.Mesh(b.p,hf),xemesh.Mesh(v.p,hf)
            dropped=0
            for s,vs in zip(hm.submeshes,vm.submeshes):
                assert s['material']==vs['material'] and s['vertices']==vs['vertices']
                start=s['vstart']
                end=start+s['vertices']*s['stride']
                assert hm.gpu[start:end]==vm.gpu[start:end]
                expected=[]
                for t in hm.triangles(s):
                    xs=[hm.read(s,i,hm.element(s,0))[0] for i in t]
                    if min(xs)>25:dropped+=1
                    else:
                        assert max(xs)<10
                        expected.append(t)
                assert vm.triangles(vs)==expected and vs['ibytes']==len(expected)*6
            assert dropped==sum(info['head_and_hands']['removed_by_surface'])
            checks.append(dict(lod=lod,changed_resources=changes,original_faces_preserved=len(preserve),cap_faces=len(cap),
                               removed_hand_faces=dropped,body_cpu_stock=digest(b.p.cpu(b.f)),body_gpu_stock=digest(b.mesh.gpu),
                               body_skeleton=digest(b.p.cpu(b.sk)),max_sleeve_extent=float(max(distal[sleeve])),
                               fixups=len(b.p.tail_lists()[0]),imports=len(b.p.tail_lists()[1])))
    result=dict(result='PASS',resource_entries=total,original_sha256=digest(a.path.read_bytes()),damaged_sha256=digest(z.path.read_bytes()),lods=checks)
    return result
if __name__=='__main__':
    print(json.dumps(validate(),indent=2))
