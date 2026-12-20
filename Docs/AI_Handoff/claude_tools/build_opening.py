# build_opening.py - the opening movie before the tutorial (2026-12-08, HANDOFF 41)
#   User 12/08: play the opening (Content/Movies/Opening.mp4, 20.9 s, 1920x1080, H.264 + AAC) before the tutorial start screen,
#   every time (skip with Enter / click), not when coming back with the tutorial's "다시 하기". The main stage never plays it.
# Steps (P = {'steps': [...]}) - each step can run again without making things twice:
#   'check'   read only: what is there, old / new per step, + which files name L_JellyRoom (who opens the tutorial)
#   'media'   /Game/_Jelly/Opening/ MS_Opening (FileMediaSource ./Movies/Opening.mp4) + MP_Opening (MediaPlayer, play on open,
#             no loop) + MT_Opening (MediaTexture of MP_Opening)
#   'widget'  /Game/_Jelly/Opening/WBP_Opening: Black (full screen) + VideoFit (Scale Box, Scale To Fit) > Video (MT_Opening 1920x1080)
#             + SkipHint (bottom right "Enter · 클릭으로 건너뛰기"). Nothing in it takes clicks (the click goes to the game).
#   'gm'      BP_GameManager:
#             variables OpeningOn (bool), OpeningWidget (WBP_Opening), OpeningPlayer (MediaPlayer)
#             component OpeningSound (Media Sound Component, Sound Class SC_BGM = follows the 배경음 slider, no 3D)
#             Event BeginPlay ▷ Set OpeningOn (= not IsMainStage and not HasOption(GameMode Options, "NoOpening")) ▷ Branch(OpeningOn)
#                 False ▷ Snd_Begin ▷ Snd_BgmBegin ▷ Sequence (as before) / True ▷ ApplySound ▷ Sequence (no ambience, no music yet)
#             Sequence: Branch(IsMainStage) False ▷ Branch(OpeningOn) True ▷ PlayOpening / False ▷ ShowStartScreen (as before)
#             PlayOpening ▷ Create Widget(WBP_Opening) ▷ Set OpeningWidget ▷ Add to Viewport(ZOrder 100) ▷ Set OpeningPlayer(MP_Opening)
#                 ▷ SetMediaPlayer(OpeningSound) ▷ SetVolumeMultiplier(OpeningSound, 1.4) ▷ Assign On End Reached(OpeningPlayer, OpeningEnd)
#                 ▷ Open Source(MS_Opening) ▷ Branch(opened) False ▷ OpeningEnd
#             OpeningEnd ▷ Branch(OpeningOn) ▷ Set OpeningOn false ▷ Close(OpeningPlayer) ▷ Remove from Parent(OpeningWidget)
#                 ▷ Start Camera Fade(1 -> 0, 0.8 s) ▷ Snd_Begin ▷ Snd_BgmBegin ▷ ShowStartScreen
#             Enter key: Pressed ▷ Branch(OpeningOn) True ▷ OpeningEnd / False ▷ (the old Enter chain)
#             Left Mouse Button key (does not eat the click): Pressed ▷ Branch(OpeningOn) True ▷ OpeningEnd
#   'clear'   WBP_TutorialClear Retry: Open Level (L_JellyRoom) Options = "NoOpening"
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_opening.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| OPN', result Saved/ClaudeSurvey/opening/build_opening.json. Play test: pie_opening_test.py
import unreal, json, os, traceback

ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
OUTD = ROOT + 'Saved/ClaudeSurvey/opening/'
DIR = '/Game/_Jelly/Opening'
MOVIE_FILE = ROOT + 'Content/Movies/Opening.mp4'
MS, MP, MT, WBP = DIR + '/MS_Opening', DIR + '/MP_Opening', DIR + '/MT_Opening', DIR + '/WBP_Opening'
WBP_CLS = WBP + '.WBP_Opening_C'
GM = '/Game/_Jelly/Blueprints/BP_GameManager'
CLR = '/Game/_Jelly/UI/WBP_TutorialClear'
SC_BGM = '/Game/_Jelly/Sound/SC_BGM'
FONT = '/Game/_Jelly/Home/UI/Fonts/F_NotoSansKR'
HINT = 'Enter · 클릭으로 건너뛰기'
VOLUME = 1.4          # opening mix -19.4 LUFS vs the BGM files -16 LUFS (+3.4 dB = x1.48)
ZORDER = 100
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'errors': [], 'log': []}


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| OPN ' + s)


