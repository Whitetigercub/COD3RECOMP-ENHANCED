"""Native single-surface skinned COD3 mesh reader and lossless sidecar codec."""
import hashlib
import json
import os
import struct
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, os.environ.get("COD3_KAPF", str(Path(__file__).resolve().parents[1] / "kapf")))
import apkf, kapf, xemesh, xetex

def private_root():
    value = os.environ.get("COD3_BRUTAL_ASSETS")
    if not value:
        raise SystemExit("Set COD3_BRUTAL_ASSETS to a private directory outside the checkout.")
    root = Path(value).resolve()
    checkout = Path(__file__).resolve().parents[2]
    if root.is_relative_to(checkout):
        raise SystemExit("COD3_BRUTAL_ASSETS must be outside the checkout.")
    return root

VERTEX = struct.Struct(">3f4B4BI6fIII")
VERTEX52 = struct.Struct(">3f4B4BI6fI")
def digest(data):
    return hashlib.sha256(data).hexdigest()

def target(pack, at):
    return pack.target(apkf.word(pack.d, at))

def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)

def normal(word):
    return np.array([(((word >> k & 1023) ^ 512) - 512) / 511 for k in (0,10,20)])

class Body:
    def __init__(self, pack, mesh, skel, surface=None):
        self.p, self.f, self.sk = pack, mesh, skel
        assert target(pack,mesh['at']+16)==skel['at'], 'MESH references a different SKEL'
        self.mesh = xemesh.Mesh(pack, mesh)
        if surface is None: [s] = self.mesh.submeshes
        else: s = self.mesh.submeshes[surface]
        self.s = s
        self.stride = s["stride"]
        assert self.stride in (VERTEX.size, VERTEX52.size) and s["prim"] == 4
        elements = [(e["offset"],e["type"]) for e in s["elements"]]
        expected60 = [(0,0x2a23b9),(12,0x1a2286),(16,0x1a2086),(20,0x2a2187),(24,0x2c23a5),(32,0x2c23a5),(40,0x2c23a5),(48,0x182886),(52,0x2a2187),(56,0x2a2187)]
        assert elements == expected60[:len(elements)] and len(elements) == (10 if self.stride == VERTEX.size else 8)
        if self.stride == VERTEX52.size:
            self.rows = [list(VERTEX52.unpack_from(self.mesh.gpu,s["vstart"]+i*self.stride)) + [0,0] for i in range(s["vertices"])]
        else:
            self.rows = [list(VERTEX.unpack_from(self.mesh.gpu,s["vstart"]+i*60)) for i in range(s["vertices"])]
        self.faces = self.mesh.triangles(s)
        self.pos = np.array([r[:3] for r in self.rows])
        self.palette = list(struct.unpack_from(">48H",pack.d,target(pack,s["at"]+56))) if apkf.word(pack.d,s["at"]+60)==48 else []
        assert self.palette
        self.joints = np.array([[self.palette[i] for i in r[3:7]] for r in self.rows])
        self.weights = np.array([r[7:11] for r in self.rows])
        self.names, self.parents, self.inverse = [], [], []
        n=apkf.word(pack.d,skel["at"]+4)
        rec=target(pack,skel["at"]+8)
        for i in range(n):
            at=rec+i*144
            name=target(pack,at+128)+4
            self.names.append(pack.d[name:name+28].split(b"\0")[0].decode("latin1"))
            self.parents.append(struct.unpack_from(">i",pack.d,at+132)[0])
            native=np.array(struct.unpack_from(">16f",pack.d,at+64)).reshape(4,4)[:,:3]
            matrix=np.eye(4)
            matrix[:3,:]=native.T
            self.inverse.append(matrix)
        self.bind=np.linalg.inv(self.inverse)
        self.material=next(f["name"] for f in pack.files if f["at"]==s["material"] and pack.types[f["type"]]["name"]=="MAT")
        assert np.isfinite(self.pos).all() and np.min(self.faces)>=0 and np.max(self.faces)<len(self.rows)
        assert np.min(self.weights.sum(axis=1))>=254 and np.max(self.weights.sum(axis=1))<=256
        assert self.joints.max()<n

    def subtree(self, root):
        indices={root}
        for i,parent in enumerate(self.parents):
            if parent in indices:
                indices.add(i)
        return indices

    def save_native(self, folder):
        folder.mkdir(parents=True,exist_ok=True)
        s=self.s
        # Native fields decoded to JSON; no original vertex or index bytes in the template.
        template=bytearray(self.mesh.gpu)
        template[s["vstart"]:s["vstart"]+s["stride"]*len(self.rows)]=bytes(s["stride"]*len(self.rows))
        template[s["istart"]:s["istart"]+6*len(self.faces)]=bytes(6*len(self.faces))
        (folder/"gpu-layout.bin").write_bytes(template)
        (folder/"skeleton.bin").write_bytes(self.p.cpu(self.sk))
        data=dict(resource=self.f["name"],skeleton=self.sk["name"],material=self.material,
                  palette=self.palette,bones=self.names,parents=self.parents,inverse_bind=np.asarray(self.inverse).tolist(),
                  vertex_layout=s,vertices=self.rows,triangles=self.faces,
                  cpu_words=list(struct.unpack(">%dI"%(self.f["size"]//4),self.p.cpu(self.f))),
                  fixups_imports=self.p.tail_lists(),native_gpu_sha256=digest(self.mesh.gpu))
        (folder/"native.json").write_text(json.dumps(data,separators=(",",":")))

def reconstruct(folder):
    data=json.loads((folder/"native.json").read_text())
    gpu=bytearray((folder/"gpu-layout.bin").read_bytes())
    s=data["vertex_layout"]
    stride = s.get("stride", VERTEX.size)
    for i,row in enumerate(data["vertices"]):
        if stride == VERTEX52.size:
            VERTEX52.pack_into(gpu,s["vstart"]+i*stride,*row[:19])
        else:
            VERTEX.pack_into(gpu,s["vstart"]+i*60,*row)
    for i,face in enumerate(data["triangles"]):
        struct.pack_into(">3H",gpu,s["istart"]+i*6,*face)
    return struct.pack(">%dI"%len(data["cpu_words"]),*data["cpu_words"]),bytes(gpu)

def load(archive, block, prefix, skeleton):
    p=apkf.read(archive.block(block))
    def select(kind, name):
        [f]=[f for f in p.files if p.types[f["type"]]["name"]==kind and f["name"].startswith(name)]
        return f
    return Body(p,select("MESH",prefix),select("SKEL",skeleton))

def panzer(archive,lod):
    return load(archive,lod+5,f"c_pnzgren_ng_body1_lod{lod}.","skeleton_c_pnzgren_ng_body1")


