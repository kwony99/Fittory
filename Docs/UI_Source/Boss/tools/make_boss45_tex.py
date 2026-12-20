# make_boss45_tex.py - pictures for boss step 4-5: bunny punches + drone HP bar (2026-11-22, HANDOFF 14-23)
# python make_boss45_tex.py <out dir> [<capture dir with drone_front_ldr.png / drone_front_hdr.png>]
#   T_FX_HitBurst.png   : comic hit burst (white core, yellow, orange jagged outline), 512x512, transparent - 3D plane at the punch point
#   T_UI_BossHP_Fill.png: HP bar fill (red -> orange gradient, top shine, faint slanted stripes), 512x64
#   T_UI_Drone_Icon.png : the drone (front) cut out of an Unreal capture by the HDR alpha (claude_tools/boss45_icon_cap.py), dark outline + soft shadow, 256x128 (only with a capture dir)
import sys, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance
out = sys.argv[1].rstrip('/') + '/'
cap = sys.argv[2].rstrip('/') + '/' if len(sys.argv) > 2 else None
# ---- hit burst ----
S = 512; ss = 4; W = S * ss
img = Image.new('RGBA', (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
cx = cy = W / 2
rnd = random.Random(45)
def burst(R, r, n, jit, rot):
    pts = []
    for i in range(n * 2):
        ang = math.radians(rot + i * 180.0 / n)
        if i % 2 == 0:
            rr = R * (1.0 - jit * rnd.random())
        else:
            rr = r * (1.0 - 0.12 * rnd.random())
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return pts
rnd.seed(45); d.polygon(burst(W * 0.49, W * 0.25, 13, 0.28, -90), fill=(206, 74, 8, 255))      # orange outline
rnd.seed(45); d.polygon(burst(W * 0.43, W * 0.215, 13, 0.28, -90), fill=(255, 196, 36, 255))   # yellow
rnd.seed(46); d.polygon(burst(W * 0.30, W * 0.16, 11, 0.22, -75), fill=(255, 240, 150, 255))   # light yellow
d.ellipse([cx - W * 0.13, cy - W * 0.13, cx + W * 0.13, cy + W * 0.13], fill=(255, 255, 255, 255))   # white core
hb = img.resize((S, S), Image.LANCZOS)
hb.save(out + 'T_FX_HitBurst.png')
# ---- HP fill ----
FW, FH = 512, 64
f = Image.new('RGBA', (FW, FH))
pf = f.load()
top, bot = (255, 112, 64), (196, 24, 32)
for y in range(FH):
    k = y / (FH - 1)
    c = [int(top[i] + (bot[i] - top[i]) * k) for i in range(3)]
    for x in range(FW):
        s = 1.0
        if ((x + y) // 10) % 2 == 0:
            s = 0.93          # faint slanted stripes
        pf[x, y] = (int(c[0] * s), int(c[1] * s), int(c[2] * s), 255)
sh = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
ImageDraw.Draw(sh).rectangle([0, int(FH * 0.12), FW, int(FH * 0.36)], fill=(255, 230, 200, 90))   # shine band
f = Image.alpha_composite(f, sh.filter(ImageFilter.GaussianBlur(3)))
f.save(out + 'T_UI_BossHP_Fill.png')
print('ok', hb.size, f.size)
# ---- drone icon (from an Unreal capture) ----
if cap:
    ldr = Image.open(cap + 'drone_front_ldr.png').convert('RGB')
    hdr = Image.open(cap + 'drone_front_hdr.png').convert('RGBA')
    a = ImageChops.invert(hdr.split()[3])                      # HDR alpha = 1 - coverage
    px = ldr.load(); pa = a.load()
    rgba = Image.new('RGBA', ldr.size); po = rgba.load()
    for y in range(ldr.size[1]):
        for x in range(ldr.size[0]):
            al = pa[x, y]
            if al < 3:
                po[x, y] = (0, 0, 0, 0); continue
            r, g, b = px[x, y]
            k = 1.0 if al > 235 else min(1.6, 255.0 / al)
            po[x, y] = (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)), al if al < 235 else 255)
    dr = rgba.crop(rgba.getbbox())
    al = dr.split()[3]
    rgb = ImageEnhance.Contrast(ImageEnhance.Color(ImageEnhance.Brightness(dr.convert('RGB')).enhance(0.92)).enhance(1.6)).enhance(1.18)
    dr = rgb.convert('RGBA'); dr.putalpha(al)
    IW, IH = 256, 128; pad = 10
    sc = min((IW - 2 * pad) / dr.size[0], (IH - 2 * pad) / dr.size[1])
    dr = dr.resize((max(1, int(dr.size[0] * sc)), max(1, int(dr.size[1] * sc))), Image.LANCZOS)
    canvas = Image.new('RGBA', (IW, IH), (0, 0, 0, 0))
    ox, oy = (IW - dr.size[0]) // 2, (IH - dr.size[1]) // 2
    mask = Image.new('L', (IW, IH), 0); mask.paste(dr.split()[3], (ox, oy))
    shd = mask.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.5))
    shadow = Image.new('RGBA', (IW, IH), (0, 0, 8, 0)); shadow.putalpha(ImageChops.offset(shd, 3, 4))
    ol = Image.new('RGBA', (IW, IH), (10, 14, 30, 0)); ol.putalpha(mask.filter(ImageFilter.MaxFilter(5)))
    canvas = Image.alpha_composite(canvas, shadow)
    canvas = Image.alpha_composite(canvas, ol)
    g2 = Image.new('RGBA', (IW, IH), (0, 0, 0, 0)); g2.paste(dr, (ox, oy), dr)
    canvas = Image.alpha_composite(canvas, g2)
    canvas.save(out + 'T_UI_Drone_Icon.png')
    print('icon', canvas.size)
