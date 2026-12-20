"""테스트용 가짜 자세 (MediaPipe 랜드마크 모양: x, y, z, visibility) — 카메라 없이 판정을 시험한다."""
from types import SimpleNamespace

BASE_HIP = 0.5     # 서 있을 때 엉덩이 y (화면 비율, 아래로 +)
LEG = 0.4          # 서 있을 때 다리 길이 (엉덩이 ~ 발목, 화면 비율)


def _lm(x=0.5, y=0.5, z=0.0, v=0.99):
    return SimpleNamespace(x=x, y=y, z=z, visibility=v)


def pose(depth, stag2d=0.0, back=-1, stagz=0.0, swap=False, base_hip=BASE_HIP, leg=LEG, vis=None):
    """(화면 랜드마크 33개, 3D 랜드마크 33개).
    엉덩이 y = base_hip + depth * leg. 발목 27 = x 0.42 · 28 = x 0.58 (swap 이면 반대), y = base_hip + leg.
    뒤 발 = back 쪽 (화면 왼쪽 -1 / 오른쪽 +1) 발목: y 로 stag2d * leg 만큼 위, 3D z 로 stagz 만큼 멀리.
    신뢰도는 모두 0.99, vis = {번호: 신뢰도} 로 몇 개만 바꾼다 (가려진 발목 등)."""
    lms = [_lm() for _ in range(33)]
    wlms = [_lm(0.0, 0.0, 0.0) for _ in range(33)]
    hip_y = base_hip + depth * leg
    lms[0] = _lm(0.5, base_hip - 0.4 + depth * leg)                    # 코
    lms[11], lms[12] = _lm(0.44, base_hip - 0.25 + depth * leg), _lm(0.56, base_hip - 0.25 + depth * leg)
    lms[23], lms[24] = _lm(0.45, hip_y), _lm(0.55, hip_y)
    ax = {27: 0.58 if swap else 0.42, 28: 0.42 if swap else 0.58}
    ankle_y = base_hip + leg
    for i, k in ((27, 25), (28, 26)):
        is_back = (ax[i] < 0.5) == (back < 0)
        y = ankle_y - (stag2d * leg if is_back else 0.0)
        lms[i] = _lm(ax[i], y)
        lms[k] = _lm(ax[i], (hip_y + y) / 2)                           # 무릎 (판정엔 안 씀)
        wlms[i] = _lm(0.0, 0.0, stagz if is_back else 0.0)
    for i, v in (vis or {}).items():
        lms[i].visibility = v
    return lms, wlms


def run(w, seq, fps=20, t0=0.0):
    """seq = [(depth, stag, side), ...] 를 fps 간격 시각으로 w.update 에 넣고 결과 목록을 돌려준다."""
    return [w.update(t0 + i / fps, d, s, sd) for i, (d, s, sd) in enumerate(seq)]


def ramp(a, b, n, stag, side):
    """a 다음부터 b 까지 n 프레임 (b 포함)."""
    return [(a + (b - a) * (i + 1) / n, stag, side) for i in range(n)]


def stand(n, depth=0.0, stag=False, side=0):
    return [(depth, stag, side)] * n


def lunge(side, depth=0.30, up=10, hold=5, down=10):
    """서 있음 → (벌림) 깊이까지 → 바닥 → 서 있음. 뒤 발 = side."""
    return ramp(0.0, depth, up, True, side) + stand(hold, depth, True, side) + ramp(depth, 0.0, down, True, side)


