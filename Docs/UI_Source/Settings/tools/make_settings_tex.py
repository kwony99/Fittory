# make_settings_tex.py - settings screen textures from the designer's mockup (2026-11-27, HANDOFF 20)
#   python3 make_settings_tex.py <mockup png> <out dir>
# Layout space 1672 x 941 (uispec.py); textures are scaled by 1920 / 1672 (one texel = one screen pixel at 1920 x 1080).
#   T_UI_Set_Bg        the mockup's own blurred factory background (1920 x 1080): the header, the two section titles and the
#                      three row boxes are masked and filled from the pixels around them (normalised Gaussian, sigma 22) -
#                      the picture is already blurred, so the fill blends in; the rows are drawn over it again by UMG
#   T_UI_Set_Back      white "<" of the header, T_UI_Set_Speaker (orange speaker), T_UI_Set_Chat (white speech bubble):
#                      taken off the filled background with the smallest alpha that explains the mockup colour
#   T_UI_Set_Knob      slider knob (white disc, thin orange ring, soft shadow), drawn
#   T_UI_Set_Fill      slider fill (orange pill, vertical gradient 255,193,48 -> 255,175,16), drawn, Box 9-slice margin 0.45 x
#   T_UI_Set_ToggleOn / T_UI_Set_ToggleOff   the switch (orange + knob right / blue grey + knob left), drawn
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from make_clear_tex import unblend, scaled
S = 1920.0 / 1672.0
SS = 4   # supersampling for the drawn pictures
MASKS = [(36, 30, 206, 86),                                   # header: < | 설정
         (392, 198, 590, 254), (392, 562, 556, 620),          # section icons + titles
         (362, 280, 1311, 392), (362, 399, 1311, 508), (362, 634, 1311, 742)]   # row boxes (with their outlines)
def gauss_fill(img, mask, sigma=22.0):
    # normalised convolution: blur(img * w) / blur(w), w = 1 outside the mask (scipy gaussian_filter on floats)
    from scipy.ndimage import gaussian_filter
    w = (~mask).astype(np.float32)
    num = np.dstack([gaussian_filter(img[..., c] * w, sigma) for c in range(3)])
    den = gaussian_filter(w, sigma)
    fill = num / np.maximum(den[..., None], 1e-4)
    out = img.copy()
    out[mask] = fill[mask]
    return out
def draw_knob(d_px):
    # texture side = disc diameter + shadow margin, in screen px x SS
    side = int(round((d_px + 12) * SS)); im = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    r = d_px * SS / 2.0; cx = cy = side / 2.0
    sh = Image.new('L', (side, side), 0); ImageDraw.Draw(sh).ellipse([cx - r, cy - r + 2.5 * SS, cx + r, cy + r + 2.5 * SS], fill=95)
    sh = sh.filter(ImageFilter.GaussianBlur(2.6 * SS))
    im.paste((0, 0, 0, 255), (0, 0), sh)
    # orange rim (the mockup knob has a thin orange ring) then the disc with a vertical gradient 255 -> 226
    rim = Image.new('L', (side, side), 0); ImageDraw.Draw(rim).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    im.paste((243, 156, 28, 255), (0, 0), rim)
    disc = Image.new('RGBA', (side, side), (0, 0, 0, 0)); g = np.zeros((side, side, 4), np.float32)
    yy = np.linspace(0, 1, side)[:, None].repeat(side, 1)
    v = 255 - 29 * np.clip((yy * side - (cy - r)) / (2 * r), 0, 1)
    g[..., 0] = v; g[..., 1] = v; g[..., 2] = v; g[..., 3] = 255
    m = Image.new('L', (side, side), 0); ImageDraw.Draw(m).ellipse([cx - r + 2.0 * SS, cy - r + 2.0 * SS, cx + r - 2.0 * SS, cy + r - 2.0 * SS], fill=255)
    im.paste(Image.fromarray(g.astype(np.uint8), 'RGBA'), (0, 0), m)
    return im.resize((side // SS, side // SS), Image.LANCZOS)
def grad_pill(w, h, top, bot, rad=None, highlight=False):
    W, H = int(round(w * SS)), int(round(h * SS)); rad = (h / 2.0 if rad is None else rad) * SS
    g = np.zeros((H, W, 4), np.float32)
    t = np.linspace(0, 1, H)[:, None]
    for c in range(3):
        g[..., c] = top[c] + (bot[c] - top[c]) * t
    g[..., 3] = 255
    if highlight:
        # soft light streak along the top (the mockup switch has a lighter top edge)
        hl = np.clip(1.0 - np.abs(np.linspace(0, 1, H) - 0.12) / 0.12, 0, 1)[:, None] * 0.35
        g[..., :3] = g[..., :3] + (255 - g[..., :3]) * hl[..., None]
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, W - 1, H - 1], radius=rad, fill=255)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); im.paste(Image.fromarray(g.clip(0, 255).astype(np.uint8), 'RGBA'), (0, 0), m)
    return im
