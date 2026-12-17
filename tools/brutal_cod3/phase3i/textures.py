"""Verify the three LOD2 BC1 base levels against actual bound views."""
from pathlib import Path
import struct
import sys
import hashlib
import re

work=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(work/"COD3RECOMP-ENHANCED/tools/kapf"))
import kapf,apkf

def offset(x,y,pitch):
    # CoD3Host/render_resources.cpp TiledOffset, 8-byte BC1 blocks
    macro=((x>>5)+(y>>5)*((pitch+31)>>5))<<10
    micro=((x&7)+((y&14)<<2))<<3
    a=macro+((micro&~15)<<1)+(micro&15)+((y&1)<<4)
    return ((a&~511)<<3)+((y&16)<<7)+((a&448)<<2)+(((((y&8)>>2)+(x>>3))&3)<<6)+(a&63)

def fingerprint(data,w,h):
    seed=14695981039346656037
    def step(v,b):
        return ((v^b)*1099511628211)&0xffffffffffffffff
    value=seed
    for y in range(h//4):
        row=seed
        for x in range(w//4):
            i=offset(x,y,w//4)
            for k in range(8):
                row=step(row,data[i+(k^1)])
        value=step(value,row)
    return f"{value:x}"

def read(file,block,name):
    archive=kapf.Archive(file)
    with archive.f:
        pack=apkf.read(archive.block(block))
        item,=[i for i in pack.files if i['name']==name and pack.types[i['type']]['name']=='TEX']
        return struct.unpack_from(">II",pack.cpu(item)),pack.gpu(item)

sp=work/"phase3h/compatibility/game/sp"
log=Path(sys.argv[2]).read_text(errors="replace")
for name,c,l,faces,slot,ns in [
    ("canyon2",5,10,6,2,[360]),
    ("c_pnzgren_head1_s",8,11,1,4,[9258,354]),
    ("c_generic_headsw_s",8,12,1,5,[9258,354])]:
    (w,h),data=read(sp/"laison/chars.cod",l,name)
    if read(sp/"chambois/char.cod",c,name)!=((w,h),data):
        raise ValueError(name)
    stride=((w+127)//128)*((h+127)//128)*8192
    hashes=[fingerprint(data[i*stride:],w,h) for i in range(faces)]
    print(name,w,h,hashlib.sha256(data).hexdigest(),hashes)
    tag=f"[{w}x{h}x{faces},f71,"+",".join(hashes)+"]"
    match=re.search(rf" p{slot}:([A-Fa-f0-9]+)/71/s\d+:[a-f0-9]+/1"+re.escape(tag),log)
    if not match:
        raise ValueError("No matching readback for "+name)
    for n in ns:
        if not re.search(rf"part=2 lod=2 n={n} .* p{slot}:{match[1]}/71/s\d+:[a-f0-9]+/1",log):
            raise ValueError((name,n))
    print("verified",match[1],ns)