def load(path):
    return unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None


def make(path, cls, factory):
    a = load(path)
    if a is not None:
        return a, False
    name = path.rsplit('/', 1)[1]
    a = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, DIR, cls, factory)
    if a is None:
        raise RuntimeError('could not make ' + path)
    return a, True


def title(n):
    return str(n.get_node_title()).split('\n')[0]


def low(n):
    return title(n).replace(' ', '').lower()


def ev_name(n):
    try:
        return str(n.get_editor_property('custom_function_name'))
    except Exception:
        return title(n)


def events(g):
    return {ev_name(n): n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent)}


def keys(g):
    out = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_InputKey):
            out.setdefault(str(n.get_editor_property('input_key').get_editor_property('key_name')), []).append(n)
    return out


def linked(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]


def pval(n, name):
    try:
        return str(pin(n, name).get_pin_value())
    except Exception:
        return ''


def node_errors(bp, graphs):
    errs, total = [], 0
    for gname in graphs:
        try:
            gg = BT.get_graph(bp, gname)
        except Exception:
            continue
        for n in BT.find_nodes(gg, ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append('%s: %s' % (title(n), em))
    return total, errs


def finish_bp(bp, path, graphs):
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, graphs)
    L(path.split('/')[-1], 'nodes', total, 'errors', errs)
    if errs:
        raise RuntimeError('%s has node errors - not saved' % path)
    L(path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False))


def self_call(g, name, x, y):
    # a function / custom event of this blueprint: 'CallFunction|Snd_Begin' may be listed under a name without '_'
    for f in (name, name.replace('_', '')):
        ids = [str(t) for t in BT.find_node_types(g, f, [])]
        cand = sorted([t for t in ids if t.startswith('CallFunction|') and t.split('|')[-1].replace('_', '') == name.replace('_', '')], key=len)
        if cand:
            return node(g, cand[0], x, y)
    raise RuntimeError('no call node for ' + name)


def lowest_y(g):
    ys = [node_xy(n)[1] for n in BT.find_nodes(g, '')]
    return max(ys) if ys else 0


# ---------------- media ----------------
def step_media():
    ms, new_ms = make(MS, unreal.FileMediaSource, unreal.FileMediaSourceFactoryNew())
    ms.set_file_path(MOVIE_FILE)
    mp, new_mp = make(MP, unreal.MediaPlayer, unreal.MediaPlayerFactoryNew())
    mp.set_editor_property('play_on_open', True)
    mp.set_editor_property('loop', False)
    mt, new_mt = make(MT, unreal.MediaTexture, unreal.MediaTextureFactoryNew())
    mt.set_editor_property('media_player', mp)
    for a in (ms, mp, mt):
        unreal.EditorAssetLibrary.save_loaded_asset(a, False)
    L('media', 'new' if new_ms else 'kept', ms.get_editor_property('file_path'), '| player new' if new_mp else '| player kept',
      '| texture new' if new_mt else '| texture kept')


# ---------------- widget ----------------
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v


def wbp_widgets(wbp):
    W = {}
    try:
        for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
            w = as_obj(info.get_editor_property('widget'))
            if w is not None:
                W[w.get_name()] = w
    except Exception as ex:
        L('GetWidgets failed', ex)
    return W


def anchor_data(off, amin, amax, align):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(*amin)); an.set_editor_property('maximum', unreal.Vector2D(*amax))
    ad.set_editor_property('anchors', an)
    ad.set_editor_property('alignment', unreal.Vector2D(*align))
    return ad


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


