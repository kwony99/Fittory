# spec_home2.py - WBP_Home (new play panel: story / 훈련소 tabs) + WBP_ChapterSelect from the new mockups (2026-11-24, HANDOFF 18-3)
# Needs uispec.py (with nine()), spec_home.py (tm for the top bar / name plate measured on m1), x/text_sizes.json,
# x/m0103.json + x/m02.json (measure_n0103.py / measure_n02.py) and the textures in x/out/ (make_home2_tex.py -> x/out2/, copied in).
# python3 spec_home2.py -> x/spec_WBP_Home.json, x/spec_WBP_ChapterSelect.json + previews x/prev_*.png
import json, sys, numpy as np
from PIL import Image
from uispec import *
from spec_home import tm
M = json.load(open('x/m0103.json', encoding='utf-8')); M.update(json.load(open('x/m02.json', encoding='utf-8')))
def mk(key):
    return M[key]['ink']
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
GRAYTXT = (178, 186, 199)
def topbar2(s):
    # same as spec_home.topbar() without the coin (removed 2026-11-24)
    s.group('TopBar', (20, 10, 1650, 84), anchor=(0, 0), stretch_x=True)
    s.box('TopBarBg', (20, 10, 1650, 84), (19, 34, 54), outline=(98, 107, 122), ow=1.5, rad=22, parent='TopBar', alpha=0.94)
    s.img('Logo', 'T_UI_Logo_Fittory', parent='TopBar')
    s.btn('Btn_TopPlay', (340, 22, 522, 72), style='orange', rad=25, parent='TopBar')
    s.img('TopPlayIcon', 'T_UI_Icon_Play', rect=(374, 34, 400, 61), tint=DARK, parent='Btn_TopPlay')
    ink, px = tm('m1_home.png', 'topbar_play'); s.text('TopPlayText', '플레이', 'Bold', px, DARK, ink=ink, parent='Btn_TopPlay')
    s.btn('Btn_Locker', (556, 22, 708, 72), style='none', parent='TopBar')
    s.img('LockerIcon', 'T_UI_Icon_Locker', parent='Btn_Locker')
    ink, px = tm('m1_home.png', 'topbar_locker'); s.text('LockerText', '라커룸', 'Bold', px, WHITE, ink=ink, parent='Btn_Locker')
    s.line('TopDivider', (1556, 25, 1558, 68), (150, 158, 172), alpha=0.8, parent='TopBar', anchor=(1, 0))
    s.btn('Btn_Settings', (1578, 22, 1634, 72), style='none', parent='TopBar', anchor=(1, 0))
    s.img('SettingsIcon', 'T_UI_Icon_Gear_W', parent='Btn_Settings')
