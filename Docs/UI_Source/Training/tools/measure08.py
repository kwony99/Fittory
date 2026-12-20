# measure08.py - ink boxes of the 훈련 완료 mockup (n08, 1672x941) for spec_training_done.py -> x/m08.json
import json, numpy as np
from PIL import Image
a = np.asarray(Image.open('n08_complete.png').convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(float)
R, G, B = a[..., 0], a[..., 1], a[..., 2]
lum = a.mean(2); sat = a.max(2) - a.min(2)
white = (lum > 165) & (sat < 60)
orange = (R > 200) & (G > 95) & (G < 215) & (B < 100)
dark = lum < 95
def box(mask, x0, y0, x1, y1):
    m = mask[y0:y1, x0:x1]
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return None
    return [int(x0 + xs.min()), int(y0 + ys.min()), int(x0 + xs.max() + 1), int(y0 + ys.max() + 1)]
M = {}
M['title'] = box(white, 1080, 70, 1450, 150)
M['check'] = box(orange, 960, 65, 1075, 160)
M['flame'] = box(orange, 825, 185, 925, 300)
M['kcal_label'] = box(white, 920, 185, 1150, 222)
M['kcal_num'] = box(orange, 930, 225, 1045, 305)
M['kcal_unit'] = box(orange, 1045, 245, 1150, 305)
M['vdiv'] = box((lum > 70) & (lum < 160) & (sat < 70), 1192, 180, 1210, 305)
M['clock'] = box(white, 1240, 195, 1330, 290)
M['time_label'] = box(white, 1340, 185, 1520, 222)
M['time_num'] = box(white, 1335, 225, 1610, 300)
M['hdiv'] = box((lum > 70) & (sat < 80), 800, 325, 1610, 338)
M['rec_label'] = box(white, 812, 345, 990, 395)
for k, (y0, y1) in enumerate(((405, 482), (484, 560), (561, 637), (639, 715))):
    M['row%d' % k] = box((lum > 55), 805, y0, 1605, y1)
    M['row%d_icon' % k] = box(white, 840, y0 + 4, 935, y1 - 4)
    M['row%d_name' % k] = box(white, 945, y0 + 4, 1150, y1 - 4)
    M['row%d_count' % k] = box(white, 1280, y0 + 4, 1590, y1 - 4)
M['btn'] = box(orange, 860, 740, 1550, 870)
M['btn_icon'] = box(dark, 1030, 765, 1115, 835)
M['btn_text'] = box(dark, 1120, 765, 1380, 835)
M['tb_icon'] = box(orange, 40, 10, 125, 80)
M['tb_text'] = box(white, 125, 10, 262, 80)
for k in sorted(M):
    print(k, M[k])
# colours: panel fill (top / mid / bottom), row fill, row edge, panel edge, divider
def mean(x0, y0, x1, y1):
    return [round(v, 1) for v in a[y0:y1, x0:x1].reshape(-1, 3).mean(0)]
C = {'panel_top': mean(790, 50, 830, 60), 'panel_mid': mean(790, 500, 806, 600), 'panel_bot': mean(790, 860, 830, 880),
     'row_fill': mean(1200, 420, 1260, 470), 'row_edge_top': mean(1200, 408, 1260, 411), 'edge_left': mean(770, 300, 775, 600),
     'edge_top': mean(1000, 36, 1400, 41), 'hdiv': mean(900, M['hdiv'][1], 1500, M['hdiv'][3]) if M['hdiv'] else None,
     'btn_top': mean(950, 760, 1000, 770), 'btn_bot': mean(950, 835, 1000, 845), 'num_orange': mean(960, 250, 980, 270)}
for k, v in C.items():
    print('col', k, v)
json.dump({'boxes': M, 'colors': C}, open('x/m08.json', 'w'), indent=1)
