# spec_training_record.py - WBP_RecordPopup (훈련 기록, mockup n09, 2026-11-24, phase 6, HANDOFF 18-7)
# Needs uispec.py, textmeasure.py, x/m09.json (measure09.py), x/out/ (textures + make_record_tex.py close X), the n09 mockup
#   python3 spec_training_record.py [build|n09|empty|six]
#     build -> x/spec_WBP_RecordPopup.json + x/prev_record_build.png (start state = the mockup's November 2026, 20th picked)
#     n09 -> preview vs the mockup + UI score (popup box, PASS < 16) / empty -> nothing drawn (must FAIL) / six -> May 2026 (6 weeks)
# Layout (mockup px 1672 x 941): Blur + Dim over everything · Panel (SetupPanel9 + rim) · header: calendar icon, "훈련 기록", Btn_X ·
#   CalBox: Btn_Prev ‹ MonthText › Btn_Next, weekday row (일..토), Line0 under it, Line1..5 between week rows (the graph moves them),
#   Day0..41 (button per cell: Sel = orange circle, Num (white; future days 45 % by render opacity in the graph), NumSel (dark, on the circle), Dot = trained);
#   the graph places the cells for 4 / 5 weeks (pitch 71, the mockup) or 6 weeks (pitch 59) · VDiv ·
#   DayTitle "11월 20일 하루 합계", SumBox (총 운동 시간 SumTime | 예상 소모 칼로리 SumKcal), CountText "운동 내역 N건",
#   SessScroll (bar only when longer) with Sess0..7 (bar: clock, time "18:40 – 18:48", duration; text up to 2 lines, kcal), EmptyText
import json, sys, numpy as np
from PIL import Image
from uispec import *
from textmeasure import fit_px
MM = json.load(open('x/m09.json')); M = MM['boxes']
NR = 27.87
PANEL = (150, 131, 1522, 804)
BOXC = (30, 60, 84); LINEC = (50, 77, 102); GREYT = (168, 182, 196); DARKT = (40, 24, 6); ORANGE_C = (255, 168, 38); RIM = (56, 88, 118)
CAL = (182, 247, 820, 770)
GX0, GX1, GY0 = 208.0, 792.0, 391.0
CW = (GX1 - GX0) / 7.0
P5, P6 = 71.0, 59.0                       # week row pitch: 4-5 weeks (mockup) / 6 weeks
NUM_DY, DOT_DY, SEL_R = 28.5, 54.0, 28.5
SX0, SX1, SY0, SP = 854.0, 1460.0, 493.0, 168.0      # session list: x range, first bar top, pitch (2 text lines)
NSESS = 8
def px_of(key, s, weight):
    b = M[key]; return float(fit_px(s, weight, b[3] - b[1], b[2] - b[0])[1])
def month_cells(y, m):
    import calendar, datetime
    first = datetime.date(y, m, 1); col0 = (first.weekday() + 1) % 7; dim = calendar.monthrange(y, m)[1]
    return col0, dim
