# build_wake_widget.py - the bunny wake scene widgets (2026-12-13, HANDOFF 61)
#   /Game/_Jelly/Wake/WBP_BunnyWake (ZOrder -1, under the HUD): the five clips, the blend boxes, the key / mouth sheets, the arcs,
#   and the scene's state machine (the teammate's Fittory_Bunny_Play_v11.html draw() rules)
#   /Game/_Jelly/Wake/WBP_WakeGo (ZOrder 20): the "같이 가자" button and the black fade at the end
# Steps (P = {'steps': [...]}), each can run again:
#   'layout' WBP_BunnyWake widget tree, variables, empty custom events (StartScene, RegisterFullBody, RegisterHipTurn,
#            PressEnter, GoTogether, Clip01End, Clip02End, Clip06End)
#   'probe'  read only: node type ids this builder needs -> Saved/ClaudeSurvey/wake/widget_probe.json
#   'go'     WBP_WakeGo tree + logic (ShowButton, HideButton, FadeToBlack(Seconds), FadeFromBlack(Seconds) (12/14: black -> clear,
#            then removes itself), Tick, button On Clicked ->
#            Get All Widgets Of Class (WBP_BunnyWake) [0] .GoTogether)
#   'logic'  WBP_BunnyWake graphs (rebuilt each run) + an empty custom event WakeDone on BP_GameManager when missing
#   'tidy'   drop unlinked nodes from WBP_BunnyWake's event graph, compile, save (after a 'logic' run that stopped half way)
#   'check'  read only: widgets, variables, graphs, compile state
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_wake_widget.py',encoding='utf-8').read(), {'P': {'steps': ['layout', 'probe']}})
# Log 'CLAUDE| WKW'. Play test: pie_wake_test.py scene 'widget'.
# 12/15 (HANDOFF 67): the sound member's recordings instead of the clips' machine voices (the GM mutes the clip sounds,
#   build_wake_voice.py). Lines follow the recordings and run on their own clock TalkT (it keeps going after 02 / 06 end:
#   the 03 / 07 idle loops play meanwhile); the wait starts when 02 has ended and the ask talk is over, the button comes when 06
#   has ended and the rise talk is over; turns 2 / 3 / 4 say S3_02 in three parts; the guide line says EN_04; 'logic' also
#   rebuilds SkipScene (build_skip.py 'wake'). 12/15 오후: the 01 line's name is '안내' (ShowLineAs), not '버니'.
import unreal, json, os, traceback

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/wake_graph_helpers.py', encoding='utf-8').read(), globals())
OUTD = ROOT + 'Saved/ClaudeSurvey/wake/'
WAKE = '/Game/_Jelly/Wake'
WTEX = WAKE + '/Textures'
WBW, WGO = WAKE + '/WBP_BunnyWake', WAKE + '/WBP_WakeGo'
WBW_CLS, WGO_CLS = WBW + '.WBP_BunnyWake_C', WGO + '.WBP_WakeGo_C'
HUD_CLS = '/Game/_Jelly/UI/WBP_Subtitle.WBP_Subtitle_C'
GM_PATH = '/Game/_Jelly/Blueprints/BP_GameManager'
GM_CLS = GM_PATH + '.BP_GameManager_C'
PL_CLS = '/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'
META = json.load(open(ROOT + 'Docs/UI_Source/Wake/textures/_meta.json', encoding='utf-8'))
CLIPS = [1, 2, 3, 6, 7]
EVENTS = ['StartScene', 'RegisterFullBody', 'RegisterHipTurn', 'PressEnter', 'GoTogether', 'Clip01End', 'Clip02End', 'Clip06End']
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'log': []}
AT = unreal.AssetToolsHelpers.get_asset_tools()


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| WKW ' + s)


def load(path):
    return unreal.load_asset(path) if EAL.does_asset_exist(path) else None


def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v


def tree(wbp):
    W = {}
    try:
        for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
            w = as_obj(info.get_editor_property('widget'))
            if w is not None:
                W[w.get_name()] = w
    except Exception as ex:
        L('GetWidgets failed', ex)
    return W


def add(wbp, W, cls, nm, parent):
    if nm in W:
        return W[nm]
    info = UMG.call_method('AddWidget', (wbp, cls, nm, parent, -1))
    w = as_obj(info.get_editor_property('widget'))
    if w is None or w.get_name() != nm:
        raise RuntimeError('AddWidget %s gave %s' % (nm, w.get_name() if w else None))
    W[nm] = w
    return w


def var_on(wbp, w):
    UMG.call_method('ToggleWidgetAsVariable', (wbp, w, True))


def anchor_data(off, amin, amax, align):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(*amin)); an.set_editor_property('maximum', unreal.Vector2D(*amax))
    ad.set_editor_property('anchors', an); ad.set_editor_property('alignment', unreal.Vector2D(*align))
    return ad


def place(w, x, y, ww, hh):
    sl = w.get_editor_property('slot')
    sl.set_editor_property('layout_data', anchor_data((x, y, ww, hh), (0, 0), (0, 0), (0, 0)))
    sl.set_editor_property('auto_size', False)


def full(w):
    sl = w.get_editor_property('slot')
    sl.set_editor_property('layout_data', anchor_data((0, 0, 0, 0), (0, 0), (1, 1), (0, 0)))


def V2S(x, y):
    v = unreal.DeprecateSlateVector2D()
    try:
        v.set_editor_property('x', float(x)); v.set_editor_property('y', float(y))
    except Exception:
        v.import_text('(X=%f,Y=%f)' % (float(x), float(y)))
    return v


def scol(r, g, b, a):
    sc = unreal.SlateColor()
    sc.set_editor_property('specified_color', unreal.LinearColor(r, g, b, a))
    return sc


def brush(res, w, h, tint=(1, 1, 1, 1)):
    b = unreal.SlateBrush()
    if res is not None:
        b.set_editor_property('resource_object', res)
    b.set_editor_property('image_size', V2S(w, h))
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE)
    b.set_editor_property('tint_color', scol(*tint))
    return b


def image(wbp, W, nm, parent, res, x, y, ww, hh, tint=(1, 1, 1, 1), vis=unreal.SlateVisibility.HIT_TEST_INVISIBLE):
    im = add(wbp, W, unreal.Image, nm, parent)
    im.set_editor_property('brush', brush(res, ww, hh, tint))
    im.set_editor_property('visibility', vis)
    place(im, x, y, ww, hh)
    return im


def clipbox(wbp, W, nm, parent, x, y, ww, hh):
    c = add(wbp, W, unreal.CanvasPanel, nm, parent)
    c.set_editor_property('clipping', unreal.WidgetClipping.CLIP_TO_BOUNDS)
    c.set_editor_property('visibility', unreal.SlateVisibility.HIDDEN)
    place(c, x, y, ww, hh)
    return c


def make_wbp(path):
    wbp = load(path)
    if wbp is None:
        f = unreal.WidgetBlueprintFactory(); f.set_editor_property('parent_class', unreal.UserWidget)
        d, name = path.rsplit('/', 1)
        wbp = AT.create_asset(name, d, unreal.WidgetBlueprint, f)
        L('made', path)
    return wbp


def node_errors(bp):
    errs = []
    for gr in BT.list_graphs(bp) if hasattr(BT, 'list_graphs') else []:
        pass
    return errs


def compile_save_wbp(wbp, path, graphs):
    UMG.call_method('CompileWidgetBlueprint', (wbp,))
    st = str(wbp.get_editor_property('status'))
    errs = graph_errors(wbp, graphs)
    L(path.split('/')[-1], 'compiled', st, 'node errors', len(errs), errs[:12])
    if 'ERROR' in st.upper() or errs:
        raise RuntimeError('%s has errors - not saved' % path)
    L(path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False))


