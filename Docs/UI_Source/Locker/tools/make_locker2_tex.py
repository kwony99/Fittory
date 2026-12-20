# make_locker2_tex.py - textures of the new locker (mockups n11 / n12, 2026-11-24, HANDOFF 18-4)
#  T_UI_SkinHead_<Skin>  card portraits 465x384 (= card 276x223 mockup px x S x 1.5), cut out of the skin_thumbs.py captures
#                        thumb_<Skin>_card_ldr/hdr.png (tag '_card': w 1000, h 920, ss 1, dist 760, dir_yaw 138, cz 232, tz 240, fov 28)
#  T_UI_SkinGray_<Skin>  the same picture in grey (locked card, like n11)                        (not for Default)
#  T_UI_CharHead_Bunny   left 'character' card portrait 289x363 (card 168x211)
#  T_UI_CharSil_Cat / _Robot  grey silhouettes cut from n11 (the lock is drawn on top by the UI)
#  T_UI_SkinCard_Navy    card background: rounded rect, navy gradient + light edge (n12)
#  T_UI_Icon_Lock2       white padlock (n11 locked cards)          T_UI_Badge_Check  dark round badge + orange check
#  T_UI_Icon_Exit        door + arrow (white, n12 나가기)           T_UI_Icon_Toolbox  orange tool box (n12 title)
# python3 make_locker2_tex.py <capture folder> <out folder>   (n11_locker_locked.png, n12_locker_open.png, uiextract.py in the cwd)
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
import uiextract as UX
CAP = sys.argv[1] if len(sys.argv) > 1 else 'cap2/'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'x/lt2/'
os.makedirs(OUT, exist_ok=True)
S = 1920 / 1672
SKINS = ['Default', 'Cook', 'Explorer', 'Police', 'Sailor', 'Winter']
META = {}
def save(im, name, note=''):
    im.save(OUT + name + '.png'); META[name] = {'size_px': list(im.size), 'note': note}; print(name, im.size)
def cutout(skin):
    # FinalColorLDR over black + SceneColorHDR alpha (= 1 - opacity) -> straight RGBA (float 0..1)
    ldr = np.asarray(Image.open(CAP + 'thumb_%s_card_ldr.png' % skin).convert('RGB')).astype(np.float32) / 255
    hdr = np.asarray(Image.open(CAP + 'thumb_%s_card_hdr.png' % skin).convert('RGBA')).astype(np.float32)
    a = np.clip(1 - hdr[..., 3] / 255, 0, 1); a = np.where(a < 0.02, 0, a)
    rgb = np.clip(ldr / np.maximum(a[..., None], 1e-3), 0, 1) * (a[..., None] > 0)
    return rgb, a
def resize_rgba(rgb, a, box, size):
    # crop box (float px) + premultiplied resize (no dark fringe) -> PIL RGBA
    x0, y0, x1, y1 = box
    pm = np.dstack([rgb * a[..., None], a]) * 255
    im = Image.fromarray(np.clip(pm, 0, 255).astype(np.uint8), 'RGBA')
    im = im.transform(size, Image.EXTENT, (x0, y0, x1, y1), Image.BICUBIC)
    big = np.asarray(im).astype(np.float32)
    al = big[..., 3:4]
    big[..., :3] = np.where(al > 0.5, big[..., :3] * 255 / np.maximum(al, 1e-3), 0)
    return Image.fromarray(np.clip(big, 0, 255).astype(np.uint8), 'RGBA')
