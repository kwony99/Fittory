# make_boss44_tex.py - item slot icon + dizzy star picture for boss step 4-4 (2026-11-22, HANDOFF 14-21)
# python make_boss44_tex.py <icon dir with gold_tilt_ldr.png / gold_tilt_hdr.png> <out dir>
#   T_UI_Item_Gear.png : the gold gear (picture from b44_partmat.py) cut out by the HDR alpha, dark outline + soft shadow, 256x256
#   T_FX_DizzyStar.png : cartoon star (yellow, orange outline, white shine), 256x256, transparent
import sys, math
from PIL import Image, ImageDraw, ImageFilter, ImageChops
src, out = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
# ---- gear icon ----
ldr = Image.open(src + 'gold_tilt_ldr.png').convert('RGB')
hdr = Image.open(src + 'gold_tilt_hdr.png').convert('RGBA')
a = ImageChops.invert(hdr.split()[3])                      # HDR alpha = 1 - coverage
px = ldr.load(); pa = a.load()
rgba = Image.new('RGBA', ldr.size)
po = rgba.load()
for y in range(ldr.size[1]):
    for x in range(ldr.size[0]):
        al = pa[x, y]
        if al < 3:
            po[x, y] = (0, 0, 0, 0); continue
        r, g, b = px[x, y]
        k = 1.0 if al > 235 else min(1.6, 255.0 / al)        # only the edge has black background mixed in
        po[x, y] = (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)), al if al < 235 else 255)
bb = rgba.getbbox()
gear = rgba.crop(bb)
from PIL import ImageEnhance
al = gear.split()[3]
rgb = ImageEnhance.Contrast(ImageEnhance.Color(gear.convert('RGB')).enhance(1.9)).enhance(1.12)   # richer gold than the glowing capture
gear = rgb.convert('RGBA'); gear.putalpha(al)
S = 256; inner = 214
sc = inner / max(gear.size)
gear = gear.resize((max(1, int(gear.size[0] * sc)), max(1, int(gear.size[1] * sc))), Image.LANCZOS)
canvas = Image.new('RGBA', (S, S), (0, 0, 0, 0))
ox, oy = (S - gear.size[0]) // 2, (S - gear.size[1]) // 2
mask = Image.new('L', (S, S), 0); mask.paste(gear.split()[3], (ox, oy))
# soft shadow (down-right) + dark outline
sh = mask.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.55))
shadow = Image.new('RGBA', (S, S), (20, 10, 0, 0)); shadow.putalpha(ImageChops.offset(sh, 4, 6))
outline = mask.filter(ImageFilter.MaxFilter(7))
ol = Image.new('RGBA', (S, S), (58, 30, 4, 0)); ol.putalpha(outline)
canvas = Image.alpha_composite(canvas, shadow)
canvas = Image.alpha_composite(canvas, ol)
g2 = Image.new('RGBA', (S, S), (0, 0, 0, 0)); g2.paste(gear, (ox, oy), gear)
canvas = Image.alpha_composite(canvas, g2)
canvas.save(out + 'T_UI_Item_Gear.png')
# ---- dizzy star ----
S2 = 256; ss = 4; W = S2 * ss
st = Image.new('RGBA', (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(st)
cx = cy = W / 2
def star(R, r, rot=-90):
    pts = []
    for i in range(10):
        ang = math.radians(rot + i * 36)
        rr = R if i % 2 == 0 else r
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang) * 1.0))
    return pts
d.polygon(star(W * 0.47, W * 0.215), fill=(214, 96, 10, 255))          # orange outline
d.polygon(star(W * 0.40, W * 0.18), fill=(255, 214, 46, 255))          # yellow body
d.polygon(star(W * 0.30, W * 0.135), fill=(255, 236, 120, 255))        # lighter middle
d.ellipse([cx - W * 0.135, cy - W * 0.125, cx - W * 0.055, cy - W * 0.065], fill=(255, 255, 255, 230))   # shine
st = st.resize((S2, S2), Image.LANCZOS)
st.save(out + 'T_FX_DizzyStar.png')
print('ok', canvas.size, st.size)
