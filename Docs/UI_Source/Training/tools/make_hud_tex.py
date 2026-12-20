# make_hud_tex.py - small textures for the training HUD (mockups n06 / n07, 2026-11-24, phase 5) -> PNGs in this folder
#  T_UI_Icon_Camera_O  - orange camera (내 자세 보기 header): body + top bump, dark lens ring, white glint   (mockup 39 x 31 px)
#  T_UI_Icon_Home_O    - orange house with the door cut out (일시정지 popup "홈 화면으로")              (mockup 53 x 48 px)
#  T_UI_Icon_ChevUp / T_UI_Icon_ChevDown - white chevrons ^ / v (camera panel fold / unfold, tinted in UMG) (mockup 18 x 10 px)
#  T_UI_Icon_CheckG    - T_UI_Icon_Check recoloured light green (finished rows of 운동 순서)
#  T_UI_Icon_Warn      - amber disc with a white "!" (the orange 알림 "조금 더 깊이 앉아 봐요")
#  T_UI_ExSq_<Ex>      - the 5 exercise pictograms padded to one square (128 x 128 = 64 x 64 mockup px, pictogram centred at
#                        its 운동 순서 row height: squat 55, jump squat 55, lunge 52, oblique 37, wide squat 50 mockup px), so one
#                        fixed-size Image per row can show any exercise without stretching (the graph swaps the texture)
# Drawn at 8x and reduced (LANCZOS); orange = the home icons' gradient (top (255,184,58) -> bottom (241,140,22)) + dark outline.
import numpy as np
from PIL import Image, ImageDraw
K = 8
TOP, BOT, OUTL = np.array((255, 184, 58), float), np.array((241, 140, 22), float), np.array((24, 14, 4), float)
def canvas(w, h):
    return Image.new('L', (w * K, h * K), 0)
def to_rgba(shape_l, w, h, outline_px=1.6, cut=None):
    """shape_l: 'L' mask at 8x of the filled icon; cut: 'L' mask of holes (transparent). Orange gradient fill + dark outline ring."""
    from scipy.ndimage import binary_erosion
    m = np.asarray(shape_l) > 127
    if cut is not None:
        m &= ~(np.asarray(cut) > 127)
    ring = m & ~binary_erosion(m, iterations=int(round(outline_px * K)))
    yy = np.linspace(0, 1, m.shape[0])[:, None, None]
    fill = TOP[None, None, :] * (1 - yy) + BOT[None, None, :] * yy
    rgb = np.where(ring[..., None], OUTL[None, None, :], fill)
    a = m.astype(float)
    img = Image.fromarray(np.dstack([rgb, a * 255]).clip(0, 255).astype(np.uint8), 'RGBA')
    # premultiplied downscale so the dark ring does not bleed into transparent pixels
    arr = np.asarray(img).astype(float); pre = arr.copy(); pre[..., :3] *= arr[..., 3:4] / 255.0
    small = np.asarray(Image.fromarray(pre.clip(0, 255).astype(np.uint8), 'RGBA').resize((w, h), Image.LANCZOS)).astype(float)
    al = small[..., 3:4]
    small[..., :3] = np.where(al > 0.5, small[..., :3] * 255.0 / np.maximum(al, 1e-6), 0)
    return Image.fromarray(small.clip(0, 255).astype(np.uint8), 'RGBA')
def P(*pts):
    return [(x * K, y * K) for x, y in pts]
