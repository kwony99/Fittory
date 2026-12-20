# build_title.py - the title screen before the opening movie (2026-12-09 evening, HANDOFF 49)
#   User 12/09 21:25: the modeler's title screen (picture + logo + banner + 시작하기 / 종료하기 + corner frame), "그대로 적용".
#   Packaged game (GameDefaultMap = L_JellyRoom) and L_JellyRoom Play: title -> 시작하기 -> opening movie -> tutorial start screen.
#   종료하기 = Quit Game. Not shown on the main stage, not after the tutorial's "다시 하기" (NoOpening).
# Pictures: Docs/UI_Source/Title/ (source/ = the modeler's files, title_prep.py -> textures/ + title_layout.json)
# Steps (P = {'steps': [...]}) - each can run again:
#   'tex'     textures/T_Title_*.png -> /Game/_Jelly/Title/Textures (UI: UserInterface2D, no mips, never stream)
#   'widget'  /Game/_Jelly/Title/WBP_Title from title_layout.json (1080p px, the mock's places):
#             Root (Canvas) > BGFit (Scale Box, Scale To Fill, full) > BG (T_Title_BG 1920x1080)
#                           > CornerTL/TR/BL/BR (anchored to their screen corner)
#                           > UIFit (Scale Box, Scale To Fit, full) > UIBox (Size Box 1920x1080) > UIBoard (Canvas, mock px):
#                             Logo, Banner, StartButton, ExitButton (Buttons are variables: normal = light picture,
#                             hovered = light a bit brighter, pressed = dark picture)
#   'gm'      BP_GameManager: variables TitleOn (bool), TitleWidget (WBP_Title); events
#             ShowTitle  ▷ Set TitleOn(true) ▷ Create Widget(WBP_Title, Player Controller 0) ▷ Set TitleWidget ▷ Add to Viewport(ZOrder 110)
#                        ▷ Set Input Mode Game And UI ▷ Set Show Mouse Cursor(true)
#             TitleStart ▷ Branch(TitleOn) ▷ Set TitleOn(false) ▷ Remove from Parent(TitleWidget) ▷ Set Input Mode Game Only
#                        ▷ Set Show Mouse Cursor(false) ▷ PlayOpening
#             TitleQuit  ▷ Quit Game(Player Controller 0, Quit)
#             BeginPlay's Branch(OpeningOn) True ▷ PlayOpening  ->  True ▷ ShowTitle (the old PlayOpening call node goes)
#             Enter: Pressed ▷ Branch(TitleOn) True ▷ TitleStart / False ▷ (the old Branch(OpeningOn) …)
#             Left Mouse Button: Pressed ▷ Branch(TitleOn) False ▷ (the old Branch(OpeningOn) …)  (a click beside the buttons does nothing)
#   'wgraph'  WBP_Title: On Clicked(StartButton) ▷ Get Actor Of Class(BP_GameManager) ▷ TitleStart,
#                        On Clicked(ExitButton)  ▷ Get Actor Of Class(BP_GameManager) ▷ TitleQuit
#   'moviefix' (12/09 night) PlayOpening: Open Source ▷ Branch(opened) True ▷ Stop(OpeningSound) ▷ Start(OpeningSound)
#             (the movie stood still on its first picture once it started after the title, HANDOFF 49-7)
#   'check'   read only
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_title.py',encoding='utf-8').read(), {'P': {'steps': ['tex','widget','gm','wgraph','check']}})
# Log 'CLAUDE| TTL'.
import unreal, json, os, traceback

ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
SRC = ROOT + 'Docs/UI_Source/Title/'
DIR = '/Game/_Jelly/Title'
TEXD = DIR + '/Textures'
WBP = DIR + '/WBP_Title'
WBP_CLS = WBP + '.WBP_Title_C'
GM = '/Game/_Jelly/Blueprints/BP_GameManager'
GM_CLS = GM + '.BP_GameManager_C'
ZORDER = 110                # above the opening movie (100)
HOVER_TINT = (1.12, 1.10, 1.06, 1.0)
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps'])}
AT = unreal.AssetToolsHelpers.get_asset_tools()


def L(*a):
    unreal.log('CLAUDE| TTL ' + ' '.join(str(x) for x in a))


def load(path):
    return unreal.load_asset(path) if EAL.does_asset_exist(path) else None


def title(n):
    return str(n.get_node_title()).split('\n')[0]


