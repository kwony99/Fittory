# spec_locker.py - WBP_Locker layout (mockup px 1672x941, same style as the home screens; 2026-11-20, HANDOFF 16)
# Needs uispec.py + spec_home.py (Docs/UI_Source/Home/tools) and the locker textures (make_locker_tex.py) in x/out/.
# Dynamic parts are groups/buttons with var=True (WBP_Locker's graph shows/hides them):
#   Card<i>Sel (yellow frame), Card<i>Badge (착용 중), Card<i>Lock (잠김), Detail<i> (left info card texts),
#   Btn_Equip / EquipOn / EquipLocked (bottom of the panel), OwnedText ("6 / 6")
# python spec_locker.py [state] -> x/spec_WBP_Locker.json + x/cmp_locker_<state>.png (preview over a locker camera picture)
import sys
from uispec import *
from spec_home import tm
YEL = (255, 216, 74); PANEL = (15, 30, 48); CARD = (16, 31, 49); CARDEDGE = (90, 106, 128); GREY = (160, 175, 195)
SKINS = [  # name, picture, source pill, description (2 lines)
    ('기본 버니', 'T_UI_Skin_Default', '기본 의상', '왕관 헬멧과 빨간 반다나.', '버니의 첫 작업복이에요.'),
    ('요리사 버니', 'T_UI_Skin_Cook', '훈련소 퀘스트 보상', '딸기 장식 셰프 모자와 앞치마.', '땀 흘린 뒤엔 맛있는 간식!'),
    ('탐험가 버니', 'T_UI_Skin_Explorer', '스테이지 클리어 보상', '단풍잎 모자와 튼튼한 조끼.', '공장 구석구석을 탐험해요.'),
    ('경찰 버니', 'T_UI_Skin_Police', '훈련소 퀘스트 보상', '금빛 배지의 경찰 모자와 조끼.', '공장의 질서는 내가 지킨다!'),
    ('세일러 버니', 'T_UI_Skin_Sailor', '스테이지 클리어 보상', '닻 모자와 세일러 칼라.', '파도처럼 시원하게 달려요.'),
    ('겨울 버니', 'T_UI_Skin_Winter', '훈련소 퀘스트 보상', '털모자와 귀마개, 포근한 스웨터.', '추운 날에도 운동은 계속!'),
]
def topbar_locker(s):
    s.group('TopBar', (20, 10, 1650, 84), anchor=(0, 0), stretch_x=True)
    s.box('TopBarBg', (20, 10, 1650, 84), (19, 34, 54), outline=(98, 107, 122), ow=1.5, rad=22, parent='TopBar', alpha=0.94)
    s.img('Logo', 'T_UI_Logo_Fittory', parent='TopBar')
    s.btn('Btn_TopPlay', (340, 22, 522, 72), style='none', rad=25, parent='TopBar')
    s.img('TopPlayIcon', 'T_UI_Icon_Play', rect=(374, 34, 400, 61), parent='Btn_TopPlay')
    ink, px = tm('m1_home.png', 'topbar_play'); s.text('TopPlayText', '플레이', 'Bold', px, WHITE, ink=ink, parent='Btn_TopPlay')
    s.btn('Btn_Locker', (541, 22, 723, 72), style='orange', rad=25, parent='TopBar')
    s.img('LockerIcon', 'T_UI_Icon_Locker_M', rect=(574, 29, 610, 65), tint=DARK, parent='Btn_Locker')
    s.text('LockerText', '라커룸', 'Bold', 24, DARK, at=(623, 47), parent='Btn_Locker')
    s.img('CoinIcon', 'T_UI_Icon_Coin', parent='TopBar', anchor=(1, 0))
    ink, px = tm('m1_home.png', 'coins'); s.text('CoinText', '1,250', 'Medium', px, WHITE, ink=ink, parent='TopBar', anchor=(1, 0), var=True)
    s.line('TopDivider', (1556, 25, 1558, 68), (150, 158, 172), alpha=0.8, parent='TopBar', anchor=(1, 0))
    s.btn('Btn_Settings', (1578, 22, 1634, 72), style='none', parent='TopBar', anchor=(1, 0))
    s.img('SettingsIcon', 'T_UI_Icon_Gear_W', parent='Btn_Settings')
def var(s, name):
    for e in s.els:
        if e['name'] == name:
            e['var'] = True; return
    raise KeyError(name)
