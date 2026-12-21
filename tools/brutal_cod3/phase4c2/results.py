"""Summarize private session evidence without treating an event as a draw."""
from pathlib import Path
import re
for case in sorted(Path(__file__).resolve().parent.iterdir()):
    log = case/'phase3a.log'
    if not log.exists(): continue
    print(case.name)
    for row in log.read_text(errors='replace').splitlines():
        if re.search(r'GAMEPLAY-DEATH|NATIVE-PHYSICS|REPLACED|CONTROL|STOP|ABORT|RETIRE', row):
            print(row)
    draws = case/'phase3f-draw.log'
    if draws.exists():
        for row in draws.read_text(errors='replace').splitlines():
            if 'pass=4 ' in row or 'gpu-release' in row:
                print(row)
