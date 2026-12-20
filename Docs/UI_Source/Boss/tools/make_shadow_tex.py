# make_shadow_tex.py - temporary pictures for the Shadow beats of the boss fight (12/03 night, HANDOFF.md 29). Python 3 + Pillow.
#   python make_shadow_tex.py <Docs/UI_Source/Boss folder>      (writes into its textures/ folder)
# Both are TEMPORARY until the art team sends the real ones (HANDOFF.md 29 "팀에 부탁할 것"):
#   textures/T_FX_ShadowEye.png  128 x 128  one glowing round eye in the dark (white-yellow core radius 17, warm glow to 40,
#                                faint halo to 62, alpha) -> /Game/_Jelly/FX/T_FX_ShadowEye (M_FX_ShadowEye, additive)
#   textures/T_FX_DroneXEye.png  128 x 128  a cartoon "X" for the knocked-out drone's eye lenses (light red core 19 wide,
#                                dark red rim 30 wide, round ends 24 px from the edges, alpha) -> /Game/_Jelly/FX/T_FX_DroneXEye
# The vent meshes are not pictures: build_shadow.py makes SM_Vent_Frame / SM_Vent_Grill with Geometry Script in the editor.
import os, sys, math
from PIL import Image, ImageDraw
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
TEX = os.path.join(OUT, 'textures')
os.makedirs(TEX, exist_ok=True)

def eye_png(path):
    n = 128; c = (n - 1) / 2.0
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); px = im.load()
    for y in range(n):
        for x in range(n):
            r = math.hypot(x - c, y - c)
            core = max(0.0, min(1.0, (17.0 - r) / 3.0))                      # hard-ish core, radius 17
            glow = max(0.0, 1.0 - r / 40.0) ** 2.2                           # inner glow to 40
            halo = max(0.0, 1.0 - r / 62.0) ** 3.0 * 0.35                    # faint halo to 62
            a = min(1.0, core + glow * 0.85 + halo)
            gg = int(232 * (1 - core) + 255 * core)                          # white core -> warm yellow glow
            bb = int(120 * (1 - core) + 236 * core)
            px[x, y] = (255, gg, bb, int(round(a * 255)))
    im.save(path)

def xeye_png(path):
    n = 128; s = 4                     # draw 4x then shrink (smooth edges)
    big = Image.new('RGBA', (n * s, n * s), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    m = 24 * s; w_rim = 30 * s; w_core = 19 * s
    ends = ((m, m), (n * s - m, n * s - m), (n * s - m, m), (m, n * s - m))
    strokes = ((ends[0], ends[1]), (ends[2], ends[3]))
    for col, wd in (((110, 0, 6, 255), w_rim), ((255, 92, 80, 255), w_core)):   # all of the dark rim first, then the light core
        for a, b in strokes:
            d.line([a, b], fill=col, width=wd)
        for (x, y) in ends:                                                      # round stroke ends
            d.ellipse((x - wd // 2, y - wd // 2, x + wd // 2, y + wd // 2), fill=col)
    big.resize((n, n), Image.LANCZOS).save(path)

eye_png(os.path.join(TEX, 'T_FX_ShadowEye.png'))
xeye_png(os.path.join(TEX, 'T_FX_DroneXEye.png'))
print('written to', TEX)
