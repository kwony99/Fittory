# make_report_tex.py - stage clear 동작 리포트 textures cut from the user's mockup (2026-12-09, HANDOFF 45, design
#   Docs/AI_Handoff/specs/2026-12-09-result-report-design.md). Same method as make_clear_tex.py (11/27, HANDOFF 20):
#   python3 make_report_tex.py <mockup jpg/png> <out dir>
# Mockup = Docs/UI_Source/StageClear/mockup/stage_clear_report_mockup.jpg (1670 x 942). Layout space = 1672 x 941 (uispec.py),
# textures are scaled to 1920 / 1672 so one texel is one screen pixel at 1920 x 1080.
#   T_UI_Report_Title    "STAGE CLEAR" (orange 3D letters + glow) off the panel colour of each row (smallest alpha, see make_clear_tex.py)
#   T_UI_Report_Flame    the fire icon of the calorie box, off the box colour
#   T_UI_Report_BtnO     the orange 훈련소 가기 button as a 3-slice (left cap, 6 px middle, right cap)
#   T_UI_Report_RingBase the ring picture with no value (dark inner disc + grey track) - the widget's fallback brush; in Play the
#                        image uses the material M_UI_Ring (percent arc), this file is only what the designer tool shows
# Colours measured from the mockup go to _meta_report.json ('colors') for the spec and the ring material.
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw
S = 1920.0 / 1672.0
COLORS = {'panel_top': [9, 37, 58], 'panel_bottom': [6, 25, 42], 'panel_rim': [60, 78, 98], 'card': [19, 52, 78],
          'ring_green': [86, 236, 184], 'ring_orange': [255, 151, 0], 'ring_track': [58, 81, 98], 'ring_inner': [8, 30, 52],
          'ring_grey': [58, 81, 98], 'orange_text': [244, 164, 41], 'kcal_text': [249, 162, 28], 'btn_dark_text': [31, 15, 3],
          'line': [104, 132, 153], 'sub_white': [226, 242, 248]}
