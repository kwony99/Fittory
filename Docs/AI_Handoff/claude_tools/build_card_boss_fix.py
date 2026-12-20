# build_card_boss_fix.py - team feedback 3 + 5 (12/11 dawn, HANDOFF.md 59)
#   3. right action card ("quest card"): it stays after the result with an empty gray bar until the next card (user 12/11 03:44
#      chose "① 카드를 계속 남기기"); the wind-up card shows the gray bar too. The card goes only when a part of the game ends
#      (warm-up done = as before, main run end, tutorial end, drone defeated).
#   5. boss: drone HP bar gets the name "경비 드론"; no success / fail signs in the boss fight (the result sound stays,
#      the running stage keeps its signs).
# Editor Python, not during Play (L_MainStage may be open, it is never saved):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_card_boss_fix.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Steps (each runs again safely): 'check' (read only, state old / new) . 'card' (WBP_Subtitle + BP_Player) . 'boss' (BP_BossArena)
#   . 'hp' (WBP_BossHP). Uses the helpers of build_voice.py. Result Saved/ClaudeSurvey/card59/fix_<steps>.json, log 'CLAUDE| BCB'
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
NS = {'P': {'steps': []}}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_voice.py', encoding='utf-8').read(), NS)
P = globals().get('P') or {'steps': ['check']}
STEPS = P.get('steps', ['check'])
OUTF = ROOT + 'Saved/ClaudeSurvey/card59/fix_' + '_'.join(STEPS) + '.json'
os.makedirs(os.path.dirname(OUTF), exist_ok=True)
RES = {'log': [], 'err': []}
BT, T, pin, pins, link, setv, node, IN, OUT, G, owned, has_exec, node_xy, own_call, ext_call, EAL = (NS[k] for k in (
    'BT', 'T', 'pin', 'pins', 'link', 'setv', 'node', 'IN', 'OUT', 'G', 'owned', 'has_exec', 'node_xy', 'own_call', 'ext_call', 'EAL'))
UMG = unreal.get_default_object(unreal.UMGToolSet)
SUB = '/Game/_Jelly/UI/WBP_Subtitle'
HPW = '/Game/_Jelly/UI/WBP_BossHP'
PL = '/Game/_Jelly/Blueprints/BP_Player'
AR = '/Game/_Jelly/Blueprints/BP_BossArena'
GRAY = (122, 128, 138)                 # sRGB of the empty bar (was navy (32, 58, 79), hard to see on the navy card)
NAME = '경비 드론'
TAB = (14, -30, 150, 34)               # name tab inside HPRoot (x, y, w, h): above the panel's left end, 4 px over its top edge


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| BCB ' + s)


def lin(c):
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(f(c[0]), f(c[1]), f(c[2]), c[3] if len(c) > 3 else 1.0)


def scol(c):
    sc = unreal.SlateColor(); sc.set_editor_property('specified_color', lin(c)); return sc


def rounded_brush(fill, outline=None, ow=1.5, r=12):
    b = unreal.SlateBrush()
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX)
    b.set_editor_property('tint_color', scol(fill))
    o = unreal.SlateBrushOutlineSettings()
    o.set_editor_property('corner_radii', unreal.Vector4(r, r, r, r))
    o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS)
    o.set_editor_property('color', scol(outline if outline else (0, 0, 0, 0.0)))
    o.set_editor_property('width', float(ow) if outline else 0.0)
    b.set_editor_property('outline_settings', o)
    return b


def anchor_data(off, align=(0, 0)):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(0, 0)); an.set_editor_property('maximum', unreal.Vector2D(0, 0))
    ad.set_editor_property('anchors', an)
    ad.set_editor_property('alignment', unreal.Vector2D(*align))
    return ad


def widgets(wbp):
    W = {}
    res = UMG.call_method('GetWidgets', (wbp,))
    for info in res.get_editor_property('widgets'):
        v = info.get_editor_property('widget')
        if isinstance(v, str):
            v = unreal.find_object(None, v.split("'")[1] if "'" in v else v)
        if v is not None:
            W[v.get_name()] = v
    return W


def no_play():
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running')


def calls(nodes, t):
    return [n for n in nodes if isinstance(n, unreal.K2Node_CallFunction) and T(n) == t]


def nexts(n, pname='then'):
    return [q.get_owning_node() for q in pin(n, pname, True).list_connected_pins()]


