# build_settings_logic.py - 설정 화면 (사운드 · 효과음 · 버니 자막) graphs (2026-11-27, HANDOFF 20)
#  Run AFTER build_home_ui.py made WBP_Settings from Docs/UI_Source/Settings/spec/spec_WBP_Settings.json (+ the textures from
#  Docs/UI_Source/Settings/textures via import_home_ui_assets.py). Uses bp_build_helpers.py. Every step can run again (it rebuilds
#  what it owns, the hooks are inserted once).
#  steps (P['steps'], default all):
#   'sg'    SG_Settings (SaveGame, slot 'Settings'): BgmVolume 0.6 · SfxVolume 0.8 (0..1, no sound in the game yet - read them
#           with LoadSettings when sound is added) · BunnySubtitle true
#           BFL_Settings (function library): LoadSettings() -> Settings (the save, a new one with the defaults when there is no file),
#           SaveSettings(Settings), BunnySubtitleOn() -> On
#   'ui'    WBP_Settings graph: Construct = LoadSettings ▷ Save ▷ Refresh (sliders, bars, "60%", switch, 켜짐 / 꺼짐);
#           slider OnValueChanged = bar + "n%" + Save value (no file write while dragging), OnMouseCaptureEnd = SaveSettings;
#           SubToggle OnCheckStateChanged = Save.BunnySubtitle + 켜짐 / 꺼짐 + SaveSettings; Btn_Back = SaveSettings ▷ Remove from Parent
#   'open'  WBP_Home Btn_Settings (⚙ top right) -> WBP_Settings on top (ZOrder 20); the home under it stays as it is (its tab),
#           < closes the settings (WBP_TrainingSetup has no ⚙ since its 11/24 redesign)
#   'sub'   bunny subtitles off: WBP_Subtitle ShowLineAs starts with Branch (Speaker == "버니") -> BunnySubtitleOn -> nothing when off
#           (inserted once); WBP_TrainingHUD Construct starts with BunnySubtitleOn ▷ Set Visibility (Subtitle) (inserted once)
#  Not in Play:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_settings_logic.py',encoding='utf-8').read())
#  Log 'CLAUDE| SETL'
import unreal, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
def L(*a):
    unreal.log('CLAUDE| SETL ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['sg', 'ui', 'open', 'sub'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SLOT = 'Settings'
SG_PATH = HB + '/SG_Settings'
SG_CLS = SG_PATH + '.SG_Settings_C'
BFL_PATH = HB + '/BFL_Settings'
SET_PATH = UIP + '/WBP_Settings'
SUB_PATH = '/Game/_Jelly/UI/WBP_Subtitle'
HUD_PATH = UIP + '/WBP_TrainingHUD'
DEF = dict(BgmVolume=0.6, SfxVolume=0.8, BunnySubtitle=True)
ON_COL, OFF_COL = (248, 224, 90), (170, 185, 205)

def new_bp(name, parent_cls, factory=None):
    path = HB + '/' + name
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path), path, False
    if factory is not None:
        bp = AT.create_asset(name, HB, unreal.Blueprint, factory)
    else:
        bp = BT.create(HB, name, parent_cls.static_class())
    return bp, path, True

def bind_ev(w, g, comp, delegate, cls, x, y):
    # bound event of a widget (Slider OnValueChanged, CheckBox OnCheckStateChanged ...)
    UMG.call_method('BindToEventProperty', (w, delegate, comp, cls.static_class()))
    want = delegate.lower()
    for n in BT.find_nodes(g, comp):
        if not isinstance(n, unreal.K2Node_ComponentBoundEvent):
            continue
        try:
            dn = str(n.get_editor_property('delegate_property_name')).lower()
        except Exception:
            dn = str(n.get_node_title()).replace(' ', '').lower()
        try:
            cn = str(n.get_editor_property('component_property_name'))
        except Exception:
            cn = comp
        if want in dn and cn == comp:
            n.set_node_pos(IP(x, y)); return n
    raise RuntimeError('bound event %s (%s) not found' % (comp, delegate))

