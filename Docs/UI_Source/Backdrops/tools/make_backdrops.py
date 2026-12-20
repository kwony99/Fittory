# make_backdrops.py - the home map pictures behind the 3D bunny from the designer's clean plates (2026-11-25, HANDOFF 19)
# Sources (src/): gym_plate.png (new bright gym, user image 1), locker_plate.jpg (user image 3), home_plate.jpg (user image 5).
# The two JPGs came through KakaoTalk (quality ~85) -> a light non-local-means clean-up (h 2) before resizing.
# Every plate: Lanczos to 1920x1080 + a light unsharp mask; floor marks drawn at 1920 scale with 4x4 supersampled coverage;
# a soft contact shadow where the 3D bunny's feet land. Positions are in mockup pixels (1672x941) and scaled.
#   T_Gym_TrainBg.png   training: gym + orange ring of the training mockup (user image 2) + shadow
#   T_Gym_DoneBg.png    training complete: gym + the same ring at the n08 place (bunny left, panel right) + shadow
#   T_UI_Gym_SetupBg.png training setup (UMG): gym + ring at the n04 place, blurred and darkened like n04
#   T_Locker_RoomBg.png locker: plate + n12 floor mark (dark disc, light rim, gold band, crown) + shadow
#   T_Home_Bg.png       home: plate (ring + crown already painted) + shadow
# Usage: python make_backdrops.py <src dir> <out dir> [preview dir]
import sys, os, json
import numpy as np, cv2
from scipy.ndimage import gaussian_filter

W, H = 1920, 1080
SX, SY = W / 1672.0, H / 941.0
SRC, OUT = sys.argv[1], sys.argv[2]
PRE = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(OUT, exist_ok=True)

# ---------------- targets (mockup px, 1672 x 941) ----------------
GYM_RING = dict(cx=818.0, ytop=657.8, ybot=783.2, a=378.75, t_back=5.5, t_front=11.5, t_side=28.0)   # user image 2
DONE_RING = dict(cx=440.2, ytop=717.7, ybot=828.9, a=285.2, t_back=4.9, t_front=10.2, t_side=21.1)    # n08 place, same style
SETUP_RING = dict(cx=828.0, ytop=700.0, ybot=874.0, a=638.7, t_back=7.6, t_front=16.0, t_side=47.2)   # n04 place
RING_RGB = (252.0, 165.0, 85.0)                                                                        # measured core of image 2
LOCKER = dict(disc=(621.0, 823.25, 339.0, 49.25), band=dict(cx=620.0, ytop=781.0, ybot=859.5, a=287.0, t_back=7.0, t_front=14.0, t_side=36.0),
              crown=(632.5, 834.0, 145.0))                                                             # n12 floor mark
SHADOWS = json.loads(os.environ.get('BG_SHADOWS', 'null')) or dict(
    # (cx, cy, sigma x, sigma y, strength) in mockup px; centres from the 3D feet in the 11/25 Play pictures (feet bottoms)
    train=[(848.0, 767.0, 140.0, 15.0, 0.58)],               # feet x 712..985, bottoms 757 (back) / 768 (front) in Play run 2; centre just above
                                                             # the front sole so the soft edge shows below both feet (was 860, 760: hidden behind them)
    done=[(433.0, 769.0, 150.0, 15.0, 0.58)],                # feet x 284..583, bottoms 763..772
    locker=[(630.0, 824.0, 150.0, 16.0, 0.50)],              # turns in place: one soft shadow only
    home=[(430.0, 814.0, 160.0, 16.0, 0.55),                 # feet x 283..577, bottoms 808 / 826 (idle, feet still) + a contact under each foot
          (359.0, 806.0, 70.0, 7.0, 0.35), (524.0, 824.0, 50.0, 7.0, 0.35)])

def load(name, clean):
    bgr = cv2.imread(os.path.join(SRC, name), cv2.IMREAD_COLOR)
    if bgr is None:
        raise SystemExit('missing ' + name)
    if clean:
        bgr = cv2.fastNlMeansDenoisingColored(bgr, None, 2, 2, 7, 21)
    return bgr[..., ::-1].astype(np.float64)

