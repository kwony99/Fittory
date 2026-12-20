# spec_training2.py - WBP_TrainingSetup rebuilt from the new mockups n04 (closed) / n05 (운동 추가 open) (2026-11-24, HANDOFF 18-5)
# 🆕 (2026-11-24, phase 6) + TopRight: Btn_Gift / Btn_Calendar (the HUD ones) -> 훈련 보상 / 훈련 기록 popups
# Needs uispec.py (scroll always / size_var, btn hover options), x/m45.json (text boxes measured on n04 / n05: measure45.py)
# and the textures in x/out/ (T_UI_Gym_SetupBg, T_UI_SetupPanel9, T_UI_PanelShadow, T_UI_Ex_JumpSquat + the home ones).
#   python3 spec_training2.py [closed|open|open6] -> x/spec_WBP_TrainingSetup.json (closed) + preview x/prev_setup_<state>.png
# Layout: full-screen gym picture, "← 훈련소" (back) top left,
#   오늘의 훈련 panel (RoutinePanel) placed where n04 has it (centre); with 운동 추가 open the graph moves it 376 px left (= n05),
#   운동 추가 panel (AddPanel) at the n05 place, collapsed until it slides in; it comes first (under RoutinePanel), so the moving
#   routine panel covers it while it fades in.
#   RoutineScroll: 6 row slots (Row0..Row5) in a vertical ScrollBox, 4 rows visible; the graph hides the unused rows and sets the
#   SizeBox height, so the bar only shows with 5 or 6 exercises.
#   ExScroll: the 4 exercises one can add with the bunny (스쿼트 / 와이드 스쿼트 / 런지 / 점프 스쿼트), whole rows are buttons
#   (hover = brown + orange outline, the + turns orange in the graph), 3 visible.
import json, sys, copy, numpy as np
from PIL import Image
from uispec import *
M = json.load(open('x/m45.json', encoding='utf-8'))
DX = 376                                     # n05 -> n04 shift of the 오늘의 훈련 panel
def place(s, name, tex, ink, parent=None, tint=None, anchor=None, cx=None):
    # put the texture so that its own ink (alpha > 128) lands on the measured ink box (scaled by height); cx: centre x instead of ink x
    a = np.asarray(Image.open(TEXD + tex + '.png').convert('RGBA'))[..., 3]
    ys, xs = np.where(a > 128); tx0, ty0, tx1, ty1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    k = (ink[3] - ink[1]) / float(ty1 - ty0)
    H, W = a.shape
    x0 = ink[0] - tx0 * k if cx is None else cx - ((tx0 + tx1) / 2.0) * k
    rect = (x0, ink[1] - ty0 * k, x0 + W * k, ink[1] + (H - ty0) * k)
    return s.img(name, tex, rect=rect, tint=tint, parent=parent, anchor=anchor)
def mtext(s, name, key, color, parent, dx=0, text=None, weight=None, px=None, shadow=None, align='L', var=False):
    d = M[key]; ink = list(d['ink']); ink[0] += dx; ink[2] += dx
    return s.text(name, text or d['text'], weight or d['weight'], px or d['px'], color, ink=ink, parent=parent, shadow=shadow, align=align, var=var)
def setp(s, name, **kv):
    for e in s.els:
        if e['name'] == name:
            e.update(kv); return
    raise KeyError(name)
ROWFILL = (23, 48, 71); ROWEDGE = (44, 71, 93); DIV = (107, 135, 159)
HANDLE = (40, 67, 90); HANDLE_EDGE = (62, 90, 112)
EXFILL = (24, 50, 73); EXEDGE = (50, 78, 100); EXHOT = (66, 44, 22); EXHOT_EDGE = (236, 158, 52)
SUBTXT = (222, 228, 236); LOCKC = (200, 210, 222)
# exercise catalog (= BP_HomeManager ExNames / ExCounts / ExIcons): 0 스쿼트 1 점프 스쿼트 2 런지 3 오블리크 4 와이드 스쿼트
CAT = [('스쿼트', '15회', 'T_UI_Ex_Squat'), ('점프 스쿼트', '10회', 'T_UI_Ex_JumpSquat'), ('런지', '15회', 'T_UI_Ex_Lunge'),
       ('오블리크', '10회 × 2', 'T_UI_Ex_Oblique'), ('와이드 스쿼트', '15회', 'T_UI_Ex_WideSquat')]
