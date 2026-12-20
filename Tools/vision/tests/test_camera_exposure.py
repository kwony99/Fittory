"""웹캠 노출을 짧게 잡아 초당 30장을 지키기 (12/10 사용자: 게임 후반부에 카메라가 끊기고 로딩이 많이 걸림)

원인 (12/10 18:00 시험): 방이 어두우면 웹캠(ABKO APC900) 자동 노출이 노출 시간을 1/30초보다 길게 잡아서
초당 20장 이하로 떨어지고, 그 상태에서 Media Foundation 은 읽기가 실패하고 DirectShow 는 1초씩 멈춤.
보스전처럼 화면이 어두워지면 (모니터 빛이 줄어) 더 심해짐. 같은 게임 · 같은 시간에
  - 자동 노출: 보스전에서 끊김 3번 중 3번 (6번 / 1번 / 1번 이상)
  - 노출 2^-5초 고정: 226초 동안 끊김 0, 공백 0, 초당 27~30장
camera.Camera 가 노출을 직접 잡는다: 2^-5초 (1/32초, 초당 30장이 되는 가장 긴 노출) 에서 시작해 너무 밝으면 짧게,
어두우면 다시 길게 (2^-5초보다 길게는 절대 안 함). 끝나면 자동 노출로 되돌림.
Tools/vision 에서: python -m unittest discover -s tests"""
import os
import sys
import time
import unittest
from unittest import mock

import numpy as np

VISION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, VISION)

from jellygym import camera as camera_mod      # noqa: E402

cv2 = camera_mod.cv2


class ExpoCap:
    """A webcam whose picture brightness follows the exposure: `base` at 2^-5 s, half per shorter step.
    Auto exposure gives `auto_level`. accept=False: the driver refuses exposure settings."""

    def __init__(self, base=90.0, auto_level=110.0, accept=True, api=cv2.CAP_DSHOW, stop_after=None):
        self.base, self.auto_level, self.accept, self.api = base, auto_level, accept, api
        self.auto = True
        self.exposure = -6.0
        self.calls = []
        self.t0 = time.monotonic()
        self.stop_after = stop_after

    def set(self, prop, value):
        self.calls.append((prop, value))
        if not self.accept:
            return False
        if prop == cv2.CAP_PROP_EXPOSURE:
            self.exposure = float(value)
            self.auto = False
        elif prop == cv2.CAP_PROP_AUTO_EXPOSURE:
            self.auto = round(value) == 1
        return True

    def level(self):
        if self.auto:
            return self.auto_level
        return min(255.0, self.base * 2.0 ** (self.exposure + 5))

    def read(self):
        time.sleep(1 / 30)
        if self.stop_after is not None and time.monotonic() - self.t0 >= self.stop_after:
            return False, None
        return True, np.full((480, 640, 3), int(self.level()), np.uint8)

    def get(self, prop):
        return {3: 640, 4: 480}.get(prop, -1)

    def release(self):
        pass


class OldCap:
    """No set() at all (like the fakes in test_camera_recovery.py)."""

    def read(self):
        time.sleep(1 / 30)
        return True, np.full((480, 640, 3), 120, np.uint8)

    def get(self, prop):
        return 640 if prop == 3 else 480

    def release(self):
        pass


def run_camera(caps, seconds, api=cv2.CAP_DSHOW, env=None):
    logs = []
    env = {} if env is None else env
    with mock.patch.dict(os.environ, env):
        if 'JELLY_CAMERA_EXPOSURE' not in env:
            os.environ.pop('JELLY_CAMERA_EXPOSURE', None)
        cam = camera_mod.Camera(640, 480, log=lambda text: logs.append(text))
        it = iter(caps)

        def fake_open():
            cap = next(it)
            cam._choice = (0, getattr(cap, 'api', api))
            cam._level = getattr(cap, 'auto_level', 110.0)
            return cap
        cam._open = fake_open
        frames = 0
        with cam:
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                if cam.read(0.1) is not None:
                    frames += 1
    return cam, logs, frames


def exposure_sets(cap):
    return [v for p, v in cap.calls if p == cv2.CAP_PROP_EXPOSURE]


