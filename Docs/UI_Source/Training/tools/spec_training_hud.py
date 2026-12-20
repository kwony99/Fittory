# spec_training_hud.py - WBP_TrainingHUD rebuilt from the new mockups n06 (training) / n07 (paused, camera folded) (2026-11-24, HANDOFF 18-6)
# Needs uispec.py (widget type, 'vis' on any element), x/m67.json (measure67.py), x/icons67.json (icon ink boxes) and the textures in
# x/out/ (home ones + T_UI_SetupPanel9 + make_hud_tex.py output).
#   python3 spec_training_hud.py [build|n06|n07|six]
#     build -> x/spec_WBP_TrainingHUD.json (the start state the graph begins from) + x/prev_hud_build.png
#     n06 / n07 / six -> preview only: x/prev_hud_<state>.png (top = mockup or nothing, bottom = spec drawn on the gym picture)
#     every run prints the UI score: mean |spec - mockup| inside the mockup's UI boxes (n06 / n07 only)
# Layout (mockup px 1672 x 941, n06 unless noted):
#   TitleBar "훈련소" (dumbbell + text) · Progress pill "오늘의 훈련 | 1 / 4" + Seg0..5 (the graph lays out N segments in the
#   868..1093 track, done + current = orange) · TopRight: Btn_Pause "‖ 일시정지", Btn_Gift, Btn_Calendar
#   Banner: one group per exercise BannerEx<e> (icon, divider, name, body-part pill; long names get a smaller font / compact pill
#   so the pill stays left of the count divider), BannerCount (orange, right-aligned) + BannerTarget "/ 15회"
#   SidePill under the banner's right end (oblique left / right counts, lunge "N 키" hint), hidden at start
#   OrderPanel "운동 순서": 6 row slots Row0..5 (Bg, Cur = brown + orange outline, Icon = square exercise picture, Done = green check,
#   Name, Count); the graph shows N rows and sets OrderPanelBg's height
#   Camera panel (n07 width 1247.5..1635.5 for both states: the video area is exactly 3:4 like the camera feed and the header
#   does not jump when folding): CamOpen (header button Btn_CamClose with ^, CamView = WBP_CameraView) / CamClosed (pill Btn_CamOpen with v)
#   ToastGood (green, check) / ToastWarn (amber, !) at the n06 toast place, Subtitle bar "버니 | <line>" (SubText)
#   PausePopup (n07): Dim (DimTint, blocks clicks) + popup "‖ 일시정지", Btn_Resume (orange, ▶ 계속하기), Btn_Home (🏠 홈 화면으로)
import json, sys, copy, numpy as np
from PIL import Image
from uispec import *
M = json.load(open('x/m67.json', encoding='utf-8'))
IC = json.load(open('x/icons67.json', encoding='utf-8'))
PANEL = (5, 38, 62); EDGE = (62, 98, 126); PANEL_A = 0.94
ROWFILL = (17, 50, 72); ROWEDGE = (40, 74, 100); CURFILL = (80, 57, 33); CUREDGE = (245, 165, 50)
SEG_GREY = (87, 108, 133); SEG_ORANGE = (253, 141, 25)
COUNT_O = (247, 165, 60); TAGDARK = (28, 14, 4); DIVC = (103, 129, 152); DIVC2 = (89, 117, 142)
TOAST_G = (162, 237, 184); TOAST_GE = (205, 250, 225); TOAST_GT = (12, 44, 18)
TOAST_W = (255, 214, 150); TOAST_WE = (255, 240, 206); TOAST_WT = (92, 52, 8)
CHEV = (191, 213, 231); POP_FILL = (2, 35, 61); POP_EDGE = (96, 146, 186); HOME_FILL = (4, 45, 74); HOME_EDGE = (100, 150, 190)
NR = 27.87                                                   # T_UI_SetupPanel9: rad 27.87 mockup px = visual corner 18
# exercise catalog = BP_HomeManager ExNames / ExCounts / ExTags / ExIcons (0 스쿼트 1 점프 스쿼트 2 런지 3 오블리크 4 와이드 스쿼트)
CAT = [('스쿼트', '15회', '하체', 'T_UI_Ex_Squat', 'T_UI_ExSq_Squat'), ('점프 스쿼트', '10회', '하체', 'T_UI_Ex_JumpSquat', 'T_UI_ExSq_JumpSquat'),
       ('런지', '15회', '하체', 'T_UI_Ex_Lunge', 'T_UI_ExSq_Lunge'), ('오블리크', '10회 × 2', '코어', 'T_UI_Ex_Oblique', 'T_UI_ExSq_Oblique'),
       ('와이드 스쿼트', '15회', '하체', 'T_UI_Ex_WideSquat', 'T_UI_ExSq_WideSquat')]
