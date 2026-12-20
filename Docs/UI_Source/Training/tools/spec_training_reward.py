# spec_training_reward.py - WBP_RewardPopup (훈련 보상, mockup n10, 2026-11-24, phase 6, HANDOFF 18-7)
# Needs uispec.py, textmeasure.py, x/m10.json (measure10.py), x/m09.json (the shared popup frame), x/out/ (make_reward_tex.py output,
# T_UI_Rec_Close, T_UI_Icon_Lock2)
#   python3 spec_training_reward.py [build|n10|empty|got]
#     build / n10 -> x/spec_WBP_RewardPopup.json (start state = the mockup: 2 days, 3일차 / 7일차 locked) + preview, UI score (< 16)
#     got -> 9 days trained (요리사 3일 · 세일러 7일 got: cards 14일차 / 21일차, track 8-14) / empty -> must FAIL
# Layout (mockup px): Blur + Dim · Panel (as 훈련 기록) · header: gift (white line gift, orange), "훈련 보상", Btn_X ·
#   Card0 / Card1 (CardBg, Pic = blurred costume (locked) or clear (got), Title "N일차 보상", Lock (grey) or Got "획득 완료" (orange)) ·
#   track of 7 days (this week: 1-7, 8-14 ...): LineOff (grey) / LineOn (orange, between two trained days) behind the circles,
#   Small (ring of a plain day), Big (ring of a reward day) + GiftO (orange: the next reward) or GiftG (grey-blue: a later one),
#   Stamp (trained day), Label "N일"; the graph (build_train_record.py 'reward') sets every one of them
import json, sys, numpy as np
from PIL import Image
from uispec import *
from textmeasure import fit_px
M = json.load(open('x/m10.json'))['boxes']
NR = 27.87
PANEL = (150, 131, 1522, 804)
CARDC = (31, 55, 76); NAVY_F = (11, 34, 63); RINGC = (96, 124, 150); LINEG = (62, 87, 111); ORANGE_C = (255, 168, 38); RIM = (56, 88, 118)
GIFT_O = (255, 168, 38); GIFT_G = (112, 140, 166); LOCKC = (150, 170, 190)
CARDS = (181, 852)
CX0, CPITCH, CY = 272.0, 188.0, 658.0
REWARD_DAYS = [3, 7, 14, 21, 28]; REWARD_ORDER = [1, 4, 2, 3, 5]
SKINS = [None, 'Cook', 'Explorer', 'Police', 'Sailor', 'Winter']
def px_of(key, s, weight):
    b = M[key]; return float(fit_px(s, weight, b[3] - b[1], b[2] - b[0])[1])
