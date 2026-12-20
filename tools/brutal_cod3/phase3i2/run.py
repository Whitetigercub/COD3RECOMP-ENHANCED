"""Run Phase 3I.2 with the isolated Phase 3I.1 campaign route."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import subprocess
import sys
import time

# Use the game's existing window exit once the restart observation ends.
def close_window(pid):
    user = ctypes.WinDLL("user32", use_last_error=True)
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    posted = []
    @callback_type
    def visit(hwnd, unused):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid:
            posted.append(bool(user.PostMessageW(hwnd, 0x0010, 0, 0)))  # WM_CLOSE
        return True
    user.EnumWindows(visit, 0)
    return any(posted)

work = Path(sys.argv[1]).resolve()
source = work/"COD3RECOMP-ENHANCED/tools/brutal_cod3/phase3i/run.py"
code = source.read_text()

def edit(old, new):
    global code
    if code.count(old) != 1:
        raise ValueError(f"3I.1 launcher drift: {old}")
    code = code.replace(old, new)

edit('root=w/"phase3i"', 'root=w/"phase3i2"')
edit('47:god;196:map_restart;243:god;261:quit', '47:god;196:map_restart;243:god')
edit('COD3_I1_STOCK="laison",', '')
edit('    g.wait(timeout=280)', '''    deadline=time.monotonic()+261
    while g.poll() is None and time.monotonic()<deadline:
        time.sleep(0.5)
    if g.poll() is None:
        if not close_window(g.pid):
            print("No game window accepted WM_CLOSE",flush=True)
        g.wait(timeout=15)
    if g.returncode != 0:
        raise SystemExit(g.returncode)''')
exec(compile(code, str(source), "exec"), globals())