TARGETS = ['/ 15회', '/ 10회', '/ 15회', '/ 20회', '/ 15회']
BANNER_ICON_H = [85, 85, 80, 58, 77]                         # n06 squat icon ink 79 px high (texture with its soft edge: 85); the others in proportion
ROW_Y0, ROW_P, ROW_H = 347.0, 78.67, 68.0                    # n06 rows: tops 347 / 428 / 505 / 583
ORDER_TOP, ORDER_PAD = 274.5, 21.5                           # panel top, space under the last row
SEG_X0, SEG_X1, SEG_Y0, SEG_Y1, SEG_GAP = 868.0, 1093.0, 28.0, 49.0, 8.0
CAM = (1247.5, 273.5, 1635.5, 835.5); CAM_HDR_B = 343.5; VIDEO = (1263.0, 344.5, 1620.5, 820.5)
TOAST = (668.5, 763.5, 995.5, 821.5)
def order_bottom(n):
    return ROW_Y0 + (n - 1) * ROW_P + ROW_H + ORDER_PAD
def seg_rect(k, n):
    w = (SEG_X1 - SEG_X0 - (n - 1) * SEG_GAP) / n
    x = SEG_X0 + k * (w + SEG_GAP)
    return (x, SEG_Y0, x + w, SEG_Y1)
def place(s, name, tex, ink, parent=None, tint=None, anchor=None):
    # put the texture so that its own ink (alpha > 128) lands on the measured ink box (scaled by height)
    a = np.asarray(Image.open(TEXD + tex + '.png').convert('RGBA'))[..., 3]
    ys, xs = np.where(a > 128); tx0, ty0, tx1, ty1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    k = (ink[3] - ink[1]) / float(ty1 - ty0)
    H, W = a.shape
    cx = (ink[0] + ink[2]) / 2.0
    x0 = cx - ((tx0 + tx1) / 2.0) * k
    rect = (x0, ink[1] - ty0 * k, x0 + W * k, ink[1] + (H - ty0) * k)
    return s.img(name, tex, rect=rect, tint=tint, parent=parent, anchor=anchor)
def mtext(s, name, key, color, parent, text=None, weight=None, px=None, shadow=None, align='L', var=False, dx=0):
    d = M[key]; ink = list(d['ink']); ink[0] += dx; ink[2] += dx
    return s.text(name, text or d['text'], weight or d['weight'], px or d['px'], color, ink=ink, parent=parent, shadow=shadow, align=align, var=var)
def setp(s, name, **kv):
    for e in s.els:
        if e['name'] == name:
            e.update(kv); return
    raise KeyError(name)
def text_w(weight, px, t):
    return font(weight, px).getlength(t)
