# uispec.py - layout spec for the home UI screens (coordinates in mockup px, 1672x941) + PIL preview renderer
# 🆕 (2026-11-24, training HUD) widget(...) = a user widget (preview: flat placeholder); 'vis': False hides any element in the preview
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S = 1920 / 1672
FONTS = {'Medium': '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc', 'Bold': '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 'Black': '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'}
META = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'x/out/_meta.json')))
TEXD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'x/out/')
_fcache = {}
def font(weight, px):
    k = (weight, round(px * 2) / 2)
    if k not in _fcache:
        _fcache[k] = ImageFont.truetype(FONTS[weight], k[1], index=1)
    return _fcache[k]
NAVY = (22, 38, 55); NAVY2 = (26, 41, 61); EDGE = (129, 133, 150); EDGE2 = (77, 86, 103)
WHITE = (255, 255, 255); DARK = (42, 26, 8); ORANGE = (255, 170, 40); CREAM = (251, 226, 193)
class Screen:
    def __init__(self, name, src):
        self.name, self.src, self.els = name, src, []
    def _add(self, e):
        assert all(x['name'] != e['name'] for x in self.els), e['name']
        self.els.append(e); return e['name']
    def group(self, name, rect, anchor=(0, 0), parent=None, stretch_x=False, vis=True, stretch_xy=False):
        return self._add(dict(type='group', name=name, rect=list(rect), anchor=list(anchor), parent=parent, stretch_x=stretch_x, vis=vis, stretch_xy=stretch_xy))
    def blur(self, name, rect, strength=6, parent=None):
        return self._add(dict(type='blur', name=name, rect=list(rect), strength=strength, parent=parent))
    def box(self, name, rect, fill, outline=None, ow=1.5, rad=12, parent=None, radii=None, alpha=1.0, oalpha=1.0, anchor=None):
        return self._add(dict(type='box', name=name, rect=list(rect), fill=list(fill) + [alpha], outline=(list(outline) + [oalpha]) if outline else None, ow=ow, radii=list(radii) if radii else [rad] * 4, parent=parent, anchor=anchor))
    def img(self, name, tex, rect=None, tint=None, parent=None, anchor=None, center=None, h=None):
        if rect is None:
            m = META[tex]; w, hh = m['size_px'][0] / S, m['size_px'][1] / S
            if center is not None:
                if h is not None:
                    w, hh = w * h / hh, h
                rect = (center[0] - w / 2, center[1] - hh / 2, center[0] + w / 2, center[1] + hh / 2)
            else:
                rect = (m['offset'][0], m['offset'][1], m['offset'][0] + w, m['offset'][1] + hh)
        return self._add(dict(type='img', name=name, tex=tex, rect=[float(v) for v in rect], tint=list(tint) + [1.0] if tint and len(tint) == 3 else (list(tint) if tint else None), parent=parent, anchor=anchor))
    def text(self, name, s, weight, px, color, ink=None, align='L', parent=None, shadow=None, at=None, anchor=None, var=False):
        f = font(weight, px); bb = f.getbbox(s); asc, desc = f.getmetrics(); adv = f.getlength(s)
        if ink is not None:
            left = ink[0] - bb[0]; top = ink[1] - bb[1]
            if align == 'C':
                left = (ink[0] + ink[2]) / 2 - (bb[0] + bb[2]) / 2
            elif align == 'R':
                left = ink[2] - bb[2]
        else:  # at = (x, y_center) with x meaning left/center/right per align; y = visual centre of the ink
            x, yc = at
            top = yc - (bb[1] + bb[3]) / 2
            left = x - bb[0] if align == 'L' else (x - (bb[0] + bb[2]) / 2 if align == 'C' else x - bb[2])
        ax = {'L': 0.0, 'C': 0.5, 'R': 1.0}[align]
        px_anchor = left + adv * ax
        return self._add(dict(type='text', name=name, s=s, weight=weight, px=round(px * 2) / 2, color=list(color) + [1.0] if len(color) == 3 else list(color),
                              pos=[px_anchor, top], align=align, lh=asc + desc, adv=adv, parent=parent, shadow=shadow, anchor=anchor, var=var))
    def btn(self, name, rect, style='none', parent=None, rad=12, fill=None, outline=None, ow=1.5, alpha=1.0, anchor=None,
            hfill=None, houtline=None, how=None, pfill=None, tex9=None, cap=0.4):
        # hfill / houtline / how / pfill (2026-11-24, setup add list): hovered / pressed look of a 'box' button (else brighter / darker)
        e = dict(type='button', name=name, rect=list(rect), style=style, rad=rad, fill=list(fill) + [alpha] if fill else None, outline=list(outline) + [1.0] if outline else None, ow=ow, parent=parent, anchor=anchor)
        if hfill: e['hfill'] = list(hfill) + [alpha]
        if houtline: e['houtline'] = list(houtline) + [1.0]
        if how: e['how'] = how
        if pfill: e['pfill'] = list(pfill) + [alpha]
        if tex9: e['tex9'] = tex9; e['cap'] = cap     # 🆕 (2026-11-27) style 'tex3'
        return self._add(e)
    def nine(self, name, rect, rad=12, parent=None, tint=None, anchor=None, tex='T_UI_Orange9'):
        # 9-slice image (the orange button look) that is not a button, e.g. the active tab background (2026-11-24)
        return self._add(dict(type='nine', name=name, tex=tex, rect=list(rect), rad=rad, parent=parent, tint=list(tint) + [1.0] if tint and len(tint) == 3 else (list(tint) if tint else None), anchor=anchor))
    def scroll(self, name, rect, content, parent=None, anchor=None, horizontal=True, bar_pad=(0, 0, 0, 0), bar_w=18, track=(75, 101, 122),
               thumb=(169, 206, 230), bar_rad=9, offset=0, always=True, size_var=False):
        # ScrollBox (2026-11-24, locker skins): rect = the whole box incl. the bar, content = (w, h) of the scrolled canvas whose
        # top-left is rect's top-left; children use absolute mockup coordinates as if not scrolled. bar_pad = (l, t, r, b) around the bar.
        # always=False: the bar only shows when the content is longer than the box; size_var: the SizeBox <name>_Size becomes a
        # variable (the graph sets its height for a list that grows, 2026-11-24 setup routine list)
        return self._add(dict(type='scroll', name=name, rect=list(rect), content=list(content), parent=parent, anchor=anchor, horizontal=horizontal,
                              bar_pad=list(bar_pad), bar_w=bar_w, track=list(track) + [1.0], thumb=list(thumb) + [1.0], bar_rad=bar_rad, offset=offset,
                              always=always, size_var=size_var))
    def widget(self, name, rect, cls, parent=None, anchor=None, placeholder=(0, 255, 0)):
        # 🆕 (2026-11-24, training HUD) a user widget of class cls (e.g. '/Game/_Jelly/UI/WBP_CameraView.WBP_CameraView_C');
        # the preview draws it as a flat placeholder (the mockup's green camera area)
        return self._add(dict(type='widget', name=name, rect=list(rect), cls=cls, parent=parent, anchor=anchor, placeholder=list(placeholder)))
    def slider(self, name, track, value, knob_tex, knob_px, parent=None, track_col=(80, 117, 155), fill_tex='T_UI_Set_Fill', anchor=None):
        # 🆕 (2026-11-27, settings) ProgressBar <name>_Bar on the track rect (rounded track colour + orange fill picture from the left,
        # Box 9-slice) under a Slider <name> (thumb = knob_tex, knob_px = its picture size in mockup px incl. the shadow margin) that
        # covers x0 - knob w / 2 .. x1 + knob w / 2 and the knob height, centred on the track. value 0..1. Slate SSlider (no IndentHandle)
        # puts the knob centre at left + knob w / 2 + value * (width - knob w) = x0 + value * (x1 - x0) = the end of the fill (as the mockup)
        return self._add(dict(type='slider', name=name, track=list(track), value=float(value), knob_tex=knob_tex, knob_px=list(knob_px),
                              parent=parent, track_col=list(track_col) + [1.0], fill_tex=fill_tex, anchor=anchor))
    def toggle(self, name, rect, on_tex, off_tex, on=True, parent=None, anchor=None):
        # 🆕 (2026-11-27, settings) CheckBox <name> drawn with two pictures (switch on / off), rect = the picture incl. its margin
        return self._add(dict(type='toggle', name=name, rect=list(rect), on_tex=on_tex, off_tex=off_tex, on=bool(on), parent=parent, anchor=anchor))
    def line(self, name, rect, color, alpha=1.0, parent=None, anchor=None):
        return self.box(name, rect, color, rad=0, parent=parent, alpha=alpha, anchor=anchor)
    def dump(self):
        return dict(name=self.name, src=self.src, els=self.els)
