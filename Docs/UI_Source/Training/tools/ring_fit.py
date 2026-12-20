# find the orange floor ring in n04/n05 (shared background) and fit an ellipse to its centre line
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
A = np.asarray(Image.open('n04_setup.png').convert('RGB')).astype(float)
B = np.asarray(Image.open('n05_setup_add.png').convert('RGB')).astype(float)
warm = lambda a: a[..., 0] - a[..., 2]
pts = []
def ridge(img, x, y0, y1):
    col = gaussian_filter1d(warm(img[:, x - 2:x + 3].mean(1)), 1.5)
    seg = col[y0:y1]; i = int(np.argmax(seg)); 
    # sub-pixel peak
    if 0 < i < len(seg) - 1:
        a, b, c = seg[i - 1], seg[i], seg[i + 1]; off = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0
    else:
        off = 0
    return y0 + i + off, seg[i] - np.median(seg)
for x in list(range(230, 471, 20)) + list(range(1200, 1400, 20)):
    for (y0, y1) in [(690, 760), (815, 880)]:
        y, s = ridge(A, x, y0, y1)
        if s > 12: pts.append((x, y))
for x in (822, 830, 838):
    for (y0, y1) in [(690, 712), (862, 890)]:
        y, s = ridge(B, x, y0, y1); pts.append((x, y))
P = np.array(pts)
# ellipse x^2/a^2 ... axis-aligned: ((x-cx)/a)^2 + ((y-cy)/b)^2 = 1 -> fit general conic with no xy term: A x^2 + C y^2 + D x + E y = 1
X = np.stack([P[:, 0] ** 2, P[:, 1] ** 2, P[:, 0], P[:, 1]], 1)
coef, *_ = np.linalg.lstsq(X, np.ones(len(P)), rcond=None)
Ac, Cc, Dc, Ec = coef
cx = -Dc / (2 * Ac); cy = -Ec / (2 * Cc)
F = 1 + Ac * cx * cx + Cc * cy * cy
a = np.sqrt(F / Ac); b = np.sqrt(F / Cc)
print('ellipse cx %.1f cy %.1f a %.1f b %.1f from %d points' % (cx, cy, a, b, len(P)))
res = []
for x, y in P:
    t = 1 - ((x - cx) / a) ** 2
    yy = cy - b * np.sqrt(max(t, 0)) if y < cy else cy + b * np.sqrt(max(t, 0))
    res.append(y - yy)
print('residuals', np.round(res, 1))
np.save('ring_ellipse.npy', np.array([cx, cy, a, b]))