def banner_layout(e):
    """per exercise: icon centre x, divider A x, name left x, name font px, pill rect width/height, pill gap, tag font px"""
    nm = CAT[e][0]; w = text_w('Black', 48.5, nm)
    if 591 + w + 33 + 118 <= 902:                            # n06 layout (스쿼트 / 런지)
        return dict(icx=490.0, div=555.0, x0=591.0, f=48.5, pw=118.0, ph=53.0, gap=33.0, tf=28.0)
    pw, ph, gap = 100.0, 49.0, 22.0                          # compact pill
    for div in (555.0, 545.0, 535.0, 530.0):
        x0 = div + 20.0; avail = 910.0 - pw - gap - x0
        f = min(48.5, 48.5 * avail / w)
        if f >= 42.0 or div == 530.0:
            return dict(icx=490.0 - (555.0 - div) * 0.6, div=div, x0=x0, f=round(f * 2) / 2, pw=pw, ph=ph, gap=gap, tf=26.0)
SIDE_TEXTS = ['왼쪽 10 / 10  ·  오른쪽 10 / 10', '런지는 N 키를 누르면 완료']
def build(state='build', routine=(0, 1, 2, 3), cur=0, mock_rows=False):
    s = Screen('WBP_TrainingHUD', 'n06_hud.png')
    n = len(routine)
    # ---- title (top left) ----
    s.group('TitleBar', (40, 14, 262, 72), anchor=(0, 0))
    place(s, 'TitleIcon', 'T_UI_Icon_Dumbbell_O', IC['dumb6'], parent='TitleBar')
    mtext(s, 'TitleText', 'n06:title', WHITE, 'TitleBar', shadow=(0, 2, 0.45))
    # ---- progress pill (top centre) ----
    s.group('Progress', (524, 11, 1149, 67), anchor=(0.5, 0))
    s.box('ProgressBg', (524, 11, 1149, 67), PANEL, outline=EDGE, ow=1.5, rad=28, parent='Progress', alpha=PANEL_A)
    mtext(s, 'ProgressLabel', 'n06:prog', WHITE, 'Progress')
    s.line('ProgressDiv', (761.75, 27, 763.25, 51), (68, 103, 128), parent='Progress')
    mtext(s, 'ProgressText', 'n06:prog_n', WHITE, 'Progress', text='%d / %d' % (cur + 1, n), var=True)
    for k in range(6):
        r = seg_rect(k, n) if k < n else seg_rect(k, 6)
        s.box('Seg%d' % k, r, SEG_ORANGE if k <= cur else SEG_GREY, rad=10.5, parent='Progress')
        setp(s, 'Seg%d' % k, var=True, vis=k < n)
    # ---- pause / gift / calendar (top right) ----
    s.group('TopRight', (1436, 11, 1643, 174), anchor=(1, 0))
    s.btn('Btn_Pause', (1444, 11, 1643, 70), style='box', rad=29.5, fill=PANEL, outline=EDGE, ow=1.5, alpha=PANEL_A, parent='TopRight')
    place(s, 'PauseIcon', 'T_UI_Icon_Pause', IC['pausebtn6'], parent='Btn_Pause')
    mtext(s, 'PauseText', 'n06:pause', WHITE, 'Btn_Pause')
    s.btn('Btn_Gift', (1436, 89, 1525, 174), style='box', rad=16, fill=PANEL, outline=EDGE, ow=1.5, alpha=PANEL_A, parent='TopRight')
    place(s, 'GiftIcon', 'T_UI_Icon_Gift_O', IC['gift6'], parent='Btn_Gift')
    s.btn('Btn_Calendar', (1548, 89, 1638, 174), style='box', rad=16, fill=PANEL, outline=EDGE, ow=1.5, alpha=PANEL_A, parent='TopRight')
    place(s, 'CalendarIcon', 'T_UI_Icon_Calendar_O', IC['cal6'], parent='Btn_Calendar')
    # ---- exercise banner ----
    s.group('Banner', (370, 87, 1301, 195), anchor=(0.5, 0))
    s.nine('BannerBg', (370, 87, 1301, 195), rad=NR, tex='T_UI_SetupPanel9', parent='Banner')
    ex_cur = routine[cur]
    for e in range(5):
        L = banner_layout(e); g = 'BannerEx%d' % e
        s.group(g, (370, 87, 928, 195), parent='Banner', vis=(e == ex_cur)); setp(s, g, var=True)
        nm, _, tag, tex, _ = CAT[e]
        s.img(g + 'Icon', tex, center=(L['icx'], 141.5), h=BANNER_ICON_H[e], parent=g)
        s.line(g + 'Div', (L['div'] - 0.75, 110, L['div'] + 0.75, 172), DIVC, parent=g)
        if e == 0:
            mtext(s, g + 'Name', 'n06:ex', WHITE, g, shadow=(0, 2, 0.45))
        else:
            s.text(g + 'Name', nm, 'Black', L['f'], WHITE, at=(L['x0'], 140.5), parent=g, shadow=(0, 2, 0.45))
        nm_e = [x for x in s.els if x['name'] == g + 'Name'][0]
        name_right = nm_e['pos'][0] + nm_e['adv']
        px0 = 758.0 if e == 0 else name_right + L['gap']
        pr = (px0, 142.5 - L['ph'] / 2, px0 + L['pw'], 142.5 + L['ph'] / 2)
        s.nine(g + 'Tag', pr, rad=L['ph'] / 2, parent=g)
        s.text(g + 'TagText', tag, 'Bold', L['tf'], TAGDARK, at=((pr[0] + pr[2]) / 2, 142.5), align='C', parent=g)
    s.line('BannerDivB', (927.25, 110, 928.75, 172), DIVC2, parent='Banner')
    mtext(s, 'BannerCount', 'n06:cnt', COUNT_O, 'Banner', align='R', shadow=(0, 2, 0.45), var=True)
    mtext(s, 'BannerTarget', 'n06:cnt_t', WHITE, 'Banner', text=TARGETS[ex_cur], shadow=(0, 2, 0.45), var=True)
    # ---- side pill (oblique left / right, lunge N key) ----
    sw = max(text_w('Bold', 23, t) for t in SIDE_TEXTS) + 44
    sp = (1301 - sw, 203, 1301, 245)
    s.group('SidePill', sp, anchor=(0.5, 0), vis=state == 'six'); setp(s, 'SidePill', var=True)
    s.box('SidePillBg', sp, PANEL, outline=EDGE, ow=1.5, rad=21, parent='SidePill', alpha=PANEL_A)
    s.text('SideText', '왼쪽 4 / 10  ·  오른쪽 2 / 10', 'Bold', 23, WHITE, at=((sp[0] + sp[2]) / 2, 224), align='C', parent='SidePill', var=True)
    # ---- 운동 순서 ----
    s.group('OrderPanel', (36, ORDER_TOP, 425.5, order_bottom(6)), anchor=(0, 0))
    s.nine('OrderPanelBg', (36, ORDER_TOP, 425.5, order_bottom(n)), rad=NR, tex='T_UI_SetupPanel9', parent='OrderPanel')
    setp(s, 'OrderPanelBg', var=True)
    place(s, 'OrderIcon', 'T_UI_Icon_Clipboard', IC['clip6'], parent='OrderPanel')
    mtext(s, 'OrderTitle', 'n06:order', WHITE, 'OrderPanel', shadow=(0, 2, 0.45))
    MOCK = [('스쿼트', '15회', 'T_UI_ExSq_Squat'), ('플랭크', '1분', 'T_UI_ExSq_Plank'), ('런지', '15회', 'T_UI_ExSq_Lunge'), ('오블리크', '10회 × 2', 'T_UI_ExSq_Oblique')]
    for k in range(6):
        y0 = ROW_Y0 + k * ROW_P; yc = y0 + ROW_H / 2
        ex = routine[k] if k < n else 0
        nm, cnt, _, _, sq = CAT[ex]
        if mock_rows and k < 4:
            nm, cnt, sq = MOCK[k]
        g = 'Row%d' % k
        s.group(g, (51.5, y0, 412, y0 + ROW_H), parent='OrderPanel', vis=k < n); setp(s, g, var=True)
        s.box(g + 'Bg', (51.5, y0, 412, y0 + ROW_H), ROWFILL, outline=ROWEDGE, ow=1.4, rad=11, parent=g)
        s.box(g + 'Cur', (51.5, y0, 412, y0 + ROW_H), CURFILL, outline=CUREDGE, ow=2.6, rad=11, parent=g); setp(s, g + 'Cur', var=True, vis=k == cur)
        s.img(g + 'Icon', sq, rect=(112 - 32, yc - 32, 112 + 32, yc + 32), parent=g); setp(s, g + 'Icon', var=True, vis=k >= cur or state == 'build')
        s.img(g + 'Done', 'T_UI_Icon_CheckG', center=(112, yc), h=30, parent=g); setp(s, g + 'Done', var=True, vis=k < cur and state != 'build')
        s.text(g + 'Name', nm, 'Bold', 27.5, WHITE, at=(165, yc - 0.5), parent=g, var=True)
        s.text(g + 'Count', cnt, 'Bold', 26.0, WHITE, at=(392, yc - 0.5), align='R', parent=g, var=True)
    # ---- 내 자세 보기 (camera) ----
    cam_open = state != 'n07'
    s.group('CamOpen', CAM, anchor=(1, 0), vis=cam_open); setp(s, 'CamOpen', var=True)
    s.nine('CamOpenBg', CAM, rad=31, tex='T_UI_SetupPanel9', parent='CamOpen')
    s.box('CamFrame', (VIDEO[0] - 1.5, VIDEO[1] - 1.0, VIDEO[2] + 1.5, VIDEO[3] + 1.5), (2, 18, 32), outline=(52, 86, 112), ow=1.5, rad=4, parent='CamOpen')
    s.widget('CamView', VIDEO, '/Game/_Jelly/UI/WBP_CameraView.WBP_CameraView_C', parent='CamOpen')
    s.btn('Btn_CamClose', (CAM[0], CAM[1], CAM[2], CAM_HDR_B), style='none', rad=20, parent='CamOpen')
    place(s, 'CamOpenIcon', 'T_UI_Icon_Camera_O', IC['cam7'], parent='Btn_CamClose')
    mtext(s, 'CamOpenTitle', 'n07:campill', WHITE, 'Btn_CamClose', px=M['n06:cam']['px'])
    place(s, 'CamOpenChev', 'T_UI_Icon_ChevUp', IC['chev6'], tint=CHEV, parent='Btn_CamClose')
    s.group('CamClosed', (CAM[0], CAM[1], CAM[2], 345.5), anchor=(1, 0), vis=not cam_open); setp(s, 'CamClosed', var=True)
    s.btn('Btn_CamOpen', (CAM[0], CAM[1], CAM[2], 345.5), style='box', rad=36, fill=PANEL, outline=EDGE, ow=1.5, alpha=PANEL_A, parent='CamClosed')
    place(s, 'CamClosedIcon', 'T_UI_Icon_Camera_O', IC['cam7'], parent='Btn_CamOpen')
    mtext(s, 'CamClosedTitle', 'n07:campill', WHITE, 'Btn_CamOpen', px=M['n06:cam']['px'])
    place(s, 'CamClosedChev', 'T_UI_Icon_ChevDown', IC['chev7'], tint=CHEV, parent='Btn_CamOpen')
    # ---- toasts ----
    s.group('ToastGood', TOAST, anchor=(0.5, 1), vis=state in ('n06', 'n07')); setp(s, 'ToastGood', var=True)
    s.box('ToastGoodBg', TOAST, TOAST_G, outline=TOAST_GE, ow=2.0, rad=29, parent='ToastGood')
    place(s, 'ToastGoodIcon', 'T_UI_Icon_Check', IC['check6'], parent='ToastGood')
    mtext(s, 'ToastGoodText', 'n06:toast', TOAST_GT, 'ToastGood', var=True)
    wt = '조금 더 깊이 앉아 봐요'; tw = text_w('Bold', 31.0, wt); ww = 34 + 12 + tw + 2 * 30
    TW = (832.0 - ww / 2, TOAST[1], 832.0 + ww / 2, TOAST[3])
    s.group('ToastWarn', TW, anchor=(0.5, 1), vis=state == 'six'); setp(s, 'ToastWarn', var=True)
    s.box('ToastWarnBg', TW, TOAST_W, outline=TOAST_WE, ow=2.0, rad=29, parent='ToastWarn')
    s.img('ToastWarnIcon', 'T_UI_Icon_Warn', center=(TW[0] + 30 + 17, 792.5), h=34, parent='ToastWarn')
    s.text('ToastWarnText', wt, 'Bold', 31.0, TOAST_WT, at=(TW[0] + 30 + 34 + 12, 792.5), parent='ToastWarn', var=True)
    # ---- subtitle (bunny's line) ----
    s.group('Subtitle', (426.5, 835.5, 1188.5, 910.5), anchor=(0.5, 1))
    s.box('SubtitleBg', (426.5, 835.5, 1188.5, 910.5), PANEL, outline=EDGE, ow=1.5, rad=37.5, parent='Subtitle', alpha=PANEL_A)
    s.nine('SpeakerPill', (462.5, 850, 571.5, 895.5), rad=22.75, parent='Subtitle')
    s.text('SpeakerText', '버니', 'Bold', M['n06:speaker']['px'], TAGDARK, at=(517, 873), align='C', parent='Subtitle')
    s.line('SubtitleDiv', (599.25, 852, 600.75, 894), (222, 240, 255), parent='Subtitle')
    mtext(s, 'SubText', 'n06:sub', WHITE, 'Subtitle', var=True)
    # ---- pause popup (n07) ----
    s.group('PausePopup', (0, 0, 1672, 941), vis=state == 'n07'); setp(s, 'PausePopup', var=True, stretch_xy=True)
    s.group('Dim', (0, 0, 1672, 941), parent='PausePopup'); setp(s, 'Dim', stretch_xy=True)
    s.box('DimTint', (0, 0, 1672, 941), (2, 20, 45), rad=0, parent='Dim', alpha=0.51)
    s.group('Popup', (548, 283.5, 1122.5, 635.5), parent='PausePopup', anchor=(0.5, 0.5))
    s.box('PopupBg', (548, 283.5, 1122.5, 635.5), POP_FILL, outline=POP_EDGE, ow=3.0, rad=28, parent='Popup')
    place(s, 'PopupIcon', 'T_UI_Icon_Pause', IC['pause7'], tint=(249, 159, 37), parent='Popup')
    mtext(s, 'PopupTitle', 'n07:ptitle', WHITE, 'Popup', shadow=(0, 2, 0.45))
    s.btn('Btn_Resume', (595.5, 398.5, 1075.5, 486), style='orange', rad=24, parent='Popup')
    place(s, 'ResumeIcon', 'T_UI_Icon_Play', IC['play7'], tint=(8, 30, 50), parent='Btn_Resume')
    mtext(s, 'ResumeText', 'n07:resume', TAGDARK, 'Btn_Resume')
    s.btn('Btn_Home', (595.5, 507.5, 1075.5, 598.5), style='box', rad=26, fill=HOME_FILL, outline=HOME_EDGE, ow=2.5, parent='Popup')
    place(s, 'HomeIcon', 'T_UI_Icon_Home_O', IC['home7'], parent='Btn_Home')
    mtext(s, 'HomeText', 'n07:home', WHITE, 'Btn_Home')
    return s