# =================== layout ===================
def step_layout():
    wbp = make_wbp(WBW)
    W = tree(wbp)
    HTI, HID, COL = unreal.SlateVisibility.HIT_TEST_INVISIBLE, unreal.SlateVisibility.HIDDEN, unreal.SlateVisibility.COLLAPSED
    root = add(wbp, W, unreal.CanvasPanel, 'Root', None)
    root.set_editor_property('visibility', HTI)
    blk = add(wbp, W, unreal.Image, 'Black', root)
    blk.set_editor_property('brush', brush(None, 32, 32, (0, 0, 0, 1))); blk.set_editor_property('visibility', HTI); full(blk)
    fit = add(wbp, W, unreal.ScaleBox, 'Fit', root)
    fit.set_editor_property('stretch', unreal.Stretch.SCALE_TO_FIT); fit.set_editor_property('visibility', HTI); full(fit)
    fb = add(wbp, W, unreal.SizeBox, 'FrameBox', fit)
    fb.set_width_override(1920.0); fb.set_height_override(1080.0); fb.set_editor_property('visibility', HTI)
    frame = add(wbp, W, unreal.CanvasPanel, 'Frame', fb)
    frame.set_editor_property('visibility', HTI)
    image(wbp, W, 'Neutral', frame, unreal.load_asset(WTEX + '/T_Wake_Neutral'), 0, 0, 1920, 1080)
    for n in CLIPS:
        image(wbp, W, 'V%02d' % n, frame, unreal.load_asset('%s/MT_Wake%02d' % (WAKE, n)), 0, 0, 1920, 1080, vis=HID)
    mt01 = unreal.load_asset(WAKE + '/MT_Wake01')
    for nm, (x, y, ww, hh) in (('BlendA', (430, 416, 756, 454)), ('BlendB', (855, 0, 620, 370))):
        c = clipbox(wbp, W, nm, frame, x, y, ww, hh)
        c.set_editor_property('render_opacity', 0.0)
        image(wbp, W, nm + 'Img', c, mt01, -x, -y, 1920, 1080)
    kc = clipbox(wbp, W, 'KeyClip', frame, *(META['T_Wake_KeySheet']['pos'] + META['T_Wake_KeySheet']['size']))
    image(wbp, W, 'KeySheet', kc, unreal.load_asset(WTEX + '/T_Wake_KeySheet'), 0, 0, 960, 576)
    mc = clipbox(wbp, W, 'MouthClip', frame, *(META['T_Wake_MouthSheet']['pos'] + META['T_Wake_MouthSheet']['size']))
    image(wbp, W, 'MouthSheet', mc, unreal.load_asset(WTEX + '/T_Wake_MouthSheet'), 0, 0, 912, 216)
    am = META['T_Wake_KeyArc']
    image(wbp, W, 'KeyArc', frame, unreal.load_asset(WTEX + '/T_Wake_KeyArc'), am['pos'][0], am['pos'][1], am['size'][0], am['size'][1], vis=HID)
    fade = add(wbp, W, unreal.Image, 'FadeIn', root)
    fade.set_editor_property('brush', brush(None, 32, 32, (0, 0, 0, 1))); fade.set_editor_property('visibility', COL); full(fade)
    W = tree(wbp)
    for nm in ['V%02d' % n for n in CLIPS] + ['BlendA', 'BlendB', 'KeyClip', 'KeySheet', 'MouthClip', 'MouthSheet', 'KeyArc', 'FadeIn']:
        var_on(wbp, W[nm])
    # member variables
    for nm in ('Phase', 'Accepted', 'Finished', 'ActiveClip', 'ShownClip', 'PendingClip', 'LineIdx'):
        ensure_var(wbp, nm, 'int')
    for nm in ('ClipTime', 'TurnTime', 'VoiceTime', 'BlendT', 'BlendAlpha', 'FadeT'):
        ensure_var(wbp, nm, 'float')
    for nm in ('Started', 'FullBodyOK', 'SeenLow', 'VoiceTurn', 'CardSwitched', 'GuideOn', 'CueShown'):
        ensure_var(wbp, nm, 'bool')
    ensure_var(wbp, 'Players', 'obj', unreal.MediaPlayer, array=True)
    ensure_var(wbp, 'Videos', 'obj', unreal.Image, array=True)
    ensure_var(wbp, 'LineClip', 'int', array=True)
    ensure_var(wbp, 'LineAt', 'float', array=True)
    ensure_var(wbp, 'LineDur', 'float', array=True)
    ensure_var(wbp, 'LineText', 'text', array=True)
    ensure_var(wbp, 'HUD', 'obj', unreal.load_class(None, HUD_CLS))
    ensure_var(wbp, 'GM', 'obj', unreal.load_class(None, GM_CLS))
    BT.compile_blueprint(wbp)
    g = BT.get_graph(wbp, 'EventGraph')
    have = events_of(g)
    for k, nm in enumerate(EVENTS):
        if nm not in have:
            BT.add_event(wbp, nm, IP(0, 4000 + 600 * k))
            L('event added', nm)
    compile_save_wbp(wbp, WBW, ['EventGraph'])
    L('layout widgets', sorted(tree(wbp).keys()))


# =================== probe ===================
PROBE = ['Operators', 'Floor', 'Clamp', 'GetTotalSeconds', 'Sin', 'SelectFloat', 'MakeArray', 'Get(acopy)', 'PlaySound2D',
         'SetInputModeGameAndUI', 'SetInputModeGameOnly', 'SetShowMouseCursor', 'ShowMouseCursor', 'MediaPlayer', 'EndReached',
         'SetPosition', 'SetRenderOpacity', 'SetRenderScale', 'SetVisibility', 'Delay', 'GetActorOfClass', 'CreateWidget',
         'AddtoViewport', 'RemovefromParent', 'FormatText', 'ToText(Integer)', 'ToFloat(Integer)', 'IsValid', 'Sequence',
         'Branch', 'EventTick', 'EventDestruct', 'EventConstruct', 'SlotasCanvasSlot', 'GetOwningPlayer', 'Truncate', 'Percent',
         'BooleanOR', 'ORBoolean', 'ANDBoolean', 'NOTBoolean', 'IsInViewport']


def step_probe():
    wbp = load(WBW)
    g = BT.get_graph(wbp, 'EventGraph')
    out = {}
    for f in PROBE:
        try:
            ids = sorted({str(t) for t in BT.find_node_types(g, f, [])}, key=len)
        except Exception as ex:
            ids = ['err %s' % ex]
        out[f] = ids[:40]
        L('probe', f, len(ids), ids[:8])
    RES['probe'] = out


# =================== check ===================
def step_check():
    for path in (WBW, WGO):
        wbp = load(path)
        if wbp is None:
            L('missing', path); continue
        L(path.split('/')[-1], 'widgets', sorted(tree(wbp).keys()))
        L(path.split('/')[-1], 'vars', var_names(wbp))
        L(path.split('/')[-1], 'status', str(wbp.get_editor_property('status')))



