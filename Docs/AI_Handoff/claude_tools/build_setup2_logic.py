# build_setup2_logic.py - logic of the new training setup (mockups n04 / n05, 2026-11-24, HANDOFF 18-5)
# 🆕 (2026-11-24 밤, phase 6) after 'setup' here, run build_train_record.py P={'steps':['setup']} again (it adds the 선물 / 달력
#     buttons' On Clicked to this widget's event graph, which 'setup' clears). HANDOFF 18-7
#  steps (P['steps'], default all three):
#   'mgr'    BP_HomeManager: exercise catalog + today's routine
#            - ExNames / ExCounts / ExReps / ExTags / ExIcons (editable, index = exercise id):
#              0 스쿼트 15회 · 1 점프 스쿼트 10회 · 2 런지 15회 · 3 오블리크 10회 × 2 (20) · 4 와이드 스쿼트 15회
#            - BaseRoutine [0, 1, 2, 3] (추천 루틴 = the daily quota, fixed), MaxRoutine 6
#            - Routine (exercise ids in order), RoutineFixed (same length: true = a recommended one, cannot be removed),
#              RoutineVersion (+1 on every change, the setup screen / later the HUD watch it), bAddOk
#            - ResetRoutine / EnsureRoutine (reset when empty) / RoutineAdd(ExId) -> Added (false when 6 already) /
#              RoutineRemove(Index) (only rows that are not fixed) / RoutineMoveUp(Index) (swap with the row above, row 0 stays)
#   'setup'  WBP_TrainingSetup graph (after setup2_prep.py + build_home_ui.py with Docs/UI_Source/Training/spec/):
#            Construct (manager, EnsureRoutine, widget arrays, Refresh) / Tick (RoutineVersion changed -> Refresh;
#            운동 추가 slide: SlideT -> RoutinePanel 376 mockup px left, AddPanel fades + slides in; pending ScrollToEnd) /
#            Refresh (rows 0..5: shown or collapsed, name, count, − enabled + full opacity only for added rows; list height;
#            "최대 6개" note) / ← 훈련소 -> WBP_Home on the 훈련소 tab / + 운동 추가 toggles the panel /
#            ▶ 훈련 시작 -> StartTraining + WBP_TrainingHUD / ≡ -> RoutineMoveUp / − -> RoutineRemove /
#            add rows -> RoutineAdd(AddIds[k]) (+ scroll the list to the new row) / hover -> the + turns orange (brush tint)
#   'level'  L_Home HomeManager instance gets the catalog values (new variables are empty on a placed instance) -> Save Current Level
#  Not in Play, L_Home open:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_setup2_logic.py',encoding='utf-8').read())
#  Log 'CLAUDE| S2L'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType
def L(*a):
    unreal.log('CLAUDE| S2L ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('rebuild', True); P.setdefault('steps', ['mgr', 'setup', 'level'])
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
    cand = [t for t in ids if (must is None or must.lower() in t.lower()) and not (avoid and any(a.lower() in t.lower() for a in avoid))]   # case: 'Widget|ScrolltoEnd'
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
def result(g):
    r = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_FunctionResult)]
    return r[0] if r else None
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
HB = '/Game/_Jelly/Home/Blueprints'
MGR_PATH = HB + '/BP_HomeManager'
MGR_CLS = MGR_PATH + '.BP_HomeManager_C'
def chain_nodes(ev):
    # every node connected to the event node (exec and data, both ways), not the event itself
    seen = {ev.get_path_name()}; out = []; stack = [ev]
    while stack:
        n = stack.pop()
        for p in n.list_all_pins():
            for q in p.list_connected_pins():
                m = q.get_owning_node(); k = m.get_path_name()
                if k not in seen:
                    seen.add(k); out.append(m); stack.append(m)
    return out
def arr_item(g, arr_node, arr_pin, idx_pin, x, y):
    gx = node(g, find_tid(g, 'Get(acopy)', 'Utilities|Array|Get(acopy)'), x, y)
    link(arr_node, arr_pin, gx, 'Array'); link(idx_pin, None, gx, 'Dimension 1')
    return opin(gx, 'Output')
def bool_or(g, a, b, x, y):
    n = node(g, find_tid(g, 'ORBoolean', 'Math|Boolean|ORBoolean'), x, y); link(a, None, n, 'A'); link(b, None, n, 'B'); return opin(n, 'ReturnValue')
def bool_and(g, a, b, x, y):
    n = node(g, find_tid(g, 'ANDBoolean', 'Math|Boolean|ANDBoolean'), x, y); link(a, None, n, 'A'); link(b, None, n, 'B'); return opin(n, 'ReturnValue')
def bool_not(g, a, x, y):
    n = node(g, find_tid(g, 'NOTBoolean', 'Math|Boolean|NOTBoolean'), x, y); link(a, None, n, 'A'); return opin(n, 'ReturnValue')
def int_eq(g, a, b, x, y):
    n = node(g, find_tid(g, 'Equal(==)', 'Utilities|Operators|Equal(==)'), x, y); link(a, None, n, 'A'); link(b, None, n, 'B'); return opin(n, 'ReturnValue')
