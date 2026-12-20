# make_clear_tex.py - stage clear textures cut from the designer's mockup (2026-11-27, HANDOFF 20)
#   python3 make_clear_tex.py <mockup png> <out dir>
# Mockup = the user's stage clear picture (1670 x 942). Layout space = 1672 x 941 (uispec.py), textures are scaled to
# 1920 / 1672 so one texel is one screen pixel at 1920 x 1080.
#   T_UI_Clear_Title    "STAGE CLEAR" lettering (orange 3D letters + glow) taken off the navy panel: per pixel the smallest alpha
#                       that explains the mockup colour over the panel colour of that row (alpha = max over r, g, b of
#                       (C - B) / (255 - B) and (B - C) / B), colour = (C - (1 - alpha) B) / alpha -> the same picture again
#                       when drawn over the panel colour, transparent glow edges
#   T_UI_Clear_Flame    the fire icon of the calorie bar, the same way over the bar colour
#   T_UI_Clear_SubShade the dark band behind the bunny line (black, alpha 0.62 in the middle, soft ends) - drawn, not cut
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter
S = 1920.0 / 1672.0
def load(path):
    return np.asarray(Image.open(path).convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(np.float32)
def unblend(C, B, a_floor=0.035):
    # C, B: (h, w, 3) floats 0..255 -> RGBA uint8 with the minimum alpha that keeps the colour in 0..255
    up = (C - B) / np.maximum(255.0 - B, 1.0)
    dn = (B - C) / np.maximum(B, 1.0)
    a = np.clip(np.max(np.maximum(up, dn), axis=2), 0.0, 1.0)
    a[a < a_floor] = 0.0
    F = np.where(a[..., None] > 0, (C - (1.0 - a[..., None]) * B) / np.maximum(a[..., None], 1e-4), 0.0)
    out = np.dstack([np.clip(F, 0, 255), a * 255.0])
    return Image.fromarray(out.round().astype(np.uint8), 'RGBA')
def scaled(im):
    w, h = im.size
    # premultiplied resize so transparent edges keep their colour
    a = np.asarray(im).astype(np.float32); pm = a.copy(); pm[..., :3] *= a[..., 3:4] / 255.0
    big = Image.fromarray(pm.round().astype(np.uint8), 'RGBA').resize((round(w * S), round(h * S)), Image.LANCZOS)
    b = np.asarray(big).astype(np.float32); al = b[..., 3:4] / 255.0
    b[..., :3] = np.where(al > 0, b[..., :3] / np.maximum(al, 1e-4), 0)
    return Image.fromarray(np.clip(b, 0, 255).round().astype(np.uint8), 'RGBA')
def row_bg(img, x_left, x_right, y0, y1):
    # the panel is a vertical gradient: per row, the mean of two thin strips just inside the panel edges
    rows = []
    for y in range(y0, y1):
        s = np.concatenate([img[y, x_left:x_left + 8], img[y, x_right - 8:x_right]], axis=0)
        rows.append(np.median(s, axis=0))
    return np.array(rows)
def main(src, out):
    os.makedirs(out, exist_ok=True)
    img = load(src)
    meta = {}
    # ---- title: box (828, 148) - (1546, 284) (letters end at y 278, the line under it starts at y 288), panel colour per row from x 792..800 and 1558..1566 ----
    x0, y0, x1, y1 = 828, 148, 1546, 284
    B = row_bg(img, 792, 1566, y0, y1)[:, None, :].repeat(x1 - x0, axis=1)
    t = unblend(img[y0:y1, x0:x1], B, 0.05)
    bb = t.getbbox(); t = t.crop(bb)
    box = [x0 + bb[0], y0 + bb[1], x0 + bb[2], y0 + bb[3]]
    t = scaled(t); t.save(out + 'T_UI_Clear_Title.png')
    meta['T_UI_Clear_Title'] = dict(box=box, offset=box[:2], size_px=list(t.size), note='STAGE CLEAR lettering off the panel colour')
    # ---- flame: box (872, 534) - (938, 596) over the calorie bar colour (row-wise, from x 842..850 and 940..946) ----
    x0, y0, x1, y1 = 872, 534, 940, 596
    B = row_bg(img, 840, 952, y0, y1)[:, None, :].repeat(x1 - x0, axis=1)
    f = unblend(img[y0:y1, x0:x1], B, 0.06)
    bb = f.getbbox(); f = f.crop(bb)
    box = [x0 + bb[0], y0 + bb[1], x0 + bb[2], y0 + bb[3]]
    f = scaled(f); f.save(out + 'T_UI_Clear_Flame.png')
    meta['T_UI_Clear_Flame'] = dict(box=box, offset=box[:2], size_px=list(f.size), note='fire icon off the calorie bar colour')
    # ---- orange button 3-slice (the mockup's 홈으로 button, deeper orange than the home T_UI_Orange9): box (832, 631) - (1186, 717)
    #      over the panel colour, then left cap 26 px + a clean 6 px middle column (x 892..898, left of the text) + right cap 26 px ----
    x0, y0, x1, y1 = 832, 631, 1186, 717
    B = row_bg(img, 792, 1566, y0, y1)[:, None, :].repeat(x1 - x0, axis=1)
    b = np.asarray(unblend(img[y0:y1, x0:x1], B, 0.05)).astype(np.float32)
    a = b[..., 3]; ys = np.where(a.max(axis=1) > 128)[0]; xs = np.where(a.max(axis=0) > 128)[0]
    by0, bx0 = max(ys.min() - 1, 0), max(xs.min() - 1, 0)
    b = b[by0:ys.max() + 2, bx0:xs.max() + 2]
    cap = 26; mid = b[:, 892 - x0 - bx0:892 - x0 - bx0 + 6]
    three = np.concatenate([b[:, :cap], mid, b[:, -cap:]], axis=1)
    bt = scaled(Image.fromarray(three.round().astype(np.uint8), 'RGBA')); bt.save(out + 'T_UI_Clear_BtnO.png')
    meta['T_UI_Clear_BtnO'] = dict(size_px=list(bt.size), cap=cap / (2 * cap + 6.0), rect=[x0 + bx0, y0 + by0, x0 + bx0 + int(b.shape[1]), y0 + by0 + int(b.shape[0])],
                                   note='3-slice: caps %d of %d px keep their size, the middle stretches' % (cap, 2 * cap + 6))
    # ---- subtitle band: 512 x 64, black, alpha 0.62 in the middle third, smooth to 0 at both ends and softer at top / bottom ----
    w, h = 512, 64
    xs = np.linspace(-1, 1, w); ys = np.linspace(-1, 1, h)
    ax = np.clip((1.0 - np.abs(xs)) / 0.45, 0, 1) ** 1.3
    ay = np.clip((1.0 - np.abs(ys)) / 0.5, 0, 1) ** 0.8
    a = (ay[:, None] * ax[None, :]) * 0.62
    band = np.zeros((h, w, 4), np.float32); band[..., 3] = a * 255
    Image.fromarray(band.round().astype(np.uint8), 'RGBA').save(out + 'T_UI_Clear_SubShade.png')
    meta['T_UI_Clear_SubShade'] = dict(size_px=[w, h], note='dark band behind the bunny line, stretched')
    json.dump(meta, open(out + '_meta_clear.json', 'w'), indent=1)
    print(json.dumps(meta))
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2].rstrip('/') + '/')