def node_errors(bp, graphs):
    errs, total = [], 0
    for gn in graphs:
        for n in BT.find_nodes(BT.get_graph(bp, gn), ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append([gn, n.get_name(), str(n.get_node_title()).split('\n')[0], em[:160]])
    return total, errs


def finish(bp, path, graphs):
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, graphs)
    st = str(bp.get_editor_property('status'))
    L(path.split('/')[-1], 'compiled', st, 'nodes', total, 'errors', errs)
    if errs or 'ERROR' in st.upper():
        raise RuntimeError('%s has errors - not saved' % path)
    L(path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False))


def getter(g, var, x, y, owner=None):
    # exact getter of a member / widget variable (G() matched GetTimeBarEnd for TimeBar, 12/11)
    tids = (['Variables|%s|Get%s' % (owner, var)] if owner else []) + ['Variables|Default|Get%s' % var]
    for tid in tids:
        n = BT.create_node(g, tid, NS['IP'](x, y))
        if n is None:
            continue
        try:
            return pin(n, var, True)
        except RuntimeError:
            BT.delete_node(n)
    raise RuntimeError('no getter for %s (%s)' % (var, tids))


def drop_orphans(g, where):
    # nodes an earlier failed run left: pure nodes whose outputs go nowhere, SetPercent with nothing running it
    n_del = 0
    for n in list(BT.find_nodes(g, '')):
        if isinstance(n, (unreal.K2Node_FunctionEntry, unreal.K2Node_FunctionResult, unreal.K2Node_Event, unreal.K2Node_CustomEvent)):
            continue
        if has_exec(n):
            if T(n) == 'setpercent' and not pin(n, 'execute').list_connected_pins():
                BT.delete_node(n); n_del += 1
            continue
        if not any(q for op in pins(n, OUT) for q in op.list_connected_pins()):
            BT.delete_node(n); n_del += 1
    if n_del:
        L(where, 'orphans deleted', n_del)


def tint_of(brush):
    c = brush.get_editor_property('tint_color').get_editor_property('specified_color')
    return [round(c.r, 3), round(c.g, 3), round(c.b, 3)]


# ---------------- check ----------------
def state():
    out = {}
    sub = unreal.load_asset(SUB)
    W = widgets(sub)
    st = W['TimeBar'].get_editor_property('widget_style')
    want = lin(GRAY)
    out['bar_bg'] = tint_of(st.get_editor_property('background_image'))
    out['bar_bg_gray'] = all(abs(a - b) < 0.01 for a, b in zip(out['bar_bg'], [want.r, want.g, want.b]))
    gs = BT.get_graph(sub, 'StopTimeBar')
    sn = list(BT.find_nodes(gs, ''))
    vis = [n for n in sn if T(n) == 'setvisibility']
    out['stop_vis'] = [str(pin(n, 'InVisibility').get_pin_value()) for n in vis]
    out['stop_percent0'] = [str(pin(n, 'InPercent').get_pin_value()) for n in sn if T(n) == 'setpercent']
    ge = BT.get_graph(sub, 'EventGraph')
    out['result_hides'] = len(calls(owned(ge, 'ShowResult'), 'hideactioncard'))
    ev = NS['event'](ge, 'ShowActionCard')
    out['card_first'] = [T(m) for m in nexts(ev)]
    pl = unreal.load_asset(PL)
    gp = BT.get_graph(pl, 'EventGraph')
    out['player_hides'] = {e: len(calls(owned(gp, e), 'hideactioncard')) for e in ('MainStageEnd', 'TutorialEnd', 'AddWarmup')}
    ab = unreal.load_asset(AR)
    ga = BT.get_graph(ab, 'EventGraph')
    alln = list(BT.find_nodes(ga, ''))
    out['boss_showresult'] = len(calls(alln, 'showresult'))
    out['boss_sndresult'] = len(calls(alln, 'sndresult'))
    out['boss_defeat_hide'] = len(calls(owned(ga, 'DroneDefeated'), 'hideactioncard'))
    hw = widgets(unreal.load_asset(HPW))
    nt = hw.get('NameText')
    out['hp_name'] = str(nt.get_editor_property('text')) if nt else None
    out['hp_name_parent'] = nt.get_parent().get_name() if nt else None
    new = (out['bar_bg_gray'] and out['stop_vis'] == ['HitTestInvisible'] and out['stop_percent0'] in (['0.0'], ['0.000000'])
           and out['result_hides'] == 0 and out['card_first'] == ['stoptimebar']
           and out['player_hides'] == {'MainStageEnd': 1, 'TutorialEnd': 1, 'AddWarmup': 1}
           and out['boss_showresult'] == 0 and out['boss_sndresult'] == 6 and out['boss_defeat_hide'] == 1
           and out['hp_name'] == NAME and out['hp_name_parent'] == 'HPRoot')
    out['state'] = 'new' if new else 'old'
    return out