# ---------------- 오블리크 크런치 (jellygym/oblique.py 테스트) ----------------
# 서 있는 전신 + 팔. 화면 비율 좌표 (aspect 1). 기본은 23 · 25 · 27 · 11 · 13 · 15 (MediaPipe '왼쪽' 번호) 가 화면 왼쪽,
# swap=True 면 그 번호들이 화면 오른쪽 (거울 화면에서 MediaPipe 좌우 이름이 바뀐 경우).
# 서 있을 때: 엉덩이 y 0.5, 무릎 0.7, 발목 0.9 → 서 있는 다리 길이 0.4
FAM = {-1: (11, 13, 15, 23, 25, 27), 1: (12, 14, 16, 24, 26, 28)}   # 번호 묶음 (어깨 · 팔꿈치 · 손목 · 엉덩이 · 무릎 · 발목)


def _body(swap=False, hip_y=0.5, arms='head'):
    """서 있는 몸 (33칸). arms = 'head' (손 머리 뒤, 팔꿈치 머리 옆) / 'down' (팔 내림) / 'waist' (손 허리)."""
    lms = [_lm(0.5, 0.5, v=0.2) for _ in range(33)]
    lms[0] = _lm(0.5, hip_y - 0.4)                                     # 코
    for scr in (-1, 1):                                                # 화면 쪽
        sh, el, wr, hp, kn, an = FAM[scr * (-1 if swap else 1)]
        lms[sh] = _lm(0.5 + 0.06 * scr, hip_y - 0.25)
        lms[hp] = _lm(0.5 + 0.05 * scr, hip_y)
        lms[kn] = _lm(0.5 + 0.05 * scr, hip_y + 0.2)
        lms[an] = _lm(0.5 + 0.05 * scr, hip_y + 0.4)
        if arms == 'head':
            lms[el] = _lm(0.5 + 0.14 * scr, hip_y - 0.34)
            lms[wr] = _lm(0.5 + 0.03 * scr, hip_y - 0.38, v=0.3)       # 머리 뒤 손목은 잘 안 보임
        elif arms == 'waist':
            lms[el] = _lm(0.5 + 0.14 * scr, hip_y - 0.08)
            lms[wr] = _lm(0.5 + 0.07 * scr, hip_y - 0.02)
        else:
            lms[el] = _lm(0.5 + 0.10 * scr, hip_y - 0.10)
            lms[wr] = _lm(0.5 + 0.09 * scr, hip_y + 0.02)
    return lms


def crunch(side=0, lift=0.0, dist=0.15, swap=False, scale=1.0, elbow_vis=0.99, cross=False, arms='head', dist2=None):
    """오블리크 크런치 자세 (33칸 화면 랜드마크). side = 무릎을 든 화면 쪽 (-1 왼쪽 / +1 오른쪽 / 0 서 있기).
    든 무릎 y = 다른 무릎보다 lift × 0.4 위 (발목도 같이 올라감), 같은 쪽 팔꿈치 = 그 무릎 바로 위 dist × 0.4.
    dist=None 이면 팔꿈치는 그대로 (무릎만 듦). cross=True 면 반대쪽 팔꿈치를 무릎으로 (대각선 = 크로스 크런치).
    dist2 = 움직이지 않는 다른 팔꿈치도 무릎 바로 위 dist2 × 0.4 에 (두 팔꿈치가 다 내려온 엉성한 자세, 12/07).
    elbow_vis = 움직이는 팔꿈치 (cross 면 반대쪽) 신뢰도. scale = 화면 (0.5, 0.5) 를 가운데로 몸 크기 (멀리 0.6 / 가까이 1.4)."""
    lms = _body(swap, arms=arms)
    if side:
        fam = FAM[side * (-1 if swap else 1)]
        other = FAM[-side * (-1 if swap else 1)]
        kn, an = lms[fam[4]], lms[fam[5]]
        kn.y -= lift * 0.4
        kn.x += 0.02 * side
        an.y -= lift * 0.4
        an.x = kn.x
        moved, still = (other[1], fam[1]) if cross else (fam[1], other[1])
        if dist is not None:
            lms[moved].x, lms[moved].y = kn.x, kn.y - dist * 0.4
        if dist2 is not None:
            lms[still].x, lms[still].y = kn.x, kn.y - dist2 * 0.4
        lms[moved].visibility = elbow_vis
    if scale != 1.0:
        for lm in lms:
            lm.x = 0.5 + (lm.x - 0.5) * scale
            lm.y = 0.5 + (lm.y - 0.5) * scale
    return lms