def print_text(g, prev, prevpin, fmt, arg, x, y):
    ft = node(g, find_tid(g, 'FormatText', 'Utilities|Text|FormatText'), x, y + 160); setv(ft, 'Format', fmt)
    if arg is not None:
        link(arg, None, ft, '0')
    pt = node(g, find_any(g, [('PrintText', 'PrintText'), ('Print Text', None)]), x + 300, y)
    link(prev, prevpin, pt, 'execute'); link(ft, 'Result', pt, 'InText')
    try:
        setv(pt, 'Duration', '4.0')
    except RuntimeError:
        pass
# ---------------- phase 4 (training setup) ----------------
TEXP = '/Game/_Jelly/Home/UI/Textures/'
EX_NAMES = ['스쿼트', '점프 스쿼트', '런지', '오블리크', '와이드 스쿼트']
EX_COUNTS = ['15회', '10회', '15회', '10회 × 2', '15회']
EX_REPS = [15, 10, 15, 20, 15]
EX_TAGS = ['하체', '하체', '하체', '코어', '하체']
EX_ICONS = ['T_UI_Ex_Squat', 'T_UI_Ex_JumpSquat', 'T_UI_Ex_Lunge', 'T_UI_Ex_Oblique', 'T_UI_Ex_WideSquat']
BASE_ROUTINE = [0, 1, 2, 3]
MAX_ROUTINE = 6
ADD_IDS = [0, 4, 2, 1]                     # the 운동 추가 list rows (= spec_training2.py ADD_IDS)
S = 1920.0 / 1672.0
LIST_HEIGHTS = [round((77.0 + n * 87.3) * S, 2) for n in range(6)]   # RoutineScroll_Size height for 1..6 rows (spec: 4.5 + rows + 4.5)
SLIDE_X = -376.0 * S                       # n04 -> n05 move of the routine panel (render translation, 1920 space)
ORANGE_LIN = '(R=0.838,G=0.342,B=0.034,A=1.0)'   # sRGB (236, 158, 52)
WHITE_LIN = '(R=1.0,G=1.0,B=1.0,A=1.0)'
def apin(n, names, out=False):
    for nm in names:
        try:
            return pin(n, nm, out)
        except RuntimeError:
            pass
    return pin(n, names[0], out)          # raises with the pin list
def arr_fn(g, what, x, y):
    return node(g, find_tid(g, what, 'Utilities|Array|' + what), x, y)
def length(g, arr_out, x, y):
    n = arr_fn(g, 'Length', x, y); link(arr_out, None, n, 'TargetArray'); return opin(n, 'ReturnValue')
def op(g, sym, a, b, x, y, bval=None):
    t = find_any(g, [(sym, 'Utilities|Operators|' + sym)])
    n = node(g, t, x, y); link(a, None, n, 'A')
    if b is not None:
        link(b, None, n, 'B')
    else:
        setv(n, 'B', bval)
    return opin(n, 'ReturnValue')
def branch(g, prev, prevpin, cond, x, y):
    br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x, y)
    link(prev, prevpin, br, 'execute'); link(cond, None, br, 'Condition')
    return br
def bump(g, prev, prevpin, x, y, var='RoutineVersion'):
    gv = get_self(g, var, x, y + 200)
    ad = node(g, find_tid(g, 'Add', 'Utilities|Operators|Add'), x + 200, y + 200); link(gv, var, ad, 'A'); setv(ad, 'B', '1')
    sv = set_self(g, var, x + 260, y); link(prev, prevpin, sv, 'execute'); link(ad, 'ReturnValue', sv, var)
    return sv
def bind_event(w, g, btn, delegate, x, y):
    # bound widget event (OnClicked / OnHovered / OnUnhovered of a button); several per button -> pick by delegate name
    UMG.call_method('BindToEventProperty', (w, delegate, btn, unreal.Button.static_class()))
    want = delegate.lower()
    for n in BT.find_nodes(g, btn):
        if not isinstance(n, unreal.K2Node_ComponentBoundEvent):
            continue
        try:
            dn = str(n.get_editor_property('delegate_property_name')).lower()
        except Exception:
            dn = str(n.get_node_title()).replace(' ', '').lower()
        if want in dn:
            n.set_node_pos(IP(x, y)); return n
    raise RuntimeError('bound event %s (%s) not found' % (btn, delegate))
def wcall(g, what, ctx_pin, x, y, must=None):
    # widget function found in the context of the widget pin (SetHeightOverride on a SizeBox, ScrollToEnd ...)
    t = find_tid(g, what, must, ctx=ctx_pin)
    n = node(g, t, x, y)
    link(ctx_pin, None, n, 'self')
    return n
