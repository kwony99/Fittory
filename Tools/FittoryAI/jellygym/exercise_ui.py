"""Two-exercise practice UI: expected exercise and accepted count are explicit."""
import numpy as np
from PIL import Image, ImageDraw
from .quality_ui import SquatScreen
from .exercise_session import NAMES


class ExerciseScreen(SquatScreen):
    WIDTH, HEIGHT = 1120, 760
    BUTTONS = {"squat": (20, 88, 220, 132), "lunge": (235, 88, 465, 132),
               "pause": (20, 692, 220, 740), "calibrate": (235, 692, 435, 740),
               "restart": (450, 692, 650, 740), "quit": (880, 692, 1100, 740)}

    def render(self, image, state, fps):
        import cv2
        screen = Image.new("RGB", (self.WIDTH, self.HEIGHT), (17, 23, 34))
        draw = ImageDraw.Draw(screen)
        white, muted, green = (240, 244, 250), (172, 186, 204), (99, 224, 182)
        ko = self.korean
        def w(a, b): return a if ko else b
        def text(x, y, value, size=20, fill=white):
            draw.text((x, y), value, font=self.fonts[size], fill=fill)
        def wrap(x, y, value, width=400, size=20, fill=muted):
            line = ""
            for char in value:
                if draw.textlength(line+char, font=self.fonts[size]) > width:
                    text(x, y, line, size, fill)
                    line, y = "", y+size+8
                line += char
            text(x, y, line, size, fill)
        def bar(y, value, color=green):
            draw.rounded_rectangle((690, y, 1090, y+12), radius=6, fill=(46, 61, 79))
            if value > 0:
                draw.rounded_rectangle((690, y, 690+max(12, int(400*min(1, value))), y+12), radius=6, fill=color)

        name = NAMES[state["exercise"]] if ko else state["exercise"].title()
        text(20, 18, "Fittory", 38)
        text(185, 31, w("스쿼트 · 제자리 런지", "Squat · Stationary lunge"), 23)
        game = state.get("judging") == "game"
        text(690, 27, w("일반 게임 모드 · 자세 예측은 참고용", "Game mode · advisory form prediction") if game
             else w("엄격 시험 모드 · 실제 사용자 검증 전", "Strict research gate · unvalidated"), 17, (255, 203, 116))
        text(690, 88, w("현재 미션: ", "Mission: ")+name, 28)
        draw.rounded_rectangle((20, 148, 660, 638), radius=14, fill=(27, 36, 50))
        detected = NAMES[state["recognized_exercise"]] if ko else state["recognized_exercise"]
        text(35, 162, w("인식: ", "Detected: ")+detected+w(" · 동작 중에는 임시 추정", " · provisional during motion"), 17, muted)
        text(690, 155, w("인정된 동작", "Accepted repetitions"), 20, muted)
        text(690, 189, f'{state["accepted_repetitions"]} / {state["target_repetitions"]}', 38, green)
        text(860, 207, w(f'시도 {state["attempted_repetitions"]}회', f'Attempts {state["attempted_repetitions"]}'), 20)
        bar(247, state["progress"])
        text(690, 282, w("지금 할 일", "What to do"), 23)
        wrap(690, 322, state["feedback"] if ko else state["phase"].replace("_", " "), size=23, fill=white)
        phases = {"calibrating": "준비 중", "ready": "준비 완료", "descending": "내려감", "bottom": "낮은 위치",
                  "ascending": "올라옴", "paused": "일시정지", "complete": "목표 완료", "tracking_lost": "추적 확인 중"}
        text(690, 424, phases[state["phase"]] if ko else state["phase"], 20, muted)
        preparing = state["phase"] == "calibrating"
        amount = state["calibration_progress"] if preparing else (state.get("depth_progress") or 0)
        bar(457, amount)
        hint = w("준비 자세로 잠시 서 계세요", "Hold your starting stance") if preparing else (
            w("깊이 확인 · 준비 높이로 올라오세요", "Depth reached · return to starting height") if state.get("depth_reached") else
            w("게임 깊이 기준 · 채우고 올라오세요", "Game depth target · fill, then rise"))
        text(690, 481, hint, 17, muted)
        quality = state.get("quality")
        labels = {"accepted": "인정", "rejected": "모델 기준 미충족", "uncertain": "판정 보류", "wrong_exercise": "다른 운동"}
        last = labels[quality["decision"]] if ko and quality else quality["decision"] if quality else w("아직 없음", "None yet")
        if game and quality and quality.get("quality_hint") in ("reference_difference", "uncertain"):
            text(690, 507, w("자세 예측: 기준 차이·불확실 · 횟수와 별도", "Form prediction uncertain · counted separately"), 17, muted)
        text(690, 540, w("직전 결과: ", "Last result: ")+last, 23)
        text(690, 580, w(f'미인정 {state["rejected_repetitions"]} · 보류 {state["uncertain_repetitions"]} · 다른 운동 {state["wrong_exercise_repetitions"]}',
                         f'Rejected {state["rejected_repetitions"]} · Uncertain {state["uncertain_repetitions"]} · Other {state["wrong_exercise_repetitions"]}'), 17, muted)
        if state["exercise"] == "lunge":
            wrap(690, 612, w("양쪽 무릎·발목이 보이게 서세요. 발을 바꾸면 [다시 준비 C]를 누르세요.",
                              "Keep both knees and ankles visible. Press C after switching legs."), size=17)
            text(35, 500, w("제자리 런지 · 같은 발 배치로 반복", "Stationary lunge · keep feet in place"), 23, green)
            text(35, 537, w("1. 한 발을 뒤로 놓고, 몸을 세워 준비하기", "1. Step one foot back; stand tall to prepare"), 20)
            text(35, 569, w("2. 발은 고정 · 두 무릎을 굽혀 몸을 아래로", "2. Keep feet in place; bend both knees to lower"), 20)
            text(35, 601, w("3. 처음 높이로 올라오기 → 1회 · 반대쪽은 C", "3. Rise to starting height = 1 rep; switch legs: C"), 20)
        else:
            text(690, 612, w(f'스쿼트 최소 깊이 · 이전 기준 ×{state.get("depth_multiplier", 1.):.2f}',
                             f'Squat minimum depth · previous ×{state.get("depth_multiplier", 1.):.2f}'), 17, muted)
        text(20, 653, w(f'{fps:.0f} FPS · ', f'{fps:.0f} FPS · ')+
             w("관절 기록 중 · 영상 저장 없음" if state["storage"] == "poses" else "동작 로그 기록 중" if state["storage"] == "events" else "저장 안 함 · 실행 중에는 학습하지 않음",
               "Storage: "+state["storage"]+" · no online learning"), 17, muted)
        labels = {"squat": w("스쿼트  1", "Squat  1"), "lunge": w("제자리 런지  2", "Stationary lunge  2"),
                  "pause": w("다시 시작" if state["stage"] == "paused" else "일시정지", "Resume" if state["stage"] == "paused" else "Pause"),
                  "calibrate": w("다시 준비  C", "Recalibrate  C"), "restart": w("새 미션  R", "Restart  R"), "quit": w("종료  Q", "Quit  Q")}
        for key, bounds in self.BUTTONS.items():
            draw.rounded_rectangle(bounds, radius=9, fill=(42, 85, 79) if key == state["exercise"] else (42, 57, 76))
            text(bounds[0]+15, bounds[1]+10, labels[key], 20)
        canvas = np.asarray(screen)[:, :, ::-1].copy()
        preview_height = 290 if state["exercise"] == "lunge" else 425
        scale = min(620/image.shape[1], preview_height/image.shape[0])
        preview = cv2.resize(image, (max(1, round(image.shape[1]*scale)), max(1, round(image.shape[0]*scale))))
        x, y = 30+(620-preview.shape[1])//2, 195+(preview_height-preview.shape[0])//2
        canvas[y:y+preview.shape[0], x:x+preview.shape[1]] = preview
        return canvas
