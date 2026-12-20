"""Shared-memory camera feed: runner_pose.py -> Unreal (JellyGymBridge, UJellyCameraFeedSubsystem).

Python writes the newest camera picture (a person-centred 3:4 crop with the pose skeleton drawn
on it) and a few status numbers into one named shared-memory block on this PC.
Unreal opens the same block and copies the newest picture into a texture every frame.
No compression and no network (one memory copy on each side), so the picture is about one
camera frame behind.

Block name: "FittoryCamFeed" (Windows named file mapping, same user session).
Layout v1, little-endian. Unreal reads the same offsets (JellyCameraFeedSubsystem.cpp).
  off  size  field
    0    4   magic b"FCAM"
    4    4   version = 1
    8    4   header_bytes = 256
   12    4   width  (360)
   16    4   height (480)
   20    4   stride (bytes per row = width * 4, BGRA)
   24    4   slot_count = 2
   28    4   slot_bytes = stride * height
   32    8   frame_seq   uint64, 0 = no picture yet. Written LAST for every picture.
   40    4   latest_slot (0 / 1)
   44    4   pose_state  0 starting, 1 calibrating, 2 tracking, 3 lost
   48    8   frame_time  float64, time.time() when the picture was captured
   56    8   heartbeat   float64, time.time(), every loop even without a new picture
   64    4   calib_remaining float32, seconds left in the "stand still" calibration
   68    4   capture_fps float32
   72    4   infer_ms    float32 (MediaPipe time per picture)
   76    4   body_visible uint32 0/1 (whole body seen this picture)
   80    4   event_seq   uint32, +1 for every recognised action
   84   44   event_text  ASCII, NUL padded (e.g. b"STRETCH LEFT")
  128    4   cmd_seq     uint32, written by Unreal (+1 per command)
  132    4   cmd_code    uint32, written by Unreal (1 = recalibrate)
  136    4   writer_pid
  140  ...   reserved (0) up to 256
  256        slot 0 pixels, then slot 1 pixels
"""
import mmap
import os
import struct
import threading
import time

import cv2
import numpy as np

NAME = "FittoryCamFeed"
VERSION = 1
HEADER = 256
WIDTH, HEIGHT = 360, 480
STRIDE = WIDTH * 4
SLOT = STRIDE * HEIGHT
SLOTS = 2
TOTAL = HEADER + SLOT * SLOTS

STARTING, CALIBRATING, TRACKING, LOST = 0, 1, 2, 3

# while the webcam is being opened again after a drop (camera.py), the last picture is sent again, dimmed, with a
# turning mark (hold) - so the Unreal panel does not go black with "카메라 준비 중" for those 2-3 s (12/10)
HOLD_AFTER = 0.4     # no new picture this long -> hold (Unreal calls the feed dead after 1.0 s)
HOLD_SPIN_AFTER = 1.3   # until then the held picture is shown as it is (a ~1 s DirectShow hiccup is just a short freeze);
                        # after it = a real reconnect -> dimmed + turning mark (12/10 17:20 사용자: 로딩이 너무 자주 보임)
HOLD_EVERY = 0.1     # one held picture per 0.1 s at most
HOLD_DIM = 0.5       # held picture brightness
CMD_RECALIBRATE = 1

# managed_runtime.py waits for this to tell Unreal "ready" (the window is hidden in Play)
FIRST_FRAME = threading.Event()

# body skeleton drawn on the picture (MediaPipe pose landmark numbers)
_BONES = [(11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24),
          (23, 25), (25, 27), (24, 26), (26, 28)]
_JOINTS = (0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28)
_COLORS = {TRACKING: (255, 224, 64),     # BGR: cyan
           CALIBRATING: (60, 210, 255),  # yellow-orange
           LOST: (90, 110, 255),         # red
           STARTING: (200, 200, 200)}
_VIS_MIN = 0.5


def _vis(lm):
    v = getattr(lm, "visibility", None)
    return 1.0 if v is None else v


