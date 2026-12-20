from uispec import *
from spec_home import tm
HP = (25, 37, 58); HEDGE = (150, 160, 178)
def build_hud():
    s = Screen('WBP_TrainingHUD', 'm3_hud.png')
    # top-left logo + title
    s.group('HudTitle', (38, 8, 400, 72), anchor=(0, 0))
    s.img('HudLogo', 'T_UI_Logo_Fittory', rect=(38.2, 9, 245.8, 70.1), parent='HudTitle')
    s.line('HudTitleDivider', (262, 22, 263.5, 56), (190, 196, 206), alpha=0.85, parent='HudTitle')
    ink, px = tm('m3_hud.png', 'hud_title'); s.text('HudTitleText', '훈련소', 'Bold', px, WHITE, ink=ink, parent='HudTitle', shadow=(0, 2, 0.45))
    # progress pill (top centre)
    s.group('Progress', (525, 11, 1148, 66), anchor=(0.5, 0))
    s.box('ProgressBg', (525, 11, 1148, 66), (20, 34, 54), outline=HEDGE, ow=1.5, rad=27, parent='Progress', alpha=0.92)
    ink, px = tm('m3_hud.png', 'prog'); s.text('ProgressLabel', '오늘의 훈련', 'Bold', px, WHITE, ink=ink, parent='Progress')
    s.line('ProgressDivider', (765, 28, 766.5, 50), (170, 178, 190), alpha=0.85, parent='Progress')
    ink, px = tm('m3_hud.png', 'prog_n'); s.text('ProgressCount', '1 / 4', 'Bold', px, WHITE, ink=ink, parent='Progress', var=True)
    for i, (x0, x1) in enumerate([(868, 920), (929, 978), (985, 1034), (1043, 1093)]):
        if i == 0:
            s.btn('ProgressSeg%d' % (i + 1), (x0, 29, x1, 48), style='orange', rad=9, parent='Progress')
        else:
            s.box('ProgressSeg%d' % (i + 1), (x0, 29, x1, 48), (103, 110, 124), rad=9, parent='Progress')
    # pause / gift / calendar (top right)
    s.group('TopRight', (1436, 11, 1642, 174), anchor=(1, 0))
    s.btn('Btn_Pause', (1445, 11, 1642, 69), style='box', rad=22, fill=(24, 38, 58), outline=HEDGE, alpha=0.92, parent='TopRight')
    s.img('PauseIcon', 'T_UI_Icon_Pause', parent='Btn_Pause')
    ink, px = tm('m3_hud.png', 'pause'); s.text('PauseText', '일시정지', 'Bold', px, WHITE, ink=ink, parent='Btn_Pause')
    s.btn('Btn_Gift', (1436, 89, 1524, 173), style='box', rad=16, fill=(22, 35, 52), outline=(176, 184, 196), ow=2.0, alpha=0.92, parent='TopRight')
    s.img('GiftIcon', 'T_UI_Icon_Gift_O', parent='Btn_Gift')
    s.btn('Btn_Calendar', (1549, 89, 1636, 173), style='box', rad=16, fill=(22, 35, 52), outline=(176, 184, 196), ow=2.0, alpha=0.92, parent='TopRight')
    s.img('CalendarIcon', 'T_UI_Icon_Calendar_O', parent='Btn_Calendar')
    # exercise banner
    s.group('Banner', (370, 87, 1301, 195), anchor=(0.5, 0))
    s.box('BannerBg', (370, 87, 1301, 195), (24, 36, 57), outline=HEDGE, ow=1.6, rad=18, parent='Banner', alpha=0.93)
    s.img('BannerIcon', 'T_UI_Ex_Squat', parent='Banner')
    s.line('BannerDivA', (554.5, 110, 556, 172), (170, 178, 190), alpha=0.85, parent='Banner')
    ink, px = tm('m3_hud.png', 'ex'); s.text('BannerName', '스쿼트', 'Black', px, WHITE, ink=ink, parent='Banner', shadow=(0, 2, 0.45), var=True)
    s.btn('Pill_BannerBody', (757, 115, 876, 170), style='orange', rad=27, parent='Banner')
    s.text('BannerBodyText', '하체', 'Black', 33, DARK, at=(816.5, 142.5), align='C', parent='Pill_BannerBody')
    s.line('BannerDivB', (927, 110, 928.5, 172), (170, 178, 190), alpha=0.85, parent='Banner')
    ink, px = tm('m3_hud.png', 'cnt3'); s.text('BannerCount', '3', 'Black', px, (255, 176, 40), ink=ink, align='R', parent='Banner', shadow=(0, 2, 0.45), var=True)
    ink, px = tm('m3_hud.png', 'cnt15'); s.text('BannerTarget', '/ 15회', 'Black', px, WHITE, ink=ink, parent='Banner', shadow=(0, 2, 0.45), var=True)
    # left: exercise order
    s.group('OrderPanel', (36, 275, 425, 672), anchor=(0, 0.5))
    s.box('OrderPanelBg', (36, 275, 425, 672), HP, outline=HEDGE, ow=1.5, rad=16, parent='OrderPanel', alpha=0.93)
    s.img('OrderIcon', 'T_UI_Icon_Clipboard', rect=(72, 288, 112, 331), parent='OrderPanel')
    ink, px = tm('m3_hud.png', 'order'); s.text('OrderTitle', '운동 순서', 'Black', px, WHITE, ink=ink, parent='OrderPanel', shadow=(0, 2, 0.45))
    rows = [(347, 417, 'T_UI_Ex_Squat', 48, '스쿼트', '15회', 27.5, 26), (428, 494, 'T_UI_Ex_Plank', 33, '플랭크', '1분', 28, 26),
            (505, 572, 'T_UI_Ex_Lunge', 46, '런지', '15회', 27, 26), (583, 650, 'T_UI_Ex_Oblique', 36, '오블리크', '10회 × 2', 27, 23)]
    for i, (y0, y1, tex, ih, nm, cnt, pxn, pxc) in enumerate(rows):
        k = i + 1; yc = (y0 + y1) / 2; act = k == 1
        s.group('Order%d' % k, (51, y0, 412, y1), parent='OrderPanel')
        s.box('Order%dBg' % k, (51, y0, 412, y1), (86, 62, 35) if act else (21, 32, 49), outline=(250, 184, 61) if act else (95, 108, 128), ow=2.6 if act else 1.4, rad=11, parent='Order%d' % k)
        s.img('Order%dIcon' % k, tex, center=(112, yc), h=ih, parent='Order%d' % k)
        s.text('Order%dName' % k, nm, 'Bold', pxn, WHITE, at=(166, yc - 0.5), parent='Order%d' % k, var=True)
        s.text('Order%dCount' % k, cnt, 'Bold', pxc, WHITE, at=(392, yc - 0.5), align='R', parent='Order%d' % k, var=True)
    # right: next exercise
    s.group('NextPanel', (1338, 304, 1642, 575), anchor=(1, 0.5))
    s.box('NextPanelBg', (1338, 304, 1642, 575), HP, outline=HEDGE, ow=1.5, rad=16, parent='NextPanel', alpha=0.93)
    s.img('NextIcon', 'T_UI_Icon_FastForward', parent='NextPanel')
    ink, px = tm('m3_hud.png', 'next'); s.text('NextTitle', '다음 운동', 'Black', px, WHITE, ink=ink, parent='NextPanel', shadow=(0, 2, 0.45))
    s.box('NextCardBg', (1352, 366, 1629, 563), (18, 31, 48), outline=(90, 104, 126), ow=1.4, rad=12, parent='NextPanel')
    s.img('NextExIcon', 'T_UI_Ex_Plank', parent='NextPanel')
    ink, px = tm('m3_hud.png', 'next_name'); s.text('NextName', '플랭크', 'Black', px, WHITE, ink=ink, align='C', parent='NextPanel', var=True)
    s.line('NextDivider', (1424, 514, 1559, 515.5), (150, 160, 178), alpha=0.8, parent='NextPanel')
    ink, px = tm('m3_hud.png', 'next_t'); s.text('NextAmount', '1분', 'Bold', px, WHITE, ink=ink, align='C', parent='NextPanel', var=True)
    # feedback toast
    s.group('Toast', (668, 764, 996, 824), anchor=(0.5, 1))
    s.box('ToastBg', (668, 764, 996, 824), (162, 232, 179), outline=(214, 250, 222), ow=2.0, rad=30, parent='Toast')
    s.img('ToastIcon', 'T_UI_Icon_Check', parent='Toast')
    ink, px = tm('m3_hud.png', 'toast'); s.text('ToastText', '좋은 자세예요!', 'Black', px, (22, 50, 30), ink=ink, parent='Toast', var=True)
    # subtitle bar
    s.group('Subtitle', (317, 836, 1353, 913), anchor=(0.5, 1))
    s.box('SubtitleBg', (317, 836, 1353, 913), (22, 34, 51), outline=(150, 160, 178), ow=1.5, rad=38, parent='Subtitle', alpha=0.93)
    s.btn('Pill_Speaker', (397, 853, 498, 896), style='orange', rad=21, parent='Subtitle')
    ink, px = tm('m3_hud.png', 'sub_name'); s.text('SpeakerText', '버니', 'Bold', px, DARK, ink=ink, align='C', parent='Pill_Speaker', var=True)
    s.line('SubtitleDivider', (526, 852, 527.5, 897), (170, 178, 190), alpha=0.85, parent='Subtitle')
    ink, px = tm('m3_hud.png', 'sub'); s.text('SubtitleText', '좋아! 천천히 앉았다가 일어나 보자!', 'Bold', px, WHITE, ink=ink, parent='Subtitle', var=True)
    # bottom-right OK hint
    s.group('OkHint', (1462, 852, 1640, 905), anchor=(1, 1))
    s.img('OkHintIcon', 'T_UI_Hint_OK', center=(1492, 878.5), h=47, parent='OkHint')
    ink, px = tm('m3_hud.png', 'okp'); s.text('OkHintText', '일시정지', 'Bold', px, WHITE, ink=ink, parent='OkHint', shadow=(0, 2, 0.45))
    return s
if __name__ == '__main__':
    s = build_hud()
    json.dump(s.dump(), open('x/spec_WBP_TrainingHUD.json', 'w'), ensure_ascii=False, indent=0)
    compare(s.dump(), 'x/cmp_hud.png', bgsrc='../prev/prev_v10.png')
    print(len(s.els), 'elements')
