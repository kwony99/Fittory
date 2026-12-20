# make_shadow_tex.py - Shadow's locker pictures (2026-12-08, HANDOFF 41), same cut-out as make_locker2_tex.py
#  T_UI_SkinHead_Shadow  skin card portrait 475x384 (card 276x223 mockup px), the same crop box as the bunny skin cards
#  T_UI_CharHead_Shadow  left 'character' card 295x326 (the 2nd card, 171x189 mockup px): 2.8 capture px per mockup px
#                        (the bunny's card uses 2.55: Shadow's hood ears sit higher, so a bit smaller keeps ears + chin above the name strip)
#  from build_locker_shadow.py 'thumb' = thumb_Shadow_card_ldr/hdr.png (skin_thumbs.py '_card' camera)
# python3 make_shadow_tex.py <capture folder> <out folder>
import sys, os, json, numpy as np
from PIL import Image
CAP = sys.argv[1]; OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
S = 1920 / 1672
def cutout():
    ldr = np.asarray(Image.open(CAP + 'thumb_Shadow_card_ldr.png').convert('RGB')).astype(np.float32) / 255
    hdr = np.asarray(Image.open(CAP + 'thumb_Shadow_card_hdr.png').convert('RGBA')).astype(np.float32)
    a = np.clip(1 - hdr[..., 3] / 255, 0, 1); a = np.where(a < 0.02, 0, a)
    rgb = np.clip(ldr / np.maximum(a[..., None], 1e-3), 0, 1) * (a[..., None] > 0)
    return rgb, a
def resize_rgba(rgb, a, box, size):
    x0, y0, x1, y1 = box
    pm = np.dstack([rgb * a[..., None], a]) * 255
    im = Image.fromarray(np.clip(pm, 0, 255).astype(np.uint8), 'RGBA')
    im = im.transform(size, Image.EXTENT, (x0, y0, x1, y1), Image.BICUBIC)
    big = np.asarray(im).astype(np.float32)
    al = big[..., 3:4]
    big[..., :3] = np.where(al > 0.5, big[..., :3] * 255 / np.maximum(al, 1e-3), 0)
    return Image.fromarray(np.clip(big, 0, 255).astype(np.uint8), 'RGBA')
SKIN_BOX = (143.1, 256.9, 846.9, 825.6)            # = make_locker2_tex.py
K = 2.8
CHAR_BOX = (495 - 171 * K / 2, 305.0, 495 + 171 * K / 2, 305.0 + 189 * K)
rgb, a = cutout()
meta = {}
for name, box, size in [('T_UI_SkinHead_Shadow', SKIN_BOX, (int(round(276 * S * 1.5)), int(round(223 * S * 1.5)))),
                        ('T_UI_CharHead_Shadow', CHAR_BOX, (int(round(171 * S * 1.5)), int(round(189 * S * 1.5))))]:
    im = resize_rgba(rgb, a, box, size)
    im.save(OUT + name + '.png'); meta[name] = {'size_px': list(im.size), 'box': [round(v, 1) for v in box]}
    print(name, im.size)
json.dump(meta, open(OUT + '_meta_shadow.json', 'w'), indent=1)
