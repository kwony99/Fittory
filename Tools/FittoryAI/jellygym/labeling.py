"""Local-only annotation UI. No external assets, no automatic ground-truth labels."""
import json
import base64
import secrets
import shutil
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from .review import inventory, clip_summary
from .storage import load_clip, read_json, write_json, digest, validate_annotations
from .video_preview import VideoPreview


def make_server(root, config, port=8765):
    root = Path(root).resolve()
    clips = sorted(p.parent for p in root.glob("*/meta.json"))
    token = secrets.token_urlsafe(24)
    preview = VideoPreview()

    class ReviewServer(HTTPServer):
        def server_close(self):
            preview.close()
            super().server_close()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def send(self, value, status=200, mime="application/json; charset=utf-8"):
            body = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def route(self):
            host = self.headers.get("Host", "")
            if host not in (f"localhost:{self.server.server_port}", f"127.0.0.1:{self.server.server_port}"):
                raise ValueError("Local host only")
            url = urlparse(self.path)
            query = parse_qs(url.query)
            return url.path, query

        def selected(self, query):
            i = int(query["index"][0])
            if not 0 <= i < len(clips):
                raise ValueError("Invalid clip index")
            return clips[i]

        def do_GET(self):
            try:
                route, query = self.route()
                if route == "/":
                    html = Path(__file__).with_name("label.html").read_text().replace("__TOKEN__", token)
                    self.send(html.encode(), mime="text/html; charset=utf-8")
                elif route == "/playback.js":
                    self.send(Path(__file__).with_name("playback.js").read_bytes(), mime="text/javascript; charset=utf-8")
                elif route == "/api/clips":
                    # Append new captures without changing indices in open review tabs.
                    clips.extend(p.parent for p in sorted(root.glob("*/meta.json")) if p.parent not in clips)
                    self.send({"labels": config["labels"], "exercise": config["exercise"], "collection": config.get("collection", {}), "clips": [{"index": i, **read_json(p / "meta.json"), "quality": clip_summary(p, config)} for i, p in enumerate(clips)]})
                elif route == "/api/quality":
                    self.send(inventory(root, config))
                elif route == "/api/clip":
                    clip = self.selected(query)
                    meta, frames, ann = load_clip(clip, config)
                    self.send({"meta": meta, "frames": frames, "annotations": ann, "revision": digest(clip / "annotations.json"), "quality": clip_summary(clip, config)})
                elif route in ("/api/frame", "/api/frames"):
                    clip = self.selected(query)
                    meta = read_json(clip / "meta.json")
                    video = (clip / (meta.get("video_file") or "__missing__")).resolve()
                    if not video.is_relative_to(clip.resolve()) or not video.is_file():
                        raise ValueError("No saved video")
                    index = int(query["frame"][0])
                    if not 0 <= index < meta["frame_count"]:
                        raise ValueError("Invalid video frame")
                    if route == "/api/frame":
                        self.send(preview.frame(video, index), mime="image/jpeg")
                    else:
                        count = int(query.get("count", [12])[0])
                        if not 1 <= count <= 12:
                            raise ValueError("Preview batch must contain 1..12 frames")
                        self.send({"frames": [{"index": i, "jpeg": base64.b64encode(preview.frame(video, i)).decode()}
                                              for i in range(index, min(index+count, meta["frame_count"]))]})
                else:
                    self.send({"error": "Not found"}, 404)
            except (ValueError, KeyError, IndexError, OSError) as e:
                self.send({"error": str(e)}, 400)

        def do_POST(self):
            try:
                route, query = self.route()
                if route != "/api/annotations" or self.headers.get("X-Jellygym-Token") != token:
                    return self.send({"error": "Forbidden"}, 403)
                length = int(self.headers.get("Content-Length", 0))
                if not 0 < length < 2_000_000:
                    raise ValueError("Invalid request size")
                payload = json.loads(self.rfile.read(length))
                clip = self.selected(query)
                if payload["revision"] != digest(clip / "annotations.json"):
                    return self.send({"error": "주석이 다른 창에서 변경됐습니다. 새로고침 후 다시 편집하세요."}, 409)
                meta = read_json(clip / "meta.json")
                ann = validate_annotations(payload["annotations"], config["labels"], meta["duration_s"])
                backup = clip / "annotation_history" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f") + ".json")
                backup.parent.mkdir(exist_ok=True)
                shutil.copyfile(clip / "annotations.json", backup)
                write_json(clip / "annotations.json", ann)
                self.send({"ok": True, "revision": digest(clip / "annotations.json"), "quality": clip_summary(clip, config)})
            except (ValueError, KeyError, IndexError, OSError, TypeError) as e:
                self.send({"error": str(e)}, 400)

    return ReviewServer(("127.0.0.1", port), Handler)


def serve(root, config, port=8765):
    server = make_server(root, config, port)
    print(f"라벨링: http://127.0.0.1:{server.server_port} (로컬 전용, Ctrl+C 종료)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
