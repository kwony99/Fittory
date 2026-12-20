# measure10.py - ink boxes / colours of the 훈련 보상 mockup (n10, 1672x941) for spec_training_reward.py -> x/m10.json
import json, numpy as np
from PIL import Image
a = np.asarray(Image.open('n10_reward.png').convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(float)
R, G, B = a[..., 0], a[..., 1], a[..., 2]
lum = a.mean(2); sat = a.max(2) - a.min(2)
white = (lum > 165) & (sat < 60); grey = (lum > 100) & (sat < 90) & (B > R + 10); orange = (R > 200) & (G > 95) & (G < 215) & (B < 100)
def box(mask, x0, y0, x1, y1):
    m = mask[y0:y1, x0:x1]; ys, xs = np.nonzero(m)
    return None if len(xs) == 0 else [int(x0 + xs.min()), int(y0 + ys.min()), int(x0 + xs.max() + 1), int(y0 + ys.max() + 1)]
def mean(x0, y0, x1, y1):
    return [round(v, 1) for v in a[y0:y1, x0:x1].reshape(-1, 3).mean(0)]
M = {'icon': box(orange, 195, 160, 270, 230), 'title': box(white, 285, 160, 520, 225),
     'card0': box((lum > 52) & (lum < 110) & (sat < 70), 175, 240, 830, 565), 'card1': box((lum > 52) & (lum < 110) & (sat < 70), 845, 240, 1500, 565),
     'c0_title': box(white, 520, 340, 740, 400), 'c1_title': box(white, 1190, 340, 1410, 400), 'c0_lock': box(grey, 600, 410, 660, 465),
     'stamp0': box(orange, 220, 605, 325, 712), 'stamp1': box(orange, 408, 605, 512, 712), 'line01': box(orange, 318, 650, 410, 668),
     'ring2': box(grey, 595, 605, 700, 712), 'gift2': box(orange, 620, 630, 676, 686), 'ring3': box(grey, 810, 630, 862, 686),
     'ring6': box(grey, 1350, 605, 1450, 712), 'gift6': box(grey, 1372, 630, 1428, 686), 'line23': box(grey, 700, 650, 815, 668),
     'lab0': box(white, 245, 710, 300, 748), 'lab6': box(white, 1375, 710, 1425, 748)}
C = {'card': mean(560, 480, 800, 540), 'line_grey': mean(720, 655, 800, 661), 'ring_fill': mean(640, 690, 655, 697)}
for k in sorted(M): print(k, M[k])
for k, v in C.items(): print('col', k, v)
json.dump({'boxes': M, 'colors': C}, open('x/m10.json', 'w'), indent=1)
