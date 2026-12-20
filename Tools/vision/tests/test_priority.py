"""웹캠 프로그램 우선순위 (12/10 사용자: 게임 후반 · 보스에서 카메라가 끊기고 로딩)
측정 (claude_tools/pie_cam_load_test.py): Play 중 PC 전체 CPU 70~94 %, 보스 장면에서 웹캠이 초당 30 -> 20 장, 인식 20 -> 36 ms.
언리얼과 같은 '보통' 우선순위라 웹캠 읽기가 밀림 -> runner_pose.py 프로세스는 '보통 이상', 웹캠 읽기 스레드는 '가장 높음'.
Tools/vision 에서: python -m unittest discover -s tests"""
import os
import sys
import types
import unittest

VISION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, VISION)

from jellygym import priority  # noqa: E402


class FakeFn:
    """A kernel32 function: records calls; restype / argtypes can be set like on a real ctypes function."""

    def __init__(self, k32, name, ret):
        self.k32, self.name, self.ret = k32, name, ret
        self.restype = None
        self.argtypes = None

    def __call__(self, *a):
        self.k32.calls.append((self.name,) + a)
        return self.ret


class FakeKernel32:
    def __init__(self):
        self.calls = []
        self.GetCurrentProcess = FakeFn(self, 'proc', 'proc')
        self.GetCurrentThread = FakeFn(self, 'thread', 'thread')
        self.SetPriorityClass = FakeFn(self, 'class', 1)
        self.SetThreadPriority = FakeFn(self, 'threadprio', 1)


class PriorityTest(unittest.TestCase):
    def setUp(self):
        self.k32 = FakeKernel32()
        fake = types.SimpleNamespace(windll=types.SimpleNamespace(kernel32=self.k32))
        self._old = (priority.sys.platform, priority._ctypes)
        priority.sys.platform = 'win32'
        priority._ctypes = lambda: fake
        os.environ.pop('JELLY_PRIORITY', None)

    def tearDown(self):
        priority.sys.platform, priority._ctypes = self._old
        os.environ.pop('JELLY_PRIORITY', None)

    def test_process_above_normal(self):
        self.assertTrue(priority.raise_process(log=lambda t: None))
        self.assertIn(('class', 'proc', 0x00008000), self.k32.calls)
        # 12/10 17:41 Play: 'priority: could not raise' - without restype the pseudo handle -1 became 0xFFFFFFFF on 64-bit
        from ctypes import wintypes
        self.assertIs(self.k32.GetCurrentProcess.restype, wintypes.HANDLE)
        self.assertEqual(self.k32.SetPriorityClass.argtypes, [wintypes.HANDLE, wintypes.DWORD])

    def test_reader_thread_highest(self):
        self.assertTrue(priority.raise_thread(log=lambda t: None))
        self.assertIn(('threadprio', 'thread', 2), self.k32.calls)
        from ctypes import wintypes
        self.assertIs(self.k32.GetCurrentThread.restype, wintypes.HANDLE)
        self.assertEqual(self.k32.SetThreadPriority.argtypes, [wintypes.HANDLE, wintypes.INT])

    def test_can_be_turned_off(self):
        os.environ['JELLY_PRIORITY'] = 'normal'
        self.assertFalse(priority.raise_process(log=lambda t: None))
        self.assertFalse(priority.raise_thread(log=lambda t: None))
        self.assertEqual(self.k32.calls, [])

    def test_not_windows_does_nothing(self):
        priority.sys.platform = 'linux'
        self.assertFalse(priority.raise_process(log=lambda t: None))
        self.assertEqual(self.k32.calls, [])


class WiringTest(unittest.TestCase):
    def test_runner_raises_before_camera(self):
        with open(os.path.join(VISION, 'runner_pose.py'), encoding='utf-8') as f:
            src = f.read()
        self.assertIn('from jellygym.priority import raise_process', src)
        self.assertLess(src.index('raise_process()'), src.index('cam = Camera(640, 480)'))

    def test_camera_thread_raises(self):
        with open(os.path.join(VISION, 'jellygym', 'camera.py'), encoding='utf-8') as f:
            src = f.read()
        i = src.index('    def _run(self):')
        self.assertIn('raise_thread(', src[i:i + 400])


if __name__ == '__main__':
    unittest.main()
