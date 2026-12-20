# make_team_oblique_icon.py - the 훈련소 oblique pictures from the team's oblique pictogram (12/15 오후 4, HANDOFF 70). Pillow.
#   python make_team_oblique_icon.py <project folder>
# User 17:37: "훈련소의 오블리크 사진이 윗몸일으키기 하는 사진 같아. 오블리크의 이미지로 바꿔줘."
# The old T_UI_Ex_Oblique / T_UI_ExSq_Oblique were cut from the 11/24 mockups (a sit-up). The game's oblique is the standing
# oblique crunch (knee up to the same-side elbow) = the team's icon_oblique_right (Docs/UI_Source/GameHUD/source/team_icons/,
# the same picture as the game card T_GH_Card_Oblique_R). Made exactly like the cross crunch pictures (make_team_move_icons.py):
#   T_UI_Ex_Oblique   = the pictogram cut to its outline (add-list row / BP_HomeManager ExIcons)
#   T_UI_ExSq_Oblique = height 2 x 55 (as the cross crunch) centred in a 128 x 128 square (HUD order rows, header, 완료 rows)
# -> Docs/UI_Source/Training/textures/ (imported over the same-name assets by train_order_skip.py 'icons')
import os
import sys
from PIL import Image

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
TEAM = os.path.join(ROOT, 'Docs', 'UI_Source', 'GameHUD', 'source', 'team_icons')
TR = os.path.join(ROOT, 'Docs', 'UI_Source', 'Training', 'textures')
SRC, H = 'icon_oblique_right', 55

im = Image.open(os.path.join(TEAM, SRC + '.png')).convert('RGBA')
cut = im.crop(im.getchannel('A').getbbox())
cut.save(os.path.join(TR, 'T_UI_Ex_Oblique.png'))
big = cut.resize((max(1, int(round(cut.width * 2 * H / cut.height))), 2 * H), Image.LANCZOS)
if big.width > 128:
    big = big.resize((128, max(1, int(round(big.height * 128 / big.width)))), Image.LANCZOS)
sq = Image.new('RGBA', (128, 128), (255, 255, 255, 0))
sq.alpha_composite(big, ((128 - big.width) // 2, (128 - big.height) // 2))
sq.save(os.path.join(TR, 'T_UI_ExSq_Oblique.png'))
print('T_UI_Ex_Oblique', cut.size, 'T_UI_ExSq_Oblique', sq.size, 'figure', big.size)