def upscale(img):
    up = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
    soft = gaussian_filter(up, (1.0, 1.0, 0))
    return np.clip(up + 0.35 * (up - soft), 0, 255)

def ell_in(X, Y, cx, cy, a, b):
    return ((X - cx) / a) ** 2 + ((Y - cy) / b) ** 2 <= 1.0

def coverage(fn, box, ss=4):
    """fn(X, Y) -> bool on a supersampled grid inside box (x0, y0, x1, y1) in output px; returns (alpha, slices)"""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, W); y1 = min(y1, H)
    xs = x0 + (np.arange((x1 - x0) * ss) + 0.5) / ss
    ys = y0 + (np.arange((y1 - y0) * ss) + 0.5) / ss
    X, Y = np.meshgrid(xs, ys)
    m = fn(X, Y).astype(np.float64)
    a = m.reshape(y1 - y0, ss, x1 - x0, ss).mean((1, 3))
    return a, (slice(y0, y1), slice(x0, x1))

def band_ellipses(r):
    """centre line (top y, bottom y, side half width) + thickness back / front / side -> outer and inner ellipses (output px)"""
    cx = r['cx'] * SX
    ot, ob = (r['ytop'] - r['t_back'] / 2) * SY, (r['ybot'] + r['t_front'] / 2) * SY
    it, ib = (r['ytop'] + r['t_back'] / 2) * SY, (r['ybot'] - r['t_front'] / 2) * SY
    ao, ai = (r['a'] + r['t_side'] / 2) * SX, (r['a'] - r['t_side'] / 2) * SX
    return (cx, (ot + ob) / 2, ao, (ob - ot) / 2), (cx, (it + ib) / 2, ai, (ib - it) / 2)

def floor_mod(img, sl):
    L = img[..., 0] * 0.2126 + img[..., 1] * 0.7152 + img[..., 2] * 0.0722
    Lb = gaussian_filter(L, 40)
    return np.clip(L[sl] / np.maximum(Lb[sl], 1), 0.9, 1.12)

def paint(img, alpha, sl, rgb, mod=None, soften=0.6):
    if soften:
        alpha = gaussian_filter(alpha, soften)
    c = np.array(rgb)[None, None, :]
    if mod is not None:
        c = c * mod[..., None]
    img[sl] = img[sl] * (1 - alpha[..., None]) + c * alpha[..., None]

def ring(img, r, rgb=RING_RGB):
    o, i = band_ellipses(r)
    box = (o[0] - o[2] - 3, o[1] - o[3] - 3, o[0] + o[2] + 3, o[1] + o[3] + 3)
    a, sl = coverage(lambda X, Y: ell_in(X, Y, *o) & ~ell_in(X, Y, *i), box)
    paint(img, a, sl, rgb, floor_mod(img, sl))

def shadow(img, shapes):
    yy, xx = np.mgrid[0:H, 0:W]
    keep = np.ones((H, W))
    for cx, cy, sx, sy, k in shapes:
        g = np.exp(-(((xx - cx * SX) / (sx * SX)) ** 2 + ((yy - cy * SY) / (sy * SY)) ** 2))
        core = np.exp(-(((xx - cx * SX) / (0.55 * sx * SX)) ** 2 + ((yy - cy * SY) / (0.6 * sy * SY)) ** 2))
        keep *= 1.0 - k * (0.7 * g + 0.3 * core)
    img *= keep[..., None]

def crown_stamp(home_src):
    """alpha of the crown painted in the home plate (ink box x 390..568, y 804..833 mockup px), with a 3 px margin"""
    c = home_src[801:837, 387:572]
    warm = c[..., 0] - c[..., 2]
    a = np.clip((warm + 25.0) / 130.0, 0, 1)
    a[a < 0.06] = 0
    return a

