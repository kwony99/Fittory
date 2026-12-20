# spec_settings.py - WBP_Settings (홈 → 톱니 → 설정, the user's mockup 11/27, HANDOFF 20)
# Needs uispec.py + textmeasure.py (Docs/UI_Source/Home/tools), x/set_tex/ (make_settings_tex.py), x/settings_mockup.png
#   python3 spec_settings.py [build|empty|off]
#     build -> x/spec_WBP_Settings.json + x/prev_settings_build.png (mockup / spec / 50 % blend) + UI score (PASS < 16)
#     empty -> the failing start: the background picture only (must FAIL) / off -> preview with 버니 자막 off (switch left, "꺼짐")
# Layout (mockup px 1672 x 941, measured from the mockup, HANDOFF 20-2):
#   Bg (T_UI_Set_Bg, full screen) · Btn_Back (white "<" | "설정", top left) · speaker + "사운드" · two rows (배경음 / 효과음:
#   label, slider = blue grey track + orange fill + white knob, "n%") · speech bubble + "자막" · row 버니 자막 ("켜짐" yellow + switch)
#   Rows: navy 0.88 over the background, light rim, radius 16.
import json, sys
import numpy as np
from PIL import Image
from uispec import *
from textmeasure import fit_px
ROWFILL = (0, 22, 45); ROWRIM = (135, 155, 190); ONC = (248, 224, 90); OFFC = (170, 185, 205)
ROWS = {'Bgm': (368, 285.5, 1304.5, 386.5), 'Sfx': (368, 404.5, 1304.5, 502.5), 'Sub': (368, 639.5, 1304.5, 736.5)}
TRACK = {'Bgm': (656, 324.5, 1140, 346.5), 'Sfx': (656, 442.0, 1140, 464.0)}
INK = {'title': (128, 41, 192, 75), 'sound': (476, 207, 577, 242), 'subs': (475, 568, 543, 603), 'bgm': (418, 318, 505, 348),
       'sfx': (418, 436, 508, 466), 'bunny': (419, 671, 549, 702), 'pct1': (1200, 321, 1266, 346), 'pct2': (1201, 439, 1267, 464),
       'on': (1094, 672, 1147, 702)}
META = json.load(open('x/set_tex/_meta_settings.json'))
S1 = 1920.0 / 1672.0
def px(key, s, w):
    b = INK[key]; return round(float(fit_px(s, w, b[3] - b[1], b[2] - b[0])[1]) * 2) / 2
def mid(key):
    b = INK[key]; return (b[1] + b[3]) / 2.0