_wf = {}
WCLS = [None, unreal.TextBlock, unreal.Slider, unreal.ProgressBar, unreal.CheckBox, unreal.Image, unreal.Button]
def WF(g, prev, prevpin, fname, wpin, x, y, cls=None, **args):
    # prev ▷ <widget function fname> (Target <- wpin, args). Several functions share a type id (SetColorandOpacity of User Widget
    # and of Text Block = 'Appearance|SetColorandOpacity', SetValue of Spin Box and of Slider = 'Behavior|SetValue'): make each
    # candidate with each declaring class (create_node's 4th argument), keep the first whose Target takes wpin
    key = (g.get_path_name(), fname, str(wpin.get_pin_type_display_string()))
    if key in _wf:
        tries = [_wf[key]]
    else:
        ids = [str(t) for t in BT.find_node_types(g, fname, [BT._pin_to_id(wpin)])]
        tids = sorted([t for t in ids if ('|' + fname).lower() in t.lower() and not t.startswith('Variables|')], key=len)
        tries = [(t, c) for t in tids for c in ([cls] if cls is not None else WCLS)]
    n = None
    for t, c in tries:
        try:
            n = BT.create_node(g, t, IP(x, y), c.static_class()) if c is not None else BT.create_node(g, t, IP(x, y))
        except Exception:
            n = None
        if n is None:
            continue
        try:
            tp = pin(n, 'self')
        except RuntimeError:
            tp = None
        if tp is not None and wpin.try_create_connection(tp):
            if key not in _wf:
                L('type', fname, '->', t, c.__name__ if c is not None else '', '(Target takes the widget)')
            _wf[key] = (t, c)
            break
        BT.delete_node(n); n = None
    if n is None:
        raise RuntimeError('no %s node takes %s; tried %s' % (fname, wpin.get_pin_type_display_string(), tries))
    link(prev, prevpin, n, 'execute')
    for k, v in args.items():
        if isinstance(v, unreal.BlueprintGraphPin):
            link(v, None, n, k)
        else:
            setv(n, k, v)
    return n

def pct_text(g, vpin, x, y):
    # "60%" from 0.6 : Format Text "{0}%" (Round (v * 100))
    m = op(g, 'Multiply', vpin, None, x, y, '100.0')
    r = node(g, find_any(g, [('Round', 'Math|Float|Round'), ('Round', '|Round')]), x + 200, y)
    link(m, None, r, 'A')
    return fmt_text(g, '{0}%', [opin(r, 'ReturnValue')], x + 380, y)

def bfl_call(g, prev, prevpin, fname, x, y):
    n = node(g, find_tid(g, fname, 'BFLSettings|' + fname), x, y)   # not Settings|LoadSettings (GameUserSettings)
    if prev is not None:
        link(prev, prevpin, n, 'execute')
    return n

