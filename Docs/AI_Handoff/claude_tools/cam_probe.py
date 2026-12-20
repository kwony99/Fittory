# cam_probe.py - how steady is the webcam stream? (diagnosis for "카메라 준비 중…" during Play, 2026-11-22, HANDOFF 14-26)
# Runs with the jelly env Python (NOT Unreal's). Opens the webcam like runner_pose.py does and reads it for a while,
# running MediaPipe pose on every picture like the game. Writes numbers only: no picture is saved or shown.
# When no picture arrives for 3 s it logs DROP, closes the camera and opens it again (counts how often that happens).
#   python -u cam_probe.py --log <file> --plan msmf_late:240,dshow:240 [--pose] [--msmf-hw 0]
#   plan items: msmf_late = MSMF, read 10 pictures first, THEN ask for 640x480 (what Play does today:
#                           managed_runtime.py brightness check, then runner_pose.py cap.set)
#               msmf      = MSMF, ask for 640x480 before the first read
#               dshow     = DirectShow, ask for 640x480 before the first read
#               camera / camera_dshow / camera_msmf = the game's own reader (jellygym/camera.py) with its reader thread
# Stops early (and releases the camera) when Play starts (a new Saved/Fittory/Runtime folder appears)
# or when the file Saved/ClaudeDiag/probe_stop exists.
# Launched in the background by claude_tools/cam_probe_launch.py (Unreal Editor console).
import argparse
import os
import sys
import time
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--log', required=True)
parser.add_argument('--plan', default='msmf_late:240,dshow:240')
parser.add_argument('--pose', action='store_true')
parser.add_argument('--project', default=r'C:/UnrealProjects/Capstone1_Project')
parser.add_argument('--msmf-hw', default='', help='0 = OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS=0 (no GPU conversion in MSMF)')
args = parser.parse_args()
if args.msmf_hw in ('0', '1'):
    os.environ['OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS'] = args.msmf_hw   # must be set before cv2 is imported

log = open(args.log, 'a', encoding='utf-8', buffering=1)
os.dup2(log.fileno(), 1)        # native (OpenCV / MediaPipe) messages go to the same file
os.dup2(log.fileno(), 2)
sys.stdout = sys.stderr = log
if os.name == 'nt':
    lib = Path(sys.prefix) / 'Library' / 'bin'   # conda env DLLs without activate (same as managed_runtime.py)
    if lib.is_dir():
        os.add_dll_directory(str(lib))
        os.environ['PATH'] = str(lib) + os.pathsep + os.environ.get('PATH', '')

import cv2  # noqa: E402

PROJECT = Path(args.project)
RUNTIME = PROJECT / 'Saved' / 'Fittory' / 'Runtime'
STOP = PROJECT / 'Saved' / 'ClaudeDiag' / 'probe_stop'
VISION = PROJECT / 'Tools' / 'vision'


def say(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def runtime_dirs():
    try:
        return set(p.name for p in RUNTIME.iterdir())
    except OSError:
        return set()


def fourcc(cap):
    v = int(cap.get(cv2.CAP_PROP_FOURCC))
    s = ''.join(chr((v >> (8 * i)) & 0xFF) for i in range(4))
    return s if s.isprintable() else str(v)


say('cam_probe start, cv2', cv2.__version__, 'python', sys.version.split()[0], 'plan', args.plan, 'pose', args.pose,
    'MSMF HW transforms', os.environ.get('OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS', '(default)'))
cv2.imread(str(PROJECT / 'Saved' / 'ClaudeDiag' / '__no_such_picture__.png'))
say('(if an OpenCV "[ WARN" line about imread is right above, OpenCV warnings reach this log)')

landmarker = None
if args.pose:
    import mediapipe as mp
    opts = mp.tasks.vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(VISION / 'pose_landmarker_lite.task')),
        running_mode=mp.tasks.vision.RunningMode.VIDEO, num_poses=1)
    landmarker = mp.tasks.vision.PoseLandmarker.create_from_options(opts)
    say('MediaPipe pose ready')

API = {'msmf_late': cv2.CAP_MSMF, 'msmf': cv2.CAP_MSMF, 'dshow': cv2.CAP_DSHOW}
known = runtime_dirs()
t_pose0 = time.time()


def open_cam(mode):
    t = time.perf_counter()
    cap = cv2.VideoCapture(0, API[mode])
    if not cap.isOpened():
        say(f'  open {mode}: FAILED after {time.perf_counter() - t:.2f}s')
        cap.release()
        return None
    if mode == 'msmf_late':
        got = 0
        deadline = time.monotonic() + 4.0
        while got < 10 and time.monotonic() < deadline:
            ok, img = cap.read()
            got += 1 if ok else 0
        say(f'  {mode}: read {got} pictures at {cap.get(3):.0f}x{cap.get(4):.0f} {fourcc(cap)} before asking for 640x480')
    r1 = cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    r2 = cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    say(f'  open {mode}: ok in {time.perf_counter() - t:.2f}s, backend {cap.getBackendName()}, set {r1}/{r2}, '
        f'now {cap.get(3):.0f}x{cap.get(4):.0f} {cap.get(5):.0f}fps {fourcc(cap)}')
    return cap


