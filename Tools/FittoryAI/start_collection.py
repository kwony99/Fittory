"""Fittory 데이터 수집: 브라우저에서 촬영 시작·종료·정답 검토를 진행합니다.

카메라는 연결 버튼을 눌러야 켜집니다. 새 자료는 data/collection에 저장합니다.
"""
from launchers.runtime import main

if __name__ == "__main__":
    raise SystemExit(main("jellygym", ("collect-ui", "--data", "data/collection", "--open-browser")))