def low(n):
    return title(n).replace(' ', '').lower()


def linked(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]


def events(g):
    out = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_CustomEvent):
            try:
                out[str(n.get_editor_property('custom_function_name'))] = n
            except Exception:
                out[title(n)] = n
    return out


def keys(g):
    out = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_InputKey):
            out.setdefault(str(n.get_editor_property('input_key').get_editor_property('key_name')), []).append(n)
    return out


def self_call(g, name, x, y):
    for f in (name, name.replace('_', '')):
        ids = [str(t) for t in BT.find_node_types(g, f, [])]
        cand = sorted([t for t in ids if t.startswith('CallFunction|') and t.split('|')[-1].replace('_', '') == name.replace('_', '')], key=len)
        if cand:
            return node(g, cand[0], x, y)
    raise RuntimeError('no call node for ' + name)


def lowest_y(g):
    ys = [node_xy(n)[1] for n in BT.find_nodes(g, '')]
    return max(ys) if ys else 0


def node_errors(bp, graphs):
    errs, total = [], 0
    for gname in graphs:
        gg = BT.get_graph(bp, gname)
        for n in BT.find_nodes(gg, ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em and 'was pruned' not in em:      # old loose OSC nodes in the manager's EventGraph (HANDOFF 48-6)
                errs.append('%s: %s' % (title(n), em[:140]))
    return total, errs


def finish_bp(bp, path, graphs):
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, graphs)
    st = str(bp.get_editor_property('status')).split('.')[-1].split(':')[0]
    L(path.split('/')[-1], 'status', st, 'nodes', total, 'errors', errs)
    if errs or st != 'BS_UP_TO_DATE':
        raise RuntimeError('%s has errors - not saved' % path)
    L(path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False))


def layout():
    return json.load(open(SRC + 'title_layout.json', encoding='utf-8'))


# ---------------- textures ----------------
def step_tex():
    d = SRC + 'textures/'
    files = sorted(f for f in os.listdir(d) if f.startswith('T_Title_') and f.lower().endswith('.png'))
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        t.filename = d + f; t.destination_path = TEXD; t.destination_name = f[:-4]
        t.automated = True; t.save = False; t.replace_existing = True
        tasks.append(t)
    AT.import_asset_tasks(tasks)
    n = 0
    for f in files:
        path = TEXD + '/' + f[:-4]
        tex = unreal.load_asset(path)
        if tex is None:
            raise RuntimeError('missing after import ' + path)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property('never_stream', True)
        tex.set_editor_property('srgb', True)
        EAL.save_asset(path, only_if_is_dirty=False); n += 1
    RES['tex'] = n
    L('textures', n, '/', len(files))


# ---------------- widget ----------------
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v


def V2S(x, y):
    v = unreal.DeprecateSlateVector2D()
    try:
        v.set_editor_property('x', float(x)); v.set_editor_property('y', float(y))
    except Exception:
        v.import_text('(X=%f,Y=%f)' % (float(x), float(y)))
    return v


def scol(c):
    sc = unreal.SlateColor()
    sc.set_editor_property('specified_color', unreal.LinearColor(*c))
    return sc


def brush(tex_name, size, tint=(1, 1, 1, 1)):
    t = unreal.load_asset(TEXD + '/' + tex_name)
    if t is None:
        raise RuntimeError('texture missing ' + tex_name)
    b = unreal.SlateBrush()
    b.set_editor_property('resource_object', t)
    b.set_editor_property('image_size', V2S(size[0], size[1]))
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE)
    b.set_editor_property('tint_color', scol(tint))
    return b


def anchor_data(off, amin, amax, align):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(*amin)); an.set_editor_property('maximum', unreal.Vector2D(*amax))
    ad.set_editor_property('anchors', an)
    ad.set_editor_property('alignment', unreal.Vector2D(*align))
    return ad


