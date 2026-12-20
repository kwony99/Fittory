# measure the text boxes of the training mockups n06 (HUD) / n07 (paused, camera folded) (2026-11-24, phase 5) -> x/m67.json
# Needs textmeasure.py (home tools). Each item: (mockup, key, text, weight, search box, ink colour test)
# Weights: the size fit cannot tell them apart, so they were chosen by ink density against the mockup (anti-aliased coverage of the
# ink box): the subtitle line is Medium (0.297 vs Medium 0.295 / Bold 0.364), 하체 · 내 자세 보기 · 알림 · 홈 화면으로 · 일시정지 title Bold
import json, numpy as np
from PIL import Image
from textmeasure import ink_bbox, fit_px, PRED
PRED['dimwhite'] = lambda a: a.min(-1) > 105                     # n07 is dimmed under the popup
PRED['darkgreen'] = lambda a: (a[..., 1] < 110) & (a.max(-1) < 120)
IMG = {'n06': 'n06_hud.png', 'n07': 'n07_pause.png'}
ITEMS = [
    ('n06', 'title', '훈련소', 'Black', (125, 15, 260, 70), 'white'),
    ('n06', 'prog', '오늘의 훈련', 'Bold', (585, 18, 745, 58), 'white'),
    ('n06', 'prog_n', '1 / 4', 'Bold', (775, 18, 850, 58), 'white'),
    ('n06', 'pause', '일시정지', 'Bold', (1518, 18, 1622, 60), 'white'),
    ('n06', 'ex', '스쿼트', 'Black', (580, 105, 740, 175), 'white'),
    ('n06', 'tag', '하체', 'Bold', (775, 124, 860, 163), 'darkonorange'),
    ('n06', 'cnt', '3', 'Black', (990, 100, 1060, 180), 'orange'),
    ('n06', 'cnt_t', '/ 15회', 'Black', (1065, 110, 1240, 175), 'white'),
    ('n06', 'order', '운동 순서', 'Black', (125, 285, 275, 335), 'white'),
    ('n06', 'name1', '스쿼트', 'Bold', (155, 360, 260, 405), 'white'),
    ('n06', 'cnt1', '15회', 'Bold', (325, 360, 400, 405), 'white'),
    ('n06', 'name2', '플랭크', 'Bold', (155, 440, 262, 482), 'white'),
    ('n06', 'cnt2', '1분', 'Bold', (335, 440, 400, 482), 'white'),
    ('n06', 'name3', '런지', 'Bold', (155, 518, 262, 560), 'white'),
    ('n06', 'cnt3', '15회', 'Bold', (325, 518, 400, 560), 'white'),
    ('n06', 'name4', '오블리크', 'Bold', (155, 595, 280, 638), 'white'),
    ('n06', 'cnt4', '10회 × 2', 'Bold', (288, 595, 405, 638), 'white'),
    ('n06', 'cam', '내 자세 보기', 'Bold', (1390, 285, 1575, 335), 'white'),
    ('n06', 'toast', '좋은 자세예요!', 'Bold', (752, 772, 975, 814), 'darkgreen'),
    ('n06', 'speaker', '버니', 'Bold', (478, 855, 556, 891), 'dark'),
    ('n06', 'sub', '좋아! 천천히 앉았다가 일어나 보자!', 'Medium', (618, 845, 1172, 902), 'white'),
    ('n07', 'ptitle', '일시정지', 'Bold', (780, 305, 985, 372), 'white'),
    ('n07', 'resume', '계속하기', 'Black', (790, 410, 975, 476), 'dark'),
    ('n07', 'home', '홈 화면으로', 'Bold', (770, 520, 1000, 588), 'white'),
    ('n07', 'campill', '내 자세 보기', 'Bold', (1330, 285, 1530, 335), 'dimwhite'),
]
out = {}
for src, key, text, weight, box, pred in ITEMS:
    img = Image.open(IMG[src])
    bb = ink_bbox(img, box, PRED[pred])
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    err, px, rw, rh = fit_px(text, weight, h, w)
    out[src + ':' + key] = dict(ink=[int(v) for v in bb], text=text, weight=weight, px=float(px))
    print('%s %-8s %-22s ink %-24s px %5.1f (ink %3dx%-3d rendered %3dx%-3d err %.1f)' % (src, key, text, bb, px, w, h, rw, rh, err))
json.dump(out, open('x/m67.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