# crop boxes in the 1000x920 capture: 2.55 capture px per mockup px (head = hat top 370 .. chin 670 in the capture -> 118 px,
# about the size of the mockup heads), hat top 44 px under the card top, chin 162 (just above the name strip), head centre x 495.
# The long upright ear is cut at the card top (the mockup bunny has short ears). Same camera for every skin -> cards line up.
SKIN_BOX = (143.1, 256.9, 846.9, 825.6)       # card 276x223 (whole card, the strip covers the bottom 46 px)
CHAR_BOX = (280.8, 274.8, 709.2, 812.8)       # left card 168x211 (chin 155 px under the card top)
CW, CH = int(round(276 * S * 1.5)), int(round(223 * S * 1.5))
for skin in SKINS:
    rgb, a = cutout(skin)
    head = resize_rgba(rgb, a, SKIN_BOX, (CW, CH))
    save(head, 'T_UI_SkinHead_' + skin, 'card portrait, card 276x223 mockup px')
    if skin != 'Default':
        h = np.asarray(head).astype(np.float32)
        Y = (0.2126 * h[..., 0] + 0.7152 * h[..., 1] + 0.0722 * h[..., 2]) / 255
        al = h[..., 3] / 255
        Y = ndi.gaussian_filter(Y * al, 1.5) / np.maximum(ndi.gaussian_filter(al, 1.5), 1e-3)   # soften small details (eyes, stitches)
        g = 54 + 56 * np.clip(Y, 0, 1)            # n11: bright parts ~ (101, 105, 112), dark caps ~ (60, 66, 75)
        out = np.dstack([g * 0.97, g * 1.0, g * 1.08, h[..., 3]])
        save(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA'), 'T_UI_SkinGray_' + skin, 'locked card (grey like n11)')
    if skin == 'Default':
        save(resize_rgba(rgb, a, CHAR_BOX, (int(round(168 * S * 1.5)), int(round(211 * S * 1.5)))), 'T_UI_CharHead_Bunny', 'left card 168x211')
# ---------- grey character silhouettes from n11 (lock area repainted with the grey) ----------
n11 = np.asarray(Image.open('n11_locker_locked.png').convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(np.float32)
for name, box in [('Cat', (50, 443, 214, 624)), ('Robot', (50, 643, 214, 848))]:
    x0, y0, x1, y1 = box
    c = n11[y0:y1, x0:x1]
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    grey = (np.abs(r - g) < 22) & (np.abs(g - b) < 26) & (r > 80)
    m = ndi.binary_closing(grey, iterations=3)
    m = ndi.binary_fill_holes(m)
    lab, n = ndi.label(m); sizes = ndi.sum(np.ones_like(r), lab, range(1, n + 1)); m = lab == (1 + int(np.argmax(sizes)))
    m = ndi.binary_opening(m, iterations=1)
    al = ndi.gaussian_filter(m.astype(np.float32), 0.7)
    img = np.zeros(c.shape[:2] + (4,), np.float32); img[..., 0], img[..., 1], img[..., 2] = 109, 113, 121; img[..., 3] = np.clip(al * 1.15, 0, 1) * 255
    im = Image.fromarray(img.astype(np.uint8), 'RGBA').resize((int(round((x1 - x0) * S * 1.5)), int(round((y1 - y0) * S * 1.5))), Image.LANCZOS)
    META_BOX = box
    save(im, 'T_UI_CharSil_' + name, 'from n11 box %s' % (box,))
# ---------- card background (navy gradient + light edge), drawn at 4x then reduced ----------
def card_bg(w, h, r, top, bot, etop, ebot, ew, ss=4):
    W, H = int(round(w * ss)), int(round(h * ss))
    t = np.linspace(0, 1, H)[:, None, None]
    fill = (np.array(top)[None, None] * (1 - t) + np.array(bot)[None, None] * t) * np.ones((1, W, 1))
    edge = (np.array(etop)[None, None] * (1 - t) + np.array(ebot)[None, None] * t) * np.ones((1, W, 1))
    outer = Image.new('L', (W, H), 0); ImageDraw.Draw(outer).rounded_rectangle([0, 0, W - 1, H - 1], radius=int(r * ss), fill=255)
    e = int(round(ew * ss))
    inner = Image.new('L', (W, H), 0); ImageDraw.Draw(inner).rounded_rectangle([e, e, W - 1 - e, H - 1 - e], radius=max(int(r * ss) - e, 0), fill=255)
    oa = np.asarray(outer).astype(np.float32) / 255; ia = np.asarray(inner).astype(np.float32) / 255
    rgb = fill * ia[..., None] + edge * (1 - ia[..., None])
    out = np.dstack([rgb, oa * 255])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA').resize((int(round(w)), int(round(h))), Image.LANCZOS)
k = 1.5 * S   # texture px per mockup px
save(card_bg(276 * k, 223 * k, 12 * k, (18, 53, 69), (5, 37, 51), (96, 131, 151), (48, 84, 102), 1.6 * k), 'T_UI_SkinCard_Navy', 'card bg 276x223')
# ---------- padlock (n11): white shackle, lavender-white body, black keyhole ----------
def padlock(w=34, h=41, ss=8):
    W, H = w * ss, h * ss
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    bx0, by0, bx1, by1 = 2.5 * ss, 17 * ss, (w - 2.5) * ss, (h - 3) * ss
    # shadow
    sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).rounded_rectangle([bx0, by0 + 1.5 * ss, bx1, by1 + 1.5 * ss], radius=4 * ss, fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(1.6 * ss))
    shadow = Image.new('RGBA', (W, H), (10, 14, 30, 0)); shadow.putalpha(sh)
    im.alpha_composite(shadow)
    # shackle (a thick arch)
    sw = 4.6 * ss; cx = w * ss / 2; rx = 8.2 * ss
    d.rounded_rectangle([cx - rx, 3 * ss, cx + rx, by0 + 6 * ss], radius=int(rx), outline=(40, 44, 60, 200), width=int(sw + 1.4 * ss))
    d.rounded_rectangle([cx - rx + 0.7 * ss, 3.7 * ss, cx + rx - 0.7 * ss, by0 + 6 * ss], radius=int(rx), outline=(246, 247, 252, 255), width=int(sw))
    # body: dark rim, then a lavender-white gradient
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=int(4 * ss), fill=(38, 40, 58, 230))
    body = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([bx0 + 1.1 * ss, by0 + 1.1 * ss, bx1 - 1.1 * ss, by1 - 1.1 * ss], radius=int(3.2 * ss), fill=255)
    t = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([214, 216, 246]), np.array([252, 252, 255])
    g = (top * (1 - t)[..., None] + bot * t[..., None]) * np.ones((1, W, 1))
    body = Image.fromarray(np.dstack([g, np.asarray(m)]).astype(np.uint8), 'RGBA')
    im.alpha_composite(body)
    # keyhole
    kx, ky = cx, by0 + (by1 - by0) * 0.42
    d.ellipse([kx - 2.6 * ss, ky - 2.6 * ss, kx + 2.6 * ss, ky + 2.6 * ss], fill=(12, 12, 16, 255))
    d.polygon([(kx - 1.5 * ss, ky + 0.5 * ss), (kx + 1.5 * ss, ky + 0.5 * ss), (kx + 2.2 * ss, ky + 8.2 * ss), (kx - 2.2 * ss, ky + 8.2 * ss)], fill=(12, 12, 16, 255))
    return im.resize((w * 3, h * 3), Image.LANCZOS)