# =================== go (WBP_WakeGo) ===================
def step_go():
    wbp = make_wbp(WGO)
    W = tree(wbp)
    SHTI = unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE
    root = add(wbp, W, unreal.CanvasPanel, 'Root', None); root.set_editor_property('visibility', SHTI)
    fit = add(wbp, W, unreal.ScaleBox, 'GoFit', root)
    fit.set_editor_property('stretch', unreal.Stretch.SCALE_TO_FIT); fit.set_editor_property('visibility', SHTI); full(fit)
    box = add(wbp, W, unreal.SizeBox, 'GoBox', fit)
    box.set_width_override(1920.0); box.set_height_override(1080.0); box.set_editor_property('visibility', SHTI)
    cv = add(wbp, W, unreal.CanvasPanel, 'GoCanvas', box); cv.set_editor_property('visibility', SHTI)
    bm = META['T_Wake_GoBtn']
    btn = add(wbp, W, unreal.Button, 'GoButton', cv)
    place(btn, bm['pos'][0], bm['pos'][1], bm['size'][0], bm['size'][1])
    st = btn.get_editor_property('widget_style')
    n_tex, h_tex = unreal.load_asset(WTEX + '/T_Wake_GoBtn'), unreal.load_asset(WTEX + '/T_Wake_GoBtn_H')
    for k, tex, tint in (('normal', n_tex, (1, 1, 1, 1)), ('hovered', h_tex, (1, 1, 1, 1)), ('pressed', n_tex, (0.85, 0.85, 0.85, 1)),
                         ('disabled', n_tex, (0.6, 0.6, 0.6, 1))):
        st.set_editor_property(k, brush(tex, bm['size'][0], bm['size'][1], tint))
    st.set_editor_property('normal_padding', unreal.Margin(0, 0, 0, 0))
    st.set_editor_property('pressed_padding', unreal.Margin(0, 0, 0, 0))
    btn.set_editor_property('widget_style', st)
    btn.set_editor_property('visibility', unreal.SlateVisibility.COLLAPSED)
    rtp = btn.set_editor_property('render_transform_pivot', unreal.Vector2D(0.5, 0.5))
    fade = add(wbp, W, unreal.Image, 'Fade', root)
    fade.set_editor_property('brush', brush(None, 32, 32, (0, 0, 0, 1)))
    fade.set_editor_property('visibility', unreal.SlateVisibility.COLLAPSED); full(fade)
    W = tree(wbp)
    var_on(wbp, W['GoButton']); var_on(wbp, W['Fade'])
    for nm in ('ShowT', 'FadeT', 'FadeDur'):
        ensure_var(wbp, nm, 'float')
    ensure_var(wbp, 'FadeOut', 'bool')                    # 12/14: FadeFromBlack (the GM lifts the black after the scene)
    BT.compile_blueprint(wbp)
    for fn, params in (('ShowButton', []), ('HideButton', []), ('FadeToBlack', [('Seconds', 'float')]),
                       ('FadeFromBlack', [('Seconds', 'float')])):
        gf = fgraph(wbp, fn, True)
        for pn, pk in params:
            fparam(gf, pn, pk)
    BT.compile_blueprint(wbp)
    g = BT.get_graph(wbp, 'EventGraph')
    clear_graph(g)
    # Construct: hidden, not fading
    b = GB(g, 0, 0).at(node(g, TID['ev_construct'], 0, 0), 'then')
    b.setvar('ShowT', -1.0); b.setvar('FadeT', -1.0); b.setvar('FadeOut', False)
    # Tick: pop the button in (0.3 s), fade to black / from black (then remove itself)
    tk = node(g, TID['ev_tick'], 0, 900)
    dt = pin(tk, 'InDeltaTime', True)
    b = GB(g, 0, 900).at(tk, 'then')
    sq = b.seq(2)
    b0 = b.fork(sq, 'then_0', 0)
    br = b0.branch(b0.and_(b0.ge(b0.v('ShowT'), 0.0), b0.lt(b0.v('ShowT'), 0.3)))
    b0.at(br, 'then')
    b0.setvar('ShowT', b0.add(b0.v('ShowT'), dt))
    a = b0.clampf(b0.div(b0.v('ShowT'), 0.3), 0.0, 1.0)
    b0.opacity(b0.v('GoButton'), a)
    s_ = b0.add(b0.mul(a, 0.1), 0.9)
    b0.call(TID['scale'], target=b0.v('GoButton'), Scale=b0.v2(s_, s_))
    b1 = b.fork(sq, 'then_1', 700)
    br = b1.branch(b1.ge(b1.v('FadeT'), 0.0))
    b1.at(br, 'then')
    b1.setvar('FadeT', b1.add(b1.v('FadeT'), dt))
    a = b1.clampf(b1.div(b1.v('FadeT'), b1.clampf(b1.v('FadeDur'), 0.01, 100.0)), 0.0, 1.0)
    b1.opacity(b1.v('Fade'), b1.selectf(b1.add(b1.mul(a, -1.0), 1.0), a, b1.v('FadeOut')))
    br = b1.branch(b1.and_(b1.v('FadeOut'), b1.ge(b1.v('FadeT'), b1.v('FadeDur'))))
    b1.at(br, 'then')
    b1.setvar('FadeT', -1.0)
    b1.vis(b1.v('Fade'), COL)
    b1.call(TID['remove'])                                # no target = this widget
    # button click -> the scene widget's GoTogether
    ev = on_click(wbp, g, 'GoButton', 0, 2200)
    b = GB(g, 0, 2200).at(ev, 'then')
    gaw = b.mk(tid_or(g, 'Widget|GetAllWidgetsofClass', 'GetAllWidgetsOfClass', 'GetAllWidgets'), True)
    b.go(gaw)
    set_cls(gaw, 'WidgetClass', WBW_CLS)
    setv(gaw, 'TopLevelOnly', 'true')
    found = pin(gaw, 'FoundWidgets', True)
    ln = b.mk(TID['length']); link(found, None, ln, 'TargetArray')
    br = b.branch(b.gt(opin(ln, 'ReturnValue'), 0))
    b.at(br, 'then')
    ga = b.mk(TID['aget']); link(found, None, ga, 'Array'); setv(ga, 'Dimension 1', '0')
    b.call(tid_or(g, 'Class|WBPBunnyWake|GoTogether', 'GoTogether', 'WBPBunnyWake'), target=opin(ga, 'Output'))
    # functions
    gf = BT.get_graph(wbp, 'ShowButton')
    b = GB(gf, 0, 0).at(entry(gf), 'then')
    b.vis(b.v('GoButton'), VISI)
    b.opacity(b.v('GoButton'), 0.0)
    b.setvar('ShowT', 0.0)
    pc = opin(b.mk(TID['owner']), 'ReturnValue')
    n = b.call(TID['gameui'], PlayerController=pc)
    for k, v in (('InMouseLockMode', 'DoNotLock'), ('bHideCursorDuringCapture', 'false')):
        try:
            setv(n, k, v)
        except Exception as ex:
            L('gameui pin', k, ex)
    n = b.call(TID['cursor'], target=pc)
    setv(n, apin(n, ['bShowMouseCursor', 'ShowMouseCursor']).get_pin_name(), 'true')
    gf = BT.get_graph(wbp, 'HideButton')
    b = GB(gf, 0, 0).at(entry(gf), 'then')
    b.vis(b.v('GoButton'), COL)
    b.setvar('ShowT', -1.0)
    pc = opin(b.mk(TID['owner']), 'ReturnValue')
    b.call(TID['gameonly'], PlayerController=pc)
    n = b.call(TID['cursor'], target=pc)
    setv(n, apin(n, ['bShowMouseCursor', 'ShowMouseCursor']).get_pin_name(), 'false')
    gf = BT.get_graph(wbp, 'FadeToBlack')
    en = entry(gf)
    b = GB(gf, 0, 0).at(en, 'then')
    b.setvar('FadeDur', pin(en, 'Seconds', True))
    b.setvar('FadeT', 0.0)
    b.setvar('FadeOut', False)
    b.opacity(b.v('Fade'), 0.0)
    b.vis(b.v('Fade'), HTI)
    # FadeFromBlack(Seconds): from full black to clear, then the widget removes itself (GM BeginTutorialAwake, 12/14)
    gf = BT.get_graph(wbp, 'FadeFromBlack')
    en = entry(gf)
    b = GB(gf, 0, 0).at(en, 'then')
    b.setvar('FadeDur', pin(en, 'Seconds', True))
    b.setvar('FadeT', 0.0)
    b.setvar('FadeOut', True)
    b.opacity(b.v('Fade'), 1.0)
    b.vis(b.v('Fade'), HTI)
    compile_save_wbp(wbp, WGO, ['EventGraph', 'ShowButton', 'HideButton', 'FadeToBlack', 'FadeFromBlack'])


# =================== logic (WBP_BunnyWake) ===================
# the 01 line and GUIDE last 3600 s = until the next line / the first turn's HideLine (12/14)
# 12/15: the sound member's voices (Drive 01_스토리_튜토리얼, wake_voice_prep.py -> wake_voice.json). Lines follow the recordings
# (Notion 「보이스 대사 리스트」, '…' as '...'). The 01 line is a subtitle only (not a bunny line, the user 12/15).
# Groups: 0 = look (clip 01), 1 = ask (clip 02, then the 03 idle), 2 = rise (clip 06, then the 07 idle). TalkT starts on the
# first frame the group's clip is shown and keeps counting after the clip ends.
VO = '/Game/_Jelly/Sound/VOICE/BUNNY/'
VLEN = {'VO_BUNNY_S2_03': 4.25, 'VO_BUNNY_S2_04': 7.16, 'VO_BUNNY_S3_01': 3.63, 'VO_BUNNY_S4_01': 3.75,
        'VO_BUNNY_S4_05': 4.52, 'VO_BUNNY_S3_02_1': 1.34, 'VO_BUNNY_S3_02_2': 0.82, 'VO_BUNNY_S3_02_3': 1.89}
