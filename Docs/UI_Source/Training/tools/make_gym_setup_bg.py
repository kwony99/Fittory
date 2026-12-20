# T_UI_Gym_SetupBg - the blurred gym behind the training setup panels (mockups n04 / n05, 2026-11-24, phase 4)
# n04 and n05 share one background picture (pixel-identical where both show it). The game draws its own panel shadows,
# so the panels' drop shadows are taken OUT of the picture:
#   known = n04 outside its centre panel, with the measured shadow profiles divided out next to the panel
#           + the middle of the gap between the two n05 panels (x 824..833, unshadowed there)
#   holes = the n04 panel minus that gap (two rectangles) + the "← 훈련소" text; each filled by
#     1) a ring-free copy (the orange arcs replaced by a vertical blend),
#     2) a row formula: low-pass of the left / right edge profiles blended linearly + their detail fading out over ~30 px,
#     3) a harmonic correction (Laplace, DST solver) so it meets all four sides without seams,
#     4) the top arc of the orange ring drawn back on the fitted ellipse with the colour measured beside the holes, + grain.
# Shadow profiles (ratio shadowed / clear, measured n05 vs n04 where only one of them has a panel):
#   side d=1..8 px from the outline, bottom d=1..13 (n04 outline row 851), top d=1..3.
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
from scipy.fft import dstn, idstn
A = np.asarray(Image.open('n04_setup.png').convert('RGB')).astype(np.float64)
B = np.asarray(Image.open('n05_setup_add.png').convert('RGB')).astype(np.float64)
H, W, _ = A.shape
cx, cy, ea, eb = np.load('ring_ellipse.npy')
img = A.copy()
HOLE_COLS = [(472, 824), (834, 1200)]; HY0, HY1 = 146, 865            # n04 panel + its drop shadow (sides ~7 px, bottom ~13 px)
img[HY0:846, 824:834] = B[HY0:846, 824:834]
# below row 845 the gap is darkened by the n05 panels' rounded bottom corners: blend down to the clear row 865
for i, y in enumerate(range(846, HY1)):
    a = (i + 1) / float(HY1 - 845)
    img[y, 824:834] = B[845, 824:834] * (1 - a) + A[HY1, 824:834] * a
known = np.ones((H, W), bool)
for X0, X1 in HOLE_COLS:
    known[HY0:HY1, X0:X1] = False
known[44:106, 92:290] = False
xs = np.arange(W)
t = np.clip(1 - ((xs - cx) / ea) ** 2, 0, None)
ytop = cy - eb * np.sqrt(t); ybot = cy + eb * np.sqrt(t)
inring = np.abs(xs - cx) < ea * 0.995
HT, HB = 10, 13
rf = img.copy()
for x in xs[inring]:
    for yc, h in ((ytop[x], HT), (ybot[x], HB)):
        y0 = int(np.floor(yc - h)) - 1; y1 = int(np.ceil(yc + h)) + 1
        if not (0 <= y0 and y1 < H):
            continue
        if known[y0, x] and known[y1, x]:
            w = (np.arange(y0, y1 + 1) - y0) / float(y1 - y0)
            rf[y0:y1 + 1, x] = img[y0, x] * (1 - w)[:, None] + img[y1, x] * w[:, None]
        elif known[y1, x]:            # band cut by a hole above: hold the floor colour below the ring
            kk = known[y0:y1 + 1, x]
            rf[y0:y1 + 1, x][kk] = img[y1, x]
        elif known[y0, x]:
            kk = known[y0:y1 + 1, x]
            rf[y0:y1 + 1, x][kk] = img[y0, x]