def squat_body(depth=0.3, arms='down'):
    """스쿼트: 엉덩이가 depth × 0.4 내려가고 두 무릎이 같이 굽음 (높이 같음), 발목은 그대로."""
    lms = _body(arms=arms, hip_y=0.5 + depth * 0.4)
    for kn, an in ((25, 27), (26, 28)):
        lms[an].y = 0.9
        lms[kn].y = (lms[23].y + 0.9) / 2
        lms[kn].x += 0.03 * (1 if lms[kn].x > 0.5 else -1)
    return lms


def lunge_body(side=-1, arms='down'):
    """뒤로 내딛는 런지 바닥: 앞다리 = side 쪽 (허벅지가 거의 수평 → 무릎이 높음), 뒤 무릎은 바닥 가까이, 뒤 발목은 들림."""
    lms = _body(arms=arms, hip_y=0.6)
    front, back = FAM[side], FAM[-side]
    lms[front[4]].y, lms[front[5]].y = 0.63, 0.9
    lms[back[4]].y, lms[back[5]].y = 0.86, 0.80
    return lms


def lean_stretch(side=1):
    """옛 오블리크 (옆구리 스트레치): 반대쪽 손을 머리 위로 넘기고 상체를 side 쪽으로 기울임. 두 발은 서 있음."""
    lms = _body(arms='down')
    for i in (0, 11, 12):
        lms[i].x += 0.08 * side
    el, wr = FAM[-side][1], FAM[-side][2]
    lms[el].x, lms[el].y = 0.5 + 0.02 * side, 0.12
    lms[wr].x, lms[wr].y = 0.5 + 0.12 * side, 0.03
    return lms


# ---------------- 사이드 런지 (jellygym/sidelunge.py 테스트, 12/07) ----------------
# 서 있을 때 (_body) 와 같은 크기: 엉덩이 y 0.5, 발목 y 0.9, 다리 길이 0.4, 두 발목 x 거리 0.1 (= 다리의 0.25 = base_width).
import math as _math


def _knee_apex(hip, ankle, bend, out):
    """엉덩이 · 발목을 밑변으로, 꼭짓점 각도 = bend (도) 인 이등변 삼각형의 꼭짓점 (무릎). out = 꼭짓점이 갈 화면 쪽 (-1 / +1)."""
    mx, my = (hip[0] + ankle[0]) / 2, (hip[1] + ankle[1]) / 2
    if bend >= 179.999:
        return mx, my
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    base = _math.hypot(dx, dy)
    h = (base / 2) / _math.tan(_math.radians(bend) / 2)
    px, py = -dy / base, dx / base                      # 밑변에 수직
    if px * out < 0:
        px, py = -px, -py
    return mx + px * h, my + py * h


def _place_arms(lms, fam, scr, cx, hip_y, arms):
    sh, el, wr = fam[0], fam[1], fam[2]
    lms[sh] = _lm(cx + 0.06 * scr, hip_y - 0.25)
    if arms == 'chest':                                 # 손은 가슴 앞 (사이드 런지 예시 사진)
        lms[el] = _lm(cx + 0.10 * scr, hip_y - 0.20)
        lms[wr] = _lm(cx + 0.03 * scr, hip_y - 0.22)
    elif arms == 'head':
        lms[el] = _lm(cx + 0.14 * scr, hip_y - 0.34)
        lms[wr] = _lm(cx + 0.03 * scr, hip_y - 0.38, v=0.3)
    else:
        lms[el] = _lm(cx + 0.10 * scr, hip_y - 0.10)
        lms[wr] = _lm(cx + 0.09 * scr, hip_y + 0.02)


