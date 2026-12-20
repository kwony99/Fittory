# spec_report.py - WBP_StageClear2 동작 리포트 (stage clear, the user's mockup 12/08, HANDOFF 45, design
#   Docs/AI_Handoff/specs/2026-12-09-result-report-design.md 4장)
# Needs uispec.py + textmeasure.py (Docs/UI_Source/Home/tools), x/report_tex/ (make_report_tex.py), x/report_mockup.jpg,
# x/out/ (home _meta.json + the report textures)
#   python3 spec_report.py [build|empty|mock]
#     build -> x/spec_WBP_StageClear2.json (start state: 0회, "—" rings, "고르게 잘했어요!") + x/prev_report_build.png + UI score
#     mock  -> the mockup's numbers (12 · 10 · 8회, 62 · 88 · 75 %, 스쿼트 깊이 연습, 24 kcal) - the closest the spec gets to the mockup
#     empty -> the failing start: the mockup's scene with the panel filled, no UI (must FAIL)
# Layout (mockup px 1672 x 941, pixel scans 12/09): panel (776, 44) - (1580, 857) · title picture · lines + "동작 리포트" ·
#   3 cards (name / "n회" / ring with % and a small caption) · 훈련소 추천 box · 칼로리 box (flame, label, value) · 3 buttons.
# The mockup's third card "런지" is 점프 스쿼트 (user decision: the main stage has no lunge). The caption under each % (자세 점수 /
# 성공률) is not in the mockup (design 9장, Claude's call) -> the % moved up 6 px to make room.
# Rings: the widget image Ring<k> shows T_UI_Report_RingBase (no value) in the designer; in Play the graph puts the material
# M_UI_Ring on it (Percent, FillColor). The preview here draws the same ring with PIL.
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from uispec import *
from textmeasure import fit_px
META = json.load(open('x/report_tex/_meta_report.json'))
C = META['colors']; RING = META['ring']
INK = json.load(open('x/ink.json'))
PANEL = (776, 44, 1580, 857)
CARDS = [(803, 250, 1043, 513), (1058, 250, 1298, 513), (1314, 250, 1554, 513)]
NAMES = ['스쿼트', '오블리크', '점프 스쿼트']; KEYS = ['Squat', 'Stretch', 'Jump']; CAPS = ['자세 점수', '자세 점수', '성공률']
REC = (803, 542, 1204, 701); KCAL = (1221, 542, 1554, 701)
BTN_HOME = (1118, 735, 1328, 817); BTN_RETRY = (1344, 735, 1554, 817)
CAP_GREY = (150, 175, 205)
PCT_Y = 416.5; CAP_Y = 449.0
def mid(key):
    b = INK[key]; return (b[1] + b[3]) / 2.0
def cx(key):
    b = INK[key]; return (b[0] + b[2]) / 2.0
def build(counts=('0회', '0회', '0회'), pcts=('—', '—', '—'), title='고르게 잘했어요!', line='훈련소에서 다른 운동도 해 봐요', kcal='0 kcal'):
    s = Screen('WBP_StageClear2', 'report_mockup.jpg')
    s.group('Panel', PANEL)
    s.box('PanelBg', PANEL, (7, 31, 50), outline=C['panel_rim'], ow=1.8, rad=22, parent='Panel', alpha=0.98)
    s.img('Title', 'T_UI_Report_Title', rect=META['T_UI_Report_Title']['box'], parent='Panel')
    s.line('ReportLineL', (820, 204, 1072, 206.5), C['line'], parent='Panel')
    s.line('ReportLineR', (1283, 204, 1539, 206.5), C['line'], parent='Panel')
    s.text('ReportLabel', '동작 리포트', 'Bold', 34.5, WHITE, at=(cx('report'), mid('report')), align='C', parent='Panel')
    for k, r in enumerate(CARDS):
        x = (r[0] + r[2]) / 2.0
        s.box('Card%d' % k, r, C['card'], rad=14, parent='Panel')
        s.text('Card%dName' % k, NAMES[k], 'Bold', 28.5, WHITE, at=(x, mid('name0')), align='C', parent='Panel')
        s.text(KEYS[k] + 'Text', counts[k], 'Black', 30.5, WHITE, at=(x, mid('cnt0')), align='C', parent='Panel', var=True)
        rc = RING['centers'][k]; ro = RING['outer_r']
        e = s.img('Ring%d' % k, 'T_UI_Report_RingBase', rect=(rc[0] - ro, rc[1] - ro, rc[0] + ro, rc[1] + ro), parent='Panel')
        s.text('Ring%dPct' % k, pcts[k], 'Black', 33.5, WHITE, at=(rc[0], PCT_Y), align='C', parent='Panel', var=True)
        s.text('Ring%dCap' % k, CAPS[k], 'Medium', 15.0, CAP_GREY, at=(rc[0], CAP_Y), align='C', parent='Panel')
    s.box('RecBox', REC, C['card'], rad=14, parent='Panel')
    s.text('RecLabel', '훈련소 추천', 'Bold', 27.5, WHITE, at=(INK['reclabel'][0], mid('reclabel')), parent='Panel')
    s.text('RecTitle', title, 'Black', 31.5, C['orange_text'], at=(INK['rectitle'][0], mid('rectitle')), parent='Panel', var=True)
    s.text('RecLine', line, 'Medium', 21.5, C['sub_white'], at=(INK['recline'][0], mid('recline')), parent='Panel', var=True)
    s.box('KcalBox', KCAL, C['card'], rad=14, parent='Panel')
    s.img('KcalIcon', 'T_UI_Report_Flame', rect=META['T_UI_Report_Flame']['box'], parent='Panel')
    s.text('KcalLabel', '예상 소모 칼로리', 'Bold', 26.5, WHITE, at=(INK['kcallabel'][0], mid('kcallabel')), parent='Panel')
    s.text('KcalText', kcal, 'Black', 50.0, C['kcal_text'], at=(cx('kcal'), mid('kcal')), align='C', parent='Panel', var=True)
    bo = META['T_UI_Report_BtnO']
    s.btn('Btn_Train', bo['rect'], style='tex3', rad=16, parent='Panel', tex9='T_UI_Report_BtnO', cap=bo['cap'])
    s.text('TrainText', '훈련소 가기', 'Black', 33.5, C['btn_dark_text'], at=((bo['rect'][0] + bo['rect'][2]) / 2.0, mid('train')), align='C', parent='Btn_Train')
    for name, r, tname, label in [('Btn_Home', BTN_HOME, 'HomeText', '홈으로'), ('Btn_Retry', BTN_RETRY, 'RetryText', '다시 플레이')]:
        s.btn(name, r, style='box', rad=16, parent='Panel', fill=C['card'], hfill=(32, 72, 104), houtline=(150, 175, 210), how=1.6, pfill=(14, 40, 62))
        s.text(tname, label, 'Black', 33.5, WHITE, at=((r[0] + r[2]) / 2.0, mid('train')), align='C', parent=name)
    return s
