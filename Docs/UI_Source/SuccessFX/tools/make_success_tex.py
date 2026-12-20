# make_success_tex.py - textures of the success effects (12/06, HANDOFF.md 37). Computer Python 3 + Pillow + numpy.
#   python3 tools/make_success_tex.py      (from Docs/UI_Source/SuccessFX; writes textures/)
#   T_FX_AirRing    256 x 256: soft white ring (the "whoosh" ring under the bunny's feet when it leaps), empty middle,
#                   bright inner edge fading outward
#   T_FX_SpeedLines 512 x 512: speed streak pattern in polar layout for M_UI_SpeedLines - x = angle (wraps left/right),
#                   y = distance from the screen centre (wraps top/bottom, the material scrolls it): thin white streaks of
#                   random length / brightness, soft ends
import os
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(os.path.dirname(HERE), 'textures')
rng = np.random.default_rng(1206)

def air_ring(n=256):
    y, x = np.mgrid[0:n, 0:n] + 0.5
    r = np.hypot(x - n / 2, y - n / 2) / (n / 2)            # 0 centre .. 1 edge
    a = np.exp(-((r - 0.78) / 0.07) ** 2)                    # main ring
    a += 0.45 * np.exp(-((r - 0.66) / 0.12) ** 2) * (r < 0.78)   # soft glow inside the ring
    a *= np.clip((1.0 - r) / 0.06, 0, 1)                     # nothing at the very edge
    a = np.clip(a, 0, 1)
    img = np.zeros((n, n, 4), np.uint8); img[..., :3] = 255; img[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(img, 'RGBA')

def speed_lines(n=512, count=150):
    a = np.zeros((n, n), np.float32)
    ys = np.arange(n)
    for _ in range(count):
        cx = rng.uniform(0, n)                  # angle position
        w = rng.uniform(0.6, 1.6)               # half width in px
        y0 = rng.uniform(0, n)                  # start (distance)
        ln = rng.uniform(60, 260)               # length
        b = rng.uniform(0.35, 1.0)              # brightness
        t = ((ys - y0) % n) / ln                # 0..1 along the streak (wraps)
        prof = np.where(t < 1, np.sin(np.clip(t, 0, 1) * np.pi) ** 0.7, 0)      # soft both ends
        xs = np.arange(n)
        dx = np.minimum(np.abs(xs - cx), n - np.abs(xs - cx))                  # wrap left/right
        col = np.exp(-(dx / w) ** 2)
        a = np.maximum(a, b * prof[:, None] * col[None, :])
    img = np.zeros((n, n, 4), np.uint8); img[..., :3] = 255; img[..., 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(img, 'RGBA')

if __name__ == '__main__':
    os.makedirs(TEX, exist_ok=True)
    air_ring().save(os.path.join(TEX, 'T_FX_AirRing.png'))
    speed_lines().save(os.path.join(TEX, 'T_FX_SpeedLines.png'))
    print('ok')
