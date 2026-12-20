# wake_prep.py - movies, pictures and sounds for the bunny wake scene (2026-12-13, HANDOFF 61)
#   python3 wake_prep.py <clips dir> <Play_v11.html> <mockups dir> <out dir> <movies dir>
#   clips dir   = the teammate's Fittory_Bunny_7Clips_v11 folder (01_ ... 07_*.mp4)
#   html        = Fittory_Bunny_Play_v11.html (key / mouth sheets and the two short sounds are inside it as data URIs)
#   mockups dir = Docs/UI_Source/Wake/mockups (wake_m1_fullbody.png, wake_m2_hipturn.png, wake_m3_together.png, 1672 x 941)
#   out dir     = Docs/UI_Source/Wake (writes textures/, sounds/, preview/), movies dir = what goes to Content/Movies
# Needs ffmpeg, Python 3 with numpy, Pillow, scipy, cairocffi, and a Noto Sans CJK Black font (button text).
# Check the result with wake_prep_check.py.
import sys, os, re, base64, json, shutil, subprocess, io, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi
import cairocffi as cairo

CLIPS, HTML, MOCK, OUT, MOV = sys.argv[1:6]
T, S, P = (os.path.join(OUT, d) for d in ('textures', 'sounds', 'preview'))
for d in (T, S, P, MOV):
    os.makedirs(d, exist_ok=True)
K = 1920 / 1672                         # mockup px -> screen px (the HUD spec uses the same factor)
META = {}
FONT_BLACK = os.environ.get('WAKE_FONT', '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc')


def clip(n):
    for f in sorted(os.listdir(CLIPS)):
        if f.startswith('%02d_' % n) and f.endswith('.mp4'):
            return os.path.join(CLIPS, f)
    raise FileNotFoundError('clip %02d' % n)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(' '.join(cmd) + '\n' + r.stderr[-2000:])


def save(name, im, pos=(0, 0), size=None, **extra):
    im.save(os.path.join(T, name + '.png'))
    META[name] = dict(pos=[round(float(pos[0]), 1), round(float(pos[1]), 1)], size=list(size or im.size), px=list(im.size), **extra)


# ---------------- movies ----------------
for n in (1, 2, 6):
    shutil.copyfile(clip(n), os.path.join(MOV, 'Wake%02d.mp4' % n))
for n in (3, 7):                         # 3.2 s loop x 8 = 25.6 s: the player's own loop (a short stall) comes 8x less often
    lst = os.path.join(MOV, '_concat%02d.txt' % n)
    with open(lst, 'w') as f:
        f.write(("file '%s'\n" % clip(n).replace("'", "'\\''")) * 8)
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-map', '0:v', '-c', 'copy', '-an',
         '-movflags', '+faststart', os.path.join(MOV, 'Wake%02d.mp4' % n)])
    os.remove(lst)
print('movies done')

# ---------------- the lying still (base layer under the videos) ----------------
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', clip(1), '-vf', 'select=eq(n\\,0)', '-vsync', '0', '-f', 'rawvideo',
                      '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
neutral = Image.fromarray(np.frombuffer(raw, np.uint8)[:1080 * 1920 * 3].reshape(1080, 1920, 3), 'RGB')
save('T_Wake_Neutral', neutral, (0, 0))

# ---------------- key / mouth sheets and the two sounds from the HTML ----------------
html = open(HTML, encoding='utf-8').read()
media = [(m.group(1), base64.b64decode(m.group(2))) for m in re.finditer(r'data:([a-z/0-9.+-]+);base64,([A-Za-z0-9+/=]+)', html)]
pngs = [b for t, b in media if t == 'image/png']
wavs = [b for t, b in media if 'wav' in t or b[:4] == b'RIFF']
assert len(pngs) == 2 and len(wavs) == 2, (len(pngs), len(wavs))
open(os.path.join(T, 'T_Wake_KeySheet.png'), 'wb').write(pngs[0])          # keys: 6 x 4 cells of 160 x 144, frame n at (n%6, n//6)
open(os.path.join(T, 'T_Wake_MouthSheet.png'), 'wb').write(pngs[1])        # mouth: 12 x 4 cells of 76 x 54
META['T_Wake_KeySheet'] = dict(pos=[558, 534], size=[160, 144], px=[960, 576], cols=6, frames=24)
META['T_Wake_MouthSheet'] = dict(pos=[881, 785], size=[76, 54], px=[912, 216], cols=12, frames=42)
open(os.path.join(S, 'VO_BUNNY_WAKE_OneMore.wav'), 'wb').write(wavs[0])    # = clip 05's sound ("조금만 더, 조금만...")
open(os.path.join(S, 'S_Wake_Tick.wav'), 'wb').write(wavs[1])              # = clip 04's sound (one key turn)
print('sheets + sounds done')

