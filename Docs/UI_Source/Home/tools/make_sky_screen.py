# T_Home_SkyScreen: night sky laid out in SCREEN space (1920x1080, = viewport UV), moon at the mockup position (133,245)/(1672,941)
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
OUT = '/mnt/user-data/outputs/claude_upload/home/tex_v4/'
rng = np.random.default_rng(11)
W, H = 1920, 1080
y = np.linspace(0, 1, H)[:, None]
top = np.array([52, 106, 192], np.float32); bot = np.array([30, 66, 128], np.float32)
t = np.clip((y - 0.15) / 0.35, 0, 1)
sky = top * (1 - t[..., None]) + bot * t[..., None]
sky = np.broadcast_to(sky, (H, W, 3)).copy()
yy, xx = np.ogrid[:H, :W]
# cloud banks: overlapping discs with a flat base, lit from the top, kept away from the moon
cl = np.zeros((H, W), np.float32); lit = np.zeros((H, W), np.float32)
mxx, myy = 225 / 1672 * W, 245 / 941 * H
for bank_y, x0, x1 in [(330, 240, 700), (430, -60, 380), (450, 520, 900), (540, 150, 650), (620, -80, 300), (640, 560, 900)]:
    x = x0
    while x < x1:
        r = rng.uniform(26, 58); cx = x; cy = bank_y - r * rng.uniform(0.2, 0.6)
        if np.hypot(cx - mxx, cy - myy) < 150:
            x += r; continue
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        m = np.clip((r - d) / 5.0, 0, 1) * (yy < bank_y + 4)
        cl = np.maximum(cl, m)
        lit = np.maximum(lit, m * np.clip(1.0 - (yy - (cy - r)) / (1.6 * r), 0, 1))
        x += r * rng.uniform(0.55, 0.9)
cl = gaussian_filter(cl, 5); lit = gaussian_filter(lit, 6)
cloud_dark = np.array([54, 92, 160], np.float32); cloud_lit = np.array([120, 160, 222], np.float32)
cc = cloud_dark * (1 - lit[..., None]) + cloud_lit * lit[..., None]
sky = sky * (1 - 0.75 * cl[..., None]) + cc * 0.75 * cl[..., None]
mx, my, mr = 225 / 1672 * W, 245 / 941 * H, 26.0
dd = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
glow = np.exp(-((dd / (mr * 2.0)) ** 2)) * 0.45 + np.exp(-((dd / (mr * 5)) ** 2)) * 0.15
sky = sky + np.array([120, 150, 210], np.float32) * glow[..., None]
disc = np.clip((mr - dd) / 1.5, 0, 1)
maria = gaussian_filter(rng.standard_normal((H, W)), 4); maria = (maria - maria.min()) / (maria.max() - maria.min())
moon = np.array([232, 240, 255], np.float32) * (0.86 + 0.14 * maria[..., None])
sky = sky * (1 - disc[..., None]) + moon * disc[..., None]
for _ in range(160):
    sx, sy = int(rng.uniform(0, 800)), int(rng.uniform(150, 560)); b = rng.uniform(140, 230)
    if cl[sy, sx] < 0.25 and dd[sy, sx] > mr * 3:
        sky[sy:sy + 2, sx:sx + 2] = np.maximum(sky[sy:sy + 2, sx:sx + 2], b)
Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).save(OUT + 'T_Home_SkyScreen.png', optimize=True)
Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).crop((0, 150, 900, 600)).save('prev/sky_screen_crop.png')
print('ok')