class ExposureTest(unittest.TestCase):
    def test_exposure_fixed_short_enough_for_30_per_second(self):
        cap = ExpoCap(base=90)
        run_camera([cap], 1.0)
        self.assertIn(camera_mod.EXPOSURE_LONGEST, exposure_sets(cap))
        self.assertEqual(camera_mod.EXPOSURE_LONGEST, -5)        # 2^-5 s = 1/32 s; -4 gave 16 pictures/s (12/10 probe)

    def test_bright_room_gets_a_shorter_exposure(self):
        cap = ExpoCap(base=400)          # 2^-5 s: white, 2^-6: 200, 2^-7: 100
        run_camera([cap], 3.5)
        self.assertLessEqual(cap.exposure, -7)
        self.assertTrue(camera_mod.EXPOSURE_DARK <= cap.level() <= camera_mod.EXPOSURE_BRIGHT, cap.level())

    def test_never_longer_than_the_30_per_second_limit(self):
        cap = ExpoCap(base=40, auto_level=60)   # dim room: dark at 2^-5 s, but auto would drop to 15-20 pictures/s
        cam, logs, _ = run_camera([cap], 2.5)
        self.assertTrue(exposure_sets(cap))
        self.assertTrue(all(v <= camera_mod.EXPOSURE_LONGEST for v in exposure_sets(cap)), cap.calls)
        self.assertFalse(any('back to auto' in t for t in logs), logs)   # dim is not 'wrong scale': it keeps holding

    def test_room_gets_darker_exposure_goes_back_up(self):
        cap = ExpoCap(base=400)
        cam, logs, _ = run_camera_until_dark(cap)
        self.assertEqual(cap.exposure, camera_mod.EXPOSURE_LONGEST, logs)

    def test_close_puts_auto_exposure_back(self):
        cap = ExpoCap(base=90)
        run_camera([cap], 1.0)
        self.assertEqual(cap.calls[-1], (cv2.CAP_PROP_AUTO_EXPOSURE, 1))
        self.assertTrue(cap.auto)

    def test_reapplied_after_a_drop(self):
        first = ExpoCap(base=90, stop_after=0.5)
        second = ExpoCap(base=90)
        cam, logs, _ = run_camera([first, second], 3.5)
        self.assertIn(camera_mod.EXPOSURE_LONGEST, exposure_sets(second))
        self.assertEqual(len([t for t in logs if 'exposure held at' in t]), 2, logs)

    def test_env_auto_leaves_auto_exposure(self):
        cap = ExpoCap(base=90)
        run_camera([cap], 1.0, env={'JELLY_CAMERA_EXPOSURE': 'auto'})
        self.assertEqual(exposure_sets(cap), [])
        self.assertTrue(cap.auto)

    def test_env_fixed_value_is_kept(self):
        cap = ExpoCap(base=400)          # very bright, but the user asked for 2^-6 s
        run_camera([cap], 2.0, env={'JELLY_CAMERA_EXPOSURE': '-6'})
        self.assertEqual(set(exposure_sets(cap)), {-6.0})

    def test_camera_that_refuses_keeps_working(self):
        cap = ExpoCap(base=90, accept=False)
        cam, logs, frames = run_camera([cap], 1.5)
        self.assertGreater(frames, 20)
        self.assertLessEqual(len(exposure_sets(cap)), 1, cap.calls)     # asked once, not every frame
        self.assertTrue(any('exposure' in t for t in logs), logs)
        self.assertFalse(any('reader error' in t for t in logs), logs)

    def test_camera_without_settings_keeps_working(self):
        cam, logs, frames = run_camera([OldCap()], 1.0)
        self.assertGreater(frames, 15)
        self.assertFalse(any('reader error' in t for t in logs), logs)

    def test_other_exposure_scale_falls_back_to_auto(self):
        # laptop webcams may not use 2^n seconds: 2^-5 then gives an almost black picture although auto was fine
        cap = ExpoCap(base=3, auto_level=110)
        cam, logs, frames = run_camera([cap], 2.5)
        self.assertTrue(cap.auto, cap.calls)
        self.assertTrue(any('auto' in t for t in logs), logs)

    def test_media_foundation_first(self):
        # 12/10 18:30, webcam only (no game), 200 s each: DirectShow stopped once (3 x 1 s old picture), Media Foundation
        # 0 times in 400 s (auto and held). In the game DirectShow stopped every 7-13 s even with the exposure held.
        with mock.patch.dict(os.environ, {}):
            for k in ('JELLY_CAMERA_EXPOSURE', 'JELLY_CAMERA_API', 'JELLY_CAMERA_DSHOW', 'JELLY_CAMERA_INDEX'):
                os.environ.pop(k, None)
            plan, _ = camera_mod.Camera(640, 480, log=lambda t: None)._plan()
            self.assertEqual(plan[0][1], cv2.CAP_MSMF)
            os.environ['JELLY_CAMERA_EXPOSURE'] = 'auto'
            plan, _ = camera_mod.Camera(640, 480, log=lambda t: None)._plan()
            self.assertEqual(plan[0][1], cv2.CAP_MSMF)

    def test_media_foundation_holds_without_switching_auto_off(self):
        # Media Foundation takes set(EXPOSURE) while streaming (12/10 probe: 2^-5 -> 90, 2^-7 -> 40, auto -> 113);
        # set(AUTO_EXPOSURE, 0) is only for DirectShow
        cap = ExpoCap(base=90, api=cv2.CAP_MSMF)
        run_camera([cap], 1.0)
        first = cap.calls.index((cv2.CAP_PROP_EXPOSURE, float(camera_mod.EXPOSURE_LONGEST)))
        self.assertNotIn((cv2.CAP_PROP_AUTO_EXPOSURE, 0), cap.calls[:first])

    def test_stats_line_shows_the_exposure(self):
        old = camera_mod.STATS_SEC
        camera_mod.STATS_SEC = 0.5
        try:
            cam, logs, _ = run_camera([ExpoCap(base=90)], 1.5)
        finally:
            camera_mod.STATS_SEC = old
        self.assertTrue(any(t.startswith('[camera]') and 'exposure 2^-5' in t for t in logs), logs)


