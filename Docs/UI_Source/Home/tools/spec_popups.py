from uispec import *
from spec_home import tm
FNAVY = (27, 46, 77); HNAVY = (19, 36, 63); CREAM2 = (252, 227, 197); INK = (24, 38, 66)
def frame(s, bottom, cream_bottom, tab):
    s.group('Dim', (0, 0, 1672, 941), anchor=(0, 0), stretch_xy=True)      # full screen blur + tint
    s.blur('DimBlur', (0, 0, 1672, 941), strength=6, parent='Dim')
    s.box('DimTint', (0, 0, 1672, 941), (8, 14, 26), rad=0, alpha=0.35, parent='Dim')
    s.group('Popup', (190, 100, 1482, bottom + 45), anchor=(0.5, 0.5))
    s.box('FrameOuter', (198, 172, 1473, bottom), FNAVY, outline=(186, 176, 168), ow=1.6, rad=30, parent='Popup')
    s.box('Header', (208, 184, 1462, 309), HNAVY, outline=(112, 132, 162), ow=1.5, rad=22, parent='Popup')
    s.box('Paper', (212, 314, 1459, cream_bottom), CREAM2, outline=(70, 58, 50), ow=1.4, rad=18, parent='Popup')
    for i, dx in enumerate([0, 422, 846]):
        s.img('Ring%d' % (i + 1), 'T_UI_Ring', rect=(378 + dx, 107, 445 + dx, 229.8), parent='Popup')
    s.btn('Btn_X', (1344, 214, 1419, 288), style='none', parent='Popup')
    s.img('XIcon', 'T_UI_Btn_Close', parent='Btn_X')
    s.btn('Btn_Close', tab, style='box', rad=35, fill=(21, 39, 66), outline=(222, 226, 232), ow=2.0, parent='Popup')
def build_reward():
    s = Screen('WBP_RewardPopup', 'm4_reward.png')
    frame(s, 776, 758, (686, 745, 982, 815))
    s.img('TitleIcon', 'T_UI_Icon_Gift_W', parent='Popup')
    ink, px = tm('m4_reward.png', 'rw_title'); s.text('TitleText', '훈련 보상', 'Black', px, WHITE, ink=ink, parent='Popup', shadow=(0, 2, 0.45))
    ink, px = tm('m4_reward.png', 'close'); s.text('CloseText', '닫기', 'Black', px, WHITE, ink=ink, align='C', parent='Btn_Close')
    for i in range(7):
        x0 = 242 + i * 171; x1 = x0 + 160; cx = (x0 + x1) / 2; k = i + 1
        s.group('Day%d' % k, (x0, 355, x1, 661), parent='Popup')
        s.box('Day%dHead' % k, (x0, 355, x1, 416), (19, 37, 66), radii=(10, 10, 0, 0), rad=10, parent='Day%d' % k)
        s.text('Day%dText' % k, '%d일' % k, 'Black', 32.5, WHITE, at=(cx, 385.5), align='C', parent='Day%d' % k)
        if k in (3, 7):
            s.img('Day%dCostume' % k, 'T_UI_Costume_Ranger' if k == 3 else 'T_UI_Costume_Sailor', rect=(x0 - 1, 414, x1 + 1, 662), parent='Day%d' % k)
        else:
            s.box('Day%dBody' % k, (x0, 416, x1, 661), (251, 225, 193), outline=(196, 160, 128), ow=1.3, radii=(0, 0, 10, 10), rad=10, parent='Day%d' % k)
            if k <= 2:
                s.img('Day%dStamp' % k, 'T_UI_Stamp_On', center=(cx + 5, 535), h=172, parent='Day%d' % k)
            else:
                s.img('Day%dStamp' % k, 'T_UI_Stamp_Off', center=(cx + 2, 537), h=155, parent='Day%d' % k)
    ink, px = tm('m4_reward.png', 'rw_hint'); s.text('HintText', '오늘의 훈련을 모두 마치면 도장이 찍혀요', 'Bold', px, INK, ink=ink, align='C', parent='Popup')
    s.line('HintLineL', (335, 710, 541, 712), (60, 70, 90), alpha=0.75, parent='Popup')
    s.line('HintLineR', (1128, 710, 1334, 712), (60, 70, 90), alpha=0.75, parent='Popup')
    return s
