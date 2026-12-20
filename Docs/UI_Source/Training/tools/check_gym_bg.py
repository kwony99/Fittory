# check_gym_bg.py - does a training background still hold mockup UI, and do the filled areas meet the picture smoothly?
#   python3 check_gym_bg.py <picture 1672x941 or 1920x1080> [fill_mask.npy]
# (a) no UI colours left in the UI / bunny areas: saturated orange (digits, pills), near white (text), green (toast,
#     camera placeholder) - the floor ring band (+-14 px of the fitted ellipse) is allowed
# (b) seams: along the edge of every filled area, the mean of a 3 px band inside vs outside, in 24 px pieces, differs < 12
# (c) the texture file is 1920x1080
import sys, numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, binary_dilation, label
p = sys.argv[1]
im = Image.open(p).convert('RGB')
size_ok = im.size == (1920, 1080)
a = np.asarray(im.resize((1672, 941), Image.LANCZOS) if im.size != (1672, 941) else im).astype(float)
H, W, _ = a.shape
R, G, B = a[..., 0], a[..., 1], a[..., 2]
UI = [(40, 8, 266, 80), (518, 3, 1156, 75), (1436, 3, 1649, 79), (361, 80, 1309, 204), (1428, 82, 1534, 182),
      (1540, 82, 1648, 182), (34, 266, 433, 679), (660, 755, 1004, 832), (420, 829, 1195, 919), (1293, 266, 1643, 845),
      (682, 180, 992, 740)]
area = np.zeros((H, W), bool)
for x0, y0, x1, y1 in UI:
    area[y0:y1, x0:x1] = True
xs = np.arange(W); t = np.clip(1 - ((xs - 818.2) / 380.3) ** 2, 0, None)
ring = np.zeros((H, W), bool)
yy = np.arange(H)[:, None]
for arc in (720.8 - 62.8 * np.sqrt(t), 720.8 + 62.8 * np.sqrt(t)):
    ring |= (np.abs(yy - arc[None, :]) < 14) & (np.abs(xs - 818.2) < 383)[None, :]
orange = (R > 220) & (G > 105) & (G < 195) & (B < 65)          # UI orange (pills, digits), not warm floor light
white = (R > 205) & (G > 205) & (B > 205)
green = (G > 140) & (G > R + 40) & (G > B + 30)
cam = np.zeros((H, W), bool); cam[266:845, 1293:1643] = True     # camera panel: the gym there is n07 brightened (warm floor
bad = area & ~ring & ((orange & ~cam) | white | green)            # reflections look orange) - only white / green count
na = int(bad.sum())
seam_max = None
if len(sys.argv) > 2:
    m = np.load(sys.argv[2])
    inner = m & ~binary_erosion(m, iterations=3)
    outer = binary_dilation(m, iterations=3) & ~m
    g = a.mean(2)
    worst = 0.0
    edge = inner | outer
    for y0 in range(0, H, 24):
        for x0 in range(0, W, 24):
            sl = (slice(y0, y0 + 24), slice(x0, x0 + 24))
            i_, o_ = inner[sl], outer[sl]
            if i_.sum() > 20 and o_.sum() > 20 and ring[sl].mean() < 0.1:   # ring joints are checked by eye (band profile)
                worst = max(worst, abs(g[sl][i_].mean() - g[sl][o_].mean()))
    seam_max = round(worst, 1)
ok = na < 40 and size_ok in (True,) and (seam_max is None or seam_max < 12)
print('CHECK', 'PASS' if ok else 'FAIL', '| UI-colour pixels', na, '| size', im.size, '| worst seam step', seam_max)
