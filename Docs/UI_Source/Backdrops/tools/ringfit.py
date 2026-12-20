# fit an axis-aligned ellipse to the centre line of an orange floor ring (warm = R - B ridge per column)
import numpy as np, sys, json
from PIL import Image
from scipy.ndimage import gaussian_filter1d

def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(float)

def ridge(img, x, y0, y1, half=2):
    col = img[:, max(0, x - half):x + half + 1].mean(1)
    warm = gaussian_filter1d(col[:, 0] - col[:, 2], 1.2)
    seg = warm[y0:y1]
    i = int(np.argmax(seg))
    if 0 < i < len(seg) - 1:
        a, b, c = seg[i - 1], seg[i], seg[i + 1]
        den = a - 2 * b + c
        off = 0.5 * (a - c) / den if den != 0 else 0.0
    else:
        off = 0.0
    return y0 + i + off, seg[i] - np.median(seg), col[y0 + i]

def fit(P):
    X = np.stack([P[:, 0] ** 2, P[:, 1] ** 2, P[:, 0], P[:, 1]], 1)
    coef, *_ = np.linalg.lstsq(X, np.ones(len(P)), rcond=None)
    A, C, D, E = coef
    cx = -D / (2 * A); cy = -E / (2 * C)
    F = 1 + A * cx * cx + C * cy * cy
    return cx, cy, np.sqrt(F / A), np.sqrt(F / C)

def resid(P, e):
    cx, cy, a, b = e
    out = []
    for x, y in P:
        t = max(1 - ((x - cx) / a) ** 2, 0)
        yy = cy - b * np.sqrt(t) if y < cy else cy + b * np.sqrt(t)
        out.append(y - yy)
    return np.array(out)

def run(path, cols, top, bot, thr=15):
    img = load(path)
    pts = []
    for x in cols:
        for (y0, y1) in (top, bot):
            y, s, c = ridge(img, x, y0, y1)
            if s > thr:
                pts.append((x, y))
    P = np.array(pts, float)
    e = fit(P)
    for _ in range(3):
        r = resid(P, e)
        keep = np.abs(r) < max(2.5, 2.5 * np.median(np.abs(r)))
        P = P[keep]; e = fit(P)
    r = resid(P, e)
    return e, len(P), float(np.abs(r).max())

if __name__ == '__main__':
    cfg = json.loads(sys.argv[1])
    e, n, mx = run(cfg['path'], list(range(*cfg['cols'][0])) + list(range(*cfg['cols'][1])), tuple(cfg['top']), tuple(cfg['bot']), cfg.get('thr', 15))
    print('%s ellipse cx %.1f cy %.1f a %.1f b %.1f  (%d pts, max resid %.1f)' % (cfg['path'], *e, n, mx))
