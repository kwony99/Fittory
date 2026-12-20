# build_home2_logic.py - graphs for the new home play panel + chapter select (2026-11-24, HANDOFF 18-3)
#  steps (P['steps'], default both):
#   'chapter'  WBP_ChapterSelect: variables Sel / NextIdx / PrevIdx / Arts[] / Locked[] (chapter 1 open, 2 and 3 locked),
#              function Refresh (card pictures, locks, texts, play button), Construct ▷ Refresh, arrows / side cards ▷ Sel ▷ Refresh,
#              플레이하기 ▷ Open Level L_MainStage, back ▷ WBP_Home
#   'home'     WBP_Home: variables Tab / StartTab, function SetTab(Index) (스토리 0 / 훈련소 1: panel size, contents, tab look),
#              Construct ▷ SetTab(StartTab), tabs ▷ SetTab, 플레이하기 (스토리) ▷ L_MainStage, 챕터 선택 ▷ WBP_ChapterSelect,
#              플레이하기 (훈련소) ▷ WBP_TrainingSetup, 라커룸 ▷ WBP_Locker
#  Run after home2_prep.py + build_home_ui.py (spec_v2), not in Play:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_home2_logic.py',encoding='utf-8').read())
#  rebuild=True (default) clears the event graph + the functions it makes first. Log 'CLAUDE| H2L'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType
def L(*a):
    unreal.log('CLAUDE| H2L ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('rebuild', True); P.setdefault('steps', ['chapter', 'home'])
UIP = '/Game/_Jelly/Home/UI'
EAL = unreal.EditorAssetLibrary
UMG = unreal.get_default_object(unreal.UMGToolSet)
IN, OUT = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT
VIS_ON = 'SelfHitTestInvisible'
def IP(x, y):
    return unreal.IntPoint(int(x), int(y))
def pins(node, d):
    return [p for p in node.list_all_pins() if p.get_pin_direction() == d]
def pin(node, name, out=False):
    for p in pins(node, OUT if out else IN):
        if str(p.get_pin_name()) == name:
            return p
    raise RuntimeError('pin %s (%s) not on %s; have %s' % (name, 'out' if out else 'in', node.get_node_title(),
                       [str(p.get_pin_name()) for p in pins(node, OUT if out else IN)]))
def opin(node, prefix):
    for p in pins(node, OUT):
        if str(p.get_pin_name()).startswith(prefix):
            return p
    raise RuntimeError('no out pin %s* on %s; have %s' % (prefix, node.get_node_title(), [str(p.get_pin_name()) for p in pins(node, OUT)]))
def link(a, an, b, bn):
    pa = a if isinstance(a, unreal.BlueprintGraphPin) else pin(a, an, True)
    pb = b if isinstance(b, unreal.BlueprintGraphPin) else pin(b, bn)
    if not pa.try_create_connection(pb):
        raise RuntimeError('link failed %s.%s -> %s.%s' % (pa.get_owning_node().get_node_title(), pa.get_pin_name(),
                                                           pb.get_owning_node().get_node_title(), pb.get_pin_name()))
def setv(node, name, value):
    if not pin(node, name).set_pin_value(str(value)):
        raise RuntimeError('set failed %s.%s = %s' % (node.get_node_title(), name, value))
_tid = {}
def find_tid(graph, filt, must=None, avoid=None, ctx=None):
    key = (graph.get_path_name(), filt, must)
    if key in _tid:
        return _tid[key]
    ctxp = [BT._pin_to_id(ctx)] if ctx is not None else []
    ids = [str(t) for t in BT.find_node_types(graph, filt, ctxp)]
    cand = [t for t in ids if (must is None or must in t) and not (avoid and any(a in t for a in avoid))]
    if not cand:
        raise RuntimeError('no node type for %s (%s); got %s' % (filt, must, ids[:15]))
    cand.sort(key=len)
    _tid[key] = cand[0]
    L('type', filt, '->', cand[0], '(of %d)' % len(cand))
    return cand[0]
def find_any(graph, tries, ctx=None):
    # tries: [(filter, must)] - first one that gives a node type
    last = None
    for f, m in tries:
        try:
            return find_tid(graph, f, m, ctx=ctx)
        except RuntimeError as ex:
            last = ex
    raise last
def node_try(graph, filt, x, y, ctx, test):
    # several node types share a name (e.g. Set Brush from Texture of Image / Border): make each, keep the first that test() accepts
    ids = [str(t) for t in BT.find_node_types(graph, filt, [BT._pin_to_id(ctx)] if ctx is not None else [])]
    for t in sorted(ids, key=len):
        n = BT.create_node(graph, t, IP(x, y))
        if n is None:
            continue
        try:
            test(n)
            L('type', filt, '->', t, '(of %d)' % len(ids))
            return n
        except RuntimeError:
            BT.delete_node(n)
    raise RuntimeError('no working node for %s; tried %s' % (filt, ids))
def node(graph, tid, x, y):
    n = BT.create_node(graph, tid, IP(x, y))
    if n is None:
        raise RuntimeError('create_node failed ' + tid)
    return n
def clear_graph(graph, keep_entry=False):
    n = 0
    for nd in list(BT.find_nodes(graph, '')):
        if keep_entry and isinstance(nd, (unreal.K2Node_FunctionEntry, unreal.K2Node_FunctionResult)):
            continue
        try:
            BT.delete_node(nd); n += 1
        except Exception as ex:
            L('delete failed', nd.get_node_title(), ex)
    return n
def var_names(bp, graph=None):
    return [str(getattr(v, 'name', v)) for v in BT.list_variables(bp, graph)]
def ensure_var(bp, name, kind, cls=None, array=False, editable=False):
    if name not in var_names(bp):
        ct = ContainerType.ARRAY if array else None
        if kind == 'obj':
            BT.add_object_variable(bp, name, cls if isinstance(cls, unreal.Class) else cls.static_class(), None, ct)
        else:
            BT.add_variable(bp, name, kind, None, ct)
    if editable:
        BT.set_variable_instance_editable(bp, name, True)
def refresh_types(bp):
    # find_node_types can miss widget variables that were added by build_home_ui.py after the last BlueprintTools change
    # (11/24: GetCardRDim was not found). Adding + removing a variable with BlueprintTools makes it list them again.
    BT.add_variable(bp, 'TmpRefreshVar', 'int', None, None); BT.compile_blueprint(bp)
    BT.remove_variable(bp, 'TmpRefreshVar'); BT.compile_blueprint(bp)
def fgraph(bp, name, rebuild):
    g = BT.add_function_graph(bp, name)
    if rebuild:
        clear_graph(g, keep_entry=True)
    return g
def fparam(g, name, kind, out=False, cls=None):
    try:
        if kind == 'obj':
            BT.add_object_function_param(g, name, cls, not out)
        else:
            BT.add_function_param(g, name, kind, not out)
    except RuntimeError as ex:
        if 'already exists' not in str(ex):
            raise
def entry(g):
    return [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_FunctionEntry)][0]
