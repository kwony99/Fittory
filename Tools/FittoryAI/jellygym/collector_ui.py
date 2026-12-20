"""Local button-driven capture. Merely opening this server never opens a camera."""
import errno
import json
import math
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .config import load_config
from .storage import read_json, safe_id

# Keep legacy arm clips in place. Exercise roots must never be mixed for training.
PROFILES = {"squat": ("squat.json", "squat_clips"), "lunge": ("lunge.json", "lunge_clips"),
            "arm_raise": ("arm_raise.json", "clips")}


class CaptureSession:
    def __init__(self, root="data", config_dir="configs", pose_model="models/pose_landmarker_lite.task", collector=None):
        self.root, self.config_dir, self.pose_model = Path(root), Path(config_dir), pose_model
        self.configs = {key: load_config(self.config_dir / names[0]) for key, names in PROFILES.items()}
        self.collector = collector
        self.lock = threading.RLock()
        self.worker = None
        self.state = "idle"
        self.command = None
        self.jpeg = None
        self.elapsed = 0.
        self.last_seen = time.monotonic()
        self.stop_reason = "user_stop"
        self.result = None
        self.error = None
        self.selection = None
        self.reviewers = {}
        self.diagnostics = None

    def catalog(self):
        return [{"id": key, "exercise": cfg["exercise"], **cfg["collection"],
                 "data": str(self.root / PROFILES[key][1]), "config": str(self.config_dir / PROFILES[key][0])}
                for key, cfg in self.configs.items()]

    def identity(self):
        return {"service": "jellygym-collector", "ui_version": 4,
                "root": str(self.root.resolve()), "config_dir": str(self.config_dir.resolve()),
                "pose_model": str(Path(self.pose_model).resolve())}

    def snapshot(self):
        with self.lock:
            self.last_seen = time.monotonic()
            return {"state": self.state, "elapsed": self.elapsed, "selection": self.selection,
                    "result": self.result, "error": self.error,
                    "image": None, "preview_available": self.jpeg is not None,
                    "diagnostics": self.diagnostics}

    def update_diagnostics(self, value):
        with self.lock:
            self.diagnostics = value

    def connect(self, payload):
        key = payload["exercise"]
        if key not in self.configs:
            raise ValueError("지원하지 않는 운동입니다")
        participant, session = safe_id(payload["participant"]), safe_id(payload["session"])
        seconds = float(payload.get("seconds", 60))
        camera = payload.get("camera", 0)
        save_video = payload.get("save_video", False)
        from .camera import CameraOptions
        from dataclasses import asdict
        options = CameraOptions(**payload.get("camera_options", {}))
        from .collection import validate_context
        context = validate_context(payload.get("context", {}))
        if key != "lunge" and context.get("front_leg", "unspecified") != "unspecified":
            raise ValueError("앞발 선택은 제자리 런지에만 사용하세요")
        if not math.isfinite(seconds) or not 1 <= seconds <= 3600:
            raise ValueError("최대 촬영 시간은 1~3600초입니다")
        if type(camera) is not int or camera < 0 or type(save_video) is not bool:
            raise ValueError("카메라 번호 또는 영상 저장 옵션을 확인하세요")
        with self.lock:
            if self.worker and self.worker.is_alive():
                raise ValueError("현재 카메라를 종료한 뒤 새 촬영을 준비하세요")
            self.selection = {"exercise": key, "participant": participant, "session": session,
                              "seconds": seconds, "camera": camera, "save_video": save_video,
                              "camera_options": asdict(options), "context": context}
            self.state, self.command, self.result, self.error = "connecting", None, None, None
            self.jpeg, self.elapsed = None, 0.
            self.diagnostics = None
            self.stop_reason = "user_stop"
            self.last_seen = time.monotonic()
            self.worker = threading.Thread(target=self._run, args=(dict(self.selection),), daemon=True)
            self.worker.start()

    def _run(self, selection):
        try:
            if self.collector is None:
                from .capture import collect
                collector = collect
            else:
                collector = self.collector
            key = selection["exercise"]
            from .camera import CameraOptions
            path = collector(self.configs[key], self.root / PROFILES[key][1], selection["participant"],
                             selection["session"], self.pose_model, camera=selection["camera"],
                             seconds=selection["seconds"], save_video=selection["save_video"],
                             preview=True, control=self, context=selection['context'],
                             camera_options=CameraOptions(**selection['camera_options']))
            with self.lock:
                self.jpeg = None  # Camera is closed; don't present a stale picture as live.
                if path is None:
                    self.state = "cancelled"
                else:
                    meta = read_json(Path(path) / "meta.json")
                    self.result = {"path": str(path), "meta": meta}
                    self.state = "saved" if meta["completed"] else "error"
                    if not meta["completed"]:
                        self.error = "유효한 촬영이 완료되지 않았습니다. 부분 파일은 보존됩니다."
        except Exception as exc:
            with self.lock:
                self.state, self.error, self.jpeg = "error", str(exc), None

    def action(self, action):
        with self.lock:
            self.last_seen = time.monotonic()
            if action == "start" and self.state == "preview":
                self.command, self.state = "start", "starting"
            elif action == "stop" and self.state in ("connecting", "preview", "starting", "recording"):
                self.command, self.state = "stop", "stopping"
                self.stop_reason = "user_stop"
            else:
                raise ValueError("현재 상태에서는 실행할 수 없는 버튼입니다")

    def should_stop(self):
        with self.lock:
            if time.monotonic() - self.last_seen > 15:
                self.command, self.state = "stop", "stopping"
                self.stop_reason = "browser_disconnected"
            return self.command == "stop"

    def present(self, image, stage, elapsed):
        import cv2
        # This image is an in-memory preview only; capture.py writes the original
        # selected frame before overlays, never this reduced JPEG.
        scale = min(1., 900 / image.shape[1])
        if scale < 1:
            image = cv2.resize(image, (round(image.shape[1]*scale), round(image.shape[0]*scale)))
        ok, jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 75])
        with self.lock:
            if self.should_stop():
                return "stop"
            if ok:
                self.jpeg = jpeg.tobytes()
            self.elapsed = elapsed
            if stage == "preview" and self.command == "start":
                self.command = None
                self.state = "starting"
                return "start"
            self.state = stage
        return None

    def review(self, key):
        if key not in self.configs:
            raise ValueError("지원하지 않는 운동입니다")
        if self.worker and self.worker.is_alive():
            raise ValueError("촬영을 종료한 뒤 라벨 화면을 여세요")
        if key not in self.reviewers:
            from .labeling import make_server
            server = make_server(self.root / PROFILES[key][1], self.configs[key], 0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.reviewers[key] = (server, thread)
        return f"http://127.0.0.1:{self.reviewers[key][0].server_port}"

    def close(self):
        with self.lock:
            self.command = "stop"
            self.stop_reason = "server_shutdown"
        if self.worker:
            self.worker.join(timeout=10)
        for server, thread in self.reviewers.values():
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


def make_server(session, port=8764):
    token = secrets.token_urlsafe(24)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, obj, code=200, mime="application/json; charset=utf-8"):
            body = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False, allow_nan=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def local(self):
            if self.headers.get("Host") not in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"):
                raise ValueError("Local host only")

        def do_GET(self):
            try:
                self.local()
                if self.path == "/":
                    self.send(Path(__file__).with_name("collect.html").read_text().replace("__TOKEN__", token).encode(), mime="text/html; charset=utf-8")
                elif self.path == "/api/catalog":
                    self.send(session.catalog())
                elif self.path == "/api/identity":
                    self.send(session.identity())
                elif self.path == "/api/status":
                    self.send(session.snapshot())
                elif self.path == "/api/preview":
                    with session.lock:
                        jpeg = session.jpeg
                    self.send(jpeg or b"", 200 if jpeg else 204, mime="image/jpeg")
                else:
                    self.send({"error": "Not found"}, 404)
            except (ValueError, OSError) as exc:
                self.send({"error": str(exc)}, 400)

        def do_POST(self):
            try:
                self.local()
                if self.headers.get("X-Jellygym-Token") != token:
                    return self.send({"error": "Forbidden"}, 403)
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size < 8192:
                    raise ValueError("Invalid request size")
                payload = json.loads(self.rfile.read(size))
                if self.path == "/api/connect":
                    session.connect(payload)
                elif self.path == "/api/start":
                    session.action("start")
                elif self.path == "/api/stop":
                    session.action("stop")
                elif self.path == "/api/review":
                    return self.send({"url": session.review(payload["exercise"])})
                else:
                    return self.send({"error": "Not found"}, 404)
                self.send({"ok": True})
            except (ValueError, KeyError, TypeError, OSError) as exc:
                self.send({"error": str(exc)}, 400)

    return HTTPServer(("127.0.0.1", port), Handler)