# ---------------- preview + score ----------------
UI_BOXES = [(40, 8, 266, 80), (518, 3, 1156, 75), (1436, 3, 1649, 79), (361, 80, 1309, 204), (1428, 82, 1534, 182), (1540, 82, 1648, 182),
            (34, 266, 433, 679), (660, 755, 1004, 832), (420, 829, 1195, 919)]
CAM_N06 = (1313, 266, 1643, 845)          # the part of the n06 camera panel the n07-width panel shares (x from the n06 video edge)
POPUP_N07 = [(548, 283, 1123, 636), (1313, 273, 1636, 346)]
def score(r, mock, boxes):
    a = np.asarray(r.convert('RGB')).astype(float); b = np.asarray(mock.convert('RGB')).astype(float)
    m = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in boxes:
        m[int(y0):int(y1), int(x0):int(x1)] = True
    return float(np.abs(a - b)[m].mean())
def gym_bg():
    # the filled gym picture at mockup size (make_gym_train_bg.py writes x/gym_train_bg_1672.png; else the 1920 texture scaled)
    try:
        return Image.open('x/gym_train_bg_1672.png').convert('RGB')
    except FileNotFoundError:
        return Image.open('T_Gym_TrainBg.png').convert('RGB').resize((1672, 941), Image.LANCZOS)
