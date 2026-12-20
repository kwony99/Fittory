# make_done_tex.py - icons of the 훈련 완료 panel cut from mockup n08 (2026-11-24, phase 6): colour-to-alpha against the panel /
# button colour around each icon, saved at UMG scale (x 1920/1672) like the other cut icons (_meta: src, box, offset, size_px)
#   T_UI_Done_Check (orange circle, the check is the panel showing through), T_UI_Done_Flame, T_UI_Done_Clock (white),
#   T_UI_Done_HomeDark (the dark house on the orange button)
#   python3 make_done_tex.py  ->  x/out/<name>.png + entries in x/out/_meta.json and x/meta_done.json
import json, numpy as np
from PIL import Image
S = 1920 / 1672
A = np.asarray(Image.open('n08_complete.png').convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(np.float64)
ICONS = {'T_UI_Done_Check': (975, 72, 1061, 156), 'T_UI_Done_Flame': (835, 199, 905, 288), 'T_UI_Done_Clock': (1246, 206, 1320, 280),
         'T_UI_Done_HomeDark': (1042, 774, 1103, 829)}
PAD = 3
def color_to_alpha(px, bg):
    # smallest alpha with px = a*F + (1-a)*bg, F in [0, 255] (GIMP colour to alpha), then F
    d = px - bg
    up = np.where(d > 0, d / np.maximum(255.0 - bg, 1e-3), 0)
    dn = np.where(d < 0, -d / np.maximum(bg, 1e-3), 0)
    a = np.clip(np.maximum(up, dn).max(-1), 0, 1)
    F = bg + d / np.maximum(a, 1e-3)[..., None]
    return np.clip(F, 0, 255), a
meta_all = json.load(open('x/out/_meta.json'))
meta = {}
for name, (x0, y0, x1, y1) in ICONS.items():
    X0, Y0, X1, Y1 = x0 - PAD, y0 - PAD, x1 + PAD, y1 + PAD
    crop = A[Y0:Y1, X0:X1]
    if name == 'T_UI_Done_HomeDark':
        # the button's orange changes from top to bottom: background per row = median of the 3 px at both ends
        bg = np.repeat(np.median(np.concatenate([crop[:, :3], crop[:, -3:]], 1), 1)[:, None, :], crop.shape[1], 1)
    else:
        edge = np.concatenate([crop[:2].reshape(-1, 3), crop[-2:].reshape(-1, 3), crop[:, :2].reshape(-1, 3), crop[:, -2:].reshape(-1, 3)])
        bg = np.broadcast_to(np.median(edge, 0), crop.shape)
    F, al = color_to_alpha(crop, bg)
    if name == 'T_UI_Done_HomeDark':
        # dark on orange: only "darker than the button" counts (the orange's own noise is not the icon)
        al = np.clip(((bg - crop) / np.maximum(bg, 1e-3)).max(-1), 0, 1)
        F = np.clip(bg - (bg - crop) / np.maximum(al, 1e-3)[..., None], 0, 255)
    al[al < (0.14 if name == 'T_UI_Done_HomeDark' else 0.04)] = 0      # the button orange is noisy
    img = Image.fromarray(np.dstack([F, al * 255]).round().astype(np.uint8), 'RGBA')
    w, h = round((X1 - X0) * S), round((Y1 - Y0) * S)
    img = img.resize((w, h), Image.LANCZOS)
    img.save('x/out/%s.png' % name)
    meta[name] = {'src': 'n08_complete.png', 'box': [X0, Y0, X1, Y1], 'offset': [X0, Y0], 'size_px': [w, h]}
    print(name, (w, h), 'alpha>0.5 px', int((al > 0.5).sum()))
meta_all.update(meta)
json.dump(meta_all, open('x/out/_meta.json', 'w'), indent=1)
json.dump(meta, open('x/meta_done.json', 'w'), indent=1)
