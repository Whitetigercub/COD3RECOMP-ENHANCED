"""Check the five selected private sessions against approved deltas and native draw logs."""
import json
from pathlib import Path
import re
import struct

root = Path(__file__).resolve().parent
assets = root.parent/'phase4a/review-assets'
manifest = json.loads((assets/'manifest.json').read_text())
sessions = {'head':'headfinal', 'left-arm':'leftarmfinal', 'right-arm':'rightarmfinal',
            'left-leg':'leftlegfinal', 'right-leg':'rightleg'}
for index,(region,case) in enumerate(sessions.items(),1):
    folder = root/case
    name = f'phase4-{region}.bin'
    data = (folder/name).read_bytes()
    assert data == (root.parent/'phase4b/payloads'/name).read_bytes()
    assert struct.unpack_from('<3I',data) == (0x34444243,index,11)
    offset = 12
    expected = set()
    levels = set()
    for _ in range(11):
        lod,role,n,state,count,d,v,i = struct.unpack_from('<8I',data,offset)
        offset += 32+d+v
        levels.add(lod)
        part = {1:'body',2:'head',3:'helmet'}[role]
        row, = [r for r in manifest[region][str(lod)] if r['part']==part and r['stock_indices']==n]
        assert row['indices']==count and row['mode']==['stock','replace','suppress'][state]
        if state == 1:
            entry = assets/region/f'LOD{lod}'/f"{part}-{row['surface']}"
            assert data[offset:offset+i] == (entry/'indices.bin').read_bytes()
            appended = (entry/'vertices.append.bin').read_bytes()
            assert data[offset-len(appended):offset] == appended
        if state:
            expected.add((lod,role,n,count))
        offset += i
    assert offset == len(data) and levels == {2,3,4}
    log = (folder/'phase3a.log').read_text()
    h, = re.findall(r'GAMEPLAY-DEATH h=(\w+) means=4 .*region='+region+r'\b',log)
    tree = re.search('LAB source h='+h+r' tree=(\w+)',log)[1]
    assert re.search('NATIVE-PHYSICS h='+h+'.*eligible=1',log)
    assert 'CONTROL experimental=off safetyStop=0' in log
    draws = (folder/'phase3f-draw.log').read_text()
    assert 'gpu-release h='+h in draws
    poses = (folder/'stock-corpse-pose.log').read_text(errors='replace')
    color = set()
    for line in draws.splitlines():
        if not line.startswith(('suppressed ', 'substituted ')): continue
        fields = dict(re.findall(r'(\w+)=(\S+)',line))
        assert fields['h']==h and fields['region']==region
        key = tuple(int(fields[k]) for k in ('lod','part','stock','actual'))
        assert key in expected, line
        if fields['pass']=='4':
            color.add(key)
            assert re.search('^'+fields['tick']+' C-PACKET h='+h+' type=13 .*tree='+tree+
                             ' owner='+h+' .* n='+fields['stock']+' .*count=92 diff=0 mode=4',poses,re.M), line
    assert color and color == {key for key in expected if key[0]==2}, (case,color,expected)
    print(case,h,tree,sorted(color))
