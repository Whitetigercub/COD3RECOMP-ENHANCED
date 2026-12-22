"""Private SP room replay. Use a new directory for every run."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

root = Path(__file__).resolve().parent
work = root.parent
room = work / 'test-lab/v4-play'
game = root / 'game'
alias = work / 'phase2f/integrity/phase2f2-committed.cod'
character = Path('sp/chambois/char.cod')

def verify(path, expected):
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != expected:
            raise ValueError(path)

parser = argparse.ArgumentParser()
parser.add_argument('case')
parser.add_argument('--timed', action='store_true')
parser.add_argument('--stage', action='store_true')
parser.add_argument('--pad', default='5:start 8:a')
args = parser.parse_args()
if not args.case.isalnum():
    parser.error('Use a new alphanumeric session name')
if args.stage:
    game.mkdir(exist_ok=True)
    for path in room.rglob('*'):
        target = game / path.relative_to(room)
        if path.is_dir():
            target.mkdir(exist_ok=True)
        elif path.relative_to(room) == character:
            if not target.exists():
                shutil.copyfile(alias, target)
        elif target.exists():
            if not target.samefile(path): raise FileExistsError(target)
        else:
            os.link(path, target)
verify(game / character, '78ade44f28f4d88216ce1fd1d554947cc46a77dff4c33c071645149a4af1faaa')
verify(game / 'sp/chambois/zn01.cod', '5679f296f892d52edcf7755ac308f463bd95f2e674db9000421cf052aab6f763')
if args.stage:
    raise SystemExit(0)

session = root / args.case
session.mkdir()
for name in ['saves','cache','roaming','screenshots']:
    (session/name).mkdir()
support = work / 'phase3h/compatibility/bin'
for name in ['avcodec-62.dll','avutil-60.dll','swresample-6.dll']:
    shutil.copyfile(support/name,session/name)
for path in (work/'phase4b/payloads').glob('phase4-*.bin'):
    shutil.copyfile(path,session/path.name)
shutil.copyfile(root/'CoD3.exe',session/'CoD3.exe')
config = (support/'CoD3Recomp.ini').read_bytes()
if args.timed:
    config = config.replace(b'blood_persistence = 0',b'blood_persistence = 8')
(session/'CoD3Recomp.ini').write_bytes(config)
(session/'game.path').write_text(str(game))
(session/'phase3a-control.txt').write_text('1 gameplay\n')
env = {k:v for k,v in os.environ.items() if not k.startswith('COD3_')}
env.update(LOCALAPPDATA=str(session/'cache'), APPDATA=str(session/'roaming'),
    COD3_SAVES=str(session/'saves'), COD3_MAP='chambois,24', COD3_CMD='32:god',
    COD3_PAD=args.pad, COD3_BACKGROUND='1', COD3_COOP_HIDDEN='1', COD3_NOPAD='1',
    COD3_NOFILMS='1', COD3_SKIPFILMS='1', COD3_PHASE4_LAB='1', COD3_PHASE3A_DEBUG='1',
    COD3_PROBE40='18', COD3_BLOOD_DIAG='1', COD3_BLOOD_TRACE='1', COD3_DRAWTHREAD='0',
    COD3_COOP_SHOTS='41 50 53 56 59 60 61 62 63 64 65 66 67 68 69 70')
proc = subprocess.Popen([str(session/'CoD3.exe')],cwd=session,env=env,creationflags=subprocess.DETACHED_PROCESS)
print(proc.pid,flush=True)
try:
    proc.wait(75)
except subprocess.TimeoutExpired:
    import ctypes
    from ctypes import wintypes
    user = ctypes.WinDLL('user32')
    @ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def close(hwnd, unused):
        pid = wintypes.DWORD()
        user.GetWindowThreadProcessId(wintypes.HWND(hwnd),ctypes.byref(pid))
        if pid.value == proc.pid:
            user.PostMessageW(wintypes.HWND(hwnd),0x10,0,0)
        return True
    user.EnumWindows(close,0)
    proc.wait(20)
raise SystemExit(proc.returncode)
