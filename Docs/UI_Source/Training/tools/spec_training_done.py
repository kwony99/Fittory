# spec_training_done.py - WBP_TrainComplete (훈련 완료, mockup n08, 2026-11-24, phase 6, HANDOFF 18-7)
# Needs uispec.py, x/m08.json (measure08.py), x/out/ (home + training textures + make_done_tex.py icons), x/gym_done_bg_1672.png
#   python3 spec_training_done.py [build|n08|empty|six|band]
#     build -> x/spec_WBP_TrainComplete.json (start state: 4 rows of the default routine, band hidden) + x/prev_done_build.png
#     n08 -> preview vs the mockup + UI score (mean |spec - mockup| in the panel + title boxes, PASS < 16)
#     empty -> the failing start (nothing drawn on the background) / six -> 6 rows (scroll) / band -> new skin band shown
# Layout (mockup px 1672 x 941): TitleBar "훈련소" (as the training HUD) · Panel (SetupPanel9, 769..1636 x 35..893):
#   check icon + "훈련 완료!" · flame + "예상 소모 칼로리" + KcalNum (orange, right-aligned at the old "32" right edge, so 1-2 digits
#   stay next to "kcal") + "kcal" | divider | clock + "총 운동 시간" + TimeNum ("06분 20초") · line · "운동 기록" + NewSkinBand
#   (orange pill right of the label, hidden: "새 의상 획득! ○○ 스킨") · RowScroll (4 rows show, up to 6: the graph sets the
#   content height; bar only when longer) Row0..5 (Bg, Icon = square exercise picture, Name, Count right-aligned) ·
#   Btn_Home (orange, dark house + "홈 화면으로")
import json, sys, numpy as np
from PIL import Image
from uispec import *
from textmeasure import fit_px
M = json.load(open('x/m08.json'))['boxes']
NR = 27.87
PANEL = (769, 35, 1636, 893)
ROWFILL = (8, 39, 65); ROWEDGE = (42, 79, 110); DIVC = (73, 107, 137); NUM_O = (247, 165, 60)
ROW_Y0, ROW_P, ROW_H = 407.0, 77.67, 71.0
ROW_X0, ROW_X1 = 813.0, 1595.0
COUNT_R = 1562.0
BTN_DARK = (40, 24, 6)
EDGE_C = (78, 120, 157)
CAT = [('스쿼트', 'T_UI_ExSq_Squat'), ('점프 스쿼트', 'T_UI_ExSq_JumpSquat'), ('런지', 'T_UI_ExSq_Lunge'), ('오블리크', 'T_UI_ExSq_Oblique'),
       ('와이드 스쿼트', 'T_UI_ExSq_WideSquat')]
def px_of(name, s, weight):
    b = M[name]; return float(fit_px(s, weight, b[3] - b[1], b[2] - b[0])[1])
