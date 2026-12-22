"""Private SP room replay. Use a new directory for every run."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time

root = Path(__file__).resolve().parent
work = root.parent
game = work / 'phase4c1/game'
character = Path('sp/chambois/char.cod')

def verify(path, expected):
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != expected:
            raise ValueError(path)

parser = argparse.ArgumentParser()
parser.add_argument('case')
parser.add_argument('--timed', action='store_true')
parser.add_argument('--place-test-sticker', action='store_true')
parser.add_argument('--settled', action='store_true')
parser.add_argument('--sticker-seconds', type=int, default=0)
parser.add_argument('--stock-stickers', action='store_true')
parser.add_argument('--per-character', type=int, default=5)
parser.add_argument('--global-limit', type=int, default=60)
parser.add_argument('--size', type=float, default=1.0)
parser.add_argument('--variation', action='store_true')
parser.add_argument('--capacity-replay', action='store_true')
parser.add_argument('--legacy-setting', action='store_true')
parser.add_argument('--region', choices=['head','left-arm','right-arm','left-leg','right-leg'])
parser.add_argument('--pad', default='5:start 8:a 53:rs 59:ly-/1.12 60:ry-38/1.6')
parser.add_argument('--cmd', default='32:god')
args = parser.parse_args()
if not args.case.isalnum():
    parser.error('Use a new alphanumeric session name')
verify(game / character, '78ade44f28f4d88216ce1fd1d554947cc46a77dff4c33c071645149a4af1faaa')
verify(game / 'sp/chambois/zn01.cod', '5679f296f892d52edcf7755ac308f463bd95f2e674db9000421cf052aab6f763')

session = root / args.case
session.mkdir()
(session/'character-blood-decals.cfg').write_text(
    f'0 {args.sticker_seconds} {args.per_character} {args.global_limit} {args.size} {int(args.variation)}\n')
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
config = b''.join(line for line in config.splitlines(keepends=True)
                  if not line.lstrip().startswith((b'enemy_wounds',b'character_blood_decals')))
key = 'enemy_wounds' if args.legacy_setting else 'character_blood_decals'
config += f'\n{key} = {int(not args.stock_stickers)}\n'.encode('ascii')
(session/'CoD3Recomp.ini').write_bytes(config)
(session/'game.path').write_text(str(game))
(session/'phase3a-control.txt').write_text('1 gameplay\n')
env = {k:v for k,v in os.environ.items() if not k.startswith('COD3_')}
env.update(LOCALAPPDATA=str(session/'cache'), APPDATA=str(session/'roaming'),
    COD3_SAVES=str(session/'saves'), COD3_MAP='chambois,24', COD3_CMD=args.cmd,
    COD3_PAD=args.pad, COD3_BACKGROUND='1', COD3_COOP_HIDDEN='1', COD3_NOPAD='1',
    COD3_NOFILMS='1', COD3_SKIPFILMS='1', COD3_PHASE4_LAB='1', COD3_PHASE3A_DEBUG='1',
    COD3_PROBE40='18', COD3_BLOOD_DIAG='1', COD3_BLOOD_TRACE='1', COD3_DRAWTHREAD='0',
    COD3_PHASE3F_CAMERA='1',
    COD3_COOP_SHOTS='35 36 37 38 39 40 41 43 45 47 49 51 53 55 56 57 57.5 58 58.5 59 59.5 60 61 62 63 64 65 66 67 68 69 70 71 72 73 74 75 76')
if args.settled:
    env['COD3_COOP_SHOTS'] = '40 45 50 55 56 57 58 59 60 61 62 64 66 68 70 72 74 75 76 77 78 79 80 81 82 83 84 85 86 87 88 89 90 91 92 94 96 98'
env['COD3_LAB_STICKER_RENDER'] = '1'
if args.place_test_sticker or args.capacity_replay:
    env['COD3_LAB_STICKER_REPLAY'] = '1'
if args.place_test_sticker:
    (session/'lab-sticker-request.txt').write_text(f'1 {args.size} {args.per_character} {args.global_limit}')
if args.region:
    env['COD3_PHASE4_LAB_REGION'] = args.region
proc = subprocess.Popen([str(session/'CoD3.exe')],cwd=session,env=env,creationflags=subprocess.DETACHED_PROCESS)
print(proc.pid,flush=True)
if args.capacity_replay:
    def replay():
        start=time.monotonic()
        for i in range(10):
            time.sleep(max(0,start+39+i-time.monotonic()))
            if proc.poll() is not None:
                return
            size=1.0 if i<4 else 1.8
            command=session/'lab-sticker-request.next'
            command.write_text(f'{i+1} {size} {args.per_character} {args.global_limit}')
            command.replace(session/'lab-sticker-request.txt')
    threading.Thread(target=replay,daemon=True).start()
try:
    proc.wait(100 if args.settled else 75)
except subprocess.TimeoutExpired:
    (session/'phase3a-control.txt').write_text('2 off\n')
    try:
        proc.wait(6)
    except subprocess.TimeoutExpired:
        pass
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
