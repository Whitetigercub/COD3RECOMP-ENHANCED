import argparse
import re
from collections import defaultdict
from pathlib import Path
from statistics import median

parser=argparse.ArgumentParser()
parser.add_argument('case',choices=['contrast','matched','settled'])
folder=Path(__file__).resolve().parent/parser.parse_args().case
log=(folder/'CoD3.log').read_text(errors='replace')
samples=defaultdict(list)
phase=None
for line in log.splitlines():
    if m:=re.search(r'sticker probe GPU phase=(\d+) visible_samples=(\d+)',line):
        phase=int(m[1])
        samples[phase].append(int(m[2]))
    if m:=re.search(r'screenshot: .*?(CoD3-[\w-]+\.png)',line):
        print('screenshot',m[1], 'near phase',phase)
for phase,values in samples.items():
    print(phase,'queries',len(values),'nonzero',sum(v>0 for v in values),'min/median/max',min(values),median(values),max(values))
