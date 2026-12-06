from export_body import *
folder=private_root()
a=kapf.Archive(folder/"original/char.cod")
tex=texture_png(a,"of_c_pnzgren_body1_c")
for lod in (2,3,4):
 b=panzer(a,lod)
 dest=folder/"stock"/f"LOD{lod}"
 export(b,dest,tex)
 cpu,gpu=reconstruct(dest)
 assert cpu==b.p.cpu(b.f) and gpu==b.mesh.gpu
 d=bytearray(b.p.d)
 d[b.f["at"]:b.f["at"]+len(cpu)]=cpu
 d[b.f["gpu"]:b.f["gpu"]+len(gpu)]=gpu
 assert d==b.p.d and apkf.read(d).tail_lists()==b.p.tail_lists() and b.p.tail_lists() is not None
 assert (dest/"skeleton.bin").read_bytes()==b.p.cpu(b.sk)
 print(lod,len(b.rows),len(b.faces),b.names[8:12],digest(gpu),digest(cpu))
