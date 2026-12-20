# gamepad_icon.py - clean gamepad tab icon traced by eye from the team mockup (12/10 night, HANDOFF 52)
# Shapes are in mockup px (1672 x 941 picture), relative to the crop origin (1228, 230). White mask with see-through holes:
# the tab tints it (dark on the orange On tab, white on the navy Off tab), like T_UI_Icon_Dumbbell_D.
# python3 gamepad_icon.py <mockup_off.jpg> <mockup_on.jpg> <out_dir>
import sys, os, numpy as np
from PIL import Image, ImageDraw
S = 1920 / 1672
SS = 16                                  # drawing super-sampling per mockup px
CROP = (1228, 230)
BOX = (10.5, 8.5, 59.0, 42.0)            # canvas in crop px (icon x 12..57.5, y 10..40.5 + margin)
OUT_SCALE = 2                            # texture px per widget unit (sharp at 4K too)


OUTLINE = [(16.0, 11.9), (21.0, 10.3), (28.0, 10.4), (35.0, 12.1), (42.0, 10.4), (49.0, 10.3), (54.0, 11.9),
           (56.4, 16.5), (57.2, 24.5), (57.6, 33.0), (56.0, 39.2), (52.0, 40.9), (48.2, 39.6), (45.6, 35.8),
           (41.8, 33.3), (35.0, 32.7), (28.2, 33.3), (24.4, 35.8), (21.8, 39.6), (18.0, 40.9), (14.0, 39.2),
           (12.4, 33.0), (12.8, 24.5), (13.6, 16.5)]   # traced clockwise on the mockup (crop px), closed Catmull-Rom spline


def spline(pts, n=24):
    out, k = [], len(pts)
    for i in range(k):
        p0, p1, p2, p3 = (np.array(pts[(i + j) % k]) for j in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return out


def draw_mask():
    w, h = int(69 * SS), int(52 * SS)
    body = Image.new('L', (w, h), 0); d = ImageDraw.Draw(body)
    P = lambda *v: [int(round(x * SS)) for x in v]
    d.polygon([(x * SS, y * SS) for x, y in spline(OUTLINE)], fill=255)
    cut = Image.new('L', (w, h), 0); c = ImageDraw.Draw(cut)
    c.rounded_rectangle(P(18.0, 19.8, 30.0, 24.2), radius=int(0.9 * SS), fill=255)    # d-pad
    c.rounded_rectangle(P(21.8, 16.0, 26.2, 28.0), radius=int(0.9 * SS), fill=255)
    c.ellipse(P(44.9, 17.0, 50.1, 22.2), fill=255)                                     # two buttons on a diagonal
    c.ellipse(P(40.7, 21.4, 45.9, 26.6), fill=255)
    m = np.asarray(body).astype(np.float32) / 255 * (1 - np.asarray(cut).astype(np.float32) / 255)
    return m


def to_size(m, box, scale):
    x0, y0, x1, y1 = box
    sub = Image.fromarray((m[int(y0 * SS):int(y1 * SS), int(x0 * SS):int(x1 * SS)] * 255).astype(np.uint8), 'L')
    W, H = int(round((x1 - x0) * scale)), int(round((y1 - y0) * scale))
    return sub.resize((W, H), Image.BOX)


if __name__ == '__main__':
    off, on, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    m = draw_mask()
    a = to_size(m, BOX, S * OUT_SCALE)
    tex = Image.merge('RGBA', (Image.new('L', a.size, 255),) * 3 + (a,))
    tex.save(os.path.join(out, 'T_UI_Icon_Gamepad.png'))
    # check picture: mockup crop | ours on the same background, at mockup size x8
    rows = []
    for src, bg, fg in ((off, None, (255, 255, 255)), (on, None, (20, 20, 25))):
        im = Image.open(src).convert('RGB').crop((CROP[0], CROP[1], CROP[0] + 69, CROP[1] + 52))
        arr = np.asarray(im).astype(np.float32)
        bgcol = np.median(np.concatenate([arr[:6].reshape(-1, 3), arr[-6:].reshape(-1, 3)]), 0)
        al = np.asarray(to_size(m, (0, 0, 69, 52), 1)).astype(np.float32)[..., None] / 255
        ours = bgcol * (1 - al) + np.array(fg) * al
        pair = np.concatenate([arr, ours], 1)
        rows.append(pair)
    chk = Image.fromarray(np.clip(np.concatenate(rows, 0), 0, 255).astype(np.uint8))
    chk.resize((chk.width * 8, chk.height * 8), Image.NEAREST).save(os.path.join(out, 'gamepad_check.png'))
    print('texture', tex.size, 'units', [round((BOX[2] - BOX[0]) * S, 2), round((BOX[3] - BOX[1]) * S, 2)],
          'box in mockup px', [CROP[0] + BOX[0], CROP[1] + BOX[1], CROP[0] + BOX[2], CROP[1] + BOX[3]])
