# make_gamehud_tex.py - cut the game HUD pictures out of the designer mockups (2026-11-30, HANDOFF 24)
# Run in Docs/UI_Source/GameHUD/:  python3 tools/make_gamehud_tex.py   (needs Pillow, numpy, scipy, OpenCV)
# In: mockups/m05..m10_*.png (1672x941, m05 912x124). Out: textures/T_GH_*.png + textures/_meta.json + textures/_sheet.png
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from uiextract import extract, checker
M = os.path.join(ROOT, 'mockups') + '/'; OUT = os.path.join(ROOT, 'textures') + '/'
os.makedirs(OUT, exist_ok=True)
S = 1920 / 1672
meta = {}
def save(name, img, src='', box=None, off=None):
    img.save(OUT + name + '.png'); meta[name] = {'src': src, 'box': box, 'offset': off, 'size_px': list(img.size)}
def cut(name, src, box, **kw):
    img, off, _ = extract(M + src, box, kw.pop('mode', 'flood'), **kw)
    save(name, img, src, list(box), [int(off[0]), int(off[1])]); return img
def to_white(img):
    a = np.asarray(img).astype(np.float32).copy(); a[..., :3] = 255; return Image.fromarray(a.astype(np.uint8), 'RGBA')
def crisp_up(img, height):
    # bigger white icon from a small one: smooth the alpha up, then sharpen the edge (silhouettes stay crisp)
    a = np.asarray(img).astype(np.float32)[..., 3] / 255
    k = height / a.shape[0]
    z = ndi.zoom(np.pad(a, 2), k, order=3)
    z = np.clip((z - 0.5) * 2.2 + 0.5, 0, 1)
    z = ndi.gaussian_filter(z, 0.6)
    out = np.zeros(z.shape + (4,), np.uint8); out[..., :3] = 255; out[..., 3] = np.clip(z * 255, 0, 255).astype(np.uint8)
    im = Image.fromarray(out, 'RGBA'); return im.crop(im.getbbox())
# ---- m06 tutorial start: book, step icons, chevron
T6 = 'm06_tutorial_start.png'
cut('T_GH_Icon_Book', T6, (487, 276, 536, 320))
steps = {}
for nm, box in (('Warmup', (548, 405, 600, 456)), ('Squat', (725, 408, 773, 455)), ('Oblique', (908, 408, 947, 456)), ('Lunge', (1073, 402, 1131, 458))):
    steps[nm] = cut('T_GH_Step_' + nm, T6, box, lo=22, hi=70)
cut('T_GH_Chevron', T6, (652, 438, 672, 462), lo=10, hi=40)
# ---- m09 chapter start: flag, home
T9 = 'm09_chapter_start.png'
cut('T_GH_Icon_Flag', T9, (512, 382, 554, 431))
cut('T_GH_Icon_Home', T9, (1080, 526, 1136, 574), mode='mono', lo=40, hi=120)
# ---- m08 tutorial clear: check, retry
T8 = 'm08_tutorial_clear.png'
cut('T_GH_Icon_Check', T8, (666, 385, 723, 442))
cut('T_GH_Icon_Retry', T8, (1000, 488, 1050, 540), mode='mono', lo=40, hi=120)
# ---- m10 running HUD: jump squat card icon (white)
T10 = 'm10_running_hud.png'
js = cut('T_GH_Card_JumpSquat', T10, (1326, 114, 1382, 210), mode='mono', lo=40, hi=130)
CARD_H = js.size[1]
# the other card icons: the step icons cut again from a 3x Lanczos upscale (thin lines stay smooth), made white,
# scaled to the jump squat icon height
def cut_up(src, box, k=3, mode='flood', **kw):
    big = Image.open(M + src).convert('RGB'); x0, y0, x1, y1 = box
    big = big.crop((x0 - 4, y0 - 4, x1 + 4, y1 + 4)).resize(((x1 - x0 + 8) * k, (y1 - y0 + 8) * k), Image.LANCZOS)
    tmp = OUT + '_tmp_up.png'; big.save(tmp)
    img, off, _ = extract(tmp, (0, 0, big.width, big.height), mode, scale=1.0, **kw); os.remove(tmp); return img
for nm, box in (('Oblique', (908, 408, 947, 456)), ('HipCircle', (548, 405, 600, 456)), ('Lunge', (1073, 402, 1131, 458))):
    im = cut_up(T6, box, mode='mono', lo=45, hi=150)
    im = im.resize((max(1, round(im.width * CARD_H / im.height)), CARD_H), Image.LANCZOS)
    save('T_GH_Card_' + nm, im, T6, list(box), None)
