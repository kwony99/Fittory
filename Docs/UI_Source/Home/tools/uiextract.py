# uiextract.py - cut UI graphics out of the mockups with a transparent background.
# modes: 'flood' (bg = border-connected pixels close to a fitted background; soft edge; enclosed areas stay opaque)
#        'rect'  (keep the crop, optional rounded-corner alpha)
#        'hue'   (foreground = pixels whose colour is far from every bg sample AND matches a hue range)
import numpy as np, json, sys, os
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
SCALE = 1920 / 1672
def fit_bg(a, ring=2):
    h, w, _ = a.shape
    yy, xx = np.mgrid[:h, :w]
    m = np.zeros((h, w), bool); m[:ring] = m[-ring:] = True; m[:, :ring] = m[:, -ring:] = True
    X = np.stack([np.ones(m.sum()), xx[m] / w, yy[m] / h], 1)
    bg = np.zeros_like(a)
    for c in range(3):
        v = a[..., c][m]
        keep = np.ones(len(v), bool)
        for _ in range(3):
            coef, *_ = np.linalg.lstsq(X[keep], v[keep], rcond=None)
            r = np.abs(X @ coef - v); thr = max(np.percentile(r[keep], 70) * 2.5, 4)
            keep = r < thr
        bg[..., c] = coef[0] + coef[1] * xx / w + coef[2] * yy / h
    return bg
def extract(src, box, mode='flood', lo=16, hi=55, extra_bg=(), extra_tol=22, rr=0, pad=2, hole_fill=True, scale=SCALE, hue=None, keep_largest=False, bgcol=None, extra_rows=None, mono_color=(255, 255, 255), gamma=1.0, bgpred=None, min_comp=0):
    im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
    x0, y0, x1, y1 = box
    a = im[y0:y1, x0:x1].copy()
    h, w, _ = a.shape
    if mode == 'mono':
        bg = fit_bg(a) if bgcol is None else np.broadcast_to(np.array(bgcol, np.float32), a.shape).copy()
        d = np.sqrt(((a - bg) ** 2).sum(-1))
        al = np.clip((d - lo) / (hi - lo), 0, 1) ** gamma
        fg = np.broadcast_to(np.array(mono_color, np.float32), a.shape).copy()
    elif mode == 'rect':
        al = np.ones((h, w), np.float32)
        if rr > 0:
            mk = Image.new('L', (w * 4, h * 4), 0)
            ImageDraw.Draw(mk).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=rr * 4, fill=255)
            al = np.asarray(mk.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
        fg = a
    else:
        bg = fit_bg(a) if bgcol is None else np.broadcast_to(np.array(bgcol, np.float32), a.shape).copy()
        d = np.sqrt(((a - bg) ** 2).sum(-1))
        isbg = d < lo
        for col in extra_bg:
            eb = np.sqrt(((a - np.array(col, np.float32)) ** 2).sum(-1)) < extra_tol
            if extra_rows is not None:
                rm = np.zeros(h, bool)
                for r0, r1 in extra_rows:
                    rm[max(r0 - y0, 0):max(r1 - y0, 0)] = True
                eb &= rm[:, None]
            isbg |= eb
            d = np.where(eb, 0, d)
        if bgpred == 'navy':
            mx = a.max(-1)
            navy = (mx < 80) & (a[..., 2] >= a[..., 0] + 4)
            line = (np.abs(a[..., 0] - a[..., 1] + 18) < 30) & (a[..., 2] > a[..., 0] + 25) & (mx < 190) & (a[..., 0] < 150)
            rows = np.arange(h)[:, None] + y0
            line &= (rows >= 362) & (rows <= 370)
            yel = (a[..., 0] > 150) & (a[..., 1] > 110) & (a[..., 2] < 90) & (np.arange(h)[:, None] + y0 > 470)
            isbg |= navy | line | yel
            d = np.where(navy | line | yel, np.minimum(d, lo * 0.5), d)
        if bgpred == 'notgold':
            hsv = np.asarray(Image.fromarray(a.astype(np.uint8)).convert('HSV')).astype(np.float32)
            hh = hsv[..., 0] * 360 / 255; ss = hsv[..., 1] / 255; vv = hsv[..., 2] / 255
            gold = (hh >= 12) & (hh <= 55) & (ss >= 0.28) & (vv > 0.18)
            isbg |= ~gold
            d = np.where(~gold, np.minimum(d, lo * 0.5), d)
        if hue is not None:
            hsv = np.asarray(Image.fromarray(a.astype(np.uint8)).convert('HSV')).astype(np.float32)
            hh = hsv[..., 0] * 360 / 255; ss = hsv[..., 1] / 255
            hm = ((hh >= hue[0]) & (hh <= hue[1]) & (ss >= hue[2])) if hue[0] <= hue[1] else (((hh >= hue[0]) | (hh <= hue[1])) & (ss >= hue[2]))
            isbg |= ~hm & (d < hi * 1.5)
        lab, n = ndi.label(isbg)
        border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        outside = np.isin(lab, list(border))
        al = np.clip((d - lo) / (hi - lo), 0, 1)
        if hole_fill:
            al[~outside] = np.maximum(al[~outside], 1.0)
        al[outside] = 0
        # soft edge: pixels of the outside region next to the shape keep partial alpha
        edge = outside & ndi.binary_dilation(~outside, iterations=1)
        al[edge] = np.clip((d[edge] - lo * 0.5) / (hi - lo * 0.5), 0, 1) * 0.9
        if min_comp:
            lab3, n3 = ndi.label(ndi.binary_dilation(al > 0.3, iterations=1))
            if n3 > 1:
                sizes = ndi.sum(np.ones_like(al), lab3, range(1, n3 + 1))
                small = np.isin(lab3, [i + 1 for i, sz in enumerate(sizes) if sz < min_comp])
                al[small] = 0
        if keep_largest:
            lab2, n2 = ndi.label(al > 0.5)
            if n2 > 1:
                sizes = ndi.sum(np.ones_like(al), lab2, range(1, n2 + 1)); big = np.argmax(sizes) + 1
                keepm = ndi.binary_dilation(lab2 == big, iterations=2)
                al[~keepm] = 0
        fg = np.where(al[..., None] > 0.02, bg + (a - bg) / np.maximum(al[..., None], 0.35), a)
        fg = np.clip(fg, 0, 255)
    ys, xs = np.where(al > 0.02)
    if len(ys) and mode != 'rect':
        ya, yb, xa, xb = max(ys.min() - pad, 0), min(ys.max() + pad + 1, h), max(xs.min() - pad, 0), min(xs.max() + pad + 1, w)
        fg, al = fg[ya:yb, xa:xb], al[ya:yb, xa:xb]
        off = (x0 + xa, y0 + ya)
    else:
        off = (x0, y0)
    rgba = np.dstack([fg, al * 255]).astype(np.uint8)
    img = Image.fromarray(rgba, 'RGBA')
    if scale != 1:
        # premultiplied resize to avoid dark fringes
        pm = np.asarray(img).astype(np.float32); pm[..., :3] *= pm[..., 3:4] / 255
        big = Image.fromarray(np.clip(pm, 0, 255).astype(np.uint8), 'RGBA').resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)
        b = np.asarray(big).astype(np.float32); A = np.maximum(b[..., 3:4], 1e-3)
        b[..., :3] = np.where(A > 0.5, b[..., :3] * 255 / A, 0)
        img = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8), 'RGBA')
    return img, off, (x1 - x0, y1 - y0)
