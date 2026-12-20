"""Unreal-owned launcher for Tools/vision/runner_pose.py (Jelly Runner).

FittoryRuntimeSubsystem (JellyGymBridge plugin) starts
    <PythonExecutable> -u -m jellygym.managed_runtime --control-dir <dir> --parent-pid <pid>
with RuntimeDirectory (this Tools/vision folder) as the working directory.
This adapter keeps that contract and runs runner_pose.py UNCHANGED:
  - writes <control-dir>/status.json: starting -> ready (Jelly Runner window is up) -> stopped/error
  - exits when Unreal writes <control-dir>/stop (Play stopped) or the editor/game process is gone
  - shows the Jelly Runner window again (the plugin launches Python with "hidden" window flags)
    ... unless JELLY_HEADLESS=1 (the default since 2026-11-17): then there is no window at all and
    the picture goes to Unreal through shared memory (jellygym/camfeed.py, "FittoryCamFeed");
    "ready" is reported when the first picture is published. Set JELLY_HEADLESS=0 to see the window.
  - opts this process out of Windows background throttling, so recognition keeps running
    while Unreal is the foreground window
  - (2026-11-22) choosing and re-opening the webcam moved into jellygym/camera.py (used by runner_pose.py):
    a dropped webcam stream is opened again instead of ending runner_pose.py. This adapter now
      * sets JELLY_CONTROL_DIR=<control-dir> (test: create <control-dir>/camera_drop to fake a dropped stream)
      * sets OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS=0 (Media Foundation without GPU conversion: steadier, opens faster)
      * starts runner_pose.py again if it stops with an error (2 s pause, every restart is logged)
runner_pose.py keeps sending OSC (squatdown/squatup/squatfail/jump/duck/trackok/tracklost) to 127.0.0.1:7000.
Do not run Tools/vision/run.bat at the same time: both would open the same camera.
"""
import argparse
from contextlib import redirect_stderr, redirect_stdout
import ctypes
import json
import os
from pathlib import Path
import runpy
import sys
import threading
import time
import traceback

HERE = Path(__file__).resolve().parents[1]          # Tools/vision
SCRIPT = HERE / "runner_pose.py"
WINDOW_PREFIX = "Jelly Runner"


def parent_alive(pid):
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not handle:
        return False
    try:
        return kernel.WaitForSingleObject(handle, 0) == 0x102  # WAIT_TIMEOUT
    finally:
        kernel.CloseHandle(handle)


def write_status(control, state, message=""):
    temporary = control / "status.tmp"
    temporary.write_text(json.dumps(dict(state=state, message=message, pid=os.getpid()),
                                    ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, control / "status.json")


def keep_running_in_background():
    """Windows 11 throttles background processes (EcoQoS); the camera loop then stalls."""
    if os.name != "nt":
        return
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)

    class PowerThrottling(ctypes.Structure):
        _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG),
                    ("StateMask", wintypes.ULONG)]

    # PROCESS_POWER_THROTTLING_EXECUTION_SPEED | IGNORE_TIMER_RESOLUTION, state 0 = never throttle
    state = PowerThrottling(1, 0x1 | 0x4, 0)
    kernel.SetProcessInformation(kernel.GetCurrentProcess(), 4,  # ProcessPowerThrottling
                                 ctypes.byref(state), ctypes.sizeof(state))
    kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x8000)  # ABOVE_NORMAL_PRIORITY_CLASS


def find_runner_window():
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    found = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def callback(hwnd, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == os.getpid():
            length = user32.GetWindowTextLengthW(hwnd)
            if length:
                title = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, title, length + 1)
                if title.value.startswith(WINDOW_PREFIX):
                    found.append(hwnd)
                    return False
        return True

    user32.EnumWindows(callback_type(callback), 0)
    return found[0] if found else None


def watch_window(control, stop):
    """Report ready once the Jelly Runner window exists, and make sure it is visible."""
    if os.name != "nt":
        write_status(control, "ready")
        return
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    shown_at = None
    while not stop.wait(.3):
        hwnd = find_runner_window()
        if not hwnd:
            continue
        if not user32.IsWindowVisible(hwnd):
            user32.ShowWindow(hwnd, 4)  # SW_SHOWNOACTIVATE: visible, does not steal focus from Unreal
        if shown_at is None:
            shown_at = time.monotonic()
            write_status(control, "ready")
        elif time.monotonic() - shown_at > 5.:
            return  # visible for a few seconds; nothing more to do


def watch_feed(control, stop):
    """Headless mode: report ready once runner_pose.py published its first picture to Unreal."""
    from jellygym import camfeed
    while not stop.is_set():
        if camfeed.FIRST_FRAME.wait(.3):
            write_status(control, "ready")
            return