def step_check():
    s = state()
    RES['check'] = s
    L('check', json.dumps(s, ensure_ascii=False))


# ---------------- 3. card ----------------
def step_card():
    no_play()
    sub = unreal.load_asset(SUB)
    W = widgets(sub)
    # gray empty bar (the yellow fill drains over it; it is what stays after the result)
    tb = W['TimeBar']
    st = tb.get_editor_property('widget_style')
    bg = st.get_editor_property('background_image')
    bg.set_editor_property('tint_color', scol(GRAY))
    st.set_editor_property('background_image', bg)
    tb.set_editor_property('widget_style', st)
    L('TimeBar background', GRAY)
    # StopTimeBar: Set TimeBarActive false ▷ SetPercent (TimeBar, 0) ▷ SetVisibility (TimeBarBox, Hit Test Invisible)  (was Collapsed)
    gs = BT.get_graph(sub, 'StopTimeBar')
    drop_orphans(gs, 'StopTimeBar')
    sn = list(BT.find_nodes(gs, ''))
    vis = [n for n in sn if T(n) == 'setvisibility']
    if len(vis) != 1:
        raise RuntimeError('StopTimeBar: %d SetVisibility' % len(vis))
    setv(vis[0], 'InVisibility', 'HitTestInvisible')
    if not [n for n in sn if T(n) == 'setpercent']:
        prev = list(pin(vis[0], 'execute').list_connected_pins())
        x, y = node_xy(vis[0])
        sp = node(gs, 'Progress|SetPercent', x - 40, y + 220)
        link(getter(gs, 'TimeBar', x - 260, y + 320, 'WBP_Subtitle'), None, sp, 'self')
        setv(sp, 'InPercent', '0.0')
        for q in prev:
            q.break_single_pin_link(pin(vis[0], 'execute'))
            link(q, None, sp, 'execute')
        link(sp, 'then', vis[0], 'execute')
        L('StopTimeBar: SetPercent 0 added before', vis[0].get_name())
    ge = BT.get_graph(sub, 'EventGraph')
    # ShowResult: the card no longer goes after the sign
    for n in calls(owned(ge, 'ShowResult'), 'hideactioncard'):
        if nexts(n):
            raise RuntimeError('HideActionCard in ShowResult runs something after it')
        L('ShowResult: delete', n.get_name()); BT.delete_node(n)
    # ShowActionCard: every new card starts with the empty gray bar (StartTimeBar / SetHoldBar after it fill it)
    ev = NS['event'](ge, 'ShowActionCard')
    if [T(m) for m in nexts(ev)] != ['stoptimebar']:
        def build(p):
            x, y = node_xy(ev)
            c = own_call(ge, sub, 'StopTimeBar', x + 60, y - 200)
            link(p, None, c, 'execute')
            return [pin(c, 'then', True)]
        NS['insert_after'](ge, ev, 'then', build)
        L('ShowActionCard: StopTimeBar first')
    finish(sub, SUB, ['EventGraph', 'StopTimeBar'])
    # BP_Player: the card goes when the main run or the tutorial ends
    pl = unreal.load_asset(PL)
    gp = BT.get_graph(pl, 'EventGraph')
    for e in ('MainStageEnd', 'TutorialEnd'):
        if calls(owned(gp, e), 'hideactioncard'):
            L(e, 'already hides the card'); continue
        evn = NS['event'](gp, e)
        def build(p, evn=evn):
            x, y = node_xy(evn)
            h = ext_call(gp, 'WBPSubtitle', 'HideActionCard', x + 60, y - 220)
            link(getter(gp, 'SubtitleWidget', x - 160, y - 120, 'BP_Player'), None, h, 'self')
            link(p, None, h, 'execute')
            return [pin(h, 'then', True)]
        NS['insert_after'](gp, evn, 'then', build)
        L(e, ': HideActionCard first')
    finish(pl, PL, ['EventGraph'])


