# make_reward_tex.py - pictures of the 훈련 보상 popup (n10, 2026-11-24, phase 6, HANDOFF 18-7)
#   T_UI_Rwd_Stamp   orange bunny stamp of a trained day, cut from n10 (day 1) inside its circle (the line to day 2 left out)
#   T_UI_Rwd_GiftW   the line gift of a reward day, cut from n10 (day 3) and made white (the popup tints it orange / grey-blue)
#   T_UI_RwdCard_<Skin> / T_UI_RwdBlur_<Skin> (Cook, Explorer, Police, Sailor, Winter): the locker's costume renders
#     (Docs/UI_Source/Locker/textures/T_UI_Skin_<Skin>.png, 512 on a blue backdrop) with the backdrop cut away (the card colour
#     shows around the bunny), the locked one blurred like the mockup cards; 384 x 384
#   python3 make_reward_tex.py <locker textures folder>  ->  x/out/*.png + entries in x/out/_meta.json and x/meta_reward.json
import sys, json, numpy as np
from PIL import Image, ImageFilter
S = 1920 / 1672
LOCKER = sys.argv[1] if len(sys.argv) > 1 else 'locker/'
A = np.asarray(Image.open('n10_reward.png').convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(np.float64)
meta_all = json.load(open('x/out/_meta.json')); meta = {}
def c2a(crop, bg):
    al = np.clip(np.maximum(np.where(crop > bg, (crop - bg) / np.maximum(255 - bg, 1e-3), 0), np.where(crop < bg, (bg - crop) / np.maximum(bg, 1e-3), 0)).max(-1), 0, 1)
    F = np.clip(bg + (crop - bg) / np.maximum(al, 1e-3)[..., None], 0, 255)
    return F, al
def save(name, rgba, box=None):
    rgba.save('x/out/%s.png' % name)
    meta[name] = {'src': 'n10_reward.png' if box else 'locker T_UI_Skin', 'box': box, 'offset': box[:2] if box else [0, 0], 'size_px': list(rgba.size)}
    print(name, rgba.size)
# stamp: circle around (272, 658), r 44.5 (+1.5 soft edge)
cx, cy, r = 272.0, 658.0, 44.5
X0, Y0, X1, Y1 = int(cx - r - 3), int(cy - r - 3), int(cx + r + 4), int(cy + r + 4)
crop = A[Y0:Y1, X0:X1]
bg = np.array([11.0, 34.0, 63.0])
F, al = c2a(crop, np.broadcast_to(bg, crop.shape))
yy, xx = np.mgrid[Y0:Y1, X0:X1]
dd = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
al *= np.clip(r + 1.5 - dd, 0, 1)
img = Image.fromarray(np.dstack([F, al * 255]).round().astype(np.uint8), 'RGBA')
save('T_UI_Rwd_Stamp', img.resize((round((X1 - X0) * S), round((Y1 - Y0) * S)), Image.LANCZOS), [X0, Y0, X1, Y1])
# white line gift from day 3 (orange on the ring's navy)
X0, Y0, X1, Y1 = 622, 634, 674, 684
crop = A[Y0:Y1, X0:X1]
al = np.clip((crop[..., 0] - bg[0]) / (255.0 - bg[0]), 0, 1)        # orange on navy: the red channel alone (smooth edges)
al = np.clip((al - 0.08) / 0.85, 0, 1)
W = np.full_like(crop, 255.0)
img = Image.fromarray(np.dstack([W, al * 255]).round().astype(np.uint8), 'RGBA')
save('T_UI_Rwd_GiftW', img.resize((round((X1 - X0) * S * 2), round((Y1 - Y0) * S * 2)), Image.LANCZOS), [X0, Y0, X1, Y1])   # x2: also the header icon
# costume cards: the bunny cut from the render's blue backdrop (a smooth gradient: fitted on the side / top strips, 2nd order),
# alpha from the colour distance to it, the biggest blob kept, holes filled, 1 px soft edge; the locked one blurred (premultiplied)
from scipy.ndimage import binary_fill_holes, gaussian_filter, label
N = 384
def matte(src):
    a = np.asarray(src).astype(np.float64); h, w, _ = a.shape
    yy, xx = np.mgrid[0:h, 0:w]; u = (xx - w / 2) / w; v = (yy - h / 2) / h
    strip = (np.abs(u) > 0.33) | (v < -0.42)
    Xm = np.stack([np.ones_like(u), u, v, u * u, v * v, u * v], -1)
    bgimg = np.zeros_like(a)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(Xm[strip], a[..., c][strip], rcond=None)
        bgimg[..., c] = Xm @ coef
    dist = np.abs(a - bgimg).max(-1)
    al = np.clip((dist - 16.0) / 22.0, 0, 1)
    lab, n = label(al > 0.5)
    if n:
        big = lab == (1 + np.argmax(np.bincount(lab.ravel())[1:]))
        big = binary_fill_holes(big)
        al = np.where(big, np.maximum(al, 0.0), 0.0); al[binary_fill_holes(big) & (al < 1)] = np.maximum(al, 1.0)[binary_fill_holes(big) & (al < 1)]
    al = gaussian_filter(al, 0.7)
    return a, np.clip(al, 0, 1)
for sk in ('Cook', 'Explorer', 'Police', 'Sailor', 'Winter'):
    src = Image.open(LOCKER + 'T_UI_Skin_%s.png' % sk).convert('RGB').resize((N, N), Image.LANCZOS)
    rgb, al = matte(src)
    save('T_UI_RwdCard_%s' % sk, Image.fromarray(np.dstack([rgb, al * 255]).round().astype(np.uint8), 'RGBA'))
    pm = rgb * al[..., None]
    pb = np.stack([gaussian_filter(pm[..., c], 5.0) for c in range(3)], -1); ab = gaussian_filter(al, 5.0)
    col = pb / np.maximum(ab, 1e-4)[..., None]
    gry = col.mean(2, keepdims=True); col = (col * 0.75 + gry * 0.25) * 0.92      # a little greyer and darker, like the mockup
    save('T_UI_RwdBlur_%s' % sk, Image.fromarray(np.dstack([np.clip(col, 0, 255), ab * 255]).round().astype(np.uint8), 'RGBA'))
meta_all.update(meta)
json.dump(meta_all, open('x/out/_meta.json', 'w'), indent=1); json.dump(meta, open('x/meta_reward.json', 'w'), indent=1)