RESTART_PAUSE = 2.         # seconds before runner_pose.py is started again after an error
QUICK_RUN = 10.            # a run shorter than this that ends with an error counts as "failed right away"
QUICK_LIMIT = 5            # give up (status error) after this many quick failures in a row


def run_runner(stop):
    """Run runner_pose.py. If it stops with an error, start it again: a dropped webcam no longer ends it
    (jellygym/camera.py opens the webcam again), but any other error must not leave Unreal without a camera
    until Play is pressed again. Returns when runner_pose.py ends normally (ESC in its debug window)."""
    quick = restarts = 0
    while True:
        started = time.monotonic()
        try:
            runpy.run_path(str(SCRIPT), run_name="__main__")
            return
        except Exception:
            if stop.is_set():
                return
            quick = quick + 1 if time.monotonic() - started < QUICK_RUN else 0
            if quick >= QUICK_LIMIT:
                raise  # the same failure again and again right after start: report it to Unreal (status error)
            traceback.print_exc()
            restarts += 1
            print(f"runner_pose.py stopped with an error - starting it again in {RESTART_PAUSE:.0f}s "
                  f"(restart {restarts})", flush=True)
        time.sleep(RESTART_PAUSE)


def watch_owner(control, parent_pid, stop):
    """Play stopped in Unreal (stop file) or the editor/game closed -> end this process."""
    while not stop.wait(.2):
        if (control / "stop").exists() or not parent_alive(parent_pid):
            stop.set()
            write_status(control, "stopped")
            camera = sys.modules.get("jellygym.camera")
            if camera is not None:
                try:
                    # 12/10: camera.py holds the webcam exposure short; put auto exposure back before leaving
                    camera.shutdown_all(0.6)
                except Exception:
                    pass
            os._exit(0)  # the OS releases the camera and closes the window


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control-dir", type=Path, required=True)
    parser.add_argument("--parent-pid", type=int, required=True)
    args, _ = parser.parse_known_args()
    control = args.control_dir
    control.mkdir(parents=True, exist_ok=True)
    with (control / "runtime.log").open("a", encoding="utf-8", buffering=1) as log:
        os.dup2(log.fileno(), 1)
        os.dup2(log.fileno(), 2)
        with redirect_stdout(log), redirect_stderr(log):
            stop = threading.Event()
            try:
                write_status(control, "starting", "Opening camera for runner_pose.py")
                if not SCRIPT.is_file():
                    raise FileNotFoundError(f"runner_pose.py not found: {SCRIPT}")
                os.chdir(HERE)  # runner_pose.py loads pose_landmarker_lite.task by relative path
                if os.name == "nt":
                    library = Path(sys.prefix) / "Library" / "bin"  # conda env DLLs without activate
                    if library.is_dir():
                        os.add_dll_directory(str(library))
                        os.environ["PATH"] = str(library) + os.pathsep + os.environ.get("PATH", "")
                keep_running_in_background()
                os.environ["JELLY_CONTROL_DIR"] = str(control)  # jellygym/camera.py test: <control>/camera_drop
                # Media Foundation without GPU conversion, set before anything imports cv2 (runner_pose.py does the
                # same for run.bat): with it on, the desktop webcam stream stopped silently every few minutes (11/22)
                os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")
                threading.Thread(target=watch_owner, args=(control, args.parent_pid, stop),
                                 name="unreal-owner", daemon=True).start()
                os.environ.setdefault("JELLY_HEADLESS", "1")   # picture goes to Unreal, no window
                # 2026-12-09 result screen (design 7-1): the model gate on by default - it only records and scores
                # (/jelly/model/report to Unreal), it blocks nothing. Set JELLY_MODEL_GATE=0 before starting to turn it off.
                os.environ.setdefault("JELLY_MODEL_GATE", "1")
                os.environ.setdefault("JELLY_MODEL_OSC", "1")
                headless = os.environ.get("JELLY_HEADLESS") == "1"
                threading.Thread(target=watch_feed if headless else watch_window, args=(control, stop),
                                 name="runner-feed" if headless else "runner-window", daemon=True).start()
                print("runner_pose.py started by Unreal Play", flush=True)
                run_runner(stop)
                stop.set()
                write_status(control, "stopped", "runner_pose.py loop ended (ESC pressed in its window)")
                return 0
            except SystemExit as exc:
                stop.set()
                if exc.code in (None, 0):
                    # (before 11/22 runner_pose.py raised a bare SystemExit when the webcam could not be opened;
                    #  jellygym/camera.py now keeps trying instead)
                    write_status(control, "error", "runner_pose.py exited")
                    return 1
                write_status(control, "error", f"runner_pose.py exited ({exc.code})")
                return 1
            except Exception as exc:
                stop.set()
                traceback.print_exc()
                write_status(control, "error", str(exc) or type(exc).__name__)
                return 1


if __name__ == "__main__":
    raise SystemExit(main())
