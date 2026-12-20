import argparse
import json
from pathlib import Path
from .config import load_config


def add_camera_options(parser):
    parser.add_argument('--width', type=int, default=1280, help='Requested capture width; width/height 0 keeps native mode')
    parser.add_argument('--height', type=int, default=720)
    parser.add_argument('--fps', type=float, default=30, help='Requested FPS; 0 keeps native mode')
    parser.add_argument('--camera-rotation', type=int, choices=[0,90,180,270], default=0)


def camera_options(args):
    from .camera import CameraOptions
    return CameraOptions(args.width,args.height,args.fps,args.camera_rotation)


def main():
    parser = argparse.ArgumentParser(description="Fittory 로컬 동작 인식 AI")
    sub = parser.add_subparsers(dest="command", required=True)
    download = sub.add_parser("download-pose", help="공식 MediaPipe 관절 추출 모델 다운로드")
    download.add_argument("--output", default="models/pose_landmarker_lite.task")
    p = sub.add_parser("collect-ui", help="운동 선택·미리보기·촬영 시작/종료 버튼 화면 (카메라 자동 연결 없음)")
    p.add_argument("--data", default="data", help="운동별 하위 폴더를 담는 루트; 기존 collect --data와 다름")
    p.add_argument("--config-dir", default="configs")
    p.add_argument("--pose-model", default="models/pose_landmarker_lite.task")
    p.add_argument("--port", type=int, default=8764)
    p.add_argument("--open-browser", action="store_true", help="촬영 화면 자동 열기; 같은 프로젝트 서버는 재사용")
    p.add_argument("--check", action="store_true", help="설정 확인만 수행; 카메라·브라우저·서버 실행 없음")
    for name in ("collect", "label", "stats", "inspect", "split", "train"):
        p = sub.add_parser(name)
        p.add_argument("--config", default="configs/arm_raise.json")
        if name in ("collect", "label", "stats", "inspect", "split"):
            p.add_argument("--data", default="data/clips")
        if name == "collect":
            add_camera_options(p)
            p.add_argument("--participant", required=True)
            p.add_argument("--session", required=True)
            p.add_argument("--clip-id")
            p.add_argument("--context", help="촬영 조건 JSON 파일 (정답 라벨 아님)")
            p.add_argument("--camera", type=int, default=0)
            p.add_argument("--seconds", type=float, default=60)
            p.add_argument("--save-video", action="store_true")
            p.add_argument("--preview", action="store_true", help="녹화 전 미리보기; Space로 시작, Q로 취소")
            p.add_argument("--pose-model", default="models/pose_landmarker_lite.task")
        elif name == "label":
            p.add_argument("--port", type=int, default=8765)
        elif name == "split":
            p.add_argument("--output", default="splits/v1.json")
            p.add_argument("--mode", choices=["auto", "participant", "session"], default="auto")
            p.add_argument("--seed", type=int, default=42)
        elif name == "train":
            p.add_argument("--split", required=True)
            p.add_argument("--output", required=True)
            p.add_argument("--allow-synthetic", action="store_true")
            for flag, dtype in (("epochs", int), ("batch-size", int), ("learning-rate", float), ("patience", int), ("window-seconds", float)):
                p.add_argument("--" + flag, type=dtype)
    for command in ("prepare", "experiment"):
        p = sub.add_parser(command)
        p.add_argument("--config", default="configs/arm_raise.json")
        p.add_argument("--data", default="data/clips")
        if command == "prepare":
            p.add_argument("--split")
            p.add_argument("--output")
        else:
            p.add_argument("--output", required=True)
            p.add_argument("--mode", choices=["auto","participant","session"], default="auto")
            p.add_argument("--epochs", type=int)
            p.add_argument("--allow-synthetic", action="store_true")
            p.add_argument("--evaluate-test", action="store_true")
    p = sub.add_parser("import-video", help="로컬 영상 PTS 기반 관절 추출")
    p.add_argument("source")
    p.add_argument("--config", default="configs/arm_raise.json")
    p.add_argument("--data", default="data/clips")
    for field in ("participant", "session", "original-id"):
        p.add_argument("--" + field, required=True)
    p.add_argument("--clip-id")
    p.add_argument("--rotation", type=int, choices=[0,90,180,270], required=True, help="원본 픽셀에 적용할 시계 방향 회전; 메타데이터 자동 적용 없음")
    p.add_argument("--start", type=float, default=0.)
    p.add_argument("--end", type=float)
    p.add_argument("--save-video", action="store_true")
    p.add_argument("--synthetic", action="store_true")
    p.add_argument("--pose-model", default="models/pose_landmarker_lite.task")
    p = sub.add_parser("evaluate")
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--split", required=True)
    p.add_argument("--subset", choices=["val", "test"], default="test")
    p.add_argument("--output", required=True)
    p.add_argument("--allow-synthetic", action="store_true")
    p = sub.add_parser("serve-results", help="MOCK 또는 단일 스트림 JSONL replay 통신 시험")
    p.add_argument("--port", type=int, default=8766)
    p.add_argument("--seconds", type=float, default=30.)
    p.add_argument("--replay")
    p = sub.add_parser("realtime")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--checkpoint")
    source.add_argument("--baseline", action="store_true", help="Untrained rule demo for game integration; not posture assessment")
    p.add_argument("--config", default="configs/arm_raise.json", help="Used only with --baseline")
    p.add_argument("--headless", action="store_true", help="No OpenCV window; stop using Ctrl+C or --seconds")
    add_camera_options(p)
    p.add_argument("--pose-model", default="models/pose_landmarker_lite.task")
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--output", help="JSONL filename, omit for stdout")
    p.add_argument("--ws-port", type=int)
    p.add_argument("--timing-output", default="realtime_timing.json")
    p.add_argument("--seconds", type=float)
    p = sub.add_parser("smoke", help="합성 데이터로만 코드 경로 확인 (운동 인식 성능 아님)")
    p.add_argument("--output", default="smoke_artifacts")
    p.add_argument("--config", default="configs/arm_raise.json")
    args = parser.parse_args()
    try:
        config = load_config(args.config) if hasattr(args, "config") else None
        if args.command == "download-pose":
            import urllib.request
            import ssl
            import certifi
            from .pose import POSE_URL
            from .storage import digest, write_json
            path = Path(args.output)
            if path.exists():
                print(f"Already exists: {path} sha256={digest(path)}")
                return
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix(".download")
            with urllib.request.urlopen(POSE_URL, context=ssl.create_default_context(cafile=certifi.where()), timeout=60) as src, temporary.open("wb") as dst:
                import shutil
                shutil.copyfileobj(src, dst)
            temporary.replace(path)
            write_json(path.with_suffix(".source.json"), {"url": POSE_URL, "sha256": digest(path), "purpose": "pretrained landmark extraction only; not Jellygym exercise classifier"})
            print(path)
        elif args.command == "collect-ui":
            from .collector_ui import CaptureSession, serve
            if args.check:
                session = CaptureSession(args.data, args.config_dir, args.pose_model)
                for item in session.catalog():
                    print(f"{item['name']}: {item['data']}")
                print("수집 설정 확인 완료. 카메라·브라우저·서버 실행 없음.")
            else:
                serve(args.data, args.config_dir, args.pose_model, args.port, open_browser=args.open_browser)
        elif args.command == "collect":
            from .capture import collect
            from .storage import read_json
            context = read_json(args.context) if args.context else None
            collect(config, args.data, args.participant, args.session, args.pose_model, args.camera, args.seconds, args.save_video, args.clip_id, args.preview, context=context, camera_options=camera_options(args))
        elif args.command == "prepare":
            from .experiment import readiness
            from .storage import write_json
            report = readiness(args.data, config, args.split)
            if args.output:
                if Path(args.output).exists(): raise FileExistsError("Use a new readiness filename")
                write_json(args.output, report)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            if report["errors"]: parser.exit(2, "데이터 준비 필요: errors를 확인하세요.\n")
        elif args.command == "experiment":
            from .experiment import run_experiment
            if args.epochs is not None: config["training"]["epochs"] = args.epochs
            print(run_experiment(config, args.data, args.output, mode=args.mode,
                                 allow_synthetic=args.allow_synthetic, evaluate_test=args.evaluate_test))
        elif args.command == "import-video":
            from .import_video import import_video
            print(import_video(config, args.source, args.data, args.participant, args.session, args.original_id, args.pose_model,
                               clip_id=args.clip_id, rotation=args.rotation, start=args.start, end=args.end,
                               save_video=args.save_video, synthetic=args.synthetic))
        elif args.command == "label":
            from .labeling import serve
            serve(args.data, config, args.port)
        elif args.command == "inspect":
            from .review import inventory
            print(json.dumps(inventory(args.data, config), ensure_ascii=False, indent=2))
        elif args.command == "stats":
            from .dataset import collection_stats
            print(json.dumps(collection_stats(args.data, config), ensure_ascii=False, indent=2))
        elif args.command == "split":
            from .split import make_split
            if Path(args.output).exists():
                raise FileExistsError("Split already exists; use a new version filename")
            result = make_split(args.data, args.output, config, args.mode, args.seed)
            print(json.dumps({"mode": result["mode"], "claim": result["claim"], "clips": {k: len(v) for k, v in result["splits"].items()}}, indent=2))
        elif args.command == "train":
            from .train import train
            from .config import validate
            for key in ("epochs", "batch_size", "learning_rate", "patience"):
                if getattr(args, key) is not None:
                    config["training"][key] = getattr(args, key)
            if args.window_seconds is not None:
                config["preprocess"]["window_seconds"] = args.window_seconds
            print(train(validate(config), args.split, args.output, args.allow_synthetic))
        elif args.command == "evaluate":
            from .evaluate import evaluate
            evaluate(args.checkpoint, args.split, args.output, args.subset, args.allow_synthetic)
        elif args.command == "serve-results":
            from .transport import serve_results
            serve_results(args.port, args.seconds, args.replay)
        elif args.command == "realtime":
            from .realtime import run
            run(args.checkpoint, args.pose_model, args.camera, args.output, args.timing_output, args.seconds, ws_port=args.ws_port, baseline_config=config if args.baseline else None, camera_options=camera_options(args), headless=args.headless)
        elif args.command == "smoke":
            from .smoke import smoke
            smoke(config, args.output)
    except (ValueError, OSError, RuntimeError) as e:
        parser.exit(2, f"오류: {e}\n")


if __name__ == "__main__":
    main()
