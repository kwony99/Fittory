# textures for the new training setup screen (mockups n04 / n05, 2026-11-24, phase 4):
#  T_UI_SetupPanel9  - the big panels: 9-slice (Box, margin 0.25 = 32 px corners at rad 27.87 mockup px) with the mockup's
#                      vertical gradient (top (9,37,62) -> bottom (3,22,43)) and its outline (top (60,86,110) -> bottom (46,68,90)),
#                      corner radius 20.7 px (= 18 mockup px x 1920/1672), 1.7 px outline
#  T_UI_PanelShadow  - soft drop shadow under the panels (black, alpha <= 0.34): rounded rect 20 px inside the texture edge,
#                      blur sigma 4 px; drawn 20.4 mockup px larger than the panel on every side and 5 px lower
#                      (= the shadow measured beside the mockup panels: sides ~7 px, bottom ~13 px)
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
T = 128; K = 8
def rrect_mask(x0, y0, x1, y1, r):
    m = Image.new('L', (T * K, T * K), 0)
    ImageDraw.Draw(m).rounded_rectangle([x0 * K, y0 * K, x1 * K - 1, y1 * K - 1], radius=r * K, fill=255)
    return np.asarray(m.resize((T, T), Image.LANCZOS)).astype(np.float64) / 255.0
# panel
outer = rrect_mask(0, 0, T, T, 20.7)
ow = 1.7
inner = rrect_mask(ow, ow, T - ow, T - ow, 20.7 - ow)
yy = (np.arange(T)[:, None] + 0.5) / T * np.ones((1, T))
def grad(c0, c1):
    c0 = np.array(c0, float); c1 = np.array(c1, float)
    return c0[None, None, :] * (1 - yy[..., None]) + c1[None, None, :] * yy[..., None]
fill = grad((9, 37, 62), (3, 22, 43)); line = grad((60, 86, 110), (46, 68, 90))
rgb = fill * inner[..., None] + line * (outer - inner).clip(0, 1)[..., None]
a = outer.copy()
rgb = np.where(a[..., None] > 1e-4, rgb / np.maximum(a[..., None], 1e-4), 0)
img = np.dstack([rgb.clip(0, 255), (a * 0.97 * 255)]).round().astype(np.uint8)
Image.fromarray(img, 'RGBA').save('T_UI_SetupPanel9.png')
# shadow
sh = rrect_mask(20, 20, T - 20, T - 20, 20.7)
sh = gaussian_filter(sh, 4.0)
img = np.zeros((T, T, 4), np.uint8); img[..., 3] = (sh * 0.34 * 255).round().clip(0, 255).astype(np.uint8)
Image.fromarray(img, 'RGBA').save('T_UI_PanelShadow.png')
print('ok')
