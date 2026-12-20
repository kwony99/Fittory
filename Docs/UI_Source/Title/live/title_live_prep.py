# title_live_prep.py - pictures for the living title screen (2026-12-09 night, HANDOFF 49-8)
#   User 12/09: the title is a still picture - add smoke, lights, dust, the drone, the bunny, the key and the logo.
#   Chosen: "그림 위에 효과 얹기" - effects on top of the modeler's picture, no 3D scene.
# In:  ../source/title_bg.png (the modeler's background, 1920x1080)
# Out: textures/T_TitleLive_*.png + live_layout.json (1080p px of every layer)
#   BG       = the background with the drone and the key bow taken out (filled in), so they can move
#   Drone    = the drone (+ its red beacon) cut out, 40 px empty border (it bobs and tilts inside its picture)
#   Bunny    = the bunny without the key bow (the brass shaft stays), 16 px border (it breathes upward from its feet)
#   KeyBow   = the "8" of the wind-up key, turns around the shaft (squashed up and down)
#   Glow / Smoke / Dust / BeamMask / CatLid = effect pictures for the materials
# Run: python title_live_prep.py   (OpenCV + numpy; the cut masks are made here from fixed hints, same result every run)
import cv2, numpy as np, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'source', 'title_bg.png') if len(sys.argv) < 2 else sys.argv[1]
OUT = os.path.join(HERE, 'textures') if len(sys.argv) < 3 else sys.argv[2]
os.makedirs(OUT, exist_ok=True)
bg = cv2.imread(SRC, cv2.IMREAD_COLOR)
H, W = bg.shape[:2]
hsv = cv2.cvtColor(bg, cv2.COLOR_BGR2HSV)
rng = np.random.default_rng(20261209)


def grab(rect, fg=(), bgpts=(), it=10):
    mask = np.zeros((H, W), np.uint8)
    bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(bg, mask, rect, bgd, fgd, it, cv2.GC_INIT_WITH_RECT)
    if fg or bgpts:
        for (x, y, r) in fg: cv2.circle(mask, (x, y), r, cv2.GC_FGD, -1)
        for (x, y, r) in bgpts: cv2.circle(mask, (x, y), r, cv2.GC_BGD, -1)
        cv2.grabCut(bg, mask, None, bgd, fgd, it, cv2.GC_INIT_WITH_MASK)
    return np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)


def biggest(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    return np.where(lab == keep, 255, 0).astype(np.uint8)


def fill_holes(m, max_area=None):
    inv = cv2.bitwise_not(m)
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv)
    out = m.copy()
    for i in range(1, n):
        x, y, w, h, a = st[i]
        touches = x == 0 or y == 0 or x + w == W or y + h == H
        if not touches and (max_area is None or a < max_area):
            out[lab == i] = 255
    return out