VNEXT = {'VO_BUNNY_S2_03': 1.66, 'VO_BUNNY_S2_04': 4.47, 'VO_BUNNY_S4_05': 3.24}      # where the 2nd phrase starts
GAP = 0.45                    # silence between two voices
TAIL = 0.3                    # after a group's last voice, before the wait / the button
ASK0, RISE0 = 0.08, 2.58      # the first voice of 02 / 06 (the clips' own first line times)


def vo(name):
    return VO + name + '.' + name


def talk_rows(group, t0, items):
    # items: (voice, first phrase, second phrase or None) -> rows (group, at, line, subtitle s, voice or ''), group end time
    rows, t = [], t0
    for k, (v, a, b) in enumerate(items):
        last = k == len(items) - 1
        rest = TAIL if last else GAP
        if b is None:
            rows.append((group, round(t, 2), a, round(VLEN[v] + rest, 2), v))
        else:
            rows.append((group, round(t, 2), a, round(VNEXT[v], 2), v))
            rows.append((group, round(t + VNEXT[v], 2), b, round(VLEN[v] - VNEXT[v] + rest, 2), ''))
        t += VLEN[v] + (0.0 if last else GAP)
    return rows, round(t + TAIL, 2)


ASK_ROWS, ASK_END = talk_rows(1, ASK0, [
    ('VO_BUNNY_S2_03', '앗! 보인다...!', '너 움직일 수 있구나. 다행이다...'),
    ('VO_BUNNY_S2_04', '근데 나는... 태엽이 다 풀려서 몸이 하나도 안 움직여.', '으, 저 소리 점점 가까워지는데...'),
    ('VO_BUNNY_S3_01', '등에 태엽 있지? 너가 감아줄래? 부탁할게!', None)])
RISE_ROWS, RISE_END = talk_rows(2, RISE0, [
    ('VO_BUNNY_S4_01', '고마워. 네가 아니었으면 난 지금쯤...', None),
    ('VO_BUNNY_S4_05', '나 혼자서는 태엽이 금방 풀리니까...', '같이 가 줄 수 있어?')])
LINES = [(0, 0.32, '온몸이 화면에 보이도록 서 줘.', 3600.0, '')] + ASK_ROWS + RISE_ROWS
# 12/15 오후 (user): LINES[0] is a guide, not the bunny -> its subtitle name is '안내' (pale blue-grey, other names: 버니 orange,
# 경비 드론 red, 섀도우 lilac); ShowLineAs only checks the bunny-subtitle setting for '버니', so the guide always shows
GUIDE_NAME, GUIDE_COLOR = '안내', '(R=0.78,G=0.86,B=0.96,A=1.0)'
assert len(LINES) == 9, 'LINES must hold 9 rows (01 x1, ask x5, rise x3)'
CARD_AT = [r[1] for r in ASK_ROWS if r[4] == 'VO_BUNNY_S3_01'][0]    # 준비운동 / 골반 돌리기 with "등에 태엽 있지?"
GUIDE = ('허리에 손을 올리고 골반을 크게 돌려 줘!', 3600.0)
VO_GUIDE = vo('VO_BUNNY_EN_04')
# turns 2 / 3 / 4 (Finished 1 / 2 / 3 when they start) say S3_02 in three parts; the next turn waits for the voice
TURN_VO = [('VO_BUNNY_S3_02_1', '귀가 움직여...'), ('VO_BUNNY_S3_02_2', '팔도!'), ('VO_BUNNY_S3_02_3', '조금만 더, 조금만...')]
CUE_AT = 0.05                 # the cue subtitle this long into the turn's voice
SND_TICK = WAKE + '/S_Wake_Tick.S_Wake_Tick'
FUNCS = [('StartClip', [('Index', 'int')]), ('UpdateTime', [('Dt', 'float')]), ('UpdateShown', []), ('UpdateLines', [('Dt', 'float')]),
         ('UpdateCard', []), ('UpdateTurn', [('Dt', 'float')]), ('TurnDone', []), ('UpdateBlend', [('Dt', 'float')]),
         ('UpdateOverlays', []), ('StartAsk', []), ('StartDetect', []), ('StartWait', []), ('StartRise', []), ('StartEnd', [])]


def gm_wakedone():
    gm = unreal.load_asset(GM_PATH)
    g = BT.get_graph(gm, 'EventGraph')
    if 'WakeDone' in events_of(g):
        L('GM WakeDone already there'); return
    BT.add_event(gm, 'WakeDone', IP(0, 26000))
    BT.compile_blueprint(gm)
    errs = graph_errors(gm, ['EventGraph'])
    if errs:
        raise RuntimeError('GM errors after WakeDone: %s' % errs[:5])
    L('GM WakeDone added (empty), saved', EAL.save_asset(GM_PATH, only_if_is_dirty=False))


def hud_call(b, fn, **args):
    return b.call('Class|WBPSubtitle|' + fn, target=b.v('HUD'), **args)


