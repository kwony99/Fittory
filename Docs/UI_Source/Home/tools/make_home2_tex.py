# make_home2_tex.py - textures for the new home mockups (2026-11-24, HANDOFF 18): n01/n03 play panel pictures,
# n02 chapter select (background without the UI, chapter card arts, card frames). Writes x/out2/T_UI_*.png + x/out2/_meta2.json
# Run in this folder (needs n01_home_story.png, n02_chapter_select.png, n03_home_training.png next to it): python3 make_home2_tex.py
import json, os, numpy as np, cv2
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, binary_dilation
import uiextract as UX
S = 1920 / 1672
OUT = 'x/out2/'; os.makedirs(OUT, exist_ok=True)
META = {}
def save(name, img, src, box, off):
    img.save(OUT + name + '.png')
    META[name] = {'src': src, 'box': [float(v) for v in box], 'offset': [float(off[0]), float(off[1])], 'size_px': list(img.size)}
    print(name, img.size)
def rr_alpha(w, h, r, ss=4):
    mk = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(mk).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=int(r * ss), fill=255)
    return np.asarray(mk.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
def to_1920(arr_rgb, mock_w, mock_h, r_mock):
    # arr_rgb: float RGB at any size covering a mockup rect of mock_w x mock_h px -> RGBA at 1920 scale with rounded corners
    W, H = int(round(mock_w * S)), int(round(mock_h * S))
    im = Image.fromarray(np.clip(arr_rgb, 0, 255).astype(np.uint8), 'RGB').resize((W, H), Image.LANCZOS)
    al = rr_alpha(W, H, r_mock * S)
    return Image.fromarray(np.dstack([np.asarray(im), (al * 255).astype(np.uint8)]), 'RGBA')
# ---------- 1/2. play panel pictures (n01 story chapter, n03 training) ----------
PIC = (960, 305, 1615, 591)          # inside the light frame (959,304)-(1616,592)
for name, src in [('T_UI_Chapter1_v2', 'n01_home_story.png'), ('T_UI_TrainCard', 'n03_home_training.png')]:
    a = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
    x0, y0, x1, y1 = PIC
    save(name, to_1920(a[y0:y1, x0:x1], x1 - x0, y1 - y0, 9), src, PIC, (x0, y0))
# ---------- 3. chapter 1 card art (n02 centre card, the two text lines painted out) ----------
n02 = np.asarray(Image.open('n02_chapter_select.png').convert('RGB'))
CIN = (440, 186, 1229, 650)          # inside the gold ring (outer (434.5,179.5)-(1234.5,655.5), 5 px)
R_IN = 39.0
x0, y0, x1, y1 = CIN
card = n02[y0:y1, x0:x1].copy()
reg = card[540 - y0:636 - y0, 462 - x0:724 - x0].astype(int)
yel = (reg[..., 0] > 170) & (reg[..., 1] > 120) & (reg[..., 2] < 130) & (reg[..., 0] - reg[..., 2] > 90)
wht = reg.min(-1) > 120
m = np.zeros(card.shape[:2], bool)
m[540 - y0:636 - y0, 462 - x0:724 - x0] = yel | wht
m = binary_dilation(m, iterations=3)
card_ip = cv2.inpaint(np.ascontiguousarray(card[..., ::-1]), (m * 255).astype(np.uint8), 7, cv2.INPAINT_TELEA)[..., ::-1]
save('T_UI_ChapterCard1', to_1920(card_ip.astype(np.float32), x1 - x0, y1 - y0, R_IN), 'n02_chapter_select.png', CIN, (x0, y0))
# ---------- 4. locked chapter arts from the side cards (visible parts) + mirror ----------
CW, CH = x1 - x0, y1 - y0            # 789 x 464 (centre inner)
def side_art(crop, visible_left):
    k = CH / crop.shape[0]
    vis = np.asarray(Image.fromarray(crop).resize((int(round(crop.shape[1] * k)), CH), Image.LANCZOS)).astype(np.float32)
    rest = CW - vis.shape[1]
    mir = np.asarray(Image.fromarray(vis[:, ::-1].astype(np.uint8)).resize((rest, CH), Image.LANCZOS)).astype(np.float32)
    return np.concatenate([vis, mir], 1) if visible_left else np.concatenate([mir, vis], 1)
cropR = n02[213:621, 1377:1672]     # right card: the LEFT part of its art
cropL = n02[213:621, 0:294]         # left card: the RIGHT part of its art
save('T_UI_ChapterCard2', to_1920(side_art(cropR, True), CW, CH, R_IN), 'n02_chapter_select.png', (1377, 213, 1672, 621), (0, 0))
save('T_UI_ChapterCard3', to_1920(side_art(cropL, False), CW, CH, R_IN), 'n02_chapter_select.png', (0, 213, 294, 621), (0, 0))
# ---------- 5. chapter select background (n02 without the UI) ----------
bg = n02.astype(np.float32)
mask = np.zeros(bg.shape[:2], bool)
for bx0, by0, bx1, by1 in [(40, 30, 280, 86), (426, 172, 1243, 663), (0, 200, 306, 634), (1364, 200, 1672, 634),
                           (348, 392, 387, 444), (1285, 392, 1324, 444), (610, 704, 1060, 808)]:
    mask[by0:by1, bx0:bx1] = True
known = (~mask).astype(np.float32)
final = None
for s in (160, 60, 24, 8):
    num = np.stack([gaussian_filter(bg[..., c] * known, s) for c in range(3)], -1)
    den = gaussian_filter(known, s)
    est = num / np.maximum(den[..., None], 1e-6)
    if final is None:
        final = est
    else:
        w = np.clip(den / 0.45, 0, 1)[..., None]
        final = w * est + (1 - w) * final
outbg = np.where(mask[..., None], final, bg)
# light grain so the filled parts are not too smooth next to the original
rng = np.random.default_rng(7)
outbg = np.where(mask[..., None], outbg + rng.normal(0, 1.2, outbg.shape), outbg)
im = Image.fromarray(np.clip(outbg, 0, 255).astype(np.uint8), 'RGB').resize((1920, 1080), Image.LANCZOS)
save('T_UI_ChapterSelect_Bg', im.convert('RGBA'), 'n02_chapter_select.png', (0, 0, 1672, 941), (0, 0))
# ---------- 6. card frames (drawn at 1920 scale) ----------
def ring(mock_w, mock_h, r_out, layers):
    # layers: list of (inset_mock_px, width_mock_px, rgba) from the outside in
    W, H = int(round(mock_w * S)) + 2, int(round(mock_h * S)) + 2
    ss = 4
    img = Image.new('RGBA', (W * ss, H * ss), (0, 0, 0, 0))
    for inset, wd, col in layers:
        lay = Image.new('L', (W * ss, H * ss), 0); d = ImageDraw.Draw(lay)
        i0 = (1 + inset * S) * ss; i1 = (1 + (inset + wd) * S) * ss
        d.rounded_rectangle([i0, i0, W * ss - 1 - i0, H * ss - 1 - i0], radius=max((r_out - inset) * S * ss, 0), fill=255)
        d.rounded_rectangle([i1, i1, W * ss - 1 - i1, H * ss - 1 - i1], radius=max((r_out - inset - wd) * S * ss, 0), fill=0)
        c = Image.new('RGBA', (W * ss, H * ss), col)
        img = Image.alpha_composite(img, Image.composite(c, Image.new('RGBA', c.size, (0, 0, 0, 0)), lay))
    return img.resize((W, H), Image.LANCZOS)
gold = ring(800, 476, 44, [(0, 1.0, (60, 62, 6, 200)), (0.8, 1.6, (246, 232, 92, 255)), (2.2, 1.6, (252, 208, 18, 255)),
                           (3.6, 1.4, (246, 178, 14, 255)), (4.9, 0.9, (92, 56, 4, 190))])
save('T_UI_CardFrame_Gold', gold, 'n02_chapter_select.png', (434.5, 179.5, 1234.5, 655.5), (434.5 - 1 / S, 179.5 - 1 / S))
white = ring(704.4, 419, 38.7, [(0, 0.9, (10, 24, 52, 150)), (0.7, 1.0, (178, 192, 222, 235)), (1.6, 1.2, (246, 250, 255, 255)),
                                (2.7, 0.9, (170, 182, 212, 230)), (3.5, 0.8, (2, 12, 38, 170))])
save('T_UI_CardFrame_White', white, 'n02_chapter_select.png', (0, 207.5, 704.4, 626.5), (0, 207.5 - 1 / S))
json.dump(META, open(OUT + '_meta2.json', 'w'), indent=1)