class PlayStopTest(unittest.TestCase):
    """Unreal Play stop ends the webcam program with os._exit (managed_runtime.watch_owner): close() never runs, so the
    webcam stayed on the held exposure after Play (12/10 check: 30 pictures/s, brightness 89 instead of auto)."""

    def test_shutdown_all_puts_auto_exposure_back_quickly(self):
        cap = ExpoCap(base=90)
        with mock.patch.dict(os.environ, {}):
            os.environ.pop('JELLY_CAMERA_EXPOSURE', None)
            cam = camera_mod.Camera(640, 480, log=lambda t: None)

            def fake_open():
                cam._choice = (0, cv2.CAP_MSMF)
                cam._level = cap.auto_level
                return cap
            cam._open = fake_open
            cam.start()
            deadline = time.monotonic() + 2.0
            while time.monotonic() < deadline and cap.auto:
                time.sleep(0.02)
            self.assertFalse(cap.auto)                   # holding
            t = time.monotonic()
            camera_mod.shutdown_all(0.6)
            self.assertLess(time.monotonic() - t, 0.8)
            self.assertTrue(cap.auto, cap.calls[-3:])

    def test_play_stop_calls_shutdown_all_before_exit(self):
        src = open(os.path.join(VISION, 'jellygym', 'managed_runtime.py'), encoding='utf-8').read()
        body = src[src.index('def watch_owner'):src.index('def main')]
        self.assertIn('shutdown_all(', body)
        self.assertLess(body.index('shutdown_all('), body.index('os._exit('))


def run_camera_until_dark(cap):
    """Bright room until the exposure is short, then the room light goes off (base drops to 60)."""
    logs = []
    with mock.patch.dict(os.environ, {}):
        os.environ.pop('JELLY_CAMERA_EXPOSURE', None)
        cam = camera_mod.Camera(640, 480, log=lambda text: logs.append(text))

        def fake_open():
            cam._choice = (0, cv2.CAP_DSHOW)
            cam._level = cap.auto_level
            return cap
        cam._open = fake_open
        with cam:
            deadline = time.monotonic() + 4.0
            while time.monotonic() < deadline and cap.exposure > -7:
                cam.read(0.1)
            cap.base = 60.0
            deadline = time.monotonic() + 3.5
            while time.monotonic() < deadline and cap.exposure < camera_mod.EXPOSURE_LONGEST:
                cam.read(0.1)
            time.sleep(1.0)       # and it does not go past 2^-5 s
            exposure = cap.exposure
        cap.exposure = exposure
    return cam, logs, 0


if __name__ == '__main__':
    unittest.main()
