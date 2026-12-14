"""Export a native body as a skinned glTF binary with its lossless native sidecar."""
import argparse, io
from native import *

def export(body, folder, texture=None, native=True):
    folder.mkdir(parents=True,exist_ok=True)
    if native: body.save_native(folder)
    buf=bytearray()
    g=dict(asset=dict(version="2.0",generator="COD3 private offline export"),bufferViews=[],accessors=[],nodes=[],scenes=[dict(nodes=[0,1])],scene=0)
    def view(blob):
        buf.extend(bytes(-len(buf)%4))
        v=len(g["bufferViews"])
        g["bufferViews"].append(dict(buffer=0,byteOffset=len(buf),byteLength=len(blob)))
        buf.extend(blob)
        return v
    def acc(values,dtype,ctype,shape,bounds=False):
        a=np.array(values,dtype=dtype)
        rec=dict(bufferView=view(a.tobytes()),componentType=ctype,count=len(a),type=shape)
        if bounds:
            rec.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        g["accessors"].append(rec)
        return len(g["accessors"])-1
    # Native Z-up to glTF Y-up, positive determinant. One game unit = one inch for preview.
    conv=np.array([[1,0,0],[0,0,1],[0,-1,0]])
    basis=np.eye(4)
    basis[:3,:3]=conv*0.0254
    def convert(m):
        return basis@m@np.linalg.inv(basis)
    attr=dict(POSITION=acc(body.pos@conv.T*.0254,"<f4",5126,"VEC3",True),
              NORMAL=acc(unit(np.array([normal(r[11]) for r in body.rows]))@conv.T,"<f4",5126,"VEC3"),
              JOINTS_0=acc(body.joints,"<u2",5123,"VEC4"),
              WEIGHTS_0=acc(body.weights/body.weights.sum(1)[:,None],"<f4",5126,"VEC4"))
    for j in range(3):
        attr[f"TEXCOORD_{j}"]=acc([r[12+j*2:14+j*2] for r in body.rows],"<f4",5126,"VEC2")
    prim=dict(attributes=attr,indices=acc(np.ravel(body.faces),"<u2",5123,"SCALAR"),material=0)
    g["meshes"]=[dict(name=body.f["name"],primitives=[prim])]
    mat=dict(metallicFactor=0,roughnessFactor=1)
    if texture:
        g["images"]=[dict(bufferView=view(texture),mimeType="image/png")]
        g["textures"]=[dict(source=0)]
        mat["baseColorTexture"]=dict(index=0)
    g["materials"]=[dict(name=body.material,pbrMetallicRoughness=mat)]
    g["nodes"].append(dict(mesh=0,skin=0,name=body.f["name"]))
    for i,parent in enumerate(body.parents):
        local=body.bind[i] if parent<0 else body.inverse[parent]@body.bind[i]
        node=dict(name=body.names[i],matrix=convert(local).T.flatten().tolist())
        children=[j+1 for j,p in enumerate(body.parents) if p==i]
        if children: node["children"]=children
        g["nodes"].append(node)
    g["skins"]=[dict(joints=list(range(1,1+len(body.parents))),skeleton=1,
                     inverseBindMatrices=acc([convert(m).T for m in body.inverse],"<f4",5126,"MAT4"))]
    buf.extend(bytes(-len(buf)%4))
    g["buffers"]=[dict(byteLength=len(buf))]
    j=json.dumps(g,separators=(",",":")).encode()
    j+=b" "*(-len(j)%4)
    (folder/"body.glb").write_bytes(struct.pack("<4sII",b"glTF",2,28+len(buf)+len(j))+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(buf),b"BIN\0")+buf)

def texture_png(archive,name):
    for _,n,desc,pixels in xetex.textures(archive):
        if n==name:
            out=io.BytesIO()
            xetex.to_image(desc,pixels).save(out,format="PNG")
            return out.getvalue()
    raise ValueError(name)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("archive","block","mesh_prefix","skeleton_prefix","out"):
        parser.add_argument(key)
    parser.add_argument("--texture")
    args=parser.parse_args()
    archive=kapf.Archive(args.archive)
    export(load(archive,int(args.block),args.mesh_prefix,args.skeleton_prefix),Path(args.out),
           texture_png(archive,args.texture) if args.texture else None)

