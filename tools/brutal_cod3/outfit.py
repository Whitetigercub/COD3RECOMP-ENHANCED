"""Prepare native companion surfaces for a documented head 1 / gear 2 / helmet 3 outfit."""
from export_body import *
from companion import HEAD
root=private_root()
stage=root.parent/'work'/'outfit'
for state,archive in [('stock','original'),('damaged','damaged')]:
    a=kapf.Archive(root/archive/'char.cod')
    textures={k:texture_png(a,k) for k in ('of_c_pnzgren_head1_c','of_c_pnzgren_body1_c','of_c_pnzgren_helm3_c')}
    for lod in (2,3,4):
        for label,block,prefix,texture in [
            ('head',lod+5,HEAD[lod],'of_c_pnzgren_head1_c'),
            ('gear',{2:8,3:8,4:9}[lod],f'c_pnzgren_ng_gear2_lod{lod}.','of_c_pnzgren_body1_c'),
            ('helmet',{2:8,3:4,4:6}[lod],f'c_pnzgren_ng_helm3_lod{lod}.','of_c_pnzgren_helm3_c')]:
            p=apkf.read(a.block(block))
            f=next(f for f in p.files if f['name'].startswith(prefix) and p.types[f['type']]['name']=='MESH')
            sk=next(v for v in p.files if v['at']==target(p,f['at']+16))
            for i,s in enumerate(xemesh.Mesh(p,f).submeshes):
                b=Body(p,f,sk,surface=i)
                export(b,stage/state/f'LOD{lod}'/f'{label}{i}',textures[texture],native=False)
