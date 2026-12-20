# find light border lines along a scan: prints positions where luminance jumps above a threshold
import sys
from PIL import Image
import numpy as np
def scan(src, axis, fixed, rng, thr=95):
    a = np.asarray(Image.open(src).convert('L')).astype(int)
    vals = a[fixed, rng[0]:rng[1]] if axis == 'x' else a[rng[0]:rng[1], fixed]
    hits = [rng[0] + i for i, v in enumerate(vals) if v > thr]
    # group consecutive
    groups = []
    for p in hits:
        if groups and p - groups[-1][-1] <= 1: groups[-1].append(p)
        else: groups.append([p])
    return [(g[0], g[-1], int(vals[g[0] - rng[0]:g[-1] - rng[0] + 1].max())) for g in groups]
if __name__ == '__main__':
    for line in sys.stdin:
        if not line.strip(): continue
        src, axis, fixed, r0, r1, *t = line.split()
        print(src[:2], axis, fixed, (r0, r1), scan(src, axis, int(fixed), (int(r0), int(r1)), int(t[0]) if t else 95))
