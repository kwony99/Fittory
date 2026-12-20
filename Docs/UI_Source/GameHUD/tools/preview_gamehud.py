# preview_gamehud.py - draws spec/spec_gamehud.json over the mockups (left: mockup, right: spec drawing) -> preview/*.png
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from spec_gamehud import FONTS
SP = json.load(open(os.path.join(ROOT, 'spec', 'spec_gamehud.json')))
TEX = os.path.join(ROOT, 'textures') + '/'
SS = 2
def f(w, px): return ImageFont.truetype(FONTS[w], int(round(px * SS)), index=1)
def col(c, a=None):
    c = list(c); al = c[3] if len(c) > 3 else 1.0
    return (int(c[0]), int(c[1]), int(c[2]), int(255 * (al if a is None else a)))
def draw(sec, base):
    im = base.convert('RGBA').resize((base.width * SS, base.height * SS))
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    els = sorted(sec['els'], key=lambda e: (e.get('z') or 0))
    def R(r): return [v * SS for v in r]
    for e in els:
        t = e['type']; L = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        if t == 'box':
            d.rounded_rectangle(R(e['rect']), radius=e['rad'] * SS, fill=col(e['fill']), outline=col(e['outline']) if e.get('outline') else None, width=int(e.get('ow', 2) * SS) if e.get('outline') else 0)
        elif t == 'nine' or (t == 'img' and e.get('draw') == 'box'):
            src = Image.open(TEX + e['tex'] + '.png').convert('RGBA'); x0, y0, x1, y1 = [int(v) for v in R(e['rect'])]
            n = src.width; c = n // 4; cw = int(e.get('corner', 14) * SS) if t == 'nine' else int(14 * SS)
            out = Image.new('RGBA', (x1 - x0, y1 - y0))
            for (sx0, sx1, dx0, dx1) in ((0, c, 0, cw), (c, n - c, cw, x1 - x0 - cw), (n - c, n, x1 - x0 - cw, x1 - x0)):
                for (sy0, sy1, dy0, dy1) in ((0, c, 0, cw), (c, n - c, cw, y1 - y0 - cw), (n - c, n, y1 - y0 - cw, y1 - y0)):
                    if dx1 > dx0 and dy1 > dy0:
                        out.paste(src.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0)), (dx0, dy0))
            if e.get('tint'):
                tt = e['tint']; px = out.load()
                r, g, b, a = out.split(); out = Image.merge('RGBA', (r.point(lambda v: v * tt[0] // 255), g.point(lambda v: v * tt[1] // 255), b.point(lambda v: v * tt[2] // 255), a))
            L.paste(out, (x0, y0))
        elif t == 'img':
            src = Image.open(TEX + e['tex'] + '.png').convert('RGBA'); x0, y0, x1, y1 = [int(v) for v in R(e['rect'])]
            L.paste(src.resize((max(1, x1 - x0), max(1, y1 - y0))), (x0, y0))
        elif t == 'text':
            ft = f(e['weight'], e['px']); adv = ft.getlength(e['s'])
            x = e['pos'][0] * SS - adv * {'L': 0, 'C': 0.5, 'R': 1}[e['align']]
            d.text((x, e['pos'][1] * SS), e['s'], font=ft, fill=col(e['color']))
        elif t == 'button':
            if e['style'] == 'orange':
                d.rounded_rectangle(R(e['rect']), radius=e['rad'] * SS, fill=(255, 158, 28, 255))
            else:
                d.rounded_rectangle(R(e['rect']), radius=e['rad'] * SS, fill=col(e['fill']), outline=col(e['outline']), width=int(e['ow'] * SS))
        elif t in ('keep', 'canvas'):
            d.rectangle(R(e['rect']), outline=(255, 0, 255, 200), width=2)
        layer = Image.alpha_composite(layer, L)
    return Image.alpha_composite(im, layer).resize(base.size, Image.LANCZOS)
os.makedirs(os.path.join(ROOT, 'preview'), exist_ok=True)
SRC = {'expanel': 'm07_exercise_panel.png', 'card': 'm10_running_hud.png', 'tutstart': 'm06_tutorial_start.png', 'mainstart': 'm09_chapter_start.png', 'tutclear': 'm08_tutorial_clear.png'}
for k, sec in SP.items():
    base = Image.open(os.path.join(ROOT, 'mockups', SRC[k])).convert('RGB')
    blank = Image.new('RGB', base.size, (40, 40, 40)) if k in ('expanel', 'card') else base.copy()
    if k in ('tutstart', 'mainstart', 'tutclear'):
        from PIL import ImageFilter
        blank = base.filter(ImageFilter.GaussianBlur(14))
    pv = draw(sec, blank)
    x0, y0, x1, y1 = [int(v) for v in sec['rect']] if k not in ('tutstart', 'mainstart', 'tutclear') else (440, 220, 1230, 680)
    if k == 'card':
        x0, y0, x1, y1 = 1260, 90, 1660, 260
    if k == 'expanel':
        x0, y0, x1, y1 = 940, 55, 1660, 860
    a = base.crop((x0, y0, x1, y1)); b = pv.crop((x0, y0, x1, y1))
    out = Image.new('RGB', (a.width * 2 + 10, a.height), (0, 0, 0)); out.paste(a, (0, 0)); out.paste(b, (a.width + 10, 0))
    out.save(os.path.join(ROOT, 'preview', k + '.png'))
print('ok')