ADD_IDS = [0, 4, 2, 1]                       # the 운동 추가 list (bunny, 하체)
ROW_Y0, ROW_P, ROW_H = 278.5, 87.3, 68.0     # routine rows (n04 / n05 same y)
EX_Y0, EX_P, EX_H = 476.5, 92.5, 75.0        # add list rows
PANEL_L = (479.5, 151.5, 1192.5, 852.5)      # n04 place
PANEL_R = (841.5, 151.5, 1569.5, 852.5)
SHADOW_PAD, SHADOW_DY, NR = 20.42, 5.0, 27.87   # T_UI_PanelShadow / T_UI_SetupPanel9 drawn as 9-slice with 32 px corners
def shadow_rect(r):
    return (r[0] - SHADOW_PAD, r[1] - SHADOW_PAD + SHADOW_DY, r[2] + SHADOW_PAD, r[3] + SHADOW_PAD + SHADOW_DY)
def build(routine=(0, 1, 2, 3)):
    s = Screen('WBP_TrainingSetup', 'n04_setup.png')
    s.img('Bg', 'T_UI_Gym_SetupBg', rect=(0, 0, 1672, 941)); setp(s, 'Bg', stretch_xy=True)
    # ---- ← 훈련소 ----
    s.btn('Btn_Back', (90, 46, 290, 104), style='none', rad=14, anchor=(0, 0))
    place(s, 'BackIcon', 'T_UI_Icon_ArrowLeft', (104, 64, 137, 88), parent='Btn_Back')
    mtext(s, 'BackText', 'n05:back', WHITE, 'Btn_Back', shadow=(0, 2, 0.45))
    # ---- 운동 추가 (n05 place, collapsed until opened) ----
    s.group('AddPanel', PANEL_R, anchor=(0.5, 0.5), vis=False); setp(s, 'AddPanel', var=True)
    s.nine('AddShadow', shadow_rect(PANEL_R), rad=NR, tex='T_UI_PanelShadow', parent='AddPanel')
    s.nine('AddPanelBg', PANEL_R, rad=NR, tex='T_UI_SetupPanel9', parent='AddPanel')
    place(s, 'AddPanelIcon', 'T_UI_Icon_Dumbbell_O', (889, 177, 948, 220), parent='AddPanel')
    mtext(s, 'AddPanelTitle', 'n05:addhdr', WHITE, 'AddPanel', shadow=(0, 2, 0.4))
    s.nine('TabBunny', (867.5, 256.5, 1050.5, 341.5), rad=14, parent='AddPanel')
    place(s, 'TabBunnyPortrait', 'T_UI_Portrait_Bunny', (0, 237, 0, 341), parent='AddPanel', cx=931)
    mtext(s, 'TabBunnyText', 'n05:bunnytab', DARK, 'AddPanel')
    for nm, r, tex, ink in [('Bear', (1065, 256.5, 1214.5, 341.5), 'T_UI_Icon_Bear', (1111, 274, 1166, 322)),
                            ('Girl', (1231.5, 256.5, 1381.5, 341.5), 'T_UI_Icon_Girl', (1273, 273, 1340, 328)),
                            ('Robot', (1398.5, 256.5, 1548.5, 341.5), 'T_UI_Icon_Robot', (1444, 270, 1503, 325))]:
        s.box('Tab%sBg' % nm, r, (19, 45, 68), outline=(55, 84, 108), ow=1.5, rad=14, parent='AddPanel')
        place(s, 'Tab%sIcon' % nm, tex, ink, parent='AddPanel')
        place(s, 'Tab%sLock' % nm, 'T_UI_Icon_Lock2', (r[2] - 31, r[3] - 33, r[2] - 14, r[3] - 11), tint=LOCKC, parent='AddPanel')
    s.box('ExListBg', (865.5, 365, 1549.5, 830), (11, 36, 59), outline=(29, 55, 80), ow=1.5, rad=14, parent='AddPanel')
    place(s, 'ExListPortrait', 'T_UI_Portrait_Bunny', (903, 373, 965, 455), parent='AddPanel')
    mtext(s, 'ExListTitle', 'n05:with', WHITE, 'AddPanel', shadow=(0, 2, 0.35))
    s.nine('BodyPill', (1319, 392, 1416, 434), rad=21, parent='AddPanel')
    mtext(s, 'BodyPillText', 'n05:hache', DARK, 'AddPanel')
    ch2 = (EX_Y0 - 457) + 3 * EX_P + EX_H + 6
    s.scroll('ExScroll', (870.5, 457, 1551, 751), (653, ch2), parent='AddPanel', horizontal=False, bar_pad=(14, 0, 0.5, 0), bar_w=13,
             track=(50, 78, 102), thumb=(215, 216, 220), bar_rad=6.5)
    for k, ex in enumerate(ADD_IDS):
        y0 = EX_Y0 + k * EX_P
        nm, cnt, tex = CAT[ex]
        b = s.btn('Btn_Ex%d' % k, (870.5, y0, 1523.5, y0 + EX_H), style='box', rad=12, fill=EXFILL, outline=EXEDGE, ow=1.5, parent='ExScroll',
                  hfill=EXHOT, houtline=EXHOT_EDGE, how=3.0, pfill=(88, 58, 26))
        s.img('Ex%dIcon' % k, tex, center=(943.5, y0 + 37), h=51, parent=b)
        s.line('Ex%dDivA' % k, (1018.5, y0 + 19, 1020, y0 + 54), DIV, parent=b)
        s.text('Ex%dName' % k, nm, 'Bold', 32.0, WHITE, at=(1052, y0 + 35.5), parent=b)
        s.line('Ex%dDivB' % k, (1260.5, y0 + 19, 1262, y0 + 54), DIV, parent=b)
        s.text('Ex%dCount' % k, cnt, 'Bold', 33.0, WHITE, at=(1347.5, y0 + 35.5), align='C', parent=b)
        place(s, 'Ex%dPlus' % k, 'T_UI_Icon_PlusCircle', (1456, y0 + 15, 1500, y0 + 58), parent=b)
        setp(s, 'Ex%dPlus' % k, var=True)
    s.text('FullNote', '오늘의 훈련은 최대 6개까지 넣을 수 있어요', 'Medium', 23.0, (255, 196, 96), at=(1207.5, 794), align='C', parent='AddPanel', var=True)
    # ---- 오늘의 훈련 (n04 place) ----
    s.group('RoutinePanel', PANEL_L, anchor=(0.5, 0.5)); setp(s, 'RoutinePanel', var=True)
    s.nine('RoutineShadow', shadow_rect(PANEL_L), rad=NR, tex='T_UI_PanelShadow', parent='RoutinePanel')
    s.nine('RoutinePanelBg', PANEL_L, rad=NR, tex='T_UI_SetupPanel9', parent='RoutinePanel')
    place(s, 'RoutineIcon', 'T_UI_Icon_Clipboard', (164 + DX, 174, 205 + DX, 218), parent='RoutinePanel')
    mtext(s, 'RoutineTitle', 'n05:today', WHITE, 'RoutinePanel', dx=DX, shadow=(0, 2, 0.4))
    mtext(s, 'RoutineSub', 'n05:recommend', SUBTXT, 'RoutinePanel', dx=DX)
    n = len(routine)
    ch = 4.5 + (max(n, 1) - 1) * ROW_P + ROW_H + 4.5
    s.scroll('RoutineScroll', (506.5, 274, 1188, 614), (662, ch), parent='RoutinePanel', horizontal=False, bar_pad=(5.5, 4, 6, 4), bar_w=8,
             track=(50, 78, 102), thumb=(215, 216, 220), bar_rad=4, always=False, size_var=True)
    setp(s, 'RoutineScroll', var=True)
    for k in range(6):
        y0 = ROW_Y0 + k * ROW_P; yc = y0 + 34
        nm, cnt, _ = CAT[routine[k] if k < n else 0]
        g = s.group('Row%d' % k, (506.5, y0, 1168.5, y0 + ROW_H), parent='RoutineScroll', vis=k < n); setp(s, g, var=True)
        s.box('Row%dBg' % k, (506.5, y0, 1168.5, y0 + ROW_H), ROWFILL, outline=ROWEDGE, ow=1.5, rad=10, parent=g)
        s.btn('Btn_Row%dUp' % k, (533, y0 + 12.5, 585.5, y0 + 54.5), style='box', rad=8, fill=HANDLE, outline=HANDLE_EDGE, parent=g)
        place(s, 'Row%dHandleIcon' % k, 'T_UI_Icon_Handle', (548, y0 + 24.5, 571, y0 + 44.5), parent='Btn_Row%dUp' % k)
        s.text('Row%dName' % k, nm, 'Bold', 35.5, WHITE, at=(626, yc), parent=g, var=True)
        s.line('Row%dDiv' % k, (853, y0 + 17.5, 854.5, y0 + 52.5), DIV, parent=g)
        s.text('Row%dCount' % k, cnt, 'Bold', 34.0, WHITE, at=(957, yc), align='C', parent=g, var=True)
        s.btn('Btn_Row%dRemove' % k, (1103.5, y0 + 10.5, 1151.5, y0 + 58.5), style='none', rad=24, parent=g)
        place(s, 'Row%dRemoveIcon' % k, 'T_UI_Icon_MinusCircle', (1109, y0 + 15.5, 1146, y0 + 53.5), parent='Btn_Row%dRemove' % k)
        setp(s, 'Row%dRemoveIcon' % k, var=True)
    s.btn('Btn_AddExercise', (507, 649, 1169, 716.5), style='box', rad=14, fill=(16, 40, 61), outline=(47, 71, 93), parent='RoutinePanel')
    place(s, 'AddExerciseIcon', 'T_UI_Icon_Plus', (383 + DX, 671, 410 + DX, 697), parent='Btn_AddExercise')
    mtext(s, 'AddExerciseText', 'n05:add', WHITE, 'Btn_AddExercise', dx=DX)
    s.btn('Btn_StartTraining', (507, 750, 1169, 827.5), style='orange', rad=15, parent='RoutinePanel')
    place(s, 'StartIcon', 'T_UI_Icon_Play', (359 + DX, 774, 388 + DX, 806), tint=DARK, parent='Btn_StartTraining')
    mtext(s, 'StartText', 'n05:start', DARK, 'Btn_StartTraining', dx=DX)
    # ---- 🆕 (2026-11-24, phase 6, HANDOFF 18-7) gift / calendar buttons top right, the training HUD's (spec_training_hud.py
    #      TopRight) moved up 56 px so they sit on the "← 훈련소" line (centre y 75); they open 훈련 보상 / 훈련 기록 (build_train_record.py 'setup')
    s.group('TopRight', (1436, 33, 1638, 118), anchor=(1, 0))
    s.btn('Btn_Gift', (1436, 33, 1525, 118), style='box', rad=16, fill=(5, 38, 62), alpha=0.94, outline=(62, 98, 126), ow=1.5, parent='TopRight')
    s.img('GiftIcon', 'T_UI_Icon_Gift_O', rect=(1458.1613, 49.2258, 1505.3871, 99.5484), parent='Btn_Gift')
    s.btn('Btn_Calendar', (1548, 33, 1638, 118), style='box', rad=16, fill=(5, 38, 62), alpha=0.94, outline=(62, 98, 126), ow=1.5, parent='TopRight')
    s.img('CalendarIcon', 'T_UI_Icon_Calendar_O', rect=(1568.8828, 47.4688, 1617.1172, 99.5313), parent='Btn_Calendar')
    return s
