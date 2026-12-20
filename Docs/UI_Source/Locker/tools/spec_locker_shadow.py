# spec_locker_shadow.py - Shadow in the locker layout (2026-12-08, HANDOFF 41): patches spec_WBP_Locker.json in place (runs again safely)
#  CharPanel: the 2nd card (was the grey cat + lock) shows Shadow: ShadowCardHead (T_UI_CharHead_Shadow) + name strip "섀도우" + a small
#             lock (not playable yet) + ShadowCardFrame (orange, shown while he is previewed); CatSil / CatLock hidden.
#             Btn_CharBunny / Btn_CharShadow = clear buttons over the two cards. BunnyCardFrame becomes a variable (hidden while
#             Shadow is previewed).
#  SkinPanel: ShadowSkin = one card ("기본", T_UI_SkinHead_Shadow) at the first card's place, hidden until Shadow is previewed
#             (the bunny's SkinScroll is hidden then).
#  NamePlate: NameText / LevelText become variables (the graph writes "섀도우" / "곧 공개").
# python3 spec_locker_shadow.py <spec_WBP_Locker.json>
import sys, json
path = sys.argv[1]
d = json.load(open(path, encoding='utf-8'))
els = d['els']
names = {e['name']: e for e in els}
for nm in ('BunnyCardFrame', 'NameText', 'LevelText'):
    names[nm]['var'] = True
for nm in ('CatSil', 'CatLock'):
    names[nm]['vis'] = False
CARD = [46.5, 438.5, 217.5, 627.5]           # CatCardBg
SK = [1062, 204, 1338, 427]                  # Btn_Card0
NEW = [
    {'type': 'img', 'name': 'ShadowCardHead', 'tex': 'T_UI_CharHead_Shadow', 'rect': CARD, 'tint': None, 'parent': 'CharPanel', 'anchor': None, 'tex_px': [295, 326]},
    {'type': 'box', 'name': 'ShadowCardStrip', 'rect': [46.5, 580.0, 217.5, 627.5], 'fill': [23, 59, 76, 0.96], 'outline': None, 'ow': 1.5, 'radii': [0, 0, 12, 12], 'parent': 'CharPanel', 'anchor': None},
    {'type': 'text', 'name': 'ShadowCardName', 's': '섀도우', 'weight': 'Bold', 'px': 23.5, 'color': [255, 255, 255, 1.0], 'pos': [132.0, 582.0], 'align': 'C', 'lh': 35, 'adv': 64.9, 'parent': 'CharPanel', 'shadow': None, 'anchor': None, 'var': False},
    {'type': 'img', 'name': 'ShadowCardLock', 'tex': 'T_UI_Icon_Lock2', 'rect': [184.0, 446.0, 208.0, 475.0], 'tint': None, 'parent': 'CharPanel', 'anchor': None, 'tex_px': [102, 123]},
    {'type': 'box', 'name': 'ShadowCardFrame', 'rect': CARD, 'fill': [0, 0, 0, 0.0], 'outline': [247, 160, 30, 1.0], 'ow': 3.5, 'radii': [12, 12, 12, 12], 'parent': 'CharPanel', 'anchor': None, 'var': True, 'vis': False},
    {'type': 'button', 'name': 'Btn_CharBunny', 'rect': [46.5, 214.5, 215.5, 427.5], 'style': 'none', 'rad': 12, 'fill': None, 'outline': None, 'ow': 1.5, 'parent': 'CharPanel', 'anchor': None},
    {'type': 'button', 'name': 'Btn_CharShadow', 'rect': CARD, 'style': 'none', 'rad': 12, 'fill': None, 'outline': None, 'ow': 1.5, 'parent': 'CharPanel', 'anchor': None},
    {'type': 'group', 'name': 'ShadowSkin', 'rect': SK, 'anchor': [0, 0], 'parent': 'SkinPanel', 'stretch_x': False, 'vis': False, 'stretch_xy': False, 'var': True},
    {'type': 'img', 'name': 'ShadowSkinBg', 'tex': 'T_UI_SkinCard_Navy', 'rect': SK, 'tint': None, 'parent': 'ShadowSkin', 'anchor': None, 'tex_px': [475, 384]},
    {'type': 'box', 'name': 'ShadowSkinSel', 'rect': SK, 'fill': [82, 43, 5, 1.0], 'outline': None, 'ow': 1.5, 'radii': [12, 12, 12, 12], 'parent': 'ShadowSkin', 'anchor': None},
    {'type': 'img', 'name': 'ShadowSkinPic', 'tex': 'T_UI_SkinHead_Shadow', 'rect': SK, 'tint': None, 'parent': 'ShadowSkin', 'anchor': None, 'tex_px': [475, 384]},
    {'type': 'box', 'name': 'ShadowSkinStrip', 'rect': [1063.6, 381, 1336.4, 425.4], 'fill': [23, 59, 76, 1.0], 'outline': None, 'ow': 1.5, 'radii': [0, 0, 10.5, 10.5], 'parent': 'ShadowSkin', 'anchor': None},
    {'type': 'box', 'name': 'ShadowSkinStripLine', 'rect': [1063.6, 380.5, 1336.4, 382], 'fill': [63, 102, 118, 1.0], 'outline': None, 'ow': 1.5, 'radii': [0, 0, 0, 0], 'parent': 'ShadowSkin', 'anchor': None},
    {'type': 'text', 'name': 'ShadowSkinName', 's': '기본', 'weight': 'Bold', 'px': 25.5, 'color': [255, 255, 255, 1.0], 'pos': [1199.953125, 382.5], 'align': 'C', 'lh': 38, 'adv': 46.90625, 'parent': 'ShadowSkin', 'shadow': None, 'anchor': None, 'var': False},
    {'type': 'box', 'name': 'ShadowSkinFrame', 'rect': SK, 'fill': [0, 0, 0, 0.0], 'outline': [247, 160, 30, 1.0], 'ow': 3.5, 'radii': [12, 12, 12, 12], 'parent': 'ShadowSkin', 'anchor': None},
]
added = 0
for e in NEW:
    if e['name'] in names:
        names[e['name']].clear(); names[e['name']].update(e)     # same place in the list, new values
    else:
        els.append(e); added += 1
d.setdefault('tex_sizes', {}).update({'T_UI_CharHead_Shadow': [295, 326], 'T_UI_SkinHead_Shadow': [475, 384]})
json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)   # same layout as spec_locker2.py writes
print('added', added, 'updated', len(NEW) - added, 'elements now', len(els))
