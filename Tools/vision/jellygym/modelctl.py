"""언리얼이 보내는 "비워" 신호 받기 (2026-12-09, 결과 화면 설계 Docs/AI_Handoff/specs/2026-12-09-result-report-design.md 7-1 ②).

메인 스테이지 달리기가 시작될 때 언리얼 (BP_GameManager.ResetModel) 이 127.0.0.1:7001 로 /jelly/model/reset 을 보낸다.
runner_pose.py 가 프레임마다 take_reset() 을 보고, True 면 모델 점수 (fittory_gate.ModelGate.reset) 를 비우고
7000 으로 /jelly/model/resetok 1 을 답한다 → 언리얼은 그 뒤에 오는 /jelly/model/report 만 이번 판 점수로 받는다.
같은 Play 안에서는 파이썬 한 프로세스가 L_Home 훈련 · 메인 · 다시 플레이를 모두 보므로, 판마다 비워야 앞 판 점수가 안 섞인다.

- 받는 일은 데몬 스레드 (python-osc 서버), 비우는 일은 runner_pose 메인 루프 = 게이트를 두 스레드가 같이 만지지 않음
- 포트를 못 열면 한 줄 찍고 꺼진 채로 (ok=False). 게임은 그대로, 언리얼은 확인 답이 없어 점수를 "—" 로 둠
- shared(): 같은 프로세스 · 같은 포트면 같은 객체. runner_pose.py 가 오류로 다시 켜져도 (managed_runtime 의 runpy)
  앞 실행의 스레드가 포트를 쥐고 있어 새로 못 여는 일이 없게
cv2 · numpy 없음 (테스트: tests/test_modelctl.py).
"""
import threading

RESET_ADDR = '/jelly/model/reset'
RESETOK_ADDR = '/jelly/model/resetok'
PORT = 7001

_SHARED = {}
_SHARED_LOCK = threading.Lock()


class ModelControl:
    def __init__(self, port=PORT):
        self.port = port
        self.ok = False
        self._event = threading.Event()
        self._server = None
        try:
            from pythonosc.dispatcher import Dispatcher
            from pythonosc.osc_server import ThreadingOSCUDPServer
            d = Dispatcher()
            d.map(RESET_ADDR, lambda *_: self._event.set())
            self._server = ThreadingOSCUDPServer(('127.0.0.1', port), d)
            threading.Thread(target=self._server.serve_forever, name='model-control', daemon=True).start()
            self.ok = True
        except Exception as e:
            print(f'[modelctl] port {port} busy: {e}', flush=True)

    def take_reset(self):
        """새 reset 이 왔으면 한 번만 True."""
        if self._event.is_set():
            self._event.clear()
            return True
        return False

    def close(self):
        if self._server is not None:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
            self._server = None
        self.ok = False
        with _SHARED_LOCK:
            if _SHARED.get(self.port) is self:
                del _SHARED[self.port]

    @classmethod
    def shared(cls, port=PORT):
        """같은 프로세스 · 같은 포트면 같은 객체 (runner_pose.py 가 다시 켜져도 포트를 다시 열지 않음)."""
        with _SHARED_LOCK:
            c = _SHARED.get(port)
            if c is None or not c.ok:
                c = cls(port)
                _SHARED[port] = c
            return c
