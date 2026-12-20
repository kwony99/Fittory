"""Camera negotiation and a single latest-frame slot, with host receive timestamps.

No digital cropping/zoom is applied. A rotation corrects a physically rotated
camera; rotating an upright image does not increase optical field of view.
"""
from collections import deque
from dataclasses import dataclass, asdict
import math
import os
import threading
import time


@dataclass(frozen=True)
class CameraOptions:
    width: int = 1280
    height: int = 720
    fps: float = 30.
    rotation: int = 0

    def __post_init__(self):
        if (type(self.width) is not int or type(self.height) is not int
                or not 0 <= self.width <= 4096 or not 0 <= self.height <= 4096
                or bool(self.width) != bool(self.height)
                or not math.isfinite(self.fps) or not 0 <= self.fps <= 120
                or self.rotation not in (0, 90, 180, 270)):
            raise ValueError('Invalid camera width/height/FPS/rotation')


@dataclass(frozen=True)
class CameraFrame:
    image: object
    sequence: int
    received_at: float
    read_ms: float


class LatestFrameCamera:
    """One producer owns reads; consumers never receive a queued old frame.

    Dropped-by-consumer counts are not sensor dropped-frame measurements.
    VideoCapture may have its own backend buffer, outside this slot.
    """
    def __init__(self, camera=0, options=None):
        import cv2
        self.options = options or CameraOptions()
        self.condition = threading.Condition()
        self.stop = threading.Event()
        self.latest = None
        self.error = None
        self.timestamps = deque(maxlen=120)
        # Default to the platform backend (Media Foundation on Windows): laptop
        # MIPI/IR webcams are exposed through the Windows Frame Server and only
        # expose auto-exposure there; DirectShow often yields all-black frames.
        # Set FITTORY_CAMERA_DSHOW=1 to force DirectShow if MSMF misbehaves.
        self.cap = None
        if os.name == 'nt' and isinstance(camera, int) and os.environ.get('FITTORY_CAMERA_DSHOW') == '1':
            candidate = cv2.VideoCapture(camera, cv2.CAP_DSHOW)
            if candidate.isOpened():
                self.cap = candidate
            else:
                candidate.release()
        if self.cap is None:
            self.cap = cv2.VideoCapture(camera)
        if not self.cap.isOpened():
            self.cap.release()
            raise RuntimeError('Camera unavailable; check camera number and permissions')
        try:
            accepted = {}
            for name, key, value in [('width', cv2.CAP_PROP_FRAME_WIDTH, self.options.width),
                                     ('height', cv2.CAP_PROP_FRAME_HEIGHT, self.options.height),
                                     ('fps', cv2.CAP_PROP_FPS, self.options.fps)]:
                if value:
                    accepted[name] = bool(self.cap.set(key, value))
            # Unsupported on some backends. The slot remains bounded regardless.
            accepted['buffer_size'] = bool(self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1))
            def prop(key):
                value = float(self.cap.get(key))
                return value if math.isfinite(value) else None
            self.metadata = {'requested': asdict(self.options), 'property_accepted': accepted,
                             'reported_width': prop(cv2.CAP_PROP_FRAME_WIDTH),
                             'reported_height': prop(cv2.CAP_PROP_FRAME_HEIGHT),
                             'reported_fps': prop(cv2.CAP_PROP_FPS),
                             'timestamp_basis': 'host perf_counter immediately after VideoCapture.read; not sensor exposure',
                             'queue_policy': 'latest frame only', 'digital_crop': False}
            self.thread = threading.Thread(target=self._run, name='jellygym-camera', daemon=True)
            self.thread.start()
        except BaseException:
            self.cap.release()
            raise

    def _run(self):
        import cv2
        sequence = 0
        rotations = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180,
                     270: cv2.ROTATE_90_COUNTERCLOCKWISE}
        try:
            while not self.stop.is_set():
                begin = time.perf_counter()
                ok, image = self.cap.read()
                received = time.perf_counter()
                if not ok:
                    raise RuntimeError('Camera read failed; partial capture retained')
                if self.options.rotation:
                    image = cv2.rotate(image, rotations[self.options.rotation])
                sequence += 1
                with self.condition:
                    self.latest = CameraFrame(image, sequence, received, (received-begin)*1000)
                    self.timestamps.append(received)
                    self.condition.notify_all()
        except BaseException as exc:
            with self.condition:
                self.error = exc
                self.condition.notify_all()
        finally:
            self.cap.release()

    def read(self, after=0, timeout=8.):
        # A Windows UVC/MIPI webcam (Studio Effects, IR-capable laptop cameras)
        # can take several seconds to deliver its FIRST frame. Only that first
        # read gets the long wait. The steady-state default is generous because
        # the reader thread can be starved for a second or more while the engine
        # renders; staleness that matters is still judged from frame timestamps
        # downstream, not from how long this call was willing to wait.
        if self.latest is None:
            timeout = max(timeout, 20.)
        deadline = time.monotonic()+timeout
        with self.condition:
            while self.latest is None or self.latest.sequence <= after:
                if self.error:
                    raise RuntimeError(str(self.error)) from self.error
                if self.stop.is_set():
                    raise RuntimeError('Camera is closed')
                remaining = deadline-time.monotonic()
                if remaining <= 0:
                    raise RuntimeError('No new camera frame within timeout')
                self.condition.wait(remaining)
            # Backend ownership is separated from later overlay modifications.
            f = self.latest
            return CameraFrame(f.image.copy(), f.sequence, f.received_at, f.read_ms)

    def stats(self):
        with self.condition:
            times = list(self.timestamps)
            shape = self.latest.image.shape if self.latest else None
            return {**self.metadata, 'received_frames': self.latest.sequence if self.latest else 0,
                    'frame_width': shape[1] if shape else None, 'frame_height': shape[0] if shape else None,
                    'observed_fps': (len(times)-1)/(times[-1]-times[0]) if len(times)>1 and times[-1]>times[0] else None}

    def close(self):
        self.stop.set()
        with self.condition:
            self.condition.notify_all()
        self.thread.join(timeout=3)
        if self.thread.is_alive():
            raise RuntimeError('Camera backend is blocked in read; stop this process before reconnecting')
