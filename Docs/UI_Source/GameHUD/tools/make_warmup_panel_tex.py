# make_warmup_panel_tex.py - pictures for the tutorial warm-up in the exercise panel (12/03 evening, HANDOFF 28). Runs outside Unreal.
#   T_GH_Demo_HipCircle  338 x 450 (3:4, the size of T_GH_Demo_Squat / T_GH_Demo_Oblique): the hip-circle card made on 11/23
#                        (Docs/UI_Source/WarmupCard/T_UI_Warmup_Hip_Circle_Tile.png, HANDOFF 17) cut to 3:4 inside its outline
#                        (x 254..1000, y 131..1126 of 1254 x 1254: the outline is at 113..1139 / 126..1131, the rounded corners stay outside)
#   T_GH_Icon_HipCircle  128 x 128: the white hip-circle card icon (textures/T_GH_Card_HipCircle.png, 114 x 102) painted the yellow of
#                        the UI team's panel icons (T_UI_Icon_Oblique / _Squat, about (241, 201, 45), lighter at the top), centered
#   python3 make_warmup_panel_tex.py   (from Docs/UI_Source/GameHUD/tools; writes ../textures/ and adds the two to ../textures/_meta.json)
import os, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
TEX = os.path.join(ROOT, 'textures')
CARD = os.path.join(os.path.dirname(ROOT), 'WarmupCard', 'T_UI_Warmup_Hip_Circle_Tile.png')
BOX = (254, 131, 1000, 1126)
tile = Image.open(CARD).convert('RGBA')
demo = tile.crop(BOX).convert('RGB').resize((338, 450), Image.LANCZOS).convert('RGBA')
demo.save(os.path.join(TEX, 'T_GH_Demo_HipCircle.png'))
white = Image.open(os.path.join(TEX, 'T_GH_Card_HipCircle.png')).convert('RGBA')
a = np.asarray(white).astype(np.float32)
h, w = a.shape[:2]
t = np.linspace(0.0, 1.0, h)[:, None]
top, bot = np.array([255, 216, 70], np.float32), np.array([233, 186, 36], np.float32)
rgb = (top * (1 - t[..., None]) + bot * t[..., None]) * np.ones((h, w, 1), np.float32)
lum = a[..., :3].mean(2, keepdims=True) / 255.0            # the white icon is white on transparent: keep its alpha, shade a little by lum
out = np.concatenate([rgb * (0.55 + 0.45 * lum), a[..., 3:4]], 2)
fig = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
icon = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
icon.alpha_composite(fig, ((128 - w) // 2, (128 - h) // 2))
icon.save(os.path.join(TEX, 'T_GH_Icon_HipCircle.png'))
mp = os.path.join(TEX, '_meta.json')
meta = json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else {}
meta['T_GH_Demo_HipCircle'] = {'src': '../WarmupCard/T_UI_Warmup_Hip_Circle_Tile.png', 'box': list(BOX), 'offset': None, 'size_px': [338, 450]}
meta['T_GH_Icon_HipCircle'] = {'src': 'textures/T_GH_Card_HipCircle.png (yellow)', 'box': None, 'offset': None, 'size_px': [128, 128]}
json.dump(meta, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', demo.size, icon.size)
