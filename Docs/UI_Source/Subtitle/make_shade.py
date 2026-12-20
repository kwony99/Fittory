# T_UI_SubtitleShade.png 만드는 스크립트 (화면 아래 자막 뒤 어둠)
# 실행: python make_shade.py  →  같은 폴더에 8x256 PNG 생성
# 색은 전부 검정, 위(투명)에서 아래(MAX_ALPHA)로 갈수록 진해짐. 언리얼에서는 화면 가로 전체 × 높이 300으로 늘려서 씀.
import numpy as np
from PIL import Image

W, H = 8, 256
MAX_ALPHA = 0.70   # 맨 아래 불투명도
CURVE = 1.7        # 클수록 위쪽이 더 오래 투명함

y = np.arange(H, dtype=np.float64)
a = np.round(255 * MAX_ALPHA * (y / (H - 1)) ** CURVE).astype(np.uint8)
img = np.zeros((H, W, 4), dtype=np.uint8)
img[:, :, 3] = a[:, None]
Image.fromarray(img, 'RGBA').save('T_UI_SubtitleShade.png')
print('saved T_UI_SubtitleShade.png')
