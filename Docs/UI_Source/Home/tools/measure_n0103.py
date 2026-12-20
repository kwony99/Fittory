import json, numpy as np
from PIL import Image
import textmeasure as TM
def ink(img, box, pred):
    return TM.ink_bbox(img, box, pred)
light = lambda a: a.min(-1) > 140
white = lambda a: a.min(-1) > 175
dark = lambda a: a.max(-1) < 110
orange = lambda a: (a[..., 0] > 200) & (a[..., 1] > 100) & (a[..., 1] < 200) & (a[..., 2] < 100)
gray = lambda a: (a.min(-1) > 120) & (a.max(-1) - a.min(-1) < 60)
n01 = Image.open('n01_home_story.png').convert('RGB'); n03 = Image.open('n03_home_training.png').convert('RGB')
items = [
 ('n01', 'gear', None, None, (945, 138, 1022, 212), orange),
 ('n01', 'play_hdr', '플레이', 'Black', (1022, 138, 1200, 212), white),
 ('n01', 'book_on', None, None, (985, 230, 1058, 282), dark),
 ('n01', 'tab_story_on', '스토리', 'Bold', (1058, 230, 1160, 282), dark),
 ('n01', 'dumb_off', None, None, (1205, 230, 1278, 282), light),
 ('n01', 'tab_train_off', '훈련소', 'Bold', (1278, 230, 1380, 282), light),
 ('n01', 'lock', None, None, (1450, 230, 1502, 282), gray),
 ('n01', 'tab_battle', '배틀', 'Bold', (1502, 230, 1580, 282), gray),
 ('n03', 'book_off', None, None, (985, 230, 1058, 282), light),
 ('n03', 'tab_story_off', '스토리', 'Bold', (1058, 230, 1160, 282), light),
 ('n03', 'dumb_on', None, None, (1205, 230, 1278, 282), dark),
 ('n03', 'tab_train_on', '훈련소', 'Bold', (1278, 230, 1380, 282), dark),
 ('n01', 'chapter', '챕터 1', 'Black', (955, 598, 1110, 648), white),
 ('n01', 'chapter_sub', '장애물 달리기', 'Medium', (955, 648, 1150, 686), light),
 ('n01', 'play_icon', None, None, (1140, 705, 1222, 772), dark),
 ('n01', 'play_btn', '플레이하기', 'Black', (1222, 705, 1470, 772), dark),
 ('n01', 'chsel', '챕터 선택', 'Bold', (1200, 803, 1336, 845), white),
 ('n01', 'chsel_chev', None, None, (1336, 803, 1370, 845), white),
 ('n03', 'train_title', '오늘의 훈련', 'Black', (955, 598, 1190, 648), white),
 ('n03', 'train_sub', '버니와 함께 동작 연습', 'Medium', (955, 648, 1230, 686), light),
 ('n03', 'play_icon3', None, None, (1130, 705, 1212, 772), dark),
 ('n03', 'play_btn3', '플레이하기', 'Black', (1212, 705, 1460, 772), dark),
]
out = {}
for src, name, text, weight, box, pred in items:
    img = n01 if src == 'n01' else n03
    bb = ink(img, box, pred)
    rec = {'ink': [int(v) for v in bb] if bb else None}
    if text and bb:
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        err, px, rw, rh = TM.fit_px(text, weight, h, w)
        rec.update(text=text, weight=weight, px=float(px), rendered_wh=[int(rw), int(rh)], ink_wh=[int(w), int(h)])
    out[src + ':' + name] = rec
    print(src, name, rec)
json.dump(out, open('x/m0103.json', 'w'), ensure_ascii=False, indent=0)