def step_widget():
    lay = layout()['items']
    wbp = load(WBP)
    if wbp is None:
        f = unreal.WidgetBlueprintFactory(); f.set_editor_property('parent_class', unreal.UserWidget)
        wbp = AT.create_asset('WBP_Title', DIR, unreal.WidgetBlueprint, f)
        L('widget made')
    W = {}
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w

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
    root.set_editor_property('visibility', unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE)
    # background: fills the screen at any aspect, keeps its shape
    fit = add(unreal.ScaleBox, 'BGFit', root)
    fit.set_editor_property('stretch', unreal.Stretch.SCALE_TO_FILL)
    fit.set_editor_property('visibility', hti)
    fit.get_editor_property('slot').set_editor_property('layout_data', anchor_data((0, 0, 0, 0), (0, 0), (1, 1), (0, 0)))
    bg = add(unreal.Image, 'BG', fit)
    bg.set_editor_property('brush', brush(lay['BG']['tex'], lay['BG']['size']))
    bg.set_editor_property('visibility', hti)
    for k, v in (('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_CENTER), ('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)):
        bg.get_editor_property('slot').set_editor_property(k, v)
    # corners
    for k in ('TL', 'TR', 'BL', 'BR'):
        it = lay['Corner' + k]; w, h = it['size']
        ax = 0.0 if k[1] == 'L' else 1.0; ay = 0.0 if k[0] == 'T' else 1.0
        x = it['mx'] if ax == 0 else -it['mx']; y = it['my'] if ay == 0 else -it['my']
        im = add(unreal.Image, 'Corner' + k, root)
        im.set_editor_property('brush', brush(it['tex'], (w, h)))
        im.set_editor_property('visibility', hti)
        im.get_editor_property('slot').set_editor_property('layout_data', anchor_data((x, y, w, h), (ax, ay), (ax, ay), (ax, ay)))
    # logo, banner, buttons: on a 1920x1080 board that is scaled to fit the screen (same places as the mock at any size,
    # nothing cut off on a wider or shorter screen). The corners above stay on the real screen corners.
    shti = unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE
    ui_fit = add(unreal.ScaleBox, 'UIFit', root)
    ui_fit.set_editor_property('stretch', unreal.Stretch.SCALE_TO_FIT)
    ui_fit.set_editor_property('visibility', shti)
    ui_fit.get_editor_property('slot').set_editor_property('layout_data', anchor_data((0, 0, 0, 0), (0, 0), (1, 1), (0, 0)))
    ui_box = add(unreal.SizeBox, 'UIBox', ui_fit)
    ui_box.set_width_override(1920.0); ui_box.set_height_override(1080.0)
    ui_box.set_editor_property('visibility', shti)
    for k, v in (('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_CENTER), ('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)):
        ui_box.get_editor_property('slot').set_editor_property(k, v)
    board = add(unreal.CanvasPanel, 'UIBoard', ui_box)
    board.set_editor_property('visibility', shti)

    def on_board(w):
        par = w.get_parent()
        if par is None or par.get_name() != 'UIBoard':
            UMG.call_method('MoveWidget', (wbp, w, board, -1))
            L('moved', w.get_name(), 'to UIBoard')
        return w
    def place(w, it):
        ww, hh = it['size']
        w.get_editor_property('slot').set_editor_property('layout_data', anchor_data((960 + it['x'] - ww / 2, it['y'], ww, hh), (0, 0), (0, 0), (0, 0)))
    for k in ('Logo', 'Banner'):
        it = lay[k]; w, h = it['size']
        im = on_board(add(unreal.Image, k, board))
        im.set_editor_property('brush', brush(it['tex'], (w, h)))
        im.set_editor_property('visibility', hti)
        place(im, it)
    for k in ('StartButton', 'ExitButton'):
        it = lay[k]; w, h = it['size']
        b = on_board(add(unreal.Button, k, board))
        st = unreal.ButtonStyle()
        st.set_editor_property('normal', brush(it['normal'], (w, h)))
        st.set_editor_property('hovered', brush(it['normal'], (w, h), HOVER_TINT))
        st.set_editor_property('pressed', brush(it['pressed'], (w, h)))
        st.set_editor_property('disabled', brush(it['normal'], (w, h), (0.6, 0.6, 0.6, 1)))
        st.set_editor_property('normal_padding', unreal.Margin(0, 0, 0, 0)); st.set_editor_property('pressed_padding', unreal.Margin(0, 0, 0, 0))
        b.set_editor_property('widget_style', st)
        b.set_editor_property('background_color', unreal.LinearColor(1, 1, 1, 1))
        place(b, it)
        UMG.call_method('ToggleWidgetAsVariable', (wbp, b, True))
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
    RES['widgets'] = sorted(W.keys())
    L('widget saved', EAL.save_asset(WBP, only_if_is_dirty=False), sorted(W.keys()))