def build(n=2):
    s = Screen('WBP_RewardPopup', 'n10_reward.png')
    s.blur('Blur', (0, 0, 1672, 941), strength=12)
    s.box('Dim', (0, 0, 1672, 941), (6, 14, 28), rad=0, alpha=0.38)
    s.els[-1]['block'] = True              # 🆕 Visible: clicks stop here, not on the screen under the popup (build_home_ui 'block')
    s.group('Panel', PANEL)
    s.nine('PanelBg', PANEL, rad=NR, parent='Panel', tex='T_UI_SetupPanel9')
    s.box('PanelRim', PANEL, (0, 0, 0), outline=RIM, ow=2.2, rad=24, parent='Panel', alpha=0.0)
    s.img('HeadIcon', 'T_UI_Rwd_GiftW', rect=M['icon'], tint=GIFT_O, parent='Panel')
    s.text('HeadText', '훈련 보상', 'Black', px_of('title', '훈련 보상', 'Black'), WHITE, ink=M['title'], parent='Panel')
    s.btn('Btn_X', (1418, 159, 1486, 227), style='none', parent='Panel')
    s.img('XIcon', 'T_UI_Rec_Close', rect=(1436, 177, 1468, 209), parent='Btn_X')
    k0 = sum(1 for d in REWARD_DAYS if d <= n); first = min(k0, 3)
    tpx = px_of('c0_title', '3일차 보상', 'Bold')
    for j, x0 in enumerate(CARDS):
        ri = first + j; rd = REWARD_DAYS[ri]; sk = SKINS[REWARD_ORDER[ri]]; got = rd <= n
        s.box('Card%dBg' % j, (x0, 246, x0 + 639, 556), CARDC, rad=20, parent='Panel')
        s.img('Card%dPic' % j, ('T_UI_RwdCard_%s' if got else 'T_UI_RwdBlur_%s') % sk, center=(x0 + 163.0, 401.0), h=300.0, parent='Panel')
        s.text('Card%dTitle' % j, '%d일차 보상' % rd, 'Bold', tpx, WHITE, at=(x0 + 449.0, 370.0), align='C', parent='Panel', var=True)
        s.img('Card%dLock' % j, 'T_UI_Icon_Lock2', center=(x0 + 449.0, 438.0), h=46.4, tint=LOCKC, parent='Panel')   # ink 40 px tall (= n10)
        s.els[-1]['vis'] = not got
        s.text('Card%dGot' % j, '획득 완료', 'Bold', 28.0, ORANGE_C, at=(x0 + 449.0, 438.0), align='C', parent='Panel', var=True)
        s.els[-1]['vis'] = got
    start = (max(n, 1) - 1) // 7 * 7 + 1
    nxt = next((d for d in REWARD_DAYS if d > n), 0)
    for k in range(6):
        xa, xb = CX0 + k * CPITCH, CX0 + (k + 1) * CPITCH
        on = start + k + 1 <= n
        s.box('Line%dOff' % k, (xa, CY - 2, xb, CY + 2), LINEG, rad=0, parent='Panel'); s.els[-1]['vis'] = not on
        s.box('Line%dOn' % k, (xa, CY - 4, xb, CY + 4), ORANGE_C, rad=0, parent='Panel'); s.els[-1]['vis'] = on
    lpx = px_of('lab0', '1일', 'Medium')
    for k in range(7):
        cx = CX0 + k * CPITCH; d = start + k; st = d <= n; rw = d in REWARD_DAYS
        s.box('Small%d' % k, (cx - 18, CY - 18, cx + 18, CY + 18), NAVY_F, outline=RINGC, ow=3.0, rad=18, parent='Panel'); s.els[-1]['vis'] = (not st) and not rw
        s.box('Big%d' % k, (cx - 44.5, CY - 44.5, cx + 44.5, CY + 44.5), NAVY_F, outline=RINGC, ow=3.0, rad=44.5, parent='Panel'); s.els[-1]['vis'] = (not st) and rw
        s.img('GiftO%d' % k, 'T_UI_Rwd_GiftW', center=(cx, CY), h=42.0, tint=GIFT_O, parent='Panel'); s.els[-1]['vis'] = (not st) and rw and d == nxt
        s.img('GiftG%d' % k, 'T_UI_Rwd_GiftW', center=(cx, CY), h=42.0, tint=GIFT_G, parent='Panel'); s.els[-1]['vis'] = (not st) and rw and d != nxt
        s.img('Stamp%d' % k, 'T_UI_Rwd_Stamp', center=(cx, CY), h=95.0, parent='Panel'); s.els[-1]['vis'] = st
        s.text('Label%d' % k, '%d일' % d, 'Medium', lpx, WHITE, at=(cx, 728.0), align='C', parent='Panel', var=True)
    return s
UI = [PANEL]
VARS = ['Card0Pic', 'Card1Pic', 'Card0Lock', 'Card1Lock'] + ['%s%d' % (p, k) for p in ('Small', 'Big', 'GiftO', 'GiftG', 'Stamp') for k in range(7)] + \
       ['Line%d%s' % (k, w) for k in range(6) for w in ('On', 'Off')]
def score(r, mock):
    a = np.asarray(r.convert('RGB')).astype(float); b = np.asarray(mock.convert('RGB')).astype(float)
    m = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in UI:
        m[int(y0):int(y1), int(x0):int(x1)] = True
    return float(np.abs(a - b)[m].mean())
if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'build'
    mock = Image.open('n10_reward.png').convert('RGB').resize((1672, 941), Image.LANCZOS)
    bg = Image.open('x/gym_done_bg_1672.png').convert('RGB')
    if st == 'empty':
        sc = score(bg, mock); print('UI score n10 empty %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL')); sys.exit(0)
    d = build(9 if st == 'got' else 2).dump()
    for e in d['els']:
        if e['name'] in VARS:
            e['var'] = True
    r = render(d, bg).convert('RGB')
    if st == 'build':
        json.dump(d, open('x/spec_WBP_RewardPopup.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        r.save('x/prev_reward_build.png'); print(len(d['els']), 'elements -> x/spec_WBP_RewardPopup.json')
    sc = score(r, mock)
    W, H = mock.size
    sheet = Image.new('RGB', (W, H * 3)); sheet.paste(mock, (0, 0)); sheet.paste(r, (0, H)); sheet.paste(Image.blend(mock, r, 0.5), (0, 2 * H))
    sheet.save('x/prev_reward_%s.png' % st); r.save('x/prev_reward_%s_r.png' % st)
    print(st, len(d['els']), 'elements', 'UI score %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL'))
