# measure text boxes in the mockups and estimate the font px (em) for Noto Sans CJK KR
import numpy as np, json, sys
from PIL import Image, ImageFont, ImageDraw
FONTS = {'Medium': '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc', 'Bold': '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 'Black': '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'}
KR = 1  # face index for KR in the TTC (0 JP, 1 KR, 2 SC, 3 TC, 4 HK)
def ink_bbox(img, box, pred):
    a = np.asarray(img.crop(box).convert('RGB')).astype(int)
    m = pred(a)
    ys, xs = np.where(m)
    if not len(ys): return None
    return (box[0] + xs.min(), box[1] + ys.min(), box[0] + xs.max() + 1, box[1] + ys.max() + 1)
def render_bbox(text, weight, px):
    f = ImageFont.truetype(FONTS[weight], px, index=KR)
    return f.getbbox(text)  # relative to the origin (left, top incl. ascent offset)
def fit_px(text, weight, h_target, w_target=None):
    best = None
    for px in np.arange(8, 120, 0.5):
        b = render_bbox(text, weight, px)
        h = b[3] - b[1]; w = b[2] - b[0]
        err = abs(h - h_target) + (abs(w - w_target) * 0.5 if w_target else 0)
        if best is None or err < best[0]: best = (err, px, w, h)
    return best
WHITE = lambda a: (a.min(-1) > 175)
DARK = lambda a: (a.max(-1) < 90)
ORANGE = lambda a: (a[..., 0] > 200) & (a[..., 1] > 120) & (a[..., 1] < 200) & (a[..., 2] < 110)
PRED = {'white': WHITE, 'dark': DARK, 'orange': ORANGE, 'light': lambda a: a.min(-1) > 140, 'darkonorange': lambda a: (a.max(-1) < 110)}
if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    import os
    out = json.load(open('x/text_sizes.json')) if os.path.exists('x/text_sizes.json') else {}
    for src, items in spec.items():
        img = Image.open(src)
        for name, text, weight, box, pred in items:
            bb = ink_bbox(img, box, PRED[pred])
            if bb is None:
                print(src, name, 'NO INK'); continue
            w, h = bb[2] - bb[0], bb[3] - bb[1]
            err, px, rw, rh = fit_px(text, weight, h, w)
            # px in mockup space -> UMG size at 1920x1080: em_1920 = px*1920/1672 ; UMG size = em_1920 * 72/96
            umg = px * 1920 / 1672 * 0.75
            out[src + ':' + name] = dict(text=text, weight=weight, ink=[int(v) for v in bb], px=float(px), umg=round(float(umg), 1), rendered_wh=[int(rw), int(rh)], ink_wh=[int(w), int(h)])
            print('%-14s %-22s %-6s ink %s  px %.1f  UMG %.1f  (ink %dx%d, rendered %dx%d)' % (src[:2], name, weight, bb, px, umg, w, h, rw, rh))
    json.dump(out, open('x/text_sizes.json', 'w'), ensure_ascii=False, indent=1)