# ---------------- BP_GameManager ----------------
def build_show(g, ev):
    x, y = node_xy(ev)
    s1 = SET(g, ev, 'then', 'TitleOn', x + 300, y, lit='true')
    gpc = node(g, 'Game|GetPlayerController', x + 450, y + 260)
    cw = node(g, 'UserInterface|CreateWidget', x + 650, y)
    set_cls(cw, 'Class', WBP_CLS)
    link(s1, 'then', cw, 'execute'); link(gpc, 'ReturnValue', cw, 'OwningPlayer')
    sw = SET(g, cw, 'then', 'TitleWidget', x + 1000, y, val=opin(cw, 'ReturnValue'))
    av = node(g, 'UserInterface|Viewport|AddtoViewport', x + 1300, y)
    link(sw, 'then', av, 'execute'); link(cw, 'ReturnValue', av, 'self'); setv(av, 'ZOrder', str(ZORDER))
    im = node(g, 'Input|SetInputModeGameAndUI', x + 1600, y)
    link(av, 'then', im, 'execute'); link(gpc, 'ReturnValue', im, 'PlayerController')
    try:
        setv(im, 'InMouseLockMode', 'DoNotLock')
    except Exception as ex:
        L('lock mode', ex)
    mc = node(g, 'Class|PlayerController|SetShowMouseCursor', x + 1950, y)
    link(im, 'then', mc, 'execute'); link(gpc, 'ReturnValue', mc, 'self'); setv(mc, 'bShowMouseCursor', 'true')
    L('gm ShowTitle built')


def build_start(g, ev):
    x, y = node_xy(ev)
    br = branch(g, ev, 'then', G(g, 'TitleOn', x + 100, y + 220), x + 300, y)
    s0 = SET(g, br, 'then', 'TitleOn', x + 600, y, lit='false')
    rf = node(g, 'Widget|RemovefromParent', x + 900, y)
    link(s0, 'then', rf, 'execute'); link(G(g, 'TitleWidget', x + 740, y + 240), None, rf, 'self')
    gpc = node(g, 'Game|GetPlayerController', x + 1050, y + 260)
    im = node(g, find_tid(g, 'SetInputModeGameOnly', 'SetInputModeGameOnly'), x + 1200, y)
    link(rf, 'then', im, 'execute'); link(gpc, 'ReturnValue', im, 'PlayerController')
    mc = node(g, 'Class|PlayerController|SetShowMouseCursor', x + 1500, y)
    link(im, 'then', mc, 'execute'); link(gpc, 'ReturnValue', mc, 'self'); setv(mc, 'bShowMouseCursor', 'false')
    po = self_call(g, 'PlayOpening', x + 1850, y)
    link(mc, 'then', po, 'execute')
    L('gm TitleStart built')


def build_quit(g, ev):
    x, y = node_xy(ev)
    gpc = node(g, 'Game|GetPlayerController', x + 150, y + 220)
    q = node(g, find_tid(g, 'QuitGame', 'QuitGame'), x + 350, y)
    link(ev, 'then', q, 'execute'); link(gpc, 'ReturnValue', q, 'SpecificPlayer')
    L('gm TitleQuit built')


def hook_beginplay(g):
    # the Branch(OpeningOn) under Branch(IsMainStage) False: True ▷ PlayOpening  ->  True ▷ ShowTitle
    cand = []
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_IfThenElse) and [low(m) for m in linked(pin(n, 'Condition'))] == ['getopeningon']:
            th = linked(pin(n, 'then', True)); el = linked(pin(n, 'else', True))
            if el and low(el[0]) == 'showstartscreen':
                cand.append((n, th))
    if len(cand) != 1:
        raise RuntimeError('Branch(OpeningOn) > ShowStartScreen found %d times' % len(cand))
    br, th = cand[0]
    if th and low(th[0]) == 'showtitle':
        L('gm BeginPlay already hooked'); return
    if len(th) != 1 or low(th[0]) != 'playopening':
        raise RuntimeError('Branch(OpeningOn) True goes to %s' % [title(n) for n in th])
    old = th[0]
    x, y = node_xy(old)
    st = self_call(g, 'ShowTitle', x, y + 160)
    pin(br, 'then', True).break_single_pin_link(pin(old, 'execute'))
    link(br, 'then', st, 'execute')
    if not any(p.list_connected_pins() for p in pins(old, IN) if is_exec(p)):
        BT.delete_node(old)
    L('gm BeginPlay: Branch(OpeningOn) True > ShowTitle')