def build_functions(wbp):
    G_ = lambda nm: BT.get_graph(wbp, nm)
    # ---- StartClip(Index): pause the clip that plays now, start Index from 0, wait for its first fresh frame
    g = G_('StartClip'); en = entry(g); idx = pin(en, 'Index', True)
    b = GB(g).at(en, 'then')
    sq = b.seq(2)
    b0 = b.fork(sq, 'then_0', 0)
    old = b0.aget('Players', b0.v('ActiveClip'))
    br = b0.branch(b0.and_(b0.ne(b0.v('ActiveClip'), idx), b0.playing(old)))
    b0.at(br, 'then'); b0.call(TID['mp_pause'], target=old)
    b1 = b.fork(sq, 'then_1', 600)
    new = b1.aget('Players', idx)
    b1.call(TID['mp_rewind'], target=new)
    b1.call(TID['mp_play'], target=new)
    b1.call('Class|BPGameManager|WakeSoundRestart', target=b1.v('GM'), Index=idx)     # HANDOFF 49-7 (voiced clips)
    b1.setvar('ActiveClip', idx); b1.setvar('PendingClip', idx); b1.setvar('SeenLow', False)
    # ---- UpdateTime(Dt): the playing clip's time, the opening black fade (0.5 s)
    g = G_('UpdateTime'); en = entry(g); dt = pin(en, 'Dt', True)
    b = GB(g).at(en, 'then')
    sq = b.seq(2)
    b0 = b.fork(sq, 'then_0', 0)
    b0.setvar('ClipTime', b0.secs(b0.aget('Players', b0.v('ActiveClip'))))
    b1 = b.fork(sq, 'then_1', 600)
    br = b1.branch(b1.ge(b1.v('FadeT'), 0.0)); b1.at(br, 'then')
    b1.setvar('FadeT', b1.add(b1.v('FadeT'), dt))
    b1.opacity(b1.v('FadeIn'), b1.add(b1.mul(b1.clampf(b1.div(b1.v('FadeT'), 0.5), 0.0, 1.0), -1.0), 1.0))
    br = b1.branch(b1.ge(b1.v('FadeT'), 0.5)); b1.at(br, 'then')
    b1.setvar('FadeT', -1.0); b1.vis(b1.v('FadeIn'), COL)
    # ---- UpdateShown: the new clip's picture appears once its player has played 0.07 s from 0 (no stale frame)
    g = G_('UpdateShown'); en = entry(g)
    b = GB(g).at(en, 'then')
    br = b.branch(b.ge(b.v('PendingClip'), 0)); b.at(br, 'then')
    sq = b.seq(2)
    b0 = b.fork(sq, 'then_0', 0)
    br = b0.branch(b0.lt(b0.secs(b0.aget('Players', b0.v('PendingClip'))), 0.06)); b0.at(br, 'then')
    b0.setvar('SeenLow', True)
    b1 = b.fork(sq, 'then_1', 600)
    br = b1.branch(b1.and_(b1.v('SeenLow'), b1.ge(b1.secs(b1.aget('Players', b1.v('PendingClip'))), 0.07))); b1.at(br, 'then')
    sq2 = b1.seq(3)
    c0 = b1.fork(sq2, 'then_0', 0)
    c0.vis(c0.aget('Videos', c0.v('PendingClip')), HTI)
    c1 = b1.fork(sq2, 'then_1', 500)
    br = c1.branch(c1.and_(c1.ge(c1.v('ShownClip'), 0), c1.ne(c1.v('ShownClip'), c1.v('PendingClip')))); c1.at(br, 'then')
    c1.vis(c1.aget('Videos', c1.v('ShownClip')), HID)
    c2 = b1.fork(sq2, 'then_2', 1000)
    c2.setvar('ShownClip', c2.v('PendingClip'))
    c2.setvar('PendingClip', -1)
    br = c2.branch(c2.ge(c2.v('BlendT'), 0.0)); c2.at(br, 'then')
    c2.setvar('BlendT', -1.0); c2.setvar('BlendAlpha', 0.0)
    for nm in ('BlendA', 'BlendB'):
        c2.vis(c2.v(nm), HID); c2.opacity(c2.v(nm), 0.0)
    # ---- UpdateLines(Dt): TalkT (from the group's first shown frame) -> the lines + their voices; the wait / the end gates
    g = G_('UpdateLines'); en = entry(g); dt = pin(en, 'Dt', True)
    b = GB(g).at(en, 'then')
    sq = b.seq(5)
    b0 = b.fork(sq, 'then_0', 0)
    br = b0.branch(b0.and_(b0.not_(b0.v('TalkOn')), b0.eq(b0.v('ShownClip'), b0.v('TalkClip')))); b0.at(br, 'then')
    b0.setvar('TalkOn', True); b0.setvar('TalkT', b0.v('ClipTime'))
    b1 = b.fork(sq, 'then_1', 600)
    br = b1.branch(b1.v('TalkOn')); b1.at(br, 'then')
    b1.setvar('TalkT', b1.add(b1.v('TalkT'), dt))
    b2 = b.fork(sq, 'then_2', 1200)
    br = b2.branch(b2.lt(b2.v('LineIdx'), len(LINES))); b2.at(br, 'then')
    cond = b2.and_(b2.v('TalkOn'), b2.eq(b2.aget('LineClip', b2.v('LineIdx')), b2.v('TalkGroup')),
                   b2.ge(b2.v('TalkT'), b2.aget('LineAt', b2.v('LineIdx'))))
    br = b2.branch(cond); b2.at(br, 'then')
    b2.setvar('LineNow', b2.v('LineIdx'))
    brg = b2.branch(b2.eq(b2.v('LineNow'), 0))                       # LINES[0] = the guide line
    bg = b2.fork(brg, 'then', 0)
    hud_call(bg, 'ShowLineAs', Speaker=GUIDE_NAME, SpeakerColor=GUIDE_COLOR,
             Line=bg.aget('LineText', bg.v('LineNow')), Duration=bg.aget('LineDur', bg.v('LineNow')))
    b2 = b2.fork(brg, 'else', 450)
    hud_call(b2, 'ShowLine', Line=b2.aget('LineText', b2.v('LineNow')), Duration=b2.aget('LineDur', b2.v('LineNow')))
    sn = b2.setvar('LineIdx', b2.add(b2.v('LineNow'), 1))
    if not bg._out().try_create_connection(exec_pin(sn)):
        raise RuntimeError('join failed (guide line -> LineIdx)')
    iv, ok_pin, _ = valid_branch(g, b2.cur[0], b2.cur[1], b2.aget('LineVoice', b2.v('LineNow')), b2.x + 300, b2.y)
    b2.x += 600
    b2.at(iv, ok_pin)
    b2.call('Class|BPGameManager|VoiceBunny', target=b2.v('GM'), Voice=b2.aget('LineVoice', b2.v('LineNow')))
    b3 = b.fork(sq, 'then_3', 1900)
    br = b3.branch(b3.and_(b3.eq(b3.v('Phase'), 3), b3.v('Clip02Done'), b3.v('TalkOn'), b3.eq(b3.v('TalkGroup'), 1),
                           b3.ge(b3.v('TalkT'), ASK_END))); b3.at(br, 'then')
    b3.call(selfcall_tid(g, 'StartWait'))
    b4 = b.fork(sq, 'then_4', 2500)
    br = b4.branch(b4.and_(b4.eq(b4.v('Phase'), 5), b4.v('Clip06Done'), b4.v('TalkOn'), b4.eq(b4.v('TalkGroup'), 2),
                           b4.ge(b4.v('TalkT'), RISE_END))); b4.at(br, 'then')
    b4.call(selfcall_tid(g, 'StartEnd'))
    # ---- UpdateCard: with "등에 태엽 있지?" (ask talk CARD_AT) -> 준비운동 / 골반 돌리기 0/5
    g = G_('UpdateCard'); en = entry(g)
    b = GB(g).at(en, 'then')
    cond = b.and_(b.eq(b.v('Phase'), 3), b.not_(b.v('CardSwitched')), b.v('TalkOn'), b.eq(b.v('TalkGroup'), 1),
                  b.ge(b.v('TalkT'), CARD_AT))
    br = b.branch(cond); b.at(br, 'then')
    b.setvar('CardSwitched', True)
    hud_call(b, 'ShowActionCard', Title='준비운동', ActionName='골반 돌리기')
    hud_call(b, 'SetHoldBar', Percent=0.0)
    hud_call(b, 'SetCardCount', Count='0/5')
    # ---- UpdateTurn(Dt): start a stored turn (2nd / 3rd / 4th = a voice, only when no bunny voice plays), finish it at 0.8 s
    #      (voice turn 0.9 s); the voice runs VoiceLen s and the next turn waits for it
    g = G_('UpdateTurn'); en = entry(g); dt = pin(en, 'Dt', True)
    b = GB(g).at(en, 'then')
    sq = b.seq(3)
    b0 = b.fork(sq, 'then_0', 0)
    cond = b0.and_(b0.eq(b0.v('Phase'), 4), b0.lt(b0.v('TurnTime'), 0.0), b0.lt(b0.v('VoiceTime'), 0.0),
                   b0.gt(b0.v('Accepted'), b0.v('Finished')))
    br = b0.branch(cond); b0.at(br, 'then')
    q = b0.call('Class|BPGameManager|BunnyQuiet', target=b0.v('GM'))
    says = b0.and_(b0.ge(b0.v('Finished'), 1), b0.le(b0.v('Finished'), len(TURN_VO)))
    br = b0.branch(b0.or_(b0.not_(says), opin(q, 'Quiet'))); b0.at(br, 'then')
    b0.setvar('TurnTime', 0.0)
    b0.setvar('VoiceTurn', b0.and_(b0.ge(b0.v('Finished'), 1), b0.le(b0.v('Finished'), len(TURN_VO))))
    brv = b0.branch(b0.v('VoiceTurn'))
    bv = b0.fork(brv, 'then', 0)
    bv.setvar('VoiceIdx', bv.sub(bv.v('Finished'), 1))
    bv.setvar('VoiceLen', bv.aget('TurnVoiceLen', bv.v('VoiceIdx')))
    bv.setvar('VoiceTime', 0.0); bv.setvar('CueShown', False)
    bv.call('Class|BPGameManager|VoiceBunny', target=bv.v('GM'), Voice=bv.aget('TurnVoice', bv.v('VoiceIdx')))
    bt = b0.fork(brv, 'else', 450)
    bt.call(TID['snd2d'], Sound=Obj(SND_TICK))
    jb = bv.branch(bv.v('GuideOn'))
    if not bt._out().try_create_connection(exec_pin(jb)):
        raise RuntimeError('join failed (tick -> guide)')
    bv.at(jb, 'then')
    hud_call(bv, 'HideLine'); bv.setvar('GuideOn', False)
    b1 = b.fork(sq, 'then_1', 1300)
    br = b1.branch(b1.ge(b1.v('TurnTime'), 0.0)); b1.at(br, 'then')
    b1.setvar('TurnTime', b1.add(b1.v('TurnTime'), dt))
    br = b1.branch(b1.ge(b1.v('TurnTime'), b1.selectf(0.9, 0.8, b1.v('VoiceTurn')))); b1.at(br, 'then')
    b1.setvar('TurnTime', -1.0)
    b1.setvar('Finished', b1.add(b1.v('Finished'), 1))
    b1.call(selfcall_tid(g, 'TurnDone'))
    b2 = b.fork(sq, 'then_2', 2000)
    br = b2.branch(b2.ge(b2.v('VoiceTime'), 0.0)); b2.at(br, 'then')
    b2.setvar('VoiceTime', b2.add(b2.v('VoiceTime'), dt))
    sq2 = b2.seq(2)
    d0 = b2.fork(sq2, 'then_0', 0)
    br = d0.branch(d0.and_(d0.not_(d0.v('CueShown')), d0.ge(d0.v('VoiceTime'), CUE_AT))); d0.at(br, 'then')
    d0.setvar('CueShown', True)
    hud_call(d0, 'ShowLine', Line=d0.aget('TurnCue', d0.v('VoiceIdx')), Duration=d0.aget('TurnCueDur', d0.v('VoiceIdx')))
    d1 = b2.fork(sq2, 'then_1', 500)
    br = d1.branch(d1.ge(d1.v('VoiceTime'), d1.v('VoiceLen'))); d1.at(br, 'then')
    d1.setvar('VoiceTime', -1.0)
    # ---- TurnDone: gauge cells + card bar / count, the 5th -> 태엽 충전 완료 5/5
    g = G_('TurnDone'); en = entry(g)
    b = GB(g).at(en, 'then')
    gauge = b.ext('WindGauge', b.v('HUD'), 'WBPSubtitle')
    b.call(tid_or(g, 'Class|WBPWindGauge|UpdateCells', 'UpdateCells', 'WBPWindGauge'), target=gauge, Current=b.v('Finished'))
    br = b.branch(b.ge(b.v('Finished'), 5))
    bd = b.fork(br, 'then', 0)
    hud_call(bd, 'ShowActionCard', Title='준비운동', ActionName='태엽 충전 완료')
    hud_call(bd, 'SetHoldBar', Percent=1.0)
    hud_call(bd, 'SetCardCount', Count='5/5')
    bn = b.fork(br, 'else', 500)
    hud_call(bn, 'SetHoldBar', Percent=bn.div(bn.tofloat(bn.v('Finished')), 5.0))
    hud_call(bn, 'SetCardCount', Count=bn.fmt('{0}/5', bn.v('Finished')))
    # ---- UpdateBlend(Dt): the lying neutral (01's last frame) over two regions, 0.33 s smoothstep, never from 03 frames 55..69
    g = G_('UpdateBlend'); en = entry(g); dt = pin(en, 'Dt', True)
    b = GB(g).at(en, 'then')
    sq = b.seq(2)
    b0 = b.fork(sq, 'then_0', 0)
    ph = b0.v('Phase')
    near5 = b0.or_(b0.and_(b0.eq(b0.v('Finished'), 4), b0.ge(b0.v('TurnTime'), 0.44)), b0.eq(b0.v('Finished'), 5))
    voice_ok = b0.or_(b0.lt(b0.v('VoiceTime'), 0.0), b0.gt(b0.v('VoiceTime'), 1.08))
    want = b0.or_(b0.eq(ph, 2), b0.and_(b0.eq(b0.v('Phase'), 4), near5, voice_ok))
    ct = b0.v('ClipTime')
    t03 = b0.sub(ct, b0.mul(b0.tofloat(b0.floor(b0.div(ct, 3.2))), 3.2))
    fr = b0.floor(b0.mul(t03, 30.0))
    inwin = b0.and_(b0.ge(fr, 55), b0.le(fr, 69))
    br = b0.branch(b0.and_(b0.lt(b0.v('BlendT'), 0.0), b0.lt(b0.v('PendingClip'), 0), want, b0.not_(inwin))); b0.at(br, 'then')
    b0.setvar('BlendT', 0.0)
    b0.vis(b0.v('BlendA'), HTI); b0.vis(b0.v('BlendB'), HTI)
    b1 = b.fork(sq, 'then_1', 900)
    br = b1.branch(b1.and_(b1.ge(b1.v('BlendT'), 0.0), b1.lt(b1.v('PendingClip'), 0))); b1.at(br, 'then')
    b1.setvar('BlendT', b1.add(b1.v('BlendT'), dt))
    a = b1.clampf(b1.div(b1.v('BlendT'), 0.33), 0.0, 1.0)
    b1.setvar('BlendAlpha', b1.mul(b1.mul(a, a), b1.add(b1.mul(a, -2.0), 3.0)))
    b1.opacity(b1.v('BlendA'), b1.v('BlendAlpha')); b1.opacity(b1.v('BlendB'), b1.v('BlendAlpha'))
    br = b1.branch(b1.ge(b1.v('BlendT'), 0.33)); b1.at(br, 'then')
    br2 = b1.branch(b1.eq(b1.v('Phase'), 2))
    ba = b1.fork(br2, 'then', 0); ba.call(selfcall_tid(g, 'StartAsk'))
    bb = b1.fork(br2, 'else', 450)
    br3 = bb.branch(bb.and_(bb.eq(bb.v('Phase'), 4), bb.eq(bb.v('Finished'), 5), bb.lt(bb.v('VoiceTime'), 0.0))); bb.at(br3, 'then')
    bb.call(selfcall_tid(g, 'StartRise'))
    # ---- UpdateOverlays: key sheet frame while turning (+ arcs), mouth sheet in the voice's first 1.4 s (not past its end)
    g = G_('UpdateOverlays'); en = entry(g)
    b = GB(g).at(en, 'then')
    sq = b.seq(2)
    b0 = b.fork(sq, 'then_0', 0)
    br = b0.branch(b0.ge(b0.v('TurnTime'), 0.0))
    k1 = b0.fork(br, 'then', 0)
    k1.vis(k1.v('KeyClip'), HTI); k1.vis(k1.v('KeyArc'), HTI)
    f = k1.clampi(k1.floor(k1.mul(k1.sub(k1.v('TurnTime'), k1.selectf(0.10, 0.0, k1.v('VoiceTurn'))), 30.0)), 0, 23)
    row = k1.div(f, 6)
    col = k1.sub(f, k1.mul(row, 6))
    k1.slotpos(k1.v('KeySheet'), k1.v2(k1.mul(k1.tofloat(col), -160.0), k1.mul(k1.tofloat(row), -144.0)))
    k1.opacity(k1.v('KeyArc'), k1.add(k1.mul(k1.sin(k1.mul(k1.v('TurnTime'), 18.85)), 0.45), 0.55))
    k2 = b0.fork(br, 'else', 600)
    k2.vis(k2.v('KeyClip'), HID); k2.vis(k2.v('KeyArc'), HID)
    b1 = b.fork(sq, 'then_1', 1300)
    br = b1.branch(b1.and_(b1.ge(b1.v('VoiceTime'), 0.0), b1.lt(b1.v('VoiceTime'), 1.4), b1.lt(b1.v('VoiceTime'), b1.v('VoiceLen'))))
    m1 = b1.fork(br, 'then', 0)
    m1.vis(m1.v('MouthClip'), HTI)
    f = m1.floor(m1.mul(m1.v('VoiceTime'), 30.0))
    row = m1.div(f, 12)
    col = m1.sub(f, m1.mul(row, 12))
    m1.slotpos(m1.v('MouthSheet'), m1.v2(m1.mul(m1.tofloat(col), -76.0), m1.mul(m1.tofloat(row), -54.0)))
    m2 = b1.fork(br, 'else', 600)
    m2.vis(m2.v('MouthClip'), HID)
    # ---- phase starts
    g = G_('StartAsk'); b = GB(g).at(entry(g), 'then')
    b.setvar('Phase', 3); b.call(selfcall_tid(g, 'StartClip'), Index=1); b.setvar('CardSwitched', False)
    b.setvar('TalkGroup', 1); b.setvar('TalkClip', 1); b.setvar('TalkOn', False); b.setvar('TalkT', 0.0); b.setvar('Clip02Done', False)
    g = G_('StartDetect'); b = GB(g).at(entry(g), 'then')
    b.setvar('Phase', 1); b.call(selfcall_tid(g, 'StartClip'), Index=2)
    # StartWait: the 03 idle is already on when 02 ended first (it always does now), the guide line + EN_04 with no turn yet
    g = G_('StartWait'); b = GB(g).at(entry(g), 'then')
    b.setvar('Phase', 4)
    br0 = b.branch(b.ne(b.v('ActiveClip'), 2))
    bt = b.fork(br0, 'then', 0)
    bt.call(selfcall_tid(g, 'StartClip'), Index=2)
    be = b.fork(br0, 'else', 450)
    jb = bt.branch(bt.eq(bt.v('Accepted'), 0))
    if not be._out().try_create_connection(exec_pin(jb)):
        raise RuntimeError('join failed (StartWait)')
    bt.at(jb, 'then')
    hud_call(bt, 'ShowLine', Line=GUIDE[0], Duration=GUIDE[1])
    bt.call('Class|BPGameManager|VoiceBunny', target=bt.v('GM'), Voice=Obj(VO_GUIDE))
    bt.setvar('GuideOn', True)
    g = G_('StartRise'); b = GB(g).at(entry(g), 'then')
    b.setvar('Phase', 5); b.call(selfcall_tid(g, 'StartClip'), Index=3)
    for nm in ('KeyClip', 'KeyArc', 'MouthClip'):
        b.vis(b.v(nm), HID)
    b.setvar('TalkGroup', 2); b.setvar('TalkClip', 3); b.setvar('TalkOn', False); b.setvar('TalkT', 0.0); b.setvar('Clip06Done', False)
    # StartEnd: the 07 idle (already on when 06 ended first) + the button
    g = G_('StartEnd'); b = GB(g).at(entry(g), 'then')
    b.setvar('Phase', 6)
    br0 = b.branch(b.ne(b.v('ActiveClip'), 4))
    bt = b.fork(br0, 'then', 0)
    bt.call(selfcall_tid(g, 'StartClip'), Index=4)
    be = b.fork(br0, 'else', 450)
    n = bt.call('Class|WBPWakeGo|ShowButton', target=bt.v('GoWidget'))
    if not be._out().try_create_connection(exec_pin(n)):
        raise RuntimeError('join failed (StartEnd)')