# ---------------- SG_Settings + BFL_Settings ----------------
def step_sg():
    sg, spath, made = new_bp('SG_Settings', unreal.SaveGame)
    # instance editable: Python tests (pie_stage_clear_test.py) can write a save directly; no effect in the game
    ensure_var(sg, 'BgmVolume', 'float', editable=True); ensure_var(sg, 'SfxVolume', 'float', editable=True)
    ensure_var(sg, 'BunnySubtitle', 'bool', editable=True)
    BT.compile_blueprint(sg)
    cdo = unreal.get_default_object(unreal.load_object(None, SG_CLS))
    for k, v in DEF.items():
        cdo.set_editor_property(k, v)
    compile_save(sg, spath)
    cdo = unreal.get_default_object(unreal.load_object(None, SG_CLS))
    L('SG_Settings', 'made' if made else 'kept', var_names(sg), {k: cdo.get_editor_property(k) for k in DEF})
    sgc = unreal.load_object(None, SG_CLS)
    bfl, bpath, made = new_bp('BFL_Settings', None, unreal.BlueprintFunctionLibraryFactory())
    # LoadSettings() -> Settings
    g = fgraph(bfl, 'LoadSettings', True)
    fparam(g, 'Settings', 'obj', out=True, cls=sgc)
    if 'SG' not in var_names(bfl, g):
        BT.add_object_variable(bfl, 'SG', sgc, g)
    en = entry(g); en.set_node_pos(IP(0, 0)); rs = result(g); rs.set_node_pos(IP(1900, 0))
    ex = node(g, find_tid(g, 'DoesSaveGameExist', 'SaveGame|DoesSaveGameExist'), 160, 160)
    setv(ex, 'SlotName', SLOT); setv(ex, 'UserIndex', '0')
    br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 420, 0)
    if [p for p in pins(ex, IN) if str(p.get_pin_name()) == 'execute']:
        link(en, 'then', ex, 'execute'); link(ex, 'then', br, 'execute')
    else:
        link(en, 'then', br, 'execute')
    link(ex, 'ReturnValue', br, 'Condition')
    lg = node(g, find_tid(g, 'LoadGamefromSlot', 'SaveGame|LoadGamefromSlot'), 680, -120)
    setv(lg, 'SlotName', SLOT); setv(lg, 'UserIndex', '0')
    link(br, 'then', lg, 'execute')
    cs = node(g, find_tid(g, 'CastToSG_Settings', 'Casting|CastToSG_Settings', ['Class']), 1000, -120)
    link(lg, 'then', cs, 'execute'); link(lg, 'ReturnValue', cs, 'Object')
    s1 = node(g, find_tid(g, 'SetSG', 'SetSG'), 1340, -120)
    link(cs, 'then', s1, 'execute'); link(opin(cs, 'As'), None, s1, 'SG')
    cr = node(g, find_tid(g, 'CreateSaveGameObject', 'SaveGame|CreateSaveGameObject'), 1000, 200)
    set_cls(cr, 'SaveGameClass', SG_CLS)
    link(br, 'else', cr, 'execute'); link(cs, 'CastFailed', cr, 'execute')
    s2 = node(g, find_tid(g, 'SetSG', 'SetSG'), 1340, 200)
    try:
        link(cr, 'ReturnValue', s2, 'SG')
        link(cr, 'then', s2, 'execute')
    except RuntimeError:
        c2 = node(g, find_tid(g, 'CastToSG_Settings', 'Casting|CastToSG_Settings', ['Class']), 1180, 360)
        link(cr, 'then', c2, 'execute'); link(cr, 'ReturnValue', c2, 'Object')
        link(c2, 'then', s2, 'execute'); link(opin(c2, 'As'), None, s2, 'SG')
    gs = node(g, find_tid(g, 'GetSG', 'GetSG'), 1640, 160)
    link(s1, 'then', rs, 'execute'); link(s2, 'then', rs, 'execute'); link(gs, 'SG', rs, 'Settings')
    # SaveSettings(Settings)
    g = fgraph(bfl, 'SaveSettings', True)
    fparam(g, 'Settings', 'obj', cls=sgc)
    en = entry(g); en.set_node_pos(IP(0, 0))
    sv = node(g, find_tid(g, 'SaveGametoSlot', 'SaveGame|SaveGametoSlot'), 320, 0)
    setv(sv, 'SlotName', SLOT); setv(sv, 'UserIndex', '0')
    link(en, 'then', sv, 'execute'); link(en, 'Settings', sv, 'SaveGameObject')
    # BunnySubtitleOn() -> On
    g = fgraph(bfl, 'BunnySubtitleOn', True)
    fparam(g, 'On', 'bool', out=True)
    BT.compile_blueprint(bfl)
    en = entry(g); en.set_node_pos(IP(0, 0)); rs = result(g); rs.set_node_pos(IP(900, 0))
    ll = call(g, 'LoadSettings', 'CallFunction|LoadSettings', 300, 0)   # inside the library; other BPs: Class|BFLSettings|... (engine GameUserSettings has LoadSettings too)
    link(en, 'then', ll, 'execute'); link(ll, 'then', rs, 'execute')
    gb = get_ext(g, 'BunnySubtitle', opin(ll, 'Settings'), 600, 200, 'SGSettings')
    link(gb, 'BunnySubtitle', rs, 'On')
    compile_save(bfl, bpath)
    L('BFL_Settings', 'made' if made else 'updated', 'status', bfl.get_editor_property('status'))