try:
    LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if LES.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    # ================= BP_HomeManager =================
    if 'mgr' in P['steps']:
        bp = unreal.load_asset(MGR_PATH)
        for nm, kind in [('ExNames', 'text'), ('ExCounts', 'text'), ('ExTags', 'text')]:
            ensure_var(bp, nm, kind, array=True, editable=True)
        ensure_var(bp, 'ExReps', 'int', array=True, editable=True)
        ensure_var(bp, 'ExIcons', 'obj', unreal.Texture2D, array=True, editable=True)
        ensure_var(bp, 'BaseRoutine', 'int', array=True, editable=True)
        ensure_var(bp, 'MaxRoutine', 'int', editable=True)
        ensure_var(bp, 'Routine', 'int', array=True)
        ensure_var(bp, 'RoutineFixed', 'bool', array=True)
        ensure_var(bp, 'RoutineVersion', 'int')
        ensure_var(bp, 'bAddOk', 'bool')
        for fn in ('ResetRoutine', 'EnsureRoutine', 'RoutineAdd', 'RoutineRemove', 'RoutineMoveUp'):
            clear_graph(BT.add_function_graph(bp, fn), keep_entry=True)
        BT.compile_blueprint(bp)
        # ---- ResetRoutine: Routine = BaseRoutine, RoutineFixed = all true, version + 1 ----
        g = fgraph(bp, 'ResetRoutine', True)
        en = entry(g); en.set_node_pos(IP(0, 0))
        gb = get_self(g, 'BaseRoutine', 160, 200)
        sr = set_self(g, 'Routine', 260, 0); link(en, 'then', sr, 'execute'); link(gb, 'BaseRoutine', sr, 'Routine')
        gf = get_self(g, 'RoutineFixed', 500, 200)
        cl = arr_fn(g, 'Clear', 560, 0); link(sr, 'then', cl, 'execute'); link(gf, 'RoutineFixed', cl, 'TargetArray')
        fe = node(g, find_tid(g, 'ForEachLoop', 'Utilities|Array|ForEachLoop', ['Break']), 860, 0)
        link(cl, 'then', apin(fe, ['Exec', 'execute']), None); link(gb, 'BaseRoutine', fe, 'Array')
        ad = arr_fn(g, 'Add', 1200, 0); link(fe, 'LoopBody', ad, 'execute'); link(gf, 'RoutineFixed', ad, 'TargetArray'); setv(ad, 'NewItem', 'true')
        bump(g, fe, 'Completed', 1200, 300)
        BT.compile_blueprint(bp)
        # ---- EnsureRoutine: empty -> ResetRoutine ----
        g = fgraph(bp, 'EnsureRoutine', True)
        en = entry(g); en.set_node_pos(IP(0, 0))
        gr = get_self(g, 'Routine', 0, 200)
        z = op(g, 'Equal(==)', length(g, opin(gr, 'Routine'), 200, 200), None, 420, 200, '0')
        br = branch(g, en, 'then', z, 300, 0)
        rr = call(g, 'ResetRoutine', 'CallFunction|ResetRoutine', 600, 0); link(br, 'then', rr, 'execute')
        BT.compile_blueprint(bp)
        # ---- RoutineAdd(ExId) -> Added ----
        g = fgraph(bp, 'RoutineAdd', True); fparam(g, 'ExId', 'int'); fparam(g, 'Added', 'bool', out=True)
        BT.compile_blueprint(bp)
        g = fgraph(bp, 'RoutineAdd', False)
        en = entry(g); en.set_node_pos(IP(0, 0))
        gr = get_self(g, 'Routine', 0, 260); gm = get_self(g, 'MaxRoutine', 0, 380)
        ok = op(g, 'Less(<)', length(g, opin(gr, 'Routine'), 200, 260), opin(gm, 'MaxRoutine'), 420, 300)
        sok = set_self(g, 'bAddOk', 260, 0); link(en, 'then', sok, 'execute'); link(ok, None, sok, 'bAddOk')
        br = branch(g, sok, 'then', opin(sok, 'Output_Get'), 560, 0)
        a1 = arr_fn(g, 'Add', 860, 0); link(br, 'then', a1, 'execute'); link(gr, 'Routine', a1, 'TargetArray'); link(en, 'ExId', a1, 'NewItem')
        gf = get_self(g, 'RoutineFixed', 900, 260)
        a2 = arr_fn(g, 'Add', 1160, 0); link(a1, 'then', a2, 'execute'); link(gf, 'RoutineFixed', a2, 'TargetArray'); setv(a2, 'NewItem', 'false')
        bv = bump(g, a2, 'then', 1420, 0)
        rs = result(g)
        if rs is None:
            raise RuntimeError('RoutineAdd has no return node')
        rs.set_node_pos(IP(2000, 120))
        link(bv, 'then', rs, 'execute'); link(br, 'else', rs, 'execute')
        gok = get_self(g, 'bAddOk', 1800, 320); link(gok, 'bAddOk', rs, 'Added')
        BT.compile_blueprint(bp)
        # ---- RoutineRemove(Index): valid + not fixed -> remove from both arrays ----
        g = fgraph(bp, 'RoutineRemove', True); fparam(g, 'Index', 'int')
        BT.compile_blueprint(bp)
        g = fgraph(bp, 'RoutineRemove', False)
        en = entry(g); en.set_node_pos(IP(0, 0))
        gf = get_self(g, 'RoutineFixed', 0, 260); gr = get_self(g, 'Routine', 0, 420)
        iv = arr_fn(g, 'IsValidIndex', 220, 260); link(gf, 'RoutineFixed', iv, 'TargetArray')
        link(pin(en, 'Index', True), None, apin(iv, ['IndexToTest', 'Index']), None)
        b1 = branch(g, en, 'then', opin(iv, 'ReturnValue'), 300, 0)
        fx = arr_item(g, gf, 'RoutineFixed', pin(en, 'Index', True), 560, 260)
        b2 = branch(g, b1, 'then', bool_not(g, fx, 760, 260), 600, 0)
        r1 = arr_fn(g, 'RemoveIndex', 900, 0); link(b2, 'then', r1, 'execute'); link(gr, 'Routine', r1, 'TargetArray')
        link(pin(en, 'Index', True), None, apin(r1, ['IndexToRemove', 'Index']), None)
        r2 = arr_fn(g, 'RemoveIndex', 1200, 0); link(r1, 'then', r2, 'execute'); link(gf, 'RoutineFixed', r2, 'TargetArray')
        link(pin(en, 'Index', True), None, apin(r2, ['IndexToRemove', 'Index']), None)
        bump(g, r2, 'then', 1500, 0)
        BT.compile_blueprint(bp)
        # ---- RoutineMoveUp(Index): 0 < Index < length -> swap with Index-1 in both arrays ----
        g = fgraph(bp, 'RoutineMoveUp', True); fparam(g, 'Index', 'int')
        BT.compile_blueprint(bp)
        g = fgraph(bp, 'RoutineMoveUp', False)
        en = entry(g); en.set_node_pos(IP(0, 0))
        idx = pin(en, 'Index', True)
        gr = get_self(g, 'Routine', 0, 260); gf = get_self(g, 'RoutineFixed', 0, 420)
        iv = arr_fn(g, 'IsValidIndex', 220, 260); link(gr, 'Routine', iv, 'TargetArray'); link(idx, None, apin(iv, ['IndexToTest', 'Index']), None)
        pos = op(g, 'Greater(>)', idx, None, 220, 400, '0')
        br = branch(g, en, 'then', bool_and(g, opin(iv, 'ReturnValue'), pos, 460, 320), 600, 0)
        prv = op(g, 'Subtract', idx, None, 700, 400, '1')
        s1 = arr_fn(g, 'Swap', 900, 0); link(br, 'then', s1, 'execute'); link(gr, 'Routine', s1, 'TargetArray')
        link(idx, None, apin(s1, ['FirstIndex', 'IndexA']), None); link(prv, None, apin(s1, ['SecondIndex', 'IndexB']), None)
        s2 = arr_fn(g, 'Swap', 1200, 0); link(s1, 'then', s2, 'execute'); link(gf, 'RoutineFixed', s2, 'TargetArray')
        link(idx, None, apin(s2, ['FirstIndex', 'IndexA']), None); link(prv, None, apin(s2, ['SecondIndex', 'IndexB']), None)
        bump(g, s2, 'then', 1500, 0)
        BT.compile_blueprint(bp)
        cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
        cdo.set_editor_property('ExNames', [unreal.Text(t) for t in EX_NAMES])
        cdo.set_editor_property('ExCounts', [unreal.Text(t) for t in EX_COUNTS])
        cdo.set_editor_property('ExTags', [unreal.Text(t) for t in EX_TAGS])
        cdo.set_editor_property('ExReps', EX_REPS)
        cdo.set_editor_property('ExIcons', [unreal.load_asset(TEXP + t) for t in EX_ICONS])
        cdo.set_editor_property('BaseRoutine', BASE_ROUTINE)
        cdo.set_editor_property('MaxRoutine', MAX_ROUTINE)
        compile_save(bp, MGR_PATH)
        cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
        L('BP_HomeManager done', [str(t) for t in cdo.get_editor_property('ExNames')], [str(t) for t in cdo.get_editor_property('ExCounts')],
          list(cdo.get_editor_property('ExReps')), [t.get_name() if t else None for t in cdo.get_editor_property('ExIcons')],
          list(cdo.get_editor_property('BaseRoutine')), cdo.get_editor_property('MaxRoutine'))
    # ================= WBP_TrainingSetup =================
    if 'setup' in P['steps']:
        path = UIP + '/WBP_TrainingSetup'
        w = unreal.load_asset(path)
        mgrc = unreal.load_object(None, MGR_CLS)
        ensure_var(w, 'Mgr', 'obj', mgrc)
        ensure_var(w, 'AddOpen', 'bool'); ensure_var(w, 'SlideT', 'float'); ensure_var(w, 'SeenVersion', 'int'); ensure_var(w, 'PendingScrollEnd', 'bool')
        ensure_var(w, 'AddIds', 'int', array=True, editable=True)
        ensure_var(w, 'ListHeights', 'float', array=True, editable=True)
        ARRS = [('RowGroups', unreal.CanvasPanel, 'Row%d', 6), ('RowNames', unreal.TextBlock, 'Row%dName', 6), ('RowCounts', unreal.TextBlock, 'Row%dCount', 6),
                ('RowRemoveBtns', unreal.Button, 'Btn_Row%dRemove', 6), ('RowRemoveIcons', unreal.Image, 'Row%dRemoveIcon', 6)]
        for nm, cls, _, _ in ARRS:
            ensure_var(w, nm, 'obj', cls, array=True)
        if P['rebuild']:
            clear_graph(BT.get_graph(w, 'EventGraph'))
            clear_graph(BT.add_function_graph(w, 'Refresh'), keep_entry=True)
        BT.compile_blueprint(w)
        refresh_types(w)
        # ---- Refresh ----
        g = fgraph(w, 'Refresh', P['rebuild'])
        en = entry(g); en.set_node_pos(IP(0, 0))
        fl = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 260, 0)
        link(en, 'then', fl, 'execute'); setv(fl, 'FirstIndex', '0'); setv(fl, 'LastIndex', '5')
        i = opin(fl, 'Index')
        gmg = get_self(g, 'Mgr', 200, 400)
        grt = get_ext(g, 'Routine', opin(gmg, 'Mgr'), 420, 400, 'BPHomeManager')
        n_rows = length(g, opin(grt, 'Routine'), 640, 400)
        inr = op(g, 'Less(<)', i, n_rows, 860, 360)
        ggr = get_self(g, 'RowGroups', 860, 200)
        tv = node(g, find_tid(g, 'ToVisibility(Boolean)', 'Widget|ToVisibility(Boolean)'), 1080, 300)
        link(inr, None, tv, 'bIsVisible'); setv(tv, 'TrueVisibility', VIS_ON); setv(tv, 'FalseVisibility', 'Collapsed')
        sv = node(g, find_tid(g, 'SetVisibility', 'Widget|SetVisibility'), 1300, 0)
        link(fl, 'LoopBody', sv, 'execute'); link(arr_item(g, ggr, 'RowGroups', i, 1080, 160), None, sv, 'self'); link(tv, 'ReturnValue', sv, 'InVisibility')
        br = branch(g, sv, 'then', inr, 1600, 0)
        ex = arr_item(g, grt, 'Routine', i, 1600, 400)
        gnm = get_ext(g, 'ExNames', opin(gmg, 'Mgr'), 1820, 400, 'BPHomeManager')
        gct = get_ext(g, 'ExCounts', opin(gmg, 'Mgr'), 1820, 520, 'BPHomeManager')
        grn = get_self(g, 'RowNames', 1900, 200)
        st1 = node(g, find_tid(g, 'SetText(Text)', 'Widget|SetText(Text)'), 2200, 0)
        link(br, 'then', st1, 'execute'); link(arr_item(g, grn, 'RowNames', i, 2080, 200), None, st1, 'self')
        link(arr_item(g, gnm, 'ExNames', ex, 2040, 420), None, st1, 'InText')
        grc = get_self(g, 'RowCounts', 2400, 200)
        st2 = node(g, find_tid(g, 'SetText(Text)', 'Widget|SetText(Text)'), 2700, 0)
        link(st1, 'then', st2, 'execute'); link(arr_item(g, grc, 'RowCounts', i, 2580, 200), None, st2, 'self')
        link(arr_item(g, gct, 'ExCounts', ex, 2540, 540), None, st2, 'InText')
        gfx = get_ext(g, 'RoutineFixed', opin(gmg, 'Mgr'), 2700, 420, 'BPHomeManager')
        fixed = arr_item(g, gfx, 'RoutineFixed', i, 2920, 420)
        grb = get_self(g, 'RowRemoveBtns', 2900, 200)
        rb_i = arr_item(g, grb, 'RowRemoveBtns', i, 3080, 200)
        se = node(g, find_tid(g, 'SetIsEnabled', 'Widget|SetIsEnabled', ctx=rb_i), 3200, 0)
        link(st2, 'then', se, 'execute'); link(rb_i, None, se, 'self'); link(bool_not(g, fixed, 3120, 480), None, apin(se, ['bInIsEnabled', 'InIsEnabled']), None)
        gri = get_self(g, 'RowRemoveIcons', 3400, 200)
        ri_i = arr_item(g, gri, 'RowRemoveIcons', i, 3580, 200)
        sel = node(g, find_any(g, [('SelectFloat', 'SelectFloat'), ('Select Float', None)]), 3600, 420)
        setv(sel, 'A', '0.3'); setv(sel, 'B', '1.0'); link(fixed, None, sel, 'bPickA')
        so = node(g, find_tid(g, 'SetRenderOpacity', 'SetRenderOpacity', ctx=ri_i), 3800, 0)
        link(se, 'then', so, 'execute'); link(ri_i, None, so, 'self'); link(opin(sel, 'ReturnValue'), None, apin(so, ['InOpacity', 'Opacity']), None)
        # Completed: list height (ListHeights[rows - 1]) + the "최대 6개" note
        y = 900
        gmg2 = get_self(g, 'Mgr', 200, y + 300)
        grt2 = get_ext(g, 'Routine', opin(gmg2, 'Mgr'), 420, y + 300, 'BPHomeManager')
        n2 = length(g, opin(grt2, 'Routine'), 640, y + 300)
        m1 = op(g, 'Subtract', n2, None, 860, y + 300, '1')
        cl = node(g, find_tid(g, 'Clamp(Integer)', 'Math|Integer|Clamp(Integer)'), 1060, y + 300); link(m1, None, cl, 'Value'); setv(cl, 'Min', '0'); setv(cl, 'Max', '5')
        glh = get_self(g, 'ListHeights', 1060, y + 160)
        hval = arr_item(g, glh, 'ListHeights', opin(cl, 'ReturnValue'), 1300, y + 200)
        gsz = get_self(g, 'RoutineScroll_Size', 1300, y + 60)
        ho = node(g, find_tid(g, 'SetHeightOverride', 'SetHeightOverride', ctx=opin(gsz, 'RoutineScroll_Size')), 1560, y)
        link(fl, 'Completed', ho, 'execute'); link(gsz, 'RoutineScroll_Size', ho, 'self'); link(hval, None, apin(ho, ['InHeightOverride', 'HeightOverride']), None)
        gmx = get_ext(g, 'MaxRoutine', opin(gmg2, 'Mgr'), 1560, y + 300, 'BPHomeManager')
        full = op(g, 'GreaterEqual(>=)', n2, opin(gmx, 'MaxRoutine'), 1800, y + 300)
        vis_chain(g, ho, 'then', [('FullNote', full, 'HitTestInvisible')], 1900, y)
        BT.compile_blueprint(w)
        # ---- event graph ----
        g = BT.get_graph(w, 'EventGraph')
        cst = node(g, find_tid(g, 'EventConstruct', 'UserInterface|EventConstruct', ['Pre']), 0, 0)
        ga = node(g, find_tid(g, 'GetActorOfClass', 'GetActorOfClass'), 260, 0); setv(ga, 'ActorClass', MGR_CLS); link(cst, 'then', ga, 'execute')
        sm = set_self(g, 'Mgr', 560, 0); link(ga, 'then', sm, 'execute'); link(ga, 'ReturnValue', sm, 'Mgr')
        er = call(g, 'EnsureRoutine', 'BPHomeManager', 820, 0); link(sm, 'then', er, 'execute'); link(sm, 'Output_Get', er, 'self')
        prev = er; x = 1120
        for arr, cls, fmt, cnt in ARRS:
            mk = node(g, find_tid(g, 'MakeArray', 'Utilities|Array|MakeArray'), x, 260)
            for k in range(cnt - 1):
                BT.add_node_pin(mk)
            for k in range(cnt):
                gk = get_self(g, fmt % k, x - 220, 260 + k * 90)
                link(gk, fmt % k, mk, '[%d]' % k)
            sa = set_self(g, arr, x + 200, 0); link(prev, 'then', sa, 'execute'); link(mk, 'Array', sa, arr)
            prev = sa; x += 520
        gv0 = get_ext(g, 'RoutineVersion', opin(sm, 'Output_Get'), x, 220, 'BPHomeManager')
        ssv = set_self(g, 'SeenVersion', x + 40, 0); link(prev, 'then', ssv, 'execute'); link(gv0, 'RoutineVersion', ssv, 'SeenVersion')
        s0 = set_self(g, 'SlideT', x + 300, 0); link(ssv, 'then', s0, 'execute'); setv(s0, 'SlideT', '0.0')
        s1 = set_self(g, 'AddOpen', x + 560, 0); link(s0, 'then', s1, 'execute'); setv(s1, 'AddOpen', 'false')
        rf = call(g, 'Refresh', 'CallFunction|Refresh', x + 820, 0); link(s1, 'then', rf, 'execute')
        # Tick: (0) routine changed -> Refresh, (1) slide, (2) pending scroll to the end
        y = 900
        tk = node(g, find_any(g, [('EventTick', 'UserInterface|EventTick'), ('EventTick', 'EventTick'), ('Tick', 'Tick')]), 0, y)
        sq = node(g, find_tid(g, 'Sequence', 'Utilities|FlowControl|Sequence'), 260, y); BT.add_node_pin(sq)
        link(tk, 'then', sq, 'execute')
        gm3 = get_self(g, 'Mgr', 300, y + 260)
        iv = node(g, 'Utilities|IsValid', 520, y); link(sq, 'then_0', iv, 'exec'); link(gm3, 'Mgr', iv, 'InputObject')
        gv3 = get_ext(g, 'RoutineVersion', opin(gm3, 'Mgr'), 520, y + 260, 'BPHomeManager')
        gsn = get_self(g, 'SeenVersion', 520, y + 380)
        ne = node(g, find_any(g, [('NotEqual(!=)', 'Operators|NotEqual'), ('!=', 'Operators'), ('NotEqual', None)]), 760, y + 300)
        link(gv3, 'RoutineVersion', ne, 'A'); link(gsn, 'SeenVersion', ne, 'B')
        br = branch(g, iv, 'Is Valid', opin(ne, 'ReturnValue'), 800, y)
        ssn = set_self(g, 'SeenVersion', 1060, y); link(br, 'then', ssn, 'execute'); link(gv3, 'RoutineVersion', ssn, 'SeenVersion')
        r3 = call(g, 'Refresh', 'CallFunction|Refresh', 1320, y); link(ssn, 'then', r3, 'execute')
        # (1) slide: SlideT -> FInterpTo(SlideT, AddOpen ? 1 : 0, dt, 12)
        y = 1500
        gao = get_self(g, 'AddOpen', 300, y + 260)
        tgt = node(g, find_any(g, [('SelectFloat', 'SelectFloat'), ('Select Float', None)]), 520, y + 260)
        setv(tgt, 'A', '1.0'); setv(tgt, 'B', '0.0'); link(gao, 'AddOpen', tgt, 'bPickA')
        gst = get_self(g, 'SlideT', 520, y + 160)
        fi = node(g, find_any(g, [('FInterpTo', 'FInterpTo'), ('FInterp To', None)]), 760, y + 200)
        link(gst, 'SlideT', fi, 'Current'); link(opin(tgt, 'ReturnValue'), None, fi, 'Target'); link(tk, 'InDeltaTime', fi, 'DeltaTime'); setv(fi, 'InterpSpeed', '12.0')
        sst = set_self(g, 'SlideT', 1000, y); link(sq, 'then_1', sst, 'execute'); link(fi, 'ReturnValue', sst, 'SlideT')
        t = opin(sst, 'Output_Get')
        def lerp(a, b, x0, y0):
            n = node(g, find_any(g, [('Lerp', 'Math|Float|Lerp'), ('Lerp', None)]), x0, y0)
            setv(n, 'A', str(a)); setv(n, 'B', str(b)); link(t, None, n, 'Alpha'); return opin(n, 'ReturnValue')
        def v2(xp, x0, y0):
            n = node(g, find_tid(g, 'MakeVector2D', 'MakeVector2D'), x0, y0); link(xp, None, n, 'X'); setv(n, 'Y', '0.0'); return opin(n, 'ReturnValue')
        grp = get_self(g, 'RoutinePanel', 1260, y + 160)
        tr1 = node(g, find_tid(g, 'SetRenderTranslation', 'SetRenderTranslation', ctx=opin(grp, 'RoutinePanel')), 1300, y)
        link(sst, 'then', tr1, 'execute'); link(grp, 'RoutinePanel', tr1, 'self')
        link(v2(lerp(0.0, round(SLIDE_X, 2), 1100, y + 320), 1260, y + 320), None, apin(tr1, ['Translation', 'InTranslation']), None)
        gap = get_self(g, 'AddPanel', 1560, y + 160)
        tr2 = node(g, find_tid(g, 'SetRenderTranslation', 'SetRenderTranslation', ctx=opin(gap, 'AddPanel')), 1600, y)
        link(tr1, 'then', tr2, 'execute'); link(gap, 'AddPanel', tr2, 'self')
        link(v2(lerp(70.0, 0.0, 1400, y + 440), 1560, y + 440), None, apin(tr2, ['Translation', 'InTranslation']), None)
        ro = node(g, find_tid(g, 'SetRenderOpacity', 'SetRenderOpacity', ctx=opin(gap, 'AddPanel')), 1900, y)
        link(tr2, 'then', ro, 'execute'); link(gap, 'AddPanel', ro, 'self'); link(t, None, apin(ro, ['InOpacity', 'Opacity']), None)
        shown = op(g, 'Greater(>)', t, None, 1900, y + 300, '0.01')
        vis_chain(g, ro, 'then', [('AddPanel', shown, VIS_ON)], 2200, y)
        # (2) pending ScrollToEnd (one tick after a row was added, the list height is new by then)
        y = 2100
        gpe = get_self(g, 'PendingScrollEnd', 300, y + 200)
        bp2 = branch(g, sq, 'then_2', opin(gpe, 'PendingScrollEnd'), 520, y)
        gsc = get_self(g, 'RoutineScroll', 760, y + 200)
        ste = node(g, find_tid(g, 'ScrollToEnd', 'ScrollToEnd', ctx=opin(gsc, 'RoutineScroll')), 800, y)
        link(bp2, 'then', ste, 'execute'); link(gsc, 'RoutineScroll', ste, 'self')
        spe = set_self(g, 'PendingScrollEnd', 1100, y); link(ste, 'then', spe, 'execute'); setv(spe, 'PendingScrollEnd', 'false')
        # ← 훈련소: WBP_Home on the 훈련소 tab (StartTab = 1 before Add to Viewport -> its Construct shows tab 1)
        y = 2600
        e = bind_event(w, g, 'Btn_Back', 'OnClicked', 0, y)
        cw = node(g, find_tid(g, 'CreateWidget', 'CreateWidget'), 360, y); setv(cw, 'Class', UIP + '/WBP_Home.WBP_Home_C')
        opl = node(g, find_tid(g, 'GetOwningPlayer', '|GetOwningPlayer', ['Pawn']), 300, y + 200); link(opl, 'ReturnValue', cw, 'OwningPlayer')
        link(e, 'then', cw, 'execute')
        stb = set_ext(g, 'StartTab', opin(cw, 'ReturnValue'), 700, y, 'WBPHome'); link(cw, 'then', stb, 'execute'); setv(stb, 'StartTab', '1')
        av = node(g, find_tid(g, 'AddtoViewport', 'AddtoViewport'), 1000, y); link(stb, 'then', av, 'execute'); link(cw, 'ReturnValue', av, 'self')
        rfp = node(g, find_tid(g, 'RemovefromParent', 'RemovefromParent'), 1300, y); link(av, 'then', rfp, 'execute')
        # + 운동 추가: open / close the add panel
        y = 3000
        e = bind_event(w, g, 'Btn_AddExercise', 'OnClicked', 0, y)
        gao2 = get_self(g, 'AddOpen', 200, y + 200)
        sao = set_self(g, 'AddOpen', 400, y); link(e, 'then', sao, 'execute'); link(bool_not(g, opin(gao2, 'AddOpen'), 300, y + 200), None, sao, 'AddOpen')
        # ▶ 훈련 시작: manager StartTraining + HUD
        y = 3300
        e = bind_event(w, g, 'Btn_StartTraining', 'OnClicked', 0, y)
        gmg = get_self(g, 'Mgr', 200, y + 160)
        stt = node(g, find_tid(g, 'StartTraining', 'BPHomeManager|StartTraining'), 400, y); link(e, 'then', stt, 'execute'); link(gmg, 'Mgr', stt, 'self')
        go_screen(g, stt, 'WBP_TrainingHUD', 760, y)
        # rows: ≡ -> RoutineMoveUp(k), − -> RoutineRemove(k)
        for k in range(6):
            y = 3700 + k * 420
            for btn, fn, dy in (('Btn_Row%dUp' % k, 'RoutineMoveUp', 0), ('Btn_Row%dRemove' % k, 'RoutineRemove', 200)):
                e = bind_event(w, g, btn, 'OnClicked', 0, y + dy)
                gm = get_self(g, 'Mgr', 200, y + dy + 120)
                c = call(g, fn, 'BPHomeManager', 420, y + dy); link(e, 'then', c, 'execute'); link(gm, 'Mgr', c, 'self'); setv(c, 'Index', str(k))
        # add list: click -> RoutineAdd(AddIds[k]) -> added: Refresh now + scroll to the end next tick; hover -> orange +
        for k in range(4):
            y = 6400 + k * 700
            e = bind_event(w, g, 'Btn_Ex%d' % k, 'OnClicked', 0, y)
            gm = get_self(g, 'Mgr', 200, y + 160); gai = get_self(g, 'AddIds', 200, y + 280)
            idk = node(g, find_tid(g, 'Get(acopy)', 'Utilities|Array|Get(acopy)'), 400, y + 280); link(gai, 'AddIds', idk, 'Array'); setv(idk, 'Dimension 1', str(k))
            ca = call(g, 'RoutineAdd', 'BPHomeManager', 640, y); link(e, 'then', ca, 'execute'); link(gm, 'Mgr', ca, 'self'); link(opin(idk, 'Output'), None, ca, 'ExId')
            bb = branch(g, ca, 'then', opin(ca, 'Added'), 960, y)
            r4 = call(g, 'Refresh', 'CallFunction|Refresh', 1220, y); link(bb, 'then', r4, 'execute')
            gv4 = get_ext(g, 'RoutineVersion', opin(gm, 'Mgr'), 1400, y + 200, 'BPHomeManager')
            ss4 = set_self(g, 'SeenVersion', 1480, y); link(r4, 'then', ss4, 'execute'); link(gv4, 'RoutineVersion', ss4, 'SeenVersion')
            sp4 = set_self(g, 'PendingScrollEnd', 1740, y); link(ss4, 'then', sp4, 'execute'); setv(sp4, 'PendingScrollEnd', 'true')
            for dname, col, dy in (('OnHovered', ORANGE_LIN, 360), ('OnUnhovered', WHITE_LIN, 520)):
                e2 = bind_event(w, g, 'Btn_Ex%d' % k, dname, 0, y + dy)
                gp = get_self(g, 'Ex%dPlus' % k, 200, y + dy + 100)
                # Image "Set Brush Tint Color" (the "Set Color and Opacity" type id also names UserWidget's own, create_node makes that one)
                pname = 'Ex%dPlus' % k
                sc = node_try(g, 'SetBrushTintColor', 400, y + dy, opin(gp, pname), lambda n: link(gp, pname, n, 'self'))
                link(e2, 'then', sc, 'execute')
                cp = apin(sc, ['TintColor', 'InTintColor'])
                if not cp.set_pin_value('(SpecifiedColor=%s,ColorUseRule=UseColor_Specified)' % col):
                    raise RuntimeError('set colour failed on ' + str(cp.get_pin_name()))
        BT.compile_blueprint(w)
        cdo = unreal.get_default_object(unreal.load_object(None, path + '.WBP_TrainingSetup_C'))
        cdo.set_editor_property('AddIds', ADD_IDS)
        cdo.set_editor_property('ListHeights', LIST_HEIGHTS)
        compile_save(w, path)
        cdo = unreal.get_default_object(unreal.load_object(None, path + '.WBP_TrainingSetup_C'))
        L('WBP_TrainingSetup done', list(cdo.get_editor_property('AddIds')), list(cdo.get_editor_property('ListHeights')), 'vars', var_names(w))
    # ================= L_Home instance =================
    if 'level' in P['steps']:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        if world.get_name() != 'L_Home':
            raise RuntimeError('open L_Home first (now %s)' % world.get_name())
        EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        mgrs = [a for a in EAS.get_all_level_actors() if a.get_class().get_name() == 'BP_HomeManager_C']
        for a in mgrs:
            a.set_editor_property('ExNames', [unreal.Text(t) for t in EX_NAMES])
            a.set_editor_property('ExCounts', [unreal.Text(t) for t in EX_COUNTS])
            a.set_editor_property('ExTags', [unreal.Text(t) for t in EX_TAGS])
            a.set_editor_property('ExReps', EX_REPS)
            a.set_editor_property('ExIcons', [unreal.load_asset(TEXP + t) for t in EX_ICONS])
            a.set_editor_property('BaseRoutine', BASE_ROUTINE)
            a.set_editor_property('MaxRoutine', MAX_ROUTINE)
            L('instance', a.get_actor_label(), [str(t) for t in a.get_editor_property('ExNames')], list(a.get_editor_property('BaseRoutine')),
              a.get_editor_property('MaxRoutine'), [t.get_name() if t else None for t in a.get_editor_property('ExIcons')])
        L('save level', LES.save_current_level())
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