TAB = {'story': (960, 221, 1184, 288), 'train': (1184, 221, 1400, 288), 'battle': (1400, 221, 1615, 288)}
PIC = (960, 305, 1615, 591); FRAME = (959, 304, 1616, 592)
BTN = (960, 693, 1614, 781)
def build_home():
    s = Screen('WBP_Home', 'n01_home_story.png')
    topbar2(s)
    s.group('PlayPanel', (940, 123, 1634, 869), anchor=(1, 0.5))
    # panel background: long (스토리, with 챕터 선택) / short (훈련소) - the graph shows one of them
    s.group('PanelBgStory', (940, 123, 1634, 869), parent='PlayPanel'); var(s, 'PanelBgStory')
    s.box('PlayPanelBg', (940, 123, 1634, 869), NAVY, outline=EDGE, ow=1.5, rad=18, parent='PanelBgStory', alpha=0.95)
    s.group('PanelBgTrain', (940, 123, 1634, 869), parent='PlayPanel', vis=False); var(s, 'PanelBgTrain')
    s.box('PlayPanelBgShort', (940, 123, 1634, 802), NAVY, outline=EDGE, ow=1.5, rad=18, parent='PanelBgTrain', alpha=0.95)
    place(s, 'PlayHeaderIcon', 'T_UI_Icon_Gear_O', mk('n01:gear'), parent='PlayPanel')
    vtext(s, 'PlayHeaderText', 'n01:play_hdr', WHITE, 'PlayPanel', shadow=(0, 2, 0.45))
    # tabs: 스토리 / 훈련소 have an On look (orange) and an Off look (navy); 배틀 is locked
    s.btn('Btn_TabStory', TAB['story'], style='none', rad=12, parent='PlayPanel')
    s.group('TabStoryOn', TAB['story'], parent='Btn_TabStory'); var(s, 'TabStoryOn')
    s.nine('TabStoryOnBg', TAB['story'], rad=12, parent='TabStoryOn')
    place(s, 'TabStoryOnIcon', 'T_UI_Icon_Book', mk('n01:book_on'), parent='TabStoryOn', tint=DARK)
    vtext(s, 'TabStoryOnText', 'n01:tab_story_on', DARK, 'TabStoryOn')
    s.group('TabStoryOff', TAB['story'], parent='Btn_TabStory', vis=False); var(s, 'TabStoryOff')
    s.box('TabStoryOffBg', TAB['story'], NAVY2, outline=EDGE2, ow=1.5, rad=12, parent='TabStoryOff')
    place(s, 'TabStoryOffIcon', 'T_UI_Icon_Book', mk('n03:book_off'), parent='TabStoryOff')
    vtext(s, 'TabStoryOffText', 'n03:tab_story_off', WHITE, 'TabStoryOff', px=27.0)
    s.btn('Btn_TabTraining', TAB['train'], style='none', rad=12, parent='PlayPanel')
    s.group('TabTrainOn', TAB['train'], parent='Btn_TabTraining', vis=False); var(s, 'TabTrainOn')
    s.nine('TabTrainOnBg', TAB['train'], rad=12, parent='TabTrainOn')
    place(s, 'TabTrainOnIcon', 'T_UI_Icon_Dumbbell_D', mk('n03:dumb_on'), parent='TabTrainOn', tint=DARK)
    vtext(s, 'TabTrainOnText', 'n03:tab_train_on', DARK, 'TabTrainOn', px=27.0)
    s.group('TabTrainOff', TAB['train'], parent='Btn_TabTraining'); var(s, 'TabTrainOff')
    s.box('TabTrainOffBg', TAB['train'], NAVY2, outline=EDGE2, ow=1.5, rad=12, parent='TabTrainOff')
    place(s, 'TabTrainOffIcon', 'T_UI_Icon_Dumbbell_W', mk('n01:dumb_off'), parent='TabTrainOff')
    vtext(s, 'TabTrainOffText', 'n01:tab_train_off', WHITE, 'TabTrainOff')
    s.btn('Btn_TabBattle', TAB['battle'], style='none', rad=12, parent='PlayPanel')
    s.box('TabBattleBg', TAB['battle'], NAVY2, outline=EDGE2, ow=1.5, rad=12, parent='Btn_TabBattle')
    place(s, 'TabBattleLock', 'T_UI_Icon_Lock', mk('n01:lock'), parent='Btn_TabBattle', tint=GRAYTXT)
    vtext(s, 'TabBattleText', 'n01:tab_battle', GRAYTXT, 'Btn_TabBattle', px=26.0)
    # 스토리 content
    s.group('StoryContent', (940, 123, 1634, 869), parent='PlayPanel'); var(s, 'StoryContent')
    s.img('ChapterImage', 'T_UI_Chapter1_v2', rect=PIC, parent='StoryContent')
    s.box('ChapterFrame', FRAME, (0, 0, 0), outline=(132, 142, 156), ow=1.6, rad=10, alpha=0.0, parent='StoryContent')
    vtext(s, 'ChapterTitle', 'n01:chapter', WHITE, 'StoryContent', px=40.5, var=True)
    vtext(s, 'ChapterDesc', 'n01:chapter_sub', (232, 236, 242), 'StoryContent', var=True, text='폐기 레일')   # chapter name (2026-11-30, mockup text 장애물 달리기)
    s.btn('Btn_Continue', BTN, style='orange', rad=14, parent='StoryContent')
    place(s, 'ContinueIcon', 'T_UI_Icon_Play', mk('n01:play_icon'), parent='Btn_Continue', tint=DARK)
    vtext(s, 'ContinueText', 'n01:play_btn', DARK, 'Btn_Continue', px=44.0)
    s.btn('Btn_ChapterSelect', (960, 798, 1615, 849), style='box', rad=24, fill=NAVY2, outline=EDGE2, parent='StoryContent')
    vtext(s, 'ChapterSelectText', 'n01:chsel', WHITE, 'Btn_ChapterSelect')
    place(s, 'ChapterSelectArrow', 'T_UI_Icon_ChevronR', mk('n01:chsel_chev'), parent='Btn_ChapterSelect')
    # 훈련소 content
    s.group('TrainContent', (940, 123, 1634, 869), parent='PlayPanel', vis=False); var(s, 'TrainContent')
    s.img('TrainImage', 'T_UI_TrainCard', rect=PIC, parent='TrainContent')
    s.box('TrainFrame', FRAME, (0, 0, 0), outline=(152, 166, 190), ow=1.6, rad=10, alpha=0.0, parent='TrainContent')
    vtext(s, 'TrainTitle', 'n03:train_title', WHITE, 'TrainContent', px=40.5)
    vtext(s, 'TrainDesc', 'n03:train_sub', (232, 236, 242), 'TrainContent')
    s.btn('Btn_TrainPlay', BTN, style='orange', rad=14, parent='TrainContent')
    place(s, 'TrainPlayIcon', 'T_UI_Icon_Play', mk('n01:play_icon'), parent='Btn_TrainPlay', tint=DARK)
    vtext(s, 'TrainPlayText', 'n01:play_btn', DARK, 'Btn_TrainPlay', px=44.0)
    # name plate beside the bunny (same as before)
    s.group('NamePlate', (665, 590, 813, 676), anchor=(739 / 1672, 633 / 941))
    s.box('NamePlateBg', (665, 590, 813, 676), (18, 30, 48), outline=(132, 140, 156), ow=1.5, rad=10, parent='NamePlate', alpha=0.92)
    ink, px = tm('m1_home.png', 'name'); s.text('NameText', '버니', 'Bold', px, WHITE, ink=ink, align='C', parent='NamePlate', var=True)
    s.line('NameDivider', (680, 635, 798, 636.5), (150, 160, 175), alpha=0.8, parent='NamePlate')
    ink, px = tm('m1_home.png', 'lv'); s.text('LevelText', 'Lv. 01', 'Medium', px, (246, 176, 66), ink=ink, align='C', parent='NamePlate', var=True)
    return s