# ---------------- key wiggle arcs (mockup 2) ----------------
# four yellow arcs next to the key, measured on the mockup (mockup px: start, middle, end) -> screen px
ARCS_M = [((457, 549.5), (455, 565), (470, 580.5)),          # left, outer
          ((471.25, 535.5), (470, 550), (476.25, 568)),      # left, inner
          ((586.25, 465.75), (613.75, 477.5), (625, 500)),   # right, lower
          ((608, 463.25), (625, 471.25), (631.25, 485))]     # right, upper
ARCS = [[(x * K, y * K) for x, y in a] for a in ARCS_M]
pts = np.array([p for a in ARCS for p in a])
PAD = 16
ax0, ay0 = np.floor(pts.min(0)) - PAD
ax1, ay1 = np.ceil(pts.max(0)) + PAD
AW, AH = int(ax1 - ax0), int(ay1 - ay0)


def arcs_layer(width, rgba):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, AW, AH)
    c = cairo.Context(surf)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(width)
    c.set_source_rgba(*rgba)
    for p0, m, p2 in ARCS:
        p0 = (p0[0] - ax0, p0[1] - ay0); m = (m[0] - ax0, m[1] - ay0); p2 = (p2[0] - ax0, p2[1] - ay0)
        q = (2 * m[0] - (p0[0] + p2[0]) / 2, 2 * m[1] - (p0[1] + p2[1]) / 2)          # quadratic through the middle point
        c1 = (p0[0] + 2 / 3 * (q[0] - p0[0]), p0[1] + 2 / 3 * (q[1] - p0[1]))
        c2 = (p2[0] + 2 / 3 * (q[0] - p2[0]), p2[1] + 2 / 3 * (q[1] - p2[1]))
        c.move_to(*p0); c.curve_to(*c1, *c2, *p2); c.stroke()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(AH, AW, 4)              # premultiplied BGRA
    rgb = a[..., [2, 1, 0]].astype(np.float32); al = a[..., 3:4].astype(np.float32)
    rgb = np.where(al > 0, rgb * 255 / np.maximum(al, 1), 0)
    return Image.fromarray(np.concatenate([rgb, al], -1).clip(0, 255).astype(np.uint8), 'RGBA')


glow = arcs_layer(11, (1.0, 0.55, 0.0, 0.85)).filter(ImageFilter.GaussianBlur(4.5))
core = arcs_layer(5.2, (1.0, 0.84, 0.24, 1.0))
arc_img = Image.alpha_composite(glow, core)
save('T_Wake_KeyArc', arc_img, (ax0, ay0))

# ---------------- "같이 가자" button (mockup 3), drawn 2x ----------------
M3 = np.asarray(Image.open(os.path.join(MOCK, 'wake_m3_together.png')).convert('RGB')).astype(np.float32)
PILL_M = (566, 745, 1100, 845)                       # mockup px, outline included
BW, BH = round((PILL_M[2] - PILL_M[0]) * K), round((PILL_M[3] - PILL_M[1]) * K)
X2 = 2
TW, TH = BW * X2, BH * X2
NAVY = (6, 21, 30)


def pill(c, x, y, w, h):
    r = h / 2
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, math.pi / 2)
    c.arc(x + r, y + r, r, math.pi / 2, 3 * math.pi / 2)
    c.close_path()


def surf_to_img(surf, w, h):
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(h, w, 4)
    rgb = a[..., [2, 1, 0]].astype(np.float32); al = a[..., 3:4].astype(np.float32)
    rgb = np.where(al > 0, rgb * 255 / np.maximum(al, 1), 0)
    return Image.fromarray(np.concatenate([rgb, al], -1).clip(0, 255).astype(np.uint8), 'RGBA')