def hook_key(g, key, true_call):
    ks = keys(g).get(key, [])
    if len(ks) != 1:
        raise RuntimeError('%s key node found %d times' % (key, len(ks)))
    k = ks[0]
    pr = pin(k, 'Pressed', True)
    nxt = list(pr.list_connected_pins())
    if len(nxt) == 1 and low(nxt[0].get_owning_node()) == 'branch' and \
            [low(m) for m in linked(pin(nxt[0].get_owning_node(), 'Condition'))] == ['gettitleon']:
        L('gm', key, 'already hooked'); return
    if len(nxt) != 1:
        raise RuntimeError('%s Pressed has %d links' % (key, len(nxt)))
    old = nxt[0]
    x, y = node_xy(k)
    br = node(g, 'Utilities|FlowControl|Branch', x + 240, y + 320); link(G(g, 'TitleOn', x + 40, y + 440), None, br, 'Condition')
    if true_call:
        c = self_call(g, true_call, x + 540, y + 300)
        link(br, 'then', c, 'execute')
    pr.break_single_pin_link(old)
    link(k, 'Pressed', br, 'execute')
    link(br, 'else', old, None)
    L('gm', key, 'hooked: Branch(TitleOn)', 'True >', true_call)


def step_gm():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - not touching BP_GameManager')
    if load(WBP) is None:
        raise RuntimeError('WBP_Title missing - run widget first')
    bp = unreal.load_asset(GM)
    ensure_var(bp, 'TitleOn', 'bool')
    ensure_var(bp, 'TitleWidget', 'obj', unreal.load_class(None, WBP_CLS))
    g = BT.get_graph(bp, 'EventGraph')
    have = events(g)
    y0 = lowest_y(g) + 900
    for k, nm in enumerate(('ShowTitle', 'TitleStart', 'TitleQuit')):
        if nm not in have:
            BT.add_event(bp, nm, IP(0, y0 + 600 * k))
            L('gm event added', nm)
    BT.compile_blueprint(bp)
    g = BT.get_graph(bp, 'EventGraph')
    ev = events(g)
    for nm, fn in (('ShowTitle', build_show), ('TitleStart', build_start), ('TitleQuit', build_quit)):
        if not linked(pin(ev[nm], 'then', True)):
            fn(g, ev[nm])
        else:
            L('gm', nm, 'already built')
    BT.compile_blueprint(bp)
    g = BT.get_graph(bp, 'EventGraph')
    hook_beginplay(g)
    hook_key(g, 'Enter', 'TitleStart')
    hook_key(g, 'LeftMouseButton', None)
    finish_bp(bp, GM, ['EventGraph'])


# ---------------- WBP_Title graph ----------------
def step_wgraph():
    w = unreal.load_asset(WBP)
    g = BT.get_graph(w, 'EventGraph')
    for i, (btn, ev) in enumerate((('StartButton', 'TitleStart'), ('ExitButton', 'TitleQuit'))):
        e = [n for n in BT.find_nodes(g, btn) if isinstance(n, unreal.K2Node_ComponentBoundEvent)]
        if not e:
            UMG.call_method('BindToEventProperty', (w, 'OnClicked', btn, unreal.Button.static_class()))
            e = [n for n in BT.find_nodes(g, btn) if isinstance(n, unreal.K2Node_ComponentBoundEvent)]
        if not e:
            raise RuntimeError('bound event not found ' + btn)
        e = e[0]; e.set_node_pos(IP(0, 400 * i))
        if linked(pin(e, 'then', True)):
            L('wgraph', btn, 'already built'); continue
        ga = node(g, find_tid(g, 'GetActorOfClass', 'GetActorOfClass'), 300, 400 * i)
        set_cls(ga, 'ActorClass', GM_CLS)
        link(e, 'then', ga, 'execute')
        c = node(g, find_tid(g, ev, 'BPGameManager|' + ev), 650, 400 * i)
        link(ga, 'then', c, 'execute'); link(ga, 'ReturnValue', c, 'self')
        L('wgraph', btn, '>', ev)
    finish_bp(w, WBP, ['EventGraph'])



