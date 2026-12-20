"""Webcam reader that does not give up (Tools/vision, 2026-11-22, HANDOFF 14-26).

Why: runner_pose.py used to open the webcam once and quit after about 2 seconds of failed reads
("웹캠 화면을 계속 못 받아서 종료합니다"). In Unreal Play the camera panel then showed "카메라 준비 중…"
until Play was pressed again. On the desktop webcam (ABKO APC900) the Media Foundation stream sometimes stops:
read() returns False at once, with no OpenCV warning, until the camera is opened again
(seen 0 s, 7 s, 48 s, about 1 and 2 minutes after opening - runtime.log and claude_tools/cam_probe.py, 11/22).
Opening the webcam again always brought the pictures back.

What Camera does
  - one background thread reads the webcam and keeps only the newest picture;
    the main loop takes it with read() (a picture it has not had yet, or None)
  - no new picture for STALL_SEC (0.8) seconds -> close the camera and open it again: Media Foundation first, then
    DirectShow, on the same camera number, then every camera. (12/10 17:30 opened a lost DirectShow stream as DirectShow
    first because it opens faster; 18:30 tests showed DirectShow keeps stopping for 1 s at a time, so Media Foundation first.)
    One slow read (DirectShow repeating its last picture for ~1 s) is let through, two in a row are a drop (STALL_SLOW_SEC).
    A read that takes SLOW_READ_SEC or longer does not count as a new picture: when the DirectShow stream stops,
    OpenCV hands back the last picture again once a second (seen 11/22, right after the room got brighter)
  - it never raises and never stops by itself; close() (or leaving a `with cam:` block) stops it and frees the webcam
  - every open / drop / recovery is printed (runtime.log in Unreal Play)

Exposure (12/10, HANDOFF 3장 "웹캠 끊김 - 노출")
  In a dim room the webcam's auto exposure goes longer than 1/30 s, the webcam then gives 20 pictures/s or less, and in
  that state the stream stops (Media Foundation: failed reads, DirectShow: the old picture again after ~1 s) - worst in
  the dark boss scenes, because the room is lit by the monitor. Same game, same evening (claude_tools/pie_cam_load_test.py):
  auto exposure -> drops in the boss part 3 times out of 3; exposure held at 2^-5 s -> 0 drops, 0 gaps in 226 s.
  So after every open the exposure is held at 2^-5 s (1/32 s, the longest that still gives 30 pictures/s) and moved
  one step shorter when the picture is too bright / back longer when it is too dark, never longer than 2^-5 s.
  Media Foundation takes the setting while it streams (12/10 probe: 2^-5 -> brightness 90, 2^-7 -> 40, auto -> 113);
  DirectShow needs AUTO_EXPOSURE 0 first.
  close() puts auto exposure back, and so does shutdown_all() (Unreal Play stop, see managed_runtime.watch_owner). A webcam that refuses the setting, or gives an almost black picture at 2^-5 s
  although auto exposure was fine (it counts exposure differently), stays on auto exposure.
  JELLY_CAMERA_EXPOSURE=auto  the old way (auto exposure)
  JELLY_CAMERA_EXPOSURE=-6    hold exactly 2^-6 s, no steps

Choosing the camera the first time (the same rules managed_runtime.py used before 11/22)
  Media Foundation, then DirectShow, on camera numbers 0-3; the first picture that is bright enough wins
  (laptop: DirectShow sometimes gives an almost black purple picture, and number 0 can be the IR face-login camera).
  If every picture is dark, the brightest one is used.
  JELLY_CAMERA_INDEX=<n>  only this camera number
  JELLY_CAMERA_API=msmf   only Media Foundation / JELLY_CAMERA_API=dshow (or JELLY_CAMERA_DSHOW=1) only DirectShow
Every 30 s a line '[camera] <backend>: N pictures/s, failed reads, slowest read, brightness, exposure' goes to the log.
Test without unplugging anything: create the file <JELLY_CONTROL_DIR>/camera_drop while it runs. Pictures are then
thrown away until the drop is noticed, exactly like a real drop (managed_runtime.py sets JELLY_CONTROL_DIR to the
Play folder Saved/Fittory/Runtime/<id>).
"""
import os
import threading
import time
import weakref

import cv2

try:
    from jellygym.priority import raise_thread
except ImportError:          # run from inside jellygym/
    from priority import raise_thread

