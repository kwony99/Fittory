# card_compose.py - make the hip-circle card PNGs (Tile 1254x1254, Tile_Long 1201x1310) from the studio render.
# 1) background palette matched to the UI team cards (smooth gain field on wall/floor only, figure untouched)
# 2) crop/scale like the UI team cards  3) orange ring arrow around the hips, back half hidden behind the body
# 4) rounded card frame with a thin dark border, transparent outside
import sys, json, math, os
import os as _os
WORK = _os.environ.get('CARD_WORK', _os.path.join(_os.getcwd(), 'work')).replace('\\', '/')
_os.makedirs(WORK, exist_ok=True)
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
A = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
def tp(k, d): return A.get(k, d)
R = tp('render', WORK + '/final')
src = np.array(Image.open(R + '_beauty.png').convert('RGB')).astype(np.float32)
fmask_img = Image.open(R + '_mask.png').getchannel('A')
fm = np.array(fmask_img).astype(np.float32) / 255.0
proj = json.load(open(R + '_proj.json')); ppm = proj['px_per_m']
Hh, Ww = fm.shape
# ---- 1 background palette
if tp('bg_fix', True):
    jy = proj['junction'][1]
    yy = np.arange(Hh)[:, None] * np.ones((1, Ww))
    bg = np.clip(1.0 - ndi.maximum_filter(fm, size=7), 0, 1)
    sig = tp('bg_sigma', 90)
    out = src.copy()
    T_wall = np.array(tp('wall_t', [212, 222, 231]), np.float32)
    T_far = np.array(tp('floor_far_t', [195, 200, 208]), np.float32); T_near = np.array(tp('floor_near_t', [203, 208, 216]), np.float32)
    gain = np.ones_like(src)
    for region in ('wall', 'floor'):
        reg = (yy < jy - 2) if region == 'wall' else (yy > jy + 2)
        w = bg * reg
        den = ndi.gaussian_filter(w, sig) + 1e-6
        sm = np.stack([ndi.gaussian_filter(src[..., c] * w, sig) / den for c in range(3)], -1)
        if region == 'wall':
            T = T_wall[None, None, :] * np.ones_like(sm)
        else:
            t = np.clip((yy - jy) / max(1.0, Hh - jy), 0, 1)[..., None]
            T = T_far * (1 - t) + T_near * t
        g = T / np.maximum(sm, 1.0)
        gain = np.where(reg[..., None], g, gain)
    # the junction band itself: blend the two gains
    band = np.clip(1 - np.abs(yy - jy) / 3.0, 0, 1)[..., None]
    gain = gain * (1 - band) + 1.0 * band * gain.mean()
    k = (1.0 - fm)[..., None]          # apply on the true background coverage (no halo at the figure edge)
    out = src * (1 + (gain - 1) * k)
    src = np.clip(out, 0, 255)
beauty = Image.fromarray(src.astype(np.uint8), 'RGB')
ys, xs = np.where(fm > 0.16)
fx0, fx1, fy0, fy1 = xs.min(), xs.max(), ys.min(), ys.max()
fcx = (fx0 + fx1) / 2.0 + tp('center_dx', 0.0); fh = fy1 - fy0

def disk(r): 
    y, x = np.ogrid[-r:r + 1, -r:r + 1]; return (x * x + y * y) <= r * r