# squat card = the jump squat card without its two arrows (same drawing as the designer's card)
jsa = np.asarray(js).copy(); cut_y = int(round(jsa.shape[0] * 0.80))
jsa[cut_y:, :, 3] = 0
sq = Image.fromarray(jsa, 'RGBA'); sq = sq.crop(sq.getbbox())
save('T_GH_Card_Squat', sq, T10, None, None)
# ---- m05 wind gauge: key, cell on, cell off (gauge pictures are kept at the m05 size; UMG sizes them)
T5 = 'm05_wind_gauge.png'
cut('T_GH_Gauge_Key', T5, (40, 14, 146, 110), scale=1.0, bgpred='notgold')   # 12/03: (36, 30, 132, 100) cut off the key's top / right / bottom
cut('T_GH_Gauge_CellOn', T5, (183, 24, 330, 102), scale=1.0, lo=20, hi=60)
cut('T_GH_Gauge_CellOff', T5, (748, 24, 884, 102), scale=1.0, lo=20, hi=60)
# ---- m07 exercise panel: squat demo picture (play button painted out, padded to 3:4)
import cv2
T7 = 'm07_exercise_panel.png'
a = np.asarray(Image.open(M + T7).convert('RGB'))
x0, y0, x1, y1 = 989, 305, 1283, 605
crop = a[y0:y1, x0:x1].copy()
mask = np.zeros(crop.shape[:2], np.uint8)
cv2.circle(mask, (1030 - x0, 589 - y0), 47, 255, -1)       # the round play button at the bottom left (with its outline)
crop = cv2.inpaint(crop, mask, 21, cv2.INPAINT_NS)
crop = np.asarray(Image.fromarray(crop))
h, w = crop.shape[:2]; H = int(round(w * 4 / 3)); top = (H - h) // 2; bot = H - h - top
def band(rows, n, fade_to):
    # n rows of a colour taken from the given rows, blurred across x so shoe shadows do not make stripes
    c = ndi.gaussian_filter1d(rows.astype(np.float32).mean(0), 25, axis=0)
    out = np.repeat(c[None], n, 0)
    t = np.linspace(0, 1, n)[:, None, None]
    return out * (1 - t) + np.asarray(fade_to, np.float32) * t
topband = band(crop[:6], top, crop[:6].reshape(-1, 3).mean(0))[::-1]
botband = band(crop[-6:], bot, crop[-6:].reshape(-1, 3).mean(0) * 0.985)
pad = np.concatenate([topband, crop.astype(np.float32), botband], 0)
img = Image.fromarray(np.clip(pad, 0, 255).astype(np.uint8))
img = img.resize((round(w * S), round(H * S)), Image.LANCZOS).convert('RGBA')
save('T_GH_Demo_Squat', img, T7, [x0, y0, x1, y1], None)
# ---- oblique demo picture: the UI team tile (source/T_UI_Oblique_Tile.png, exported from the game texture) without its
#      thin outline and rounded corners (corners painted in), padded to 3:4 the same way, same size as the squat picture
OBL = os.path.join(ROOT, 'source', 'T_UI_Oblique_Tile.png')
if os.path.exists(OBL):
    oa = np.asarray(Image.open(OBL).convert('RGBA'))
    ob = (92, 92, 1162, 1160)                       # inside the 4 px outline (tile 1254x1254, outline at 84..1170)
    oc = oa[ob[1]:ob[3], ob[0]:ob[2]]
    orgb = oc[..., :3].copy(); oal = oc[..., 3]; olum = orgb.astype(int).mean(2)
    oh, ow = oal.shape; om = np.zeros((oh, ow), np.uint8); R = 140
    for ys, xs in ((slice(0, R), slice(0, R)), (slice(0, R), slice(ow - R, ow)), (slice(oh - R, oh), slice(0, R)), (slice(oh - R, oh), slice(ow - R, ow))):
        om[ys, xs] = (((oal[ys, xs] < 250) | (olum[ys, xs] < 175)) * 255).astype(np.uint8)
    om = cv2.dilate(om, np.ones((9, 9), np.uint8))
    orgb = cv2.inpaint(orgb, om, 15, cv2.INPAINT_TELEA)
    OH = int(round(ow * 4 / 3)); otop = (OH - oh) // 2; obot = OH - oh - otop
    opad = np.concatenate([band(orgb[:6], otop, orgb[:6].reshape(-1, 3).mean(0))[::-1], orgb.astype(np.float32),
                           band(orgb[-6:], obot, orgb[-6:].reshape(-1, 3).mean(0) * 0.985)], 0)
    oimg = Image.fromarray(np.clip(opad, 0, 255).astype(np.uint8)).resize(meta['T_GH_Demo_Squat']['size_px'], Image.LANCZOS).convert('RGBA')
    save('T_GH_Demo_Oblique', oimg, 'source/T_UI_Oblique_Tile.png', list(ob), None)