BRIGHT_ENOUGH = 30.0      # average pixel value 0-255; a normal room is about 60-140
STALL_SEC = 0.8           # no new picture this long = the stream is broken -> open the camera again
                          # (12/10: 1.5 -> 0.8. Normal reads are 33 ms, the slowest seen in a lit room 94 ms;
                          #  every drop showed a black panel for detect + reopen, 1.5 + 1.5..4.5 s)
SLOW_READ_SEC = 0.75      # a read this slow is not a new picture (stopped DirectShow repeats the last one every 1 s)
STALL_SLOW_SEC = 1.9      # ...but one such read alone is not a drop: DirectShow in a lit room does it every ~10 s and
                          # goes on by itself (12/10 17:20: 0.8 s counted it, switched to the 5 s Media Foundation open,
                          # 5 drops in 52 s). Two in a row (~2 s) = stopped, as before 12/10
STATS_SEC = 30.0          # how often the [camera] numbers line is printed
EXPOSURE_LONGEST = -5     # 12/10: 2^-5 s (1/32 s) = the longest exposure that still gives 30 pictures/s (2^-4 s gave 16/s);
                          # auto exposure in a dim room goes longer -> 20 pictures/s or less -> the stream stops (see above)
EXPOSURE_SHORTEST = -11   # 2^-11 s, for a very bright room
EXPOSURE_BRIGHT = 170.0   # average pixel value: brighter than this -> one step shorter (half the light)
EXPOSURE_DARK = 60.0      # darker than this -> one step longer, but never past EXPOSURE_LONGEST (2^-5 s gave 90 in the
                          # 12/10 evening room, 2^-6 s 62; pose finding is fine from ~40)
EXPOSURE_STEP_SEC = 0.7   # at most one step this often (the webcam needs a few pictures to follow)
EXPOSURE_CHECK_SEC = 3.0  # for this long after holding: almost black (< EXPOSURE_WRONG_SCALE) at 2^-5 s although auto
EXPOSURE_WRONG_SCALE = 25.0   # exposure was fine (>= 2x) -> the webcam does not count exposure in 2^n s -> auto again
OPEN_WAIT = (0.5, 1.0, 2.0, 3.0, 5.0)   # pause after a round of failed opens (the last value repeats)
API_NAMES = {cv2.CAP_MSMF: 'Media Foundation', cv2.CAP_DSHOW: 'DirectShow'}


_LIVE = weakref.WeakSet()  # started cameras, for shutdown_all()


def _name(api):
    return API_NAMES.get(api, str(api))


def shutdown_all(timeout=0.6):
    """Unreal Play stopped: managed_runtime.py ends the process with os._exit right after this, so close() never runs.
    Stop every started camera's reader - it puts auto exposure back and lets the webcam go - waiting at most
    `timeout` seconds in all (12/10: without it the webcam stayed on the held exposure after Play)."""
    deadline = time.monotonic() + timeout
    cams = list(_LIVE)
    for cam in cams:
        cam._stop.set()
        with cam._cond:
            cam._cond.notify_all()
    for cam in cams:
        if cam._thread is not None:
            cam._thread.join(max(0.0, deadline - time.monotonic()))


def _exposure_wish():
    """JELLY_CAMERA_EXPOSURE: unset -> ('hold', -5) / 'auto' -> ('auto', None) / '-6' -> ('fixed', -6.0)."""
    raw = os.environ.get('JELLY_CAMERA_EXPOSURE', '').strip().lower()
    if raw == 'auto':
        return 'auto', None
    if raw:
        try:
            return 'fixed', float(raw)
        except ValueError:
            pass
    return 'hold', float(EXPOSURE_LONGEST)


def _seconds(value):
    """-5 -> '2^-5 s (1/32 s)'"""
    return f'2^{value:g} s (1/{2.0 ** -value:g} s)' if value < 0 else f'2^{value:g} s'


def _cap_set(cap, prop, value):
    """cap.set that never raises (some captures have no set, some drivers refuse) -> True if taken."""
    try:
        return bool(cap.set(prop, value))
    except Exception:
        return False


