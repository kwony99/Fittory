# spec_locker2.py - WBP_Locker rebuilt from the new mockups n11 (locked) / n12 (open) (2026-11-24, HANDOFF 18-4)
# Needs uispec.py (with nine() + scroll()), x/m12.json (text boxes measured on n12) and the textures in x/out/
# (make_locker2_tex.py -> copied in). python3 spec_locker2.py [state] -> x/spec_WBP_Locker.json + preview x/prev_locker_<state>.png
#   state: open (all cards open, 기본 chosen + equipped = n12) / locked (only 기본 open = n11) / pick (요리사 locked + chosen) /
#          try (요리사 open + chosen, 기본 equipped) / scrolled (the third column)
# Layout: title + 나가기 at the top, 캐릭터 panel left (버니 + 2 locked characters, the bar is only a picture),
# 스킨 선택 panel right: cards 276x223 in a horizontal ScrollBox (2 columns visible, 3 columns = 6 skins), label + one of three buttons.
import json, sys, numpy as np
from PIL import Image
from uispec import *
M = json.load(open('x/m12.json', encoding='utf-8'))
def place(s, name, tex, ink, parent=None, tint=None, anchor=None):
    # put the texture so that its own ink (alpha > 128) lands on the measured ink box (scaled by height)
    a = np.asarray(Image.open(TEXD + tex + '.png').convert('RGBA'))[..., 3]
    ys, xs = np.where(a > 128); tx0, ty0, tx1, ty1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    k = (ink[3] - ink[1]) / float(ty1 - ty0)
    H, W = a.shape
    rect = (ink[0] - tx0 * k, ink[1] - ty0 * k, ink[0] + (W - tx0) * k, ink[1] + (H - ty0) * k)
    return s.img(name, tex, rect=rect, tint=tint, parent=parent, anchor=anchor)
def vtext(s, name, key, color, parent, weight=None, px=None, shadow=None, align='L', var=False, text=None):
    d = M[key]
    return s.text(name, text or d['text'], weight or d['weight'], px or d['px'], color, ink=d['ink'], parent=parent, shadow=shadow, align=align, var=var)
def var(s, name):
    for e in s.els:
        if e['name'] == name:
            e['var'] = True; return
    raise KeyError(name)
PANEL = (1, 34, 57); PEDGE = (60, 104, 130); SEL = (82, 43, 5); FRAME = (247, 160, 30); STRIP = (23, 59, 76); SLINE = (63, 102, 118)
LOCKTXT = (206, 212, 224)
# skin index (= BP_HomeManager.SkinMeshes order) -> name / texture / reward day (0 = default, always open)
SKINS = [('기본', 'Default', 0), ('요리사', 'Cook', 3), ('탐험가', 'Explorer', 14), ('경찰', 'Police', 21), ('세일러', 'Sailor', 7), ('겨울', 'Winter', 28)]
GRID = {0: (0, 0), 1: (1, 0), 4: (2, 0), 2: (0, 1), 3: (1, 1), 5: (2, 1)}     # index -> (column, row): rows 기본 요리사 세일러 / 탐험가 경찰 겨울
CW, CH, GAPX, GAPY = 276, 223, 12, 14
CX0, CY0 = 1062, 204
SCR = (1056, 198, 1632, 712)                 # scroll box (cards + bar), the bar track = x 1100..1601, y 688..706 (n12)
SCR_CONTENT = (CX0 - SCR[0] + 3 * CW + 2 * GAPX + 6, 472)
def card_rect(i):
    c, r = GRID[i]
    x0 = CX0 + c * (CW + GAPX); y0 = CY0 + r * (CH + GAPY)
    return (x0, y0, x0 + CW, y0 + CH)