def fill_hole(X0, Y0, X1, Y1, tau=30.0, lo_sigma=18.0):
    M, N = Y1 - Y0, X1 - X0
    rows = np.arange(Y0 - 1, Y1 + 1)
    Lp = gaussian_filter1d(np.array([rf[y, X0 - 5:X0 - 1].mean(0) for y in rows]), 1.5, axis=0)
    Rp = gaussian_filter1d(np.array([rf[y, X1 + 1:X1 + 5].mean(0) for y in rows]), 1.5, axis=0)
    Llo = gaussian_filter1d(Lp, lo_sigma, axis=0, mode='nearest'); Rlo = gaussian_filter1d(Rp, lo_sigma, axis=0, mode='nearest')
    xx = np.arange(X0 - 1, X1 + 1).astype(float)
    w = (xx - (X0 - 1)) / float(X1 - X0 + 1)
    fl = np.exp(-(xx - (X0 - 1)) / tau); fr = np.exp(-((X1) - xx) / tau)
    F = (Llo[:, None] * (1 - w)[None, :, None] + Rlo[:, None] * w[None, :, None]
         + (Lp - Llo)[:, None] * fl[None, :, None] + (Rp - Rlo)[:, None] * fr[None, :, None])
    bc = rf[Y0 - 1:Y1 + 1, X0 - 1:X1 + 1] - F
    rhs = np.zeros((M, N, 3))
    rhs[0] -= bc[0, 1:-1]; rhs[-1] -= bc[-1, 1:-1]; rhs[:, 0] -= bc[1:-1, 0]; rhs[:, -1] -= bc[1:-1, -1]
    p = np.arange(1, M + 1)[:, None]; q = np.arange(1, N + 1)[None, :]
    lam = 2 * np.cos(np.pi * p / (M + 1)) + 2 * np.cos(np.pi * q / (N + 1)) - 4
    C = np.stack([idstn(dstn(rhs[..., c], type=1) / lam, type=1) for c in range(3)], -1)
    return F[1:-1, 1:-1] + C
result = img.copy()
for X0, X1 in HOLE_COLS:
    result[HY0:HY1, X0:X1] = fill_hole(X0, HY0, X1, HY1)
result[44:106, 92:290] = fill_hole(92, 44, 290, 106, tau=15.0, lo_sigma=6.0)
# top arc of the ring back in (inside the panel holes), colour delta from known columns
def arc_delta(yarc, h):
    d = np.full((W, 3), np.nan)
    for x in xs[inring]:
        yc = int(round(yarc[x]))
        if 0 <= yc - h and yc + h < H and known[yc - h:yc + h + 1, x].all():
            d[x] = (img[yc - 2:yc + 3, x] - rf[yc - 2:yc + 3, x]).mean(0)
    good = ~np.isnan(d[:, 0])
    return np.stack([np.interp(xs, xs[good], gaussian_filter1d(d[good, c], 2)) for c in range(3)], -1)
ys = np.arange(HY0, HY1)[:, None]
rng = np.random.default_rng(7)
for yarc, h, sig in ((ytop, HT, 3.6), (ybot, HB, 5.0)):
    dd = arc_delta(yarc, h)
    for X0, X1 in HOLE_COLS:
        pr = np.exp(-0.5 * ((ys - yarc[None, X0:X1]) / sig) ** 2) * inring[None, X0:X1]
        result[HY0:HY1, X0:X1] += pr[..., None] * dd[None, X0:X1, :]
for X0, X1 in HOLE_COLS:
    result[HY0:HY1, X0:X1] += rng.normal(0, 1.0, (HY1 - HY0, X1 - X0, 3))
result[44:106, 92:290] += rng.normal(0, 1.0, (62, 198, 3))
# soften the seams (the fill meets the picture with matching values but not matching slopes): blur a band around each hole edge
from scipy.ndimage import gaussian_filter, distance_transform_edt
hole = ~known
dist = distance_transform_edt(hole) + distance_transform_edt(~hole)       # distance to the hole edge, either side
band = np.clip(1.0 - dist / 8.0, 0, 1) ** 1.5
blur = np.stack([gaussian_filter(result[..., c], 2.5) for c in range(3)], -1)
result = result * (1 - band[..., None]) + blur * band[..., None]
result = np.clip(result, 0, 255)
Image.fromarray(result.round().astype(np.uint8)).save('T_UI_Gym_SetupBg.png')
Image.fromarray(np.clip(result * 2.2, 0, 255).astype(np.uint8)).save('x/prev_bg_bright.png')
print('ok')