def step_widget():
    wbp = load(WBP)
    if wbp is None:
        f = unreal.WidgetBlueprintFactory(); f.set_editor_property('parent_class', unreal.UserWidget)
        wbp = unreal.AssetToolsHelpers.get_asset_tools().create_asset('WBP_Opening', DIR, unreal.WidgetBlueprint, f)
        L('widget made')
    W = wbp_widgets(wbp)

    def add(cls, nm, parent):
        if nm in W:
            return W[nm]
        info = UMG.call_method('AddWidget', (wbp, cls, nm, parent, -1))
        w = as_obj(info.get_editor_property('widget'))
        if w is None or w.get_name() != nm:
            raise RuntimeError('AddWidget %s gave %s' % (nm, w.get_name() if w else None))
        W[nm] = w
        return w
    hti = unreal.SlateVisibility.HIT_TEST_INVISIBLE
    root = add(unreal.CanvasPanel, 'Root', None)
    root.set_editor_property('visibility', hti)
    full = anchor_data((0, 0, 0, 0), (0, 0), (1, 1), (0, 0))
    black = add(unreal.Image, 'Black', root)
    b = unreal.SlateBrush()
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE)
    b.set_editor_property('tint_color', scol(0, 0, 0, 1))
    black.set_editor_property('brush', b)
    black.set_editor_property('visibility', hti)
    black.get_editor_property('slot').set_editor_property('layout_data', full)
    fit = add(unreal.ScaleBox, 'VideoFit', root)
    fit.set_editor_property('stretch', unreal.Stretch.SCALE_TO_FIT)
    fit.set_editor_property('visibility', hti)
    fit.get_editor_property('slot').set_editor_property('layout_data', full)
    vid = add(unreal.Image, 'Video', fit)
    vb = unreal.SlateBrush()
    vb.set_editor_property('resource_object', unreal.load_asset(MT))
    vb.set_editor_property('image_size', V2S(1920, 1080))
    vb.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE)
    vb.set_editor_property('tint_color', scol(1, 1, 1, 1))
    vid.set_editor_property('brush', vb)
    vid.set_editor_property('visibility', hti)
    vs = vid.get_editor_property('slot')
    for k, v in (('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_CENTER), ('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)):
        try:
            vs.set_editor_property(k, v)
        except Exception as ex:
            L('video slot', k, ex)
    hint = add(unreal.TextBlock, 'SkipHint', root)
    hint.set_editor_property('text', HINT)
    fi = unreal.SlateFontInfo()
    fi.set_editor_property('font_object', unreal.load_asset(FONT)); fi.set_editor_property('typeface_font_name', 'Bold')
    fi.set_editor_property('size', 15.0)
    hint.set_editor_property('font', fi)
    hint.set_editor_property('color_and_opacity', scol(1, 1, 1, 0.78))
    hint.set_editor_property('shadow_offset', unreal.Vector2D(1.5, 1.5))
    hint.set_editor_property('shadow_color_and_opacity', unreal.LinearColor(0, 0, 0, 0.7))
    hint.set_editor_property('visibility', hti)
    hs = hint.get_editor_property('slot')
    hs.set_editor_property('layout_data', anchor_data((-44, -36, 0, 0), (1, 1), (1, 1), (1, 1)))
    hs.set_editor_property('auto_size', True)
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
    L('widget saved', EAL.save_asset(WBP, only_if_is_dirty=False), sorted(W.keys()))


# ---------------- BP_GameManager ----------------
def comp_handles(bp):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    have = {}
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        have[str(lib.get_variable_name(lib.get_data(h)))] = h
    return sds, lib, have


def ensure_sound(bp):
    sds, lib, have = comp_handles(bp)
    h = have.get('OpeningSound')
    if h is None:
        root = have.get('DefaultSceneRoot')
        if root is None:
            raise RuntimeError('DefaultSceneRoot missing: %s' % sorted(have.keys()))
        h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.MediaSoundComponent, blueprint_context=bp))
        sds.rename_subobject(h, unreal.Text('OpeningSound'))
        L('gm added OpeningSound', fail)
    c = lib.get_object(lib.get_data(h))
    c.set_editor_property('sound_class', unreal.load_asset(SC_BGM))
    c.set_editor_property('allow_spatialization', False)
    c.set_editor_property('auto_activate', True)
    return c


