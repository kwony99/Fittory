# measure_bg.py - median colours at 7 spots of a card PNG (wall top-left/centre/right, wall middle left/right, floor left/right).
# Used to read the UI team card palette (python3 measure_bg.py T_UI_Squat_Tile.png). Plain python3 + numpy + Pillow.
import sys, numpy as np
from PIL import Image
im = np.array(Image.open(sys.argv[1]).convert('RGB')).astype(int); H, W = im.shape[:2]
def med(fy, fx, r=3):
    y, x = int(fy * H), int(fx * W); return np.median(im[y-r:y+r, x-r:x+r].reshape(-1, 3), 0).astype(int).tolist()
print(sys.argv[1].split('/')[-1], 'TL', med(.12,.15), 'TC', med(.12,.5), 'TR', med(.12,.85), 'ML', med(.5,.12), 'MR', med(.5,.88), 'FL', med(.9,.15), 'FR', med(.9,.85))
