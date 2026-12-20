# make_locker_bg.py - T_Locker_RoomBg: the locker room of mockup n12 without the UI and the bunny (2026-11-24, HANDOFF 18-4)
# python3 make_locker_bg.py <n12 png> <out png>   (needs opencv, scipy, pillow)
import sys, numpy as np, cv2
from PIL import Image
from scipy.ndimage import gaussian_filter, binary_fill_holes
src = sys.argv[1] if len(sys.argv) > 1 else 'n12_locker_open.png'
out = sys.argv[2] if len(sys.argv) > 2 else 'T_Locker_RoomBg.png'
im = np.asarray(Image.open(src).convert('RGB'))
if im.shape[1] != 1672 or im.shape[0] != 941:
    im = cv2.resize(im, (1672, 941), interpolation=cv2.INTER_AREA)
H, W = im.shape[:2]
SHX, SHY = 652, 828   # contact shadow under the 3D bunny's feet (locker camera of HANDOFF 18-4)
# ---- bunny mask (GrabCut inside a box around it) ----
bgr = np.ascontiguousarray(im[..., ::-1]); gm = np.zeros((H, W), np.uint8)
cv2.grabCut(bgr, gm, (425, 160, 430, 690), np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_RECT)
fg = ((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
fg = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
fg = binary_fill_holes(fg).astype(np.uint8)          # the two rings of the wind-up key: their gold inner rims stayed behind (11/24)
mask = cv2.dilate(fg, np.ones((15, 15), np.uint8)).astype(bool)
# the wind-up key's left rims are gold like the wall light and GrabCut keeps them as background: cover the whole key
kk = np.zeros((H, W), np.uint8); cv2.ellipse(kk, (478, 500), (58, 82), 0, 0, 360, 1, -1)
mask |= kk.astype(bool)
# ---- UI (title, exit button, both panels, name plate) ----
for x0, y0, x1, y1 in [(36, 10, 280, 84), (1436, 4, 1652, 80), (22, 114, 286, 894), (1036, 114, 1654, 896), (744, 602, 894, 704)]:
    mask[y0:y1, x0:x1] = True
img = im.astype(np.float32)
known = (~mask).astype(np.float32)
final = None
for s in (140, 60, 24, 9):
    num = np.stack([gaussian_filter(img[..., c] * known, s) for c in range(3)], -1)
    den = gaussian_filter(known, s)
    est = num / np.maximum(den[..., None], 1e-6)
    if final is None:
        final = est
    else:
        w = np.clip(den / 0.45, 0, 1)[..., None]
        final = w * est + (1 - w) * final
outi = np.where(mask[..., None], final, img)
# ---- floor (y 690..): fill inside the ring from the ring's own floor and outside it from the outside floor
#      (one blur over both made grey blobs where the mockup's feet were, 11/24) ----
FY0 = 690
cx, cy, a, b = 621.3, 820.4, 287.9, 44.9
yy, xx = np.mgrid[:H, :W].astype(np.float32)
r = np.sqrt(((xx - cx) / a) ** 2 + ((yy - cy) / b) ** 2)
floor = yy >= FY0
for part, kpart in [((r < 0.92), (r < 0.86)), ((r > 1.08), (r > 1.14))]:
    tgt = mask & floor & part
    kn = ((~mask) & floor & kpart).astype(np.float32)
    est = None
    for sg in (40, 16, 6, 2.5):
        num = np.stack([gaussian_filter(img[..., c] * kn, sg) for c in range(3)], -1)
        den = gaussian_filter(kn, sg)
        e = num / np.maximum(den[..., None], 1e-6)
        if est is None:
            est = e
        else:
            ww = np.clip(den / 0.25, 0, 1)[..., None]
            est = ww * e + (1 - ww) * est
    outi = np.where(tgt[..., None], est, outi)
# ---- the floor ring where the mockup bunny hid it: redraw the orange band (+ glow, the thin dark outer line) ----
band = np.clip(1 - np.abs(r - 1.0) / 0.075, 0, 1) ** 0.7
hid = mask & floor & (np.abs(r - 1.0) < 0.3)
band_col = np.array([236, 150, 52], np.float32)
dark_ring = np.clip(1 - np.abs(r - 1.19) / 0.03, 0, 1) * 0.5
wb = (band * hid)[..., None]
outi = outi * (1 - wb) + band_col * wb
glow = gaussian_filter(band * hid, 3)[..., None]
outi = np.clip(outi + np.array([60, 30, 4], np.float32) * glow * 0.6, 0, 255)
wd = (dark_ring * hid)[..., None]
outi = outi * (1 - wd) + np.array([30, 34, 46], np.float32) * wd
# ---- soft contact shadow where the 3D bunny's feet stand ----
sh = np.exp(-(((xx - SHX) / 140) ** 2 + ((yy - SHY) / 18) ** 2) * 1.2) * 0.5
outi = outi * (1 - sh[..., None])
# light grain in the filled parts
rng = np.random.default_rng(5)
outi = np.where(mask[..., None], outi + rng.normal(0, 1.4, outi.shape), outi)
res = Image.fromarray(np.clip(outi, 0, 255).astype(np.uint8), 'RGB').resize((1920, 1080), Image.LANCZOS)
res.save(out)
np.save(out.replace('.png', '_mask.npy'), mask)
print('saved', out, res.size)
