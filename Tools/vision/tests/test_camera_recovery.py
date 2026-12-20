"""웹캠이 잠깐 끊길 때 (12/10 사용자: 게임 중 가끔 검은 화면 + "카메라 준비 중")
 - camera.Camera 가 끊김을 빨리 알아채고 다시 연다 (STALL_SEC)
 - camfeed.CamFeed.hold 가 다시 여는 동안 마지막 화면을 어둡게 + 도는 표시로 계속 보내서 언리얼 패널이 검게 안 됨
 - runner_pose.py 가 새 화면이 없을 때 feed.hold() 를 부름
Tools/vision 에서: python -m unittest discover -s tests"""
import mmap
import os
import sys
import threading
import time
import unittest

import numpy as np

VISION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, VISION)

from jellygym import camera as camera_mod      # noqa: E402
from jellygym import camfeed as camfeed_mod    # noqa: E402


class FakeCap:
    """Gives pictures at 30/s until `stop_after` seconds, then read() fails at once (like the Media Foundation stall)."""

    def __init__(self, stop_after=None):
        self.t0 = time.monotonic()
        self.stop_after = stop_after
        self.stalled_at = None

    def read(self):
        time.sleep(1 / 30)
        if self.stop_after is not None and time.monotonic() - self.t0 >= self.stop_after:
            if self.stalled_at is None:
                self.stalled_at = time.monotonic()
            return False, None
        return True, np.full((480, 640, 3), 120, np.uint8)

    def get(self, prop):
        return 640 if prop == 3 else 480

    def release(self):
        pass


class OneSlowCap(FakeCap):
    """At `slow_at` s one read takes `slow_sec` and returns the old picture (DirectShow hiccup); repeat=True keeps doing it."""

    def __init__(self, slow_at, slow_sec, repeat=False):
        super().__init__()
        self.slow_at, self.slow_sec, self.repeat = slow_at, slow_sec, repeat
        self.done = False
        self.slow_started = None

    def read(self):
        if (not self.done or self.repeat) and time.monotonic() - self.t0 >= self.slow_at:
            self.done = True
            if self.slow_started is None:
                self.slow_started = time.monotonic()
            time.sleep(self.slow_sec)
            return True, np.full((480, 640, 3), 120, np.uint8)
        return super().read()


class CameraStallTest(unittest.TestCase):
    def test_stall_noticed_within_a_second(self):
        logs = []
        cam = camera_mod.Camera(640, 480, log=lambda text: logs.append((time.monotonic(), text)))
        first = FakeCap(stop_after=0.4)
        caps = iter([first, FakeCap()])
        cam._open = lambda: next(caps)
        cam._choice = (0, 1400)
        with cam:
            deadline = time.monotonic() + 4.0
            while time.monotonic() < deadline and not any('closing and opening' in t for _, t in logs):
                time.sleep(0.02)
        drops = [t0 for t0, t in logs if 'closing and opening' in t]
        self.assertTrue(drops, logs)
        self.assertIsNotNone(first.stalled_at)
        # the last good picture came about 1/30 s before the first failed read
        self.assertLess(drops[0] - first.stalled_at, 1.0)

    def test_one_slow_read_is_not_a_drop(self):
        # 12/10 17:20 사용자 Play: DirectShow 가 10초쯤마다 한 번 1초 걸려 옛 화면을 줌 -> 0.8초 규칙이 끊김으로 쳐서
        # 5초 걸리는 Media Foundation 으로 갈아탐 (52초에 5번). 한 번은 그냥 넘김
        logs = []
        cam = camera_mod.Camera(640, 480, log=lambda text: logs.append((time.monotonic(), text)))
        caps = iter([OneSlowCap(slow_at=0.4, slow_sec=1.0), FakeCap()])
        cam._open = lambda: next(caps)
        cam._choice = (0, 700)
        with cam:
            time.sleep(2.5)
        self.assertFalse([t for _, t in logs if 'closing and opening' in t], logs)

    def test_slow_reads_in_a_row_are_a_drop(self):
        logs = []
        cam = camera_mod.Camera(640, 480, log=lambda text: logs.append((time.monotonic(), text)))
        first = OneSlowCap(slow_at=0.3, slow_sec=1.0, repeat=True)
        caps = iter([first, FakeCap()])
        cam._open = lambda: next(caps)
        cam._choice = (0, 700)
        with cam:
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline and not any('closing and opening' in t for _, t in logs):
                time.sleep(0.02)
        drops = [t0 for t0, t in logs if 'closing and opening' in t]
        self.assertTrue(drops, logs)
        self.assertLess(drops[0] - first.slow_started, 2.6)

    def test_reopen_prefers_media_foundation(self):
        # 12/10 17:30 은 DirectShow 를 먼저 다시 열었지만 (1.5초에 열림), 18:30 시험: DirectShow 는 웹캠만 돌려도 200초에
        # 1번, 게임 중엔 노출을 고정해도 7~13초마다 멈춤 / Media Foundation 은 웹캠만 400초 0번 -> 어느 쪽이 끊겼든 MF 먼저
        cam = camera_mod.Camera(640, 480, log=lambda text: None)
        cam._level = 120.0
        cam._choice = (0, camera_mod.cv2.CAP_DSHOW)
        plan, _ = cam._plan()
        self.assertEqual(plan[0][:2], (0, camera_mod.cv2.CAP_MSMF))
        self.assertIn((0, camera_mod.cv2.CAP_DSHOW), [item[:2] for item in plan])
        cam._choice = (0, camera_mod.cv2.CAP_MSMF)
        plan, _ = cam._plan()
        self.assertEqual(plan[0][:2], (0, camera_mod.cv2.CAP_MSMF))

    def test_normal_reads_are_not_a_stall(self):
        self.assertGreaterEqual(camera_mod.STALL_SEC, 0.5)    # 30 fps reads (slowest seen 94 ms) never trigger it


