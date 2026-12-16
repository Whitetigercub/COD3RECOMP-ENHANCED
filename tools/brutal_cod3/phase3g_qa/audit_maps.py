import argparse, collections, hashlib, json, struct, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'kapf'))
import apkf,kapf,scnb,xemesh

def digest(data):
    return hashlib.sha256(data).hexdigest()

def files(path, wanted, indexed=True):
    archive = kapf.Archive(path)
    with archive.f:
        blocks = {block for name, _, _, block, _ in archive.files() if wanted(name)}
        indices = sorted(blocks) if indexed else range(len(archive.blocks()))
        for index in indices:
            block = archive.block(index)
            if block.startswith(b'APKF'):
                pack = apkf.read(block)
                for item in pack.files:
                    if wanted(item['name']):
                        yield pack, item


def panzer_mesh(name):
    return name.startswith(('c_pnzgren_ng_body1_lod', 'c_pnzgren_ng_lod',
                            'c_pnzgren_ng_gear', 'c_pnzgren_ng_helm'))


def scan(mission):
    actors=collections.Counter()
    errors=[]
    for archive in sorted(mission.rglob('*.cod')):
        if archive.name not in (mission.name+'.cod',) and not archive.name.startswith('zn'):
            continue
        for pack,item in files(archive, lambda name: name.lower().endswith('.scnb')):
            try:
                scene=scnb.Scene(pack.cpu(item))
                for entity in scene.entities:
                    cls=scene.string(scene.targets[entity+4])
                    if cls.startswith('actor_'):
                        actors[cls]+=1
            except (ValueError, KeyError) as error:
                errors.append(f"{item['name']}: {error}")
    meshes={}
    archives = sorted({*mission.glob('*char*.cod'), *mission.glob('**/wehr.cod')})
    for archive in archives:
        for pack,item in files(archive, panzer_mesh, indexed=False):
            name=item['name']
            if pack.types[item['type']]['name']!='MESH' or not name.startswith(('c_pnzgren_ng_body1_lod','c_pnzgren_ng_lod','c_pnzgren_ng_gear','c_pnzgren_ng_helm')):
                continue
            mesh=xemesh.Mesh(pack,item)
            sk=pack.target(apkf.word(pack.d,item['at']+16))
            count=apkf.word(pack.d,sk+4)
            bones=pack.target(apkf.word(pack.d,sk+8))
            rig=hashlib.sha256()
            for i in range(count):
                at=bones+144*i
                word=pack.target(apkf.word(pack.d,at+128))
                rig.update(pack.d[word+4:word+32].split(b'\0')[0]+b'\0')
                rig.update(pack.d[at+64:at+128]+pack.d[at+132:at+136])
            surfaces=[]
            for sm in mesh.submeshes:
                vb=sm['vstart']
                ib=sm['istart']
                surfaces.append({
                    'vertices':sm['vertices'],'indices':sm['indices'],'stride':sm['stride'],
                    'geometry':digest(mesh.gpu[vb:vb+sm['vertices']*sm['stride']]+mesh.gpu[ib:ib+sm['indices']*2]),
                })
            meshes[name]={'bones': count, 'rig':rig.hexdigest(), 'surfaces':surfaces}
    return {'actors':dict(actors),'meshes':meshes,'scene_errors':errors,'character_archives':[str(a.relative_to(mission)) for a in archives]}

def main():
    parser=argparse.ArgumentParser(description='Read-only campaign archive census')
    parser.add_argument('game',type=Path)
    args=parser.parse_args()
    print(json.dumps({mission.name:scan(mission) for mission in sorted((args.game/'sp').iterdir()) if mission.is_dir()}, indent=2))

if __name__=='__main__':
    main()