# ---------------- movie fix (12/09 night) ----------------
def step_moviefix():
    # The opening froze on its first picture after the title came in: MP_Opening said "playing" but its clock stayed at 0.0.
    # OpeningSound (Media Sound Component, auto activate) is already playing from BeginPlay; when PlayOpening sets its player
    # seconds later (after the title) the player waits for an audio sink that never starts. Restarting the component after
    # Open Source fixes it (probe_mp4.py 12/09: 0 -> 2.8 s in 3 s). Before the title PlayOpening ran in the BeginPlay frame.
    #   PlayOpening … Open Source ▷ Branch(opened) True ▷ Stop(OpeningSound) ▷ Start(OpeningSound)
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - not touching BP_GameManager')
    bp = unreal.load_asset(GM)
    g = BT.get_graph(bp, 'EventGraph')
    n = events(g)['PlayOpening']; br = None
    for _ in range(30):
        nx = [q for p in pins(n, OUT) if is_exec(p) for q in linked(p)]
        if not nx:
            break
        n = nx[0]
        if isinstance(n, unreal.K2Node_IfThenElse) and [low(m) for m in linked(pin(n, 'Condition'))] == ['opensource']:
            br = n; break
    if br is None:
        raise RuntimeError('PlayOpening > Open Source > Branch not found')
    th = linked(pin(br, 'then', True))
    if th and low(th[0]) == 'stoplink':
        # the first try picked AudioLink's Stop Link (it also takes the component): take it, its Start and their loose getter away
        dead = th + linked(pin(th[0], 'then', True))
        getters = {q.get_owning_node().get_name(): q.get_owning_node() for m in dead for p in pins(m, IN) if not is_exec(p) for q in p.list_connected_pins()}
        for m in dead:
            BT.delete_node(m)
        for gt in getters.values():
            if not any(p.list_connected_pins() for p in pins(gt, OUT)):
                BT.delete_node(gt)
        L('moviefix: removed', [title(m) for m in dead] if False else 'Stop Link + Start')
        th = linked(pin(br, 'then', True))
    if th and low(th[0]) == 'stop':
        L('moviefix already there'); return
    if th:
        raise RuntimeError('Branch(opened) True already goes to %s' % [title(m) for m in th])
    x, y = node_xy(br)
    snd = G(g, 'OpeningSound', x + 160, y + 260)
    stop = node(g, 'Synth|Components|Audio|Stop', x + 320, y - 160)        # USynthComponent::Stop (not AudioLink's Stop Link)
    link(snd, None, stop, 'self'); link(br, 'then', stop, 'execute')
    start = node(g, 'Synth|Components|Audio|Start', x + 620, y - 160)
    link(snd, None, start, 'self'); link(stop, 'then', start, 'execute')
    L('moviefix: Branch(opened) True > %s > %s' % (title(stop), title(start)))
    finish_bp(bp, GM, ['EventGraph'])

# ---------------- check ----------------
def step_check():
    out = {}
    out['tex'] = sorted(str(a.asset_name) for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(TEXD))
    w = load(WBP)
    out['widget'] = None if w is None else str(w.get_editor_property('status'))
    bp = unreal.load_asset(GM); g = BT.get_graph(bp, 'EventGraph')
    ev = events(g)
    def chain(n, lim=12):
        res = []
        while n is not None and len(res) < lim:
            res.append(title(n))
            nx = [q for p in pins(n, OUT) if is_exec(p) for q in linked(p)]
            n = nx[0] if len(nx) == 1 else None
        return res
    out['gm'] = {nm: chain(ev[nm]) for nm in ('ShowTitle', 'TitleStart', 'TitleQuit') if nm in ev}
    for key in ('Enter', 'LeftMouseButton'):
        k = keys(g).get(key, [])
        if k:
            b = linked(pin(k[0], 'Pressed', True))
            out[key] = [title(m) for m in b] + ([[low(m) for m in linked(pin(b[0], 'Condition'))]] if b and low(b[0]) == 'branch' else [])
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_IfThenElse) and [low(m) for m in linked(pin(n, 'Condition'))] == ['getopeningon']:
            el = linked(pin(n, 'else', True))
            if el and low(el[0]) == 'showstartscreen':
                out['beginplay_branch'] = [title(m) for m in linked(pin(n, 'then', True))]
    out['gm_status'] = str(bp.get_editor_property('status'))
    RES['check'] = out
    L('check', json.dumps(out, ensure_ascii=False))


try:
    for s_ in P['steps']:
        globals()['step_' + s_]()
    L('DONE', json.dumps({k: v for k, v in RES.items() if k != 'check'}, ensure_ascii=False)[:300])
except Exception:
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