RING = {'outer_r': 71.5, 'inner_r': 53.5, 'thickness': 18.0 / 71.5, 'centers': [[922.5, 422.5], [1178.0, 422.5], [1433.0, 422.5]]}
def load(path):
    return np.asarray(Image.open(path).convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(np.float32)
def unblend(C, B, a_floor=0.035):
    up = (C - B) / np.maximum(255.0 - B, 1.0)
    dn = (B - C) / np.maximum(B, 1.0)
    a = np.clip(np.max(np.maximum(up, dn), axis=2), 0.0, 1.0)
    a[a < a_floor] = 0.0
    F = np.where(a[..., None] > 0, (C - (1.0 - a[..., None]) * B) / np.maximum(a[..., None], 1e-4), 0.0)
    return Image.fromarray(np.dstack([np.clip(F, 0, 255), a * 255.0]).round().astype(np.uint8), 'RGBA')
def scaled(im):
    w, h = im.size
    a = np.asarray(im).astype(np.float32); pm = a.copy(); pm[..., :3] *= a[..., 3:4] / 255.0
    big = Image.fromarray(pm.round().astype(np.uint8), 'RGBA').resize((round(w * S), round(h * S)), Image.LANCZOS)
    b = np.asarray(big).astype(np.float32); al = b[..., 3:4] / 255.0
    b[..., :3] = np.where(al > 0, b[..., :3] / np.maximum(al, 1e-4), 0)
    return Image.fromarray(np.clip(b, 0, 255).round().astype(np.uint8), 'RGBA')
def row_bg(img, x_left, x_right, y0, y1):
    rows = []
    for y in range(y0, y1):
        s = np.concatenate([img[y, x_left:x_left + 8], img[y, x_right - 8:x_right]], axis=0)
        rows.append(np.median(s, axis=0))
    return np.array(rows)
def ring_base(size_px):
    # supersampled: grey track ring + dark inner disc, transparent outside
    n = size_px * 4; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ro = n / 2.0; ri = ro * (RING['inner_r'] / RING['outer_r'])
    d.ellipse([0, 0, n - 1, n - 1], fill=tuple(COLORS['ring_track']) + (255,))
    d.ellipse([ro - ri, ro - ri, ro + ri, ro + ri], fill=tuple(COLORS['ring_inner']) + (255,))
    return im.resize((size_px, size_px), Image.LANCZOS)
def main(src, out):
    out = out.rstrip('/') + '/'
    os.makedirs(out, exist_ok=True)
    img = load(src)
    meta = {}
    # ---- title: letters + glow inside (860, 72) - (1500, 186), panel colour per row from x 784..792 and 1566..1574 ----
    x0, y0, x1, y1 = 860, 72, 1500, 186
    B = row_bg(img, 784, 1574, y0, y1)[:, None, :].repeat(x1 - x0, axis=1)
    t = unblend(img[y0:y1, x0:x1], B, 0.05); bb = t.getbbox(); t = t.crop(bb)
    box = [int(x0 + bb[0]), int(y0 + bb[1]), int(x0 + bb[2]), int(y0 + bb[3])]
    t = scaled(t); t.save(out + 'T_UI_Report_Title.png')
    meta['T_UI_Report_Title'] = dict(box=box, offset=box[:2], size_px=list(t.size), note='STAGE CLEAR lettering off the panel colour')
    # ---- flame: (1264, 554) - (1314, 608) over the calorie box colour (rows from x 1226..1234 and 1544..1552) ----
    x0, y0, x1, y1 = 1264, 554, 1314, 608
    B = row_bg(img, 1226, 1552, y0, y1)[:, None, :].repeat(x1 - x0, axis=1)
    f = unblend(img[y0:y1, x0:x1], B, 0.06); bb = f.getbbox(); f = f.crop(bb)
    box = [int(x0 + bb[0]), int(y0 + bb[1]), int(x0 + bb[2]), int(y0 + bb[3])]
    f = scaled(f); f.save(out + 'T_UI_Report_Flame.png')
    meta['T_UI_Report_Flame'] = dict(box=box, offset=box[:2], size_px=list(f.size), note='fire icon off the calorie box colour')
    # ---- orange button (800, 732) - (1106, 820) over the panel colour -> caps 26 px + 6 px middle (x 840..846, left of the text) ----
    x0, y0, x1, y1 = 800, 732, 1106, 820
    B = row_bg(img, 784, 1574, y0, y1)[:, None, :].repeat(x1 - x0, axis=1)
    b = np.asarray(unblend(img[y0:y1, x0:x1], B, 0.05)).astype(np.float32)
    a = b[..., 3]; ys = np.where(a.max(axis=1) > 128)[0]; xs = np.where(a.max(axis=0) > 128)[0]
    by0, bx0 = max(ys.min() - 1, 0), max(xs.min() - 1, 0)
    b = b[by0:ys.max() + 2, bx0:xs.max() + 2]
    cap = 26; mid = b[:, 840 - x0 - bx0:840 - x0 - bx0 + 6]
    three = np.concatenate([b[:, :cap], mid, b[:, -cap:]], axis=1)
    bt = scaled(Image.fromarray(three.round().astype(np.uint8), 'RGBA')); bt.save(out + 'T_UI_Report_BtnO.png')
    meta['T_UI_Report_BtnO'] = dict(size_px=list(bt.size), cap=cap / (2 * cap + 6.0),
                                    rect=[int(x0 + bx0), int(y0 + by0), int(x0 + bx0 + b.shape[1]), int(y0 + by0 + b.shape[0])],
                                    note='3-slice: caps %d of %d px keep their size, the middle stretches' % (cap, 2 * cap + 6))
    # ---- ring base (fallback brush, 2 * outer radius on screen) ----
    rp = round(2 * RING['outer_r'] * S)
    ring_base(rp).save(out + 'T_UI_Report_RingBase.png')
    meta['T_UI_Report_RingBase'] = dict(size_px=[rp, rp], note='no-value ring (track + dark inner disc); Play uses M_UI_Ring')
    meta['colors'] = COLORS; meta['ring'] = RING
    json.dump(meta, open(out + '_meta_report.json', 'w'), indent=1)
    print(json.dumps({k: v.get('size_px') for k, v in meta.items() if isinstance(v, dict) and 'size_px' in v}))
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