ROW_PX = None
def build(rows=((0, '15회'), (1, '10회'), (2, '15회'), (3, '좌 10회 · 우 10회')), band=False):
    global ROW_PX
    ROW_PX = round(px_of('row0_name', '스쿼트', 'Bold') * 2) / 2
    s = Screen('WBP_TrainComplete', 'n08_complete.png')
    s.group('TitleBar', (40, 14, 262, 72))
    s.img('TitleIcon', 'T_UI_Icon_Dumbbell_O', rect=(50.383, 21.0, 115.4, 68.0), parent='TitleBar')
    s.text('TitleText', '훈련소', 'Black', 41.0, WHITE, ink=M['tb_text'], parent='TitleBar', shadow=(0, 2, 0.45))
    s.group('Panel', PANEL)
    s.nine('PanelBg', PANEL, rad=NR, parent='Panel', tex='T_UI_SetupPanel9')
    s.box('PanelEdge', PANEL, (0, 0, 0), outline=EDGE_C, ow=3.2, rad=18, parent='Panel', alpha=0.0)      # the mockup's brighter rim
    s.img('DoneCheck', 'T_UI_Done_Check', parent='Panel')
    s.text('DoneTitle', '훈련 완료!', 'Black', px_of('title', '훈련 완료!', 'Black'), WHITE, ink=M['title'], parent='Panel')
    s.img('KcalIcon', 'T_UI_Done_Flame', parent='Panel')
    s.text('KcalLabel', '예상 소모 칼로리', 'Bold', px_of('kcal_label', '예상 소모 칼로리', 'Bold'), WHITE, ink=M['kcal_label'], parent='Panel')
    s.text('KcalText', '32', 'Black', px_of('kcal_num', '32', 'Black'), NUM_O, ink=M['kcal_num'], align='R', parent='Panel', var=True)
    s.text('KcalUnit', 'kcal', 'Bold', px_of('kcal_unit', 'kcal', 'Bold'), NUM_O, ink=M['kcal_unit'], parent='Panel')
    s.line('StatDiv', (1198, 188, 1200, 297), DIVC, parent='Panel')
    s.img('TimeIcon', 'T_UI_Done_Clock', parent='Panel')
    s.text('TimeLabel', '총 운동 시간', 'Bold', px_of('time_label', '총 운동 시간', 'Bold'), WHITE, ink=M['time_label'], parent='Panel')
    s.text('TimeText', '06분 20초', 'Black', px_of('time_num', '06분 20초', 'Black'), WHITE, ink=M['time_num'], parent='Panel', var=True)
    s.line('RecDiv', (812, 330, 1595, 333), DIVC, parent='Panel')
    s.text('RecLabel', '운동 기록', 'Bold', px_of('rec_label', '운동 기록', 'Bold'), WHITE, ink=M['rec_label'], parent='Panel')
    # new skin band (hidden): orange pill right-aligned to the rows, centred on the label
    yc = (M['rec_label'][1] + M['rec_label'][3]) / 2.0
    bw, bh = 318.0, 44.0
    s.group('NewSkinBand', (ROW_X1 - bw, yc - bh / 2, ROW_X1, yc + bh / 2), parent='Panel', vis=band)
    s.nine('NewSkinBg', (ROW_X1 - bw, yc - bh / 2, ROW_X1, yc + bh / 2), rad=22.0, parent='NewSkinBand')
    s.img('NewSkinIcon', 'T_UI_Icon_Gift_W', center=(ROW_X1 - bw + 30, yc), h=27.0, tint=BTN_DARK, parent='NewSkinBand')
    s.text('NewSkinText', '새 의상 획득! 요리사 스킨', 'Bold', 21.0, BTN_DARK, at=(ROW_X1 - bw / 2 + 16, yc), align='C', parent='NewSkinBand', var=True)
    n = len(rows)
    s.scroll('RowScroll', (ROW_X0, ROW_Y0 - 2, ROW_X1 + 18, ROW_Y0 + 3 * ROW_P + ROW_H + 2), (ROW_X1 + 18 - ROW_X0, max(n, 4) * ROW_P - (ROW_P - ROW_H) + 1),
             parent='Panel', horizontal=False, bar_w=8, bar_pad=(0, 4, 0, 4), track=(28, 52, 76), thumb=(110, 150, 185), bar_rad=4, always=False, size_var=True)
    for k in range(6):
        y0 = ROW_Y0 + k * ROW_P; ym = y0 + ROW_H / 2
        ex, cnt = rows[k] if k < n else (0, '15회')
        s.group('Row%d' % k, (ROW_X0, y0, ROW_X1, y0 + ROW_H), parent='RowScroll', vis=k < n)
        s.box('Row%dBg' % k, (ROW_X0, y0, ROW_X1, y0 + ROW_H), ROWFILL, outline=ROWEDGE, ow=1.6, rad=14, parent='Row%d' % k)
        s.img('Row%dIcon' % k, CAT[ex][1], rect=(891.5 - 35.5, ym - 35.5, 891.5 + 35.5, ym + 35.5), parent='Row%d' % k)
        s.text('Row%dName' % k, CAT[ex][0], 'Bold', ROW_PX, WHITE, at=(955.0, ym), parent='Row%d' % k, var=True)
        s.text('Row%dCount' % k, cnt, 'Bold', ROW_PX, WHITE, at=(COUNT_R, ym), align='R', parent='Row%d' % k, var=True)
    s.btn('Btn_Home', M['btn'], style='orange', rad=22, parent='Panel')
    s.img('HomeIcon', 'T_UI_Done_HomeDark', parent='Btn_Home')
    s.text('HomeText', '홈 화면으로', 'Bold', px_of('btn_text', '홈 화면으로', 'Bold'), BTN_DARK, ink=M['btn_text'], parent='Btn_Home')
    return s
UI = [(36, 8, 266, 80), PANEL]
VARS = ['NewSkinBand', 'RowScroll'] + ['Row%d' % k for k in range(6)] + ['Row%dIcon' % k for k in range(6)]
def score(r, mock):
    a = np.asarray(r.convert('RGB')).astype(float); b = np.asarray(mock.convert('RGB')).astype(float)
    m = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in UI:
        m[int(y0):int(y1), int(x0):int(x1)] = True
    return float(np.abs(a - b)[m].mean())
if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'build'
    bg = Image.open('x/gym_done_bg_1672.png').convert('RGB')
    mock = Image.open('n08_complete.png').convert('RGB').resize((1672, 941), Image.LANCZOS)
    if st == 'empty':
        sc = score(bg, mock); print('UI score n08 empty %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL')); sys.exit(0)
    if st == 'six':
        d = build(rows=((0, '15회'), (1, '10회'), (2, '15회'), (3, '좌 10회 · 우 10회'), (4, '15회'), (1, '10회'))).dump()
    elif st == 'band':
        d = build(band=True).dump()
    else:
        d = build().dump()
    r = render(d, bg).convert('RGB')
    for e in d['els']:                       # the graph reads / changes these: make them variables (build_home_ui.py 'var')
        if e['name'] in VARS:
            e['var'] = True
    if st == 'build':
        json.dump(d, open('x/spec_WBP_TrainComplete.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        r.save('x/prev_done_build.png'); print(len(d['els']), 'elements -> x/spec_WBP_TrainComplete.json')
    sc = score(r, mock)
    W, H = mock.size
    sheet = Image.new('RGB', (W, H * 3)); sheet.paste(mock, (0, 0)); sheet.paste(r, (0, H)); sheet.paste(Image.blend(mock, r, 0.5), (0, 2 * H))
    sheet.save('x/prev_done_%s.png' % st); r.save('x/prev_done_%s_r.png' % st)
    print(st, len(d['els']), 'elements', 'UI score %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL'))