# ---------------- WBP_Settings graph ----------------
def step_ui():
    w = unreal.load_asset(SET_PATH)
    if w is None:
        raise RuntimeError('WBP_Settings missing - run build_home_ui.py first')
    sgc = unreal.load_object(None, SG_CLS)
    ensure_var(w, 'Save', 'obj', sgc)
    refresh_types(w)
    g = BT.get_graph(w, 'EventGraph')
    L('event graph cleared', clear_graph(g))
    # function ShowSub: 켜짐 (gold) / 꺼짐 (grey) from Save.BunnySubtitle
    gss = fgraph(w, 'ShowSub', True)
    en = entry(gss); en.set_node_pos(IP(0, 0))
    sv = G(gss, 'Save', 0, 200)
    br = branch(gss, en, 'then', pin(get_ext(gss, 'BunnySubtitle', sv, 200, 200, 'SGSettings'), 'BunnySubtitle', True), 420, 0)
    for k_, (bp_, txt, col) in enumerate([('then', '켜짐', ON_COL), ('else', '꺼짐', OFF_COL)]):
        yy = -200 + k_ * 420
        st = WF(gss, br, bp_, 'SetText(Text)', WV(gss, 'SubOnText', 640, yy + 200), 760, yy, InText=txt)
        WF(gss, st, 'then', 'SetColorandOpacity', WV(gss, 'SubOnText', 1040, yy + 200), 1160, yy, InColorAndOpacity=lin_str(col), cls=unreal.TextBlock)
    # function Refresh: everything from Save
    grf = fgraph(w, 'Refresh', True)
    en = entry(grf); en.set_node_pos(IP(0, 0))
    prev, pp, x = en, 'then', 300
    for nm in ('Bgm', 'Sfx'):
        val = pin(get_ext(grf, nm + 'Volume', G(grf, 'Save', x - 200, 400), x, 400, 'SGSettings'), nm + 'Volume', True)
        a = WF(grf, prev, pp, 'SetValue', WV(grf, nm + 'Slider', x, 220), x + 120, 0, InValue=val); x += 420
        b = WF(grf, a, 'then', 'SetPercent', WV(grf, nm + 'Slider_Bar', x, 220), x + 120, 0, InPercent=val); x += 420
        c = WF(grf, b, 'then', 'SetText(Text)', WV(grf, nm + 'Text', x, 220), x + 120, 0, InText=pct_text(grf, val, x, 560)); x += 700
        prev, pp = c, 'then'
    on = pin(get_ext(grf, 'BunnySubtitle', G(grf, 'Save', x - 200, 400), x, 400, 'SGSettings'), 'BunnySubtitle', True)
    ck = WF(grf, prev, pp, 'SetIsChecked', WV(grf, 'SubToggle', x, 220), x + 120, 0, InIsChecked=on); x += 420
    ss = node(grf, 'CallFunction|ShowSub', x, 0); link(ck, 'then', ss, 'execute')
    BT.compile_blueprint(w)
    # Construct: LoadSettings ▷ Set Save ▷ Refresh
    ec = node(g, find_tid(g, 'EventConstruct', 'EventConstruct'), 0, 0)
    ll = bfl_call(g, ec, 'then', 'LoadSettings', 300, 0)
    s_ = SET(g, ll, 'then', 'Save', 620, 0, val=opin(ll, 'Settings'))
    rf = node(g, 'CallFunction|Refresh', 900, 0); link(s_, 'then', rf, 'execute')
    # sliders
    for k_, nm in enumerate(('Bgm', 'Sfx')):
        yy = 600 + k_ * 900
        ev = bind_ev(w, g, nm + 'Slider', 'OnValueChanged', unreal.Slider, 0, yy)
        v = opin(ev, 'Value')
        a = WF(g, ev, 'then', 'SetPercent', WV(g, nm + 'Slider_Bar', 300, yy + 220), 420, yy, InPercent=v)
        b = WF(g, a, 'then', 'SetText(Text)', WV(g, nm + 'Text', 720, yy + 220), 840, yy, InText=pct_text(g, v, 720, yy + 360))
        sv_ = set_ext(g, nm + 'Volume', G(g, 'Save', 1300, yy + 220), 1500, yy, 'SGSettings')
        link(b, 'then', sv_, 'execute'); link(v, None, sv_, nm + 'Volume')
        ce = bind_ev(w, g, nm + 'Slider', 'OnMouseCaptureEnd', unreal.Slider, 0, yy + 560)
        sa = bfl_call(g, ce, 'then', 'SaveSettings', 360, yy + 560); link(G(g, 'Save', 160, yy + 760), None, sa, 'Settings')
    # switch
    yy = 2600
    ev = bind_ev(w, g, 'SubToggle', 'OnCheckStateChanged', unreal.CheckBox, 0, yy)
    sb = set_ext(g, 'BunnySubtitle', G(g, 'Save', 160, yy + 220), 360, yy, 'SGSettings')
    link(ev, 'then', sb, 'execute'); link(opin(ev, 'bIsChecked'), None, sb, 'BunnySubtitle')
    ss = node(g, 'CallFunction|ShowSub', 700, yy); link(sb, 'then', ss, 'execute')
    sa = bfl_call(g, ss, 'then', 'SaveSettings', 980, yy); link(G(g, 'Save', 800, yy + 220), None, sa, 'Settings')
    # back
    yy = 3200
    eb = on_click(w, g, 'Btn_Back', 0, yy)
    sa = bfl_call(g, eb, 'then', 'SaveSettings', 300, yy); link(G(g, 'Save', 120, yy + 220), None, sa, 'Settings')
    rp = node(g, find_tid(g, 'RemovefromParent', 'Widget|RemovefromParent'), 640, yy); link(sa, 'then', rp, 'execute')
    compile_save(w, SET_PATH)
    L('WBP_Settings graph', 'status', w.get_editor_property('status'), 'nodes', len(list(BT.find_nodes(g, ''))),
      'refresh', len(list(BT.find_nodes(grf, ''))), 'vars', var_names(w))

