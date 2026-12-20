# build_boss44.py - boss step 4-4: box -> part -> pickup -> throw -> stun (2026-11-22, HANDOFF.md 14-21)
# Editor Python, not during Play. Steps (P['steps']), each re-runnable:
#   'item'  : /Game/_Jelly/UI/WBP_BossItem (item slot top-left: rounded slot + gold gear icon + "부품 획득!" text, ShowGot / UseItem with Tick pop & shrink)
#   'comps' : BP_BossArena components PartMesh (gold gear, scale 0.15) + PartLight, BurstBox, BoxFlash, BoxSmoke (NS_Steam), Star0..2 (dizzy stars) - all hidden
#   'vars'  : BP_BossArena variables for 4-4 + class defaults (ThrowLimit 8, StunTime 10, StunPos, PartSpin, PickupAnim, ThrowAnim)
#   'graph' : BP_BossArena functions FindPartBoxes / PartUpdate(Dt) / StunUpdate(Dt) + events StartBoxBurst, BoxBurstFx, PartLanded, StartPickup,
#             ShowItem, StartThrowPhase, DoThrow, PartHit, StunEnd, ThrowFail (EventGraph Y 21600.., re-run clears and rebuilds them)
#   'patch' : LaserEnd -> Delay 1.5 -> StartBoxBurst, BossJumpSquat -> Branch(ThrowReady) -> DoThrow, PlayStand skipped while Picking/Throwing,
#             Event Tick: BunnyPush -> PartUpdate -> StunUpdate (each patch is skipped when already done)
#   'save'  : compile + ErrorMsg check of every node (EventGraph + 3 new functions) -> save BP_BossArena only with 0 errors
#   'sync'  : the open level's BP_BossArena instance <- class defaults ThrowLimit / StunTime / StunPos / PartSpin / PickupAnim / ThrowAnim
#             (only values that differ are written; on 11/22 they were already equal -> nothing changed)
#   Node type ids were checked with claude_tools/bp_node_types_probe.py (other blueprints: 'Class|BPBunny|Say' ..., HANDOFF.md 14-21).
#   Order used on 11/22: item -> comps -> vars -> graph + patch + save (about 3.5 min, the editor freezes meanwhile) -> sync.
#   If a graph step fails, every node it made is deleted again (P['rollback'] = False keeps them for looking).
# Run: py P={'steps':['item']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_boss44.py',encoding='utf-8').read())
# Log 'CLAUDE| B44'
import unreal, json, math, traceback
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['item'])
HB = '/Game/_Jelly/Blueprints'
UIP = '/Game/_Jelly/UI'
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType, _BlueprintCache
def L(*a):
    unreal.log('CLAUDE| B44 ' + ' '.join(str(x) for x in a))
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
UMG = unreal.get_default_object(unreal.UMGToolSet)
IN, OUT = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT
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
def exec_pin(node, out=False):
    # macros like Increment Int name their exec pins ' ' -> find by pin category
    for p in pins(node, OUT if out else IN):
        nm = str(p.get_pin_name()).strip()
        if nm in ('', 'execute', 'exec', 'then'):
            return p
        try:
            if 'exec' in str(p.get_pin_type_display_string()).lower():
                return p
        except Exception:
            pass
    raise RuntimeError('no exec pin on ' + node.get_node_title())
def link(a, an, b, bn):
    pa = a if isinstance(a, unreal.BlueprintGraphPin) else pin(a, an, True)
    pb = b if isinstance(b, unreal.BlueprintGraphPin) else pin(b, bn)
    if not pa.try_create_connection(pb):
        raise RuntimeError('link failed %s.%s -> %s.%s' % (pa.get_owning_node().get_node_title(), pa.get_pin_name(),
                                                           pb.get_owning_node().get_node_title(), pb.get_pin_name()))
def setv(node, name, value):
    value = str(value)
    if value.startswith('/Script/') or value.endswith('_C'):
        unreal.load_class(None, value)          # class pins only take loaded classes
    elif value.startswith('/Game/'):
        unreal.load_object(None, value)         # object pins (textures, anims) only take loaded assets
    p = pin(node, name)
    if not p.set_pin_value(value):
        raise RuntimeError('set failed %s.%s = %s' % (node.get_node_title(), name, value))
    if value.startswith('/') and not str(p.get_pin_value()):
        raise RuntimeError('object pin kept empty %s.%s = %s' % (node.get_node_title(), name, value))
_tid = {}
def find_tid(graph, filt, must=None, avoid=None, ctx=None):
    key = (graph.get_path_name(), filt, must)   # per graph: self functions / variables differ between blueprints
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
MADE = []   # nodes made by this run (deleted again if a graph step fails)
def node(graph, tid, x, y):
    # BT.create_node does not raise when the type does not exist: it logs a warning and gives None
    n = BT.create_node(graph, tid, IP(x, y))
    if n is None:
        raise RuntimeError('could not create node ' + tid)
    MADE.append(n)
    return n
def compile_save(bp, path):
    BT.compile_blueprint(bp)
    EAL.save_asset(path, only_if_is_dirty=False)
def new_bp(name, parent_cls, factory=None):
    path = HB + '/' + name
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path), path, False
    if factory is not None:
        bp = AT.create_asset(name, HB, unreal.Blueprint, factory)
    else:
        bp = BT.create(HB, name, parent_cls.static_class())
    return bp, path, True
def clear_graph(graph, keep_entry=False):
    nodes = list(BT.find_nodes(graph, ''))
    n = 0
    for nd in nodes:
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
def fgraph(bp, name, rebuild):
    # function graph (made if missing); rebuild clears its body but keeps entry/result nodes
    g = BT.add_function_graph(bp, name)
    if rebuild:
        clear_graph(g, keep_entry=True)
    return g
def fparam(g, name, kind, out=False, cls=None):
    # add a function param once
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
def result(g):
    r = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_FunctionResult)]
    return r[0] if r else None
def disp(var):
    # bool variables 'bName' show as 'Name' in node titles (pins keep 'bName')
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
        L('type', kind + var, '->', cand[0])
        return cand[0]
def get_self(g, var, x, y):
    # own variable: 'Variables|Default|GetX' (widget variables of a WBP are 'Variables|<WBP name>|GetX' -> search)
    try:
        return node(g, 'Variables|Default|Get' + disp(var), x, y)
    except (AssertionError, RuntimeError):
        return node(g, self_tid(g, 'Get', var), x, y)
def set_self(g, var, x, y):
    try:
        return node(g, 'Variables|Default|Set' + disp(var), x, y)
    except (AssertionError, RuntimeError):
        return node(g, self_tid(g, 'Set', var), x, y)
def get_ext(g, var, ctx_pin, x, y, cls_tag):
    # variable of another blueprint (target pin 'self' = the object)
    try:
        t = find_tid(g, 'Get' + disp(var), cls_tag)
    except RuntimeError:
        t = find_tid(g, 'Get' + disp(var), None, ['Variables|Default'], ctx=ctx_pin)
    n = node(g, t, x, y)
    link(ctx_pin, None, n, 'self')
    return n
def set_ext(g, var, ctx_pin, x, y, cls_tag):
    try:
        t = find_tid(g, 'Set' + disp(var), cls_tag)
    except RuntimeError:
        t = find_tid(g, 'Set' + disp(var), None, ['Variables|Default'], ctx=ctx_pin)
    n = node(g, t, x, y)
    link(ctx_pin, None, n, 'self')
    return n
def call(g, fname, must, x, y):
    return node(g, find_tid(g, fname, must), x, y)
# ---------------- UMG helpers (from build_home_ui.py, design px 1920x1080) ----------------
VIS_HTI = unreal.SlateVisibility.HIT_TEST_INVISIBLE
VIS_SHTI = unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE
VIS_COL = unreal.SlateVisibility.COLLAPSED
def V2S(x, y):
    v = unreal.DeprecateSlateVector2D()
    try:
        v.set_editor_property('x', float(x)); v.set_editor_property('y', float(y))
    except Exception:
        v.import_text('(X=%f,Y=%f)' % (float(x), float(y)))
    return v
def lin(c):
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    a = c[3] if len(c) > 3 else 1.0
    return unreal.LinearColor(f(c[0]), f(c[1]), f(c[2]), float(a))
def scol(c):
    sc = unreal.SlateColor(); sc.set_editor_property('specified_color', lin(c)); return sc
def rounded_brush(fill, outline=None, ow=1.5, r=12):
    b = unreal.SlateBrush()
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX)
    b.set_editor_property('tint_color', scol(fill))
    o = unreal.SlateBrushOutlineSettings()
    o.set_editor_property('corner_radii', unreal.Vector4(r, r, r, r))
    o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS)
    if outline:
        o.set_editor_property('color', scol(outline)); o.set_editor_property('width', float(ow))
    else:
        o.set_editor_property('color', scol((0, 0, 0, 0.0))); o.set_editor_property('width', 0.0)
    b.set_editor_property('outline_settings', o)
    return b
def image_brush(t, size):
    b = unreal.SlateBrush()
    b.set_editor_property('resource_object', t)
    b.set_editor_property('image_size', V2S(size[0], size[1]))
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE)
    b.set_editor_property('tint_color', scol((255, 255, 255, 1.0)))
    return b
def anchor_data(off, amin, amax, align):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(*amin)); an.set_editor_property('maximum', unreal.Vector2D(*amax))
    ad.set_editor_property('anchors', an)
    ad.set_editor_property('alignment', unreal.Vector2D(*align))
    return ad
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
def wbp_widgets(wbp):
    W = {}
    res = UMG.call_method('GetWidgets', (wbp,))
    for info in res.get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w
    return W
def slot_canvas(w, off, amin=(0, 0), amax=(0, 0), align=(0, 0), auto=False):
    sl = w.get_editor_property('slot')
    sl.set_editor_property('layout_data', anchor_data(off, amin, amax, align))
    sl.set_editor_property('auto_size', auto)