def checker(img, cell=8):
    w, h = img.size
    bg = Image.new('RGB', (w, h), (200, 200, 200)); d = ImageDraw.Draw(bg)
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if (x // cell + y // cell) % 2: d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(150, 150, 150))
    bg.paste(img, (0, 0), img)
    return bg
if __name__ == '__main__':
    spec = json.load(open(sys.argv[1])); outd = spec['outdir']; os.makedirs(outd, exist_ok=True)
    meta = {}
    sheet = []
    for e in spec['items']:
        kw = dict(e.get('kw', {}))
        img, off, sz = extract(spec['srcdir'] + e['src'], e['box'], e.get('mode', 'flood'), **kw)
        for cx0, cy0, cx1, cy1 in e.get('clear', []):
            # 'clear': rectangles in OUTPUT pixels made fully transparent (keeps the size; e.g. a neighbour's border caught at the edge)
            px = np.asarray(img).copy(); px[cy0:cy1, cx0:cx1, 3] = 0; img = Image.fromarray(px, 'RGBA')
        img.save(outd + e['name'] + '.png')
        meta[e['name']] = {'src': e['src'], 'box': e['box'], 'offset': [int(off[0]), int(off[1])], 'size_px': list(img.size)}
        sheet.append((e['name'], img))
    json.dump(meta, open(outd + '_meta.json', 'w'), indent=1)
    from PIL import ImageFont
    F = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 13, index=1)
    zoom = spec.get('zoom', 2); tiles = []
    for name, img in sheet:
        z = img.resize((img.width * zoom, img.height * zoom), Image.NEAREST)
        t = Image.new('RGB', (max(z.width * 2 + 6, 150), z.height + 18), (30, 30, 30))
        t.paste(checker(z), (0, 18))
        dark = Image.new('RGB', z.size, (20, 34, 58)); dark.paste(z, (0, 0), z); t.paste(dark, (z.width + 6, 18))
        ImageDraw.Draw(t).text((2, 1), name, font=F, fill=(255, 255, 0)); tiles.append(t)
    cols = spec.get('cols', 4)
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    W = max(sum(t.width for t in r) for r in rows); H = sum(max(t.height for t in r) for r in rows)
    s = Image.new('RGB', (W, H), (10, 10, 10)); y = 0
    for r in rows:
        x = 0
        for t in r:
            s.paste(t, (x, y)); x += t.width
        y += max(t.height for t in r)
    s.save(spec['sheet']); print('sheet', spec['sheet'], s.size, len(sheet))