# ---------------- renderer ----------------
def tint_img(im, tint):
    if not tint: return im
    a = np.asarray(im).astype(np.float32)
    a[..., :3] *= np.array(tint[:3], np.float32) / 255 if max(tint[:3]) > 1.0 else np.array(tint[:3], np.float32)
    a[..., 3] *= tint[3] if len(tint) > 3 else 1
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
def nine(tex, w, h, corner):
    t = Image.open(TEXD + tex + '.png').convert('RGBA'); T = t.width; c = T // 4
    w, h = max(int(round(w)), 2), max(int(round(h)), 2); k = int(round(min(corner, w / 2, h / 2)))
    out = Image.new('RGBA', (w, h))
    xs = [(0, c, 0, k), (c, T - c, k, w - k), (T - c, T, w - k, w)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in [(0, c, 0, k), (c, T - c, k, h - k), (T - c, T, h - k, h)]:
            if dx1 > dx0 and dy1 > dy0:
                out.paste(t.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS), (dx0, dy0))
    return out
def rrect(draw_im, rect, radii, fill, outline, ow, ss=3):
    x0, y0, x1, y1 = rect; w, h = int(round((x1 - x0) * ss)), int(round((y1 - y0) * ss))
    if w < 2 or h < 2: return
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    r = int(min(radii[0], (x1 - x0) / 2, (y1 - y0) / 2) * ss)
    fc = tuple(int(v) for v in fill[:3]) + (int(fill[3] * 255),)
    if outline:
        oc = tuple(int(v) for v in outline[:3]) + (int(outline[3] * 255),)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=oc)
        o = int(ow * ss)
        d.rounded_rectangle([o, o, w - 1 - o, h - 1 - o], radius=max(r - o, 0), fill=fc)
    else:
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=fc)
    lay = lay.resize((max(int(round(x1 - x0)), 1), max(int(round(y1 - y0)), 1)), Image.LANCZOS)
    draw_im.alpha_composite(lay, (int(round(x0)), int(round(y0))))