def build_record():
    s = Screen('WBP_RecordPopup', 'm5_record.png')
    frame(s, 810, 796, (686, 778, 982, 848))
    s.img('TitleIcon', 'T_UI_Icon_Calendar_W', parent='Popup')
    s.line('TitleDivider', (754, 213, 756, 276), (200, 208, 220), alpha=0.85, parent='Popup')
    ink, px = tm('m5_record.png', 'rc_title'); s.text('TitleText', '훈련 기록', 'Black', px, WHITE, ink=ink, parent='Popup', shadow=(0, 2, 0.45))
    s.text('CloseText', '닫기', 'Black', 35, WHITE, at=(834, 813), align='C', parent='Btn_Close')
    # calendar
    s.btn('Btn_PrevMonth', (340, 334, 380, 382), style='none', parent='Popup')
    s.img('PrevMonthIcon', 'T_UI_Icon_ChevronL', tint=INK, parent='Btn_PrevMonth')
    ink, px = tm('m5_record.png', 'month'); s.text('MonthText', '2026년 11월', 'Black', px, INK, ink=ink, align='C', parent='Popup', var=True)
    s.btn('Btn_NextMonth', (643, 334, 685, 382), style='none', parent='Popup')
    s.img('NextMonthIcon', 'T_UI_Icon_ChevronR', tint=INK, parent='Btn_NextMonth')
    s.box('WeekBar', (246, 392, 761, 436), (19, 37, 66), rad=10, parent='Popup')
    cw = (761 - 246) / 7
    for i, wd in enumerate('일월화수목금토'):
        s.text('Week%d' % i, wd, 'Bold', 23.5, WHITE, at=(246 + cw * (i + 0.5), 414), align='C', parent='Popup')
    rows_y = [443, 505, 567, 629, 691]
    dots = {3, 6, 9, 11, 15, 18, 20}
    for d in range(35):
        r, c = divmod(d, 7); day = d + 1
        x0 = 247.5 + c * cw; x1 = x0 + cw - 5.5; y0 = rows_y[r]; y1 = y0 + 56; cx = (x0 + x1) / 2
        sel = day == 20; future = 20 < day <= 30; empty = day > 30
        fill = (253, 178, 42) if sel else ((236, 222, 203) if future else ((250, 234, 212) if not empty else (250, 232, 208)))
        edge = (214, 140, 30) if sel else ((205, 190, 172) if (future or empty) else (196, 172, 146))
        s.box('Cell%02d' % day, (x0, y0, x1, y1), fill, outline=edge, ow=1.4, rad=8, parent='Popup', alpha=0.6 if empty else 1.0)
        if not empty:
            s.text('Cell%02dText' % day, str(day), 'Black', 27, (150, 140, 128) if future else INK, at=(cx, y0 + 25.5), align='C', parent='Popup')
            if day in dots:
                s.box('Cell%02dDot' % day, (cx - 4.2, y0 + 43, cx + 4.2, y0 + 51.4), (238, 92, 18), rad=4.2, parent='Popup')
    s.line('MidDivider', (782, 340, 784, 745), (40, 56, 86), alpha=0.85, parent='Popup')
    # day detail
    ink, px = tm('m5_record.png', 'date'); s.text('DateText', '11월 20일', 'Black', px, INK, ink=ink, align='C', parent='Popup', var=True)
    s.line('DateLineL', (822, 352, 986, 354), (40, 56, 86), alpha=0.85, parent='Popup')
    s.line('DateLineR', (1257, 352, 1421, 354), (40, 56, 86), alpha=0.85, parent='Popup')
    for nm, x0, x1, lbl, key_l, val, key_v, col in [('Time', 808, 1107, '총 운동 시간', 'tot_lbl', '14분', 'tot', WHITE), ('Kcal', 1125, 1432, '예상 소모 칼로리', 'kcal_lbl', '85 kcal', 'kcal', (250, 182, 46))]:
        s.box('Stat%sBg' % nm, (x0, 390, x1, 501), (19, 37, 66), outline=(70, 92, 126), ow=1.5, rad=12, parent='Popup')
        ink, px = tm('m5_record.png', key_l); s.text('Stat%sLabel' % nm, lbl, 'Bold', px, WHITE, ink=ink, align='C', parent='Popup')
        ink, px = tm('m5_record.png', key_v); s.text('Stat%sValue' % nm, val, 'Black', px, col, ink=ink, align='C', parent='Popup', shadow=(0, 2, 0.35), var=True)
    sess = [(522, '18:40 – 18:48', '8분', '스쿼트 20회 · 오블리크 20회', '45 kcal', ('sess_t', 'sess_m', 'sess_ex', 'sess_k')),
            (637, '14:20 – 14:26', '6분', '스쿼트 10회 · 버피 10회', '40 kcal', ('sess2_t', 'sess2_m', 'sess2_ex', 'sess2_k'))]
    for i, (y0, t, m, ex, kc, keys) in enumerate(sess):
        k = i + 1
        s.box('Sess%dBody' % k, (808, y0, 1432, y0 + 98), (251, 233, 210), outline=(150, 140, 135), ow=1.4, rad=12, parent='Popup')
        s.box('Sess%dHead' % k, (808, y0, 1432, y0 + 41), (19, 37, 66), radii=(12, 12, 0, 0), rad=12, parent='Popup')
        s.img('Sess%dClock' % k, 'T_UI_Icon_Clock', center=(848, y0 + 20.5), h=31, parent='Popup')
        ink, px = tm('m5_record.png', keys[0]); s.text('Sess%dTime' % k, t, 'Bold', px, WHITE, ink=ink, parent='Popup', var=True)
        s.line('Sess%dDiv' % k, (1322, y0 + 10, 1323.5, y0 + 32), (220, 226, 234), alpha=0.85, parent='Popup')
        ink, px = tm('m5_record.png', keys[1]); s.text('Sess%dMin' % k, m, 'Bold', px, WHITE, ink=ink, align='R', parent='Popup', var=True)
        ink, px = tm('m5_record.png', keys[2]); s.text('Sess%dEx' % k, ex, 'Bold', px, INK, ink=ink, parent='Popup', var=True)
        ink, px = tm('m5_record.png', keys[3]); s.text('Sess%dKcal' % k, kc, 'Black', px, INK, ink=ink, align='R', parent='Popup', var=True)
    return s
if __name__ == '__main__':
    for fn, nm in [(build_reward, 'reward'), (build_record, 'record')]:
        s = fn()
        json.dump(s.dump(), open('x/spec_%s.json' % s.name, 'w'), ensure_ascii=False, indent=0)
        compare(s.dump(), 'x/cmp_%s.png' % nm, bgsrc='../prev/prev_v10.png')
        print(nm, len(s.els), 'elements')
