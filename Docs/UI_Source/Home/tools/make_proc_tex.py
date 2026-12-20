# procedural UI textures: T_UI_Orange9 (9-slice orange gradient button, corner = 1/4 of the texture)
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
OUT = 'x/out/'
def rounded_mask(S, r, ss=4, inset=0.0):
    m = Image.new('L', (S * ss, S * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([inset * ss, inset * ss, (S - inset) * ss - 1, (S - inset) * ss - 1], radius=r * ss, fill=255)
    return np.asarray(m.resize((S, S), Image.LANCZOS)).astype(np.float32) / 255
S, R = 128, 32
outer = rounded_mask(S, R)
inner = rounded_mask(S, R - 1.6, inset=1.6)
y = np.linspace(0, 1, S)[:, None]
top = np.array([255, 178, 66], np.float32); bot = np.array([250, 146, 20], np.float32)
body = top * (1 - y[..., None]) + bot * y[..., None]
body = np.broadcast_to(body, (S, S, 3)).copy()
# soft top highlight inside the edge
hl = np.clip(inner - rounded_mask(S, R - 3.0, inset=3.0), 0, 1) * np.clip(1.2 - y * 2.2, 0, 1)
body = body * (1 - 0.45 * hl[..., None]) + np.array([255, 214, 140], np.float32) * 0.45 * hl[..., None]
rim = np.clip(outer - inner, 0, 1)
col = body * (1 - rim[..., None]) + np.array([92, 52, 8], np.float32) * rim[..., None]
alpha = np.clip(outer - rim * 0.25, 0, 1)
Image.fromarray(np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8), 'RGBA').save(OUT + 'T_UI_Orange9.png')
print('ok')