# ---- camera (88 x 70) ----
W, H = 88, 70
s = canvas(W, H); d = ImageDraw.Draw(s)
d.rounded_rectangle(P((3, 15), (85, 67)), radius=12 * K, fill=255)                     # body
d.rounded_rectangle(P((25, 5), (57, 22)), radius=6 * K, fill=255)                      # top bump
cut = canvas(W, H); dc = ImageDraw.Draw(cut)
dc.ellipse(P((27, 25), (61, 59)), fill=255)                                            # lens hole ...
dc.ellipse(P((35, 33), (53, 51)), fill=0)                                              # ... keeps the centre disc
cam = to_rgba(s, W, H, 1.7, cut)
# dark lens ring drawn inside the hole (the mockup ring is dark navy, close to the panel: keep it dark, not transparent)
ring = canvas(W, H); dr = ImageDraw.Draw(ring)
dr.ellipse(P((27, 25), (61, 59)), fill=255); dr.ellipse(P((33, 31), (55, 53)), fill=0)
rl = np.asarray(ring.resize((W, H), Image.LANCZOS)).astype(float) / 255.0
ca = np.asarray(cam).astype(float)
dark = np.array((22, 24, 34), float)
a0 = ca[..., 3:4] / 255.0; a1 = rl[..., None]
out_a = a1 + a0 * (1 - a1)
ca[..., :3] = np.where(out_a > 1e-4, (dark * a1 + ca[..., :3] * a0 * (1 - a1)) / np.maximum(out_a, 1e-4), 0)
ca[..., 3] = out_a[..., 0] * 255
glint = canvas(W, H); ImageDraw.Draw(glint).ellipse(P((69, 21), (77, 29)), fill=255)
gl = np.asarray(glint.resize((W, H), Image.LANCZOS)).astype(float)[..., None] / 255.0
ca[..., :3] = ca[..., :3] * (1 - gl) + 255 * gl
Image.fromarray(ca.clip(0, 255).astype(np.uint8), 'RGBA').save('T_UI_Icon_Camera_O.png')
# ---- home (116 x 105) ----
W, H = 116, 105
s = canvas(W, H); d = ImageDraw.Draw(s)
d.polygon(P((58, 4), (112, 50), (100, 58), (58, 22), (16, 58), (4, 50)), fill=255)     # roof (thick chevron)
d.line(P((58, 6), (110, 50)), fill=255, width=6 * K); d.line(P((58, 6), (6, 50)), fill=255, width=6 * K)
d.rounded_rectangle(P((20, 40), (96, 101)), radius=7 * K, fill=255)                    # house body under the roof
d.polygon(P((20, 46), (58, 14), (96, 46)), fill=255)
cut = canvas(W, H); ImageDraw.Draw(cut).rounded_rectangle(P((45, 64), (71, 106)), radius=8 * K, fill=255)   # door
to_rgba(s, W, H, 1.8, cut).save('T_UI_Icon_Home_O.png')
# ---- chevrons (44 x 26, white) ----
W, H = 44, 26
for name, pts in (('T_UI_Icon_ChevUp', ((5, 20), (22, 5), (39, 20))), ('T_UI_Icon_ChevDown', ((5, 6), (22, 21), (39, 6)))):
    s = canvas(W, H); d = ImageDraw.Draw(s)
    d.line(P(*pts), fill=255, width=5 * K, joint='curve')
    for x, y in (pts[0], pts[2]):
        d.ellipse(P((x - 2.5, y - 2.5), (x + 2.5, y + 2.5)), fill=255)
    a = s.resize((W, H), Image.LANCZOS)
    o = Image.new('RGBA', (W, H), (255, 255, 255, 0)); o.putalpha(a); o.save(name + '.png')
# ---- green check (from the toast check) ----
c = np.asarray(Image.open('x/out/T_UI_Icon_Check.png').convert('RGBA')).astype(float)
c[..., 0], c[..., 1], c[..., 2] = 120, 226, 150
Image.fromarray(c.astype(np.uint8), 'RGBA').save('T_UI_Icon_CheckG.png')
# ---- warn (80 x 80) ----
W, H = 80, 80
s = canvas(W, H); ImageDraw.Draw(s).ellipse(P((3, 3), (77, 77)), fill=255)
bang = canvas(W, H); db = ImageDraw.Draw(bang)
db.rounded_rectangle(P((34, 14), (46, 50)), radius=6 * K, fill=255); db.ellipse(P((33.5, 55), (46.5, 68)), fill=255)
disc = np.asarray(s.resize((W, H), Image.LANCZOS)).astype(float) / 255.0
bl = np.asarray(bang.resize((W, H), Image.LANCZOS)).astype(float) / 255.0
rgb = np.array((150, 84, 10), float)[None, None, :] * (1 - bl[..., None]) + 255 * bl[..., None]
Image.fromarray(np.dstack([rgb, disc * 255]).clip(0, 255).astype(np.uint8), 'RGBA').save('T_UI_Icon_Warn.png')
# ---- square row icons ----
for ex, h in (('Squat', 55), ('JumpSquat', 55), ('Lunge', 52), ('Oblique', 37), ('WideSquat', 50)):
    src = Image.open('x/out/T_UI_Ex_%s.png' % ex).convert('RGBA')
    hh = 2 * h; ww = int(round(src.width * hh / src.height))
    big = src.resize((ww, hh), Image.LANCZOS)
    sq = Image.new('RGBA', (128, 128), (255, 255, 255, 0))
    sq.alpha_composite(big, ((128 - ww) // 2, (128 - hh) // 2))
    sq.save('T_UI_ExSq_%s.png' % ex)
print('ok')