def disp(var):
    return var[1:] if len(var) > 1 and var[0] == 'b' and var[1].isupper() else var
def self_tid(g, kind, var):
    var = disp(var)
    try:
        return find_tid(g, kind + var, 'Variables|Default|' + kind + var)
    except RuntimeError:
        ids = [str(t) for t in BT.find_node_types(g, kind + var, [])]
        cand = sorted([t for t in ids if t.startswith('Variables|') and t.endswith('|' + kind + var)], key=len)
        if not cand:
            raise RuntimeError('no %s node for %s; got %s' % (kind, var, ids[:12]))
        _tid[(g.get_path_name(), kind + var, 'Variables|Default|' + kind + var)] = cand[0]
        return cand[0]
def get_self(g, var, x, y):
    return node(g, self_tid(g, 'Get', var), x, y)
def set_self(g, var, x, y):
    return node(g, self_tid(g, 'Set', var), x, y)
def call(g, fname, must, x, y):
    return node(g, find_tid(g, fname, must), x, y)
def compile_save(bp, path):
    BT.compile_blueprint(bp)
    EAL.save_asset(path, only_if_is_dirty=False)
def on_click(w, g, btn, x, y):
    UMG.call_method('BindToEventProperty', (w, 'OnClicked', btn, unreal.Button.static_class()))
    for n in BT.find_nodes(g, btn):
        if isinstance(n, unreal.K2Node_ComponentBoundEvent):
            n.set_node_pos(IP(x, y)); return n
    raise RuntimeError('bound event not found ' + btn)