def make(kind, W, H, inner, radius, frac, top, ss=4):
    ix0, iy0, ix1, iy1 = inner; iw, ih = ix1 - ix0, iy1 - iy0
    ch = fh / frac; cw = ch * iw / ih
    cx0 = fcx - cw / 2.0; cy0 = fy0 - top * ch
    s = iw / cw
    box = (cx0, cy0, cx0 + cw, cy0 + ch)
    img = np.array(beauty.resize((iw, ih), Image.LANCZOS, box=box)).astype(np.float32)
    msk = np.array(fmask_img.resize((iw, ih), Image.LANCZOS, box=box)).astype(np.float32) / 255.0
    def P(px, py): return ((px - cx0) * s, (py - cy0) * s)
    # ---- ring geometry (inner-image px)
    pel = proj['pelvis']
    cxr, cyr = P(pel[0] + tp('ring_dx_m', 0.0) * ppm, pel[1] - tp('ring_up_m', 0.07) * ppm)
    a = tp('ring_a_m', 0.34) * ppm * s; b = a * tp('ring_ratio', 0.30)
    th = math.radians(tp('ring_tilt', 7.0))
    rc = tp('core_r', 12.0); ow = tp('outline', 5.5)
    def pt(phi):
        x, y = a * math.cos(phi), -b * math.sin(phi)
        return (cxr + x * math.cos(th) + y * math.sin(th), cyr - x * math.sin(th) + y * math.cos(th))
    p0, p1 = math.radians(tp('phi0', 20.0)), math.radians(tp('phi1', 322.0))
    N = 2000
    phis = [p0 + (p1 - p0) * i / N for i in range(N + 1)]
    pts = [pt(f) for f in phis]
    S = ss; Wb, Hb = iw * S, ih * S
    def stroke(sel):
        L = Image.new('L', (Wb, Hb), 0); d = ImageDraw.Draw(L); r = rc * S
        for (x, y), f in zip(pts, phis):
            if sel(f): d.ellipse((x * S - r, y * S - r, x * S + r, y * S + r), fill=255)
        return L
    # arrowhead at the end of the front arc
    ex, ey = pts[-1]; tx, ty = ex - pts[-8][0], ey - pts[-8][1]; tl = math.hypot(tx, ty); tx, ty = tx / tl, ty / tl
    nx, ny = -ty, tx
    hl, hw = rc * tp('head_len', 3.3), rc * tp('head_w', 2.6)
    back_off = rc * 0.6
    bx, by = ex - tx * back_off, ey - ty * back_off
    tip = (bx + tx * hl, by + ty * hl); bl = (bx + nx * hw, by + ny * hw); br = (bx - nx * hw, by - ny * hw)
    is_back = lambda f: math.sin(f) > 0
    core_b = np.array(stroke(is_back)) > 127
    Lf = stroke(lambda f: not is_back(f)); ImageDraw.Draw(Lf).polygon([(x * S, y * S) for x, y in (tip, bl, br)], fill=255)
    core_f = np.array(Lf) > 127
    # round the arrowhead corners slightly: open by a small disk
    core_f = ndi.binary_closing(core_f, structure=disk(int(1.5 * S)))
    def dil(m, r): return ndi.distance_transform_edt(~m) <= r
    out_b = dil(core_b, ow * S); out_f = dil(core_f, ow * S)
    def down(m): return np.array(Image.fromarray((m * 255).astype(np.uint8)).resize((iw, ih), Image.LANCZOS)).astype(np.float32) / 255
    cb, cf, ob, of_ = down(core_b), down(core_f), down(out_b), down(out_f)
    glow_b = ndi.gaussian_filter(ob, tp('glow', 6)) * tp('glow_a', 0.5); glow_f = ndi.gaussian_filter(of_, tp('glow', 6)) * tp('glow_a', 0.5)
    vis = 1.0 - msk                                   # back parts only where the figure is not
    glow = np.maximum(glow_b * vis, glow_f); outl = np.maximum(ob * vis, of_); core = np.maximum(cb * vis, cf)
    # vertical gradient for the orange (UI team arrows: yellow-orange top -> red-orange bottom)
    yy_, xx_ = np.nonzero(np.maximum(cb, cf) > 0.05); gy0, gy1 = yy_.min(), yy_.max()
    t = np.clip((np.arange(ih)[:, None] - gy0) / max(1, gy1 - gy0), 0, 1)[..., None]
    c_top = np.array(tp('c_top', [253, 166, 20]), np.float32); c_bot = np.array(tp('c_bot', [250, 98, 2]), np.float32)
    grad = c_top * (1 - t) + c_bot * t
    white = np.array([253, 253, 250], np.float32)
    rgb = img
    rgb = rgb * (1 - glow[..., None]) + white * glow[..., None]
    rgb = rgb * (1 - outl[..., None]) + white * outl[..., None]
    rgb = rgb * (1 - core[..., None]) + grad * core[..., None]
    inner_img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')
    # ---- card frame
    card = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    big = Image.new('L', (W * S, H * S), 0)
    ImageDraw.Draw(big).rounded_rectangle((ix0 * S, iy0 * S, ix1 * S - 1, iy1 * S - 1), radius=radius * S, fill=255)
    amask = big.resize((W, H), Image.LANCZOS)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); lay.paste(inner_img.convert('RGBA'), (ix0, iy0)); lay.putalpha(amask)
    card.alpha_composite(lay)
    ln = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); dl = ImageDraw.Draw(ln)
    bw = tp('border_w', 2.6)
    dl.rounded_rectangle((ix0 * S, iy0 * S, ix1 * S - 1, iy1 * S - 1), radius=radius * S, outline=tuple(tp('border_rgb', [52, 54, 56])) + (255,), width=int(bw * S))
    o = int(bw * S)
    dl.rounded_rectangle((ix0 * S + o, iy0 * S + o, ix1 * S - 1 - o, iy1 * S - 1 - o), radius=(radius - bw) * S, outline=(232, 236, 241, 190), width=int(1.2 * S))
    card.alpha_composite(ln.resize((W, H), Image.LANCZOS))
    od = tp('outdir', WORK + '/out'); os.makedirs(od, exist_ok=True)
    out = od + '/T_UI_Warmup_Hip_Circle_%s.png' % kind
    card.save(out)
    print('CARD', kind, 'crop', [round(v, 1) for v in box], 'scale', round(s, 4), 'ring c', (round(cxr, 1), round(cyr, 1)), 'a', round(a, 1), 'b', round(b, 1))
make('Tile', 1254, 1254, (113, 126, 1140, 1132), 80, tp('frac_tile', 0.78), tp('top_tile', 0.12))
make('Tile_Long', 1201, 1310, (48, 53, 1155, 1257), 100, tp('frac_long', 0.73), tp('top_long', 0.155))
