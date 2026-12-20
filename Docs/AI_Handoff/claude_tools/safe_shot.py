# safe_shot.py - one 'shot showui' of the Play view, only when no Unreal Editor window is minimized (HANDOFF 14-22). 12/15.
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/safe_shot.py',encoding='utf-8').read(), {})
#   -> Saved/Screenshots/WindowsEditor/ScreenShotNNNNN.png, log 'CLAUDE| SHOT taken / skipped'
import unreal, ctypes, os
from ctypes import wintypes
u = ctypes.windll.user32
pid = os.getpid()
hs = []
def _cb(h, l):
    p = wintypes.DWORD()
    u.GetWindowThreadProcessId(h, ctypes.byref(p))
    if p.value == pid and u.IsWindowVisible(h):
        n = u.GetWindowTextLengthW(h)
        b = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(h, b, n + 1)
        if 'Unreal Editor' in b.value:
            hs.append(h)
    return True
u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(_cb), 0)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
if hs and not any(u.IsIconic(h) for h in hs) and w is not None:
    unreal.SystemLibrary.execute_console_command(w, 'shot showui')
    unreal.log('CLAUDE| SHOT taken')
else:
    unreal.log('CLAUDE| SHOT skipped (window minimized / not found / no Play)')