EQ = (1065, 791, 1622, 863)
def build(state='open'):
    s = Screen('WBP_Locker', 'n11_locker_locked.png' if state == 'locked' else 'n12_locker_open.png')
    sel = {'pick': 1, 'try': 1}.get(state, 0)
    opened = {'locked': {0}, 'pick': {0}, 'try': {0, 1}}.get(state, set(range(6)))
    # ---- title (top left) + 나가기 (top right) ----
    s.group('TitleBar', (40, 10, 300, 80), anchor=(0, 0))
    place(s, 'TitleIcon', 'T_UI_Icon_Toolbox', (48, 18, 115, 72), parent='TitleBar')
    vtext(s, 'TitleText', 'n12:title', WHITE, 'TitleBar', shadow=(0, 2, 0.45))
    s.btn('Btn_Exit', (1445.5, 9.5, 1644, 71), style='box', rad=30.75, fill=(1, 45, 72), outline=(58, 110, 140), ow=2.0, anchor=(1, 0))
    place(s, 'ExitIcon', 'T_UI_Icon_Exit', (1480, 22, 1524, 57), parent='Btn_Exit')
    vtext(s, 'ExitText', 'n12:exit_text', WHITE, 'Btn_Exit')
    # ---- 캐릭터 panel (left): 버니 (chosen) + cat / robot (locked, still being modelled) ----
    s.group('CharPanel', (27.5, 120.5, 275.5, 882.5), anchor=(0, 0.5))
    s.box('CharPanelBg', (27.5, 120.5, 275.5, 882.5), PANEL, outline=PEDGE, ow=2.0, rad=18, parent='CharPanel', alpha=0.96)
    vtext(s, 'CharTitle', 'n12:char_title', WHITE, 'CharPanel', shadow=(0, 2, 0.45))
    BC = (46.5, 214.5, 215.5, 427.5)
    s.box('BunnyCardBg', BC, (69, 39, 13), rad=12, parent='CharPanel')
    s.img('BunnyCardHead', 'T_UI_CharHead_Bunny', rect=(BC[0], BC[1], BC[0] + 168 * (BC[2] - BC[0]) / 168, BC[1] + 211 * (BC[2] - BC[0]) / 168), parent='CharPanel')
    s.box('BunnyCardStrip', (BC[0], 380, BC[2], BC[3]), (60, 49, 29), radii=[0, 0, 12, 12], parent='CharPanel', alpha=0.94)
    vtext(s, 'BunnyCardName', 'n12:bunny_name', WHITE, 'CharPanel', align='C')
    s.box('BunnyCardFrame', BC, (0, 0, 0), outline=FRAME, ow=3.5, rad=12, alpha=0.0, parent='CharPanel')
    s.img('BunnyCardCheck', 'T_UI_Badge_Check', rect=(171, 222, 211, 262), parent='CharPanel')
    for nm, r, sil, lock in [('Cat', (46.5, 438.5, 217.5, 627.5), (50, 443, 214, 624), (118, 528, 148, 567)),
                             ('Robot', (46.5, 639.5, 217.5, 851.5), (50, 643, 214, 848), (118, 727, 148, 766))]:
        s.box(nm + 'CardBg', r, (17, 51, 69), outline=(66, 104, 124), ow=1.5, rad=12, parent='CharPanel')
        s.img(nm + 'Sil', 'T_UI_CharSil_' + nm, rect=sil, parent='CharPanel')
        place(s, nm + 'Lock', 'T_UI_Icon_Lock2', lock, parent='CharPanel')
    s.box('CharBarTrack', (244.5, 231, 256.5, 824), (88, 107, 124), rad=6, parent='CharPanel')
    s.box('CharBarThumb', (244.5, 245, 256.5, 323), (195, 221, 239), rad=6, parent='CharPanel')
    # ---- 스킨 선택 panel (right) ----
    s.group('SkinPanel', (1042.5, 120.5, 1644.5, 885.5), anchor=(1, 0.5))
    s.box('SkinPanelBg', (1042.5, 120.5, 1644.5, 885.5), PANEL, outline=PEDGE, ow=2.0, rad=18, parent='SkinPanel', alpha=0.96)
    vtext(s, 'SkinTitle', 'n12:skin_title', WHITE, 'SkinPanel', shadow=(0, 2, 0.45))
    s.scroll('SkinScroll', SCR, SCR_CONTENT, parent='SkinPanel', horizontal=True, bar_pad=(1100 - SCR[0], 18, SCR[2] - 1601, 6), bar_w=18,
             track=(75, 101, 122), thumb=(169, 206, 230), bar_rad=9, offset=288 if state == 'scrolled' else 0)
    var(s, 'SkinScroll')
    for i, (nm, key, day) in enumerate(SKINS):
        r = card_rect(i); cx = (r[0] + r[2]) / 2
        b = s.btn('Btn_Card%d' % i, r, style='none', rad=12, parent='SkinScroll')
        s.img('Card%dBg' % i, 'T_UI_SkinCard_Navy', rect=r, parent=b)
        s.group('Card%dSelBg' % i, r, parent=b, vis=(i == sel)); var(s, 'Card%dSelBg' % i)
        s.box('Card%dSelFill' % i, r, SEL, rad=12, parent='Card%dSelBg' % i)
        s.group('Card%dHead' % i, r, parent=b, vis=(i in opened)); var(s, 'Card%dHead' % i)
        s.img('Card%dPic' % i, 'T_UI_SkinHead_' + key, rect=r, parent='Card%dHead' % i)
        s.group('Card%dLock' % i, r, parent=b, vis=(i not in opened)); var(s, 'Card%dLock' % i)
        if i:
            s.img('Card%dGray' % i, 'T_UI_SkinGray_' + key, rect=r, parent='Card%dLock' % i)
            place(s, 'Card%dLockIcon' % i, 'T_UI_Icon_Lock2', (cx - 15, r[1] + 116.5, cx + 15, r[1] + 155.5), parent='Card%dLock' % i)
        s.box('Card%dStrip' % i, (r[0] + 1.6, r[1] + 177, r[2] - 1.6, r[3] - 1.6), STRIP, radii=[0, 0, 10.5, 10.5], parent=b)
        s.line('Card%dStripLine' % i, (r[0] + 1.6, r[1] + 176.5, r[2] - 1.6, r[1] + 178), SLINE, parent=b)
        s.text('Card%dName' % i, nm, 'Bold', 25.5, WHITE, at=(cx, r[1] + 199), align='C', parent=b)
        s.group('Card%dSelFrame' % i, r, parent=b, vis=(i == sel)); var(s, 'Card%dSelFrame' % i)
        s.box('Card%dFrame' % i, r, (0, 0, 0), outline=FRAME, ow=3.5, rad=12, alpha=0.0, parent='Card%dSelFrame' % i)
        s.group('Card%dCheck' % i, r, parent=b, vis=(i == 0)); var(s, 'Card%dCheck' % i)
        s.img('Card%dBadge' % i, 'T_UI_Badge_Check', rect=(r[2] - 55, r[1] + 11.5, r[2] - 11, r[1] + 55.5), parent='Card%dCheck' % i)
    s.line('SkinDivider', (1072, 728.75, 1618, 730.25), (95, 130, 155), parent='SkinPanel')
    lab = SKINS[sel][0] + ' 스킨'
    vtext(s, 'SkinLabel', 'n12:skin_label', WHITE, 'SkinPanel', var=True, text=lab)
    # one of three: 장착하기 (open, not worn) / 장착 중 (worn) / N일차 훈련 보상 (locked)
    show = 'locked' if sel not in opened else ('on' if sel == 0 else 'equip')
    s.btn('Btn_Equip', EQ, style='orange', rad=16, parent='SkinPanel')
    s.text('EquipText', '장착하기', 'Black', 40.0, DARK, at=((EQ[0] + EQ[2]) / 2, 828), align='C', parent='Btn_Equip')
    s.group('EquipOn', EQ, parent='SkinPanel', vis=(show == 'on')); var(s, 'EquipOn')
    s.nine('EquipOnBg', EQ, rad=16, parent='EquipOn')
    vtext(s, 'EquipOnText', 'n12:equip_text', DARK, 'EquipOn')
    s.group('EquipLocked', EQ, parent='SkinPanel', vis=(show == 'locked')); var(s, 'EquipLocked')
    s.box('EquipLockedBg', EQ, (52, 62, 80), outline=(104, 116, 136), ow=1.5, rad=16, parent='EquipLocked', alpha=0.97)
    mid = (EQ[0] + EQ[2]) / 2
    place(s, 'EquipLockedIcon', 'T_UI_Icon_Lock2', (mid - 166, 810, mid - 138, 846), parent='EquipLocked')
    s.text('LockedText', '%d일차 훈련 보상' % SKINS[sel][2] if sel else '훈련 보상', 'Black', 36.0, LOCKTXT, at=(mid + 14, 828), align='C', parent='EquipLocked', var=True)
    if show != 'equip':
        for e in s.els:
            if e['name'] == 'Btn_Equip':
                e['hide_preview'] = True
    # ---- name plate beside the bunny ----
    s.group('NamePlate', (750.5, 607.5, 886.5, 696.5), anchor=(818.5 / 1672, 652 / 941))
    s.box('NamePlateBg', (750.5, 607.5, 886.5, 696.5), (12, 51, 74), outline=(72, 106, 130), ow=1.5, rad=10, parent='NamePlate', alpha=0.95)
    vtext(s, 'NameText', 'n12:plate_name', WHITE, 'NamePlate', align='C')
    s.line('NameDivider', (764, 655, 873, 656.5), (52, 88, 108), parent='NamePlate')
    s.text('LevelText', 'Lv. 01', 'Medium', 25.0, (253, 219, 63), ink=(785, 663, 852, 682), align='C', parent='NamePlate')
    return s