def plank_square():
    # preview only (the n06 / n07 mockups still show 플랭크 in row 2): the plank pictogram in the 128 square
    import os
    if not os.path.exists(TEXD + 'T_UI_ExSq_Plank.png'):
        src = Image.open(TEXD + 'T_UI_Ex_Plank.png').convert('RGBA'); ww = 128; hh = int(round(src.height * ww / src.width))
        sq = Image.new('RGBA', (128, 128), (255, 255, 255, 0)); sq.alpha_composite(src.resize((ww, hh), Image.LANCZOS), (0, (128 - hh) // 2))
        sq.save(TEXD + 'T_UI_ExSq_Plank.png')
    META.setdefault('T_UI_ExSq_Plank', {'size_px': [128, 128], 'offset': [0, 0]})
def preview(state):
    plank_square()
    if state == 'six':
        d = build('six', routine=(0, 1, 2, 3, 4, 1), cur=3).dump()
    else:
        d = build(state, mock_rows=state in ('n06', 'n07')).dump()
    bg = gym_bg()
    if state == 'six':
        r = render(d, bg).convert('RGB'); r.save('x/prev_hud_six.png'); return d, None
    mock = Image.open('n06_hud.png' if state in ('n06', 'build') else 'n07_pause.png').convert('RGB')
    r = render(d, bg).convert('RGB')
    if state == 'n07':
        boxes = POPUP_N07 + [(40, 8, 266, 80), (518, 3, 1156, 75), (1436, 3, 1649, 79), (34, 266, 433, 679)]
    else:
        boxes = UI_BOXES + [CAM_N06]
    sc = score(r, mock, boxes)
    W, H = mock.size
    sheet = Image.new('RGB', (W, H * 3)); sheet.paste(mock, (0, 0)); sheet.paste(r, (0, H)); sheet.paste(Image.blend(mock, r, 0.5), (0, 2 * H))
    sheet.save('x/prev_hud_%s.png' % state); r.save('x/prev_hud_%s_r.png' % state)
    return d, sc
if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'build'
    if st == 'empty':                         # the failing start: nothing drawn over the gym picture
        sc = score(gym_bg(), Image.open('n06_hud.png'), UI_BOXES + [CAM_N06])
        print('UI score n06 empty %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL')); sys.exit(0)
    if st == 'build':
        d = build('build').dump()
        json.dump(d, open('x/spec_WBP_TrainingHUD.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        r = render(d, gym_bg()).convert('RGB'); r.save('x/prev_hud_build.png')
        print(len(d['els']), 'elements ->', 'x/spec_WBP_TrainingHUD.json')
    else:
        d, sc = preview(st)
        print(st, len(d['els']), 'elements', '' if sc is None else 'UI score %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL'))