def build(y=2026, mo=11, today=20, sel=20, trained=(3, 6, 9, 11, 15, 18, 20), sess=(('18:40 – 18:48', '8분', '스쿼트 20회 · 오블리크 20회', '45 kcal'),
          ('14:20 – 14:26', '6분', '스쿼트 10회 · 버피 10회', '40 kcal')), sum_t='14분', sum_k='85 kcal'):
    s = Screen('WBP_RecordPopup', 'n09_record.png')
    s.blur('Blur', (0, 0, 1672, 941), strength=12)
    s.box('Dim', (0, 0, 1672, 941), (6, 14, 28), rad=0, alpha=0.38)
    s.els[-1]['block'] = True              # 🆕 Visible: clicks stop here, not on the screen under the popup (build_home_ui 'block')
    s.group('Panel', PANEL)
    s.nine('PanelBg', PANEL, rad=NR, parent='Panel', tex='T_UI_SetupPanel9')
    s.box('PanelRim', PANEL, (0, 0, 0), outline=RIM, ow=2.2, rad=24, parent='Panel', alpha=0.0)
    s.img('HeadIcon', 'T_UI_Icon_Calendar_O', rect=M['icon'], parent='Panel')
    s.text('HeadText', '훈련 기록', 'Black', px_of('title', '훈련 기록', 'Black'), WHITE, ink=M['title'], parent='Panel')
    s.btn('Btn_X', (1418, 159, 1486, 227), style='none', parent='Panel')
    s.img('XIcon', 'T_UI_Rec_Close', parent='Btn_X')
    s.box('CalBox', CAL, BOXC, rad=22, parent='Panel')
    s.btn('Btn_Prev', (276, 256, 348, 322), style='none', parent='Panel')
    s.img('PrevIcon', 'T_UI_Icon_ChevronL', center=(312, 289), h=26.0, tint=GREYT, parent='Btn_Prev')
    s.btn('Btn_Next', (653, 256, 725, 322), style='none', parent='Panel')
    s.img('NextIcon', 'T_UI_Icon_ChevronR', center=(689, 289), h=26.0, tint=GREYT, parent='Btn_Next')
    s.text('MonthText', '%d년 %d월' % (y, mo), 'Bold', px_of('month', '2026년 11월', 'Bold'), WHITE, at=(500.0, 286.0), align='C', parent='Panel', var=True)
    wpx = px_of('wd0', '일', 'Medium')
    for k, wd in enumerate('일월화수목금토'):
        s.text('Wd%d' % k, wd, 'Medium', wpx, GREYT, at=(GX0 + (k + 0.5) * CW, 356.0), align='C', parent='Panel')
    s.line('Line0', (GX0, GY0 - 1, GX1, GY0 + 1), LINEC, parent='Panel')
    col0, dim = month_cells(y, mo)
    rows = (col0 + dim + 6) // 7
    pitch = P6 if rows >= 6 else P5
    s.group('Grid', (GX0, GY0, GX1, GY0 + 6 * P6 + 2), parent='Panel')
    for r in range(1, 6):
        yy = GY0 + r * pitch
        s.line('Line%d' % r, (GX0, yy - 1, GX1, yy + 1), LINEC, parent='Grid')
        if r >= rows:
            s.els[-1]['vis'] = False
    npx = round(px_of('n7', '7', 'Medium') * 2) / 2
    for i in range(42):
        c, r = i % 7, i // 7
        d = i - col0 + 1
        x0 = GX0 + c * CW; y0 = GY0 + r * pitch; xc = x0 + CW / 2
        ok = 1 <= d <= dim
        s.btn('Day%d' % i, (x0, y0, x0 + CW, y0 + P5), style='none', parent='Grid')
        if not ok:
            s.els[-1]['vis'] = False
        s.box('Day%dSel' % i, (xc - SEL_R, y0 + NUM_DY - SEL_R, xc + SEL_R, y0 + NUM_DY + SEL_R), ORANGE_C, rad=SEL_R, parent='Day%d' % i)
        s.els[-1]['vis'] = (d == sel)
        s.box('Day%dDot' % i, (xc - 5, y0 + DOT_DY - 5, xc + 5, y0 + DOT_DY + 5), ORANGE_C, rad=5, parent='Day%d' % i)
        s.els[-1]['vis'] = (d in trained and d != sel)
        txt = str(d if ok else 1)
        s.text('Day%dNum' % i, txt, 'Medium', npx, WHITE if not ok or d <= today else (WHITE[0], WHITE[1], WHITE[2], 0.45),
               at=(xc, y0 + NUM_DY), align='C', parent='Day%d' % i, var=True)
        if d == sel:
            s.els[-1]['vis'] = False
        s.text('Day%dNumSel' % i, txt, 'Bold', npx, DARKT, at=(xc, y0 + NUM_DY), align='C', parent='Day%d' % i, var=True)
        s.els[-1]['vis'] = (d == sel)
    s.line('VDiv', (835, 252, 837, 755), (28, 54, 78), parent='Panel')
    s.text('DayTitle', '%d월 %d일 하루 합계' % (mo, sel), 'Bold', px_of('daytitle', '11월 20일 하루 합계', 'Bold'), WHITE, ink=M['daytitle'], parent='Panel', var=True)
    s.box('SumBox', M['sum_box'], BOXC, rad=18, parent='Panel')
    lpx = px_of('sum_tl', '총 운동 시간', 'Medium')
    s.text('SumTimeLabel', '총 운동 시간', 'Medium', lpx, GREYT, at=(1012.0, 332.0), align='C', parent='Panel')
    s.text('SumKcalLabel', '예상 소모 칼로리', 'Medium', lpx, GREYT, at=(1331.5, 332.0), align='C', parent='Panel')
    bpx = px_of('sum_t', '14분', 'Black')
    s.text('SumTime', sum_t, 'Black', bpx, WHITE, at=(1012.5, 383.0), align='C', parent='Panel', var=True)
    s.text('SumKcal', sum_k, 'Black', bpx, ORANGE_C, at=(1332.0, 382.0), align='C', parent='Panel', var=True)
    s.line('SumDiv', (1170, 330, 1172, 397), (48, 78, 104), parent='Panel')
    s.text('CountText', '운동 내역 %d건' % len(sess), 'Bold', px_of('count', '운동 내역 2건', 'Bold'), WHITE, ink=M['count'], parent='Panel', var=True)
    s.text('EmptyText', '이날은 훈련 기록이 없어', 'Medium', 27.0, GREYT, at=(1157.0, 600.0), align='C', parent='Panel', var=True)
    s.els[-1]['vis'] = len(sess) == 0
    n = len(sess)
    s.scroll('SessScroll', (SX0, SY0 - 3, 1492, 757), (1492 - SX0, max(n, 1) * SP - (SP - 150)), parent='Panel', horizontal=False, bar_w=7,
             bar_pad=(0, 2, 4, 2), track=(28, 52, 76), thumb=(104, 140, 172), bar_rad=3.5, always=False, size_var=True)
    tpx = px_of('it0_time', '18:40 – 18:48', 'Bold'); xpx = px_of('it0_text', '스쿼트 20회 · 오블리크 20회', 'Medium')
    kpx = px_of('it0_kcal', '45 kcal', 'Bold')
    for j in range(NSESS):
        y0 = SY0 + j * SP
        t = sess[j] if j < n else sess[0] if sess else ('00:00 – 00:00', '0분', '-', '0 kcal')
        s.group('Sess%d' % j, (SX0, y0, SX1, y0 + 150), parent='SessScroll')
        if j >= n:
            s.els[-1]['vis'] = False
        s.box('Sess%dBar' % j, (SX0, y0, SX1, y0 + 55), BOXC, rad=10, parent='Sess%d' % j)
        s.img('Sess%dClock' % j, 'T_UI_Done_Clock', center=(878.0, y0 + 27.0), h=28.0, parent='Sess%d' % j)
        s.text('Sess%dTime' % j, t[0], 'Bold', tpx, WHITE, at=(907.0, y0 + 27.0), parent='Sess%d' % j, var=True)
        s.text('Sess%dDur' % j, t[1], 'Bold', tpx, WHITE, at=(1439.0, y0 + 27.0), align='R', parent='Sess%d' % j, var=True)
        s.text('Sess%dText' % j, t[2], 'Medium', xpx, WHITE, at=(870.0, y0 + 95.0), parent='Sess%d' % j, var=True)
        s.els[-1]['wrap'] = 440.0
        s.text('Sess%dKcal' % j, t[3], 'Bold', kpx, ORANGE_C, at=(1442.0, y0 + 93.0), align='R', parent='Sess%d' % j, var=True)
    return s