def build_play(g, ev):
    x, y = node_xy(ev)
    gpc = node(g, 'Game|GetPlayerController', x + 120, y + 220)
    cw = node(g, 'UserInterface|CreateWidget', x + 320, y)
    set_cls(cw, 'Class', WBP_CLS)
    link(ev, 'then', cw, 'execute'); link(gpc, 'ReturnValue', cw, 'OwningPlayer')
    sw = SET(g, cw, 'then', 'OpeningWidget', x + 700, y, val=opin(cw, 'ReturnValue'))
    av = node(g, 'UserInterface|Viewport|AddtoViewport', x + 1000, y)
    link(sw, 'then', av, 'execute'); link(cw, 'ReturnValue', av, 'self'); setv(av, 'ZOrder', str(ZORDER))
    unreal.load_object(None, MP + '.MP_Opening')
    sp = SET(g, av, 'then', 'OpeningPlayer', x + 1300, y, lit=MP + '.MP_Opening')
    if 'MP_Opening' not in pval(sp, 'OpeningPlayer'):
        raise RuntimeError('Set OpeningPlayer did not take MP_Opening: %s' % pval(sp, 'OpeningPlayer'))
    snd = G(g, 'OpeningSound', x + 1500, y + 260)
    smp = node(g, 'Media|MediaSoundComponent|SetMediaPlayer', x + 1700, y)
    link(sp, 'then', smp, 'execute'); link(snd, None, smp, 'self')
    link(G(g, 'OpeningPlayer', x + 1500, y + 380), None, apin(smp, ['NewMediaPlayer', 'MediaPlayer']), None)
    vol = node_try(g, 'SetVolumeMultiplier', x + 2000, y, snd, lambda n: link(snd, None, n, 'self'))
    link(smp, 'then', vol, 'execute'); setv(vol, 'VolumeMultiplier', '%.2f' % VOLUME)
    gp = G(g, 'OpeningPlayer', x + 2200, y + 260)
    asg = node(g, 'Media|MediaPlayer|AssignOnEndReached', x + 2300, y)
    link(vol, 'then', asg, 'execute'); link(gp, None, asg, 'self')
    end_ev = events(g)['OpeningEnd']
    link(end_ev, 'OutputDelegate', asg, 'Delegate')
    unreal.load_object(None, MS + '.MS_Opening')
    osn = node(g, 'Media|MediaPlayer|OpenSource', x + 2650, y)
    link(asg, 'then', osn, 'execute'); link(gp, None, osn, 'self')
    setv(osn, 'MediaSource', MS + '.MS_Opening')
    if 'MS_Opening' not in pval(osn, 'MediaSource'):
        raise RuntimeError('Open Source did not take MS_Opening: %s' % pval(osn, 'MediaSource'))
    br = branch(g, osn, 'then', opin(osn, 'ReturnValue'), x + 2950, y)
    ce = self_call(g, 'OpeningEnd', x + 3250, y + 160)
    link(br, 'else', ce, 'execute')
    L('gm PlayOpening built')


def build_end(g, ev):
    x, y = node_xy(ev)
    br = branch(g, ev, 'then', G(g, 'OpeningOn', x + 120, y + 220), x + 300, y)
    s0 = SET(g, br, 'then', 'OpeningOn', x + 600, y, lit='false')
    cl = node(g, 'Media|MediaPlayer|Close', x + 900, y)
    link(s0, 'then', cl, 'execute'); link(G(g, 'OpeningPlayer', x + 760, y + 240), None, cl, 'self')
    rf = node(g, 'Widget|RemovefromParent', x + 1200, y)
    link(cl, 'then', rf, 'execute'); link(G(g, 'OpeningWidget', x + 1040, y + 240), None, rf, 'self')
    fd = fade(g, rf, 'then', 1.0, 0.0, 0.8, False, x + 1400, y)
    c1 = self_call(g, 'Snd_Begin', x + 1950, y); link(fd, 'then', c1, 'execute')
    c2 = self_call(g, 'Snd_BgmBegin', x + 2250, y); link(c1, 'then', c2, 'execute')
    c3 = self_call(g, 'ShowStartScreen', x + 2550, y); link(c2, 'then', c3, 'execute')
    L('gm OpeningEnd built')