def make_array(b, var, items, kind):
    # Set <var> = Make Array(items): kind 'obj' (asset paths), 'pin' (pins) or 'lit' (literals)
    x, y = b._exy()
    st = vset(b.g, var, x + 300, y)
    ma = node(b.g, TID['mkarr'], x, y + 200)
    for _ in range(len(items) - 1):
        BT.add_node_pin(ma)
    link(opin(ma, 'Array'), None, st, var)
    for k, it in enumerate(items):
        if kind == 'obj':
            if it:
                set_obj_pin(ma, '[%d]' % k, it)
        elif kind == 'pin':
            link(it, None, ma, '[%d]' % k)
        else:
            setv(ma, '[%d]' % k, lit(it))
    b.go(st)
    b.x += 300
    return st


def build_events(wbp):
    g = BT.get_graph(wbp, 'EventGraph')
    evs = events_of(g)
    for nm in EVENTS:
        if nm not in evs:
            BT.add_event(wbp, nm, IP(0, 4000))
    evs = events_of(g)
    gone = sum(clear_event_body(e) for e in evs.values())
    # the widget's own events (Construct / PreConstruct / Tick / Destruct; a new widget has disabled 'ghost' ones): delete, make anew
    for n in list(BT.find_nodes(g, '')):
        if isinstance(n, unreal.K2Node_Event) and not isinstance(n, unreal.K2Node_CustomEvent):
            gone += clear_event_body(n)
            BT.delete_node(n); gone += 1
    for _ in range(5):                          # nodes a stopped run left without links (11/24-style leftovers)
        k = drop_orphans(g); gone += k
        if not k:
            break
    tick = node(g, TID['ev_tick'], 0, -3000)
    destruct = node(g, TID['ev_destruct'], 0, -6000)
    L('event bodies cleared', gone)
    rows = {nm: 3000 * k for k, nm in enumerate(EVENTS)}
    for nm, ev in evs.items():
        ev.set_node_pos(IP(0, rows.get(nm, 30000)))
    tick.set_node_pos(IP(0, -3000)); destruct.set_node_pos(IP(0, -6000))
    # ---- StartScene
    b = GB(g, 0, rows['StartScene']).at(evs['StartScene'], 'then')
    b.setvar('Started', False)
    pl = b.call(TID['actorof']); set_cls(pl, 'ActorClass', PL_CLS)          # Get Actor Of Class has exec pins in 5.8
    b.setvar('HUD', b.ext('SubtitleWidget', opin(pl, 'ReturnValue'), 'BPPlayer'))
    gm = b.call(TID['actorof']); set_cls(gm, 'ActorClass', GM_CLS)
    b.setvar('GM', opin(gm, 'ReturnValue'))
    make_array(b, 'Players', ['%s/MP_Wake%02d.MP_Wake%02d' % (WAKE, n, n) for n in CLIPS], 'obj')
    make_array(b, 'Videos', [b.v('V%02d' % n) for n in CLIPS], 'pin')
    make_array(b, 'LineClip', [c for c, _, _, _, _ in LINES], 'lit')
    make_array(b, 'LineAt', [float(t) for _, t, _, _, _ in LINES], 'lit')
    make_array(b, 'LineText', [s_ for _, _, s_, _, _ in LINES], 'lit')
    make_array(b, 'LineDur', [float(d) for _, _, _, d, _ in LINES], 'lit')
    make_array(b, 'LineVoice', [vo(v) if v else '' for _, _, _, _, v in LINES], 'obj')
    make_array(b, 'TurnVoice', [vo(v) for v, _ in TURN_VO], 'obj')
    make_array(b, 'TurnCue', [c for _, c in TURN_VO], 'lit')
    make_array(b, 'TurnCueDur', [round(VLEN[v] + 0.5, 2) for v, _ in TURN_VO], 'lit')
    make_array(b, 'TurnVoiceLen', [VLEN[v] for v, _ in TURN_VO], 'lit')
    for k, n in enumerate(CLIPS):
        b.call(TID['mp_open'], target=b.aget('Players', k), MediaSource=Obj('%s/MS_Wake%02d.MS_Wake%02d' % (WAKE, n, n)))
    for k, nm in ((0, 'Clip01End'), (1, 'Clip02End'), (3, 'Clip06End')):
        n = b.call(TID['bind_end'], target=b.aget('Players', k))
        link(evs[nm], 'OutputDelegate', n, apin(n, ['Delegate', 'Event']).get_pin_name())
    cw = b.call(TID['create'])
    set_cls(cw, 'Class', WGO_CLS)
    link(opin(b.mk(TID['owner']), 'ReturnValue'), None, cw, 'OwningPlayer')
    b.setvar('GoWidget', opin(cw, 'ReturnValue'))
    b.call(TID['viewport'], target=b.v('GoWidget'), ZOrder=20)
    for nm, val in (('Phase', 0), ('Accepted', 0), ('Finished', 0), ('FullBodyOK', False), ('ActiveClip', 0), ('ShownClip', -1),
                    ('PendingClip', 0), ('SeenLow', True), ('TurnTime', -1.0), ('VoiceTime', -1.0), ('VoiceTurn', False),
                    ('BlendT', -1.0), ('BlendAlpha', 0.0), ('LineIdx', 0), ('CardSwitched', False), ('GuideOn', False),
                    ('CueShown', False), ('FadeT', 0.0), ('TalkGroup', 0), ('TalkClip', 0), ('TalkOn', False), ('TalkT', 0.0),
                    ('Clip02Done', False), ('Clip06Done', False), ('VoiceLen', 0.0), ('VoiceIdx', 0), ('LineNow', 0)):
        b.setvar(nm, val)
    b.vis(b.v('FadeIn'), HTI); b.opacity(b.v('FadeIn'), 1.0)
    hud_call(b, 'ShowActionCard', Title='카메라 설정', ActionName='전신 인식')
    b.vis(b.ext('TimeBarBox', b.v('HUD'), 'WBPSubtitle'), COL)
    b.call(tid_or(g, 'Class|WBPWindGauge|UpdateCells', 'UpdateCells', 'WBPWindGauge'),
           target=b.ext('WindGauge', b.v('HUD'), 'WBPSubtitle'), Current=0)
    b.setvar('Started', True)
    # ---- RegisterFullBody: in look / detect only (look: remembered, detect: blend -> 02)
    b = GB(g, 0, rows['RegisterFullBody']).at(evs['RegisterFullBody'], 'then')
    br = b.branch(b.or_(b.eq(b.v('Phase'), 0), b.eq(b.v('Phase'), 1))); b.at(br, 'then')
    b.setvar('FullBodyOK', True)
    br = b.branch(b.eq(b.v('Phase'), 1)); b.at(br, 'then')
    b.setvar('Phase', 2)
    # ---- RegisterHipTurn: in ask / wait, at most 5
    b = GB(g, 0, rows['RegisterHipTurn']).at(evs['RegisterHipTurn'], 'then')
    br = b.branch(b.and_(b.or_(b.eq(b.v('Phase'), 3), b.eq(b.v('Phase'), 4)), b.lt(b.v('Accepted'), 5))); b.at(br, 'then')
    b.setvar('Accepted', b.add(b.v('Accepted'), 1))
    # ---- PressEnter (Enter / remote OK) and GoTogether (button)
    b = GB(g, 0, rows['PressEnter']).at(evs['PressEnter'], 'then')
    br = b.branch(b.eq(b.v('Phase'), 6)); b.at(br, 'then')
    b.call(selfcall_tid(g, 'GoTogether'))
    b = GB(g, 0, rows['GoTogether']).at(evs['GoTogether'], 'then')
    br = b.branch(b.eq(b.v('Phase'), 6)); b.at(br, 'then')
    b.setvar('Phase', 7)
    b.call('Class|WBPWakeGo|HideButton', target=b.v('GoWidget'))
    hud_call(b, 'HideLine')
    b.call('Class|WBPWakeGo|FadeToBlack', target=b.v('GoWidget'), Seconds=0.4)
    b.call(TID['delay'], Duration=0.4)
    b.call('Class|BPGameManager|WakeDone', target=b.v('GM'))
    # ---- clip ends
    b = GB(g, 0, rows['Clip01End']).at(evs['Clip01End'], 'then')
    br = b.branch(b.eq(b.v('Phase'), 0)); b.at(br, 'then')
    br2 = b.branch(b.v('FullBodyOK'))
    b.fork(br2, 'then', 0).call(selfcall_tid(g, 'StartAsk'))
    b.fork(br2, 'else', 400).call(selfcall_tid(g, 'StartDetect'))
    b = GB(g, 0, rows['Clip02End']).at(evs['Clip02End'], 'then')
    br = b.branch(b.eq(b.v('Phase'), 3)); b.at(br, 'then')
    b.setvar('Clip02Done', True)
    b.call(selfcall_tid(g, 'StartClip'), Index=2)                  # the 03 idle while the bunny still talks
    b = GB(g, 0, rows['Clip06End']).at(evs['Clip06End'], 'then')
    br = b.branch(b.eq(b.v('Phase'), 5)); b.at(br, 'then')
    b.setvar('Clip06Done', True)
    b.call(selfcall_tid(g, 'StartClip'), Index=4)                  # the 07 idle while the bunny still talks
    # ---- SkipScene (build_skip.py 'wake', Ctrl+Space): the same way as the button
    if 'SkipScene' in evs:
        b = GB(g, 0, 30000).at(evs['SkipScene'], 'then')
        br = b.branch(b.lt(b.v('Phase'), 7)); b.at(br, 'then')
        b.setvar('Phase', 6)
        b.call(selfcall_tid(g, 'GoTogether'))
    # ---- Tick
    dt = pin(tick, 'InDeltaTime', True)
    b = GB(g, 0, -3000).at(tick, 'then')
    br = b.branch(b.v('Started')); b.at(br, 'then')
    sq = b.seq(7)
    for k, (fn, with_dt) in enumerate((('UpdateTime', True), ('UpdateShown', False), ('UpdateLines', True), ('UpdateCard', False),
                                       ('UpdateTurn', True), ('UpdateBlend', True), ('UpdateOverlays', False))):
        bk = b.fork(sq, 'then_%d' % k, 200 * k)
        if with_dt:
            bk.call(selfcall_tid(g, fn), Dt=dt)
        else:
            bk.call(selfcall_tid(g, fn))
    # ---- Destruct: unbind, close the players, remove the button widget
    b = GB(g, 0, -6000).at(destruct, 'then')
    br = b.branch(b.v('Started')); b.at(br, 'then')
    b.setvar('Started', False)
    for k in (0, 1, 3):
        b.call(TID['unbind_end'], target=b.aget('Players', k))
    for k in range(5):
        b.call(TID['mp_close'], target=b.aget('Players', k))
    iv, ok_pin, _ = valid_branch(g, b.cur[0], b.cur[1], b.v('GoWidget'), b.x + 300, b.y)
    b.x += 600
    b.at(iv, ok_pin)
    b.call(TID['remove'], target=b.v('GoWidget'))