YEL = (240, 206, 35)
CC = (434.5, 179.5, 1234.5, 655.5); CIN = (440, 186, 1229, 650)
K = 419.0 / 476.0                     # side card scale
def build_chapter():
    s = Screen('WBP_ChapterSelect', 'n02_chapter_select.png')
    s.img('Bg', 'T_UI_ChapterSelect_Bg', rect=(0, 0, 1672, 941)); s.els[-1]['stretch_xy'] = True
    # back + title
    s.group('TitleBar', (36, 26, 292, 88), anchor=(0, 0))
    s.btn('Btn_Back', (36, 26, 292, 88), style='none', rad=14, parent='TitleBar')
    place(s, 'BackIcon', 'T_UI_Icon_ChevronL', mk('n02:back'), parent='Btn_Back')
    s.line('TitleDivider', (96, 40, 98, 72), (205, 212, 224), alpha=0.85, parent='Btn_Back')
    vtext(s, 'TitleText', 'n02:title', WHITE, 'Btn_Back', weight='Bold', px=35.0, shadow=(0, 2, 0.45))
    # side cards (partly off screen), arts / locks are set by the graph
    for side, anc, outer, vis_x, art in [('L', (0, 0.5), (298.5 - 704.4, 207.5, 298.5, 626.5), (0, 298.5), 'T_UI_ChapterCard3'),
                                         ('R', (1, 0.5), (1371.5, 207.5, 1371.5 + 704.4, 626.5), (1371.5, 1672), 'T_UI_ChapterCard2')]:
        g = s.group('Card' + side, outer, anchor=anc)
        x0, y0, x1, y1 = outer; inset = 3.5
        s.img('Card%sArt' % side, art, rect=(x0 + inset, y0 + inset, x1 - inset, y1 - inset), parent=g); var(s, 'Card%sArt' % side)
        # dim veil over an OPEN chapter shown at the side (locked arts are already dark blue like the mockup); the graph shows / hides it
        s.group('Card%sDim' % side, outer, parent=g, vis=False); var(s, 'Card%sDim' % side)
        s.box('Card%sDimBox' % side, (x0 + inset, y0 + inset, x1 - inset, y1 - inset), (6, 18, 52), rad=39 * K, alpha=0.52, parent='Card%sDim' % side)
        fw, fh = Image.open(TEXD + 'T_UI_CardFrame_White.png').size
        s.img('Card%sFrame' % side, 'T_UI_CardFrame_White', rect=(x0 - 1 / S, y0 - 1 / S, x0 - 1 / S + fw / S, y0 - 1 / S + fh / S), parent=g)
        cx = (vis_x[0] + vis_x[1]) / 2
        s.group('Card%sLock' % side, outer, parent=g); var(s, 'Card%sLock' % side)
        place(s, 'Card%sLockIcon' % side, 'T_UI_Icon_Lock', (cx - 17, 396, cx + 17, 436), parent='Card%sLock' % side, tint=(235, 240, 250, 0.9))
        s.btn('Btn_Card' + side, (vis_x[0], y0, vis_x[1], y1), style='none', rad=30, parent=g)
    # centre card
    s.group('CardC', CC, anchor=(0.5, 0.5))
    s.img('CardCArt', 'T_UI_ChapterCard1', rect=CIN, parent='CardC'); var(s, 'CardCArt')
    s.img('CardCShade', 'T_UI_CardShade', rect=CIN, parent='CardC')
    s.group('CardCLock', CC, parent='CardC', vis=False); var(s, 'CardCLock')
    s.box('CardCLockDim', CIN, (4, 10, 26), rad=39, alpha=0.55, parent='CardCLock')
    place(s, 'CardCLockIcon', 'T_UI_Icon_Lock', (812, 350, 857, 403), parent='CardCLock', tint=(240, 244, 252))
    s.text('CardCLockText', '준비 중인 챕터예요', 'Bold', 27, (226, 232, 242), at=(834.5, 432), align='C', parent='CardCLock', shadow=(0, 2, 0.5))
    fw, fh = Image.open(TEXD + 'T_UI_CardFrame_Gold.png').size
    s.img('CardCFrame', 'T_UI_CardFrame_Gold', rect=(CC[0] - 1 / S, CC[1] - 1 / S, CC[0] - 1 / S + fw / S, CC[1] - 1 / S + fh / S), parent='CardC')
    vtext(s, 'CardCNum', 'n02:card_num', YEL, 'CardC', shadow=(0, 2, 0.55), var=True)
    vtext(s, 'CardCName', 'n02:card_name', (244, 245, 246), 'CardC', weight='Bold', px=42.0, shadow=(0, 2, 0.55), var=True, text='폐기 레일')
    s.group('CardCNameLockedG', CC, parent='CardC', vis=False); var(s, 'CardCNameLockedG')
    s.text('CardCNameLocked', '곧 열려요', 'Bold', 42, (200, 208, 222), ink=M['n02:card_name']['ink'][:2] + [M['n02:card_name']['ink'][0] + 160, M['n02:card_name']['ink'][3]],
           parent='CardCNameLockedG', shadow=(0, 2, 0.55))
    # arrows
    s.btn('Btn_Prev', (338, 388, 396, 447), style='none', rad=29, anchor=(0.5, 0.5))
    place(s, 'PrevIcon', 'T_UI_Icon_ChevronL', mk('n02:arrowL'), parent='Btn_Prev')
    s.btn('Btn_Next', (1275, 388, 1333, 447), style='none', rad=29, anchor=(0.5, 0.5))
    place(s, 'NextIcon', 'T_UI_Icon_ChevronR', mk('n02:arrowR'), parent='Btn_Next')
    # play / locked note
    s.btn('Btn_Play', (619, 714, 1051, 798), style='orange', rad=30, anchor=(0.5, 0.5))
    place(s, 'PlayIcon', 'T_UI_Icon_Play', mk('n02:play_icon'), parent='Btn_Play', tint=DARK)
    vtext(s, 'PlayText', 'n02:play_text', DARK, 'Btn_Play')
    s.group('LockedNote', (619, 714, 1051, 798), anchor=(0.5, 0.5), vis=False); var(s, 'LockedNote')
    s.box('LockedNoteBg', (619, 714, 1051, 798), (54, 62, 78), outline=(106, 116, 134), ow=1.5, rad=30, alpha=0.96, parent='LockedNote')
    place(s, 'LockedNoteIcon', 'T_UI_Icon_Lock', (722, 738, 748, 772), parent='LockedNote', tint=(196, 202, 214))
    s.text('LockedNoteText', '잠긴 챕터', 'Black', 34.5, (196, 202, 214), ink=(777, 739, 939, 772), parent='LockedNote')
    return s
def preview(spec, mock, out, hide=()):
    sc = dict(spec); sc['els'] = [e for e in spec['els'] if e['name'] not in hide]
    base = Image.open(mock).convert('RGB').resize((1672, 941))
    r = render(sc, base.copy()).convert('RGB')
    W, H = base.size
    sheet = Image.new('RGB', (W, H * 2)); sheet.paste(base, (0, 0)); sheet.paste(r, (0, H)); sheet.save(out)
    return r
if __name__ == '__main__':
    for fn in (build_home, build_chapter):
        s = fn(); d = s.dump()
        json.dump(d, open('x/spec_%s.json' % d['name'], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print(d['name'], len(s.els), 'elements')