def preview(spec, bgfile, out):
    sc = dict(spec); sc['els'] = [e for e in spec['els'] if not e.get('hide_preview')]
    hide = {e['name'] for e in spec['els'] if e.get('hide_preview')}
    sc['els'] = [e for e in sc['els'] if e.get('parent') not in hide]
    mock = Image.open(spec['src']).convert('RGB').resize((1672, 941), Image.LANCZOS)
    base = Image.open(bgfile).convert('RGB').resize((1672, 941), Image.LANCZOS) if bgfile else mock.copy()
    r = render(sc, base).convert('RGB')
    W, H = mock.size
    sheet = Image.new('RGB', (W, H * 2)); sheet.paste(mock, (0, 0)); sheet.paste(r, (0, H)); sheet.save(out)
    return r
if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'open'
    bg = sys.argv[2] if len(sys.argv) > 2 else None
    s = build(st); d = s.dump()
    for e in d['els']:
        e.pop('hide_preview', None) if False else None
    if st == 'open':
        dd = json.loads(json.dumps(d))
        for e in dd['els']:
            e.pop('hide_preview', None)
        json.dump(dd, open('x/spec_%s.json' % d['name'], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    preview(d, bg, 'x/prev_locker_%s.png' % st)
    print(d['name'], len(s.els), 'elements', st)
