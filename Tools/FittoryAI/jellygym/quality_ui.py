"""Action-first feedback for the free squat camera, independent of game policy."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def guidance(detector, korean=True):
    """Describe the actual detector gate, not an inferred exercise-quality issue."""
    def words(ko, en):
        return ko if korean else en

    if detector.state == "paused":
        return 0, words("일시정지 중입니다", "Paused"), words(
            "아래 [다시 시작]을 누르면 준비부터 시작합니다.", "Click Resume to prepare again.")
    if detector.observation in ("camera_gap", "invalid_time", "dimensions", "position_changed", "rep_timeout", "small_motion", "visibility"):
        return 0, words("다시 서서 준비해 주세요", "Stand to prepare again"), words(
            detector.notice or "전신이 보이게 서 주세요.", "Tracking interrupted. Stand still in view.")
    if detector.observation == "position_unstable":
        return 0, words("발 위치를 확인하고 있어요", "Checking foot position"), words(
            "카메라를 고정하고 같은 자리에서 움직여 주세요.", "Keep the camera fixed and stay in place.")
    if detector.missing:
        return 0, words("몸이 보이도록 맞춰 주세요", "Move into camera view"), words(
            "오른쪽에서 안 보이는 부위를 확인하세요. 발끝까지 화면에 넣어 주세요.",
            "Check missing joints on the right. Include your feet.")
    if detector.state == "calibrating":
        if detector.observation == "stand_straight":
            return 0, words("먼저 무릎을 펴고 서 주세요", "Stand with knees straight"), words(
                "아직 서 있는 자세를 확인하지 못했습니다. 양쪽 다리가 보이게 서 주세요.",
                "Standing pose not confirmed. Keep both legs visible.")
        if detector.observation == "geometry":
            return 0, words("카메라 구도를 맞춰 주세요", "Adjust the camera view"), words(
                "몸의 방향을 확인하지 못했습니다. 카메라를 세우고 전신을 보여 주세요.",
                "Cannot measure this pose. Keep the camera upright.")
        if detector.observation == "unstable":
            return 0, words("잠깐 멈춰 서 주세요", "Hold still briefly"), words(
                "기준 위치가 흔들립니다. 카메라를 고정하고 약 1초 가만히 서 주세요.",
                "Reference is moving. Fix the camera and stand still for 1 second.")
        return 0, words("그대로 약 1초 서 계세요", "Stand still for 1 second"), words(
            "서 있는 기준을 잡는 중입니다. 준비 막대가 채워지면 시작하세요.",
            "Setting your standing reference. Wait for the preparation bar.")
    if detector.state == "ready":
        return 1, words("준비 완료! 천천히 앉아 주세요", "Ready! Squat down slowly"), words(
            "버튼 없이 시작합니다. 앉았다가 다시 서면 한 번의 동작이 끝납니다.",
            "No button needed. Squat down, then return to standing.")
    if detector.return_since is not None:
        return 3, words("선 채로 잠깐 기다려 주세요", "Stay standing briefly"), words(
            "동작이 끝났는지 확인 중입니다. 곧 자동으로 판정합니다.",
            "Confirming the end of the movement, then predicting automatically.")
    if detector.phase == "up":
        return 2, words("다시 일어서 주세요", "Return to standing"), words(
            "올라오는 움직임을 감지했습니다. 처음 서 있던 높이로 돌아오세요.",
            "Upward movement detected. Return to your starting height.")
    return 1, words("내려가는 동작을 감지했어요", "Downward movement detected"), words(
        "편한 범위까지 앉았다가 다시 일어서 주세요. 끝나면 자동 판정합니다.",
        "Squat within a comfortable range, then stand up for the prediction.")


class SquatScreen:
    WIDTH, HEIGHT = 1120, 700
    # Only explicit buttons are clickable; focusing the preview never pauses it.
    BUTTONS = {"space": (16, 630, 218, 680), "reset": (234, 630, 436, 680),
               "quit": (452, 630, 654, 680)}

    def __init__(self):
        paths = ["/System/Library/Fonts/AppleSDGothicNeo.ttc",
                 "C:/Windows/Fonts/malgun.ttf", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"]
        path = next((p for p in paths if Path(p).exists()), None)
        self.korean = path is not None
        self.storage = "none"
        self.fonts = {n: ImageFont.truetype(path, n) if path else ImageFont.load_default(size=n)
                      for n in (17, 20, 23, 28, 38)}

    def hit_test(self, x, y):
        return next((key for key, (x0, y0, x1, y1) in self.BUTTONS.items()
                     if x0 <= x < x1 and y0 <= y < y1), None)

    def render(self, image, detector, result, fps):
        import cv2
        ko = self.korean
        def w(a, b): return a if ko else b
        step, title, detail = guidance(detector, ko)
        screen = Image.new("RGB", (self.WIDTH, self.HEIGHT), (17, 23, 34))
        draw = ImageDraw.Draw(screen)
        white, muted = (240, 244, 250), (172, 186, 204)
        accent = (99, 224, 182) if step else (255, 203, 116)

        def text(x, y, value, size=20, fill=white):
            draw.text((x, y), value, font=self.fonts[size], fill=fill)

        def wrapped(x, y, value, width, size=20, fill=muted):
            line = ""
            for char in value:
                if draw.textlength(line + char, font=self.fonts[size]) > width:
                    text(x, y, line, size, fill)
                    y += size + 7
                    line = ""
                line += char
            text(x, y, line, size, fill)
            return y + size + 7

        def bar(x, y, width, progress, color=accent):
            draw.rounded_rectangle((x, y, x+width, y+12), radius=6, fill=(49, 61, 77))
            amount = int(width * np.clip(progress, 0, 1))
            if amount:
                draw.rounded_rectangle((x, y, x+amount, y+12), radius=6, fill=color)

        text(20, 12, w("스쿼트 게임 입력 · " + {"balanced":"기본", "steady":"둔감", "sensitive":"연구용 민감"}[detector.sensitivity], "Squat input · " + detector.sensitivity), 17, muted)
        text(20, 37, title, 38, accent)
        text(20, 86, detail, 20)

        # Fixed preview viewport: aspect preserved, portrait cameras never cropped.
        draw.rounded_rectangle((16, 125, 654, 550), radius=12, fill=(6, 10, 17))
        for i, name in enumerate([w("준비", "Prepare"), w("앉기", "Squat"),
                                  w("다시 서기", "Stand"), w("자동 판정", "Predict")]):
            x = 16 + i*162
            color = accent if i == step else muted
            text(x+10, 572, f"{i+1}  {name}", 23, color)
            if i == step:
                draw.rounded_rectangle((x+8, 610, x+142, 614), radius=2, fill=color)

        x = 684
        text(x, 128, w("지금 인식 상태", "Live tracking"), 23)
        for row, (label, pair) in enumerate([(w("어깨", "Shoulders"), (11,12)),
                    (w("골반", "Hips"), (23,24)), (w("무릎", "Knees"), (25,26)),
                    (w("발목", "Ankles"), (27,28))]):
            missing = any(j in detector.missing for j in pair)
            text(x+(row%2)*212, 168+(row//2)*30,
                 label + (w("  안 보임", "  missing") if missing else w("  확인", "  OK")),
                 20, (255, 203, 116) if missing else (99, 224, 182))

        if detector.state == "paused":
            text(x, 239, w("일시정지 · 움직임을 평가하지 않음", "Paused · no assessment"), 20, muted)
        elif detector.state == "calibrating":
            text(x, 239, w("준비 진행", "Preparation") + f"  {detector.calibration_progress:.0%}", 20)
            bar(x, 275, 406, detector.calibration_progress)
            if detector.notice:
                wrapped(x, 298, detector.notice, 406, 17)
            else:
                wrapped(x, 298, w("준비가 끝나기 전에는 횟수를 세지 않습니다.",
                                   "Counting starts after preparation."), 406, 17)
        else:
            text(x, 239, w("현재 내려간 정도 · 자세 점수 아님", "Live descent · not a quality score"), 20)
            bar(x, 275, 406, (detector.current_drop or 0)/.6)
            # Descent is only a visual response; bar length is NOT a depth target.
            wrapped(x, 298, w("움직이면 막대가 변합니다. 끝까지 채울 필요는 없습니다.",
                              "The bar responds to motion. You need not fill it."), 406, 17)

        draw.rounded_rectangle((672, 363, 1104, 586), radius=12, fill=(30, 40, 55))
        text(x, 377, w(f"완료한 게임 입력 {detector.completed}회", f"Completed inputs: {detector.completed}"), 23)
        if result is None:
            text(x, 421, w("아직 판정 결과가 없습니다", "No prediction yet"), 23)
            wrapped(x, 462, w("준비 완료 후 앉았다가 다시 서면 여기에 결과가 표시됩니다.",
                             "After preparation, squat and stand to see a result here."), 399)
        elif result["status"] == "predicted":
            number = result.get("rep_number")
            text(x, 417, w(f"직전 판정{f' · {number}번째 동작' if number else ''}",
                           f"Last prediction{f' · rep {number}' if number else ''}"), 17, muted)
            decision = w("올바름", "Correct") if result["prediction"] == "correct" else w("틀림", "Incorrect")
            text(x, 445, w("참고 예측: ", "Research: ")+decision, 28)
            text(x, 492, f"model score  {result['model_score_correct']:.3f}", 20, muted)
            wrapped(x, 526, w("자세 점수·검증된 확률이 아닙니다.", "Not a posture score or validated probability."), 399, 17)
        else:
            text(x, 417, w("작은 움직임 · 횟수 제외" if result.get("reason") == "small_motion" else "직전 시도: 판정 보류", "Movement ignored" if result.get("reason") == "small_motion" else "Last attempt: not assessed"), 23, (255, 203, 116))
            wrapped(x, 455, result["message"] if ko else result.get("reason", "Tracking unavailable"), 399, 20)
        text(x, 599, w(f"처리 {fps:.0f} FPS", f"Processing: {fps:.0f} FPS"), 17, muted)
        if 0 < fps < 8:
            text(x+150, 599, w("영상이 느려 판정이 어려워요", "Too slow to assess"), 17, (255, 203, 116))
        text(x, 633, w("연구용 모델 · 웹캠 정확도 미검증", "Research model · webcam accuracy unvalidated"), 17, muted)
        text(x, 659, w({"none":"저장 안 함 · 동작은 메모리에서만 처리", "events":"감지 로그 기록 중 · 영상 저장 안 함", "poses":"관절 기록 중 · 영상 저장 안 함"}[self.storage], "Storage: " + self.storage + " · no video"), 17, muted)
        labels = {"space": w("다시 시작  Space", "Resume  Space") if detector.state == "paused"
                  else w("일시정지  Space", "Pause  Space"),
                  "reset": w("다시 준비  C", "Recalibrate  C"), "quit": w("종료  Q", "Quit  Q")}
        for key, bounds in self.BUTTONS.items():
            draw.rounded_rectangle(bounds, radius=10, fill=(42, 57, 76))
            text(bounds[0]+15, bounds[1]+12, labels[key], 20)
        canvas = np.asarray(screen)[:, :, ::-1].copy()
        scale = min(638/image.shape[1], 425/image.shape[0])
        preview = cv2.resize(image, (max(1, round(image.shape[1]*scale)), max(1, round(image.shape[0]*scale))))
        px, py = 16+(638-preview.shape[1])//2, 125+(425-preview.shape[0])//2
        canvas[py:py+preview.shape[0], px:px+preview.shape[1]] = preview
        return canvas
