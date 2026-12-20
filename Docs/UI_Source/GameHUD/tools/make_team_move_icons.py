# make_team_move_icons.py - exercise pictures from the team's pictograms (12/07, HANDOFF.md 40). Computer Python (Pillow).
#   python tools/make_team_move_icons.py <project folder> [<folder with the team's icon_*.png>]
# The team's 5 pictograms (128 x 128, white figure on transparent) are kept as they came in
# Docs/UI_Source/GameHUD/source/team_icons/ (copied there when a second folder is given). From them:
#   action card icons (WBP_Subtitle CardIconFor, card pictures are drawn at their own size, height 102 like the others):
#     T_GH_Card_SideLunge   <- icon_side_lunge_right   (boss laser card "사이드 런지로 피하기" + part card "가운데 줄로 이동")
#     T_GH_Card_CrossCrunch <- icon_cross_crunch       (boss attack card "크로스 크런치로 펀치")
#     T_GH_Card_Oblique_L / _R <- icon_oblique_left / icon_oblique_right   (user 12/07 02:02: the team's oblique pictures,
#        side = the file name = the raised knee's side in the picture = what the mirror camera shows of you)
#   each = the pictogram cut to its own outline (alpha bounding box) and scaled evenly to height 102 (never stretched)
#   training pictures (Docs/UI_Source/Training/textures):
#     T_UI_Ex_SideLunge / T_UI_Ex_CrossCrunch = the pictogram cut to its outline (size kept)
#     T_UI_ExSq_SideLunge / T_UI_ExSq_CrossCrunch = like make_hud_tex.py: height 2 x h (h = side lunge 50, cross crunch 55
#        mockup px), centred in a 128 x 128 square
#   tutorial oblique practice panel (same side rule as the cards, Claude 12/07): the UI team's T_GH_Demo_Oblique.png lifts
#     the knee on the screen's LEFT, so it is now T_GH_Demo_Oblique_L.png and its mirror image is T_GH_Demo_Oblique_R.png
#     (12/06 make_oblique_sides.py had them the other way round - do not run that one again)
#   preview/team_move_icons.png = the new pictures on the card colour + old / new oblique cards and demos side by side
import os
import shutil
import sys
from PIL import Image, ImageDraw, ImageOps

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
GH = os.path.join(ROOT, 'Docs', 'UI_Source', 'GameHUD')
TR = os.path.join(ROOT, 'Docs', 'UI_Source', 'Training', 'textures')
TEAM = os.path.join(GH, 'source', 'team_icons')
NAMES = ('icon_cross_crunch', 'icon_oblique_left', 'icon_oblique_right', 'icon_side_lunge_left', 'icon_side_lunge_right')
CARD_H = 102
CARDS = {'T_GH_Card_SideLunge': 'icon_side_lunge_right', 'T_GH_Card_CrossCrunch': 'icon_cross_crunch',
         'T_GH_Card_Oblique_L': 'icon_oblique_left', 'T_GH_Card_Oblique_R': 'icon_oblique_right'}
EX = {'SideLunge': ('icon_side_lunge_right', 50), 'CrossCrunch': ('icon_cross_crunch', 55)}

if len(sys.argv) > 2:
    os.makedirs(TEAM, exist_ok=True)
    for n in NAMES:
        shutil.copyfile(os.path.join(sys.argv[2], n + '.png'), os.path.join(TEAM, n + '.png'))


def team(name):
    im = Image.open(os.path.join(TEAM, name + '.png')).convert('RGBA')
    return im.crop(im.getchannel('A').getbbox())


def to_height(im, h):
    w = max(1, int(round(im.width * h / im.height)))
    return im.resize((w, h), Image.LANCZOS)


old = {k: Image.open(os.path.join(GH, 'textures', k + '.png')).convert('RGBA')
       for k in ('T_GH_Card_Oblique_L', 'T_GH_Card_Oblique_R', 'T_GH_Demo_Oblique_L', 'T_GH_Demo_Oblique_R')}
made = {}
for out, src in CARDS.items():
    made[out] = to_height(team(src), CARD_H)
    made[out].save(os.path.join(GH, 'textures', out + '.png'))
for ex, (src, h) in EX.items():
    cut = team(src)
    made['T_UI_Ex_' + ex] = cut
    cut.save(os.path.join(TR, 'T_UI_Ex_%s.png' % ex))
    big = to_height(cut, 2 * h)
    if big.width > 128:
        big = big.resize((128, max(1, int(round(big.height * 128 / big.width)))), Image.LANCZOS)
    sq = Image.new('RGBA', (128, 128), (255, 255, 255, 0))
    sq.alpha_composite(big, ((128 - big.width) // 2, (128 - big.height) // 2))
    made['T_UI_ExSq_' + ex] = sq
    sq.save(os.path.join(TR, 'T_UI_ExSq_%s.png' % ex))
demo = Image.open(os.path.join(GH, 'textures', 'T_GH_Demo_Oblique.png')).convert('RGBA')
made['T_GH_Demo_Oblique_L'] = demo
made['T_GH_Demo_Oblique_R'] = ImageOps.mirror(demo)
made['T_GH_Demo_Oblique_L'].save(os.path.join(GH, 'textures', 'T_GH_Demo_Oblique_L.png'))
made['T_GH_Demo_Oblique_R'].save(os.path.join(GH, 'textures', 'T_GH_Demo_Oblique_R.png'))

# ---- preview ----
NAVY = (18, 38, 66, 255)
rows = [('new', [made[k] for k in ('T_GH_Card_SideLunge', 'T_GH_Card_CrossCrunch', 'T_GH_Card_Oblique_L', 'T_GH_Card_Oblique_R',
                                    'T_UI_Ex_SideLunge', 'T_UI_Ex_CrossCrunch', 'T_UI_ExSq_SideLunge', 'T_UI_ExSq_CrossCrunch')]),
        ('cards old L R / new L R', [old['T_GH_Card_Oblique_L'], old['T_GH_Card_Oblique_R'], made['T_GH_Card_Oblique_L'],
                                     made['T_GH_Card_Oblique_R']]),
        ('demo old L R / new L R', [to_height(old['T_GH_Demo_Oblique_L'], 180), to_height(old['T_GH_Demo_Oblique_R'], 180),
                                    to_height(made['T_GH_Demo_Oblique_L'], 180), to_height(made['T_GH_Demo_Oblique_R'], 180)])]
W = 40 + max(sum(im.width + 30 for im in r) for _, r in rows)
H = 30 + sum(max(im.height for im in r) + 50 for _, r in rows)
pv = Image.new('RGBA', (W, H), NAVY)
d = ImageDraw.Draw(pv)
y = 20
for label, r in rows:
    d.text((20, y), label, fill=(255, 210, 120, 255))
    x, y = 20, y + 18
    for im in r:
        d.rectangle((x - 2, y - 2, x + im.width + 1, y + im.height + 1), outline=(80, 110, 150, 255))
        pv.alpha_composite(im, (x, y))
        x += im.width + 30
    y += max(im.height for im in r) + 32
os.makedirs(os.path.join(GH, 'preview'), exist_ok=True)
pv.convert('RGB').save(os.path.join(GH, 'preview', 'team_move_icons.png'))
for k, im in sorted(made.items()):
    print(k, im.size)
