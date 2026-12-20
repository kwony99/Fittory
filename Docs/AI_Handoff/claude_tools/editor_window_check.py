# editor_window_check.py - is the Unreal Editor window on screen? (2026-11-22, HANDOFF 14-22)
# Run it before any editor screenshot ('shot showui', EditorAppToolset.CaptureEditorImage, SlateInspectorToolset.Screenshot):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/editor_window_check.py',encoding='utf-8').read())
# Log: 'CLAUDE| WIN windows N minimized True/False' + one line per editor window (title, minimized, size).
# minimized True (or windows 0) = do NOT take editor screenshots: UE 5.8 keeps a dead pointer when the capture cannot happen,
# and the editor crashes later in the Slate/D3D12 renderer when the window is drawn again (crashes of 11/20 and 11/22).
import unreal, ctypes, os
from ctypes import wintypes
u = ctypes.windll.user32
pid = os.getpid()
wins = []
def _cb(h, l):
    p = wintypes.DWORD()
    u.GetWindowThreadProcessId(h, ctypes.byref(p))
    if p.value == pid and u.IsWindowVisible(h):
        n = u.GetWindowTextLengthW(h)
        b = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(h, b, n + 1)
        if 'Unreal Editor' in b.value:
            r = wintypes.RECT()
            u.GetClientRect(h, ctypes.byref(r))
            wins.append((b.value, bool(u.IsIconic(h)), r.right - r.left, r.bottom - r.top))
    return True
u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(_cb), 0)
mini = (not wins) or any(w[1] for w in wins)
unreal.log('CLAUDE| WIN windows %d minimized %s' % (len(wins), mini))
for t, m, cw, ch in wins:
    unreal.log('CLAUDE| WIN  %s minimized=%s client=%dx%d' % (t, m, cw, ch))