def build(bgm=0.6, sfx=0.8, sub_on=True):
    s = Screen('WBP_Settings', 'settings_mockup.png')
    s.img('Bg', 'T_UI_Set_Bg', rect=(0, 0, 1672, 941))
    # header (the whole "< | 설정" is the back button)
    s.btn('Btn_Back', (36, 28, 214, 88), style='none', rad=14)
    bb = META['T_UI_Set_Back']['box']
    s.img('BackIcon', 'T_UI_Set_Back', rect=bb, parent='Btn_Back')
    s.line('BackDiv', (97.5, 41, 99.5, 75), WHITE, parent='Btn_Back', alpha=0.9)
    s.text('TitleText', '설정', 'Bold', px('title', '설정', 'Bold'), WHITE, at=(INK['title'][0], mid('title')), parent='Btn_Back', shadow=(0, 2, 0.35))
    # 사운드
    s.img('SoundIcon', 'T_UI_Set_Speaker', rect=META['T_UI_Set_Speaker']['box'])
    sp = px('sound', '사운드', 'Bold')
    s.text('SoundTitle', '사운드', 'Bold', sp, WHITE, at=(INK['sound'][0], mid('sound')), shadow=(0, 2, 0.35))
    kn = META['T_UI_Set_Knob']['size_px']; knob = (kn[0] / S1, kn[1] / S1)
    lp = px('bgm', '배경음', 'Medium'); pp = px('pct1', '60%', 'Medium')
    for key, label, ink, pk, val in (('Bgm', '배경음', 'bgm', 'pct1', bgm), ('Sfx', '효과음', 'sfx', 'pct2', sfx)):
        s.box(key + 'Row', ROWS[key], ROWFILL, outline=ROWRIM, ow=1.5, rad=16, alpha=0.88)
        s.text(key + 'Label', label, 'Medium', lp, WHITE, at=(INK[ink][0], mid(ink)))
        s.slider(key + 'Slider', TRACK[key], val, 'T_UI_Set_Knob', knob)
        s.text(key + 'Text', '%d%%' % round(val * 100), 'Medium', pp, WHITE, at=(INK[pk][2], mid(pk)), align='R', var=True)
    # 자막
    s.img('SubIcon', 'T_UI_Set_Chat', rect=META['T_UI_Set_Chat']['box'])
    s.text('SubTitle', '자막', 'Bold', sp, WHITE, at=(INK['subs'][0], mid('subs')), shadow=(0, 2, 0.35))
    s.box('SubRow', ROWS['Sub'], ROWFILL, outline=ROWRIM, ow=1.5, rad=16, alpha=0.88)
    s.text('SubLabel', '버니 자막', 'Medium', px('bunny', '버니 자막', 'Medium'), WHITE, at=(INK['bunny'][0], mid('bunny')))
    s.text('SubOnText', '켜짐' if sub_on else '꺼짐', 'Medium', px('on', '켜짐', 'Medium'), ONC if sub_on else OFFC, at=(INK['on'][2], mid('on')), align='R', var=True)
    pad = META['T_UI_Set_ToggleOn']['pad'] / S1
    s.toggle('SubToggle', (1175 - pad, 664 - pad, 1277 + pad, 714 + pad), 'T_UI_Set_ToggleOn', 'T_UI_Set_ToggleOff', on=sub_on)
    return s
UI = [(36, 28, 214, 88), (392, 198, 590, 254), (392, 562, 556, 620), ROWS['Bgm'], ROWS['Sfx'], ROWS['Sub']]
def score(r, mock):
    a = np.asarray(r.convert('RGB')).astype(float); b = np.asarray(mock.convert('RGB')).astype(float)
    m = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in UI:
        m[int(y0):int(y1), int(x0):int(x1)] = True
    return float(np.abs(a - b)[m].mean())
if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'build'
    mock = Image.open('x/settings_mockup.png').convert('RGB').resize((1672, 941), Image.LANCZOS)
    base = Image.open('x/out/T_UI_Set_Bg.png').convert('RGB').resize((1672, 941), Image.LANCZOS)
    if st == 'empty':
        sc = score(base, mock); print('UI score settings empty %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL')); sys.exit(0)
    d = build(sub_on=(st != 'off')).dump()
    for e in d['els']:
        if e['type'] == 'img':
            e['tex_px'] = list(Image.open('x/out/' + e['tex'] + '.png').size)
        if e['name'] == 'Bg':
            e['stretch_xy'] = True; e['block'] = True     # settings opens on top of home: the picture takes the clicks
    r = render(d, Image.new('RGB', (1672, 941), (0, 0, 0))).convert('RGB')
    if st == 'build':
        json.dump(d, open('x/spec_WBP_Settings.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print(len(d['els']), 'elements -> x/spec_WBP_Settings.json')
    sc = score(r, mock)
    W, H = mock.size
    sheet = Image.new('RGB', (W, H * 3)); sheet.paste(mock, (0, 0)); sheet.paste(r, (0, H)); sheet.paste(Image.blend(mock, r, 0.5), (0, 2 * H))
    sheet.save('x/prev_settings_%s.png' % st); r.save('x/prev_settings_%s_r.png' % st)
    print(st, len(d['els']), 'elements', 'UI score %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL'))
