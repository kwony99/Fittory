# title_prep.py - title screen pictures (modeler, 12/09 evening) -> UE textures + layout (HANDOFF.md 49).
# Plain python with numpy + Pillow + opencv (the jelly env has them). Run from this folder:  python title_prep.py
#   source/  the files as the modeler sent them (title_bg = background without UI, title_mock = the finished screen,
#            logo, banner, btn_start_light / _dark, btn_exit_light / _dark, corner_frame = the 4 corners in one picture)
#   -> textures/T_Title_*.png (trimmed to their visible box, resized to 1.5 x their 1080p size, background as is)
#   -> title_layout.json  (each piece's 1080p size and place, found by matching it against title_mock.png)
#   -> preview.png (the layout drawn on the background, should look like title_mock.png) + the mean pixel difference
import json, os
import numpy as np, cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'source'); OUT = os.path.join(HERE, 'textures')
K = 1.5          # texture px per 1080p screen px (sharp at 1440p, still more than half size at 1080p = no flicker without mips)
os.makedirs(OUT, exist_ok=True)
def rgba(name):
    return Image.open(os.path.join(SRC, name + '.png')).convert('RGBA')
def bbox(im):
    a = np.array(im)[..., 3]; ys, xs = np.where(a > 8)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
mock = cv2.cvtColor(np.array(rgba('title_mock').convert('RGB')), cv2.COLOR_RGB2BGR)
def match(im, lo, hi, n, region):
    a = np.array(im); rgb = cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2BGR); al = a[..., 3]
    x0, y0, x1, y1 = region; img = mock[y0:y1, x0:x1]
    def best(scales):
        b = None
        for s in scales:
            w = int(round(a.shape[1] * s)); h = int(round(a.shape[0] * s))
            if w >= img.shape[1] or h >= img.shape[0] or w < 10:
                continue
            t = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_AREA)
            m = ((cv2.resize(al, (w, h), interpolation=cv2.INTER_AREA) > 200) * 255).astype(np.uint8)
            r = cv2.matchTemplate(img, t, cv2.TM_SQDIFF, mask=cv2.merge([m, m, m])) / max(1, (m > 0).sum())
            mn, _, loc, _ = cv2.minMaxLoc(r)
            if b is None or mn < b[0]:
                b = (mn, s, loc[0] + x0, loc[1] + y0)
        return b
    b = best(np.linspace(lo, hi, n)); st = (hi - lo) / n
    return best(np.linspace(b[1] - st, b[1] + st, 15))
def save(im, name, disp):
    w, h = max(1, round(disp[0] * K)), max(1, round(disp[1] * K))
    if im.size != (w, h):
        im = im.resize((w, h), Image.LANCZOS)
    im.save(os.path.join(OUT, name + '.png'))
    return [w, h]
spec = {'screen': [1920, 1080], 'k': K, 'items': {}}
bg = rgba('title_bg'); bg.save(os.path.join(OUT, 'T_Title_BG.png'))
spec['items']['BG'] = {'tex': 'T_Title_BG', 'fill': True, 'size': list(bg.size)}
for key, lo, hi, region in (('logo', 0.45, 0.75, (300, 80, 1600, 520)), ('banner', 0.25, 0.4, (500, 400, 1420, 540))):
    im = rgba(key); im = im.crop(bbox(im))
    e, s, x, y = match(im, lo, hi, 16, region)
    disp = [im.size[0] * s, im.size[1] * s]
    name = 'T_Title_' + key.capitalize()
    spec['items'][key.capitalize()] = {'tex': name, 'size': [round(disp[0], 1), round(disp[1], 1)], 'x': round(x + disp[0] / 2 - 960, 1), 'y': y,
                                       'px': save(im, name, disp), 'match_err': round(float(e), 1)}
