# title_video_prep.py - new title buttons for the video title (2026-12-10 night, HANDOFF 51)
#   User 12/10 21:50: the title background is now a looping video (Content/Movies/TitleLoop.mp4); keep the logo and the
#   "WIND UP YOUR ADVENTURE" banner, make 시작하기 / 종료하기 look like the team's picture (source/title_video_mock.jpg).
# Makes (k = 1.5 x the 1080p size, like ../textures):
#   textures/T_TitleV_Start_Normal.png / _Pressed.png   orange button, ▶ + 시작하기 (dark brown)
#   textures/T_TitleV_Exit_Normal.png  / _Pressed.png   navy button, light slate border, 종료하기 (white)
#   textures/T_TitleV_VideoFirst.png                     the video's first picture (under the video until it plays)
#   title_video_layout.json   1080p places on the 1920x1080 board (button face + shadow margin)
#   preview.png               video picture + corners + logo + banner (as now) + the new buttons
#   compare.png               team picture (left) | preview (right), for checking by eye
# How the buttons are made: the face colours are a smooth fit (2nd order in x, y) of the team picture's button inside
# (text and edges left out), drawn again at full size with a rounded rectangle (radius measured from the exit border),
# a thin light rim on the orange button / a slate border on the navy one, a soft shadow, and the words drawn again
# crisp with Noto Sans CJK KR (OFL) at the size and place measured in the picture.
# Run (container or jelly python, numpy + Pillow + opencv):
#   python title_video_prep.py --video ../../../../Content/Movies/TitleLoop.mp4 --fonts /usr/share/fonts/opentype/noto
import argparse
import json
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TITLE = os.path.dirname(HERE)
K = 1.5
SCREEN = (1920, 1080)

# measured in the team picture (1672 x 941) -> 1080p (x 1920/1672), see HANDOFF 51-2
FACE_W, FACE_H = 616, 112
RADIUS = 28            # exit border: 24 px in the picture
MARGIN = 18            # around the face for the shadow
START_CY, EXIT_CY = 748, 896
BTN_CX = 960
START_RECT = (567, 602, 1103, 701)     # picture px, face inside incl. edge
EXIT_RECT = (567, 734, 1102, 827)
BORDER_W = 2.6         # 1080p px
BORDER_COL = (166, 182, 204)
TEXT_START = dict(text='시작하기', weight='Bold', color=(61, 30, 0), x0=785, x1=959)       # picture px of the ink
ICON_START = dict(x0=716, x1=751)
TEXT_EXIT = dict(text='종료하기', weight='Bold', color=(242, 238, 235), x0=755, x1=914)
PRESSED_DARK = 0.84
PRESSED_DROP = 2       # 1080p px the words go down when pressed

S = SCREEN[0] / 1672.0


def face_fit(photo, rect, keep):
    """2nd order fit of RGB over the button's inside (keep = pixels to use) -> function(u, v) in 0..1."""
    x0, y0, x1, y1 = rect
    crop = photo[y0:y1 + 1, x0:x1 + 1].astype(np.float64)
    h, w = crop.shape[:2]
    vv, uu = np.mgrid[0:h, 0:w]
    u = uu / (w - 1); v = vv / (h - 1)
    sel = keep
    A = np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], -1)[sel]
    coefs = [np.linalg.lstsq(A, crop[..., c][sel], rcond=None)[0] for c in range(3)]

    def f(U, V):
        B = np.stack([np.ones_like(U), U, V, U * U, U * V, V * V], -1)
        return np.stack([B @ cf for cf in coefs], -1)
    return f


def inner_keep(rect, photo, ink):
    x0, y0, x1, y1 = rect
    h, w = y1 - y0 + 1, x1 - x0 + 1
    keep = np.zeros((h, w), bool)
    pad = 7
    keep[pad:h - pad, pad + 6:w - pad - 6] = True
    keep &= ~ink
    return keep


def rounded_mask(w, h, r, ss=4):
    big = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius=r * ss, fill=255)
    return big.resize((w, h), Image.LANCZOS)


def font(fonts, weight, size):
    return ImageFont.truetype(os.path.join(fonts, 'NotoSansCJK-%s.ttc' % weight), size, index=1)   # 1 = KR


def fit_text(fonts, weight, text, width_px):
    """font size whose ink width is width_px"""
    lo, hi = 8, 400
    while hi - lo > 1:
        mid = (lo + hi) // 2
        bb = font(fonts, weight, mid).getbbox(text)
        if bb[2] - bb[0] > width_px:
            hi = mid
        else:
            lo = mid
    return lo


def ink_box(photo, rect, dark):
    x0, y0, x1, y1 = rect
    g = cv2.cvtColor(photo[y0 + 6:y1 - 5, x0 + 10:x1 - 9], cv2.COLOR_RGB2GRAY).astype(int)
    m = g < 90 if dark else g > 170
    ys, xs = np.nonzero(m)
    return xs.min() + x0 + 10, ys.min() + y0 + 6, xs.max() + x0 + 10, ys.max() + y0 + 6, m


