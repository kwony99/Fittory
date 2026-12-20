# measure09.py - ink boxes / colours of the 훈련 기록 mockup (n09, 1672x941) for spec_training_record.py -> x/m09.json
import json, numpy as np
from PIL import Image
a = np.asarray(Image.open('n09_record.png').convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(float)
R, G, B = a[..., 0], a[..., 1], a[..., 2]
lum = a.mean(2); sat = a.max(2) - a.min(2)
white = (lum > 165) & (sat < 60); grey = (lum > 110) & (sat < 70); orange = (R > 200) & (G > 95) & (G < 215) & (B < 100)
def box(mask, x0, y0, x1, y1):
    m = mask[y0:y1, x0:x1]; ys, xs = np.nonzero(m)
    return None if len(xs) == 0 else [int(x0 + xs.min()), int(y0 + ys.min()), int(x0 + xs.max() + 1), int(y0 + ys.max() + 1)]
def mean(x0, y0, x1, y1):
    return [round(v, 1) for v in a[y0:y1, x0:x1].reshape(-1, 3).mean(0)]
M = {'icon': box(orange, 195, 155, 270, 230), 'title': box(white, 285, 160, 520, 225), 'close': box(white, 1420, 165, 1485, 220),
     'chev_l': box(grey, 295, 265, 330, 310), 'month': box(white, 380, 260, 620, 310), 'chev_r': box(grey, 670, 265, 705, 310),
     'wd0': box(grey, 225, 340, 265, 372), 'wd6': box(grey, 740, 340, 775, 372), 'n1': box(white, 225, 400, 265, 440),
     'n7': box(white, 740, 400, 775, 440), 'n29': box(grey, 220, 685, 265, 722), 'dot3': box(orange, 400, 436, 430, 455),
     'sel20': box(orange, 630, 525, 712, 600), 'n20': box(lum < 100, 645, 540, 700, 585), 'n21': box(grey, 735, 545, 780, 580),
     'daytitle': box(white, 860, 240, 1220, 290), 'sum_box': box((lum > 40) & (lum < 90), 850, 298, 1495, 426),
     'sum_tl': box(grey, 940, 315, 1085, 348), 'sum_t': box(white, 950, 355, 1070, 410), 'sum_kl': box(grey, 1240, 315, 1425, 348),
     'sum_k': box(orange, 1240, 355, 1425, 410), 'count': box(white, 860, 435, 1065, 478),
     'it0_bar': box((lum > 45) & (lum < 95) & (sat < 70), 850, 490, 1465, 550), 'it0_clock': box(white, 860, 505, 895, 535),
     'it0_time': box(white, 900, 500, 1100, 540), 'it0_dur': box(white, 1380, 500, 1445, 540), 'it0_text': box(white, 860, 568, 1210, 608),
     'it0_kcal': box(orange, 1320, 568, 1450, 608), 'it1_bar': box((lum > 45) & (lum < 95) & (sat < 70), 850, 626, 1465, 688),
     'scroll_thumb': box((lum > 90) & (lum < 170), 1478, 490, 1492, 760)}
C = {'panel': mean(170, 250, 178, 600), 'panel_top': mean(400, 140, 600, 150), 'cal_box': mean(200, 300, 220, 330), 'sum_box': mean(880, 400, 940, 415),
     'bar': mean(1200, 500, 1300, 540), 'grey_text': mean(*M['wd0']) if M['wd0'] else None, 'line': mean(300, 461, 700, 463), 'vdiv': mean(834, 400, 838, 600),
     'edge': mean(152, 300, 154, 600), 'bg_dim': mean(40, 40, 100, 100)}
for k in sorted(M): print(k, M[k])
for k, v in C.items(): print('col', k, v)
json.dump({'boxes': M, 'colors': C}, open('x/m09.json', 'w'), indent=1)
