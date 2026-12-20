# build_subfit.py - training HUD: lines longer than their box get smaller instead of running out of it (2026-12-14, HANDOFF 65-8)
# User 12/14 14:05: the subtitle "버니 │ …" ran past its box ("해냈다! 스쿼트 끝! 다음은 점프 스쿼트야!", "오늘 훈련 끝! …"),
# picked "① 칸은 그대로, 긴 줄만 글씨를 작게" (subtitle_options.png). Same way as the order rows (build_boss_moves.py 'hudfit'):
#   SubText (Subtitle bar)        -> ScaleBox SubTextFit   (Scale To Fit, Down Only) at the text's old place, as wide as the bar allows
#   ToastWarnText (orange notice) -> ScaleBox ToastWarnFit ("조금 더 깊이 내려가 봐요" of the lunge was 2 px past the box)
# A line that fits keeps its size and place (box top / height = the text's own line height), a longer one shrinks to the box width
# and stays on the same middle line. Graphs are not touched (SetText on SubText / ToastWarnText keeps working).
# Steps (P = {'steps': [...]}): 'check' (read only: parents, slots, graph uses) · 'apply' · 'save' (compile, node errors, save)
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_subfit.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| SFB', result Saved/ClaudeSurvey/follow/build_subfit.json
import unreal, json, os, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/follow/'
HUDW = '/Game/_Jelly/Home/UI/WBP_TrainingHUD'
UMG = unreal.get_default_object(unreal.UMGToolSet)
EAL = unreal.EditorAssetLibrary
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'log': []}
# (text widget, new ScaleBox, box left, top, width, height) in the parent canvas. Height = the font's line height
# = the texts' desired height measured in Play (SubText 60.17, ToastWarnText 51.4).
FITS = [('SubText', 'SubTextFit', 237.13, 8.61, 875.0 - 41.3 - 237.13, 60.17),
        ('ToastWarnText', 'ToastWarnFit', 87.27, 5.17, 448.7 - 22.0 - 87.27, 51.4)]


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| SFB ' + s)


def _obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v


def widgets(wbp):
    W = {}
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = _obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w
    return W


def add_widget(wbp, cls, name, parent, idx=-1):
    res = UMG.call_method('AddWidget', (wbp, cls, name, parent, idx))
    w = None
    try:
        w = _obj(res.get_editor_property('widget'))
    except Exception:
        w = _obj(res)
    if w is None or w.get_name() != name:
        w = widgets(wbp).get(name)
    if w is None:
        raise RuntimeError('AddWidget %s failed' % name)
    return w


def canvas_box(w):
    ld = w.get_editor_property('slot').get_editor_property('layout_data')
    o = ld.get_editor_property('offsets')
    return [round(o.left, 2), round(o.top, 2), round(o.right, 2), round(o.bottom, 2)]


def graph_uses(wbp, name):
    out = []
    for gname in ('EventGraph', 'Refresh'):
        try:
            g = BT.get_graph(wbp, gname)
        except Exception:
            continue
        if g is None:
            continue
        for n in BT.find_nodes(g, name):
            out.append('%s/%s' % (gname, str(n.get_node_title()).split('\n')[0]))
    return out


def step_check():
    wbp = unreal.load_asset(HUDW); W = widgets(wbp)
    c = {}
    for tname, fname, *_ in FITS:
        t = W[tname]; par = t.get_parent()
        c[tname] = {'parent': par.get_name() if par else None, 'parent_cls': type(par).__name__ if par else None,
                    'slot': canvas_box(t) if isinstance(par, unreal.CanvasPanel) else str(type(t.get_editor_property('slot')).__name__),
                    'uses': graph_uses(wbp, tname), 'fit_exists': fname in W}
    RES['check'] = c
    L('check', json.dumps(c, ensure_ascii=False))


def step_apply():
    wbp = unreal.load_asset(HUDW); W = widgets(wbp)
    for tname, fname, left, top, width, height in FITS:
        t = W[tname]
        if isinstance(t.get_parent(), unreal.ScaleBox):
            sb = t.get_parent()
            L(tname, 'already in', sb.get_name(), '(slots set again)')
        else:
            par = t.get_parent()
            if not isinstance(par, unreal.CanvasPanel):
                raise RuntimeError('%s parent is %s, not a canvas' % (tname, type(par).__name__))
            sb = add_widget(wbp, unreal.ScaleBox.static_class(), fname, par, par.get_child_index(t))
            UMG.call_method('MoveWidget', (wbp, t, sb, -1))
            W = widgets(wbp); t = W[tname]; sb = W[fname]
            if t.get_parent() != sb:
                raise RuntimeError('%s: move into %s failed (%s)' % (tname, fname, t.get_parent()))
        cs = sb.get_editor_property('slot')
        ld = cs.get_editor_property('layout_data'); off = ld.get_editor_property('offsets')
        off.left, off.top, off.right, off.bottom = left, top, width, height
        ld.set_editor_property('offsets', off)
        ld.set_editor_property('anchors', unreal.Anchors(minimum=unreal.Vector2D(0, 0), maximum=unreal.Vector2D(0, 0)))
        ld.set_editor_property('alignment', unreal.Vector2D(0, 0))
        cs.set_editor_property('layout_data', ld); cs.set_editor_property('auto_size', False)
        sb.set_editor_property('stretch', unreal.Stretch.SCALE_TO_FIT)
        sb.set_editor_property('stretch_direction', unreal.StretchDirection.DOWN_ONLY)
        sb.set_editor_property('visibility', unreal.SlateVisibility.HIT_TEST_INVISIBLE)
        ts = t.get_editor_property('slot')
        ts.set_editor_property('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_LEFT)
        ts.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)
        L(tname, '->', fname, 'box', [round(left, 1), round(top, 1), round(width, 1), round(height, 1)])


def step_save():
    wbp = unreal.load_asset(HUDW)
    BT.compile_blueprint(wbp)
    errs = []
    for gname in ('EventGraph', 'Refresh'):
        try:
            g = BT.get_graph(wbp, gname)
        except Exception:
            continue
        for n in BT.find_nodes(g, '') if g else []:
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception:
                em = ''
            if em:
                errs.append('%s/%s: %s' % (gname, str(n.get_node_title()).split('\n')[0], em))
    RES['errors'] = errs
    L('status', wbp.get_editor_property('status'), 'errors', errs)
    if errs:
        raise RuntimeError('node errors - not saved')
    L('saved', EAL.save_asset(HUDW, only_if_is_dirty=False))


STEP = {'check': step_check, 'apply': step_apply, 'save': step_save}
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for s in P['steps']:
        L('step', s)
        STEP[s]()
    RES['ok'] = True
except Exception:
    RES['ok'] = False
    L('ERR', traceback.format_exc().replace('\n', ' / '))
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'build_subfit.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
L('done', P['steps'], 'ok', RES['ok'])