class CamFeed:
    """Writer side. Every call is cheap (about 1-2 ms per picture)."""

    def __init__(self):
        self.mm = mmap.mmap(-1, TOTAL, tagname=NAME)
        self.pixels = [np.ndarray((HEIGHT, WIDTH, 4), np.uint8, buffer=self.mm, offset=HEADER + i * SLOT)
                       for i in range(SLOTS)]
        self.seq = 0
        self.slot = 0
        self.cx = None
        self.event_seq = 0
        self.cmd_seen = struct.unpack_from("<I", self.mm, 128)[0]   # ignore commands left from an older run
        self._last = None          # last published 3:4 picture (BGR) - hold() sends it again
        self._last_t = 0.0
        self._hold_t = 0.0
        struct.pack_into("<4sIIIIIII", self.mm, 0, b"FCAM", VERSION, HEADER, WIDTH, HEIGHT, STRIDE, SLOTS, SLOT)
        struct.pack_into("<Q", self.mm, 32, 0)
        struct.pack_into("<I", self.mm, 44, STARTING)
        struct.pack_into("<I", self.mm, 136, os.getpid())
        self.heartbeat()

    def heartbeat(self):
        struct.pack_into("<d", self.mm, 56, time.time())

    def event(self, text):
        self.event_seq += 1
        raw = str(text).encode("ascii", "replace")[:43]
        struct.pack_into("<44s", self.mm, 84, raw)
        struct.pack_into("<I", self.mm, 80, self.event_seq)

    def poll_command(self):
        """Returns the new command code from Unreal (CMD_RECALIBRATE) once, else 0."""
        seq = struct.unpack_from("<I", self.mm, 128)[0]
        if seq == self.cmd_seen:
            return 0
        self.cmd_seen = seq
        return struct.unpack_from("<I", self.mm, 132)[0]

    def publish(self, frame, lms, state, calib_remaining=0.0, body_visible=False, fps=0.0, infer_ms=0.0,
                frame_time=None):
        """frame: clean BGR picture (already mirrored). It is drawn on, so pass a copy."""
        h, w = frame.shape[:2]
        color = _COLORS.get(state, _COLORS[STARTING])
        pts = {}
        if lms is not None:
            for i in _JOINTS:
                lm = lms[i]
                if _vis(lm) >= _VIS_MIN:
                    pts[i] = (int(lm.x * w), int(lm.y * h))
        for a, b in _BONES:
            if a in pts and b in pts:
                cv2.line(frame, pts[a], pts[b], (30, 30, 30), 7, cv2.LINE_AA)
                cv2.line(frame, pts[a], pts[b], color, 4, cv2.LINE_AA)
        if 0 in pts and 11 in pts and 12 in pts:
            neck = ((pts[11][0] + pts[12][0]) // 2, (pts[11][1] + pts[12][1]) // 2)
            cv2.line(frame, neck, pts[0], (30, 30, 30), 7, cv2.LINE_AA)
            cv2.line(frame, neck, pts[0], color, 4, cv2.LINE_AA)
        for p in pts.values():
            cv2.circle(frame, p, 7, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, p, 5, color, -1, cv2.LINE_AA)

        # 3:4 crop that follows the player (hips, else shoulders, else nose) so a small panel shows the body
        crop_w = min(w, int(round(h * WIDTH / HEIGHT)))
        xs = [pts[i][0] for i in (23, 24) if i in pts] or [pts[i][0] for i in (11, 12) if i in pts] \
            or ([pts[0][0]] if 0 in pts else [])
        if self.cx is None:
            self.cx = w / 2.0
        if xs:
            self.cx += (sum(xs) / len(xs) - self.cx) * 0.25
        half = crop_w / 2.0
        x0 = int(round(min(max(self.cx, half), w - half) - half))
        crop = frame[:, x0:x0 + crop_w]
        if crop.shape[1] != WIDTH or crop.shape[0] != HEIGHT:
            crop = cv2.resize(crop, (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)
        crop = np.ascontiguousarray(crop)
        now = time.time()
        self._last = crop.copy()
        self._last_t = now
        self._write(crop, state, now if frame_time is None else frame_time, calib_remaining, body_visible, fps, infer_ms)

    def hold(self, now=None):
        """No new picture from the webcam: after HOLD_AFTER s send the last picture again every HOLD_EVERY s - as it is
        until HOLD_SPIN_AFTER s, then dimmed with a turning mark. Returns True when a picture was sent.
        Nothing before the first real picture."""
        now = time.time() if now is None else now
        if self._last is None or now - self._last_t < HOLD_AFTER or now - self._hold_t < HOLD_EVERY:
            return False
        self._hold_t = now
        if now - self._last_t < HOLD_SPIN_AFTER:
            img = self._last                       # short gap: the same picture (a brief freeze, no loading mark)
        else:
            img = cv2.convertScaleAbs(self._last, alpha=HOLD_DIM)
            c = (WIDTH // 2, HEIGHT // 2)
            cv2.circle(img, c, 34, (20, 20, 20), -1, cv2.LINE_AA)
            a0 = int(now * 360) % 360
            cv2.ellipse(img, c, (24, 24), 0, a0, a0 + 270, (255, 255, 255), 5, cv2.LINE_AA)
        state = struct.unpack_from("<I", self.mm, 44)[0]
        calib, fps, infer = struct.unpack_from("<fff", self.mm, 64)
        body = struct.unpack_from("<I", self.mm, 76)[0]
        self._write(img, state, now, calib, body, fps, infer)
        return True

    def _write(self, crop, state, frame_time, calib_remaining, body_visible, fps, infer_ms):
        slot = (self.slot + 1) % SLOTS
        cv2.cvtColor(crop, cv2.COLOR_BGR2BGRA, dst=self.pixels[slot])
        self.slot = slot
        self.seq += 1
        now = time.time()
        struct.pack_into("<I", self.mm, 40, slot)
        struct.pack_into("<I", self.mm, 44, int(state))
        struct.pack_into("<d", self.mm, 48, frame_time)
        struct.pack_into("<d", self.mm, 56, now)
        struct.pack_into("<fff", self.mm, 64, float(calib_remaining), float(fps), float(infer_ms))
        struct.pack_into("<I", self.mm, 76, 1 if body_visible else 0)
        struct.pack_into("<Q", self.mm, 32, self.seq)          # last: the picture is complete
        FIRST_FRAME.set()

    def close(self):
        try:
            struct.pack_into("<I", self.mm, 44, STARTING)
            struct.pack_into("<d", self.mm, 56, 0.0)
            self.pixels = None
            self.mm.close()
        except Exception:
            pass


def read_latest(mm):
    """Reader helper for tests (Unreal does the same in C++). Returns (header dict, BGRA picture or None)."""
    seq1 = struct.unpack_from("<Q", mm, 32)[0]
    slot = struct.unpack_from("<I", mm, 40)[0]
    hdr = dict(seq=seq1, slot=slot, state=struct.unpack_from("<I", mm, 44)[0],
               frame_time=struct.unpack_from("<d", mm, 48)[0], heartbeat=struct.unpack_from("<d", mm, 56)[0],
               calib=struct.unpack_from("<f", mm, 64)[0], fps=struct.unpack_from("<f", mm, 68)[0],
               infer_ms=struct.unpack_from("<f", mm, 72)[0], body=struct.unpack_from("<I", mm, 76)[0],
               event_seq=struct.unpack_from("<I", mm, 80)[0],
               event=struct.unpack_from("<44s", mm, 84)[0].split(b"\0")[0].decode("ascii", "replace"),
               pid=struct.unpack_from("<I", mm, 136)[0])
    if seq1 == 0 or slot >= SLOTS:
        return hdr, None
    pic = np.frombuffer(mm, np.uint8, count=SLOT, offset=HEADER + slot * SLOT).reshape(HEIGHT, WIDTH, 4).copy()
    seq2 = struct.unpack_from("<Q", mm, 32)[0]
    hdr["torn"] = not (seq2 == seq1 or seq2 == seq1 + 1)
    return hdr, pic