ITEM = UIP + '/WBP_BossItem'
ROBOTO = '/Engine/EngineFonts/Roboto.Roboto'
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    # ================= WBP_BossItem =================
    if 'item' in P['steps']:
        if P.get('fresh_item') and EAL.does_asset_exist(ITEM):
            EAL.delete_asset(ITEM); L('item deleted old')
        if EAL.does_asset_exist(ITEM):
            wbp = unreal.load_asset(ITEM)
        else:
            f = unreal.WidgetBlueprintFactory(); f.set_editor_property('parent_class', unreal.UserWidget)
            wbp = AT.create_asset('WBP_BossItem', UIP, unreal.WidgetBlueprint, f)
        W = wbp_widgets(wbp)
        def add(cls, nm, parent):
            if nm in W:
                return W[nm]
            info = UMG.call_method('AddWidget', (wbp, cls, nm, parent, -1))
            w = as_obj(info.get_editor_property('widget'))
            if w is None:
                raise RuntimeError('AddWidget failed ' + nm)
            W[nm] = w
            return w
        root = add(unreal.CanvasPanel, 'Root', None)
        item = add(unreal.CanvasPanel, 'ItemRoot', root)
        slot_canvas(item, (40, 168, 128, 128))
        item.set_editor_property('visibility', VIS_COL)
        bg = add(unreal.Image, 'SlotBG', item)
        bg.set_editor_property('brush', rounded_brush((14, 22, 44, 0.92), (255, 160, 48, 1.0), 4.0, 24))
        bg.set_editor_property('visibility', VIS_HTI)
        slot_canvas(bg, (0, 0, 0, 0), (0, 0), (1, 1))
        inner = add(unreal.Image, 'SlotInner', item)
        inner.set_editor_property('brush', rounded_brush((44, 64, 112, 0.55), None, 0, 17))
        inner.set_editor_property('visibility', VIS_HTI)
        slot_canvas(inner, (8, 8, 8, 8), (0, 0), (1, 1))
        icon = add(unreal.Image, 'Icon', item)
        icon.set_editor_property('brush', image_brush(unreal.load_asset(UIP + '/Textures/T_UI_Item_Gear'), (104, 104)))
        icon.set_editor_property('visibility', VIS_HTI)
        slot_canvas(icon, (0, 0, 104, 104), (0.5, 0.5), (0.5, 0.5), (0.5, 0.5))
        got = add(unreal.TextBlock, 'GotText', root)
        got.set_editor_property('text', '부품 획득!')
        fi = unreal.SlateFontInfo()
        fi.set_editor_property('font_object', unreal.load_asset(ROBOTO)); fi.set_editor_property('typeface_font_name', 'Bold')
        fi.set_editor_property('size', 34.0)
        ol = unreal.FontOutlineSettings(); ol.set_editor_property('outline_size', 3); ol.set_editor_property('outline_color', lin((48, 20, 0, 1.0)))
        fi.set_editor_property('outline_settings', ol)
        got.set_editor_property('font', fi)
        got.set_editor_property('color_and_opacity', scol((255, 214, 64, 1.0)))
        got.set_editor_property('shadow_offset', unreal.Vector2D(0, 3))
        got.set_editor_property('shadow_color_and_opacity', unreal.LinearColor(0, 0, 0, 0.55))
        got.set_editor_property('visibility', VIS_COL)
        slot_canvas(got, (186, 232, 0, 0), (0, 0), (0, 0), (0, 0.5), auto=True)
        for nm in ('ItemRoot', 'GotText'):
            UMG.call_method('ToggleWidgetAsVariable', (wbp, W[nm], True))
        unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
        L('item ui', sorted(W.keys()))
        # ---- graph ----
        ensure_var(wbp, 'Mode', 'int'); ensure_var(wbp, 'T', 'float')
        BT.compile_blueprint(wbp)
        SETVIS = 'Widget|SetVisibility'
        def setvis(g, target_var, vis, x, y, prev):
            gv = get_self(g, target_var, x, y + 160)
            n = node(g, find_tid(g, 'SetVisibility', SETVIS), x + 40, y)
            link(prev, None, n, 'execute') if isinstance(prev, unreal.BlueprintGraphPin) else link(prev, 'then', n, 'execute')
            link(gv, target_var, n, 'self'); setv(n, 'InVisibility', vis)
            return n
        def scale_xy(g, target_var, sval_pin, x, y, prev):
            gv = get_self(g, target_var, x, y + 180)
            mv = node(g, find_tid(g, 'MakeVector2D', 'Math|Vector2D|MakeVector2D'), x, y + 300)
            link(sval_pin, None, mv, 'X'); link(sval_pin, None, mv, 'Y')
            n = node(g, find_tid(g, 'SetRenderScale', 'SetRenderScale'), x + 260, y)
            link(prev, 'then', n, 'execute'); link(gv, target_var, n, 'self'); link(mv, 'ReturnValue', n, 'Scale')
            return n
        def op(g, kind, a_pin, b, x, y):
            # promotable operator (Add / Subtract / Multiply / Divide / Less / Greater / Equal): A <- pin, B <- pin or constant
            n = node(g, find_tid(g, kind, 'Utilities|Operators|' + kind), x, y)
            link(a_pin, None, n, 'A')
            if isinstance(b, unreal.BlueprintGraphPin):
                link(b, None, n, 'B')
            else:
                setv(n, 'B', b)
            return n
        g = BT.get_graph(wbp, 'EventGraph')
        L('item graph cleared', clear_graph(g))
        # Event Construct ▷ ItemRoot Collapsed ▷ GotText Collapsed ▷ Mode = 0
        ec = node(g, find_tid(g, 'EventConstruct', 'AddEvent|UserInterface|EventConstruct'), 0, 0)
        s1 = setvis(g, 'ItemRoot', 'Collapsed', 300, 0, ec)
        s2 = setvis(g, 'GotText', 'Collapsed', 640, 0, s1)
        sm = set_self(g, 'Mode', 980, 0); link(s2, 'then', sm, 'execute'); setv(sm, 'Mode', '0')
        # Event Tick
        y = 600
        tk = node(g, find_tid(g, 'EventTick', 'AddEvent|UserInterface|EventTick'), 0, y)
        gmode = get_self(g, 'Mode', 0, y + 260)
        eq1 = op(g, 'Equal', opin(gmode, 'Mode'), '1', 200, y + 260)
        br1 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 420, y)
        link(tk, 'then', br1, 'execute'); link(eq1, 'ReturnValue', br1, 'Condition')
        # -- pop in (Mode 1): T += dt; scale = T<0.16 ? T*7.8125 : 1.25 - 0.25*clamp((T-0.16)*7.14,0,1); text fades out 1.35..1.75 s
        gt = get_self(g, 'T', 640, y + 260)
        addt = op(g, 'Add', opin(gt, 'T'), pin(tk, 'InDeltaTime', True), 820, y + 260)
        st = set_self(g, 'T', 700, y); link(br1, 'then', st, 'execute'); link(addt, 'ReturnValue', st, 'T')
        tnow = opin(st, 'Output_Get')
        m1 = op(g, 'Multiply', tnow, '7.8125', 960, y + 420)
        sub1 = op(g, 'Subtract', tnow, '0.16', 960, y + 560)
        m2 = op(g, 'Multiply', pin(sub1, 'ReturnValue', True), '7.142857', 1160, y + 560)
        cl = node(g, find_tid(g, 'Clamp(float)', 'Math|Float|Clamp'), 1360, y + 560)
        link(m2, 'ReturnValue', cl, 'Value'); setv(cl, 'Min', '0.0'); setv(cl, 'Max', '1.0')
        m3 = op(g, 'Multiply', pin(cl, 'ReturnValue', True), '0.25', 1560, y + 560)
        # 1.25 - m3 = (m3 * -1) + 1.25
        neg = op(g, 'Multiply', pin(m3, 'ReturnValue', True), '-1.0', 1760, y + 700)
        plus = op(g, 'Add', pin(neg, 'ReturnValue', True), '1.25', 1960, y + 700)
        lt = op(g, 'Less', tnow, '0.16', 1960, y + 420)
        sel = node(g, find_tid(g, 'SelectFloat', 'Math|Float|SelectFloat'), 2160, y + 420)
        link(m1, 'ReturnValue', sel, 'A'); link(plus, 'ReturnValue', sel, 'B'); link(lt, 'ReturnValue', sel, 'bPickA')
        sc1 = scale_xy(g, 'ItemRoot', pin(sel, 'ReturnValue', True), 2400, y, st)
        # text opacity = clamp((1.75 - T) * 2.5, 0, 1)
        negT = op(g, 'Multiply', tnow, '-2.5', 2700, y + 420)
        addo = op(g, 'Add', pin(negT, 'ReturnValue', True), '4.375', 2900, y + 420)
        clo = node(g, find_tid(g, 'Clamp(float)', 'Math|Float|Clamp'), 3100, y + 420)
        link(addo, 'ReturnValue', clo, 'Value'); setv(clo, 'Min', '0.0'); setv(clo, 'Max', '1.0')
        ggot = get_self(g, 'GotText', 3100, y + 220)
        so = node(g, find_tid(g, 'SetRenderOpacity', 'SetRenderOpacity'), 3360, y)
        link(sc1, 'then', so, 'execute'); link(ggot, 'GotText', so, 'self'); link(clo, 'ReturnValue', so, 'InOpacity')
        gt2 = op(g, 'Greater', tnow, '1.75', 3600, y + 260)
        br2 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 3700, y)
        link(so, 'then', br2, 'execute'); link(gt2, 'ReturnValue', br2, 'Condition')
        s3 = setvis(g, 'GotText', 'Collapsed', 3960, y, br2)
        sm2 = set_self(g, 'Mode', 4300, y); link(s3, 'then', sm2, 'execute'); setv(sm2, 'Mode', '2')
        # -- shrink (Mode 3): T += dt; scale = max(0, 1 - T*4.5); T > 0.22 -> collapsed, Mode 0
        y2 = y + 1100
        gmode2 = get_self(g, 'Mode', 420, y2 + 200)
        eq3 = op(g, 'Equal', opin(gmode2, 'Mode'), '3', 600, y2 + 200)
        br3 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 700, y2)
        link(br1, 'else', br3, 'execute'); link(eq3, 'ReturnValue', br3, 'Condition')
        gt3 = get_self(g, 'T', 900, y2 + 260)
        addt3 = op(g, 'Add', opin(gt3, 'T'), pin(tk, 'InDeltaTime', True), 1060, y2 + 260)
        st3 = set_self(g, 'T', 1000, y2); link(br3, 'then', st3, 'execute'); link(addt3, 'ReturnValue', st3, 'T')
        t3 = opin(st3, 'Output_Get')
        mm = op(g, 'Multiply', t3, '-4.5', 1240, y2 + 420)
        aa = op(g, 'Add', pin(mm, 'ReturnValue', True), '1.0', 1440, y2 + 420)
        mx = node(g, find_tid(g, 'Max(float)', 'Math|Float|Max'), 1640, y2 + 420)
        link(aa, 'ReturnValue', mx, 'A'); setv(mx, 'B', '0.0')
        sc3 = scale_xy(g, 'ItemRoot', pin(mx, 'ReturnValue', True), 1900, y2, st3)
        gt4 = op(g, 'Greater', t3, '0.22', 2200, y2 + 260)
        br4 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 2300, y2)
        link(sc3, 'then', br4, 'execute'); link(gt4, 'ReturnValue', br4, 'Condition')
        s4 = setvis(g, 'ItemRoot', 'Collapsed', 2560, y2, br4)
        sm4 = set_self(g, 'Mode', 2900, y2); link(s4, 'then', sm4, 'execute'); setv(sm4, 'Mode', '0')
        # function ShowGot: Mode 1, T 0, scale 1 (Tick makes it pop from 0 in the same frame; if the widget does not tick
        # - e.g. editor window minimized - it still shows at full size), ItemRoot visible, GotText opacity 1 + visible
        g2 = fgraph(wbp, 'ShowGot', True)
        en = entry(g2); en.set_node_pos(IP(0, 0))
        a1 = set_self(g2, 'Mode', 260, 0); link(en, 'then', a1, 'execute'); setv(a1, 'Mode', '1')
        a2 = set_self(g2, 'T', 520, 0); link(a1, 'then', a2, 'execute'); setv(a2, 'T', '0.0')
        gv = get_self(g2, 'ItemRoot', 780, 200)
        mv = node(g2, find_tid(g2, 'MakeVector2D', 'Math|Vector2D|MakeVector2D'), 780, 320); setv(mv, 'X', '1.0'); setv(mv, 'Y', '1.0')
        rs = node(g2, find_tid(g2, 'SetRenderScale', 'SetRenderScale'), 1000, 0)
        link(a2, 'then', rs, 'execute'); link(gv, 'ItemRoot', rs, 'self'); link(mv, 'ReturnValue', rs, 'Scale')
        v1 = setvis(g2, 'ItemRoot', 'SelfHitTestInvisible', 1300, 0, rs)
        gg = get_self(g2, 'GotText', 1640, 200)
        ro = node(g2, find_tid(g2, 'SetRenderOpacity', 'SetRenderOpacity'), 1680, 0)
        link(v1, 'then', ro, 'execute'); link(gg, 'GotText', ro, 'self'); setv(ro, 'InOpacity', '1.0')
        setvis(g2, 'GotText', 'HitTestInvisible', 1960, 0, ro)
        # function UseItem: Mode 3, T 0 (Tick shrinks it away)
        g3 = fgraph(wbp, 'UseItem', True)
        en3 = entry(g3); en3.set_node_pos(IP(0, 0))
        b1 = set_self(g3, 'Mode', 260, 0); link(en3, 'then', b1, 'execute'); setv(b1, 'Mode', '3')
        b2 = set_self(g3, 'T', 520, 0); link(b1, 'then', b2, 'execute'); setv(b2, 'T', '0.0')
        BT.compile_blueprint(wbp)
        EAL.save_asset(ITEM, only_if_is_dirty=False)
        L('WBP_BossItem done', var_names(wbp))
    # ================= BP_BossArena components =================
    ARENA = HB + '/BP_BossArena'
    if 'comps' in P['steps']:
        sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        lib = unreal.SubobjectDataBlueprintFunctionLibrary
        bp = unreal.load_asset(ARENA)
        def handles():
            have = {}
            for h in sds.k2_gather_subobject_data_for_blueprint(bp):
                have[str(lib.get_variable_name(lib.get_data(h)))] = h
            return have
        have = handles()
        def comp(name, cls, parent):
            h = have.get(name)
            if h is None:
                h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=have[parent], new_class=cls, blueprint_context=bp))
                sds.rename_subobject(h, unreal.Text(name))
                have[name] = h
                L('comp added', name, 'fail:', fail)
            return lib.get_object(lib.get_data(h))
        def basic(c, vis=False):
            c.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
            c.set_editor_property('visible', vis)
            if isinstance(c, unreal.PrimitiveComponent):
                c.set_collision_profile_name('NoCollision')
                c.set_editor_property('generate_overlap_events', False)
        pm = comp('PartMesh', unreal.StaticMeshComponent, 'DefaultSceneRoot'); basic(pm)
        pm.set_editor_property('static_mesh', unreal.load_asset('/Game/_Jelly/Props/gear/StaticMeshes/gear'))
        pm.set_editor_property('override_materials', [unreal.load_asset('/Game/_Jelly/FX/M_Boss_Part')])
        pm.set_editor_property('cast_shadow', True)
        pm.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 300.0))
        pm.set_editor_property('relative_scale3d', unreal.Vector(0.15, 0.15, 0.15))   # 0.115 was hard to see from Cam_Boss (11/22 Play test)
        pl = comp('PartLight', unreal.PointLightComponent, 'PartMesh'); basic(pl)
        pl.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
        pl.set_editor_property('intensity', 60.0)
        pl.set_editor_property('attenuation_radius', 260.0)
        pl.set_editor_property('light_color', unreal.Color(r=255, g=190, b=90, a=255))   # keywords: unreal.Color's positional order is B, G, R, A
        pl.set_editor_property('cast_shadows', False)
        pl.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 0.0))
        bb = comp('BurstBox', unreal.StaticMeshComponent, 'DefaultSceneRoot'); basic(bb)
        bb.set_editor_property('static_mesh', unreal.load_asset('/Game/_Jelly/Props/Windup_Parts_Box_Set/StaticMeshes/Windup_Parts_Box_Set'))
        bb.set_editor_property('cast_shadow', False)
        bb.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 300.0))
        bf = comp('BoxFlash', unreal.PointLightComponent, 'DefaultSceneRoot'); basic(bf)
        bf.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
        bf.set_editor_property('intensity', 3000.0)
        bf.set_editor_property('attenuation_radius', 1500.0)
        bf.set_editor_property('light_color', unreal.Color(r=255, g=150, b=60, a=255))
        bf.set_editor_property('cast_shadows', False)
        bf.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 300.0))
        sm = comp('BoxSmoke', unreal.NiagaraComponent, 'DefaultSceneRoot')
        sm.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
        sm.set_asset(unreal.load_asset('/Game/_Jelly/FX/NS_Steam'))
        sm.set_editor_property('auto_activate', False)
        sm.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 300.0))
        sm.set_editor_property('relative_scale3d', unreal.Vector(1.5, 1.5, 1.5))
        for i in range(3):
            st = comp('Star%d' % i, unreal.StaticMeshComponent, 'DefaultSceneRoot'); basic(st)
            st.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Plane.Plane'))
            st.set_editor_property('override_materials', [unreal.load_asset('/Game/_Jelly/FX/M_FX_DizzyStar')])
            st.set_editor_property('cast_shadow', False)
            st.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 300.0))
            st.set_editor_property('relative_rotation', unreal.Rotator(roll=0.0, pitch=90.0, yaw=0.0))
            st.set_editor_property('relative_scale3d', unreal.Vector(0.7, 0.7, 0.7))
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        L('comps', sorted(handles().keys()))
    # ================= BP_BossArena variables =================
    if 'vars' in P['steps']:
        bp = unreal.load_asset(ARENA)
        VARS = [('PartMode', 'int'), ('PartT', 'float'), ('PartFrom', 'vector'), ('PartTo', 'vector'), ('PartArcH', 'float'), ('PartFlyTime', 'float'),
                ('PartSpin', 'float'), ('PartCount', 'int'), ('Picking', 'bool'), ('Throwing', 'bool'), ('ThrowReady', 'bool'), ('ThrowT', 'float'),
                ('ThrowLimit', 'float'), ('Stunned', 'bool'), ('StunMode', 'int'), ('StunT', 'float'), ('StunTime', 'float'), ('StunPos', 'vector'),
                ('ThrowHits', 'int'), ('ThrowFails', 'int')]
        for nm, kind in VARS:
            if nm not in var_names(bp):
                BT.add_variable(bp, nm, 'Vector' if kind == 'vector' else kind, None, None)
        for nm, cls in [('BoxL', unreal.Actor), ('BoxR', unreal.Actor), ('CurBox', unreal.Actor), ('PickupAnim', unreal.AnimSequence), ('ThrowAnim', unreal.AnimSequence)]:
            if nm not in var_names(bp):
                BT.add_object_variable(bp, nm, cls.static_class(), None, None)
        if 'ItemWidget' not in var_names(bp):
            BT.add_object_variable(bp, 'ItemWidget', unreal.load_class(None, ITEM + '.WBP_BossItem_C'), None, None)
        for nm in ('ThrowLimit', 'StunTime', 'StunPos', 'PartSpin', 'PickupAnim', 'ThrowAnim'):
            BT.set_variable_instance_editable(bp, nm, True)
        BT.compile_blueprint(bp)
        cdo = unreal.get_default_object(unreal.load_class(None, ARENA + '.BP_BossArena_C'))
        cdo.set_editor_property('ThrowLimit', 8.0)
        cdo.set_editor_property('StunTime', 10.0)
        cdo.set_editor_property('StunPos', unreal.Vector(51100.0, 0.0, 560.0))
        cdo.set_editor_property('PartSpin', 540.0)
        cdo.set_editor_property('PickupAnim', unreal.load_asset('/Game/_SourceArt/bunny_v3/Anims/Boss_PickUp_V3'))
        cdo.set_editor_property('ThrowAnim', unreal.load_asset('/Game/_SourceArt/bunny_v3/Anims/Boss_Throw_V3'))
        BT.compile_blueprint(bp)
        EAL.save_asset(ARENA, only_if_is_dirty=False)
        L('vars', [n for n in var_names(bp) if n not in ('BossCam',)][-30:])
        L('cdo', cdo.get_editor_property('ThrowLimit'), cdo.get_editor_property('StunTime'), cdo.get_editor_property('StunPos'), cdo.get_editor_property('PickupAnim'))
    # ================= BP_BossArena graph (4-4): helpers =================
    ARENA_CLS = ARENA + '.BP_BossArena_C'
    TID = {
        'Branch': 'Utilities|FlowControl|Branch', 'IsValid': 'Utilities|IsValid', 'Delay': 'Utilities|FlowControl|Delay',
        'ForEach': 'Utilities|Array|ForEachLoop',
        'Add': 'Utilities|Operators|Add', 'Sub': 'Utilities|Operators|Subtract', 'Mul': 'Utilities|Operators|Multiply',
        'Div': 'Utilities|Operators|Divide', 'Eq': 'Utilities|Operators|Equal(==)', 'Lt': 'Utilities|Operators|Less(<)',
        'Ge': 'Utilities|Operators|GreaterEqual(>=)',
        'Or': 'Math|Boolean|ORBoolean', 'And': 'Math|Boolean|ANDBoolean', 'Not': 'Math|Boolean|NOTBoolean',
        'Sin': 'Math|Trig|Sin(Radians)', 'Cos': 'Math|Trig|Cos(Radians)', 'FMin': 'Math|Float|Min(Float)',
        'MakeVec': 'Math|Vector|MakeVector', 'SelVec': 'Math|Vector|SelectVector', 'VLerp': 'Math|Vector|Lerp(Vector)',
        'VLen': 'Math|Vector|VectorLength', 'Dist': 'Math|Vector|Distance(Vector)', 'RotZ': 'Math|Rotator|MakeRotfromZ',
        'MakeXf': 'Math|Transform|MakeTransform', 'MakeRot': 'Math|Rotator|MakeRotator', 'BreakRot': 'Math|Rotator|BreakRotator',
        'LookAt': 'Math|Rotator|FindLookatRotation',
        'ALoc': 'Transformation|GetActorLocation', 'AFwd': 'Transformation|GetActorForwardVector', 'AXf': 'Transformation|GetActorTransform',
        'AScale': 'Transformation|GetActorScale3D', 'AHide': 'Rendering|SetActorHiddenInGame', 'ACol': 'Collision|SetActorEnableCollision',
        'ASetLR': 'Transformation|SetActorLocationAndRotation', 'AllOf': 'Actor|GetAllActorsOfClass',
        'CSetXf': 'Transformation|SetWorldTransform', 'CSetLoc': 'Transformation|SetWorldLocation', 'CSetScale': 'Transformation|SetWorldScale3D',
        'CVis': 'Rendering|SetVisibility', 'Act': 'Components|Activation|Activate', 'Deact': 'Components|Activation|Deactivate',
        'CRotL': 'Transformation|AddLocalRotation', 'CLoc': 'Transformation|GetWorldLocation',
        'Attach': 'Transformation|AttachComponentToComponent', 'Detach': 'Transformation|DetachFromComponent', 'MoveTo': 'Components|MoveComponentTo',
        'PlayAnim': 'Components|Animation|PlayAnimation', 'SetPos': 'Components|Animation|SetPosition', 'SetRate': 'Components|Animation|SetPlayRate',
        'Shake': 'Camera|PlayWorldCameraShake', 'PC': 'Game|GetPlayerController', 'CreateW': 'UserInterface|CreateWidget',
        'AddVP': 'UserInterface|Viewport|AddtoViewport',
        'Say': 'Class|BPBunny|Say', 'Lane': 'Class|BPBunny|GetCurrentLane', 'BMesh': 'Class|BPBunny|GetSkeletalMesh',
        'Talk': 'Class|BPDrone|Talk', 'Eyes': 'Class|BPDrone|SetEyes', 'Rotor': 'Class|BPDrone|SetRotorBoost',
        'Glow': 'Class|BPDrone|SetEyeGlowNow', 'DRoot': 'Class|BPDrone|GetDefaultSceneRoot',
        'SubW': 'Class|BPPlayer|GetSubtitleWidget', 'Card': 'Class|WBPSubtitle|ShowActionCard', 'StopTB': 'Class|WBPSubtitle|StopTimeBar',
        'StartTB': 'Class|WBPSubtitle|StartTimeBar', 'Result': 'Class|WBPSubtitle|ShowResult',
        'ShowGot': 'Class|WBPBossItem|ShowGot', 'UseItem': 'Class|WBPBossItem|UseItem'}
    SHAKE = '/Game/_Jelly/FX/CS_DroneThreat.CS_DroneThreat_C'
    TEX = UIP + '/Textures/Tutorial/'   # card pictures T_UI_Oblique_Tile_Long / T_UI_Squat_Tile_Long
    FUNCS = ['FindPartBoxes', 'PartUpdate', 'StunUpdate']
    EVS = ['StartBoxBurst', 'BoxBurstFx', 'PartLanded', 'StartPickup', 'ShowItem', 'StartThrowPhase', 'DoThrow', 'PartHit', 'StunEnd', 'ThrowFail']
    EV_Y0, EV_DY = 21600, 1500
    def T(g, key, x, y):
        return node(g, TID.get(key, key), x, y)
    def dpin(n):
        # the one data output of a getter / pure node
        for p in pins(n, OUT):
            if 'exec' not in str(p.get_pin_type_display_string()).lower():
                return p
        raise RuntimeError('no data out on ' + n.get_node_title())
    def put(n, pname, v):
        if isinstance(v, unreal.BlueprintGraphPin):
            link(v, None, n, pname)
        elif v is not None:
            setv(n, pname, v)
    def EX(a, b, apin=None, bpin=None):
        # white exec wire a.(apin or its exec out) -> b.(bpin or its exec in)
        pa = pin(a, apin, True) if apin else exec_pin(a, True)
        pb = pin(b, bpin) if bpin else exec_pin(b)
        if not pa.try_create_connection(pb):
            raise RuntimeError('exec link failed %s.%s -> %s.%s' % (a.get_node_title(), pa.get_pin_name(), b.get_node_title(), pb.get_pin_name()))
        return b
    def G(g, var, x, y):
        return dpin(get_self(g, var, x, y))
    def S(g, prev, var, val, x, y, apin=None):
        n = set_self(g, var, x, y)
        EX(prev, n, apin)
        put(n, var, val)
        return n
    def OP(g, kind, a, b, x, y):
        n = T(g, kind, x, y)
        link(a, None, n, 'A')
        put(n, 'B', b)
        return pin(n, 'ReturnValue', True)
    def F1(g, kind, a, x, y):
        n = T(g, kind, x, y)
        put(n, 'A', a)
        return pin(n, 'ReturnValue', True)
    def MV(g, x, y, vx='0.0', vy='0.0', vz='0.0'):
        n = T(g, 'MakeVec', x, y)
        put(n, 'X', vx); put(n, 'Y', vy); put(n, 'Z', vz)
        return pin(n, 'ReturnValue', True)
    def MR(g, x, y, roll=None, pitch=None, yaw=None):
        n = T(g, 'MakeRot', x, y)
        put(n, 'Roll', roll); put(n, 'Pitch', pitch); put(n, 'Yaw', yaw)
        return pin(n, 'ReturnValue', True)
    def EXT(g, key, obj, x, y):
        # function / variable node of another object: Target (self) <- obj
        n = T(g, key, x, y)
        link(obj, None, n, 'self')
        return n
    def BUN(g, x, y):
        return G(g, 'Bunny', x, y)
    def DRN(g, x, y):
        return G(g, 'Drone', x, y)
    def CALL(g, prev, name, x, y, apin=None):
        n = node(g, 'CallFunction|' + name, x, y)
        if prev is not None:
            EX(prev, n, apin)
        return n
    def say(g, prev, line, secs, x, y, apin=None):
        n = EXT(g, 'Say', BUN(g, x, y + 200), x + 200, y)
        EX(prev, n, apin); setv(n, 'Line', line); setv(n, 'Duration', secs)
        return n
    def talk(g, prev, line, secs, x, y, apin=None):
        n = EXT(g, 'Talk', DRN(g, x, y + 200), x + 200, y)
        EX(prev, n, apin); setv(n, 'Line', line); setv(n, 'Duration', secs)
        return n
    def rotor(g, prev, val, x, y, apin=None):
        n = EXT(g, 'Rotor', DRN(g, x, y + 200), x + 200, y)
        EX(prev, n, apin); put(n, 'RotorBoost', val)
        return n
    def sub_call(g, prev, key, x, y, apin=None):
        sw = dpin(EXT(g, 'SubW', G(g, 'PlayerRef', x, y + 200), x + 180, y + 200))
        n = EXT(g, key, sw, x + 420, y)
        EX(prev, n, apin)
        return n
    def bmesh(g, x, y):
        return dpin(EXT(g, 'BMesh', BUN(g, x, y), x + 180, y))
    def vis(g, prev, comp, on, x, y, prop=False, apin=None):
        n = EXT(g, 'CVis', G(g, comp, x, y + 200), x + 200, y)
        EX(prev, n, apin); setv(n, 'bNewVisibility', 'true' if on else 'false')
        if prop:
            setv(n, 'bPropagateToChildren', 'true')
        return n
    def cloc(g, prev, comp, loc, x, y, apin=None):
        n = EXT(g, 'CSetLoc', G(g, comp, x, y + 200), x + 200, y)
        EX(prev, n, apin); put(n, 'NewLocation', loc); setv(n, 'bTeleport', 'true')
        return n
    def move_drone(g, prev, loc, rot, secs, x, y, ease_in=True, ease_out=True, apin=None):
        root = dpin(EXT(g, 'DRoot', DRN(g, x, y + 240), x + 180, y + 240))
        n = T(g, 'MoveTo', x + 420, y)
        EX(prev, n, apin, 'Move')
        link(root, None, n, 'Component'); put(n, 'TargetRelativeLocation', loc); put(n, 'TargetRelativeRotation', rot)
        setv(n, 'bEaseOut', 'true' if ease_out else 'false'); setv(n, 'bEaseIn', 'true' if ease_in else 'false')
        setv(n, 'OverTime', secs); setv(n, 'bForceShortestRotationPath', 'true')
        return n
    def delay(g, prev, secs, x, y, apin=None):
        n = T(g, 'Delay', x, y)
        EX(prev, n, apin); put(n, 'Duration', secs)
        return n
    def shake(g, prev, epi, outer, x, y, apin=None):
        n = T(g, 'Shake', x, y)
        EX(prev, n, apin); setv(n, 'Shake', SHAKE); put(n, 'Epicenter', epi)
        setv(n, 'InnerRadius', '0.0'); setv(n, 'OuterRadius', outer)
        return n
    def smoke_at(g, prev, loc, x, y, apin=None):
        a = cloc(g, prev, 'BoxSmoke', loc, x, y, apin)
        n = EXT(g, 'Act', G(g, 'BoxSmoke', x + 450, y + 200), x + 650, y)
        EX(a, n); setv(n, 'bReset', 'true')
        return n
    def deact(g, prev, comp, x, y, apin=None):
        n = EXT(g, 'Deact', G(g, comp, x, y + 200), x + 200, y)
        EX(prev, n, apin)
        return n
    def aloc(g, obj, x, y):
        return pin(EXT(g, 'ALoc', obj, x, y), 'ReturnValue', True)
    def detach_keep(g, prev, x, y, apin=None):
        n = EXT(g, 'Detach', G(g, 'PartMesh', x, y + 200), x + 200, y)
        EX(prev, n, apin)
        for r in ('LocationRule', 'RotationRule', 'ScaleRule'):
            setv(n, r, 'KeepWorld')
        return n
    def clear_event_tree(ev):
        # everything hanging off an event: exec outputs downstream + data inputs upstream
        seen = set(); stack = [ev]; out = []
        while stack:
            n = stack.pop()
            if n.get_name() in seen:
                continue
            seen.add(n.get_name())
            if n.get_name() != ev.get_name():
                out.append(n)
            for p in n.list_all_pins():
                is_exec = 'exec' in str(p.get_pin_type_display_string()).lower()
                o = p.get_pin_direction() == OUT
                if (o and is_exec) or ((not o) and (not is_exec)):
                    for c in p.list_connected_pins():
                        stack.append(c.get_owning_node())
        for n in out:
            BT.delete_node(n)
        return len(out)
    def node_errors(bp):
        errs = []; total = 0
        for gname in ['EventGraph'] + FUNCS:
            gg = BT.get_graph(bp, gname)
            for n in BT.find_nodes(gg, ''):
                total += 1
                try:
                    js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                    em = json.loads(js).get('ErrorMsg', '') if js else ''
                except Exception as ex:
                    em = 'probe failed %s' % ex
                if em:
                    errs.append([gname, n.get_name(), str(n.get_node_title()), em[:160]])
        return total, errs
    # ================= BP_BossArena graph (4-4): functions + events =================
    if 'graph' in P['steps']:
        bp = unreal.load_asset(ARENA)
        g = BT.get_graph(bp, 'EventGraph')
        if 'BoxRightNext' not in var_names(bp):
            BT.add_variable(bp, 'BoxRightNext', 'bool', None, None)   # false = left box next (default false, no instance sync needed)
        # 1) shells: functions (+ Dt) and custom events, then compile so the call nodes get their pins
        gfb = fgraph(bp, 'FindPartBoxes', True)
        gpu = fgraph(bp, 'PartUpdate', True); fparam(gpu, 'Dt', 'float')
        gsu = fgraph(bp, 'StunUpdate', True); fparam(gsu, 'Dt', 'float')
        EV = {}; Y = {}
        for i, nm in enumerate(EVS):
            Y[nm] = EV_Y0 + i * EV_DY
            e = BT.add_event(bp, nm, IP(0, Y[nm]))
            e.set_node_pos(IP(0, Y[nm]))
            k = clear_event_tree(e)
            if k:
                L('cleared', nm, k)
            EV[nm] = e
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        _BlueprintCache.invalidate(bp)
        # ---------- function FindPartBoxes: the two front part boxes of the arena (found by position, no level edit) ----------
        g2 = gfb; en = entry(g2); en.set_node_pos(IP(0, 0))
        ga = T(g2, 'AllOf', 300, 0); EX(en, ga); setv(ga, 'ActorClass', '/Script/Engine.StaticMeshActor')
        fe = T(g2, 'ForEach', 650, 0); EX(ga, fe); link(ga, 'OutActors', fe, 'Array')
        el = pin(fe, 'Array Element', True)
        bloc = aloc(g2, el, 900, 320)
        d1 = T(g2, 'Dist', 1150, 320); link(bloc, None, d1, 'V1'); put(d1, 'V2', MV(g2, 900, 460, '51254.7', '-826.9', '491.3'))
        b1 = T(g2, 'Branch', 1100, 0); EX(fe, b1, 'LoopBody'); link(OP(g2, 'Lt', pin(d1, 'ReturnValue', True), '150.0', 1350, 320), None, b1, 'Condition')
        S(g2, b1, 'BoxL', el, 1450, -120, 'then')
        d2 = T(g2, 'Dist', 1600, 520); link(bloc, None, d2, 'V1'); put(d2, 'V2', MV(g2, 1400, 660, '51252.6', '813.2', '491.3'))
        b2 = T(g2, 'Branch', 1450, 140); EX(b1, b2, 'else'); link(OP(g2, 'Lt', pin(d2, 'ReturnValue', True), '150.0', 1800, 520), None, b2, 'Condition')
        S(g2, b2, 'BoxR', el, 1750, 140, 'then')
        L('FindPartBoxes built')
        # ---------- function PartUpdate(Dt): part flight / hover / pickup trigger / throw timer ----------
        g3 = gpu; en = entry(g3); en.set_node_pos(IP(0, 0)); dt = pin(en, 'Dt', True)
        pm = G(g3, 'PartMode', 0, 300)
        orf = T(g3, 'Or', 450, 300); link(OP(g3, 'Eq', pm, '1', 220, 260), None, orf, 'A'); link(OP(g3, 'Eq', pm, '5', 220, 400), None, orf, 'B')
        bA = T(g3, 'Branch', 300, 0); EX(en, bA); link(orf, 'ReturnValue', bA, 'Condition')
        #  flying: mode 1 = box -> floor, mode 5 = hand -> drone
        st = S(g3, bA, 'PartT', OP(g3, 'Add', G(g3, 'PartT', 650, 300), OP(g3, 'Div', dt, G(g3, 'PartFlyTime', 650, 560), 850, 480), 1050, 360), 650, 0, 'then')
        t = pin(st, 'Output_Get', True)
        mn = T(g3, 'FMin', 1000, 700); link(t, None, mn, 'A'); setv(mn, 'B', '1.0'); al = pin(mn, 'ReturnValue', True)
        dtg = OP(g3, 'Add', aloc(g3, DRN(g3, 1000, 900), 1200, 900), MV(g3, 1200, 1020, '-120.0', '0.0', '-30.0'), 1420, 900)
        sv = T(g3, 'SelVec', 1650, 820); link(dtg, None, sv, 'A'); link(G(g3, 'PartTo', 1420, 780), None, sv, 'B')
        link(OP(g3, 'Eq', G(g3, 'PartMode', 1250, 1180), '5', 1450, 1180), None, sv, 'bPickA')
        lp = T(g3, 'VLerp', 1900, 620); link(G(g3, 'PartFrom', 1650, 620), None, lp, 'A'); link(sv, 'ReturnValue', lp, 'B'); link(al, None, lp, 'Alpha')
        s1 = OP(g3, 'Sub', al, OP(g3, 'Mul', al, al, 1250, 1350), 1450, 1350)
        h2 = OP(g3, 'Mul', OP(g3, 'Mul', s1, G(g3, 'PartArcH', 1450, 1480), 1650, 1350), '4.0', 1850, 1350)
        nl = OP(g3, 'Add', pin(lp, 'ReturnValue', True), MV(g3, 2050, 1350, '0.0', '0.0', h2), 2250, 700)
        sl = cloc(g3, st, 'PartMesh', nl, 2200, 0)
        spn = OP(g3, 'Mul', G(g3, 'PartSpin', 2650, 400), dt, 2850, 400)
        ar = EXT(g3, 'CRotL', G(g3, 'PartMesh', 2700, 200), 2900, 0); EX(sl, ar)
        link(MR(g3, 3100, 400, roll=spn, yaw=OP(g3, 'Mul', spn, '0.5', 2900, 560)), None, ar, 'DeltaRotation')
        bB = T(g3, 'Branch', 3300, 0); EX(ar, bB); link(OP(g3, 'Ge', t, '1.0', 3150, 260), None, bB, 'Condition')
        bC = T(g3, 'Branch', 3550, 0); EX(bB, bC, 'then'); link(OP(g3, 'Eq', G(g3, 'PartMode', 3350, 300), '5', 3550, 300), None, bC, 'Condition')
        CALL(g3, bC, 'PartHit', 3850, -120, 'then')
        CALL(g3, bC, 'PartLanded', 3850, 120, 'else')
        #  on the floor (mode 2): hover + turn, pick up when the bunny stands still in the middle lane, gone after 15 s
        y2 = 1900
        bD = T(g3, 'Branch', 600, y2); EX(bA, bD, 'else'); link(OP(g3, 'Eq', G(g3, 'PartMode', 380, y2 + 300), '2', 580, y2 + 300), None, bD, 'Condition')
        st2 = S(g3, bD, 'PartT', OP(g3, 'Add', G(g3, 'PartT', 850, y2 + 300), dt, 1050, y2 + 300), 900, y2, 'then')
        t2 = pin(st2, 'Output_Get', True)
        hz = OP(g3, 'Add', OP(g3, 'Mul', F1(g3, 'Sin', OP(g3, 'Sub', OP(g3, 'Mul', t2, '3.0', 1200, y2 + 480), '1.5708', 1400, y2 + 480), 1600, y2 + 480), '7.0', 1800, y2 + 480), '7.0', 2000, y2 + 480)
        hl = OP(g3, 'Add', G(g3, 'PartTo', 2000, y2 + 340), MV(g3, 2200, y2 + 480, '0.0', '0.0', hz), 2400, y2 + 380)
        sl2 = cloc(g3, st2, 'PartMesh', hl, 1300, y2)
        ar2 = EXT(g3, 'CRotL', G(g3, 'PartMesh', 1750, y2 + 200), 1950, y2); EX(sl2, ar2)
        link(MR(g3, 2400, y2 + 640, yaw=OP(g3, 'Mul', dt, '140.0', 2200, y2 + 640)), None, ar2, 'DeltaRotation')
        l0 = OP(g3, 'Eq', dpin(EXT(g3, 'Lane', BUN(g3, 2350, y2 + 820), 2550, y2 + 820)), '0', 2800, y2 + 820)
        o2 = T(g3, 'Or', 2600, y2 + 980); link(G(g3, 'Dodging', 2400, y2 + 980), None, o2, 'A'); link(G(g3, 'Squatting', 2400, y2 + 1100), None, o2, 'B')
        a1 = T(g3, 'And', 3050, y2 + 860); link(l0, None, a1, 'A'); link(F1(g3, 'Not', pin(o2, 'ReturnValue', True), 2850, y2 + 980), None, a1, 'B')
        a2 = T(g3, 'And', 3250, y2 + 860); link(a1, 'ReturnValue', a2, 'A'); link(G(g3, 'InputOn', 3050, y2 + 1040), None, a2, 'B')
        bE = T(g3, 'Branch', 2400, y2); EX(ar2, bE); link(a2, 'ReturnValue', bE, 'Condition')
        CALL(g3, bE, 'StartPickup', 2700, y2 - 120, 'then')
        bE2 = T(g3, 'Branch', 2700, y2 + 120); EX(bE, bE2, 'else'); link(OP(g3, 'Ge', t2, '15.0', 2550, y2 + 420), None, bE2, 'Condition')
        CALL(g3, bE2, 'ThrowFail', 2950, y2 + 120, 'then')
        #  holding the part (mode 4) while the throw card is up: count to ThrowLimit
        y3 = 3300
        bF = T(g3, 'Branch', 900, y3); EX(bD, bF, 'else')
        a3 = T(g3, 'And', 750, y3 + 300); link(OP(g3, 'Eq', G(g3, 'PartMode', 350, y3 + 300), '4', 550, y3 + 300), None, a3, 'A')
        link(G(g3, 'ThrowReady', 550, y3 + 440), None, a3, 'B'); link(a3, 'ReturnValue', bF, 'Condition')
        st3 = S(g3, bF, 'ThrowT', OP(g3, 'Add', G(g3, 'ThrowT', 1050, y3 + 300), dt, 1250, y3 + 300), 1200, y3, 'then')
        bG = T(g3, 'Branch', 1500, y3); EX(st3, bG)
        link(OP(g3, 'Ge', pin(st3, 'Output_Get', True), G(g3, 'ThrowLimit', 1450, y3 + 440), 1650, y3 + 300), None, bG, 'Condition')
        CALL(g3, bG, 'ThrowFail', 1800, y3, 'then')
        L('PartUpdate built')
        # ---------- function StunUpdate(Dt): dizzy drone wobble + flickering eyes + 3 stars, StunEnd after StunTime ----------
        g4 = gsu; en = entry(g4); en.set_node_pos(IP(0, 0)); dt = pin(en, 'Dt', True)
        b0 = T(g4, 'Branch', 300, 0); EX(en, b0); link(OP(g4, 'Eq', G(g4, 'StunMode', 100, 300), '2', 300, 300), None, b0, 'Condition')
        st = S(g4, b0, 'StunT', OP(g4, 'Add', G(g4, 'StunT', 500, 300), dt, 700, 300), 600, 0, 'then')
        t = pin(st, 'Output_Get', True)
        def wave(amp, freq, phase, x, y, base=None):
            v = OP(g4, 'Mul', t, str(freq), x, y)
            if phase is not None:
                v = OP(g4, 'Add', v, str(phase), x + 200, y)
            v = F1(g4, 'Sin', v, x + 400, y)
            v = OP(g4, 'Mul', v, str(amp), x + 600, y)
            if base is not None:
                v = OP(g4, 'Add', v, str(base), x + 800, y)
            return v
        z = wave(14.0, 2.2, None, 900, 420)
        loc = OP(g4, 'Add', G(g4, 'StunPos', 1750, 300), MV(g4, 1750, 440, '0.0', '0.0', z), 1950, 380)
        rot = MR(g4, 1950, 760, roll=wave(16.0, 3.1, None, 900, 640), pitch=wave(9.0, 2.3, 1.0, 900, 800), yaw=wave(22.0, 1.7, None, 900, 960, 180.0))
        sl = EXT(g4, 'ASetLR', DRN(g4, 2000, 200), 2200, 0); EX(st, sl); link(loc, None, sl, 'NewLocation'); link(rot, None, sl, 'NewRotation'); setv(sl, 'bTeleport', 'true')
        eye = wave(0.25, 13.0, None, 2200, 1150, 0.25)
        se = EXT(g4, 'Eyes', DRN(g4, 2550, 200), 2750, 0); EX(sl, se); link(eye, None, se, 'Target')
        sg = EXT(g4, 'Glow', DRN(g4, 2850, 200), 3050, 0); EX(se, sg); link(eye, None, sg, 'EyeGlowNow')
        prev = sg; x = 3350
        for i in range(3):
            yy = 420 + i * 420
            a = OP(g4, 'Mul', t, '3.4', x, yy)
            if i:
                a = OP(g4, 'Add', a, '%.4f' % (i * 2.0944), x + 200, yy)
            cx = OP(g4, 'Mul', F1(g4, 'Cos', a, x + 400, yy), '170.0', x + 600, yy)
            cy = OP(g4, 'Mul', F1(g4, 'Sin', a, x + 400, yy + 140), '170.0', x + 600, yy + 140)
            spos = OP(g4, 'Add', loc, MV(g4, x + 800, yy, cx, cy, '230.0'), x + 1000, yy)
            prev = cloc(g4, prev, 'Star%d' % i, spos, x + 400 * i, 0)
        x += 1300
        bT = T(g4, 'Branch', x, 0); EX(prev, bT); link(OP(g4, 'Ge', t, G(g4, 'StunTime', x - 150, 300), x + 50, 300), None, bT, 'Condition')
        sm = S(g4, bT, 'StunMode', '3', x + 280, 0, 'then')
        CALL(g4, sm, 'StunEnd', x + 560, 0)
        L('StunUpdate built')
        # ---------- event StartBoxBurst: drone overload beam -> one of the two front boxes bursts ----------
        y = Y['StartBoxBurst']; e = EV['StartBoxBurst']
        iv = T(g, 'IsValid', 300, y); EX(e, iv); link(G(g, 'BoxL', 100, y + 200), None, iv, 'InputObject')
        fb = CALL(g, iv, 'FindPartBoxes', 650, y + 220, 'Is Not Valid')
        pc = S(g, iv, 'PartCount', OP(g, 'Add', G(g, 'PartCount', 700, y - 240), '1', 900, y - 240), 950, y, 'Is Valid'); EX(fb, pc)
        br = T(g, 'Branch', 1250, y); EX(pc, br); link(G(g, 'BoxRightNext', 1050, y + 200), None, br, 'Condition')
        c1 = S(g, br, 'CurBox', G(g, 'BoxL', 1350, y - 460), 1550, y - 400, 'else')
        h1 = EXT(g, 'AHide', G(g, 'BoxR', 1650, y - 220), 1850, y - 400); EX(c1, h1); setv(h1, 'bNewHidden', 'false')
        k1 = EXT(g, 'ACol', G(g, 'BoxR', 1950, y - 220), 2150, y - 400); EX(h1, k1); setv(k1, 'bNewActorEnableCollision', 'true')
        n1 = S(g, k1, 'BoxRightNext', 'true', 2450, y - 400)
        c2 = S(g, br, 'CurBox', G(g, 'BoxR', 1350, y + 340), 1550, y + 400, 'then')
        h2 = EXT(g, 'AHide', G(g, 'BoxL', 1650, y + 600), 1850, y + 400); EX(c2, h2); setv(h2, 'bNewHidden', 'false')
        k2 = EXT(g, 'ACol', G(g, 'BoxL', 1950, y + 600), 2150, y + 400); EX(h2, k2); setv(k2, 'bNewActorEnableCollision', 'true')
        n2 = S(g, k2, 'BoxRightNext', 'false', 2450, y + 400)
        tk = talk(g, n1, '출력 과부하.', '1.6', 2750, y); EX(n2, tk)
        rb = rotor(g, tk, '1.5', 3150, y)
        lk = T(g, 'LookAt', 3800, y + 520); link(G(g, 'DroneLaserPos', 3600, y + 520), None, lk, 'Start')
        link(aloc(g, G(g, 'CurBox', 3400, y + 660), 3600, y + 660), None, lk, 'Target')
        bk = T(g, 'BreakRot', 4050, y + 520); link(lk, 'ReturnValue', bk, 'InRot')
        m1 = move_drone(g, rb, G(g, 'DroneLaserPos', 3550, y + 800), MR(g, 4250, y + 520, yaw=pin(bk, 'Yaw', True)), '0.35', 3500, y)
        d0 = delay(g, m1, '0.6', 4300, y, 'then')
        dr = DRN(g, 4500, y + 300)
        fwd = pin(EXT(g, 'AFwd', dr, 4700, y + 440), 'ReturnValue', True)
        start = OP(g, 'Add', aloc(g, dr, 4700, y + 300), OP(g, 'Mul', fwd, MV(g, 4700, y + 580, '90.0', '90.0', '90.0'), 4900, y + 440), 5100, y + 300)
        top = OP(g, 'Add', aloc(g, G(g, 'CurBox', 4500, y + 760), 4700, y + 760), MV(g, 4700, y + 900, '0.0', '0.0', '110.0'), 5100, y + 760)
        lp = T(g, 'VLerp', 5350, y + 300); link(start, None, lp, 'A'); link(top, None, lp, 'B'); setv(lp, 'Alpha', '0.5')
        dv = OP(g, 'Sub', top, start, 5350, y + 520)
        rz = T(g, 'RotZ', 5550, y + 520); link(dv, None, rz, 'Z')
        vl = T(g, 'VLen', 5550, y + 660); link(dv, None, vl, 'A')
        sc = MV(g, 5950, y + 660, '0.12', '0.12', OP(g, 'Mul', pin(vl, 'ReturnValue', True), '0.01', 5750, y + 660))
        mt = T(g, 'MakeXf', 6150, y + 400); link(lp, 'ReturnValue', mt, 'Location'); link(rz, 'ReturnValue', mt, 'Rotation'); link(sc, None, mt, 'Scale')
        sw = EXT(g, 'CSetXf', G(g, 'LaserBeam', 6350, y + 200), 6550, y); EX(d0, sw); link(mt, 'ReturnValue', sw, 'NewTransform'); setv(sw, 'bTeleport', 'true')
        bv = vis(g, sw, 'LaserBeam', True, 6900, y)
        sk = shake(g, bv, top, '3000.0', 7350, y)
        bf = CALL(g, sk, 'BoxBurstFx', 7650, y)
        d1 = delay(g, bf, '0.35', 7950, y)
        bo = vis(g, d1, 'LaserBeam', False, 8200, y)
        rb2 = rotor(g, bo, '1.0', 8650, y)
        move_drone(g, rb2, G(g, 'DroneLaserPos', 8950, y + 800), MR(g, 9150, y + 600, yaw='180.0'), '0.5', 8950, y)
        L('StartBoxBurst built')
        # ---------- event BoxBurstFx: box pops (flash + steam), the gold gear flies to the middle lane ----------
        y = Y['BoxBurstFx']; e = EV['BoxBurstFx']
        xf = EXT(g, 'AXf', G(g, 'CurBox', 100, y + 340), 300, y + 340)
        s1 = EXT(g, 'CSetXf', G(g, 'BurstBox', 300, y + 180), 500, y); EX(e, s1); link(xf, 'ReturnValue', s1, 'NewTransform'); setv(s1, 'bTeleport', 'true')
        v1 = vis(g, s1, 'BurstBox', True, 850, y)
        hd = EXT(g, 'AHide', G(g, 'CurBox', 1150, y + 200), 1350, y); EX(v1, hd); setv(hd, 'bNewHidden', 'true')
        kc = EXT(g, 'ACol', G(g, 'CurBox', 1450, y + 200), 1650, y); EX(hd, kc); setv(kc, 'bNewActorEnableCollision', 'false')
        bl = aloc(g, G(g, 'CurBox', 1550, y + 560), 1750, y + 560)
        btop = OP(g, 'Add', bl, MV(g, 1750, y + 700, '0.0', '0.0', '110.0'), 1950, y + 560)
        fl = cloc(g, kc, 'BoxFlash', btop, 1950, y)
        fv = vis(g, fl, 'BoxFlash', True, 2400, y)
        sm = smoke_at(g, fv, OP(g, 'Add', bl, MV(g, 2700, y + 700, '0.0', '0.0', '60.0'), 2900, y + 560), 2700, y)
        pf = S(g, sm, 'PartFrom', btop, 3600, y)
        tox = OP(g, 'Add', G(g, 'HomeX', 3650, y + 320), '40.0', 3850, y + 320)
        toz = OP(g, 'Add', G(g, 'LaserFloorZ', 3650, y + 460), '14.0', 3850, y + 460)
        pt = S(g, pf, 'PartTo', MV(g, 4050, y + 380, tox, '0.0', toz), 3900, y)
        ah = S(g, pt, 'PartArcH', '330.0', 4200, y)
        ft = S(g, ah, 'PartFlyTime', '1.1', 4500, y)
        p0 = S(g, ft, 'PartT', '0.0', 4800, y)
        pm1 = S(g, p0, 'PartMode', '1', 5100, y)
        pl = cloc(g, pm1, 'PartMesh', btop, 5400, y)
        pv = vis(g, pl, 'PartMesh', True, 5850, y, prop=True)
        sy = say(g, pv, '앗, 상자가 터졌다! 부품이야!', '2.0', 6300, y)
        scl = pin(EXT(g, 'AScale', G(g, 'CurBox', 6750, y + 340), 6950, y + 340), 'ReturnValue', True)
        big = OP(g, 'Mul', scl, MV(g, 6950, y + 480, '1.18', '1.18', '1.18'), 7150, y + 340)
        ws = EXT(g, 'CSetScale', G(g, 'BurstBox', 7050, y + 180), 7250, y); EX(sy, ws); link(big, None, ws, 'NewScale')
        d2 = delay(g, ws, '0.08', 7550, y)
        bh = vis(g, d2, 'BurstBox', False, 7800, y)
        d3 = delay(g, bh, '0.14', 8250, y)
        fh = vis(g, d3, 'BoxFlash', False, 8500, y)
        d4 = delay(g, fh, '0.5', 8950, y)
        deact(g, d4, 'BoxSmoke', 9200, y)
        L('BoxBurstFx built')
        # ---------- event PartLanded: on the floor; if the bunny is in a side lane -> card "go to the middle" ----------
        y = Y['PartLanded']; e = EV['PartLanded']
        a = S(g, e, 'PartMode', '2', 300, y)
        b = S(g, a, 'PartT', '0.0', 600, y)
        ln = dpin(EXT(g, 'Lane', BUN(g, 700, y + 320), 900, y + 320))
        br = T(g, 'Branch', 900, y); EX(b, br); link(OP(g, 'Eq', ln, '0', 1100, y + 320), None, br, 'Condition')
        cd = sub_call(g, br, 'Card', 1200, y, 'else')
        setv(cd, 'Title', '부품 줍기!'); setv(cd, 'ActionName', '가운데 줄로 이동'); setv(cd, 'Picture', TEX + 'T_UI_Oblique_Tile_Long.T_UI_Oblique_Tile_Long')
        sb = sub_call(g, cd, 'StopTB', 1900, y)
        dd = delay(g, sb, '0.6', 2600, y)
        say(g, dd, '가운데로 가서 부품을 줍자!', '2.4', 2850, y)
        L('PartLanded built')
        # ---------- event StartPickup: pick-up anim, the gear snaps to the right hand ----------
        y = Y['StartPickup']; e = EV['StartPickup']
        a = S(g, e, 'PartMode', '3', 300, y); b = S(g, a, 'Picking', 'true', 600, y); c = S(g, b, 'InputOn', 'false', 900, y)
        mesh = bmesh(g, 1000, y + 320)
        pa = EXT(g, 'PlayAnim', mesh, 1300, y); EX(c, pa); link(G(g, 'PickupAnim', 1100, y + 480), None, pa, 'NewAnimToPlay'); setv(pa, 'bLooping', 'false')
        sp = EXT(g, 'SetPos', mesh, 1600, y); EX(pa, sp); setv(sp, 'InPos', '0.6'); setv(sp, 'bFireNotifies', 'false')
        rt = EXT(g, 'SetRate', mesh, 1900, y); EX(sp, rt); setv(rt, 'Rate', '2.0')
        d1 = delay(g, rt, '0.75', 2200, y)
        at = EXT(g, 'Attach', G(g, 'PartMesh', 2300, y + 200), 2500, y); EX(d1, at); link(mesh, None, at, 'Parent')
        setv(at, 'SocketName', 'RightHand'); setv(at, 'LocationRule', 'SnapToTarget'); setv(at, 'RotationRule', 'KeepWorld'); setv(at, 'ScaleRule', 'KeepWorld')
        setv(at, 'bWeldSimulatedBodies', 'false')
        si = CALL(g, at, 'ShowItem', 2850, y)
        sy = say(g, si, '부품 획득!', '1.4', 3100, y)
        d2 = delay(g, sy, '1.75', 3550, y)
        p1 = S(g, d2, 'Picking', 'false', 3800, y); p2 = S(g, p1, 'PartMode', '4', 4100, y); p3 = S(g, p2, 'InputOn', 'true', 4400, y)
        ps = CALL(g, p3, 'PlayStand', 4700, y)
        CALL(g, ps, 'StartThrowPhase', 4950, y)
        L('StartPickup built')
        # ---------- event ShowItem: item slot top-left (made once) ----------
        y = Y['ShowItem']; e = EV['ShowItem']
        iv = T(g, 'IsValid', 300, y); EX(e, iv); link(G(g, 'ItemWidget', 100, y + 200), None, iv, 'InputObject')
        pcn = T(g, 'PC', 550, y + 440)
        cw = T(g, 'CreateW', 750, y + 200); EX(iv, cw, 'Is Not Valid'); setv(cw, 'Class', ITEM + '.WBP_BossItem_C'); link(pcn, 'ReturnValue', cw, 'OwningPlayer')
        siw = S(g, cw, 'ItemWidget', pin(cw, 'ReturnValue', True), 1100, y + 200)
        av = EXT(g, 'AddVP', pin(cw, 'ReturnValue', True), 1400, y + 200); EX(siw, av); setv(av, 'ZOrder', '5')
        sg = EXT(g, 'ShowGot', G(g, 'ItemWidget', 1500, y - 200), 1750, y); EX(iv, sg, 'Is Valid'); EX(av, sg)
        L('ShowItem built')
        # ---------- event StartThrowPhase: card + time bar, jump squat now throws ----------
        y = Y['StartThrowPhase']; e = EV['StartThrowPhase']
        cd = sub_call(g, e, 'Card', 300, y)
        setv(cd, 'Title', '부품 던지기!'); setv(cd, 'ActionName', '점프 스쿼트로 던지기'); setv(cd, 'Picture', TEX + 'T_UI_Squat_Tile_Long.T_UI_Squat_Tile_Long')
        tb = sub_call(g, cd, 'StartTB', 1000, y); link(G(g, 'ThrowLimit', 1250, y + 440), None, tb, 'Duration')
        sy = say(g, tb, '드론한테 던지자! 점프 스쿼트!', '2.4', 1750, y)
        a = S(g, sy, 'ThrowT', '0.0', 2200, y)
        S(g, a, 'ThrowReady', 'true', 2500, y)
        L('StartThrowPhase built')
        # ---------- event DoThrow (from BossJumpSquat while ThrowReady): throw anim, the gear leaves the hand at 0.92 s ----------
        y = Y['DoThrow']; e = EV['DoThrow']
        a = S(g, e, 'ThrowReady', 'false', 300, y); b = S(g, a, 'Throwing', 'true', 600, y); c = S(g, b, 'InputOn', 'false', 900, y)
        d = S(g, c, 'Squatting', 'false', 1200, y); f = S(g, d, 'Dodging', 'false', 1500, y)
        mesh = bmesh(g, 1600, y + 320)
        pa = EXT(g, 'PlayAnim', mesh, 1800, y); EX(f, pa); link(G(g, 'ThrowAnim', 1600, y + 480), None, pa, 'NewAnimToPlay'); setv(pa, 'bLooping', 'false')
        sp = EXT(g, 'SetPos', mesh, 2100, y); EX(pa, sp); setv(sp, 'InPos', '0.5'); setv(sp, 'bFireNotifies', 'false')
        rt = EXT(g, 'SetRate', mesh, 2400, y); EX(sp, rt); setv(rt, 'Rate', '1.25')
        sy = say(g, rt, '에잇!', '1.0', 2700, y)
        d1 = delay(g, sy, '0.92', 3150, y)
        dt = detach_keep(g, d1, 3250, y)
        wl = pin(EXT(g, 'CLoc', G(g, 'PartMesh', 3500, y + 440), 3700, y + 440), 'ReturnValue', True)
        s1 = S(g, dt, 'PartFrom', wl, 3800, y); s2 = S(g, s1, 'PartT', '0.0', 4100, y); s3 = S(g, s2, 'PartFlyTime', '0.55', 4400, y)
        s4 = S(g, s3, 'PartArcH', '120.0', 4700, y); s5 = S(g, s4, 'PartMode', '5', 5000, y)
        ui = EXT(g, 'UseItem', G(g, 'ItemWidget', 5100, y + 200), 5300, y); EX(s5, ui)
        d2 = delay(g, ui, '1.75', 5600, y)
        t1 = S(g, d2, 'Throwing', 'false', 5850, y); t2 = S(g, t1, 'InputOn', 'true', 6150, y)
        CALL(g, t2, 'PlayStand', 6450, y)
        L('DoThrow built')
        # ---------- event PartHit: flash + steam at the drone, result, the drone drops to StunPos dizzy ----------
        y = Y['PartHit']; e = EV['PartHit']
        a = S(g, e, 'PartMode', '6', 300, y)
        hv = vis(g, a, 'PartMesh', False, 600, y, prop=True)
        dloc = aloc(g, DRN(g, 850, y + 560), 1050, y + 560)
        fl = cloc(g, hv, 'BoxFlash', dloc, 1050, y)
        fv = vis(g, fl, 'BoxFlash', True, 1500, y)
        sm = smoke_at(g, fv, dloc, 1800, y)
        sk = shake(g, sm, dloc, '4000.0', 2750, y)
        th = S(g, sk, 'ThrowHits', OP(g, 'Add', G(g, 'ThrowHits', 2900, y + 320), '1', 3100, y + 320), 3050, y)
        rs = sub_call(g, th, 'Result', 3350, y); setv(rs, 'Success', 'true')
        tk = talk(g, rs, '치지직... 시스템 오류.', '2.0', 4050, y)
        rb = rotor(g, tk, '0.35', 4450, y)
        st1 = S(g, rb, 'Stunned', 'true', 4850, y); st2 = S(g, st1, 'StunMode', '1', 5150, y); st3 = S(g, st2, 'StunT', '0.0', 5450, y)
        se = EXT(g, 'Eyes', DRN(g, 5550, y + 200), 5750, y); EX(st3, se); setv(se, 'Target', '0.3')
        d1 = delay(g, se, '0.15', 6050, y)
        fh = vis(g, d1, 'BoxFlash', False, 6300, y)
        mv = move_drone(g, fh, G(g, 'StunPos', 6750, y + 800), MR(g, 6950, y + 620, roll='18.0', pitch='8.0', yaw='180.0'), '1.0', 6750, y, ease_in=True, ease_out=False)
        dac = deact(g, mv, 'BoxSmoke', 7450, y, 'then')
        sy = say(g, dac, '맞았다! 드론이 어질어질해!', '2.2', 7900, y)
        sm2 = S(g, sy, 'StunMode', '2', 8350, y)
        su = CALL(g, sm2, 'StunUpdate', 8650, y); setv(su, 'Dt', '0.0')
        prev = su; x = 8950
        for i in range(3):
            prev = vis(g, prev, 'Star%d' % i, True, x, y); x += 450
        L('PartHit built')
        # ---------- event StunEnd: reboot line, back home, next attack ----------
        y = Y['StunEnd']; e = EV['StunEnd']
        prev = e; x = 300
        for i in range(3):
            prev = vis(g, prev, 'Star%d' % i, False, x, y); x += 450
        se = EXT(g, 'Eyes', DRN(g, x, y + 200), x + 200, y); EX(prev, se); setv(se, 'Target', '1.0')
        eg = EXT(g, 'Glow', DRN(g, x + 300, y + 200), x + 500, y); EX(se, eg); setv(eg, 'EyeGlowNow', '1.0')
        rb = rotor(g, eg, '1.8', x + 800, y)
        tk = talk(g, rb, '재부팅 완료. 제거모드 재개.', '2.0', x + 1200, y)
        d1 = delay(g, tk, '1.4', x + 1650, y)
        sy = say(g, d1, '앗, 다시 움직인다!', '1.8', x + 1900, y)
        mv = move_drone(g, sy, G(g, 'DroneHome', x + 2350, y + 800), MR(g, x + 2550, y + 620, yaw='180.0'), '1.3', x + 2350, y)
        rb2 = rotor(g, mv, '1.0', x + 3050, y, 'then')
        s1 = S(g, rb2, 'Stunned', 'false', x + 3450, y); s2 = S(g, s1, 'StunMode', '0', x + 3750, y)
        CALL(g, s2, 'NextAttack', x + 4050, y)
        L('StunEnd built')
        # ---------- event ThrowFail: time is up (or nobody picked it up in 15 s) ----------
        y = Y['ThrowFail']; e = EV['ThrowFail']
        a = S(g, e, 'ThrowReady', 'false', 300, y); b = S(g, a, 'PartMode', '0', 600, y)
        wl = pin(EXT(g, 'CLoc', G(g, 'PartMesh', 700, y + 560), 900, y + 560), 'ReturnValue', True)
        dt = detach_keep(g, b, 800, y)
        hv = vis(g, dt, 'PartMesh', False, 1250, y, prop=True)
        sm = smoke_at(g, hv, wl, 1700, y)
        iv = T(g, 'IsValid', 2650, y); EX(sm, iv); link(G(g, 'ItemWidget', 2450, y + 200), None, iv, 'InputObject')
        ui = EXT(g, 'UseItem', G(g, 'ItemWidget', 2750, y - 200), 2950, y - 160); EX(iv, ui, 'Is Valid')
        rs = sub_call(g, ui, 'Result', 3250, y); EX(iv, rs, 'Is Not Valid'); setv(rs, 'Success', 'false')
        sy = say(g, rs, '앗, 부품을 놓쳤다...', '1.8', 3950, y)
        tf = S(g, sy, 'ThrowFails', OP(g, 'Add', G(g, 'ThrowFails', 4250, y + 320), '1', 4450, y + 320), 4350, y)
        d1 = delay(g, tf, '0.6', 4650, y)
        dac = deact(g, d1, 'BoxSmoke', 4900, y)
        d2 = delay(g, dac, '0.6', 5350, y)
        rb = rotor(g, d2, '1.0', 5600, y)
        mv = move_drone(g, rb, G(g, 'DroneHome', 5950, y + 800), MR(g, 6150, y + 620, yaw='180.0'), '1.2', 5950, y)
        CALL(g, mv, 'NextAttack', 6650, y, 'then')
        L('ThrowFail built')
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        L('graph done, new nodes', len(MADE))
    # ================= patches on the existing BP_BossArena graph =================
    if 'patch' in P['steps']:
        bp = unreal.load_asset(ARENA)
        g = BT.get_graph(bp, 'EventGraph')
        _BlueprintCache.invalidate(bp)
        have = {n.get_name(): n for n in BT.find_nodes(g, '')}
        def need(nm, title):
            n = have.get(nm)
            if n is None or str(n.get_node_title()) != title:
                raise RuntimeError('patch target %s is not "%s" (found %s)' % (nm, title, None if n is None else n.get_node_title()))
            return n
        def next_nodes(n, pname):
            return [c.get_owning_node() for c in pin(n, pname, True).list_connected_pins()]
        def pos(n):
            p = n.get_node_pos()
            return p.x, p.y
        # check everything first, change nothing until all targets look right
        s208 = need('K2Node_CallFunction_208', 'Say'); s209 = need('K2Node_CallFunction_209', 'Say')
        b6 = need('K2Node_IfThenElse_6', 'Branch')
        ce10 = need('K2Node_CustomEvent_10', 'PlayStand'); b18 = need('K2Node_IfThenElse_18', 'Branch')
        cf126 = need('K2Node_CallFunction_126', 'BunnyPush'); b11 = need('K2Node_IfThenElse_11', 'Branch'); ev2 = need('K2Node_Event_2', 'Event Tick')
        nx = next_nodes(s208, 'then')
        laser_done = bool(nx) and str(nx[0].get_node_title()) == 'Delay'
        if not laser_done:
            old = [need('K2Node_VariableSet_70', 'Set RotorBoost'), need('K2Node_CallFunction_210', 'MakeRotator'), need('K2Node_CallFunction_211', 'MoveComponentTo'),
                   need('K2Node_CallFunction_212', 'NextAttack'), need('K2Node_VariableGet_169', 'Get Drone'), need('K2Node_VariableGet_170', 'Get DefaultSceneRoot'),
                   need('K2Node_VariableGet_171', 'Get DroneHome')]
        vs21 = need('K2Node_VariableSet_21', 'Set BossJumpSquats')
        jump_done = not any(n.get_name() == vs21.get_name() for n in next_nodes(b6, 'then'))
        stand_done = not any(n.get_name() == b18.get_name() for n in next_nodes(ce10, 'then'))
        tick_done = not any(n.get_name() == b11.get_name() for n in next_nodes(cf126, 'then'))
        L('patch state laser', laser_done, 'jump', jump_done, 'stand', stand_done, 'tick', tick_done)
        # 1) LaserEnd: both result lines -> Delay 1.5 -> StartBoxBurst (drone stays at DroneLaserPos; StunEnd / ThrowFail go home + NextAttack)
        if not laser_done:
            x, y = pos(old[0])
            dl = T(g, 'Delay', x, y); setv(dl, 'Duration', '1.5')
            EX(s208, dl, 'then'); EX(s209, dl, 'then')
            CALL(g, dl, 'StartBoxBurst', x + 300, y)
            for n in old:
                BT.delete_node(n)
            L('patched LaserEnd, deleted', len(old))
        # 2) BossJumpSquat: InputOn -> Branch(ThrowReady) -> DoThrow / old jump
        if not jump_done:
            x, y = pos(b6)
            br = T(g, 'Branch', x + 40, y + 260); link(G(g, 'ThrowReady', x - 200, y + 420), None, br, 'Condition')
            EX(b6, br, 'then')
            CALL(g, br, 'DoThrow', x + 340, y + 200, 'then')
            EX(br, vs21, 'else')
            L('patched BossJumpSquat')
        # 3) PlayStand: skip while picking up / throwing (their own end calls PlayStand)
        if not stand_done:
            x, y = pos(ce10)
            br = T(g, 'Branch', x + 60, y + 240)
            o = T(g, 'Or', x - 160, y + 420); link(G(g, 'Picking', x - 400, y + 400), None, o, 'A'); link(G(g, 'Throwing', x - 400, y + 520), None, o, 'B')
            link(o, 'ReturnValue', br, 'Condition')
            EX(ce10, br)
            EX(br, b18, 'else')
            L('patched PlayStand')
        # 4) Tick: BunnyPush -> PartUpdate(Dt) -> StunUpdate(Dt) -> (old) Branch WindOn
        if not tick_done:
            x, y = pos(cf126)
            dsec = pin(ev2, 'DeltaSeconds', True)
            pu = CALL(g, cf126, 'PartUpdate', x + 40, y + 260); link(dsec, None, pu, 'Dt')
            su = CALL(g, pu, 'StunUpdate', x + 340, y + 260); link(dsec, None, su, 'Dt')
            EX(su, b11)
            L('patched Tick')
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    # ================= compile check + save =================
    if 'save' in P['steps']:
        bp = unreal.load_asset(ARENA)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        total, errs = node_errors(bp)
        L('check status', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:6])
        if errs:
            raise RuntimeError('compile errors - not saved')
        EAL.save_asset(ARENA, only_if_is_dirty=False)
        L('saved', ARENA)
    # ================= level instance <- new class defaults =================
    if 'sync' in P['steps']:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        cls = unreal.load_class(None, ARENA + '.BP_BossArena_C')
        cdo = unreal.get_default_object(cls)
        acts = unreal.GameplayStatics.get_all_actors_of_class(w, cls)
        L('sync world', w.get_name(), 'instances', len(acts))
        for a in acts:
            for nm in ('ThrowLimit', 'StunTime', 'StunPos', 'PartSpin', 'PickupAnim', 'ThrowAnim'):
                v = cdo.get_editor_property(nm); old = a.get_editor_property(nm)
                if old != v:
                    a.set_editor_property(nm, v)
                L('sync', a.get_actor_label(), nm, old, '->', a.get_editor_property(nm))
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
    if P.get('rollback', True) and any(s in P['steps'] for s in ('graph', 'patch')) and MADE:
        k = 0
        for n in reversed(MADE):
            try:
                BT.delete_node(n); k += 1
            except Exception:
                pass
        L('rollback: deleted', k, 'new nodes')