def run(mode, seconds):
    global known
    say(f'=== {mode} for {seconds:.0f}s')
    cap = open_cam(mode)
    t0 = time.monotonic()
    last_ok = t0
    frames = fails = consec = 0
    drops = []
    slow_reads = 0
    first_after_open = None
    opened_at = t0
    next_report = t0 + 30
    size_seen = None
    while time.monotonic() - t0 < seconds:
        if STOP.exists() or runtime_dirs() - known:
            say('  stopping early: Play started or probe_stop file')
            if cap is not None:
                cap.release()
            return dict(mode=mode, frames=frames, drops=drops, stopped=True)
        if cap is None:
            time.sleep(1.0)
            cap = open_cam(mode)
            opened_at = last_ok = time.monotonic()
            first_after_open = None
            continue
        r0 = time.perf_counter()
        ok, img = cap.read()
        dt = time.perf_counter() - r0
        now = time.monotonic()
        if dt > 1.0:
            slow_reads += 1
            say(f'  {now - t0:6.1f}s  read took {dt:.1f}s (ok={ok})')
        if ok and img is not None and img.size:
            if first_after_open is None:
                first_after_open = now - opened_at
                if drops:
                    say(f'  {now - t0:6.1f}s  pictures again {first_after_open:.1f}s after reopening')
            if consec:
                say(f'  {now - t0:6.1f}s  picture after {consec} failed reads ({now - last_ok:.1f}s gap)')
            consec = 0
            frames += 1
            last_ok = now
            if size_seen != img.shape:
                say(f'  {now - t0:6.1f}s  picture size {img.shape[1]}x{img.shape[0]}')
                size_seen = img.shape
            if landmarker is not None:
                import mediapipe as mp
                rgb = cv2.cvtColor(cv2.flip(img, 1), cv2.COLOR_BGR2RGB)
                landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb),
                                            int((time.time() - t_pose0) * 1000))
            if now >= next_report:
                next_report = now + 30
                say(f'  {now - t0:6.1f}s  {frames} pictures ({frames / max(now - t0, 1e-3):.1f}/s), '
                    f'failed reads {fails}, drops {len(drops)}, brightness {img.mean():.1f}')
            continue
        fails += 1
        consec += 1
        if consec in (1, 10, 30, 60):
            say(f'  {now - t0:6.1f}s  read failed #{consec} (took {dt * 1000:.0f} ms)')
        if now - last_ok >= 3.0:
            drops.append(round(now - t0, 1))
            say(f'  {now - t0:6.1f}s  DROP: no picture for {now - last_ok:.1f}s ({consec} failed reads) -> reopen')
            cap.release()
            cap = None
            consec = 0
            continue
        time.sleep(0.03)
    if cap is not None:
        cap.release()
    say(f'  {mode} done: {frames} pictures in {seconds:.0f}s ({frames / seconds:.1f}/s), failed reads {fails}, '
        f'slow reads {slow_reads}, drops {len(drops)} at {drops}')
    return dict(mode=mode, frames=frames, drops=drops, stopped=False)


def run_camera(mode, seconds):
    """camera / camera_dshow / camera_msmf: the game's own reader (Tools/vision/jellygym/camera.py, reader thread)."""
    sys.path.insert(0, str(VISION))
    from jellygym import camera as cammod
    api = mode.partition('_')[2]
    if api:
        os.environ['JELLY_CAMERA_API'] = api
    else:
        os.environ.pop('JELLY_CAMERA_API', None)
    say(f'=== {mode} for {seconds:.0f}s (jellygym.camera.Camera, choice file {cammod.CHOICE_FILE.exists()})')
    cam = cammod.Camera(640, 480, log=lambda text: say('  ', text))
    t0 = time.monotonic()
    frames = window = 0
    last = None
    gaps = []
    next_report = t0 + 10
    stopped = False
    with cam:
        while time.monotonic() - t0 < seconds:
            if STOP.exists() or runtime_dirs() - known:
                say('  stopping early: Play started or probe_stop file')
                stopped = True
                break
            img = cam.read(0.1)
            now = time.monotonic()
            if now >= next_report:
                say(f'  {now - t0:6.1f}s  {window / 10.0:.1f} pictures/s in the last 10 s (state {cam.state}, drops {cam.drops})')
                window = 0
                next_report += 10
            if img is None:
                continue
            if last is not None and now - last > 0.5:
                gaps.append((round(last - t0, 1), round(now - last, 1)))
            last = now
            frames += 1
            window += 1
            if landmarker is not None:
                import mediapipe as mp
                rgb = cv2.cvtColor(cv2.flip(img, 1), cv2.COLOR_BGR2RGB)
                landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb),
                                            int((time.time() - t_pose0) * 1000))
    say(f'  {mode} done: {frames} pictures ({frames / max(seconds, 1e-3):.1f}/s), gaps over 0.5 s {gaps}, drops {cam.drops}')
    return dict(mode=mode, frames=frames, drops=[g[0] for g in gaps], stopped=stopped)


results = []
for item in args.plan.split(','):
    mode, _, sec = item.partition(':')
    mode = mode.strip()
    res = (run_camera if mode.startswith('camera') else run)(mode, float(sec or 240))
    results.append(res)
    if res.get('stopped'):
        break
    time.sleep(2.0)
say('=== SUMMARY')
for r in results:
    say(f"  {r['mode']}: pictures {r['frames']}, drops {len(r['drops'])} {r['drops']}" + ('  (stopped early)' if r['stopped'] else ''))
say('cam_probe end')