def beginplay(g):
    ev = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_Event) and 'beginplay' in low(n)]
    if len(ev) != 1:
        raise RuntimeError('Event BeginPlay found %d times' % len(ev))
    return ev[0]


SWEEP_PURE = {'getoptionsstring', 'getgamemode', 'hasoption', 'not', 'and', 'getopeningon', 'getismainstage', 'getopeningplayer',
              'getopeningwidget', 'getopeningsound'}
SWEEP_EXEC = {'setopeningon', 'applysound', 'playopening', 'openingend'}


def sweep(g):
    # remove what a run that stopped half way left behind: my pure nodes nobody reads, my exec nodes nobody runs
    # (Branch only when its condition is Get OpeningOn or empty). Repeats until nothing more goes.
    total = 0
    for _ in range(10):
        gone = 0
        for n in list(BT.find_nodes(g, '')):
            if isinstance(n, (unreal.K2Node_Event, unreal.K2Node_CustomEvent, unreal.K2Node_InputKey)):
                continue
            t = low(n)
            outs = [p for p in pins(n, OUT)]
            if t in SWEEP_PURE and not has_exec(n) and not any(p.list_connected_pins() for p in outs):
                BT.delete_node(n); gone += 1; continue
            if has_exec(n) and (t in SWEEP_EXEC or (t == 'branch' and [low(m) for m in linked(pin(n, 'Condition'))] in ([], ['getopeningon']))):
                ins = [p for p in pins(n, IN) if is_exec(p)]
                if ins and not any(p.list_connected_pins() for p in ins):
                    BT.delete_node(n); gone += 1
        total += gone
        if not gone:
            break
    if total:
        L('gm swept %d half-made nodes' % total)