def draw_el(im, e, size, dx=0.0, dy=0.0):
    t = e['type']
    def R(r):
        return [r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy]
    if t == 'box':
        rrect(im, R(e['rect']), e['radii'], e['fill'], e['outline'], e['ow'])
    elif t == 'button':
        x0, y0, x1, y1 = R(e['rect'])
        if e['style'] == 'orange':
            n = nine('T_UI_Orange9', x1 - x0, y1 - y0, e['rad'])
            im.alpha_composite(n, (int(round(x0)), int(round(y0))))
        elif e['style'] == 'tex3':
            t3 = Image.open(TEXD + e['tex9'] + '.png').convert('RGBA'); T = t3.width; c = int(round(T * e['cap']))
            w, h = max(int(round(x1 - x0)), 2), max(int(round(y1 - y0)), 2); k = int(round(c * h / t3.height))
            out = Image.new('RGBA', (w, h))
            for sx0, sx1, dx0, dx1 in [(0, c, 0, k), (c, T - c, k, w - k), (T - c, T, w - k, w)]:
                if dx1 > dx0:
                    out.paste(t3.crop((sx0, 0, sx1, t3.height)).resize((dx1 - dx0, h), Image.LANCZOS), (dx0, 0))
            im.alpha_composite(out, (int(round(x0)), int(round(y0))))
        elif e['style'] == 'box':
            if e.get('preview_hover') and e.get('hfill'):
                rrect(im, [x0, y0, x1, y1], [e['rad']] * 4, e['hfill'], e.get('houtline') or e['outline'], e.get('how') or e['ow'])
            else:
                rrect(im, [x0, y0, x1, y1], [e['rad']] * 4, e['fill'], e['outline'], e['ow'])
    elif t == 'slider':
        x0, y0, x1, y1 = R(e['track']); h = y1 - y0
        rrect(im, [x0, y0, x1, y1], [h / 2] * 4, e['track_col'], None, 0)
        fw = max(h, (x1 - x0) * e['value'])
        rrect(im, [x0, y0, x0 + fw, y1], [h / 2] * 4, [254, 184, 36, 1.0], None, 0)
        kw, kh = e['knob_px']; cx = x0 + e['value'] * (x1 - x0); cy = (y0 + y1) / 2
        src = Image.open(TEXD + e['knob_tex'] + '.png').convert('RGBA').resize((max(int(round(kw)), 1), max(int(round(kh)), 1)), Image.LANCZOS)
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); lay.paste(src, (int(round(cx - kw / 2)), int(round(cy - kh / 2)))); im.alpha_composite(lay)
    elif t == 'toggle':
        x0, y0, x1, y1 = R(e['rect'])
        src = Image.open(TEXD + (e['on_tex'] if e['on'] else e['off_tex']) + '.png').convert('RGBA').resize((max(int(round(x1 - x0)), 1), max(int(round(y1 - y0)), 1)), Image.LANCZOS)
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); lay.paste(src, (int(round(x0)), int(round(y0)))); im.alpha_composite(lay)
    elif t == 'nine':
        x0, y0, x1, y1 = R(e['rect'])
        n = tint_img(nine(e['tex'], x1 - x0, y1 - y0, e['rad']), e.get('tint'))
        im.alpha_composite(n, (int(round(x0)), int(round(y0))))
    elif t == 'img':
        x0, y0, x1, y1 = R(e['rect'])
        src = Image.open(TEXD + e['tex'] + '.png').convert('RGBA').resize((max(int(round(x1 - x0)), 1), max(int(round(y1 - y0)), 1)), Image.LANCZOS)
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); lay.paste(tint_img(src, e['tint']), (int(round(x0)), int(round(y0))))
        im.alpha_composite(lay)
    elif t == 'widget':
        x0, y0, x1, y1 = R(e['rect'])
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).rectangle([round(x0), round(y0), round(x1) - 1, round(y1) - 1], fill=tuple(e['placeholder']) + (255,))
        im.alpha_composite(lay)
    elif t == 'text':
        f = font(e['weight'], e['px']); x, y = e['pos']; x += dx; y += dy; left = x - e['adv'] * {'L': 0, 'C': 0.5, 'R': 1}[e['align']]
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        if e.get('shadow'):
            sx, sy, sa = e['shadow']; d.text((left + sx, y + sy), e['s'], font=f, fill=(0, 0, 0, int(255 * sa)))
        c = e['color']; d.text((left, y), e['s'], font=f, fill=tuple(int(v) for v in c[:3]) + (int(255 * c[3]),))
        im.alpha_composite(lay)