def go_screen(g, prev, cls_name, x, y):
    # prev ▷ Create Widget(cls, Owning Player = Get Owning Player) ▷ Add to Viewport ▷ Remove from Parent (this screen)
    cw = node(g, find_tid(g, 'CreateWidget', 'CreateWidget'), x, y)
    setv(cw, 'Class', UIP + '/%s.%s_C' % (cls_name, cls_name))
    op = node(g, find_tid(g, 'GetOwningPlayer', '|GetOwningPlayer', ['Pawn']), x - 60, y + 200)
    link(op, 'ReturnValue', cw, 'OwningPlayer')
    link(prev, 'then', cw, 'execute')
    av = node(g, find_tid(g, 'AddtoViewport', 'AddtoViewport'), x + 330, y)
    link(cw, 'then', av, 'execute'); link(cw, 'ReturnValue', av, 'self')
    rf = node(g, find_tid(g, 'RemovefromParent', 'RemovefromParent'), x + 600, y)
    link(av, 'then', rf, 'execute')
    return rf
def vis_chain(g, prev, prevpin, items, x, y):
    # items: [(widget var, bool out pin, true visibility)] -> SetVisibility(widget, ToVisibility(bool)) one after another
    for wname, cond, onv in items:
        gw = get_self(g, wname, x + 20, y + 200)
        tv = node(g, find_tid(g, 'ToVisibility(Boolean)', 'Widget|ToVisibility(Boolean)'), x + 20, y + 300)
        link(cond, None, tv, 'bIsVisible'); setv(tv, 'TrueVisibility', onv); setv(tv, 'FalseVisibility', 'Collapsed')
        sv = node(g, find_tid(g, 'SetVisibility', 'Widget|SetVisibility'), x + 300, y)
        link(prev, prevpin, sv, 'execute'); link(gw, wname, sv, 'self'); link(tv, 'ReturnValue', sv, 'InVisibility')
        prev, prevpin = sv, 'then'; x += 520
    return prev, x
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    # ================= WBP_ChapterSelect =================
    if 'chapter' in P['steps']:
        path = UIP + '/WBP_ChapterSelect'
        w = unreal.load_asset(path)
        ensure_var(w, 'Sel', 'int'); ensure_var(w, 'NextIdx', 'int'); ensure_var(w, 'PrevIdx', 'int')
        ensure_var(w, 'Arts', 'obj', unreal.Texture2D, array=True, editable=True)
        ensure_var(w, 'Locked', 'bool', array=True, editable=True)
        if P['rebuild']:
            clear_graph(BT.get_graph(w, 'EventGraph'))
            clear_graph(BT.add_function_graph(w, 'Refresh'), keep_entry=True)   # before compiling: a half-made graph may not compile
        BT.compile_blueprint(w)
        refresh_types(w)
        # ---- Refresh ----
        g = fgraph(w, 'Refresh', P['rebuild'])
        en = entry(g); en.set_node_pos(IP(0, 0))
        # NextIdx = Sel >= 2 ? 0 : Sel + 1 ;  PrevIdx = Sel <= 0 ? 2 : Sel - 1
        gs = get_self(g, 'Sel', 0, 220)
        add1 = node(g, find_tid(g, 'Add', 'Utilities|Operators|Add'), 220, 300); link(gs, 'Sel', add1, 'A'); setv(add1, 'B', '1')
        ge2 = node(g, find_any(g, [('GreaterEqual(>=)', 'Operators|GreaterEqual'), ('>=', 'Operators'), ('GreaterEqual', None)]), 220, 420); link(gs, 'Sel', ge2, 'A'); setv(ge2, 'B', '2')
        si1 = node(g, find_any(g, [('SelectInt', 'SelectInt'), ('Select Int', None)]), 460, 300)
        setv(si1, 'A', '0'); link(add1, 'ReturnValue', si1, 'B'); link(ge2, 'ReturnValue', si1, 'bPickA')
        sn = set_self(g, 'NextIdx', 700, 0); link(en, 'then', sn, 'execute'); link(si1, 'ReturnValue', sn, 'NextIdx')
        sub1 = node(g, find_tid(g, 'Subtract', 'Utilities|Operators|Subtract'), 220, 560); link(gs, 'Sel', sub1, 'A'); setv(sub1, 'B', '1')
        le0 = node(g, find_any(g, [('LessEqual(<=)', 'Operators|LessEqual'), ('<=', 'Operators'), ('LessEqual', None)]), 220, 680); link(gs, 'Sel', le0, 'A'); setv(le0, 'B', '0')
        si2 = node(g, find_any(g, [('SelectInt', 'SelectInt'), ('Select Int', None)]), 460, 560)
        setv(si2, 'A', '2'); link(sub1, 'ReturnValue', si2, 'B'); link(le0, 'ReturnValue', si2, 'bPickA')
        sp = set_self(g, 'PrevIdx', 960, 0); link(sn, 'then', sp, 'execute'); link(si2, 'ReturnValue', sp, 'PrevIdx')
        # arts / locked per slot
        def arr_get(arr, idx_var, x, y):
            ga = get_self(g, arr, x, y); gi = get_self(g, idx_var, x, y + 100)
            gx = node(g, find_tid(g, 'Get(acopy)', 'Utilities|Array|Get(acopy)'), x + 220, y)
            link(ga, arr, gx, 'Array'); link(gi, idx_var, gx, 'Dimension 1')
            return opin(gx, 'Output')
        prev, x = sp, 1240
        for wname, idx in [('CardCArt', 'Sel'), ('CardRArt', 'NextIdx'), ('CardLArt', 'PrevIdx')]:
            gw = get_self(g, wname, x, 260)
            art = arr_get('Arts', idx, x, 380)
            # Set Brush Resource Object (Image only - 'Set Brush from Texture' resolves to the Border one here): keeps size / draw type
            sb = node_try(g, 'SetBrushResourceObject', x + 300, 0, opin(gw, wname), lambda n, gw=gw, wname=wname: link(gw, wname, n, 'self'))
            link(prev, 'then', sb, 'execute'); link(art, None, sb, 'ResourceObject')
            prev = sb; x += 600
        lkR = arr_get('Locked', 'NextIdx', x, 700); lkL = arr_get('Locked', 'PrevIdx', x, 900); lkC = arr_get('Locked', 'Sel', x, 1100)
        notC = node(g, find_tid(g, 'NOTBoolean', 'Math|Boolean|NOTBoolean'), x + 260, 1260); link(lkC, None, notC, 'A')
        notR = node(g, find_tid(g, 'NOTBoolean', 'Math|Boolean|NOTBoolean'), x + 260, 820); link(lkR, None, notR, 'A')
        notL = node(g, find_tid(g, 'NOTBoolean', 'Math|Boolean|NOTBoolean'), x + 260, 1020); link(lkL, None, notL, 'A')
        # side cards: an open chapter gets the dark veil (locked arts are already dark blue like the mockup) / a locked one the lock icon
        prev, x = vis_chain(g, prev, 'then', [('CardRDim', opin(notR, 'ReturnValue'), VIS_ON), ('CardLDim', opin(notL, 'ReturnValue'), VIS_ON),
                                              ('CardRLock', lkR, VIS_ON), ('CardLLock', lkL, VIS_ON), ('CardCLock', lkC, VIS_ON),
                                              ('CardCNameLockedG', lkC, VIS_ON), ('LockedNote', lkC, VIS_ON),
                                              ('CardCName', opin(notC, 'ReturnValue'), 'HitTestInvisible'),
                                              ('Btn_Play', opin(notC, 'ReturnValue'), 'Visible')], x, 0)
        # CardCNum = "챕터 {Sel + 1}"
        gs2 = get_self(g, 'Sel', x, 300)
        add2 = node(g, find_tid(g, 'Add', 'Utilities|Operators|Add'), x + 200, 300); link(gs2, 'Sel', add2, 'A'); setv(add2, 'B', '1')
        ft = node(g, find_tid(g, 'FormatText', 'Utilities|Text|FormatText'), x + 420, 260); setv(ft, 'Format', '챕터 {0}')
        link(add2, 'ReturnValue', ft, '0')
        gt = get_self(g, 'CardCNum', x + 420, 420)
        st = node(g, find_tid(g, 'SetText(Text)', 'Widget|SetText(Text)'), x + 700, 0)
        link(prev, 'then', st, 'execute'); link(gt, 'CardCNum', st, 'self'); link(ft, 'Result', st, 'InText')
        BT.compile_blueprint(w)
        # ---- event graph ----
        g = BT.get_graph(w, 'EventGraph')
        cst = node(g, find_tid(g, 'EventConstruct', 'UserInterface|EventConstruct', ['Pre']), 0, 0)
        rf = node(g, find_tid(g, 'Refresh', 'CallFunction|Refresh'), 300, 0); link(cst, 'then', rf, 'execute')
        for i, (btn, idx) in enumerate([('Btn_Next', 'NextIdx'), ('Btn_CardR', 'NextIdx'), ('Btn_Prev', 'PrevIdx'), ('Btn_CardL', 'PrevIdx')]):
            y = 300 + i * 260
            e = on_click(w, g, btn, 0, y)
            gi = get_self(g, idx, 300, y + 140)
            ss = set_self(g, 'Sel', 360, y); link(e, 'then', ss, 'execute'); link(gi, idx, ss, 'Sel')
            r2 = node(g, find_tid(g, 'Refresh', 'CallFunction|Refresh'), 640, y); link(ss, 'then', r2, 'execute')
        y = 1400
        e = on_click(w, g, 'Btn_Play', 0, y)
        ol = node(g, find_tid(g, 'OpenLevel(byName)', 'OpenLevel(byName)'), 360, y); link(e, 'then', ol, 'execute'); setv(ol, 'LevelName', 'L_MainStage')
        e = on_click(w, g, 'Btn_Back', 0, y + 300); go_screen(g, e, 'WBP_Home', 360, y + 300)
        BT.compile_blueprint(w)
        cdo = unreal.get_default_object(unreal.load_object(None, path + '.WBP_ChapterSelect_C'))
        cdo.set_editor_property('Arts', [unreal.load_asset(UIP + '/Textures/T_UI_ChapterCard%d' % i) for i in (1, 2, 3)])
        cdo.set_editor_property('Locked', [False, True, True])
        compile_save(w, path)
        cdo = unreal.get_default_object(unreal.load_object(None, path + '.WBP_ChapterSelect_C'))
        L('WBP_ChapterSelect done', [a.get_name() if a else None for a in cdo.get_editor_property('Arts')], list(cdo.get_editor_property('Locked')))
    # ================= WBP_Home =================
    if 'home' in P['steps']:
        path = UIP + '/WBP_Home'
        w = unreal.load_asset(path)
        ensure_var(w, 'Tab', 'int'); ensure_var(w, 'StartTab', 'int', editable=True)
        if P['rebuild']:
            clear_graph(BT.get_graph(w, 'EventGraph'))
            clear_graph(BT.add_function_graph(w, 'SetTab'), keep_entry=True)
        BT.compile_blueprint(w)
        refresh_types(w)
        g = fgraph(w, 'SetTab', P['rebuild']); fparam(g, 'Index', 'int')
        en = entry(g); en.set_node_pos(IP(0, 0))
        st = set_self(g, 'Tab', 260, 0); link(en, 'then', st, 'execute'); link(en, 'Index', st, 'Tab')
        e0 = node(g, find_tid(g, 'Equal(==)', 'Utilities|Operators|Equal(==)'), 260, 300); link(en, 'Index', e0, 'A'); setv(e0, 'B', '0')
        e1 = node(g, find_tid(g, 'Equal(==)', 'Utilities|Operators|Equal(==)'), 260, 420); link(en, 'Index', e1, 'A'); setv(e1, 'B', '1')
        n0 = node(g, find_tid(g, 'NOTBoolean', 'Math|Boolean|NOTBoolean'), 480, 300); link(e0, 'ReturnValue', n0, 'A')
        n1 = node(g, find_tid(g, 'NOTBoolean', 'Math|Boolean|NOTBoolean'), 480, 420); link(e1, 'ReturnValue', n1, 'A')
        is0, is1, not0, not1 = opin(e0, 'ReturnValue'), opin(e1, 'ReturnValue'), opin(n0, 'ReturnValue'), opin(n1, 'ReturnValue')
        vis_chain(g, st, 'then', [('PanelBgStory', is0, VIS_ON), ('StoryContent', is0, VIS_ON), ('TabStoryOn', is0, VIS_ON), ('TabStoryOff', not0, VIS_ON),
                                  ('PanelBgTrain', is1, VIS_ON), ('TrainContent', is1, VIS_ON), ('TabTrainOn', is1, VIS_ON), ('TabTrainOff', not1, VIS_ON)], 560, 0)
        BT.compile_blueprint(w)
        g = BT.get_graph(w, 'EventGraph')
        cst = node(g, find_tid(g, 'EventConstruct', 'UserInterface|EventConstruct', ['Pre']), 0, 0)
        gst = get_self(g, 'StartTab', 260, 160)
        c0 = node(g, find_tid(g, 'SetTab', 'CallFunction|SetTab'), 300, 0); link(cst, 'then', c0, 'execute'); link(gst, 'StartTab', c0, 'Index')
        for i, (btn, idx) in enumerate([('Btn_TabStory', '0'), ('Btn_TabTraining', '1')]):
            y = 300 + i * 220
            e = on_click(w, g, btn, 0, y)
            c = node(g, find_tid(g, 'SetTab', 'CallFunction|SetTab'), 360, y); link(e, 'then', c, 'execute'); setv(c, 'Index', idx)
        y = 800
        e = on_click(w, g, 'Btn_Continue', 0, y)
        ol = node(g, find_tid(g, 'OpenLevel(byName)', 'OpenLevel(byName)'), 360, y); link(e, 'then', ol, 'execute'); setv(ol, 'LevelName', 'L_MainStage')
        for i, (btn, scr) in enumerate([('Btn_ChapterSelect', 'WBP_ChapterSelect'), ('Btn_TrainPlay', 'WBP_TrainingSetup'), ('Btn_Locker', 'WBP_Locker')]):
            y = 1100 + i * 420
            e = on_click(w, g, btn, 0, y); go_screen(g, e, scr, 360, y)
        compile_save(w, path)
        L('WBP_Home done', 'vars', var_names(w))
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
