# make_locker_tex.py - locker UI textures (2026-11-20, HANDOFF 16)
#  T_UI_Skin_<Skin>.png  card pictures: cut out from the Unreal captures of skin_thumbs.py (thumb_<Skin>_ldr.png = colour over
#                        black, thumb_<Skin>_hdr.png alpha = 1 - coverage), un-premultiplied, + soft blue glow + floor shadow, 512x512
#  T_UI_Icon_Lock.png    padlock, white (tint in UMG)          T_UI_Icon_CheckW.png  check mark, white
#  T_UI_Icon_TurnL/R.png round arrows, white                   T_UI_Icon_Locker_O.png  bag icon orange (like Gear_O)
#  T_UI_Icon_Locker_M.png bag icon white with see-through details (tinted dark on the orange top-bar pill)
# Usage: python make_locker_tex.py <capture folder> <out folder>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
CAP = sys.argv[1] if len(sys.argv) > 1 else 'cap/'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'x/lt/'
os.makedirs(OUT, exist_ok=True)
SKINS = ['Default', 'Cook', 'Explorer', 'Police', 'Sailor', 'Winter']
def save(im, name):
    im.save(OUT + name + '.png')
    print(name, im.size)
# ---------- card pictures ----------
def thumb(skin, size=512, body_h=484, feet_y=500):
    ldr = np.asarray(Image.open(CAP + 'thumb_%s_ldr.png' % skin).convert('RGB')).astype(np.float32) / 255.0
    hdr = np.asarray(Image.open(CAP + 'thumb_%s_hdr.png' % skin).convert('RGBA')).astype(np.float32)
    a = np.clip(1.0 - hdr[..., 3] / 255.0, 0, 1)
    a = np.where(a < 0.02, 0.0, a)
    rgb = np.clip(ldr / np.maximum(a[..., None], 1e-3), 0, 1) * (a[..., None] > 0)
    ys, xs = np.where(a > 0.05)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    k = body_h / float(y1 - y0)
    cut = Image.fromarray(np.dstack([rgb * 255, a * 255]).astype(np.uint8), 'RGBA')
    W, H = cut.size
    cut = cut.resize((int(round(W * k)), int(round(H * k))), Image.LANCZOS)
    cx = (x0 + x1) / 2 * k
    ox = int(round(size / 2 - cx)); oy = int(round(feet_y - y1 * k))
    # glow + floor shadow under the bunny
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    g = np.exp(-(((xx - size / 2) / (size * 0.36)) ** 2 + ((yy - size * 0.47) / (size * 0.42)) ** 2) * 1.6)
    glow = np.zeros((size, size, 4), np.float32)
    glow[..., 0], glow[..., 1], glow[..., 2] = 120, 165, 235
    glow[..., 3] = g * 0.42 * 255
    base = Image.fromarray(glow.astype(np.uint8), 'RGBA')
    sh = Image.new('L', (size, size), 0)
    ImageDraw.Draw(sh).ellipse([size / 2 - 118, feet_y - 16, size / 2 + 118, feet_y + 14], fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    shadow = Image.new('RGBA', (size, size), (4, 8, 16, 0)); shadow.putalpha(sh)
    base.alpha_composite(shadow)
    layer = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    layer.alpha_composite(cut, (max(ox, 0), max(oy, 0)), (max(-ox, 0), max(-oy, 0)))
    base.alpha_composite(layer)
    save(base, 'T_UI_Skin_' + skin)
# ---------- icons (drawn 4x, then reduced) ----------
SS = 4
def canvas(w, h):
    return Image.new('L', (w * SS, h * SS), 0)
def down(m, w, h):
    return m.resize((w, h), Image.LANCZOS)
def mono(mask, name):
    im = Image.new('RGBA', mask.size, (255, 255, 255, 0)); im.putalpha(mask); save(im, name)
def lock_mask(w=112, h=132):
    m = canvas(w, h); d = ImageDraw.Draw(m); s = SS
    d.rounded_rectangle([28 * s, 6 * s, 84 * s, 76 * s], radius=28 * s, outline=255, width=13 * s)   # shackle
    d.rectangle([28 * s, 46 * s, 84 * s, 76 * s], fill=0)
    d.rectangle([28 * s, 40 * s, 41 * s, 66 * s], fill=255); d.rectangle([71 * s, 40 * s, 84 * s, 66 * s], fill=255)
    d.rounded_rectangle([8 * s, 56 * s, 104 * s, 128 * s], radius=18 * s, fill=255)                 # body
    d.ellipse([47 * s, 74 * s, 65 * s, 92 * s], fill=0)                                                # keyhole
    d.polygon([(51 * s, 86 * s), (61 * s, 86 * s), (63 * s, 110 * s), (49 * s, 110 * s)], fill=0)
    return down(m, w, h)
def check_mask(w=104, h=88):
    m = canvas(w, h); d = ImageDraw.Draw(m); s = SS
    pts = [(16 * s, 46 * s), (40 * s, 70 * s), (88 * s, 18 * s)]
    d.line(pts, fill=255, width=17 * s, joint='curve')
    for (x, y) in pts:
        d.ellipse([x - 8.5 * s, y - 8.5 * s, x + 8.5 * s, y + 8.5 * s], fill=255)
    return down(m, w, h)
def turn_mask(cw, w=96, h=96):
    import math
    m = canvas(w, h); d = ImageDraw.Draw(m); s = SS
    cx, cy, r, sw = 48 * s, 50 * s, 30 * s, 10 * s
    d.arc([cx - r, cy - r, cx + r, cy + r], start=330, end=330 + 270, fill=255, width=sw)
    th = math.radians(330 + 270)
    px, py = cx + (r - sw / 2) * math.cos(th), cy + (r - sw / 2) * math.sin(th)
    tx, ty = -math.sin(th), math.cos(th)
    nx, ny = math.cos(th), math.sin(th)
    tip = (px + tx * 20 * s, py + ty * 20 * s)
    b1 = (px - tx * 2 * s + nx * 17 * s, py - ty * 2 * s + ny * 17 * s)
    b2 = (px - tx * 2 * s - nx * 17 * s, py - ty * 2 * s - ny * 17 * s)
    d.polygon([tip, b1, b2], fill=255)
    m = down(m, w, h)
    return m if cw else m.transpose(Image.FLIP_LEFT_RIGHT)
def bag_masks(w=128, h=128):
    s = SS
    shape = canvas(w, h); d = ImageDraw.Draw(shape)
    d.rounded_rectangle([38 * s, 8 * s, 90 * s, 48 * s], radius=17 * s, outline=255, width=10 * s)   # handle
    d.rounded_rectangle([14 * s, 34 * s, 114 * s, 62 * s], radius=12 * s, fill=255)                 # lid
    d.rounded_rectangle([8 * s, 54 * s, 120 * s, 120 * s], radius=17 * s, fill=255)                 # body
    det = canvas(w, h); dd = ImageDraw.Draw(det)
    dd.rectangle([14 * s, 59 * s, 114 * s, 64 * s], fill=255)                                          # seam under the lid
    dd.rounded_rectangle([55 * s, 50 * s, 73 * s, 70 * s], radius=5 * s, fill=255)                    # clasp
    dd.rounded_rectangle([29 * s, 74 * s, 38 * s, 104 * s], radius=4 * s, fill=255)                   # slots
    dd.rounded_rectangle([90 * s, 74 * s, 99 * s, 104 * s], radius=4 * s, fill=255)
    return down(shape, w, h), down(det, w, h)
def orange_icon(shape, det, name):
    w, h = shape.size
    a = np.asarray(shape).astype(np.float32) / 255
    dt = np.asarray(det).astype(np.float32) / 255
    out_a = np.asarray(shape.filter(ImageFilter.MaxFilter(7))).astype(np.float32) / 255     # dark rim around the shape
    yy = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    top, bot = np.array([255, 196, 92]), np.array([242, 140, 24])
    col = top[None, None, :] * (1 - yy[..., None]) + bot[None, None, :] * yy[..., None]
    dark = np.array([48, 26, 6], np.float32)
    rgb = dark[None, None, :] * (1 - a[..., None]) + col * a[..., None]
    rgb = rgb * (1 - dt[..., None] * 0.85) + dark[None, None, :] * dt[..., None] * 0.85
    alpha = np.maximum(out_a * 0.9, a)
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8), 'RGBA')
    save(im, name)
if __name__ == '__main__':
    for sk in SKINS:
        thumb(sk)
    mono(lock_mask(), 'T_UI_Icon_Lock')
    mono(check_mask(), 'T_UI_Icon_CheckW')
    mono(turn_mask(True), 'T_UI_Icon_TurnR')
    mono(turn_mask(False), 'T_UI_Icon_TurnL')
    shape, det = bag_masks()
    orange_icon(shape, det, 'T_UI_Icon_Locker_O')
    mm = np.clip(np.asarray(shape).astype(np.float32) - np.asarray(det).astype(np.float32), 0, 255).astype(np.uint8)
    mono(Image.fromarray(mm, 'L'), 'T_UI_Icon_Locker_M')