def render(scr, bg=None, size=(1672, 941)):
    im = Image.new('RGBA', size, (0, 0, 0, 0)) if bg is None else bg.convert('RGBA').resize(size)
    hidden = set()
    els = scr['els']
    parent_of = {e['name']: e.get('parent') for e in els}
    def under(name, anc):
        p = parent_of.get(name)
        while p is not None:
            if p == anc:
                return True
            p = parent_of.get(p)
        return False
    done = set()
    for e in els:
        if e['name'] in done:
            continue
        if e.get('parent') in hidden or not e.get('vis', True):
            hidden.add(e['name']); continue
        if e['type'] != 'scroll':
            draw_el(im, e, size); continue
        # scroll box: draw its subtree on a layer moved by -offset, clip to the view, then the bar
        x0, y0, x1, y1 = e['rect']; pl, pt, pr, pb = e['bar_pad']; bw = e['bar_w']
        view = [x0, y0, x1, y1 - (pt + bw + pb)] if e['horizontal'] else [x0, y0, x1 - (pl + bw + pr), y1]
        lay = Image.new('RGBA', size, (0, 0, 0, 0))
        hid2 = set()
        for c in els:
            if not under(c['name'], e['name']):
                continue
            done.add(c['name'])
            if c.get('parent') in hid2 or c.get('parent') in hidden or not c.get('vis', True):
                hid2.add(c['name']); continue
            draw_el(lay, c, size, dx=-e['offset'] if e['horizontal'] else 0, dy=0 if e['horizontal'] else -e['offset'])
        mask = Image.new('L', size, 0); ImageDraw.Draw(mask).rectangle([round(view[0]), round(view[1]), round(view[2]) - 1, round(view[3]) - 1], fill=255)
        lay.putalpha(Image.fromarray((np.asarray(lay)[..., 3].astype(np.float32) * np.asarray(mask) / 255).astype(np.uint8)))
        im.alpha_composite(lay)
        cw, ch = e['content']
        if not e.get('always', True) and (cw <= (view[2] - view[0]) + 0.5 if e['horizontal'] else ch <= (view[3] - view[1]) + 0.5):
            continue
        if e['horizontal']:
            tr = [x0 + pl, y1 - pb - bw, x1 - pr, y1 - pb]
            frac = min(1.0, (view[2] - view[0]) / cw); L = (tr[2] - tr[0]) * frac
            pos = tr[0] + (tr[2] - tr[0] - L) * (e['offset'] / max(cw - (view[2] - view[0]), 1e-6))
            th = [pos, tr[1], pos + L, tr[3]]
        else:
            tr = [x1 - pr - bw, y0 + pt, x1 - pr, y1 - pb]
            frac = min(1.0, (view[3] - view[1]) / ch); L = (tr[3] - tr[1]) * frac
            pos = tr[1] + (tr[3] - tr[1] - L) * (e['offset'] / max(ch - (view[3] - view[1]), 1e-6))
            th = [tr[0], pos, tr[2], pos + L]
        rrect(im, tr, [e['bar_rad']] * 4, e['track'], None, 0)
        rrect(im, th, [e['bar_rad']] * 4, e['thumb'], None, 0)
    return im
def compare(scr, out, bgsrc=None):
    mock = Image.open(scr['src']).convert('RGB').resize((1672, 941))
    base = Image.open(bgsrc).convert('RGB') if bgsrc else Image.new('RGB', mock.size, (12, 20, 32))
    r = render(scr, base).convert('RGB')
    blend = Image.blend(mock, r, 0.5)
    W, H = mock.size
    sheet = Image.new('RGB', (W, H * 3)); sheet.paste(mock, (0, 0)); sheet.paste(r, (0, H)); sheet.paste(blend, (0, 2 * H))
    sheet.save(out); r.save(out.replace('.png', '_render.png'))
    return r
