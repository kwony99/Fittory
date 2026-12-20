"""Priority of the webcam program on Windows (Tools/vision, 2026-12-10, HANDOFF 3장 "웹캠 끊김 다시 (12/10)").

Why: in Unreal Play the whole PC runs at 70-94 % CPU (claude_tools/pie_cam_load_test.py, 12/10). runner_pose.py had the same
'normal' priority as Unreal, so in heavy scenes (late main run, boss) the webcam reader and Media Foundation's own threads
waited behind Unreal: the webcam fell from 30 to 20 pictures/s and the stream stopped every few seconds
(user 12/10 17:33: "게임 후반부 … 카메라도 끊기고 로딩이 많이걸려").
What: the runner_pose.py process gets ABOVE_NORMAL (all its threads, Media Foundation's too, go before normal programs but
not before the system), the webcam reader thread gets HIGHEST inside it. It needs about one CPU core, Unreal keeps the rest.
JELLY_PRIORITY=normal turns it off.
"""
import os
import sys

ABOVE_NORMAL_PRIORITY_CLASS = 0x00008000
THREAD_PRIORITY_HIGHEST = 2


def _ctypes():
    import ctypes
    return ctypes


def _k32():
    """kernel32 with the handle types set: without restype a pseudo handle (-1 / -2) comes back as a 32-bit int and
    SetPriorityClass fails on 64-bit Windows (12/10 17:41 Play: 'priority: could not raise')."""
    from ctypes import wintypes
    k32 = _ctypes().windll.kernel32
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.GetCurrentThread.restype = wintypes.HANDLE
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.SetPriorityClass.restype = wintypes.BOOL
    k32.SetThreadPriority.argtypes = [wintypes.HANDLE, wintypes.INT]
    k32.SetThreadPriority.restype = wintypes.BOOL
    return k32


def _off():
    return os.environ.get('JELLY_PRIORITY', '').strip().lower() == 'normal' or sys.platform != 'win32'


def raise_process(log=print):
    """Whole process -> above normal. True if it was set."""
    if _off():
        return False
    try:
        k32 = _k32()
        ok = bool(k32.SetPriorityClass(k32.GetCurrentProcess(), ABOVE_NORMAL_PRIORITY_CLASS))
    except Exception as exc:
        log(f'priority: could not raise ({exc})')
        return False
    log('priority: webcam program above normal' if ok else 'priority: could not raise')
    return ok


def raise_thread(log=print):
    """The calling thread -> highest (inside its process). True if it was set."""
    if _off():
        return False
    try:
        k32 = _k32()
        ok = bool(k32.SetThreadPriority(k32.GetCurrentThread(), THREAD_PRIORITY_HIGHEST))
    except Exception as exc:
        log(f'priority: reader thread not raised ({exc})')
        return False
    if not ok:
        log('priority: reader thread not raised')
    return ok