# ---- made, not cut: rounded-corner cover (white = tinted in UMG; transparent inside a rounded rect), 64 px, radius 16
def corner_mask(n=64, r=16, ss=4):
    m = Image.new('L', (n * ss, n * ss), 255); ImageDraw.Draw(m).rounded_rectangle([0, 0, n * ss - 1, n * ss - 1], radius=r * ss, fill=0)
    m = m.resize((n, n), Image.LANCZOS); out = Image.new('RGBA', (n, n), (255, 255, 255, 0)); out.putalpha(m); return out
save('T_GH_CamMask9', corner_mask())
# ---- made: 9-slice rounded boxes with an outline (2026-11-30). UE 5.8 draws a ROUNDED_BOX outline even when the widget's
#      render opacity is 0 (the HUD fades with opacity), so outlined boxes are baked into small textures used as BOX brushes.
#      build_game_hud.py reads textures/_box9.json and swaps any rounded(fill, outline, ...) call with the same values.
NAVY = (5, 32, 54)
def _n3(c):
    return [round(float(v), 3) for v in c[:3]]
def _norm(fill, outline, ow, rad, scale):
    return {'fill': _n3(fill) + [round(float(fill[3]) if len(fill) > 3 else 1.0, 3)], 'outline': _n3(outline),
            'ow': round(float(ow), 3), 'rad': round(float(rad), 3), 'scale': round(float(scale), 5)}
def _btn(name, f, o, ow, r):
    # the three button states exactly as build_game_hud.btn_style() computes them
    return [(name + 'N', f, o, ow, r, S),
            (name + 'H', [min(255, v * 1.35 + 10) for v in f[:3]], [min(255, v * 1.15 + 20) for v in o[:3]], ow, r, S),
            (name + 'P', [v * 0.8 for v in f[:3]], o, ow, r, S)]
BOX9 = [('Panel', NAVY, (24, 44, 70), 2.0, 18, S),                       # camera panel, exercise panel
        ('Card', (3, 28, 55, 0.94), (46, 105, 155), 2.0, 18, S),          # action card
        ('Gauge', (5, 25, 41), (40, 82, 120), 4.0, 22, 1.0),              # wind gauge (912 x 124 widget units)
        ('Badge', (4, 22, 48, 0.92), (40, 78, 128), 1.5, 19, S),          # camera "인식 중" badge
        ('DemoFrame', (0, 0, 0, 0.0), (150, 172, 195), 2.5, 14, S), ('CamFrame', (0, 0, 0, 0.0), (155, 166, 188), 2.5, 14, S),
        ('CheckBar', (22, 59, 84), (52, 95, 128), 2.0, 14, S), ('StepBox', (25, 52, 74, 0.92), (49, 76, 100), 2.0, 14, S)]
BOX9 += _btn('HomeBtn', (0, 24, 44), (130, 164, 195), 2.0, 14) + _btn('RetryBtn', (6, 43, 73), (110, 220, 240), 2.0, 14)
def box9(fill, outline, ow, rad, scale, ss=8):
    import math
    r = rad * scale; w = ow * scale
    c = int(math.ceil(r + 1)); n = 2 * c + 2
    def rr(inset, radius):
        m = Image.new('L', (n * ss, n * ss), 0)
        ImageDraw.Draw(m).rounded_rectangle([inset * ss, inset * ss, (n - inset) * ss - 1, (n - inset) * ss - 1], radius=max(0.0, radius) * ss, fill=255)
        return np.asarray(m.resize((n, n), Image.BOX)).astype(np.float32) / 255
    outer = rr(0, r); inner = rr(w, r - w)
    fa = fill[3] if len(fill) > 3 else 1.0
    ring = np.clip(outer - inner, 0, 1); fil = inner * fa
    a = ring + fil
    rgb = (ring[..., None] * np.asarray(outline[:3], np.float32) + fil[..., None] * np.asarray(fill[:3], np.float32)) / np.maximum(a, 1e-6)[..., None]
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(a * 255, 0, 255)]).round().astype(np.uint8)
    return Image.fromarray(out, 'RGBA'), c, n
