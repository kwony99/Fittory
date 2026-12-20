# spec_clear.py - WBP_StageClear2 (stage clear panel, the user's mockup 11/27, HANDOFF 20)
# Needs uispec.py + textmeasure.py (Docs/UI_Source/Home/tools), x/clear_tex/ (make_clear_tex.py), x/clear_mockup.png
#   python3 spec_clear.py [build|empty]
#     build -> x/spec_WBP_StageClear2.json + x/prev_clear_build.png (mockup / spec / 50 % blend) + UI score (PASS < 16)
#     empty -> the failing start: the mockup's scene with the panel area filled, no UI (must FAIL)
# Layout (mockup px 1672 x 941, measured from the mockup with the pixel scans in HANDOFF 20-2):
#   Panel (781, 121) - (1578, 756) navy, light rim, radius 22 · title picture "STAGE CLEAR" · "무사히 통과했어요!" ·
#   lines + "운동 기록" · 3 columns (name / "n회", thin separators) · calorie bar (flame | "예상 소모 칼로리" ... "n kcal" gold) ·
#   Btn_Home (orange, "홈으로") · Btn_Retry (navy, rim, "다시 플레이") · BunnyLine (dark band + "버니:" + line) under the screen centre
# The mockup's third column "버피" is 점프 스쿼트 here (the stage has no burpee); the numbers are the graph's (start: 0회).
import json, sys
import numpy as np
from PIL import Image
from uispec import *
from textmeasure import fit_px
PANEL = (781, 121, 1578, 756)
PANEL_FILL = (2, 23, 41); PANEL_RIM = (160, 178, 205)
LINE = (150, 175, 210); SEP = (150, 165, 190)
BAR = (832.5, 527.5, 1530.5, 603.0); BAR_FILL = (27, 58, 87); BAR_RIM = (110, 135, 165)
GOLD = (248, 208, 92); DARKBTN = (40, 24, 6); NAME_Y = (252, 208, 52)
BTN_HOME = (833, 633, 1185, 714); BTN_RETRY = (1202, 633, 1530, 714)
COLS = [(943.0, '스쿼트', 'Squat'), (1187.0, '옆구리 스트레칭', 'Stretch'), (1426.0, '점프 스쿼트', 'Jump')]
INK = {'sub': (976, 287, 1378, 333), 'rec': (1119, 364, 1238, 390), 'label': (908, 416, 982, 441), 'value': (899, 458, 987, 497),
       'kcal_label': (980, 551, 1206, 581), 'kcal_value': (1288, 546, 1470, 584), 'home': (953, 655, 1070, 694),
       'retry': (1285, 657, 1456, 690), 'name': (574, 855, 629, 880), 'line': (642, 855, 1099, 880)}
META = json.load(open('x/clear_tex/_meta_clear.json'))
def px(key, s, w):
    b = INK[key]; return round(float(fit_px(s, w, b[3] - b[1], b[2] - b[0])[1]) * 2) / 2
def mid(key):
    b = INK[key]; return (b[1] + b[3]) / 2.0