def toggle(on):
    # 102 x 50 mockup px -> screen px x SS, knob 44 mockup px
    w, h = 102 * S, 50 * S
    base = grad_pill(w, h, (255, 196, 58), (252, 172, 22), highlight=True) if on else grad_pill(w, h, (88, 118, 150), (70, 98, 128))
    W, H = base.size; pad = int(6 * SS)
    im = Image.new('RGBA', (W + 2 * pad, H + 2 * pad), (0, 0, 0, 0)); im.paste(base, (pad, pad), base)
    kd = 42 * S * SS; ky = pad + H / 2.0; kx = pad + (W - H / 2.0 if on else H / 2.0)
    sh = Image.new('L', im.size, 0); ImageDraw.Draw(sh).ellipse([kx - kd / 2, ky - kd / 2 + 2 * SS, kx + kd / 2, ky + kd / 2 + 2 * SS], fill=110)
    sh = sh.filter(ImageFilter.GaussianBlur(2.2 * SS))
    shadow = Image.new('RGBA', im.size, (0, 0, 0, 255)); shadow.putalpha(sh)
    im = Image.alpha_composite(im, shadow)
    disc = np.zeros((im.size[1], im.size[0], 4), np.float32)
    t = np.clip((np.arange(im.size[1])[:, None] - (ky - kd / 2)) / kd, 0, 1).repeat(im.size[0], 1)
    v = 250 - 22 * t
    disc[..., 0] = v; disc[..., 1] = v; disc[..., 2] = v; disc[..., 3] = 255
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).ellipse([kx - kd / 2, ky - kd / 2, kx + kd / 2, ky + kd / 2], fill=255)
    im.paste(Image.fromarray(disc.astype(np.uint8), 'RGBA'), (0, 0), m)
    return im.resize((im.size[0] // SS, im.size[1] // SS), Image.LANCZOS), pad // SS
def main(src, out):
    os.makedirs(out, exist_ok=True)
    img = np.asarray(Image.open(src).convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(np.float32)
    mask = np.zeros(img.shape[:2], bool)
    for x0, y0, x1, y1 in MASKS:
        mask[y0:y1, x0:x1] = True
    bg = gauss_fill(img, mask)
    # soften the seam: a light blur only near the filled areas
    soft = np.asarray(Image.fromarray(bg.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
    near = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))) > 0
    bg[near] = soft[near]
    Image.fromarray(bg.clip(0, 255).astype(np.uint8)).resize((1920, 1080), Image.LANCZOS).save(out + 'T_UI_Set_Bg.png')
    meta = {'T_UI_Set_Bg': dict(size_px=[1920, 1080], note='mockup background, UI areas filled (normalised Gaussian 22 px)')}
    def cut(name, box, floor=0.06, white=False):
        x0, y0, x1, y1 = box
        t = unblend(img[y0:y1, x0:x1], bg[y0:y1, x0:x1], floor)
        if white:
            a = np.asarray(t).astype(np.float32); a[..., :3] = 255; t = Image.fromarray(a.astype(np.uint8), 'RGBA')
        bb = t.getbbox(); t = t.crop(bb); b = [x0 + bb[0], y0 + bb[1], x0 + bb[2], y0 + bb[3]]
        t = scaled(t); t.save(out + name + '.png')
        meta[name] = dict(box=b, offset=b[:2], size_px=list(t.size))
    # header "<": drawn (the header area is masked, so cutting it off the fill leaves a faint box): mockup ink (49, 42) - (69, 74),
    # stroke 5.2 px, round ends
    w, h = 20 * S, 32 * S; st = 5.2 * S; pad = st
    W, H = int(round((w + 2 * pad) * SS)), int(round((h + 2 * pad) * SS))
    m = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(m)
    pts = [((pad + w - st / 2) * SS, (pad + st / 2) * SS), ((pad + st / 2) * SS, (pad + h / 2) * SS), ((pad + w - st / 2) * SS, (pad + h - st / 2) * SS)]
    dr.line(pts, fill=255, width=int(st * SS), joint='curve')
    for p in (pts[0], pts[2], pts[1]):
        dr.ellipse([p[0] - st * SS / 2, p[1] - st * SS / 2, p[0] + st * SS / 2, p[1] + st * SS / 2], fill=255)
    bk = Image.new('RGBA', (W, H), (243, 245, 247, 0)); bk.putalpha(m)
    bk = bk.resize((W // SS, H // SS), Image.LANCZOS); bk.save(out + 'T_UI_Set_Back.png')
    meta['T_UI_Set_Back'] = dict(box=[49 - pad / S, 42 - pad / S, 69 + pad / S, 74 + pad / S], size_px=list(bk.size), note='drawn chevron, stroke 5.2 mockup px')
    cut('T_UI_Set_Speaker', (394, 200, 458, 253), 0.06)
    cut('T_UI_Set_Chat', (394, 565, 457, 618), 0.06)
    k = draw_knob(42 * S); k.save(out + 'T_UI_Set_Knob.png'); meta['T_UI_Set_Knob'] = dict(size_px=list(k.size), disc=42 * S, note='disc 42 mockup px + 6 px shadow margin each side')
    f = grad_pill(64, 24, (255, 193, 48), (255, 175, 16), rad=12); f = f.resize((64, 24), Image.LANCZOS)
    f.save(out + 'T_UI_Set_Fill.png'); meta['T_UI_Set_Fill'] = dict(size_px=[64, 24], note='Box 9-slice, margin 0.45 left / right, 0 top / bottom')
    for on in (True, False):
        im, pad = toggle(on); nm = 'T_UI_Set_Toggle' + ('On' if on else 'Off')
        im.save(out + nm + '.png'); meta[nm] = dict(size_px=list(im.size), pad=pad, note='102 x 50 mockup px switch + 6 px margin each side')
    json.dump(meta, open(out + '_meta_settings.json', 'w'), indent=1)
    print(json.dumps(meta))
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2].rstrip('/') + '/')