# ---------------- 5. boss signs ----------------
def step_boss():
    no_play()
    ab = unreal.load_asset(AR)
    ga = BT.get_graph(ab, 'EventGraph')
    defeat = set(n.get_path_name() for n in owned(ga, 'DroneDefeated'))
    srs = calls(list(BT.find_nodes(ga, '')), 'showresult')
    L('ShowResult calls', len(srs))
    for sr in srs:
        tgt = list(pin(sr, 'self').list_connected_pins())
        if len(tgt) != 1:
            raise RuntimeError('%s target links %d' % (sr.get_name(), len(tgt)))
        sp = pin(sr, 'Success')
        s_src = list(sp.list_connected_pins())
        s_val = str(sp.get_pin_value())
        prev = list(pin(sr, 'execute').list_connected_pins())
        nxt = list(pin(sr, 'then', True).list_connected_pins())
        x, y = node_xy(sr)
        snd = ext_call(ga, 'WBPSubtitle', 'SndResult', x, y)
        link(tgt[0], None, snd, 'self')
        if s_src:
            link(s_src[0], None, snd, 'Success')
        else:
            setv(snd, 'Success', s_val)
        stp = ext_call(ga, 'WBPSubtitle', 'StopTimeBar', x + 260, y)
        link(tgt[0], None, stp, 'self')
        link(snd, 'then', stp, 'execute')
        tail = stp
        if sr.get_path_name() in defeat:
            hd = ext_call(ga, 'WBPSubtitle', 'HideActionCard', x + 520, y)
            link(tgt[0], None, hd, 'self')
            link(stp, 'then', hd, 'execute')
            tail = hd
        for q in prev:
            q.break_single_pin_link(pin(sr, 'execute'))
            link(q, None, snd, 'execute')
        for q in nxt:
            pin(sr, 'then', True).break_single_pin_link(q)
            link(tail, 'then', q, None)
        L('  ', sr.get_name(), '-> SndResult (Success', s_src and T(s_src[0].get_owning_node()) or s_val, ') + StopTimeBar',
          '+ HideActionCard' if tail is not stp else '')
        BT.delete_node(sr)
    finish(ab, AR, ['EventGraph'])


# ---------------- 5. HP bar name ----------------
def step_hp():
    no_play()
    wbp = unreal.load_asset(HPW)
    W = widgets(wbp)
    hpr = W['HPRoot']
    def add(cls, nm):
        if nm in W:
            return W[nm]
        info = UMG.call_method('AddWidget', (wbp, cls, nm, hpr, -1))
        w = info.get_editor_property('widget')
        if isinstance(w, str):
            w = unreal.find_object(None, w.split("'")[1] if "'" in w else w)
        if w is None:
            raise RuntimeError('AddWidget failed ' + nm)
        W[nm] = w
        return w
    tab = add(unreal.Image, 'NameTab')
    tab.set_editor_property('brush', rounded_brush((24, 32, 64, 1.0), (255, 160, 48, 1.0), 2.0, 10))
    tab.set_editor_property('visibility', unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    sl = tab.get_editor_property('slot'); sl.set_editor_property('layout_data', anchor_data(TAB)); sl.set_editor_property('auto_size', False)
    tx = add(unreal.TextBlock, 'NameText')
    tx.set_editor_property('text', unreal.Text(NAME))
    card_font = widgets(unreal.load_asset(SUB))['CardTitle'].get_editor_property('font')     # F_NotoSansKR (game HUD font)
    f = unreal.SlateFontInfo()
    f.set_editor_property('font_object', card_font.get_editor_property('font_object'))
    f.set_editor_property('typeface_font_name', 'Bold')
    f.set_editor_property('size', 20)
    tx.set_editor_property('font', f)
    tx.set_editor_property('color_and_opacity', scol((255, 241, 214, 1.0)))
    tx.set_editor_property('visibility', unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    sl = tx.get_editor_property('slot')
    sl.set_editor_property('layout_data', anchor_data((TAB[0] + TAB[2] / 2.0, TAB[1] + TAB[3] / 2.0, 0, 0), (0.5, 0.5)))
    sl.set_editor_property('auto_size', True)
    UMG.call_method('ToggleWidgetAsVariable', (wbp, tx, True))      # like HPRoot / MainBar: readable from tests and other BPs
    L('HP name tab', TAB, 'text', NAME)
    finish(wbp, HPW, ['EventGraph'])


try:
    for s in STEPS:
        L('step', s)
        {'check': step_check, 'card': step_card, 'boss': step_boss, 'hp': step_hp}[s]()
except Exception:
    RES['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / ')[-700:])
with open(OUTF, 'w', encoding='utf-8') as fo:
    json.dump(RES, fo, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(RES['err']))