def draw_rings(im, pcts_val):
    # preview of M_UI_Ring: track, arc from 12 o'clock clockwise with round caps, dark inner disc (4x supersampled)
    for k, v in enumerate(pcts_val):
        rc = RING['centers'][k]; ro = RING['outer_r']; ri = RING['inner_r']; f = 4
        n = int(ro * 2 * f) + 2; L = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        c = n / 2.0; R = ro * f; Ri = ri * f; t = R - Ri
        col = C['ring_grey'] if v is None else (C['ring_green'] if v >= 70 else C['ring_orange'])
        d.ellipse([c - R, c - R, c + R, c + R], fill=tuple(C['ring_track']) + (255,))
        if v is not None and v > 0:
            end = -90 + 360.0 * min(v, 100) / 100.0
            d.pieslice([c - R, c - R, c + R, c + R], -90, end, fill=tuple(col) + (255,))
            for ang in (-90, end):
                a = np.radians(ang); mr = (R + Ri) / 2.0
                px, py = c + mr * np.cos(a), c + mr * np.sin(a)
                d.ellipse([px - t / 2, py - t / 2, px + t / 2, py + t / 2], fill=tuple(col) + (255,))
        d.ellipse([c - Ri, c - Ri, c + Ri, c + Ri], fill=tuple(C['ring_inner']) + (255,))
        L = L.resize((n // f, n // f), Image.LANCZOS)
        im.alpha_composite(L, (int(round(rc[0] - n / f / 2.0)), int(round(rc[1] - n / f / 2.0))))
    return im
UI = [PANEL]
def score(r, mock):
    a = np.asarray(r.convert('RGB')).astype(float); b = np.asarray(mock.convert('RGB')).astype(float)
    m = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in UI:
        m[int(y0):int(y1), int(x0):int(x1)] = True
    return float(np.abs(a - b)[m].mean())
def scene_base(mock):
    from scipy.ndimage import gaussian_filter
    a = np.asarray(mock).astype(np.float32); m = np.zeros(a.shape[:2], bool)
    x0, y0, x1, y1 = PANEL; m[y0 - 8:y1 + 8, x0 - 8:x1 + 8] = True
    w = (~m).astype(np.float32)
    num = np.dstack([gaussian_filter(a[..., c] * w, 40) for c in range(3)]); den = gaussian_filter(w, 40)
    a[m] = (num / np.maximum(den[..., None], 1e-4))[m]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))
if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'build'
    mock = Image.open('x/report_mockup.jpg').convert('RGB').resize((1672, 941), Image.LANCZOS)
    base = scene_base(mock)
    if st == 'empty':
        sc = score(base, mock); print('UI score report empty %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL')); sys.exit(0)
    if st == 'mock':
        vals = (62, 88, 75)
        d = build(counts=('12회', '10회', '8회'), pcts=tuple('%d%%' % v for v in vals), title='스쿼트 깊이 연습',
                  line='얕게 앉은 스쿼트가 3회 있었어요', kcal='24 kcal').dump()
    else:
        vals = (None, None, None); d = build().dump()
    for e in d['els']:
        if e['type'] == 'img':
            e['tex_px'] = list(Image.open('x/out/' + e['tex'] + '.png').size)
        if e['name'] in ('Panel', 'Ring0', 'Ring1', 'Ring2', 'RecTitle', 'RecLine'):
            e['var'] = True
    r = render(d, base).convert('RGBA')
    # rings over the rendered base ring textures, then the % / caption texts again on top
    r = draw_rings(r, vals)
    top = dict(d); top['els'] = [e for e in d['els'] if e['name'].startswith('Ring') and ('Pct' in e['name'] or 'Cap' in e['name']) or e['name'] == 'Panel']
    r = render(top, r.convert('RGB')).convert('RGB')
    if st == 'build':
        json.dump(d, open('x/spec_WBP_StageClear2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print(len(d['els']), 'elements -> x/spec_WBP_StageClear2.json')
    sc = score(r, mock)
    W, H = mock.size
    sheet = Image.new('RGB', (W, H * 3)); sheet.paste(mock, (0, 0)); sheet.paste(r, (0, H)); sheet.paste(Image.blend(mock, r, 0.5), (0, 2 * H))
    sheet.save('x/prev_report_%s.png' % st); r.save('x/prev_report_%s_r.png' % st)
    print(st, len(d['els']), 'elements', 'UI score %.1f -> %s' % (sc, 'PASS' if sc < 16 else 'FAIL'))