def build_locker(state):
    sel, eq, locked = state['sel'], state['eq'], state['locked']
    s = Screen('WBP_Locker', 'm1_home.png')
    topbar_locker(s)
    # ---- back + title ----
    s.group('TitleBar', (60, 92, 330, 140), anchor=(0, 0))
    s.btn('Btn_Back', (60, 94, 142, 139), style='box', rad=10, fill=(22, 38, 58), outline=(118, 128, 145), parent='TitleBar')
    s.img('BackIcon', 'T_UI_Icon_ArrowLeft', parent='Btn_Back')
    ink, px = tm('m2_training.png', 'title'); s.text('TitleText', '라커룸', 'Black', px, WHITE, ink=ink, parent='TitleBar', shadow=(0, 2, 0.4))
    # ---- left info card (one Detail group per skin) ----
    s.group('InfoPanel', (60, 160, 412, 398), anchor=(0, 0))
    s.box('InfoPanelBg', (60, 160, 412, 398), PANEL, outline=EDGE, ow=1.5, rad=18, parent='InfoPanel', alpha=0.9)
    s.text('InfoLabel', '선택한 의상', 'Medium', 20, GREY, at=(86, 191), parent='InfoPanel')
    s.line('InfoDivider', (86, 210, 386, 211.5), (95, 110, 132), alpha=0.9, parent='InfoPanel')
    for i, (nm, tx, src, d1, d2) in enumerate(SKINS):
        g = s.group('Detail%d' % i, (60, 160, 412, 398), parent='InfoPanel', vis=(i == sel)); var(s, g)
        s.text('Detail%dName' % i, nm, 'Black', 40, WHITE, at=(86, 243), parent=g, shadow=(0, 2, 0.4))
        f = font('Bold', 18); w = f.getlength(src) + 30
        s.box('Detail%dPillBg' % i, (86, 271, 86 + w, 301), (255, 170, 40), outline=(255, 176, 60), ow=1.5, rad=15, alpha=0.14, parent=g)
        s.text('Detail%dSource' % i, src, 'Bold', 18, (255, 196, 102), at=(86 + w / 2, 286), align='C', parent=g)
        s.text('Detail%dDescA' % i, d1, 'Medium', 21, (228, 233, 240), at=(86, 330), parent=g)
        s.text('Detail%dDescB' % i, d2, 'Medium', 21, (228, 233, 240), at=(86, 362), parent=g)
    # ---- turn buttons beside the bunny's feet ----
    s.group('TurnCtl', (447, 798, 897, 858), anchor=(672 / 1672, 0.9))
    for nm, x0, tex in [('Btn_TurnL', 447, 'T_UI_Icon_TurnL'), ('Btn_TurnR', 837, 'T_UI_Icon_TurnR')]:
        s.btn(nm, (x0, 798, x0 + 60, 858), style='box', rad=30, fill=(22, 38, 58), outline=(118, 128, 145), alpha=0.92, parent='TurnCtl')
        s.img(nm + 'Icon', tex, rect=(x0 + 13, 811, x0 + 47, 845), parent=nm)
    # ---- right panel: cards ----
    s.group('LockerPanel', (940, 123, 1634, 869), anchor=(1, 0.5))
    s.box('LockerPanelBg', (940, 123, 1634, 869), NAVY, outline=EDGE, ow=1.5, rad=18, parent='LockerPanel', alpha=0.95)
    s.img('PanelIcon', 'T_UI_Icon_Locker_O', rect=(980, 147, 1040, 207), parent='LockerPanel')
    s.text('PanelTitle', '내 의상', 'Black', 51, WHITE, at=(1060, 177), parent='LockerPanel', shadow=(0, 2, 0.45))
    s.text('OwnedLabel', '보유', 'Medium', 22, GREY, at=(1520, 179), align='R', parent='LockerPanel')
    s.text('OwnedText', '%d / 6' % (6 - len(locked)), 'Bold', 30, WHITE, at=(1608, 178), align='R', parent='LockerPanel', var=True)
    cols, rows, cw, ch = [962, 1184, 1406], [226, 498], 206, 256
    for i, (nm, tx, src, d1, d2) in enumerate(SKINS):
        x0, y0 = cols[i % 3], rows[i // 3]; x1, y1 = x0 + cw, y0 + ch
        b = s.btn('Btn_Card%d' % i, (x0, y0, x1, y1), style='box', rad=14, fill=CARD, outline=CARDEDGE, parent='LockerPanel')
        s.img('Card%dImg' % i, tx, rect=(x0 + 3, y0 + 4, x1 - 3, y0 + 204), parent=b)
        s.text('Card%dName' % i, nm, 'Bold', 22, WHITE, at=((x0 + x1) / 2, y0 + 228), align='C', parent=b)
        g = s.group('Card%dLock' % i, (x0, y0, x1, y1), parent=b, vis=(i in locked)); var(s, g)
        s.box('Card%dLockDim' % i, (x0 + 1.5, y0 + 1.5, x1 - 1.5, y0 + 207), (8, 16, 28), rad=13, radii=[13, 13, 0, 0], alpha=0.62, parent=g)
        s.img('Card%dLockIcon' % i, 'T_UI_Icon_Lock', rect=((x0 + x1) / 2 - 19, y0 + 78, (x0 + x1) / 2 + 19, y0 + 123), parent=g)
        s.text('Card%dLockText' % i, '잠김', 'Bold', 18, (220, 226, 236), at=((x0 + x1) / 2, y0 + 143), align='C', parent=g)
        g = s.group('Card%dBadge' % i, (x0 + 8, y0 + 8, x0 + 96, y0 + 38), parent=b, vis=(i == eq)); var(s, g)
        s.box('Card%dBadgeBg' % i, (x0 + 8, y0 + 8, x0 + 96, y0 + 38), ORANGE, rad=15, parent=g)
        s.img('Card%dBadgeIcon' % i, 'T_UI_Icon_CheckW', rect=(x0 + 18, y0 + 16, x0 + 35, y0 + 30), tint=DARK, parent=g)
        s.text('Card%dBadgeText' % i, '착용 중', 'Bold', 16, DARK, at=(x0 + 40, y0 + 23), parent=g)
        g = s.group('Card%dSel' % i, (x0, y0, x1, y1), parent=b, vis=(i == sel)); var(s, g)
        s.box('Card%dSelFrame' % i, (x0, y0, x1, y1), (0, 0, 0), outline=YEL, ow=3, rad=14, alpha=0.0, parent=g)
    # ---- equip area ----
    on, lk = (sel == eq), (sel in locked)
    s.btn('Btn_Equip', (962, 770, 1612, 850), style='orange', rad=14, parent='LockerPanel'); var(s, 'Btn_Equip')
    s.img('EquipIcon', 'T_UI_Icon_CheckW', rect=(1196, 793, 1236, 827), tint=DARK, parent='Btn_Equip')
    s.text('EquipText', '착용하기', 'Black', 36, DARK, at=(1250, 810), parent='Btn_Equip')
    g = s.group('EquipOn', (962, 770, 1612, 850), parent='LockerPanel', vis=on); var(s, g)
    s.box('EquipOnBg', (962, 770, 1612, 850), NAVY2, outline=(246, 176, 66), ow=2, rad=14, parent=g)
    s.img('EquipOnIcon', 'T_UI_Icon_CheckW', rect=(1214, 795, 1250, 825), tint=(246, 176, 66), parent=g)
    s.text('EquipOnText', '착용 중', 'Bold', 32, (246, 176, 66), at=(1264, 810), parent=g)
    g = s.group('EquipLocked', (962, 770, 1612, 850), parent='LockerPanel', vis=lk); var(s, g)
    s.box('EquipLockedBg', (962, 770, 1612, 850), (20, 30, 44), outline=EDGE2, ow=1.5, rad=14, parent=g)
    s.img('EquipLockedIcon', 'T_UI_Icon_Lock', rect=(1166, 793, 1194, 826), tint=(150, 160, 175), parent=g)
    s.text('EquipLockedText', '아직 잠겨 있는 의상이에요', 'Bold', 26, (150, 160, 175), at=(1208, 810), parent=g)
    for e in s.els:
        if e['name'] == 'Btn_Equip' and (on or lk):
            e['hidden_in_preview'] = True
    return s
STATES = {'cook': dict(sel=1, eq=0, locked=[]), 'default': dict(sel=0, eq=0, locked=[]), 'locked': dict(sel=3, eq=0, locked=[2, 3, 4, 5])}
if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'cook'
    s = build_locker(STATES[st])
    d = s.dump()
    if st == 'default':
        json.dump(d, open('x/spec_WBP_Locker.json', 'w'), ensure_ascii=False, indent=0)
    hid = set()
    for e in d['els']:
        if e.get('hidden_in_preview') or e.get('parent') in hid:
            hid.add(e['name'])
    d2 = dict(d, els=[e for e in d['els'] if e['name'] not in hid])
    bg = sys.argv[2] if len(sys.argv) > 2 else 'bg_locker.png'
    im = render(d2, Image.open(bg))
    im.convert('RGB').save('x/cmp_locker_%s.png' % st)
    print(len(d['els']), 'elements ->', 'x/cmp_locker_%s.png' % st)
