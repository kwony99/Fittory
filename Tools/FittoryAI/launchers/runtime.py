"""VS Code ▷ 또는 python3 start_quality_camera.py: 웹캠 스쿼트 매회 자동 판정.

서서 준비하면 자동으로 동작 구간을 감지한다. 기존 버튼 촬영은 --mode manual.
"""
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys


def main(module="jellygym.quality_camera", defaults=()):
    root = Path(__file__).resolve().parents[1]
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        raise SystemExit("프로젝트 .venv가 없습니다. README 설치 안내를 확인하세요.")
    runner = [str(python)]
    if platform.system() == "Darwin" and subprocess.run(
            ["/usr/bin/arch", "-arm64", "/usr/bin/true"], capture_output=True).returncode == 0:
        runner = ["/usr/bin/arch", "-arm64", *runner]
    child = subprocess.Popen([*runner, "-m", module, *defaults, *sys.argv[1:]], cwd=root)
    previous = signal.getsignal(signal.SIGTERM)

    def stop(signum=None, frame=None):
        if child.poll() is None:
            child.send_signal(signal.SIGINT)

    signal.signal(signal.SIGTERM, stop)
    try:
        try:
            return child.wait()
        except KeyboardInterrupt:
            stop()
            return child.wait()
    finally:
        signal.signal(signal.SIGTERM, previous)


if __name__ == "__main__":
    raise SystemExit(main())
