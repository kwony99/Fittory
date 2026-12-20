# spec_gamehud.py - layout of the new game HUD pieces, in mockup px (1672x941), -> spec/spec_gamehud.json (2026-11-30, HANDOFF 24)
# Read by claude_tools/build_game_hud.py (UE). Every element: type, name, parent (None = the section root), rect [x0,y0,x1,y1]
# or (text) pos [x_anchor, top] + align, anchor = [ax, ay] inside the parent rect, z, and its look.
# Text positions use Noto Sans CJK KR metrics so the UMG text ink lands on the mockup ink (same rule as Docs/UI_Source/Home/tools/uispec.py).
import json, os
from PIL import ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FONTS = {'Medium': '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc', 'Bold': '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 'Black': '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'}
META = json.load(open(os.path.join(ROOT, 'textures', '_meta.json')))
S = 1920 / 1672
def font(w, px): return ImageFont.truetype(FONTS[w], px, index=1)
class Sec:
    def __init__(self, name, wbp, root, rect, **kw):
        self.d = dict(name=name, wbp=wbp, root=root, rect=list(rect), els=[], **kw)
    def add(self, e):
        assert all(x['name'] != e['name'] for x in self.d['els']), e['name']
        self.d['els'].append(e); return e['name']
    def box(self, name, rect, fill, outline=None, ow=2.0, rad=12, parent=None, anchor=None, z=0, var=False, vis=True):
        return self.add(dict(type='box', name=name, rect=list(rect), fill=list(fill), outline=list(outline) if outline else None, ow=ow, rad=rad, parent=parent, anchor=anchor, z=z, var=var, vis=vis))
    def panel9(self, name, rect, parent=None, anchor=None, z=0, tex='T_GH_Panel9', corner=24):
        return self.add(dict(type='nine', name=name, rect=list(rect), tex=tex, corner=corner, parent=parent, anchor=anchor, z=z))
    def img(self, name, tex, rect=None, center=None, h=None, tint=None, parent=None, anchor=None, z=0, var=False, draw='image', margin=None, keep_brush=False, vis=True):
        if rect is None:
            w, hh = META[tex]['size_px'][0] / S, META[tex]['size_px'][1] / S
            if h is not None:
                w, hh = w * h / hh, h
            rect = (center[0] - w / 2, center[1] - hh / 2, center[0] + w / 2, center[1] + hh / 2)
        return self.add(dict(type='img', name=name, tex=tex, rect=[float(v) for v in rect], tint=tint, parent=parent, anchor=anchor, z=z, var=var, draw=draw, margin=margin, keep_brush=keep_brush, vis=vis))
    def text(self, name, s, weight, px, color, ink=None, at=None, align='L', parent=None, anchor=None, z=1, shadow=None, var=False, vis=True, wrap=None):
        f = font(weight, px); bb = f.getbbox(s); adv = f.getlength(s)
        if ink is not None:
            top = ink[1] - bb[1]
            left = ink[0] - bb[0] if align == 'L' else ((ink[0] + ink[2]) / 2 - (bb[0] + bb[2]) / 2 if align == 'C' else ink[2] - bb[2])
        else:
            x, yc = at; top = yc - (bb[1] + bb[3]) / 2
            left = x - bb[0] if align == 'L' else (x - (bb[0] + bb[2]) / 2 if align == 'C' else x - bb[2])
        xa = left + adv * {'L': 0.0, 'C': 0.5, 'R': 1.0}[align]
        return self.add(dict(type='text', name=name, s=s, weight=weight, px=px, color=list(color), pos=[xa, top], align=align, parent=parent, anchor=anchor, z=z, shadow=shadow, var=var, vis=vis, wrap=wrap))
    def btn(self, name, rect, style, fill=None, outline=None, ow=2.0, rad=12, parent=None, anchor=None, z=1):
        return self.add(dict(type='button', name=name, rect=list(rect), style=style, fill=list(fill) if fill else None, outline=list(outline) if outline else None, ow=ow, rad=rad, parent=parent, anchor=anchor, z=z))
    def blur(self, name, strength=6, z=0):
        return self.add(dict(type='blur', name=name, rect=[0, 0, 1672, 941], strength=strength, parent=None, stretch=True, z=z))
    def canvas(self, name, rect, parent=None, anchor=None, z=0):
        return self.add(dict(type='canvas', name=name, rect=list(rect), parent=parent, anchor=anchor, z=z))
    def keep(self, name, rect, parent=None, anchor=None, z=0, vis=None):
        # an existing widget: only its canvas slot (and visibility) is set
        return self.add(dict(type='keep', name=name, rect=list(rect), parent=parent, anchor=anchor, z=z, vis=vis))
WHITE = (255, 255, 255); NAVY = (5, 32, 54); EDGE = (72, 106, 130); DARKTXT = (34, 22, 6); YEL = (255, 186, 32)
SH = (0, 2, 0.45)
out = {}
# ---------------- exercise panel (m07; boxes made 3:4: 250 x 333, panel 563 x 767) ----------------
PX0, PY0 = 958, 71; PW, PH = 563, 767
e = Sec('expanel', '/Game/_Jelly/UI/WBP_ExercisePanel', 'Content', (PX0, PY0, PX0 + PW, PY0 + PH), size=[PW, PH])
DX0 = 981; BW, BH = 250, 333; CX0 = DX0 + BW + 17; BY0 = 298; BY1 = BY0 + BH; MID = PX0 + PW / 2; DY = 20
e.keep('Icon', (994, 101, 1086, 201), z=1)
e.text('HeaderText', '처음 하는 운동', 'Medium', 30, (205, 216, 228), ink=(1103, 103, 1283, 132), var=True)
e.text('TitleText', '스쿼트 연습', 'Black', 56, WHITE, ink=(1104, 149, 1383, 205), var=True)
e.box('Divider', (DX0, 230, CX0 + BW, 232.2), (225, 230, 240, 0.9), rad=1, z=1)
e.text('DemoLabel', '자세 시범', 'Bold', 30, WHITE, ink=(1001, 254, 1119, 282))
e.text('CamLabel', '내 자세', 'Bold', 30, WHITE, ink=(CX0 + 13, 254, CX0 + 13 + 89, 282))
for nm, x0, fill in (('Demo', DX0, (226, 229, 234)), ('Cam', CX0, (8, 22, 36))):
    e.box(nm + 'Box', (x0, BY0, x0 + BW, BY1), fill, rad=14, z=1)
e.keep('ScaleBox_0', (DX0 + 2, BY0 + 2, DX0 + BW - 2, BY1 - 2), z=2)
e.keep('MyPoseView', (CX0, BY0, CX0 + BW, BY1), z=2)
for nm, x0, oc in (('Demo', DX0, (150, 172, 195)), ('Cam', CX0, (155, 166, 188))):
    e.img(nm + 'Mask', 'T_GH_CamMask9', (x0 - 1, BY0 - 1, x0 + BW + 1, BY1 + 1), tint=list(NAVY) + [1.0], draw='box', margin=0.25, z=3)
    e.box(nm + 'Frame', (x0, BY0, x0 + BW, BY1), (0, 0, 0, 0.0), oc, ow=2.5, rad=14, z=4)
e.keep('CamText', (CX0, BY0 + 140, CX0 + BW, BY0 + 180), z=1, vis=False)
e.text('Instruction', '시범을 보고 2회 따라 해 주세요', 'Bold', 33, WHITE, at=(MID, 664 + DY), align='C', var=True)
e.box('CheckBar', (DX0, 708 + DY, CX0 + BW, 791 + DY), (22, 59, 84), (52, 95, 128), ow=2.0, rad=14, z=1)
sx = MID - 1299
e.text('CheckLabel', '올바른 자세 확인', 'Bold', 35, WHITE, ink=(1114 + sx, 734 + DY, 1360 + sx, 766 + DY))
e.text('CountNow', '0', 'Bold', 51, YEL, ink=(1392 + sx, 728 + DY, 1421 + sx, 768 + DY), align='R', var=True)
e.text('CountMax', '/ 2', 'Bold', 40, WHITE, ink=(1436 + sx, 733 + DY, 1483 + sx, 768 + DY), var=True)
e.keep('CountText', (1380 + sx, 725 + DY, 1500 + sx, 785 + DY), z=1, vis=False)
out['expanel'] = e.d
# ---------------- running HUD: action card + camera panel + gauge slot (m10) ----------------
c = Sec('card', '/Game/_Jelly/UI/WBP_Subtitle', 'CardCanvas', (1281, 108, 1640, 236), card=[1281, 108, 1640, 236], campanel=[1285, 271, 1641, 855])
c.img('CardImage', 'T_GH_Card_JumpSquat', center=(1352, 163), h=86, z=1)
c.box('CardDivider', (1418, 128, 1420.2, 196), (150, 160, 178, 0.75), rad=1, z=1)
c.text('CardTitle', '3초 안에', 'Medium', 24, (255, 196, 46), ink=(1444, 127, 1530, 148))
c.keep('ScaleBox_0', (1444, 154, 1626, 199), z=1)
c.text('CardName', '점프 스쿼트', 'Medium', 33.5, WHITE, ink=(1444, 161, 1607, 192))
c.keep('TimeBarBox', (1301, 211, 1621, 221), z=1)
out['card'] = c.d
# ---------------- tutorial start (m06) ----------------
t = Sec('tutstart', '/Game/_Jelly/UI/WBP_TutorialStart', 'Root', (0, 0, 1672, 941))
A = [0.5, 0.5]
t.blur('BgBlur', 7, z=0)
t.box('Dim', (0, 0, 1672, 941), (2, 8, 16, 0.38), rad=0, z=0)
t.panel9('Panel', (455, 240, 1217, 648), anchor=A, z=1)
t.img('BookIcon', 'T_GH_Icon_Book', center=(511, 298.5), anchor=A, z=2)
t.text('Title', '튜토리얼', 'Black', 40, WHITE, ink=(554, 279, 702, 318), anchor=A, z=2)
t.text('Desc', '버니와 함께 몸을 깨우고 출발해 보자!', 'Medium', 25, (232, 236, 240), ink=(492, 339, 872, 363), anchor=A, z=2)
t.box('StepBox', (487, 396, 1186, 508), (25, 52, 74, 0.92), (49, 76, 100), ow=2.0, rad=14, anchor=A, z=2)
for i, (nm, tex, cx, lab, ink) in enumerate((('Warmup', 'T_GH_Step_Warmup', 574, '준비운동', (530, 465, 619, 488)), ('Squat', 'T_GH_Step_Squat', 749, '스쿼트', (716, 465, 782, 488)),
                                           ('Oblique', 'T_GH_Step_Oblique', 927.5, '오블리크', (880, 465, 968, 488)), ('Last', 'T_GH_Step_Obstacle', 1101, '장애물', None))):
    t.img('Step%dIcon' % (i + 1), tex, center=(cx, 431), h=40, anchor=A, z=3, var=(nm == 'Last'))
    if ink:
        t.text('Step%dText' % (i + 1), lab, 'Bold', 24, WHITE, ink=ink, anchor=A, z=3)
    else:
        t.text('Step%dText' % (i + 1), lab, 'Bold', 24, WHITE, at=(1101, 476.5), align='C', anchor=A, z=3, var=True)
for i, cx in enumerate((662, 836.5, 1012)):
    t.img('Chev%d' % (i + 1), 'T_GH_Chevron', center=(cx, 451), h=13, tint=[100, 124, 144, 1.0], anchor=A, z=3)
t.btn('StartButton', (487, 537, 1186, 618), 'orange', rad=14, anchor=A, z=3)
t.text('StartArrow', '▶', 'Black', 27, DARKTXT, ink=(717, 566, 739, 593), anchor=A, z=4)
t.text('StartText', '플레이 시작', 'Black', 37, DARKTXT, ink=(766, 560, 947, 596), anchor=A, z=4)
t.d['remove'] = ['Title', 'Steps', 'Hint']   # old title / steps / hint (old 'Panel' image is re-used as the 9-slice panel)
out['tutstart'] = t.d
# ---------------- main chapter start (m09) ----------------
m = Sec('mainstart', '/Game/_Jelly/UI/WBP_MainStageStart', 'Root', (0, 0, 1672, 941))
m.blur('BgBlur', 7, z=0)
m.box('Dim', (0, 0, 1672, 941), (2, 8, 16, 0.38), rad=0, z=0)
m.canvas('PanelGroup', (478, 286, 1193, 611), anchor=A, z=1)
G = 'PanelGroup'
m.panel9('Panel', (478, 286, 1193, 611), parent=G, z=0)
m.text('ChapterText', '챕터 1', 'Medium', 29.5, (126, 159, 186), ink=(529, 323, 611, 352), parent=G, z=1)
m.img('FlagIcon', 'T_GH_Icon_Flag', center=(533, 406.5), parent=G, z=1)
m.text('ChapterName', '폐기 레일', 'Black', 39.5, WHITE, ink=(577, 387, 732, 424), parent=G, z=1, var=True)
m.text('Speaker', '버니', 'Black', 31.5, (255, 170, 40), ink=(519, 447, 577, 479), parent=G, z=1)
m.text('Desc', '장애물을 피해 공장 끝까지 같이 달려보자!', 'Medium', 30, (232, 236, 240), ink=(606, 450, 1116, 477), parent=G, z=1)
m.btn('StartButton', (508, 512, 1031, 584), 'orange', rad=14, parent=G, z=2)
m.text('StartArrow', '▶', 'Black', 25, DARKTXT, ink=(681, 536, 700, 560), parent=G, z=3)
m.text('StartText', '출발하기', 'Black', 36.5, DARKTXT, ink=(726, 531, 860, 565), parent=G, z=3)
m.btn('HomeButton', (1052, 512, 1164, 584), 'box', fill=(0, 24, 44), outline=(130, 164, 195), ow=2.0, rad=14, parent=G, z=2)
m.img('HomeIcon', 'T_GH_Icon_Home', center=(1108, 548), h=40, parent=G, z=3)
m.d['remove'] = ['Vignette', 'Title', 'Subtitle', 'Card', 'Hint']
out['mainstart'] = m.d
# ---------------- tutorial clear (m08) ----------------
k = Sec('tutclear', '/Game/_Jelly/UI/WBP_TutorialClear', 'Root', (0, 0, 1672, 941))
k.blur('BgBlur', 7, z=0)
k.box('Dim', (0, 0, 1672, 941), (2, 8, 16, 0.42), rad=0, z=0)
k.canvas('PanelGroup', (544, 351, 1127, 590), anchor=A, z=1)
G = 'PanelGroup'
k.panel9('Panel', (544, 351, 1127, 590), parent=G, z=0)
k.img('CheckIcon', 'T_GH_Icon_Check', center=(694.5, 413.5), parent=G, z=1)
k.text('Title', '튜토리얼 완료!', 'Black', 42, WHITE, ink=(740, 393, 999, 433), parent=G, z=1)
k.btn('HomeButton', (599, 472, 961, 555), 'orange', rad=14, parent=G, z=2)
k.text('HomeText', '홈으로', 'Black', 31.5, DARKTXT, ink=(733, 497, 820, 530), parent=G, z=3)
k.btn('RetryButton', (977, 472, 1073, 555), 'box', fill=(6, 43, 73), outline=(110, 220, 240), ow=2.0, rad=14, parent=G, z=2)
k.img('RetryIcon', 'T_GH_Icon_Retry', center=(1025, 513.5), h=40, parent=G, z=3)
k.d['remove'] = ['Banner']
out['tutclear'] = k.d
os.makedirs(os.path.join(ROOT, 'spec'), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, 'spec', 'spec_gamehud.json'), 'w'), ensure_ascii=False, indent=1)
print({k: len(v['els']) for k, v in out.items()})
