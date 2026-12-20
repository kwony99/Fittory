import json, numpy as np
from PIL import Image
import textmeasure as TM
white = lambda a: a.min(-1) > 175
light = lambda a: a.min(-1) > 150
dark = lambda a: a.max(-1) < 110
yellow = lambda a: (a[..., 0] > 200) & (a[..., 1] > 150) & (a[..., 2] < 110)
n02 = Image.open('n02_chapter_select.png').convert('RGB')
items = [
 ('back', None, None, (40, 30, 80, 85), white),
 ('divider', None, None, (85, 30, 110, 85), light),
 ('title', '챕터 선택', 'Black', (110, 30, 280, 85), white),
 ('card_num', '챕터 1', 'Bold', (460, 535, 560, 578), yellow),
 ('card_name', '장애물 달리기', 'Black', (460, 578, 740, 635), white),
 ('arrowL', None, None, (345, 390, 392, 445), white),
 ('arrowR', None, None, (1280, 390, 1330, 445), white),
 ('play_icon', None, None, (705, 725, 770, 790), dark),
 ('play_text', '플레이하기', 'Black', (770, 725, 960, 790), dark),
]
out = {}
for name, text, weight, box, pred in items:
    bb = TM.ink_bbox(n02, box, pred)
    rec = {'ink': [int(v) for v in bb] if bb else None}
    if text and bb:
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        err, px, rw, rh = TM.fit_px(text, weight, h, w)
        rec.update(text=text, weight=weight, px=float(px), rendered_wh=[int(rw), int(rh)], ink_wh=[int(w), int(h)])
        for alt in ('Bold', 'Black', 'Medium'):
            if alt != weight:
                e2, p2, rw2, rh2 = TM.fit_px(text, alt, h, w); rec['alt_' + alt] = [round(float(e2), 2), float(p2), int(rw2)]
        rec['err'] = round(float(err), 2)
    out['n02:' + name] = rec
    print(name, rec)
json.dump(out, open('x/m02.json', 'w'), ensure_ascii=False, indent=0)
# colours
a = np.asarray(n02).astype(int)
ys, xs = np.where(yellow(a[535:578, 460:560])); print('yellow mean', a[535:578, 460:560][ys, xs].mean(0).round())
ys, xs = np.where(white(a[578:635, 460:740])); print('white mean', a[578:635, 460:740][ys, xs].mean(0).round())