save(padlock(), 'T_UI_Icon_Lock2', 'padlock 34x41 mockup px (drawn)')
# ---------- icons ----------
img, off, sz = UX.extract('n12_locker_open.png', (1474, 18, 1530, 62), 'mono', lo=40, hi=120, bgcol=(1, 42, 67))
save(img, 'T_UI_Icon_Exit', 'n12 exit icon')
img, off, sz = UX.extract('n12_locker_open.png', (44, 14, 120, 76), 'flood', lo=26, hi=70)
save(img, 'T_UI_Icon_Toolbox', 'n12 title icon')
SS = 4; D = 44
m = Image.new('RGBA', (D * SS, D * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(m)
d.ellipse([1 * SS, 1 * SS, (D - 1) * SS, (D - 1) * SS], fill=(28, 18, 10, 255))
d.ellipse([3 * SS, 3 * SS, (D - 3) * SS, (D - 3) * SS], fill=(52, 34, 18, 255))
pts = [(12 * SS, 23 * SS), (19.5 * SS, 30 * SS), (33 * SS, 15 * SS)]
d.line(pts, fill=(255, 172, 40, 255), width=int(5.2 * SS), joint='curve')
for (x, y) in pts:
    d.ellipse([x - 2.6 * SS, y - 2.6 * SS, x + 2.6 * SS, y + 2.6 * SS], fill=(255, 172, 40, 255))
save(m.resize((D * 2, D * 2), Image.LANCZOS), 'T_UI_Badge_Check', 'drawn: dark badge + orange check (44 mockup px)')
json.dump(META, open(OUT + '_meta_locker2.json', 'w'), indent=1)