def hook_beginplay(g):
    ev = beginplay(g)
    nxt = linked(pin(ev, 'then', True))
    if nxt and low(nxt[0]) == 'setopeningon':
        L('gm BeginPlay already hooked'); return
    sweep(g)
    if not nxt:
        # a run that stopped half way may have cut Event BeginPlay > Snd_Begin: the Snd_Begin call with nothing before it
        loose = [n for n in BT.find_nodes(g, '') if low(n) == 'snd_begin' and not pin(n, 'execute').list_connected_pins()]
        if len(loose) != 1:
            raise RuntimeError('BeginPlay has no next node and %d loose Snd_Begin calls' % len(loose))
        nxt = loose
        L('gm BeginPlay link was cut by the last run - picking up the loose Snd_Begin')
    if len(nxt) != 1 or low(nxt[0]) != 'snd_begin':
        raise RuntimeError('BeginPlay starts with %s, not Snd_Begin' % [title(n) for n in nxt])
    snd_begin = nxt[0]
    bgm = linked(pin(snd_begin, 'then', True))
    seq = linked(pin(bgm[0], 'then', True)) if bgm else []
    if not bgm or low(bgm[0]) != 'snd_bgmbegin' or not seq or 'sequence' not in low(seq[0]):
        raise RuntimeError('BeginPlay chain is not Snd_Begin > Snd_BgmBegin > Sequence: %s %s' % ([title(n) for n in bgm], [title(n) for n in seq]))
    seq = seq[0]
    # the branch in the Sequence that shows the tutorial start screen
    show = None
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_IfThenElse) and [low(m) for m in linked(pin(n, 'Condition'))] == ['getismainstage']:
            el = linked(pin(n, 'else', True))
            if el and low(el[0]) == 'showstartscreen':
                show = n
    if show is None:
        raise RuntimeError('Branch(IsMainStage) > ShowStartScreen not found')
    shw = linked(pin(show, 'else', True))[0]
    x, y = node_xy(ev)
    sx, sy = node_xy(show)
    # 1) make every new node and the links between them (nothing old is touched yet)
    gmn = node(g, 'Game|GetGameMode', x - 200, y + 700)
    gos = node(g, 'Class|GameModeBase|GetOptionsString', x + 50, y + 700); link(gmn, 'ReturnValue', gos, 'self')
    ho = node(g, 'GameOptions|HasOption', x + 300, y + 700); link(pins(gos, OUT)[0], None, ho, 'Options')
    setv(ho, apin(ho, ['InKey', 'Key']).get_pin_name(), 'NoOpening')
    cond = bool_and(g, bool_not(g, opin(ho, 'ReturnValue'), x + 560, y + 700),
                    bool_not(g, G(g, 'IsMainStage', x + 360, y + 860), x + 560, y + 860), x + 760, y + 760)
    so = set_self(g, 'OpeningOn', x + 300, y + 420); link(cond, None, so, 'OpeningOn')
    br = node(g, 'Utilities|FlowControl|Branch', x + 650, y + 420); link(G(g, 'OpeningOn', x + 500, y + 640), None, br, 'Condition')
    ap = node(g, 'Class|BFLSettings|ApplySound', x + 950, y + 560)
    b2 = node(g, 'Utilities|FlowControl|Branch', sx + 260, sy + 300); link(G(g, 'OpeningOn', sx + 120, sy + 420), None, b2, 'Condition')
    po = self_call(g, 'PlayOpening', sx + 560, sy + 300)
    # 2) rewire the old chains
    for q in list(pin(ev, 'then', True).list_connected_pins()):
        pin(ev, 'then', True).break_single_pin_link(q)
    link(ev, 'then', so, 'execute'); link(so, 'then', br, 'execute')
    link(br, 'else', snd_begin, 'execute')
    link(br, 'then', ap, 'execute'); link(ap, 'then', seq, 'execute')
    pin(show, 'else', True).break_single_pin_link(pin(shw, 'execute'))
    link(show, 'else', b2, 'execute')
    link(b2, 'else', shw, 'execute')
    link(b2, 'then', po, 'execute')
    L('gm BeginPlay hooked')


def hook_enter(g):
    ks = keys(g).get('Enter', [])
    if len(ks) != 1:
        raise RuntimeError('Enter key node found %d times' % len(ks))
    k = ks[0]
    sweep(g)
    pr = pin(k, 'Pressed', True)
    nxt = list(pr.list_connected_pins())
    if len(nxt) == 1 and low(nxt[0].get_owning_node()) == 'branch' and \
            [low(m) for m in linked(pin(nxt[0].get_owning_node(), 'Condition'))] == ['getopeningon']:
        L('gm Enter already hooked'); return
    if len(nxt) != 1:
        raise RuntimeError('Enter Pressed has %d links' % len(nxt))
    old = nxt[0]
    x, y = node_xy(k)
    br = node(g, 'Utilities|FlowControl|Branch', x + 260, y - 380); link(G(g, 'OpeningOn', x + 60, y - 260), None, br, 'Condition')
    ce = self_call(g, 'OpeningEnd', x + 560, y - 420)
    link(br, 'then', ce, 'execute')
    pr.break_single_pin_link(old)
    link(k, 'Pressed', br, 'execute')
    link(br, 'else', old, None)
    L('gm Enter hooked')


def hook_mouse(g):
    if keys(g).get('LeftMouseButton'):
        L('gm mouse key already there'); return
    sweep(g)
    k0 = keys(g)['Enter'][0]
    x, y = node_xy(k0)
    k = node(g, 'Input|MouseEvents|LeftMouseButton', x, y - 900)
    k.set_editor_property('consume_input', False)
    br = branch(g, k, 'Pressed', G(g, 'OpeningOn', x + 60, y - 640), x + 260, y - 900)
    ce = self_call(g, 'OpeningEnd', x + 560, y - 900)
    link(br, 'then', ce, 'execute')
    L('gm mouse key added')


