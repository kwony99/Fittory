# !! 12/07: replaced by make_team_move_icons.py (cards = the team's pictograms, demos flipped to the file-name side). Do not run
#    this one again - it would put the 12/06 'figure's own side' pictures back (HANDOFF.md 40).
# make_oblique_sides.py - left / right oblique pictures (12/06, HANDOFF.md 35-3). Computer Python (Pillow).
#   python tools/make_oblique_sides.py <Docs/UI_Source/GameHUD folder>
# textures/T_GH_Card_Oblique.png (card icon) and T_GH_Demo_Oblique.png (exercise panel demo) = the UI team's picture: the figure faces
# us and lifts the knee on the screen's LEFT = its own RIGHT knee. The user reads the figure's own side (12/06 15:47: the first
# version, which followed the mirror camera preview, was "all reversed"), so
#   T_GH_Card_Oblique_R.png / T_GH_Demo_Oblique_R.png = the same picture   (right oblique: the figure's right knee)
#   T_GH_Card_Oblique_L.png / T_GH_Demo_Oblique_L.png = mirrored left-right (left oblique: the figure's left knee)
import sys, os
from PIL import Image, ImageOps
D = os.path.join(sys.argv[1] if len(sys.argv) > 1 else '.', 'textures')
for name in ('T_GH_Card_Oblique', 'T_GH_Demo_Oblique'):
    im = Image.open(os.path.join(D, name + '.png'))
    im.save(os.path.join(D, name + '_R.png'))
    ImageOps.mirror(im).save(os.path.join(D, name + '_L.png'))
    print(name, im.size, im.mode)
