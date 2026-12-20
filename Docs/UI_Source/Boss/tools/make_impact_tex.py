# make_impact_tex.py - pictures for the laser hit on the floor (12/04, HANDOFF.md 30). Computer Python (Pillow + numpy).
#   python tools/make_impact_tex.py <Docs/UI_Source/Boss folder>
# -> textures/T_FX_SmokePuff.png (256 x 256: white, alpha = a soft cloud puff with wispy edges, for the smoke sprites)
#    textures/T_FX_Scorch.png    (256 x 256: dark burnt brown, alpha = an uneven burn mark with splash streaks, lies on the floor)
import sys, os, math
import numpy as np
from PIL import Image
OUT = os.path.join(sys.argv[1] if len(sys.argv) > 1 else '.', 'textures')
os.makedirs(OUT, exist_ok=True)
N = 256
rng = np.random.default_rng(20261204)

def value_noise(n, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random((cells + 3, cells + 3))
    xs = np.linspace(0, cells, n, endpoint=False)
    i = np.floor(xs).astype(int); f = xs - i
    f = f * f * (3 - 2 * f)                      # smoothstep
    a = g[np.ix_(i, i)]; b = g[np.ix_(i + 1, i)]; c = g[np.ix_(i, i + 1)]; d = g[np.ix_(i + 1, i + 1)]
    fx = f[:, None]; fy = f[None, :]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def fbm(n, base, octaves, seed):
    s = np.zeros((n, n)); amp = 1.0; tot = 0.0
    for o in range(octaves):
        s += amp * value_noise(n, base * 2 ** o, seed + o); tot += amp; amp *= 0.5
    return s / tot

y, x = np.mgrid[0:N, 0:N]
u = (x + 0.5) / N * 2 - 1; v = (y + 0.5) / N * 2 - 1
r = np.sqrt(u * u + v * v)
ang = np.arctan2(v, u)

# ---- smoke puff: one soft round cloud, its outline pushed in and out by noise (domain warp), wispy inside ----
w1 = fbm(N, 3, 4, 11); w2 = fbm(N, 3, 4, 23)
uw = u + 0.30 * (w1 - 0.5); vw = v + 0.30 * (w2 - 0.5)
rw = np.sqrt(uw * uw + vw * vw)
body = np.clip((0.78 - rw) / 0.55, 0, 1) ** 1.4            # soft falloff toward a wobbly rim
detail = fbm(N, 6, 5, 37)
a = body * (0.30 + 0.95 * detail)
edge = np.clip((1.0 - r) / 0.30, 0, 1)                   # never touch the border
a = np.clip(a * 1.25, 0, 1) * edge
rgb = np.clip(0.80 + 0.20 * fbm(N, 10, 3, 53), 0, 1)        # nearly white, slight variation (particle color tints it)
img = np.dstack([rgb, rgb, rgb, a])
Image.fromarray((img * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'T_FX_SmokePuff.png'))

# ---- scorch: dark core, uneven rim, thin splash streaks ----
nz = fbm(N, 5, 5, 41)
rim = 0.62 + 0.20 * (nz - 0.5) * 2 + 0.05 * np.sin(ang * 7 + 1.3)
core = np.clip((rim - r) / 0.22, 0, 1)                    # soft edge of the burn
spokes = np.clip(np.cos(ang * 13 + 0.7 * np.sin(ang * 3)) * 0.5 + 0.5, 0, 1) ** 6
streak = spokes * np.clip((0.95 - r) / 0.35, 0, 1) * np.clip((r - 0.30) / 0.2, 0, 1) * (0.5 + 0.5 * nz)
a = np.clip(core * (0.55 + 0.45 * fbm(N, 10, 3, 57)) + streak * 0.55, 0, 1)
a *= np.clip((1.0 - r) / 0.12, 0, 1)
a = np.clip(a * (0.75 + 0.35 * np.clip(1 - r / 0.45, 0, 1)), 0, 1)
dark = np.clip(0.10 + 0.18 * (r / 0.8) + 0.06 * (fbm(N, 12, 3, 77) - 0.5), 0, 1)   # blacker in the middle, brown toward the rim
img = np.dstack([dark * 1.0, dark * 0.72, dark * 0.55, a])
Image.fromarray((img * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'T_FX_Scorch.png'))
print('ok', OUT)