def step_gm():
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running - not touching BP_GameManager')
    if load(WBP) is None:
        raise RuntimeError('WBP_Opening missing - run widget first')
    bp = unreal.load_asset(GM)
    ensure_var(bp, 'OpeningOn', 'bool')
    ensure_var(bp, 'OpeningWidget', 'obj', unreal.load_class(None, WBP_CLS))
    ensure_var(bp, 'OpeningPlayer', 'obj', unreal.MediaPlayer)
    ensure_sound(bp)
    g = BT.get_graph(bp, 'EventGraph')
    have = events(g)
    y0 = lowest_y(g) + 900
    for k, nm in enumerate(('PlayOpening', 'OpeningEnd')):
        if nm not in have:
            BT.add_event(bp, nm, IP(0, y0 + 700 * k))
            L('gm event added', nm)
    BT.compile_blueprint(bp)
    g = BT.get_graph(bp, 'EventGraph')
    ev = events(g)
    if not linked(pin(ev['OpeningEnd'], 'then', True)):
        build_end(g, ev['OpeningEnd'])
    else:
        L('gm OpeningEnd already built')
    if not linked(pin(ev['PlayOpening'], 'then', True)):
        build_play(g, ev['PlayOpening'])
    else:
        L('gm PlayOpening already built')
    hook_beginplay(g)
    hook_enter(g)
    hook_mouse(g)
    finish_bp(bp, GM, ['EventGraph'])


# ---------------- WBP_TutorialClear ----------------
def retry_open(g):
    ev = events(g).get('Retry')
    if ev is None:
        raise RuntimeError('Retry event missing')
    out = [n for n in owned_nodes(ev) if low(n).startswith('openlevel')]
    if len(out) != 1:
        raise RuntimeError('Retry has %d Open Level nodes' % len(out))
    return out[0]


def step_clear():
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running - not touching WBP_TutorialClear')
    wbp = unreal.load_asset(CLR)
    g = BT.get_graph(wbp, 'EventGraph')
    ol = retry_open(g)
    if pval(ol, 'Options') == 'NoOpening':
        L('clear Retry already NoOpening'); return
    setv(ol, 'Options', 'NoOpening')
    finish_bp(wbp, CLR, ['EventGraph'])