def play_icon(w, h, col, ss=8):
    """▶ with rounded corners (the picture's icon is soft), w x h px"""
    W, H = int(round(w)) + 2, int(round(h)) + 2
    big = Image.new('L', (W * ss, H * ss), 0)
    d = ImageDraw.Draw(big)
    r = 0.13 * h * ss
    pts = [(ss + r, ss + r * 1.2), (ss + r, (H - 1) * ss - r * 1.2), ((W - 1) * ss - r * 0.9, H * ss / 2)]
    d.polygon(pts, fill=255)
    d.line(pts + [pts[0]], fill=255, width=int(2 * r), joint='curve')
    for x, y in pts:
        d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    a = big.resize((W, H), Image.LANCZOS)
    return Image.merge('RGBA', (*Image.new('RGB', (W, H), col).split(), a))


def make_button(photo, fonts, kind, pressed):
    rect = START_RECT if kind == 'start' else EXIT_RECT
    ix0, iy0, ix1, iy1, m = ink_box(photo, rect, dark=(kind == 'start'))
    x0, y0, x1, y1 = rect
    ink = np.zeros((y1 - y0 + 1, x1 - x0 + 1), bool)
    ink[6:6 + m.shape[0], 10:10 + m.shape[1]] = cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    f = face_fit(photo, rect, inner_keep(rect, photo, ink))
    W = int(round((FACE_W + 2 * MARGIN) * K)); H = int(round((FACE_H + 2 * MARGIN) * K))
    fw, fh, m0 = int(round(FACE_W * K)), int(round(FACE_H * K)), int(round(MARGIN * K))
    vv, uu = np.mgrid[0:fh, 0:fw]
    col = np.clip(f(uu / (fw - 1), vv / (fh - 1)), 0, 255)
    v = (vv / (fh - 1))[..., None]
    if kind == 'start':
        # the picture's rim: light yellow at the top edge, a little deeper orange at the bottom edge
        top = np.clip(1 - vv / (0.16 * fh), 0, 1)[..., None] ** 2
        col = col * (1 - 0.45 * top) + np.array([255, 236, 150]) * 0.45 * top
        bot = np.clip((vv - 0.86 * fh) / (0.14 * fh), 0, 1)[..., None]
        col = col * (1 - 0.18 * bot) + np.array([235, 110, 0]) * 0.18 * bot
    else:
        col = col * (1 - 0.10 * v)        # a touch darker to the bottom, as in the picture
    if pressed:
        col = col * PRESSED_DARK
    face = Image.fromarray(col.astype(np.uint8), 'RGB').convert('RGBA')
    mask = rounded_mask(fw, fh, int(round(RADIUS * K)))
    face.putalpha(mask)
    if kind == 'exit':
        bw = BORDER_W * K
        ring = Image.new('L', (fw * 4, fh * 4), 0)
        d = ImageDraw.Draw(ring)
        d.rounded_rectangle((0, 0, fw * 4 - 1, fh * 4 - 1), radius=int(RADIUS * K * 4), fill=255)
        inset = int(bw * 4)
        d.rounded_rectangle((inset, inset, fw * 4 - 1 - inset, fh * 4 - 1 - inset), radius=int((RADIUS * K - bw) * 4), fill=0)
        ring = ring.resize((fw, fh), Image.LANCZOS)
        bcol = BORDER_COL if not pressed else tuple(int(c * PRESSED_DARK) for c in BORDER_COL)
        face.alpha_composite(Image.merge('RGBA', (*Image.new('RGB', (fw, fh), bcol).split(), ring)))
    # words + icon, at the picture's places (relative to the face)
    dr = ImageDraw.Draw(face)
    sx = fw / (x1 - x0 + 1); sy = fh / (y1 - y0 + 1)
    t = TEXT_START if kind == 'start' else TEXT_EXIT
    tw = (t['x1'] - t['x0'] + 1) * sx
    size = fit_text(fonts, t['weight'], t['text'], tw)
    fn = font(fonts, t['weight'], size)
    bb = fn.getbbox(t['text'])
    cy = ((iy0 + iy1) / 2 - y0) * sy + (PRESSED_DROP * K if pressed else 0)
    tx = (t['x0'] - x0) * sx - bb[0]
    ty = cy - (bb[1] + bb[3]) / 2
    tcol = t['color'] if not pressed else tuple(int(c * (PRESSED_DARK if kind == 'exit' else 1.0)) for c in t['color'])
    if kind == 'exit':
        dr.text((tx, ty + 1.5 * K), t['text'], font=fn, fill=(0, 10, 25, 110))     # soft dark under the white words
    dr.text((tx, ty), t['text'], font=fn, fill=tcol + (255,))
    if kind == 'start':
        ax0 = (ICON_START['x0'] - x0) * sx; ax1 = (ICON_START['x1'] - x0) * sx
        ih = (ax1 - ax0) * 1.16
        face.alpha_composite(play_icon(ax1 - ax0, ih, tcol), (int(round(ax0)), int(round(cy - ih / 2))))
    # shadow + place in the margin
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh = Image.new('L', (W, H), 0)
    sh.paste(mask.point(lambda a: int(a * 0.42)), (m0, m0 + int(4 * K)))
    sh = sh.filter(ImageFilter.GaussianBlur(7 * K))
    out.paste(Image.new('RGBA', (W, H), (0, 0, 0, 255)), (0, 0), sh)
    out.alpha_composite(face, (m0, m0))
    return out, dict(font_size_1080p=round(size / K, 1), weight=t['weight'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--video', required=True)
    ap.add_argument('--fonts', default='/usr/share/fonts/opentype/noto')
    a = ap.parse_args()
    photo = np.array(Image.open(os.path.join(HERE, 'source', 'title_video_mock.jpg')).convert('RGB'))
    os.makedirs(os.path.join(HERE, 'textures'), exist_ok=True)
    info = {}
    for kind in ('start', 'exit'):
        for pressed in (False, True):
            img, meta = make_button(photo, a.fonts, kind, pressed)
            name = 'T_TitleV_%s_%s' % ('Start' if kind == 'start' else 'Exit', 'Pressed' if pressed else 'Normal')
            img.save(os.path.join(HERE, 'textures', name + '.png'))
            info[name] = meta
    cap = cv2.VideoCapture(a.video)
    ok, fr = cap.read()
    if not ok:
        raise SystemExit('cannot read ' + a.video)
    first = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
    first.save(os.path.join(HERE, 'textures', 'T_TitleV_VideoFirst.png'))
    size = [FACE_W + 2 * MARGIN, FACE_H + 2 * MARGIN]
    lay = {'screen': list(SCREEN), 'k': K, 'face': [FACE_W, FACE_H], 'margin': MARGIN, 'radius': RADIUS,
           'items': {'StartButton': {'normal': 'T_TitleV_Start_Normal', 'pressed': 'T_TitleV_Start_Pressed', 'size': size,
                                     'x': BTN_CX - 960, 'y': START_CY - size[1] / 2},
                     'ExitButton': {'normal': 'T_TitleV_Exit_Normal', 'pressed': 'T_TitleV_Exit_Pressed', 'size': size,
                                    'x': BTN_CX - 960, 'y': EXIT_CY - size[1] / 2},
                     'VideoFirst': {'tex': 'T_TitleV_VideoFirst', 'size': list(SCREEN)}},
           'text': info}
    json.dump(lay, open(os.path.join(HERE, 'title_video_layout.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    # preview: video picture + the title's corners, logo, banner (as now) + the new buttons
    old = json.load(open(os.path.join(TITLE, 'title_layout.json'), encoding='utf-8'))['items']
    pv = first.convert('RGBA')

    def put(tex, w, h, x, y):
        im = Image.open(tex).convert('RGBA').resize((int(round(w)), int(round(h))), Image.LANCZOS)
        pv.alpha_composite(im, (int(round(x)), int(round(y))))
    td = os.path.join(TITLE, 'textures')
    for k in ('TL', 'TR', 'BL', 'BR'):
        it = old['Corner' + k]; w, h = it['size']
        x = it['mx'] if k[1] == 'L' else SCREEN[0] - it['mx'] - w
        y = it['my'] if k[0] == 'T' else SCREEN[1] - it['my'] - h
        put(os.path.join(td, it['tex'] + '.png'), w, h, x, y)
    for k in ('Logo', 'Banner'):
        it = old[k]; w, h = it['size']
        put(os.path.join(td, it['tex'] + '.png'), w, h, 960 + it['x'] - w / 2, it['y'])
    for k in ('StartButton', 'ExitButton'):
        it = lay['items'][k]; w, h = it['size']
        put(os.path.join(HERE, 'textures', it['normal'] + '.png'), w, h, 960 + it['x'] - w / 2, it['y'])
    pv.convert('RGB').save(os.path.join(HERE, 'preview.png'))
    team = Image.open(os.path.join(HERE, 'source', 'title_video_mock.jpg')).convert('RGB').resize(SCREEN, Image.LANCZOS)
    cmp_ = Image.new('RGB', (SCREEN[0], SCREEN[1] // 2), (0, 0, 0))
    cmp_.paste(team.resize((960, 540)), (0, 0)); cmp_.paste(pv.convert('RGB').resize((960, 540)), (960, 0))
    cmp_.save(os.path.join(HERE, 'compare.png'))
    print(json.dumps(info, ensure_ascii=False))


if __name__ == '__main__':
    main()