def step_tidy():
    # drop unlinked nodes from the event graph, compile, save (after a run that stopped half way)
    wbp = load(WBW)
    g = BT.get_graph(wbp, 'EventGraph')
    tot = 0
    for _ in range(5):
        k = drop_orphans(g); tot += k
        if not k:
            break
    L('tidy: orphans removed', tot)
    compile_save_wbp(wbp, WBW, ['EventGraph'] + [f for f, _ in FUNCS])


def step_logic():
    gm_wakedone()
    wbp = load(WBW)
    ensure_var(wbp, 'GoWidget', 'obj', unreal.load_class(None, WGO_CLS))
    for nm in ('TalkGroup', 'TalkClip', 'LineNow', 'VoiceIdx'):                       # 12/15 voices
        ensure_var(wbp, nm, 'int')
    for nm in ('TalkT', 'VoiceLen'):
        ensure_var(wbp, nm, 'float')
    for nm in ('TalkOn', 'Clip02Done', 'Clip06Done'):
        ensure_var(wbp, nm, 'bool')
    ensure_var(wbp, 'LineVoice', 'obj', unreal.SoundBase, array=True)
    ensure_var(wbp, 'TurnVoice', 'obj', unreal.SoundBase, array=True)
    ensure_var(wbp, 'TurnCue', 'text', array=True)
    ensure_var(wbp, 'TurnCueDur', 'float', array=True)
    ensure_var(wbp, 'TurnVoiceLen', 'float', array=True)
    BT.compile_blueprint(wbp)
    for fn, params in FUNCS:
        gf = fgraph(wbp, fn, True)
        for pn, pk in params:
            fparam(gf, pn, pk)
    BT.compile_blueprint(wbp)
    build_functions(wbp)
    BT.compile_blueprint(wbp)
    build_events(wbp)
    compile_save_wbp(wbp, WBW, ['EventGraph'] + [f for f, _ in FUNCS])


try:
    for st in P['steps']:
        {'layout': step_layout, 'probe': step_probe, 'go': step_go, 'logic': step_logic, 'tidy': step_tidy, 'check': step_check}[st]()
    L('DONE')
except Exception as ex:
    RES['error'] = traceback.format_exc()
    L('ERROR', ex, traceback.format_exc().replace('\n', ' / ')[-1200:])
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'widget_build.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