# the heart-handshake icon: navy on yellow in the mockup -> alpha from the red channel, cut 3x bigger then sharpened
ICON_M = (664, 757, 747, 830)
crop = M3[ICON_M[1]:ICON_M[3], ICON_M[0]:ICON_M[2]]
al = np.clip((250 - crop[..., 0]) / (250 - 10), 0, 1)
zoom = K * X2
al = ndi.zoom(np.pad(al, 2), zoom, order=3)
al = np.clip((al - 0.5) * 2.0 + 0.5, 0, 1)
al = ndi.gaussian_filter(al, 0.7)
icon = np.zeros(al.shape + (4,), np.uint8); icon[..., :3] = NAVY; icon[..., 3] = (al * 255).clip(0, 255).astype(np.uint8)
icon = Image.fromarray(icon, 'RGBA')
icon_pos = ((ICON_M[0] - 2 - PILL_M[0]) * zoom, (ICON_M[1] - 2 - PILL_M[1]) * zoom)     # the 2 px pad is in the picture


def font_kr(size):
    for idx in range(0, 12):                          # the KR face inside the CJK collection
        try:
            f = ImageFont.truetype(FONT_BLACK, size, index=idx)
        except OSError:
            break
        if 'KR' in ' '.join(f.getname()):
            return f
    raise RuntimeError('no Korean face in ' + FONT_BLACK)


TEXT = '같이 가자'
TXT_M = (774, 768, 971, 817)                         # ink box of the words in the mockup
want_h = (TXT_M[3] - TXT_M[1]) * K * X2
want_x, want_y = (TXT_M[0] - PILL_M[0]) * K * X2, (TXT_M[1] - PILL_M[1]) * K * X2
size = 100
for _ in range(6):                                    # font size whose ink height matches the mockup
    f = font_kr(size)
    bb = f.getbbox(TEXT)
    size = max(10, round(size * want_h / (bb[3] - bb[1])))
f = font_kr(size); bb = f.getbbox(TEXT)


def button(bright):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, TW, TH)
    c = cairo.Context(surf)
    ow = 2.4 * X2                                     # dark outline
    pill(c, 0, 0, TW, TH); c.set_source_rgb(10 / 255, 14 / 255, 20 / 255); c.fill()
    pill(c, ow, ow, TW - 2 * ow, TH - 2 * ow); c.set_source_rgb(239 / 255, 141 / 255, 4 / 255); c.fill()    # bottom lip
    lip = 3.2 * X2
    g = cairo.LinearGradient(0, ow, 0, TH - ow - lip)
    top, bot = ((255, 210, 82), (255, 184, 22)) if bright else ((254, 194, 48), (254, 170, 2))
    g.add_color_stop_rgb(0, *(v / 255 for v in top)); g.add_color_stop_rgb(1, *(v / 255 for v in bot))
    pill(c, ow, ow, TW - 2 * ow, TH - 2 * ow - lip); c.set_source(g); c.fill()
    c.set_line_width(1.4 * X2)                        # thin warm highlight along the top edge
    pill(c, ow + 1.2 * X2, ow + 1.0 * X2, TW - 2 * ow - 2.4 * X2, TH - 2 * ow - lip - 2 * X2)
    c.set_source_rgba(1, 0.93, 0.70, 0.55 if bright else 0.40); c.stroke()
    im = surf_to_img(surf, TW, TH)
    im.alpha_composite(icon, (round(icon_pos[0]), round(icon_pos[1])))
    d = ImageDraw.Draw(im)
    d.text((want_x - bb[0], want_y - bb[1]), TEXT, font=f, fill=NAVY + (255,))
    return im


btn_pos = (960 - BW / 2, PILL_M[1] * K)
save('T_Wake_GoBtn', button(False), btn_pos, (BW, BH), scale=X2)
save('T_Wake_GoBtn_H', button(True), btn_pos, (BW, BH), scale=X2)

# ---------------- card icons (white, 102 px high like T_GH_Card_JumpSquat) ----------------
CARD_H = 102


def fit_bg(a, ring=2):
    h, w, _ = a.shape
    yy, xx = np.mgrid[:h, :w]
    m = np.zeros((h, w), bool); m[:ring] = m[-ring:] = True; m[:, :ring] = m[:, -ring:] = True
    X = np.stack([np.ones(m.sum()), xx[m] / w, yy[m] / h], 1)
    bg = np.zeros_like(a)
    for ch in range(3):
        coef, *_ = np.linalg.lstsq(X, a[..., ch][m], rcond=None)
        bg[..., ch] = coef[0] + coef[1] * xx / w + coef[2] * yy / h
    return bg


