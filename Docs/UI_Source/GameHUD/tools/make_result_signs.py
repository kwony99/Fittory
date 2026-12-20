# make_result_signs.py - success / fail signs of the challenge result (12/06 night, HANDOFF.md 38). Computer Python 3 + Pillow + numpy.
#   python3 tools/make_result_signs.py        (from Docs/UI_Source/GameHUD; writes textures/T_GH_Result_Success.png, T_GH_Result_Fail.png
#                                               and preview/result_signs.png)
# Look (the user's example picture, 12/06): dark navy plate, double stencil frame (thick outer + thin inner line, both cut by small
# gaps), stencil lettering (strokes cut by thin gaps), worn paint edges, soft glow of the paint colour, drop shadow, tilted 8 deg
# (right side up). Success = cream yellow "성공!", fail = salmon pink "실패". Font: Do Hyeon (SIL OFL 1.1, fonts/DoHyeon-Regular.ttf).
# Size: 1300 x 900 px. In the game WBP_Subtitle CountdownImage shows it at render scale 0.4 (= 520 x 360 on a 1080p screen),
# drawn at 2x and scaled down for clean edges.
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE)
FONT = os.path.join(BASE, 'fonts', 'DoHyeon-Regular.ttf')
S = 2                                   # supersampling
CW, CH = 1300, 900                      # final canvas
PW, PH = 1100, 625                      # plate (before the tilt)
TILT = 8.0                              # degrees, counter-clockwise = right side up
NAVY_IN, NAVY_OUT = (24, 38, 63), (11, 20, 37)
SIGNS = {
    'T_GH_Result_Success': {'word': '성공!', 'top': (253, 244, 186), 'bot': (238, 219, 138), 'glow': (255, 232, 140),
                            'cuts': [  # (x0, y0, x1, y1) in word pixels at font size 400 (word box 736 x 304): stencil gaps
                                (15, 96, 195, 96), (229, 44, 229, 96), (222, 128, 288, 128), (25, 246, 82, 246), (232, 246, 292, 246),
                                (440, -6, 440, 52), (498, 92, 586, 92), (396, 129, 458, 129), (560, 124, 560, 172),
                                (326, 246, 386, 246), (530, 246, 594, 246), (640, 112, 706, 112)]},
    'T_GH_Result_Fail': {'word': '실패', 'top': (252, 190, 172), 'bot': (235, 146, 128), 'glow': (255, 150, 130),
                         'cuts': [(12, 86, 200, 86), (226, 80, 288, 80), (140, 158, 140, 206), (190, 254, 190, 308),
                                  (338, 150, 458, 150), (398, -6, 398, 46), (398, 254, 398, 306),
                                  (480, 62, 540, 62), (544, 228, 602, 228), (531, 94, 531, 152)]},
}
FONT_SIZE = 470                         # cuts above are written for size 400 and scaled
GAP = 10                                # stencil gap width (final px)
rng = np.random.default_rng(1206)


def rrect_mask(w, h, box, r):
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=r, fill=255)
    return m


def noise(w, h, blur):
    n = Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(n, np.float32)
    return (a - a.min()) / max(1e-6, a.max() - a.min())


def wear(mask, strength=1.0):
    # rough, chipped paint edges: drop pixels in a thin edge band where a blotchy noise is low, plus a few chips
    m = np.asarray(mask, np.float32) / 255.0
    w, h = mask.size
    inner = np.asarray(mask.filter(ImageFilter.MinFilter(2 * (2 * S) + 1)), np.float32) / 255.0
    band = np.clip(m - inner, 0, 1)
    n1 = noise(w, h, 2.2 * S)
    n2 = noise(w, h, 7 * S)
    rough = (n1 * 0.6 + n2 * 0.4)
    m = m * (1 - band * (rough < 0.30 * strength))
    chips = (noise(w, h, 4 * S) > 0.90) & (inner > 0.5) & (np.asarray(mask.filter(ImageFilter.MinFilter(2 * (7 * S) + 1)), np.float32) < 0.5)
    m = m * (1 - chips * 0.85)
    return Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(0.6 * S))


def gradient(w, h, top, bot):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    c = np.asarray(top, np.float32) * (1 - t) + np.asarray(bot, np.float32) * t
    return np.repeat(c, w, axis=1)


