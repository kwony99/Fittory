# measure the text boxes of the setup mockups n04 / n05 (2026-11-24, phase 4) -> x/m45.json
import json, numpy as np
from PIL import Image
from textmeasure import ink_bbox, fit_px, PRED
IMG = {'n04': 'n04_setup.png', 'n05': 'n05_setup_add.png'}
ITEMS = [
    ('n05', 'back', '훈련소', 'Black', (150, 45, 290, 105), 'white'),
    ('n05', 'today', '오늘의 훈련', 'Black', (225, 168, 460, 224), 'white'),
    ('n05', 'recommend', '추천 루틴', 'Medium', (225, 228, 345, 266), 'light'),
    ('n05', 'name1', '스쿼트', 'Bold', (240, 290, 400, 336), 'white'),
    ('n05', 'name2', '플랭크', 'Bold', (240, 377, 400, 423), 'white'),
    ('n05', 'name3', '런지', 'Bold', (240, 465, 400, 511), 'white'),
    ('n05', 'name4', '오블리크', 'Bold', (240, 552, 400, 598), 'white'),
    ('n05', 'cnt1', '15회', 'Bold', (520, 290, 650, 336), 'white'),
    ('n05', 'cnt2', '1분', 'Bold', (520, 377, 650, 423), 'white'),
    ('n05', 'cnt4', '10회 × 2', 'Bold', (515, 552, 700, 598), 'white'),
    ('n05', 'add', '운동 추가', 'Bold', (420, 660, 575, 707), 'white'),
    ('n05', 'start', '훈련 시작', 'Black', (405, 762, 585, 818), 'dark'),
    ('n05', 'addhdr', '운동 추가', 'Black', (960, 168, 1150, 224), 'white'),
    ('n05', 'bunnytab', '버니', 'Bold', (968, 278, 1045, 322), 'dark'),
    ('n05', 'with', '버니와 함께하는 운동', 'Bold', (982, 388, 1302, 437), 'white'),
    ('n05', 'hache', '하체', 'Bold', (1338, 396, 1398, 430), 'dark'),
    ('n05', 'ex1', '스쿼트', 'Bold', (1043, 488, 1165, 532), 'white'),
    ('n05', 'ex2', '와이드 스쿼트', 'Bold', (1043, 582, 1245, 626), 'white'),
    ('n05', 'ex3', '런지', 'Bold', (1043, 675, 1125, 720), 'white'),
    ('n05', 'excnt1', '15회', 'Bold', (1295, 488, 1405, 532), 'white'),
    ('n05', 'excnt2', '15회', 'Bold', (1295, 582, 1405, 626), 'white'),
    ('n04', 'name1', '스쿼트', 'Bold', (616, 290, 776, 336), 'white'),
    ('n04', 'cnt1', '15회', 'Bold', (896, 290, 1026, 336), 'white'),
    ('n04', 'today', '오늘의 훈련', 'Black', (601, 168, 836, 224), 'white'),
]
out = {}
for src, key, text, weight, box, pred in ITEMS:
    img = Image.open(IMG[src])
    bb = ink_bbox(img, box, PRED[pred])
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    err, px, rw, rh = fit_px(text, weight, h, w)
    out[src + ':' + key] = dict(ink=[int(v) for v in bb], text=text, weight=weight, px=float(px))
    print('%s %-10s %-14s ink %-22s px %.1f (ink %dx%d rendered %dx%d)' % (src, key, text, bb, px, w, h, rw, rh))
json.dump(out, open('x/m45.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
