# make_record_tex.py - the 훈련 기록 popup's close X cut from mockup n09 (2026-11-24, phase 6): colour to alpha against the panel,
# saved at UMG scale like the other cut icons -> x/out/T_UI_Rec_Close.png + _meta entries (x/out/_meta.json, x/meta_record.json)
import json, numpy as np
from PIL import Image
S = 1920 / 1672
A = np.asarray(Image.open('n09_record.png').convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(np.float64)
ICONS = {'T_UI_Rec_Close': (1439, 180, 1465, 206)}
PAD = 3
meta_all = json.load(open('x/out/_meta.json')); meta = {}
for name, (x0, y0, x1, y1) in ICONS.items():
    X0, Y0, X1, Y1 = x0 - PAD, y0 - PAD, x1 + PAD, y1 + PAD
    crop = A[Y0:Y1, X0:X1]
    edge = np.concatenate([crop[:2].reshape(-1, 3), crop[-2:].reshape(-1, 3), crop[:, :2].reshape(-1, 3), crop[:, -2:].reshape(-1, 3)])
    bg = np.median(edge, 0)
    al = np.clip(((crop - bg) / np.maximum(255.0 - bg, 1e-3)).max(-1), 0, 1); al[al < 0.05] = 0
    F = np.clip(bg + (crop - bg) / np.maximum(al, 1e-3)[..., None], 0, 255)
    w, h = round((X1 - X0) * S), round((Y1 - Y0) * S)
    Image.fromarray(np.dstack([F, al * 255]).round().astype(np.uint8), 'RGBA').resize((w, h), Image.LANCZOS).save('x/out/%s.png' % name)
    meta[name] = {'src': 'n09_record.png', 'box': [X0, Y0, X1, Y1], 'offset': [X0, Y0], 'size_px': [w, h]}
    print(name, (w, h))
meta_all.update(meta)
json.dump(meta_all, open('x/out/_meta.json', 'w'), indent=1); json.dump(meta, open('x/meta_record.json', 'w'), indent=1)
