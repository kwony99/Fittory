# make_wind_tex.py - pictures for the drone's wind attack (12/06, HANDOFF.md 34). Computer Python (Pillow + numpy).
#   python tools/make_wind_tex.py <Docs/UI_Source/Boss folder>
# -> textures/T_FX_WindStreak.png (128 x 512: white, alpha = one long soft wind streak running top <-> bottom, a few thin threads in it.
#                                  Tall because Niagara's velocity-aligned sprites stretch the texture's V (up-down) along the velocity)
#    textures/T_FX_RotorBlur.png  (512 x 512: light grey, alpha = a spinning-propeller blur disc: hole in the middle, fine smear lines,
#                                  a brighter ring where the blade tips run; transparent past the tips)
import sys, os
import numpy as np
from PIL import Image
OUT = os.path.join(sys.argv[1] if len(sys.argv) > 1 else '.', 'textures')
os.makedirs(OUT, exist_ok=True)

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)

def noise1(n, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random(cells + 2)
    xs = np.linspace(0, cells, n, endpoint=False)
    i = np.floor(xs).astype(int); f = xs - i; f = f * f * (3 - 2 * f)
    return g[i] * (1 - f) + g[i + 1] * f

# ---- wind streak (W across, H along the wind) ----
W, H = 128, 512
y, x = np.mgrid[0:H, 0:W]
u = (x + 0.5) / W * 2 - 1            # -1 .. 1 across
v = (y + 0.5) / H                    # 0 (top) .. 1 (bottom) along
along = smooth(0.0, 0.22, v) * smooth(1.0, 0.45, v)          # short soft head, long fading tail
along = along * (0.75 + 0.25 * noise1(H, 9, 5)[:, None])     # a little unevenness along the streak
core = np.exp(-(u / 0.30) ** 2)                               # soft body
threads = np.zeros_like(u)
for k, (c, wdt, s) in enumerate([(-0.28, 0.07, 0.55), (0.05, 0.05, 0.9), (0.33, 0.06, 0.5)]):
    run = smooth(0.05 + 0.1 * k, 0.3 + 0.08 * k, v) * smooth(0.98 - 0.08 * k, 0.6 - 0.05 * k, v)
    threads += s * np.exp(-((u - c) / wdt) ** 2) * run
a = np.clip((0.45 * core + 0.75 * threads) * along, 0, 1)
a *= smooth(1.0, 0.85, np.abs(u))                             # never touch the sides
rgb = np.ones_like(a)
img = np.dstack([rgb, rgb, rgb, a])
Image.fromarray((img * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'T_FX_WindStreak.png'))

# ---- rotor blur disc ----
N = 512
y, x = np.mgrid[0:N, 0:N]
u = (x + 0.5) / N * 2 - 1; v = (y + 0.5) / N * 2 - 1
r = np.sqrt(u * u + v * v); ang = np.arctan2(v, u)
hub = smooth(0.13, 0.30, r)                                   # see-through middle (the hub shows)
tips = smooth(1.0, 0.93, r)                                   # nothing past the blade tips
body = 0.36 + 0.035 * np.cos(r * 30.0) * smooth(0.3, 0.6, r)  # very faint rings (blade sections)
smear = 0.16 * (np.cos(ang * 2.0 + r * 2.5) * 0.5 + 0.5) ** 2 * smooth(0.2, 0.7, r)     # two soft blade smears
smear += 0.07 * (np.cos(ang * 11.0 + r * 5.0) * 0.5 + 0.5) * smooth(0.3, 0.9, r)        # fine smear lines
ring = 0.30 * np.exp(-((r - 0.87) / 0.045) ** 2)               # where the blade tips run
a = np.clip((body + smear + ring) * hub * tips, 0, 1)
g = np.clip(0.82 + 0.18 * smooth(0.7, 0.9, r), 0, 1)          # a touch brighter at the rim
img = np.dstack([g, g, g * 1.02, a])
img[..., 2] = np.clip(img[..., 2], 0, 1)
Image.fromarray((img * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'T_FX_RotorBlur.png'))
print('ok', OUT)