b9 = {}
for nm, f_, o_, ow_, r_, sc_ in BOX9:
    im, c, n = box9(f_, o_, ow_, r_, sc_)
    save('T_GH_Box9_' + nm, im)
    b9['T_GH_Box9_' + nm] = dict(_norm(f_, o_, ow_, r_, sc_), corner=c, size=n)
json.dump(b9, open(OUT + '_box9.json', 'w'), indent=1)
# ---- made: obstacle step icon in the same line style (white barricade + orange stripes), 4x then down
def obstacle_icon(h=52, ss=4):
    W, H = int(h * 1.05) * ss, h * ss
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lw = int(5.5 * ss)
    # two posts
    for cx in (int(W * 0.24), int(W * 0.76)):
        d.rounded_rectangle([cx - lw // 2, int(H * 0.30), cx + lw // 2, int(H * 0.98)], radius=lw // 2, fill=(255, 255, 255, 255))
    # board
    bx0, by0, bx1, by1 = int(W * 0.06), int(H * 0.18), int(W * 0.94), int(H * 0.50)
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=int(4 * ss), fill=(255, 255, 255, 255))
    st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
    step = int(W * 0.22)
    for i in range(-2, 7):
        x = bx0 + i * step
        ds.polygon([(x, by1), (x + step // 2, by1), (x + step // 2 + (by1 - by0), by0), (x + (by1 - by0), by0)], fill=(255, 170, 40, 255))
    bm = Image.new('L', (W, H), 0); ImageDraw.Draw(bm).rounded_rectangle([bx0 + int(2.2 * ss), by0 + int(2.2 * ss), bx1 - int(2.2 * ss), by1 - int(2.2 * ss)], radius=int(3 * ss), fill=255)
    im.paste(st, (0, 0), Image.composite(st, Image.new('RGBA', (W, H)), bm).split()[3])
    return im.resize((W // ss, H // ss), Image.LANCZOS)
save('T_GH_Step_Obstacle', obstacle_icon(52))
# ---- made: 9-slice panel (rounded, top-to-bottom navy gradient, light edge), 128 px, radius 30
def panel9(n=128, r=30, ss=4, top=(10, 42, 68), bot=(3, 20, 37), edge=(72, 106, 130), ew=2.6):
    W = n * ss; t = np.linspace(0, 1, W)[:, None, None]
    rgb = np.array(top, np.float32)[None, None] * (1 - t) + np.array(bot, np.float32)[None, None] * t
    rgb = np.repeat(rgb, W, 1)
    m = Image.new('L', (W, W), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, W - 1, W - 1], radius=r * ss, fill=255)
    eg = Image.new('L', (W, W), 0); ImageDraw.Draw(eg).rounded_rectangle([0, 0, W - 1, W - 1], radius=r * ss, outline=255, width=int(ew * ss))
    e = np.asarray(eg)[..., None] / 255.0
    rgb = rgb * (1 - e) + np.array(edge, np.float32) * e
    img = np.dstack([np.clip(rgb, 0, 255), np.asarray(m)]).astype(np.uint8)
    return Image.fromarray(img, 'RGBA').resize((n, n), Image.LANCZOS)
save('T_GH_Panel9', panel9())
json.dump(meta, open(OUT + '_meta.json', 'w'), indent=1)
# contact sheet
from PIL import ImageFont
F = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 13, index=1)
tiles = []
for nm in meta:
    im = Image.open(OUT + nm + '.png').convert('RGBA'); z = 2 if max(im.size) < 160 else 1
    im = im.resize((im.width * z, im.height * z), Image.NEAREST)
    t = Image.new('RGB', (max(im.width * 2 + 6, 170), im.height + 18), (30, 30, 30)); t.paste(checker(im), (0, 18))
    dk = Image.new('RGB', im.size, (20, 34, 58)); dk.paste(im, (0, 0), im); t.paste(dk, (im.width + 6, 18))
    ImageDraw.Draw(t).text((2, 1), nm, font=F, fill=(255, 255, 0)); tiles.append(t)
rows = [tiles[i:i + 5] for i in range(0, len(tiles), 5)]
W = max(sum(t.width for t in r) for r in rows); H = sum(max(t.height for t in r) for r in rows)
sh = Image.new('RGB', (W, H), (10, 10, 10)); y = 0
for r in rows:
    x = 0
    for t in r:
        sh.paste(t, (x, y)); x += t.width
    y += max(t.height for t in r)
sh.save(OUT + '_sheet.png'); print('textures', len(meta))