def place_stamp(img, stamp, cx, cy, width, rgb, mod=True):
    w = int(round(width * SX)); h = int(round(stamp.shape[0] * w / stamp.shape[1]))
    s = cv2.resize(stamp, (w, h), interpolation=cv2.INTER_AREA if w < stamp.shape[1] else cv2.INTER_CUBIC)
    x0 = int(round(cx * SX - w / 2)); y0 = int(round(cy * SY - h / 2))
    sl = (slice(y0, y0 + h), slice(x0, x0 + w))
    paint(img, np.clip(s, 0, 1), sl, rgb, floor_mod(img, sl) if mod else None, soften=0.4)

def save(img, name):
    out = np.clip(np.round(img), 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, name), out[..., ::-1])
    return out

gym = upscale(load('gym_plate.png', clean=False))
locker = upscale(load('locker_plate.jpg', clean=True))
home_raw = load('home_plate.jpg', clean=True)
home = upscale(home_raw)

# training
t = gym.copy(); ring(t, GYM_RING); shadow(t, SHADOWS['train']); save(t, 'T_Gym_TrainBg.png')
# training complete
d = gym.copy(); ring(d, DONE_RING); shadow(d, SHADOWS['done']); save(d, 'T_Gym_DoneBg.png')
# training setup: ring, blur, darker + a little navy (n04 is 0.55x the old training picture)
s = gym.copy(); ring(s, SETUP_RING)
s = gaussian_filter(s, (5.0, 5.0, 0))
s = s * 0.50 + np.array([10.0, 18.0, 38.0])[None, None, :] * 0.18
save(s, 'T_UI_Gym_SetupBg.png')
# locker: dark disc + rim + band + crown + shadow
k = locker.copy()
dcx, dcy, da, db = LOCKER['disc']
disc = (dcx * SX, dcy * SY, da * SX, db * SY)
a, sl = coverage(lambda X, Y: ell_in(X, Y, *disc), (disc[0] - disc[2] - 3, disc[1] - disc[3] - 3, disc[0] + disc[2] + 3, disc[1] + disc[3] + 3))
a = gaussian_filter(a, 0.7)
k[sl] = k[sl] * (1 - a[..., None]) + (k[sl] * 0.55 + np.array([14.0, 18.0, 36.0])[None, None, :]) * a[..., None]
rim_o = (disc[0], disc[1], disc[2] + 0.9 * SX, disc[3] + 0.9 * SY); rim_i = (disc[0], disc[1], disc[2] - 0.9 * SX, disc[3] - 0.9 * SY)
a, sl = coverage(lambda X, Y: ell_in(X, Y, *rim_o) & ~ell_in(X, Y, *rim_i), (rim_o[0] - rim_o[2] - 3, rim_o[1] - rim_o[3] - 3, rim_o[0] + rim_o[2] + 3, rim_o[1] + rim_o[3] + 3))
paint(k, a * 0.75, sl, (178.0, 170.0, 190.0), floor_mod(k, sl), soften=0.4)
ring(k, LOCKER['band'], rgb=(246.0, 152.0, 80.0))
place_stamp(k, crown_stamp(home_raw), LOCKER['crown'][0], LOCKER['crown'][1], LOCKER['crown'][2] * 185.0 / 178.0, (240.0, 176.0, 96.0))
shadow(k, SHADOWS['locker'])
save(k, 'T_Locker_RoomBg.png')
# home
h = home.copy(); shadow(h, SHADOWS['home']); save(h, 'T_Home_Bg.png')

if PRE:
    os.makedirs(PRE, exist_ok=True)
    names = ['T_Home_Bg.png', 'T_UI_Gym_SetupBg.png', 'T_Gym_TrainBg.png', 'T_Gym_DoneBg.png', 'T_Locker_RoomBg.png']
    tiles = [cv2.resize(cv2.imread(os.path.join(OUT, n)), (960, 540), interpolation=cv2.INTER_AREA) for n in names]
    blank = np.zeros_like(tiles[0])
    sheet = np.vstack([np.hstack(tiles[0:2]), np.hstack(tiles[2:4]), np.hstack([tiles[4], blank])])
    cv2.imwrite(os.path.join(PRE, 'prev_backdrops_v3.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
print('done', sorted(os.listdir(OUT)))