def _scale(lms, scale):
    if scale != 1.0:
        for lm in lms:
            lm.x = 0.5 + (lm.x - 0.5) * scale
            lm.y = 0.5 + (lm.y - 0.5) * scale
    return lms


def side_lunge_body(side=-1, width=1.0, depth=0.2, bend=110.0, arms='chest', swap=False, scale=1.0):
    """사이드 런지 (33칸 화면 랜드마크). side = 굽힌 무릎의 화면 쪽 (-1 왼쪽 / +1 오른쪽).
    곧은 다리 = 엉덩이 → 발목 직선 (길이 0.4 = 서 있는 다리), 굽힌 다리 = 무릎 각도 bend (바깥쪽으로 꺾임),
    두 발목 x 거리 = width × 0.4, 엉덩이 y = 0.5 + depth × 0.4, 발목 y 0.9. bend 180 이면 두 다리 모두 곧음 (넓게 서기).
    sidelunge.side_frame(lms, 1.0, 0.5, 0.4, 0.25) 로 재면 width ≈ 인자 - 0.25, bent ≈ bend, straight ≈ 180, depth = 인자, side = 인자."""
    lms = [_lm(0.5, 0.5, v=0.2) for _ in range(33)]
    hip_y = 0.5 + depth * 0.4
    cx = 0.5 + side * 0.04                              # 엉덩이가 굽힌 쪽으로 조금 옮겨 감
    dy = 0.9 - hip_y
    dx_s = _math.sqrt(max(0.4 ** 2 - dy ** 2, 0.0))     # 곧은 다리의 가로 (길이 0.4 가 되게)
    lms[0] = _lm(cx, hip_y - 0.4)                       # 코
    for scr in (-1, 1):
        fam = FAM[scr * (-1 if swap else 1)]
        hp, kn, an = fam[3], fam[4], fam[5]
        hx = cx + 0.05 * scr
        lms[hp] = _lm(hx, hip_y)
        _place_arms(lms, fam, scr, cx, hip_y, arms)
    s_fam = FAM[-side * (-1 if swap else 1)]
    b_fam = FAM[side * (-1 if swap else 1)]
    s_hip = (lms[s_fam[3]].x, hip_y)
    s_ank = (s_hip[0] - side * dx_s, 0.9)
    b_ank = (s_ank[0] + side * width * 0.4, 0.9)
    b_hip = (lms[b_fam[3]].x, hip_y)
    lms[s_fam[5]] = _lm(*s_ank)
    lms[s_fam[4]] = _lm((s_hip[0] + s_ank[0]) / 2, (s_hip[1] + s_ank[1]) / 2)
    lms[b_fam[5]] = _lm(*b_ank)
    lms[b_fam[4]] = _lm(*_knee_apex(b_hip, b_ank, bend, side))
    return _scale(lms, scale)


def wide_squat_body(depth=0.3, width=1.0, bend=115.0, arms='chest'):
    """와이드 스쿼트: 두 발을 넓게 (두 발목 x 거리 = width × 0.4), 엉덩이 y = 0.5 + depth × 0.4, 두 무릎 모두 bend 로 바깥쪽 꺾임."""
    lms = [_lm(0.5, 0.5, v=0.2) for _ in range(33)]
    hip_y = 0.5 + depth * 0.4
    lms[0] = _lm(0.5, hip_y - 0.4)
    for scr in (-1, 1):
        fam = FAM[scr]
        hp, kn, an = fam[3], fam[4], fam[5]
        hip = (0.5 + 0.05 * scr, hip_y)
        ank = (0.5 + scr * width * 0.2, 0.9)
        lms[hp] = _lm(*hip)
        lms[an] = _lm(*ank)
        lms[kn] = _lm(*_knee_apex(hip, ank, bend, scr))
        _place_arms(lms, fam, scr, 0.5, hip_y, arms)
    return lms
