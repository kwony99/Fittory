# T_UI_Ex_JumpSquat - white pictogram in the style of T_UI_Ex_Squat (2026-11-24, phase 4):
# side view facing right like the squat icon: a figure in the air (arms swung up-forward, knees tucked forward)
# + 3 short vertical motion lines under it.
import sys
from PIL import Image, ImageDraw
K = 8
W, H = 92, 99
im = Image.new('L', (W * K, H * K), 0); d = ImageDraw.Draw(im)
def P(x, y): return (x * K, y * K)
def seg(a, b, w):
    d.line([P(*a), P(*b)], fill=255, width=int(w * K))
    for c in (a, b):
        r = w / 2; d.ellipse([P(c[0] - r, c[1] - r), P(c[0] + r, c[1] + r)], fill=255)
def disc(c, r): d.ellipse([P(c[0] - r, c[1] - r), P(c[0] + r, c[1] + r)], fill=255)
disc((42, 12.5), 11.5)                                   # head
seg((40, 35), (33, 53), 17)                              # torso, a little forward lean
seg((44, 38), (60, 26), 11); seg((60, 26), (76, 11), 11)  # arm swung up-forward
seg((33, 54), (55, 58), 15)                              # thigh forward (knee up)
seg((55, 58), (44, 76), 13)                              # shin down-back
seg((44, 77), (56, 77), 10)                              # foot
for x, y0, y1 in [(25, 72, 80), (35, 85, 93), (46, 89, 96)]:
    seg((x, y0), (x, y1), 5)                             # motion lines
a = im.resize((W, H), Image.LANCZOS)
out = Image.new('RGBA', (W, H), (255, 255, 255, 0)); out.putalpha(a)
out.save('T_UI_Ex_JumpSquat.png')
sq = Image.open('x/out/T_UI_Ex_Squat.png').convert('RGBA')
sheet = Image.new('RGBA', (W * 4 + sq.width * 4 + 40, H * 4), (21, 46, 69, 255))
sheet.alpha_composite(sq.resize((sq.width * 4, sq.height * 4), Image.LANCZOS), (0, 0))
sheet.alpha_composite(out.resize((W * 4, H * 4), Image.LANCZOS), (sq.width * 4 + 40, 0))
small = Image.new('RGBA', (300, 70), (21, 46, 69, 255))
small.alpha_composite(sq.resize((int(sq.width * 51 / sq.height), 51), Image.LANCZOS), (20, 10))
small.alpha_composite(out.resize((int(W * 51 / H), 51), Image.LANCZOS), (120, 10))
sheet.save('x/prev_js_big.png'); small.resize((900, 210), Image.NEAREST).save('x/prev_js_small.png')
