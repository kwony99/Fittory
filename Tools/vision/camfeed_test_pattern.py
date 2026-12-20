r"""Test picture for the Unreal camera panel (no webcam or body needed).

Publishes a synthetic person + colour markers to the FittoryCamFeed shared memory, like runner_pose.py does.
Use: run this right before pressing Play (jelly env):
    C:\Miniconda3\envs\jelly\python.exe Tools\vision\camfeed_test_pattern.py
Unreal shows the test picture until runner_pose.py has opened the camera (about 20 s) and takes over.
Check in Unreal: red square top-left, blue top-right, green lower-left, "TEST" readable (not mirrored).
First 4 s: calibrating (orange skeleton + countdown), then tracking (cyan skeleton + green badge).
Stops after 45 s or as soon as another writer takes over the block."""
import os, sys, time, math, struct
from pathlib import Path
lib = Path(sys.prefix) / "Library" / "bin"
if lib.is_dir():
    os.add_dll_directory(str(lib)); os.environ["PATH"] = str(lib) + os.pathsep + os.environ.get("PATH", "")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from jellygym.camfeed import CamFeed, CALIBRATING, TRACKING


class LM:
    def __init__(self, x, y):
        self.x, self.y, self.visibility = x, y, 1.0


def pose(t):
    arm = 0.10 * math.sin(t * 3.0)
    sway = 0.03 * math.sin(t * 1.3)
    p = {0: (0.50, 0.15), 11: (0.44, 0.28), 12: (0.56, 0.28), 13: (0.40, 0.40), 14: (0.60, 0.40),
         15: (0.37, 0.52 - arm), 16: (0.63, 0.52 + arm), 23: (0.46, 0.55), 24: (0.54, 0.55),
         25: (0.46, 0.72), 26: (0.54, 0.72), 27: (0.46, 0.90), 28: (0.54, 0.90)}
    lms = [LM(0.5, 0.5) for _ in range(33)]
    for k, (x, y) in p.items():
        lms[k] = LM(x + sway, y)
    return lms


def picture(lms):
    h, w = 480, 640
    f = np.zeros((h, w, 3), np.uint8)
    for y in range(h):                                   # wall gradient (BGR)
        f[y, :] = (95 - y // 12, 88 - y // 14, 80 - y // 16)
    f[400:, :] = (40, 62, 92)                            # floor
    P = lambda i: (int(lms[i].x * w), int(lms[i].y * h))
    body = (150, 140, 130)
    for a, b in ((11, 13), (13, 15), (12, 14), (14, 16), (23, 25), (25, 27), (24, 26), (26, 28)):
        cv2.line(f, P(a), P(b), body, 26, cv2.LINE_AA)
    cv2.fillConvexPoly(f, np.array([P(11), P(12), P(24), P(23)]), body, cv2.LINE_AA)
    cv2.circle(f, P(0), 30, body, -1, cv2.LINE_AA)
    cx = int((lms[23].x + lms[24].x) / 2 * w)
    x0 = cx - 180                                        # 3:4 crop (360 px of 480) around the hips
    cv2.rectangle(f, (x0 + 12, 12), (x0 + 62, 62), (0, 0, 255), -1)          # red   = top-left
    cv2.rectangle(f, (x0 + 298, 12), (x0 + 348, 62), (255, 0, 0), -1)        # blue  = top-right
    cv2.rectangle(f, (x0 + 12, 330), (x0 + 62, 380), (0, 200, 0), -1)        # green = lower-left
    cv2.putText(f, "TEST", (x0 + 130, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3, cv2.LINE_AA)
    return f


feed = CamFeed()
me = os.getpid()
t0 = time.time()
n = 0
while time.time() - t0 < 45.0:
    if struct.unpack_from("<I", feed.mm, 136)[0] != me:
        print("another writer took over, stopping", flush=True)
        break
    t = time.time() - t0
    lms = pose(t)
    state = CALIBRATING if t < 4.0 else TRACKING
    feed.publish(picture(lms), lms, state, calib_remaining=max(0.0, 4.0 - t), body_visible=True, fps=20.0, infer_ms=12.0)
    n += 1
    if state == TRACKING and n % 60 == 0:
        feed.event("REP +1")
    time.sleep(0.05)
print("published", n, flush=True)