UI = [PANEL]
VARS = ['Grid', 'Line1', 'Line2', 'Line3', 'Line4', 'Line5', 'NextIcon', 'EmptyText', 'SessScroll'] + \
       ['Day%d%s' % (i, k) for i in range(42) for k in ('Sel', 'Dot')] + ['Sess%d' % j for j in range(NSESS)]
def score(r, mock):
    a = np.asarray(r.convert('RGB')).astype(float); b = np.asarray(mock.convert('RGB')).astype(float)
    m = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in UI:
        m[int(y0):int(y1), int(x0):int(x1)] = True
    return float(np.abs(a - b)[m].mean())
if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'build'
    mock = Image.open('n09_record.png').convert('RGB').resize((1672, 941), Image.LANCZOS)
    bg = Image.open('x/gym_done_bg_1672.png').convert('RGB')
    if st == 'empty':
        sc = score(bg, mock); print('UI score n09 empty %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL')); sys.exit(0)
    d = (build(y=2026, mo=5, today=31, sel=12, trained=(1, 2, 12, 30)) if st == 'six' else build()).dump()
    for e in d['els']:
        if e['name'] in VARS:
            e['var'] = True
    r = render(d, bg).convert('RGB')
    if st == 'build':
        # 🆕 (11/24) the preview keeps the mockup's dim future days (21 - 30 at 45 %), the widget does not: the graph dims by render
        # opacity at run time (build_train_record.py 'record'). A baked 45 % text colour stayed on Day20Num - Day29Num in every month
        for e in d['els']:
            if e['name'].startswith('Day') and e['name'].endswith('Num'):
                e['color'] = [e['color'][0], e['color'][1], e['color'][2], 1.0]
        json.dump(d, open('x/spec_WBP_RecordPopup.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        r.save('x/prev_record_build.png'); print(len(d['els']), 'elements -> x/spec_WBP_RecordPopup.json')
    sc = score(r, mock)
    W, H = mock.size
    sheet = Image.new('RGB', (W, H * 3)); sheet.paste(mock, (0, 0)); sheet.paste(r, (0, H)); sheet.paste(Image.blend(mock, r, 0.5), (0, 2 * H))
    sheet.save('x/prev_record_%s.png' % st); r.save('x/prev_record_%s_r.png' % st)
    print(st, len(d['els']), 'elements', 'UI score %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL'))