def frame_ring(w, h, inset, thick, radius, gaps, gap_w):
    # ring = rounded rect outline; gaps = list of ('top'|'bottom'|'left'|'right', fraction)
    outer = rrect_mask(w, h, (inset, inset, w - 1 - inset, h - 1 - inset), radius)
    inner = rrect_mask(w, h, (inset + thick, inset + thick, w - 1 - inset - thick, h - 1 - inset - thick), max(1, radius - thick))
    ring = ImageChops.subtract(outer, inner)
    d = ImageDraw.Draw(ring)
    for side, f in gaps:
        if side in ('top', 'bottom'):
            x = int(w * f); y0 = inset - 2 if side == 'top' else h - inset - thick - 2
            d.rectangle((x - gap_w // 2, y0, x + gap_w // 2, y0 + thick + 4), fill=0)
        else:
            y = int(h * f); x0 = inset - 2 if side == 'left' else w - inset - thick - 2
            d.rectangle((x0, y - gap_w // 2, x0 + thick + 4, y + gap_w // 2), fill=0)
    return ring


def word_mask(word, cuts):
    f = ImageFont.truetype(FONT, FONT_SIZE * S)
    l, t, r, b = f.getbbox(word)
    m = Image.new('L', (r - l + 40 * S, b - t + 40 * S), 0)
    ImageDraw.Draw(m).text((20 * S - l, 20 * S - t), word, font=f, fill=255)
    d = ImageDraw.Draw(m)
    k = FONT_SIZE / 400.0
    for x0, y0, x1, y1 in cuts:          # stencil gaps, a hair slanted like hand-cut stencils
        dy = 2 if y0 == y1 else 0
        d.line([((x0 * k + 20) * S, (y0 * k + 20 - dy) * S), ((x1 * k + 20) * S, (y1 * k + 20 + dy) * S)], fill=0, width=GAP * S)
    return m


def sign(spec):
    w, h = PW * S, PH * S
    plate = rrect_mask(w, h, (0, 0, w - 1, h - 1), 50 * S)
    # navy plate: radial vignette + paint grain + faint light scratches
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rad = np.clip(np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)) / 1.25, 0, 1) ** 1.6
    navy = np.asarray(NAVY_IN, np.float32) * (1 - rad[..., None]) + np.asarray(NAVY_OUT, np.float32) * rad[..., None]
    navy += ((noise(w, h, 1.2 * S) - 0.5) * 10)[..., None]
    navy += (np.linspace(6, -4, h, dtype=np.float32))[:, None, None]
    scr = Image.new('L', (w, h), 0); ds = ImageDraw.Draw(scr)
    for _ in range(26):
        x, y = rng.uniform(0, w), rng.uniform(0, h); a = rng.uniform(-0.5, 0.5); ln = rng.uniform(40, 160) * S
        ds.line([(x, y), (x + np.cos(a) * ln, y + np.sin(a) * ln)], fill=int(rng.uniform(30, 70)), width=max(1, S))
    navy += (np.asarray(scr.filter(ImageFilter.GaussianBlur(0.7 * S)), np.float32) / 255.0 * 40)[..., None]
    # frame: thick outer ring + thin inner ring, both with stencil gaps
    outer = frame_ring(w, h, 15 * S, 25 * S, 40 * S,
                       [('top', .24), ('top', .50), ('top', .76), ('bottom', .27), ('bottom', .53), ('bottom', .79),
                        ('left', .50), ('right', .47)], 13 * S)
    inner = frame_ring(w, h, 54 * S, 11 * S, 24 * S,
                       [('top', .37), ('top', .63), ('bottom', .40), ('bottom', .66), ('left', .30), ('left', .70),
                        ('right', .32), ('right', .70)], 11 * S)
    paint = ImageChops.lighter(outer, inner)
    # lettering, centred (a touch high, like the example)
    wm = word_mask(spec['word'], spec['cuts'])
    tx = (w - wm.size[0]) // 2; ty = (h - wm.size[1]) // 2 - 6 * S
    text = Image.new('L', (w, h), 0); text.paste(wm, (tx, ty))
    paint = ImageChops.lighter(paint, text)
    paint = wear(paint)
    paint = ImageChops.multiply(paint, plate)
    col = gradient(w, h, spec['top'], spec['bot'])
    col *= (1 - (noise(w, h, 1.5 * S) - 0.5) * 0.08)[..., None]         # slight uneven paint
    a = np.asarray(paint, np.float32)[..., None] / 255.0
    rgb = navy * (1 - a) + col * a
    rgba = np.dstack([np.clip(rgb, 0, 255), np.asarray(plate, np.float32)]).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA'), plate


def build(name, spec):
    body, plate = sign(spec)
    cw, ch = CW * S, CH * S
    layer = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    ox, oy = (cw - body.size[0]) // 2, (ch - body.size[1]) // 2
    layer.paste(body, (ox, oy), body)
    pm = Image.new('L', (cw, ch), 0); pm.paste(plate, (ox, oy))
    layer = layer.rotate(TILT, resample=Image.BICUBIC, center=(cw / 2, ch / 2))
    pm = pm.rotate(TILT, resample=Image.BICUBIC, center=(cw / 2, ch / 2))
    # glow (paint colour, soft and wide) + drop shadow (down-right), under the plate
    glow_a = np.asarray(pm.filter(ImageFilter.GaussianBlur(26 * S)), np.float32) / 255.0 * 0.42
    shadow = Image.new('L', (cw, ch), 0); shadow.paste(pm, (6 * S, 16 * S))
    sh_a = np.asarray(shadow.filter(ImageFilter.GaussianBlur(14 * S)), np.float32) / 255.0 * 0.62
    base = np.zeros((ch, cw, 4), np.float32)
    g = np.asarray(spec['glow'], np.float32)
    # composite: glow, then shadow over it (premultiplied by hand)
    out_a = glow_a + sh_a * (1 - glow_a)
    out_rgb = (g[None, None] * glow_a[..., None] + 0 * sh_a[..., None] * (1 - glow_a[..., None])) / np.maximum(out_a[..., None], 1e-4)
    base[..., :3] = out_rgb; base[..., 3] = out_a * 255
    under = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), 'RGBA')
    img = Image.alpha_composite(under, layer)
    img = img.resize((CW, CH), Image.LANCZOS)
    return img


if __name__ == '__main__':
    os.makedirs(os.path.join(BASE, 'textures'), exist_ok=True)
    os.makedirs(os.path.join(BASE, 'preview'), exist_ok=True)
    made = {}
    for name, spec in SIGNS.items():
        img = build(name, spec)
        img.save(os.path.join(BASE, 'textures', name + '.png'))
        made[name] = img
        print(name, img.size)
    # preview: both signs at the in-game size (render scale 0.4) on a dark warm backdrop
    bg = Image.new('RGBA', (1100, 420), (58, 40, 26, 255))
    for i, (name, img) in enumerate(made.items()):
        sm = img.resize((int(CW * 0.4), int(CH * 0.4)), Image.LANCZOS)
        bg.alpha_composite(sm, (20 + i * 540, 30))
    bg.convert('RGB').save(os.path.join(BASE, 'preview', 'result_signs.png'))