# ---------------- masks ----------------
drone = biggest(grab((205, 85, 380, 205), fg=[(405, 105, 8), (415, 262, 10), (300, 180, 20), (420, 170, 30)]))
drone = fill_holes(cv2.morphologyEx(drone, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
# red beacon on top (GrabCut leaves it out): bright / red pixels in its box
bx0, by0, bx1, by1 = 383, 88, 429, 124
sub = hsv[by0:by1, bx0:bx1]
beacon = np.zeros_like(drone)
beacon[by0:by1, bx0:bx1][((sub[..., 1] > 110) & (sub[..., 2] > 150)) | (sub[..., 2] > 235)] = 255
beacon = biggest(cv2.morphologyEx(beacon, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
drone = cv2.morphologyEx(drone | beacon, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

bunny = biggest(grab((1375, 375, 400, 525), fg=[(1500, 560, 40), (1450, 800, 30), (1620, 730, 20)],
                     bgpts=[(1800, 600, 40), (1790, 860, 25)]))
bunny = fill_holes(cv2.morphologyEx(bunny, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))

bow = biggest(grab((1609, 664, 88, 132),
                   fg=[(1628, 721, 4), (1648, 680, 4), (1675, 704, 4), (1648, 778, 3), (1678, 754, 4), (1655, 727, 4), (1640, 740, 3)],
                   bgpts=[(1648, 701, 5), (1648, 754, 5), (1612, 668, 4), (1694, 668, 4), (1612, 792, 4), (1695, 792, 3)], it=8))
bow = fill_holes(bow, max_area=60)            # small specks only: the two holes of the "8" stay open
hull = fill_holes(bow)                         # the bow with its holes
# area around the bow that gets filled in (its painted glow too) - a new glow is drawn there in the game
khole = np.zeros_like(bow); cv2.ellipse(khole, (1652, 731), (60, 78), 0, 0, 360, 255, -1)
khole |= cv2.dilate(hull, np.ones((15, 15), np.uint8))
bunny_wo = bunny & cv2.bitwise_not(khole)
shaft = np.zeros_like(bunny); shaft[719:765, 1540:1611] = 255
bunny_wo |= bunny & shaft                      # the brass shaft stays with the bunny (only the bow turns)

# ---------------- background with the drone and the bow taken out ----------------
hole = cv2.dilate(drone, np.ones((13, 13), np.uint8)) | cv2.dilate(hull, np.ones((15, 15), np.uint8))
bg2 = cv2.inpaint(bg, hole, 9, cv2.INPAINT_TELEA)
valid = ((khole == 0) & (bunny_wo == 0)).astype(np.float32)
num = cv2.GaussianBlur(bg.astype(np.float32) * valid[..., None], (0, 0), 14)
den = cv2.GaussianBlur(valid, (0, 0), 14)[..., None] + 1e-4
fill = cv2.GaussianBlur(num / den, (0, 0), 6) + rng.normal(0, 2.0, bg.shape)
soft = cv2.GaussianBlur(khole.astype(np.float32) / 255.0, (0, 0), 9)[..., None] * (bunny_wo == 0)[..., None]
bg2 = np.clip(bg2.astype(np.float32) * (1 - soft) + fill * soft, 0, 255).astype(np.uint8)
cv2.imwrite(os.path.join(OUT, 'T_TitleLive_BG.png'), bg2)

LAY = {'canvas': [W, H]}


def cut(m, pad, name):
    ys, xs = np.where(m > 0)
    x0, y0, x1, y1 = xs.min() - pad, ys.min() - pad, xs.max() + 1 + pad, ys.max() + 1 + pad
    big = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    sx0, sy0, sx1, sy1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    a = cv2.GaussianBlur(m, (3, 3), 0.8)
    big[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0, :3] = bg[sy0:sy1, sx0:sx1]
    big[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0, 3] = a[sy0:sy1, sx0:sx1]
    big[..., :3][big[..., 3] == 0] = 0
    cv2.imwrite(os.path.join(OUT, name + '.png'), big)
    return {'x': int(x0), 'y': int(y0), 'w': int(x1 - x0), 'h': int(y1 - y0)}


LAY['Drone'] = cut(drone, 40, 'T_TitleLive_Drone')
LAY['Bunny'] = cut(bunny_wo, 16, 'T_TitleLive_Bunny')
LAY['KeyBow'] = cut(bow, 6, 'T_TitleLive_KeyBow')
# pivots / points in each picture's own px
d = LAY['Drone']; LAY['Drone']['pivot'] = [400 - d['x'], 185 - d['y']]
LAY['Drone']['beacon'] = [405 - d['x'], 103 - d['y']]
LAY['Drone']['lamp'] = [416 - d['x'], 267 - d['y']]
b = LAY['Bunny']; feet = int(np.where(bunny_wo > 0)[0].max())
LAY['Bunny']['pivot'] = [1556 - b['x'], feet - b['y']]
k = LAY['KeyBow']; LAY['KeyBow']['pivot'] = [1648 - k['x'], 741 - k['y']]
LAY['KeyBow']['follow'] = round((feet - 741) * 1.0, 1)     # px the shaft rises per 1.0 of the bunny's breath scale

# ---------------- effect pictures (grey = strength) ----------------
def save_gray(name, a):
    cv2.imwrite(os.path.join(OUT, name + '.png'), np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))


# soft round light
yy, xx = np.mgrid[0:256, 0:256]
r = np.hypot(xx - 127.5, yy - 127.5) / 128.0
glow = np.clip(1 - r, 0, 1) ** 2.2 * 0.75 + np.exp(-(r / 0.22) ** 2) * 0.25
glow[r >= 1] = 0
save_gray('T_TitleLive_Glow', glow / glow.max())


def tile_noise(n, freq_lo, freq_hi, power):
    # tiling noise: random spectrum, band-limited
    f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None, :] ** 2
    f = np.sqrt(f) * n
    amp = np.where((f >= freq_lo) & (f <= freq_hi), 1.0 / np.maximum(f, 1) ** power, 0)
    ph = rng.uniform(0, 2 * np.pi, (n, n))
    z = np.real(np.fft.ifft2(amp * np.exp(1j * ph)))
    z = (z - z.min()) / (z.max() - z.min())
    return z


smoke = tile_noise(256, 1, 11, 1.3)
smoke = np.clip((smoke - 0.2) / 0.65, 0, 1)
save_gray('T_TitleLive_Smoke', smoke)

dust = np.zeros((512, 512), np.float32)
for _ in range(170):
    x, y = rng.uniform(0, 512, 2); rad = rng.uniform(0.6, 1.9); v = rng.uniform(0.35, 1.0)
    for ox in (-512, 0, 512):
        for oy in (-512, 0, 512):
            cx, cy = x + ox, y + oy
            if -8 < cx < 520 and -8 < cy < 520:
                x0, x1 = int(max(cx - 6, 0)), int(min(cx + 7, 512)); y0, y1 = int(max(cy - 6, 0)), int(min(cy + 7, 512))
                if x0 >= x1 or y0 >= y1:
                    continue
                gy, gx = np.mgrid[y0:y1, x0:x1]
                dust[y0:y1, x0:x1] += v * np.exp(-((gx - cx) ** 2 + (gy - cy) ** 2) / (2 * rad * rad))
save_gray('T_TitleLive_Dust', np.clip(dust, 0, 1))

# the drone's light beam as painted (apex at the lamp, down and to the right)
BEAM = {'x': 380, 'y': 250, 'w': 340, 'h': 360}
apex = np.array([418.0, 270.0]); axis = np.array([150.0, 240.0]); axis /= np.linalg.norm(axis)
gy, gx = np.mgrid[BEAM['y']:BEAM['y'] + BEAM['h'], BEAM['x']:BEAM['x'] + BEAM['w']].astype(np.float32)
px, py = gx - apex[0], gy - apex[1]
along = px * axis[0] + py * axis[1]
across = np.abs(px * axis[1] - py * axis[0])
half = 6 + np.maximum(along, 0) * np.tan(np.radians(17))
m = np.clip(1 - across / half, 0, 1) ** 1.3
m *= np.clip(along / 40, 0, 1) * np.clip(1 - (along - 170) / 170, 0, 1)
save_gray('T_TitleLive_BeamMask', m)
LAY['BeamDust'] = BEAM

# the cat's closed eyes (dark patch the colour of its face, over both eyes)
LID = {'x': 1636, 'y': 125, 'w': 46, 'h': 26}
lid = np.zeros((LID['h'], LID['w'], 4), np.uint8)
for (cx, cy) in ((1649, 139), (1669, 135)):
    ly, lx = np.mgrid[0:LID['h'], 0:LID['w']]
    e = np.hypot((lx + LID['x'] - cx) / 9.5, (ly + LID['y'] - cy) / 8.0)
    a = np.clip((1.25 - e) / 0.35, 0, 1)
    lid[..., 3] = np.maximum(lid[..., 3], (a * 255).astype(np.uint8))
lid[..., 0], lid[..., 1], lid[..., 2] = 44, 32, 22            # BGR of the cat's face
# a thin lighter line where the lids meet (so it reads as a closed eye, not a hole)
for (cx, cy) in ((1649, 139), (1669, 135)):
    cv2.ellipse(lid, (cx - LID['x'], cy - LID['y'] + 1), (6, 2), 0, 10, 170, (70, 60, 52, 255), 1, cv2.LINE_AA)
cv2.imwrite(os.path.join(OUT, 'T_TitleLive_CatLid.png'), lid)
LAY['CatLid'] = LID
json.dump(LAY, open(os.path.join(HERE, 'live_cut.json') if len(sys.argv) < 3 else os.path.join(OUT, 'live_cut.json'), 'w'), indent=1)
print(json.dumps(LAY))