pairs = {'Start': ('btn_start_light', 'btn_start_dark', (600, 560, 1320, 800)), 'Exit': ('btn_exit_light', 'btn_exit_dark', (600, 760, 1320, 1000))}
ims = {k: (rgba(a), rgba(b)) for k, (a, b, _) in pairs.items()}
bbs = [bbox(i) for p in ims.values() for i in p]
ub = [min(b[0] for b in bbs), min(b[1] for b in bbs), max(b[2] for b in bbs), max(b[3] for b in bbs)]   # one box for both states
for k, (light, dark) in ims.items():
    tb = bbox(light)
    e, s, x, y = match(light.crop(tb), 0.3, 0.5, 21, pairs[k][2])
    x0 = x - (tb[0] - ub[0]) * s; y0 = y - (tb[1] - ub[1]) * s
    disp = [(ub[2] - ub[0]) * s, (ub[3] - ub[1]) * s]
    px = save(light.crop(ub), 'T_Title_%s_Normal' % k, disp); save(dark.crop(ub), 'T_Title_%s_Pressed' % k, disp)
    spec['items'][k + 'Button'] = {'normal': 'T_Title_%s_Normal' % k, 'pressed': 'T_Title_%s_Pressed' % k, 'size': [round(disp[0], 1), round(disp[1], 1)],
                                   'x': round(x0 + disp[0] / 2 - 960, 1), 'y': round(y0, 1), 'px': px, 'match_err': round(float(e), 1)}
# corners: the 4 quarters of corner_frame at the top-left's scale, then placed by a small search near the screen corners
c = rgba('corner_frame'); W, H = c.size
tl = c.crop((0, 0, W // 2, H // 2)); tl = tl.crop(bbox(tl))
s = match(tl, 0.2, 0.5, 16, (0, 0, 400, 400))[1]
bgf = np.array(bg).astype(float); mk = np.array(rgba('title_mock').convert('RGB')).astype(float)
for k, q in {'TL': (0, 0, W // 2, H // 2), 'TR': (W // 2, 0, W, H // 2), 'BL': (0, H // 2, W // 2, H), 'BR': (W // 2, H // 2, W, H)}.items():
    im = c.crop(q); im = im.crop(bbox(im))
    disp = [im.size[0] * s, im.size[1] * s]
    a = np.array(im.resize((round(disp[0]), round(disp[1])), Image.LANCZOS)).astype(float); al = a[..., 3:4] / 255
    bx = 25 if k[1] == 'L' else 1920 - 25 - a.shape[1]; by = 25 if k[0] == 'T' else 1080 - 25 - a.shape[0]
    best = None
    for dy in range(-12, 13):
        for dx in range(-12, 13):
            x, y = bx + dx, by + dy
            reg = bgf[y:y + a.shape[0], x:x + a.shape[1], :3]
            err = np.abs(reg * (1 - al) + a[..., :3] * al - mk[y:y + a.shape[0], x:x + a.shape[1]]).mean()
            if best is None or err < best[0]:
                best = (err, x, y)
    mx = best[1] if k[1] == 'L' else 1920 - best[1] - disp[0]
    my = best[2] if k[0] == 'T' else 1080 - best[2] - disp[1]
    spec['items']['Corner' + k] = {'tex': 'T_Title_Corner_' + k, 'size': [round(disp[0], 1), round(disp[1], 1)], 'corner': k,
                                   'mx': round(mx, 1), 'my': round(my, 1), 'px': save(im, 'T_Title_Corner_' + k, disp), 'match_err': round(float(best[0]), 1)}
json.dump(spec, open(os.path.join(HERE, 'title_layout.json'), 'w'), indent=1)
prev = bg.copy()
for k, it in spec['items'].items():
    if it.get('fill'):
        continue
    w, h = it['size']
    im = Image.open(os.path.join(OUT, (it.get('tex') or it['normal']) + '.png')).resize((round(w), round(h)), Image.LANCZOS)
    if 'corner' in it:
        x = it['mx'] if it['corner'][1] == 'L' else 1920 - it['mx'] - w; y = it['my'] if it['corner'][0] == 'T' else 1080 - it['my'] - h
    else:
        x = 960 + it['x'] - w / 2; y = it['y']
    prev.alpha_composite(im, (round(x), round(y)))
prev.convert('RGB').save(os.path.join(HERE, 'preview.png'))
d = np.abs(np.array(prev.convert('RGB')).astype(int) - mk.astype(int)).mean(axis=2)
print(json.dumps({k: {kk: v for kk, v in it.items() if kk in ('size', 'x', 'y', 'mx', 'my', 'match_err')} for k, it in spec['items'].items()}, ensure_ascii=False))
print('preview vs mock: mean diff %.2f, 99th percentile %.1f' % (d.mean(), np.percentile(d, 99)))