def build(values=('0회', '0회', '0회'), kcal='0 kcal'):
    s = Screen('WBP_StageClear2', 'clear_mockup.png')
    s.group('Panel', PANEL)
    s.box('PanelBg', PANEL, PANEL_FILL, outline=PANEL_RIM, ow=1.8, rad=22, parent='Panel', alpha=0.97, oalpha=0.85)
    tb = META['T_UI_Clear_Title']['box']
    s.img('Title', 'T_UI_Clear_Title', rect=tb, parent='Panel')
    s.text('SubText', '무사히 통과했어요!', 'Black', px('sub', '무사히 통과했어요!', 'Black'), WHITE, at=((INK['sub'][0] + INK['sub'][2]) / 2.0, mid('sub')), align='C', parent='Panel')
    s.line('RecLineL', (839, 378, 1092, 380.5), LINE, parent='Panel')
    s.line('RecLineR', (1270, 378, 1521, 380.5), LINE, parent='Panel')
    s.text('RecLabel', '운동 기록', 'Medium', px('rec', '운동 기록', 'Medium'), (214, 224, 238), at=(1178.5, mid('rec')), align='C', parent='Panel')
    lp = px('label', '스쿼트', 'Medium'); vp = px('value', '12회', 'Black')
    for k, (cx, nm, key) in enumerate(COLS):
        s.text('Col%dName' % k, nm, 'Medium', lp, WHITE, at=(cx, mid('label')), align='C', parent='Panel')
        s.text(key + 'Text', values[k], 'Black', vp, WHITE, at=(cx, mid('value')), align='C', parent='Panel', var=True)
    s.line('ColSep1', (1050, 417, 1052, 492), SEP, parent='Panel', alpha=0.75)
    s.line('ColSep2', (1320, 417, 1322, 492), SEP, parent='Panel', alpha=0.75)
    s.box('KcalBar', BAR, BAR_FILL, outline=BAR_RIM, ow=1.6, rad=16, parent='Panel')
    fb = META['T_UI_Clear_Flame']['box']
    s.img('KcalIcon', 'T_UI_Clear_Flame', rect=fb, parent='Panel')
    s.line('KcalSep', (951, 550, 953, 584), (200, 215, 230), parent='Panel')
    s.text('KcalLabel', '예상 소모 칼로리', 'Medium', px('kcal_label', '예상 소모 칼로리', 'Medium'), WHITE, at=(INK['kcal_label'][0], mid('kcal_label')), parent='Panel')
    s.text('KcalText', kcal, 'Black', px('kcal_value', '24 kcal', 'Black'), GOLD, at=(INK['kcal_value'][2], mid('kcal_value')), align='R', parent='Panel', var=True)
    bo = META['T_UI_Clear_BtnO']
    s.btn('Btn_Home', bo['rect'], style='tex3', rad=16, parent='Panel', tex9='T_UI_Clear_BtnO', cap=bo['cap'])
    s.text('HomeText', '홈으로', 'Black', px('home', '홈으로', 'Black'), DARKBTN, at=((BTN_HOME[0] + BTN_HOME[2]) / 2.0, mid('home')), align='C', parent='Btn_Home')
    s.btn('Btn_Retry', BTN_RETRY, style='box', rad=16, parent='Panel', fill=(29, 61, 90), outline=(100, 125, 160), ow=1.6,
          hfill=(44, 82, 117), houtline=(150, 175, 210), pfill=(22, 48, 72))
    s.text('RetryText', '다시 플레이', 'Black', px('retry', '다시 플레이', 'Black'), WHITE, at=((BTN_RETRY[0] + BTN_RETRY[2]) / 2.0, mid('retry')), align='C', parent='Btn_Retry')
    # bunny line under the screen centre (hidden when 버니 자막 is off - the graph collapses BunnyLine)
    s.group('BunnyLine', (500, 838, 1172, 898))
    s.img('BunnyShade', 'T_UI_Clear_SubShade', rect=(500, 838, 1172, 898), parent='BunnyLine')
    s.text('BunnyName', '버니:', 'Bold', px('name', '버니:', 'Bold'), NAME_Y, at=(INK['name'][0], mid('name')), parent='BunnyLine')
    s.text('BunnyText', '해냈다! 너랑 함께라서 통과할 수 있었어!', 'Medium', px('line', '해냈다! 너랑 함께라서 통과할 수 있었어!', 'Medium'), WHITE,
           at=(INK['line'][0], mid('line')), parent='BunnyLine', var=True)
    return s
UI = [PANEL, (520, 845, 1150, 892)]
VARS = ['BunnyLine', 'Panel']
def score(r, mock):
    a = np.asarray(r.convert('RGB')).astype(float); b = np.asarray(mock.convert('RGB')).astype(float)
    m = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in UI:
        m[int(y0):int(y1), int(x0):int(x1)] = True
    return float(np.abs(a - b)[m].mean())
def scene_base(mock):
    # the mockup's scene with the panel and the bunny line filled from around them (stands in for the 3D shot)
    from scipy.ndimage import gaussian_filter
    a = np.asarray(mock).astype(np.float32); m = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in [(774, 114, 1586, 764), (520, 845, 1150, 892)]:
        m[y0:y1, x0:x1] = True
    w = (~m).astype(np.float32)
    num = np.dstack([gaussian_filter(a[..., c] * w, 40) for c in range(3)]); den = gaussian_filter(w, 40)
    a[m] = (num / np.maximum(den[..., None], 1e-4))[m]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))
if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'build'
    mock = Image.open('x/clear_mockup.png').convert('RGB').resize((1672, 941), Image.LANCZOS)
    base = scene_base(mock)
    if st == 'empty':
        sc = score(base, mock); print('UI score clear empty %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL')); sys.exit(0)
    d = build(values=('12회', '10회', '8회'), kcal='24 kcal').dump() if st == 'mock' else build().dump()
    for e in d['els']:
        if e['name'] in VARS:
            e['var'] = True
        if e['type'] == 'img':
            e['tex_px'] = list(Image.open('x/out/' + e['tex'] + '.png').size)
    r = render(d, base).convert('RGB')
    if st == 'build':
        json.dump(d, open('x/spec_WBP_StageClear2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print(len(d['els']), 'elements -> x/spec_WBP_StageClear2.json')
    sc = score(r, mock)
    W, H = mock.size
    sheet = Image.new('RGB', (W, H * 3)); sheet.paste(mock, (0, 0)); sheet.paste(r, (0, H)); sheet.paste(Image.blend(mock, r, 0.5), (0, 2 * H))
    sheet.save('x/prev_clear_%s.png' % st); r.save('x/prev_clear_%s_r.png' % st)
    print(st, len(d['els']), 'elements', 'UI score %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL'))
