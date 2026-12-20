"""jellygym/modelctl.py (언리얼이 보내는 "비워" 신호 받기, 12/09 결과 화면 설계 7-1 ②) — 진짜 UDP 로 시험한다.
Tools/vision 에서: python -m unittest discover -s tests"""
import os
import socket
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pythonosc.udp_client import SimpleUDPClient  # noqa: E402
from jellygym import modelctl  # noqa: E402


def wait_reset(ctl, sec=1.0):
    end = time.time() + sec
    while time.time() < end:
        if ctl.take_reset():
            return True
        time.sleep(0.01)
    return False


class ModelControlTest(unittest.TestCase):
    def test_reset_message_is_taken_once(self):
        ctl = modelctl.ModelControl(57101); self.addCleanup(ctl.close)
        self.assertTrue(ctl.ok)
        SimpleUDPClient('127.0.0.1', 57101).send_message(modelctl.RESET_ADDR, [])
        self.assertTrue(wait_reset(ctl)); self.assertFalse(ctl.take_reset())

    def test_other_addresses_are_ignored(self):
        ctl = modelctl.ModelControl(57102); self.addCleanup(ctl.close)
        SimpleUDPClient('127.0.0.1', 57102).send_message('/jelly/model/report', ['squat', 1, 1.0, 1.0, 1.0])
        self.assertFalse(wait_reset(ctl, 0.3))

    def test_busy_port_does_not_raise(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(('127.0.0.1', 57103)); self.addCleanup(s.close)
        ctl = modelctl.ModelControl(57103)
        self.assertFalse(ctl.ok); self.assertFalse(ctl.take_reset()); ctl.close()

    def test_shared_is_one_per_port(self):
        a = modelctl.ModelControl.shared(57104); b = modelctl.ModelControl.shared(57104)
        self.addCleanup(a.close)
        self.assertIs(a, b); self.assertTrue(a.ok)

    def test_addresses_and_port(self):
        self.assertEqual((modelctl.RESET_ADDR, modelctl.RESETOK_ADDR, modelctl.PORT), ('/jelly/model/reset', '/jelly/model/resetok', 7001))


if __name__ == '__main__':
    unittest.main()