class Camera:
    """cam = Camera(640, 480); with cam: frame = cam.read(0.1) -> newest BGR picture or None."""

    def __init__(self, width=640, height=480, log=None):
        self.width, self.height = width, height
        self._log = log or (lambda text: print(text, flush=True))
        self._cond = threading.Condition()
        self._frame = None
        self._frame_t = 0.0
        self._seq = 0
        self._given = 0
        self.frame_time = 0.0      # time.time() when the picture last returned by read() came from the webcam
        self.state = 'opening'     # opening -> live -> reconnecting -> live ...
        self.drops = 0
        self._stop = threading.Event()
        self._thread = None
        self._cap = None
        self._choice = None        # (number, api) of the stream that worked last
        self._level = None         # its brightness (slow average)
        self._rejected = set()     # (number, api) whose picture was too dark after a drop (laptop DirectShow)
        self._stat = {}            # numbers for the [camera] line every STATS_SEC
        self._drop_at = 0.0
        self._fail_until = 0.0     # test drop: throw pictures away until this time
        self._next_file_check = 0.0
        self._expo_mode, self._expo_first = _exposure_wish()
        self._expo = None          # exposure held now (2^n s), None = auto exposure / not touched
        self._expo_last = None     # the last held value, used again after a drop (a bright room stays short)
        self._expo_next = 0.0
        self._expo_check_until = 0.0
        self._expo_auto_level = None
        control = os.environ.get('JELLY_CONTROL_DIR')
        self._drop_file = os.path.join(control, 'camera_drop') if control else None

    # ---------------- main loop side ----------------
    def start(self):
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name='camera-reader', daemon=True)
            self._thread.start()
            _LIVE.add(self)
        return self

    def read(self, timeout=0.1):
        """The newest picture not returned before, or None if none came within timeout seconds."""
        self.start()
        with self._cond:
            if self._seq == self._given:
                self._cond.wait(timeout)
            if self._seq == self._given:
                return None
            self._given = self._seq
            self.frame_time = self._frame_t
            return self._frame

    def close(self):
        self._stop.set()
        with self._cond:
            self._cond.notify_all()
        if self._thread is not None:
            self._thread.join(timeout=12.0)   # a stuck Media Foundation read gives up after 10 s

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.close()
        return False

    # ---------------- reader thread ----------------
    def _run(self):
        raise_thread(self._log)     # 12/10: Unreal keeps the PC at 70-94 % CPU; the reader must not wait behind it
        self._cap = None
        self._rounds = 0
        self._last_note = 0.0
        self._last_ok = time.monotonic()
        self._fails = 0
        self._slow = 0
        self._frames = 0
        while not self._stop.is_set():
            try:
                self._step()
            except Exception as exc:            # never let the reader die: that would freeze the panel again
                self._log(f'camera: reader error {type(exc).__name__}: {exc} - opening the camera again')
                self._release(self._cap)
                self._cap = None
                self.state = 'reconnecting'
                self._drop_at = time.monotonic()
                self._stop.wait(1.0)
        self._exposure_back(self._cap)
        self._release(self._cap)
        self._cap = None

    def _step(self):
        if self._cap is None:
            self._cap = self._open()
            now = time.monotonic()
            if self._cap is None:
                if self._stop.is_set():
                    return
                if self._rounds == 0 or now - self._last_note >= 30.0:
                    self._log('camera: no webcam could be opened - trying again'
                              + (' (still nothing)' if self._rounds else ''))
                    self._last_note = now
                self._stop.wait(OPEN_WAIT[min(self._rounds, len(OPEN_WAIT) - 1)])
                self._rounds += 1
                return
            self._rounds = 0
            self._last_ok = now
            self._fails = self._slow = 0
            self._fail_until = 0.0
            self._exposure_start(self._cap)
        self._check_drop_file(time.monotonic())
        t_read = time.monotonic()
        ok, img = self._cap.read()
        now = time.monotonic()
        slow = now - t_read >= SLOW_READ_SEC
        good = bool(ok and img is not None and img.size and not slow and now >= self._fail_until)
        self._stats(now, now - t_read, good)
        if good:
            self._fails = self._slow = 0
            self._last_ok = now
            self._frames += 1
            if self._frames % 15 == 1:
                level = float(img.mean())
                self._level = level if self._level is None else self._level * 0.8 + level * 0.2
            with self._cond:
                self._frame = img
                self._frame_t = time.time()
                self._seq += 1
                self._cond.notify_all()
            self._exposure_tick(now, img)
            if self.state != 'live':
                if self.state == 'reconnecting':
                    self._log(f'camera: pictures again {now - self._drop_at:.1f}s after the drop')
                self.state = 'live'
            return
        self._fails += 1
        self._slow += 1 if (ok and slow) else 0
        if now - self._last_ok >= (STALL_SLOW_SEC if self._slow else STALL_SEC):
            self.drops += 1
            self._drop_at = now
            self.state = 'reconnecting'
            why = f'{self._fails} failed reads' + (f', {self._slow} of them repeated the old picture after ~1 s'
                                                    if self._slow else '')
            self._log(f'camera: no new picture for {now - self._last_ok:.1f}s ({why}) - '
                      f'closing and opening it again (drop {self.drops})')
            self._release(self._cap)
            self._cap = None
            self._stop.wait(0.3)     # let the driver let go of the webcam before the next open
            return
        if not ok:
            self._stop.wait(0.02)

    def _stats(self, now, read_sec, ok):
        """Every STATS_SEC: pictures per second, failed reads and the slowest read (runtime.log)."""
        s = self._stat
        if not s:
            s.update(t=now, pics=0, fails=0, slow=0.0)
        s['pics' if ok else 'fails'] += 1
        s['slow'] = max(s['slow'], read_sec)
        if now - s['t'] >= STATS_SEC:
            name = _name(self._choice[1]) if self._choice else '?'
            expo = f'2^{self._expo:g} s' if self._expo is not None else 'auto'
            self._log(f'[camera] {name}: {s["pics"] / (now - s["t"]):.1f} pictures/s, {s["fails"]} failed reads, '
                      f'slowest read {s["slow"] * 1000:.0f} ms, brightness {self._level or 0:.0f}, exposure {expo}, '
                      f'drops so far {self.drops}')
            s.update(t=now, pics=0, fails=0, slow=0.0)

    # ---------------- exposure (12/10) ----------------
    def _exposure_start(self, cap):
        """Right after a stream opened: hold the exposure short enough for 30 pictures/s (JELLY_CAMERA_EXPOSURE)."""
        self._expo = None
        now = time.monotonic()
        self._expo_next = now + EXPOSURE_STEP_SEC
        self._expo_check_until = now + EXPOSURE_CHECK_SEC
        self._expo_auto_level = self._level
        if self._expo_mode == 'auto':
            _cap_set(cap, cv2.CAP_PROP_AUTO_EXPOSURE, 1)
            return
        value = self._expo_first
        if self._expo_mode == 'hold' and self._expo_last is not None:
            value = self._expo_last
        if self._choice and self._choice[1] == cv2.CAP_DSHOW:
            _cap_set(cap, cv2.CAP_PROP_AUTO_EXPOSURE, 0)     # DirectShow: manual, keeping the current value
        if _cap_set(cap, cv2.CAP_PROP_EXPOSURE, value):
            self._expo = self._expo_last = value
            self._log(f'camera: exposure held at {_seconds(value)} so the webcam keeps 30 pictures/s'
                      + (' (fixed by JELLY_CAMERA_EXPOSURE)' if self._expo_mode == 'fixed' else ''))
        else:
            _cap_set(cap, cv2.CAP_PROP_AUTO_EXPOSURE, 1)
            self._log('camera: this webcam did not take the exposure setting - it stays on auto exposure')

    def _exposure_tick(self, now, img):
        """Every EXPOSURE_STEP_SEC while holding: one step shorter if too bright, longer if too dark (not past 2^-5 s)."""
        if self._expo is None or now < self._expo_next:
            return
        self._expo_next = now + EXPOSURE_STEP_SEC
        level = float(img[::8, ::8].mean())
        auto = self._expo_auto_level
        if (now < self._expo_check_until and level < EXPOSURE_WRONG_SCALE and self._expo >= EXPOSURE_LONGEST
                and auto is not None and auto >= 2 * EXPOSURE_WRONG_SCALE):
            _cap_set(self._cap, cv2.CAP_PROP_AUTO_EXPOSURE, 1)
            self._log(f'camera: almost black at {_seconds(self._expo)} (brightness {level:.0f}, auto exposure gave '
                      f'{auto:.0f}) - this webcam counts exposure differently, back to auto exposure')
            self._expo = self._expo_last = None
            self._expo_mode = 'auto'
            return
        if self._expo_mode != 'hold':
            return
        step = 0
        if level > EXPOSURE_BRIGHT and self._expo > EXPOSURE_SHORTEST:
            step = -1
        elif level < EXPOSURE_DARK and self._expo < EXPOSURE_LONGEST:
            step = 1
        if step and _cap_set(self._cap, cv2.CAP_PROP_EXPOSURE, self._expo + step):
            self._expo = self._expo_last = self._expo + step
            self._log(f'camera: brightness {level:.0f} -> exposure {_seconds(self._expo)}')

    def _exposure_back(self, cap):
        """close(): auto exposure again, the way other programs expect the webcam."""
        if cap is not None and self._expo is not None:
            _cap_set(cap, cv2.CAP_PROP_AUTO_EXPOSURE, 1)
            self._expo = None

    def _check_drop_file(self, now):
        if not self._drop_file or now < self._next_file_check:
            return
        self._next_file_check = now + 0.5
        if os.path.exists(self._drop_file):
            try:
                os.remove(self._drop_file)
            except OSError:
                pass
            self._fail_until = now + 60.0
            self._log('camera: TEST drop (camera_drop file) - pictures are thrown away until the drop is noticed')

    @staticmethod
    def _release(cap):
        if cap is not None:
            try:
                cap.release()
            except Exception:
                pass

    def _plan(self):
        forced = os.environ.get('JELLY_CAMERA_INDEX')
        numbers = [int(forced)] if forced else [0, 1, 2, 3]
        only = os.environ.get('JELLY_CAMERA_API', '').strip().lower()
        if os.environ.get('JELLY_CAMERA_DSHOW') == '1' or only == 'dshow':
            apis = [cv2.CAP_DSHOW]
        elif only == 'msmf':
            apis = [cv2.CAP_MSMF]
        else:
            apis = [cv2.CAP_MSMF, cv2.CAP_DSHOW]
        full = [(n, a, BRIGHT_ENOUGH) for a in apis for n in numbers]
        if self._choice is None:
            return full, 4.0
        number, api = self._choice
        # the other backend must look like the stream we lost (not a black / IR picture), unless the room is dark
        like_before = min(BRIGHT_ENOUGH, max(0.0, (self._level or 0.0) - 10.0))
        # 12/10 18:30: Media Foundation first again, whichever stream was lost. DirectShow stops for 1 s at a time (webcam
        # alone: once in 200 s; in the game every 7-13 s even with the exposure held), Media Foundation did not (400 s)
        plan = [(number, a, 0.0 if a == api else like_before) for a in apis]
        plan.sort(key=lambda item: item[:2] in self._rejected)   # a picture that was too dark earlier in this run: last
        plan += [item for item in full if item[0] != number]
        return plan, 3.0

    def _open(self):
        plan, seconds = self._plan()
        reconnect = self._choice is not None
        best = None
        for number, api, need in plan:
            if self._stop.is_set():
                return None
            cap, level, frames = self._try(number, api, seconds, need)
            if cap is None:
                continue
            self._log(f'camera {number} ({_name(api)}): brightness {level:.0f}, {frames} pictures')
            if frames and level >= need:
                return self._chosen(cap, number, api, level, 'camera chosen')
            if reconnect and frames and need > 0:
                self._rejected.add((number, api))
            if frames and (best is None or level > best[0]):
                best = (level, number, api)
            self._release(cap)
        if best is not None and not self._stop.is_set():
            level, number, api = best
            cap, level, frames = self._try(number, api, 2.0, 0.0)
            if cap is not None and frames:
                return self._chosen(cap, number, api, level, 'camera: every picture is dark, using the brightest')
            self._release(cap)
        return None

    def _chosen(self, cap, number, api, level, text):
        self._choice = (number, api)
        self._level = level
        self._log(f'{text}: {number} ({_name(api)}) {cap.get(cv2.CAP_PROP_FRAME_WIDTH):.0f}x'
                  f'{cap.get(cv2.CAP_PROP_FRAME_HEIGHT):.0f}')
        return cap

    def _ask_size(self, cap):
        if (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))) != (self.width, self.height):
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

    def _try(self, number, api, seconds, need):
        """Open one camera and read it for up to `seconds` -> (capture or None, best brightness, pictures)."""
        try:
            cap = cv2.VideoCapture(number, api)
        except Exception as exc:
            self._log(f'camera {number} ({_name(api)}): {exc}')
            return None, 0.0, 0
        if not cap.isOpened():
            self._release(cap)
            return None, 0.0, 0
        if api == cv2.CAP_DSHOW:
            self._ask_size(cap)     # DirectShow: size before the first picture (the original runner_pose.py order)
        best, frames = 0.0, 0
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline and not self._stop.is_set():
            t_read = time.monotonic()
            ok, img = cap.read()
            if not ok or img is None or not img.size or time.monotonic() - t_read >= SLOW_READ_SEC:
                time.sleep(0.05)
                continue
            frames += 1
            best = max(best, float(img.mean()))
            if frames >= 5 and best >= need:
                break
        if api != cv2.CAP_DSHOW:
            self._ask_size(cap)     # Media Foundation: size after the first pictures (the order used since 11/17)
        return cap, best, frames