class _FeedCase(unittest.TestCase):
    def make_feed(self):
        real = mmap.mmap

        def fake_mmap(fileno, length, tagname=None, **kw):
            return real(-1, length)
        camfeed_mod.mmap.mmap = fake_mmap
        try:
            feed = camfeed_mod.CamFeed()
        finally:
            camfeed_mod.mmap.mmap = real
        return feed

    @staticmethod
    def seq(feed):
        import struct
        return struct.unpack_from('<Q', feed.mm, 32)[0]

    @staticmethod
    def slot_pixels(feed):
        import struct
        slot = struct.unpack_from('<I', feed.mm, 40)[0]
        return feed.pixels[slot]


class FeedHoldTest(_FeedCase):
    def test_nothing_to_hold_before_the_first_picture(self):
        feed = self.make_feed()
        self.assertFalse(feed.hold(time.time() + 5))
        self.assertEqual(self.seq(feed), 0)

    def test_holds_the_last_picture(self):
        feed = self.make_feed()
        frame = np.full((480, 640, 3), 180, np.uint8)
        feed.publish(frame.copy(), None, camfeed_mod.TRACKING)
        s1 = self.seq(feed)
        bright = float(self.slot_pixels(feed)[..., :3].mean())
        t = time.time()
        self.assertFalse(feed.hold(t + 0.1))                  # a short gap: nothing (the camera is just between pictures)
        self.assertTrue(feed.hold(t + camfeed_mod.HOLD_AFTER + 0.05))
        self.assertEqual(self.seq(feed), s1 + 1)              # Unreal sees a new picture -> the panel stays live
        # 12/10 17:20 사용자: "3번에 한번은 로딩이 뜨면서 카메라 화면이 잠시 멈춰" -> a short gap is the same picture, no mark
        self.assertAlmostEqual(float(self.slot_pixels(feed)[..., :3].mean()), bright, delta=1.0)
        self.assertFalse(feed.hold(t + camfeed_mod.HOLD_AFTER + 0.08))   # at most every 0.1 s
        self.assertTrue(feed.hold(t + camfeed_mod.HOLD_AFTER + 0.2))
        self.assertLess(camfeed_mod.HOLD_AFTER, 1.0)          # earlier than Unreal's StaleSeconds (1.0 s)
        # a real reconnect (longer than a DirectShow hiccup): dimmed with the turning mark
        self.assertTrue(feed.hold(t + camfeed_mod.HOLD_SPIN_AFTER + 0.05))
        self.assertLess(float(self.slot_pixels(feed)[..., :3].mean()), bright * 0.75)
        self.assertGreater(camfeed_mod.HOLD_SPIN_AFTER, 1.1)  # a 1 s slow read never shows the mark

    def test_held_picture_does_not_get_darker_each_time(self):
        feed = self.make_feed()
        feed.publish(np.full((480, 640, 3), 180, np.uint8), None, camfeed_mod.TRACKING)
        t = time.time() + camfeed_mod.HOLD_SPIN_AFTER
        feed.hold(t + 0.05)
        a = float(self.slot_pixels(feed)[..., :3].mean())
        for k in range(10):
            feed.hold(t + 0.2 * (k + 2))
        b = float(self.slot_pixels(feed)[..., :3].mean())
        self.assertAlmostEqual(a, b, delta=6.0)

    def test_new_picture_ends_the_hold(self):
        feed = self.make_feed()
        feed.publish(np.full((480, 640, 3), 180, np.uint8), None, camfeed_mod.TRACKING)
        feed.hold(time.time() + camfeed_mod.HOLD_AFTER + 0.05)
        feed.publish(np.full((480, 640, 3), 180, np.uint8), None, camfeed_mod.TRACKING)
        self.assertGreater(float(self.slot_pixels(feed)[..., :3].mean()), 170)


class RunnerHoldWiringTest(unittest.TestCase):
    def test_runner_holds_while_waiting(self):
        with open(os.path.join(VISION, 'runner_pose.py'), encoding='utf-8') as f:
            src = f.read()
        i = src.index('        if frame is None:\n')
        j = src.index('            continue\n', i)
        block = src[i:j]
        self.assertIn('feed.heartbeat()', block)
        self.assertIn('feed.hold()', block)


if __name__ == '__main__':
    unittest.main()