# ---------------- ⚙ buttons ----------------
def step_open():
    res = {}
    # only the home screen has a ⚙ (WBP_TrainingSetup v2 has 선물 / 달력 top right, no settings button)
    for path, xy in ((UIP + '/WBP_Home', (-2400, -3000)),):
        w = unreal.load_asset(path)
        g = BT.get_graph(w, 'EventGraph')
        e = bind_event(w, g, 'Btn_Settings', 'OnClicked', xy[0], xy[1])
        old = owned_nodes(e)
        for n in old:
            BT.delete_node(n)
        hud_screen(g, e, 'then', 'WBP_Settings', xy[0] + 400, xy[1], zorder=20)
        compile_save(w, path)
        res[path.split('/')[-1]] = ('replaced %d' % len(old), str(w.get_editor_property('status')))
    L('settings buttons', res)

# ---------------- bunny subtitles off ----------------
def first_after(n, pname='then'):
    p = pin(n, pname, True)
    nxt = list(p.list_connected_pins())
    return p, nxt

def step_sub():
    # WBP_Subtitle ShowLineAs
    w = unreal.load_asset(SUB_PATH)
    g = BT.add_function_graph(w, 'ShowLineAs')
    en = entry(g)
    then, nxt = first_after(en)
    def is_ours(p):
        # our Branch (Speaker == "버니") whose True goes to Bunny Subtitle On
        n = p.get_owning_node()
        if not isinstance(n, unreal.K2Node_IfThenElse):
            return False
        return any(str(q.get_owning_node().get_node_title()).replace(' ', '').startswith('BunnySubtitleOn')
                   for q in pin(n, 'then', True).list_connected_pins())
    if nxt and is_ours(nxt[0]):
        L('ShowLineAs already checks the bunny subtitle setting - skipped')
    else:
        if len(nxt) != 1:
            raise RuntimeError('ShowLineAs entry then has %d links' % len(nxt))
        first = nxt[0]
        then.break_single_pin_link(first)
        ex, ey = node_xy(en)
        ts = node(g, find_tid(g, 'ToString(Text)', 'ToString(Text)'), ex + 40, ey + 320)
        link(en, 'Speaker', ts, 'InText')
        b1 = branch(g, en, 'then', str_is(g, opin(ts, 'ReturnValue'), '버니', ex + 240, ey + 320), ex + 380, ey - 260)
        on = bfl_call(g, b1, 'then', 'BunnySubtitleOn', ex + 640, ey - 420)
        b2 = branch(g, on, 'then', opin(on, 'On'), ex + 960, ey - 420)
        link(b2, 'then', first, None)
        link(b1, 'else', first, None)
        L('ShowLineAs: bunny check inserted before', first.get_owning_node().get_node_title())
    compile_save(w, SUB_PATH)
    L('WBP_Subtitle status', w.get_editor_property('status'))
    # WBP_TrainingHUD Construct
    w = unreal.load_asset(HUD_PATH)
    if 'Subtitle' not in var_names(w):
        for info in UMG.call_method('GetWidgets', (w,)).get_editor_property('widgets'):
            wd = info.get_editor_property('widget')
            if isinstance(wd, str):
                wd = unreal.find_object(None, wd.split("'")[1] if "'" in wd else wd)
            if wd is not None and wd.get_name() == 'Subtitle':
                UMG.call_method('ToggleWidgetAsVariable', (w, wd, True)); L('WBP_TrainingHUD Subtitle made a variable')
                break
        BT.compile_blueprint(w)
    refresh_types(w)
    g = BT.get_graph(w, 'EventGraph')
    evs = [n for n in BT.find_nodes(g, 'Construct') if isinstance(n, unreal.K2Node_Event) and str(n.get_node_title()).replace(' ', '') == 'EventConstruct']
    if not evs:
        raise RuntimeError('WBP_TrainingHUD has no Construct event')
    ec = evs[0]
    then, nxt = first_after(ec)
    if nxt and str(nxt[0].get_owning_node().get_node_title()).replace(' ', '').startswith('BunnySubtitleOn'):
        L('WBP_TrainingHUD Construct already hides the subtitle - skipped')
    else:
        if len(nxt) > 1:
            raise RuntimeError('Construct then has %d links' % len(nxt))
        first = nxt[0] if nxt else None
        if first is not None:
            then.break_single_pin_link(first)
        ex, ey = node_xy(ec)
        on = bfl_call(g, ec, 'then', 'BunnySubtitleOn', ex + 60, ey - 360)
        sv_ = set_vis(g, on, 'then', WV(g, 'Subtitle', ex + 300, ey - 160), ex + 420, ey - 360, cond=opin(on, 'On'), onv='SelfHitTestInvisible')
        if first is not None:
            link(sv_, 'then', first, None)
        L('WBP_TrainingHUD Construct: subtitle check inserted before', first.get_owning_node().get_node_title() if first else None)
    compile_save(w, HUD_PATH)
    L('WBP_TrainingHUD status', w.get_editor_property('status'))

try:
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for s in P['steps']:
        L('step', s)
        {'sg': step_sg, 'ui': step_ui, 'open': step_open, 'sub': step_sub}[s]()
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