def white_icon(src, box, lo=40, hi=130, k=4):
    a = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)[box[1]:box[3], box[0]:box[2]]
    al = np.clip((np.sqrt(((a - fit_bg(a)) ** 2).sum(-1)) - lo) / (hi - lo), 0, 1)
    z = ndi.zoom(np.pad(al, 2), k, order=3)
    z = np.clip((z - 0.5) * 2.2 + 0.5, 0, 1)
    z = ndi.gaussian_filter(z, 0.6 * k / 2)
    out = np.zeros(z.shape + (4,), np.uint8); out[..., :3] = 255; out[..., 3] = (z * 255).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(out, 'RGBA')
    return im.crop(im.getbbox())


fb = white_icon(os.path.join(MOCK, 'wake_m1_fullbody.png'), (1330, 116, 1374, 219))
fb = fb.resize((max(1, round(fb.width * CARD_H / fb.height)), CARD_H), Image.LANCZOS)
save('T_GH_Card_FullBody', fb)
ck = white_icon(os.path.join(MOCK, 'wake_m3_together.png'), (1311, 130, 1386, 191))
nat_h = round((183 - 138 + 1) * K)                    # the check keeps its mockup size, centred in a 102 high picture
ck = ck.resize((max(1, round(ck.width * nat_h / ck.height)), nat_h), Image.LANCZOS)
pad = Image.new('RGBA', (ck.width, CARD_H), (0, 0, 0, 0)); pad.alpha_composite(ck, (0, (CARD_H - nat_h) // 2))
save('T_GH_Card_Check', pad)
print('pictures done')

json.dump(META, open(os.path.join(T, '_meta.json'), 'w'), indent=1)

# ---------------- previews ----------------
def frame(n, i):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', clip(n), '-vf', 'select=eq(n\\,%d)' % i, '-vsync', '0', '-f', 'rawvideo',
                          '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return Image.fromarray(np.frombuffer(raw, np.uint8)[:1080 * 1920 * 3].reshape(1080, 1920, 3), 'RGB').convert('RGBA')


keys = Image.open(os.path.join(T, 'T_Wake_KeySheet.png')).convert('RGBA')
mouth = Image.open(os.path.join(T, 'T_Wake_MouthSheet.png')).convert('RGBA')
shots = []
for kf, mf in ((6, None), (12, 10), (18, 30)):
    im = frame(3, 20)
    im.alpha_composite(keys.crop((kf % 6 * 160, kf // 6 * 144, kf % 6 * 160 + 160, kf // 6 * 144 + 144)), (558, 534))
    if mf is not None:
        im.alpha_composite(mouth.crop((mf % 12 * 76, mf // 12 * 54, mf % 12 * 76 + 76, mf // 12 * 54 + 54)), (881, 785))
    im.alpha_composite(arc_img, (int(ax0), int(ay0)))
    shots.append(im)
end = frame(7, 0)
b = Image.open(os.path.join(T, 'T_Wake_GoBtn.png')).resize((BW, BH), Image.LANCZOS)
end.alpha_composite(b, (round(btn_pos[0]), round(btn_pos[1])))
shots.append(end)
sheet = Image.new('RGB', (1920, 1080))
for i, im in enumerate(shots):
    sheet.paste(im.convert('RGB').resize((960, 540), Image.LANCZOS), (i % 2 * 960, i // 2 * 540))
sheet.save(os.path.join(P, 'wake_overlays.jpg'), quality=88)
zoom2 = Image.new('RGB', (1500, 520), (20, 24, 30))
zoom2.paste(shots[1].crop((430, 440, 760, 700)).convert('RGB').resize((660, 520), Image.LANCZOS), (0, 0))
card = Image.new('RGBA', (300, 140), (8, 30, 52, 255))
card.alpha_composite(Image.open(os.path.join(T, 'T_GH_Card_FullBody.png')), (40, 19))
card.alpha_composite(Image.open(os.path.join(T, 'T_GH_Card_Check.png')), (160, 19))
zoom2.paste(card.convert('RGB'), (690, 20))
zoom2.paste(Image.open(os.path.join(T, 'T_Wake_GoBtn_H.png')).resize((BW, BH), Image.LANCZOS).convert('RGB'), (690, 200))
zoom2.save(os.path.join(P, 'wake_parts.jpg'), quality=90)
print('previews done')