def open_page(url):
    import webbrowser
    try:
        if not webbrowser.open(url, new=2):
            print(f"브라우저를 자동으로 열지 못했습니다. 주소를 직접 여세요: {url}", flush=True)
    except Exception as exc:
        print(f"브라우저 열기 실패 ({exc}). 직접 열기: {url}", flush=True)


def matching_server(url, identity):
    from urllib.request import build_opener, ProxyHandler
    try:
        # Loopback must not be sent to an environment-configured proxy.
        with build_opener(ProxyHandler({})).open(url + "/api/identity", timeout=1) as response:
            return json.loads(response.read(8192)) == identity
    except (OSError, ValueError):
        return False


def serve(root="data", config_dir="configs", pose_model="models/pose_landmarker_lite.task", port=8764, open_browser=False):
    session = CaptureSession(root, config_dir, pose_model)
    try:
        server = make_server(session, port)
    except OSError as exc:
        if not open_browser or exc.errno != errno.EADDRINUSE:
            raise
        existing = f"http://127.0.0.1:{port}"
        if matching_server(existing, session.identity()):
            print(f"이미 실행 중인 같은 프로젝트의 촬영 화면을 엽니다: {existing}", flush=True)
            open_page(existing)
            return
        # An older or unrelated server must not be killed or silently reused.
        server = make_server(session, 0)
        print(f"{port} 포트를 다른 서버가 사용 중이므로 새 포트를 사용합니다.", flush=True)
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"촬영 화면: {url} — 카메라는 연결 버튼을 누를 때만 켜집니다. Ctrl+C 종료.", flush=True)
    if open_browser:
        threading.Thread(target=open_page, args=(url,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        session.close()
        server.server_close()
