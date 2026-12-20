# make_home_tex.py - T_Home_FloorMark (yellow double ring + crown, transparent) and T_Home_NightSky (moon, clouds, stars)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter
OUT = '/mnt/user-data/outputs/claude_upload/home/tex_v1/'
rng = np.random.default_rng(7)
# ---------- floor mark (top view, +X of the actor = up in the texture) ----------
S = 2048; C = S / 2
img = Image.new('L', (S * 2, S * 2), 0)   # draw at 2x then downsample for smooth edges
d = ImageDraw.Draw(img); k = 2
def ring(r, w):
    d.ellipse([(C - r) * k, (C - r) * k, (C + r) * k, (C + r) * k], fill=255)
    d.ellipse([(C - r + w) * k, (C - r + w) * k, (C + r - w) * k, (C + r - w) * k], fill=0)
ring(1000, 52)      # outer ring
ring(640, 74)       # inner ring
# crown: base band + 3 points (middle taller), pointing to the top of the texture
cw, ch = 400, 190; x0, y0 = C - cw / 2, C - ch / 2 + 20
band = [(x0, y0 + ch * 0.62), (x0 + cw, y0 + ch * 0.62), (x0 + cw - 8, y0 + ch), (x0 + 8, y0 + ch)]
pts = [(x0, y0 + ch * 0.66), (x0 - 4, y0 + ch * 0.12), (x0 + cw * 0.30, y0 + ch * 0.45), (x0 + cw * 0.5, y0 - ch * 0.05),
       (x0 + cw * 0.70, y0 + ch * 0.45), (x0 + cw + 4, y0 + ch * 0.12), (x0 + cw, y0 + ch * 0.66)]
d.polygon([(x * k, y * k) for x, y in pts], fill=255)
d.polygon([(x * k, y * k) for x, y in band], fill=255)
a = np.asarray(img.resize((S, S), Image.LANCZOS)).astype(np.float32) / 255.0
# paint wear: low-frequency + speckle
n1 = gaussian_filter(rng.standard_normal((S, S)), 24); n1 = (n1 - n1.min()) / (n1.max() - n1.min())
n2 = rng.random((S, S))
wear = np.clip(0.80 + 0.25 * n1 - (n2 > 0.985) * 0.5, 0.35, 1.0)
alpha = np.clip(a * wear, 0, 1)
col = np.zeros((S, S, 3), np.float32)
base = np.array([226, 162, 70], np.float32)
col[:] = base * (0.92 + 0.12 * n1[..., None])
rgba = np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)
Image.fromarray(rgba, 'RGBA').save(OUT + 'T_Home_FloorMark.png', optimize=True)
# ---------- night sky ----------
W, H = 2048, 1024
y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
top = np.array([10, 24, 62], np.float32); bot = np.array([46, 84, 150], np.float32)
sky = top * (1 - y[..., None]) + bot * y[..., None]
sky = np.broadcast_to(sky, (H, W, 3)).copy()
# clouds: several soft blobs, lighter blue, mostly lower half
cl = np.zeros((H, W), np.float32)
for _ in range(60):
    cx, cy = rng.uniform(0, W), rng.uniform(H * 0.35, H * 1.05); rx, ry = rng.uniform(80, 260), rng.uniform(25, 70)
    yy, xx = np.ogrid[:H, :W]
    cl += np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)) * rng.uniform(0.3, 0.8)
cl = gaussian_filter(cl, 6); cl = np.clip(cl / cl.max(), 0, 1) ** 1.3
cloud_col = np.array([120, 150, 200], np.float32)
sky = sky * (1 - 0.55 * cl[..., None]) + cloud_col * 0.55 * cl[..., None]
# moon at (0.28, 0.28): glow + disc
mx, my, mr = W * 0.28, H * 0.30, 70
yy, xx = np.ogrid[:H, :W]
dd = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
glow = np.exp(-((dd / (mr * 3.2)) ** 2)) * 0.55
sky = sky + np.array([140, 170, 220], np.float32) * glow[..., None]
disc = np.clip((mr - dd) / 2.0, 0, 1)
maria = gaussian_filter(rng.standard_normal((H, W)), 9); maria = (maria - maria.min()) / (maria.max() - maria.min())
moon = np.array([236, 240, 250], np.float32) * (0.88 + 0.12 * maria[..., None])
sky = sky * (1 - disc[..., None]) + moon * disc[..., None]
# stars
for _ in range(220):
    sx, sy = int(rng.uniform(0, W)), int(rng.uniform(0, H * 0.6)); b = rng.uniform(120, 230)
    if cl[sy, sx] < 0.3 and dd[sy, sx] > mr * 2.5:
        sky[max(sy - 1, 0):sy + 1, max(sx - 1, 0):sx + 1] = np.maximum(sky[max(sy - 1, 0):sy + 1, max(sx - 1, 0):sx + 1], b)
Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).save(OUT + 'T_Home_NightSky.png', optimize=True)
print('ok')