def open_state(d, offset_rows=0):
    # preview of n05: RoutinePanel and its children moved 376 px left, AddPanel shown, Btn_Ex0 hovered (orange +)
    d = copy.deepcopy(d)
    under = {'RoutinePanel'}
    for e in d['els']:
        if e.get('parent') in under:
            under.add(e['name'])
    for e in d['els']:
        if e['name'] in under:
            if 'rect' in e: e['rect'] = [e['rect'][0] - DX, e['rect'][1], e['rect'][2] - DX, e['rect'][3]]
            if 'pos' in e: e['pos'] = [e['pos'][0] - DX, e['pos'][1]]
        if e['name'] == 'AddPanel': e['vis'] = True
        if e['name'] == 'Btn_Ex0': e['preview_hover'] = True
        if e['name'] == 'Ex0Plus': e['tint'] = [236, 158, 52, 1.0]
        if e['name'] == 'FullNote': e['color'] = [0, 0, 0, 0.0]
    return d
def preview(d, out, src):
    mock = Image.open(src).convert('RGB').resize((1672, 941), Image.LANCZOS)
    base = Image.new('RGB', (1672, 941))
    r = render(d, base).convert('RGB')
    W, H = mock.size
    sheet = Image.new('RGB', (W, H * 2)); sheet.paste(mock, (0, 0)); sheet.paste(r, (0, H)); sheet.save(out)
    r.save(out.replace('.png', '_r.png'))
    return r
if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'closed'
    if st == 'open6':
        s = build(routine=(0, 1, 2, 3, 4, 0)); d = s.dump(); d = open_state(d)
        for e in d['els']:
            if e['name'] == 'FullNote': e['color'] = [255, 196, 96, 1.0]
        preview(d, 'x/prev_setup_open6.png', 'n05_setup_add.png')
    else:
        s = build(); d = s.dump()
        if st == 'closed':
            json.dump(d, open('x/spec_%s.json' % d['name'], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
            for e in d['els']:
                if e['name'] == 'FullNote': e['color'] = [0, 0, 0, 0.0]
            preview(d, 'x/prev_setup_closed.png', 'n04_setup.png')
        else:
            preview(open_state(d), 'x/prev_setup_open.png', 'n05_setup_add.png')
    print(d['name'], len(d['els']), 'elements', st)
