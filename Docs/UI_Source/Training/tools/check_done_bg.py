# check_done_bg.py - is the 훈련 완료 background free of the mockup's UI and bunny, and do the filled areas meet the picture?
#   python3 check_done_bg.py <picture 1672x941 or 1920x1080> [done_fill_mask.npy]
# (a) no UI colours in the title / panel boxes: near white (text, check), UI orange (digits, button); the floor ring band is allowed
# (b) no bunny colours in the bunny box: peach skin, red scarf, bright blue (headband, overalls) - window, lamp and ring band left out
# (c) seams: along the edge of every filled area, mean of a 3 px band inside vs outside, in 24 px pieces, differs < 12
#     (pieces touching a real object - window, lamps, rollers, rack, bench - are left out: their edges are real; ring band px too)
# (d) the texture file is 1920x1080
import sys, numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, binary_dilation, label
p = sys.argv[1]
im = Image.open(p).convert('RGB')
size_ok = im.size == (1920, 1080)
a = np.asarray(im.resize((1672, 941), Image.LANCZOS) if im.size != (1672, 941) else im).astype(float)
H, W, _ = a.shape
R, G, B = a[..., 0], a[..., 1], a[..., 2]
def box(x0, y0, x1, y1):
    m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True; return m
ui = box(36, 8, 262, 82) | box(765, 31, 1641, 898)
bun = box(255, 125, 650, 800)
skip = box(140, 195, 305, 385) | box(615, 235, 705, 355) | box(560, 445, 780, 650)   # window, right lamp, bench
xs = np.arange(W); t = np.clip(1 - ((xs - 441.9) / 289.4) ** 2, 0, None)
ring = np.zeros((H, W), bool); yy = np.arange(H)[:, None]
for arc in (773.6 - 55.0 * np.sqrt(t), 773.6 + 55.0 * np.sqrt(t)):
    ring |= (np.abs(yy - arc[None, :]) < 16) & (np.abs(xs - 441.9) < 292)[None, :]
white = (R > 205) & (G > 205) & (B > 205)
orange = (R > 220) & (G > 105) & (G < 195) & (B < 65)
peach = (R > 170) & (G > 120) & (B > 90) & (R - B > 35) & (R - G < 75) & ((R + G + B) / 3 > 150)
red = (R > 150) & (G < 75) & (B < 75)
blue = (B > 150) & (B > R + 60) & (G > 70)
n_ui = int((ui & ~ring & (white | orange)).sum())
n_bun = int((bun & ~ring & ~skip & (peach | red | blue)).sum())
seam_max = None
if len(sys.argv) > 2:
    m = np.load(sys.argv[2])
    inner = m & ~binary_erosion(m, iterations=3) & ~ring; outer = binary_dilation(m, iterations=3) & ~m & ~ring   # the ring band is its own edge
    g = a.mean(2); worst = 0.0
    objs = box(140, 190, 310, 392) | box(84, 236, 164, 356) | box(612, 236, 708, 356) | box(556, 441, 784, 654) | box(184, 488, 276, 636) | box(14, 461, 216, 656)
    edge = binary_dilation(m, iterations=1) & ~binary_erosion(m, iterations=1)
    ys_, xs_ = np.nonzero(edge)
    for by in range(0, H, 24):
        for bx in range(0, W, 24):
            sl = (slice(by, by + 24), slice(bx, bx + 24))
            i_ = inner[sl]; o_ = outer[sl]
            if i_.sum() > 20 and o_.sum() > 20 and not objs[sl].any():
                worst = max(worst, abs(g[sl][i_].mean() - g[sl][o_].mean()))
    seam_max = worst
ok = n_ui == 0 and n_bun < 40 and size_ok and (seam_max is None or seam_max < 12)
print('UI px %d, bunny px %d, size %s, seam max %s -> CHECK %s' % (n_ui, n_bun, im.size, 'n/a' if seam_max is None else '%.1f' % seam_max,
      'PASS' if ok else 'FAIL'))