# ---------------- check ----------------
def check():
    out = {}
    ms, mp, mt = load(MS), load(MP), load(MT)
    out['movie_file'] = os.path.exists(MOVIE_FILE) and os.path.getsize(MOVIE_FILE)
    out['ms'] = ms.get_editor_property('file_path') if ms else None
    out['mp'] = [mp.get_editor_property('play_on_open'), mp.get_editor_property('loop')] if mp else None
    out['mt'] = (mt.get_editor_property('media_player').get_name() if mt and mt.get_editor_property('media_player') else None)
    state = {}
    state['media'] = 'new' if (out['movie_file'] and out['ms'] and 'Movies/Opening.mp4' in out['ms'] and out['mp'] == [True, False]
                               and out['mt'] == 'MP_Opening') else 'old'
    # widget
    wbp = load(WBP)
    if wbp is None:
        out['widget'] = None; state['widget'] = 'old'
    else:
        W = wbp_widgets(wbp)
        row = {'widgets': sorted(W.keys())}
        try:
            ro = W['Video'].get_editor_property('brush').get_editor_property('resource_object')
            row['video'] = ro.get_name() if ro else None
            row['hint'] = str(W['SkipHint'].get_editor_property('text'))
            row['fit'] = str(W['VideoFit'].get_editor_property('stretch'))
        except Exception as ex:
            row['err'] = str(ex)[:160]
        out['widget'] = row
        state['widget'] = 'new' if row.get('video') == 'MT_Opening' and row.get('hint') == HINT and 'Black' in W else 'old'
    # manager
    bp = unreal.load_asset(GM); g = BT.get_graph(bp, 'EventGraph')
    gmr = {'vars': [v for v in ('OpeningOn', 'OpeningWidget', 'OpeningPlayer') if v in var_names(bp)]}
    sds, lib, have = comp_handles(bp)
    if 'OpeningSound' in have:
        c = lib.get_object(lib.get_data(have['OpeningSound']))
        sc = c.get_editor_property('sound_class')
        gmr['sound'] = [c.get_class().get_name(), sc.get_name() if sc else None, c.get_editor_property('allow_spatialization')]
    ev = events(g)
    gmr['events'] = {nm: [title(m) for m in owned_nodes(ev[nm]) if has_exec(m)][:14] for nm in ('PlayOpening', 'OpeningEnd') if nm in ev}
    bpl = beginplay(g)
    gmr['beginplay_first'] = [title(n) for n in linked(pin(bpl, 'then', True))]
    k = keys(g)
    ent = k.get('Enter', [])
    gmr['enter_first'] = [[title(m) for m in linked(pin(e, 'Pressed', True))] for e in ent]
    gmr['enter_cond'] = []
    for e in ent:
        for m in linked(pin(e, 'Pressed', True)):
            if low(m) == 'branch':
                gmr['enter_cond'] += [title(q) for q in linked(pin(m, 'Condition'))]
    gmr['mouse'] = [[e.get_editor_property('consume_input'), [title(m) for m in linked(pin(e, 'Pressed', True))]] for e in k.get('LeftMouseButton', [])]
    show_branch = []
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_IfThenElse) and [low(m) for m in linked(pin(n, 'Condition'))] == ['getismainstage']:
            show_branch.append([title(m) for m in linked(pin(n, 'else', True))])
    gmr['ismainstage_else'] = show_branch
    out['gm'] = gmr
    gm_ok = (len(gmr['vars']) == 3 and gmr.get('sound', [None, None])[1] == 'SC_BGM' and set(gmr['events']) == {'PlayOpening', 'OpeningEnd'}
             and all(gmr['events'][e][1:] for e in gmr['events']) and gmr['beginplay_first'] == ['Set OpeningOn']
             and 'Get OpeningOn' in gmr['enter_cond'] and len(gmr['mouse']) == 1)
    state['gm'] = 'new' if gm_ok else 'old'
    # tutorial clear
    try:
        ol = retry_open(BT.get_graph(unreal.load_asset(CLR), 'EventGraph'))
        out['clear_retry'] = [pval(ol, 'LevelName'), pval(ol, 'Options')]
    except Exception as ex:
        out['clear_retry'] = 'ERR %s' % ex
    state['clear'] = 'new' if isinstance(out['clear_retry'], list) and out['clear_retry'][1] == 'NoOpening' else 'old'
    # who opens the tutorial map (files that name L_JellyRoom)
    hits = []
    for base in ('Content/_Jelly', 'Content/Levels'):
        for dp, dn, fn in os.walk(ROOT + base):
            for f in fn:
                if f.endswith('.uasset'):
                    try:
                        if b'L_JellyRoom' in open(os.path.join(dp, f), 'rb').read():
                            hits.append(os.path.join(dp, f).replace('\\', '/').split('Content/')[1])
                    except Exception:
                        pass
    out['names_tutorial_map'] = sorted(hits)
    out['state'] = state
    L('check', json.dumps(out, ensure_ascii=False))
    RES['check'] = out


STEP_FN = {'media': step_media, 'widget': step_widget, 'gm': step_gm, 'clear': step_clear, 'check': check}
try:
    for st in P['steps']:
        L('step', st)
        STEP_FN[st]()
except Exception as ex:
    RES['errors'].append(str(ex))
    L('ERROR', ex, traceback.format_exc().replace('\n', ' / ')[-1200:])
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'build_opening.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
L('done', P['steps'], 'errors', len(RES['errors']))
