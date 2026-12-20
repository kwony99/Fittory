# make_boss46_tex.py - pictures for boss step 4-6: drone falls -> door opens -> bunny runs out -> stage clear (2026-11-22, HANDOFF 14-25)
# python make_boss46_tex.py <out dir> [<font .otf/.ttc>]
#   T_UI_StageClear_Title.png: "스테이지 클리어!" in the game over title style (cream core, orange rim, dark brown outline, gloss on the
#                              upper half, soft shadow) + 4 stars and 4 sparkles around the word, cropped to its pixels (1861x341)
#   T_FX_ExitGlow.png        : light seen through the open exit door, 256x512 - white centre, warm edges, soft vertical rays
#                              (M_FX_ExitGlow: Unlit, Emissive = picture x Glow 6, on the plane DoorGlow of BP_BossArena)
# Font: Noto Sans KR Black. Default = ../../Home/fonts/NotoSansKR-Black-Subset.otf next to this folder (the repo copy),
#       then Noto Sans CJK Black (Linux). The title made on 11/22 used Noto Sans CJK Black (same letters).
import sys, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
OUT = sys.argv[1] if len(sys.argv) > 1 else 'textures'
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = [sys.argv[2]] if len(sys.argv) > 2 else []
FONTS += [os.path.join(HERE, '..', '..', 'Home', 'fonts', 'NotoSansKR-Black-Subset.otf'),
          '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc']
def font(size):
    for path in FONTS:
        if not os.path.exists(path):
            continue
        for idx in (1, 0):          # .ttc: KR face = index 1
            try:
                return ImageFont.truetype(path, size, index=idx)
            except Exception:
                pass
    raise SystemExit('no Noto Sans KR / CJK Black font found: ' + str(FONTS))
def vgrad(w, h, top, bot):
    g = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(g)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(4)))
    return g
def text_mask(txt, f, w, h, stroke=0, dy=0):
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    x = (w - (bb[2] - bb[0])) // 2 - bb[0]
    y = (h - (bb[3] - bb[1])) // 2 - bb[1] + dy
    d.text((x, y), txt, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
    return m
def star(d, cx, cy, r, fill, rot=0.0, inner=0.45):
    pts = []
    for i in range(10):
        a = math.radians(rot - 90 + i * 36)
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)
def sparkle(d, cx, cy, r, fill):
    w = r * 0.22      # 4-point sparkle
    d.polygon([(cx, cy - r), (cx + w, cy - w), (cx + r, cy), (cx + w, cy + w), (cx, cy + r), (cx - w, cy + w), (cx - r, cy), (cx - w, cy - w)], fill=fill)
def title(txt, name, size=230, pad_x=150, h=440):
    f = font(size)
    bb = ImageDraw.Draw(Image.new('L', (10, 10))).textbbox((0, 0), txt, font=f, stroke_width=26)
    w = bb[2] - bb[0] + pad_x * 2
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sh = text_mask(txt, f, w, h, stroke=30, dy=14).filter(ImageFilter.GaussianBlur(10))
    img.paste(Image.new('RGBA', (w, h), (40, 12, 2, 170)), (0, 0), sh)                       # shadow
    img.paste(Image.new('RGBA', (w, h), (74, 28, 6, 255)), (0, 0), text_mask(txt, f, w, h, stroke=26))   # dark outline
    img.paste(vgrad(w, h, (255, 196, 48, 255), (236, 120, 10, 255)), (0, 0), text_mask(txt, f, w, h, stroke=15))   # orange rim
    core = text_mask(txt, f, w, h, stroke=0)
    img.paste(vgrad(w, h, (255, 252, 230, 255), (255, 214, 96, 255)), (0, 0), core)          # cream core
    band = Image.new('L', (w, h), 0)
    ImageDraw.Draw(band).rectangle([0, 0, w, int(h * 0.47)], fill=255)
    gloss = vgrad(w, h, (255, 255, 255, 110), (255, 255, 255, 0))
    img = Image.alpha_composite(img, Image.composite(gloss, Image.new('RGBA', (w, h), (0, 0, 0, 0)), ImageChops.multiply(core, band)))
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    L, T, R, B = core.getbbox()
    for cx, cy, r, rot in [(L - 70, T + 40, 46, -12), (R + 64, T + 30, 40, 14), (L - 30, B - 10, 26, 20), (R + 30, B - 20, 30, -8)]:
        star(d, cx, cy, r + 9, (74, 28, 6, 255), rot)
        star(d, cx, cy, r + 3, (236, 130, 20, 255), rot)
        star(d, cx, cy, r - 3, (255, 236, 140, 255), rot)
    for cx, cy, r in [(L - 110, B - 60, 18), (R + 110, T + 100, 16), ((L + R) // 2 - 220, T - 34, 14), ((L + R) // 2 + 260, T - 28, 18)]:
        sparkle(d, cx, cy, r + 5, (74, 28, 6, 255))
        sparkle(d, cx, cy, r, (255, 250, 210, 255))
    img = Image.alpha_composite(lay, img)
    img = img.crop(img.getbbox())
    img.save(os.path.join(OUT, name))
    return img
def exit_glow(name, w=256, h=512):
    img = Image.new('RGB', (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            u = (x + 0.5) / w - 0.5; v = (y + 0.5) / h - 0.5
            t = max(0.0, 1.0 - ((u / 0.62) ** 2 + (v / 0.75) ** 2))     # 1 centre -> 0 edge
            ray = 0.5 + 0.5 * math.sin(u * 38.0 + math.sin(v * 3.0) * 1.5)
            k = min(1.0, t * 1.15 + 0.08 * ray * t)
            c0 = (255, 196, 120); c1 = (255, 252, 240)
            px[x, y] = tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3))
    img = img.filter(ImageFilter.GaussianBlur(2))
    img.save(os.path.join(OUT, name))
    return img
if __name__ == '__main__':
    t = title('스테이지 클리어!', 'T_UI_StageClear_Title.png')
    print('title', t.size)
    g = exit_glow('T_FX_ExitGlow.png')
    print('glow', g.size)
