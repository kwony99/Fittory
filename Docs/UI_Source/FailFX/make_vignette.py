# T_UI_Damage_Vignette.png 만드는 스크립트 (챌린지 실패 때 화면 가장자리 빨간 깜빡임용)
# 실행: python make_vignette.py  →  같은 폴더에 1280x720 PNG 생성
# 가운데는 완전 투명, 가장자리로 갈수록 빨갛고 진해짐. 언리얼에서는 화면 전체로 늘려서 씀.
import numpy as np
from PIL import Image

W, H = 1280, 720
P = 4.0            # 모양: 2 = 타원, 클수록 네모에 가까움
START = 0.74       # 이 거리(가운데 0, 가장자리 1)부터 빨개지기 시작
MAX_ALPHA = 0.8    # 가장자리 최대 불투명도

y, x = np.mgrid[0:H, 0:W].astype(np.float32)
nx = (x - (W - 1) / 2) / ((W - 1) / 2)
ny = (y - (H - 1) / 2) / ((H - 1) / 2)
d = (np.abs(nx) ** P + np.abs(ny) ** P) ** (1 / P)


def smooth(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


t = smooth(START, 1.0, d)
a = t ** 1.4 * MAX_ALPHA
r = 185 + 70 * t
g = 12 + 20 * t
b = 14 + 12 * t
img = np.dstack([r, g, b, a * 255]).clip(0, 255).astype(np.uint8)
Image.fromarray(img, 'RGBA').save('T_UI_Damage_Vignette.png')
print('saved T_UI_Damage_Vignette.png')
