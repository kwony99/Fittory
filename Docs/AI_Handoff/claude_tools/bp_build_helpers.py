# bp_build_helpers.py - the blueprint-graph helpers of build_train_logic.py (phase 5), shared by later builders
# (2026-11-24, phase 6: build_train_record.py). Not run on its own: a builder does
#   exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
# and then defines its own L() (log prefix). Copied from build_train_logic.py v11 (its own copy stays as it is).
#   nodes: node / find_tid / find_any / node_try, pins: pin / opin / link / setv, graphs: fgraph / fparam / entry / clear_graph /
#   owned_nodes / drop_orphans / exec_tail, variables: ensure_var / G / SET / INC / AGET / get_ext / set_ext / WV / MV,
#   flow: branch / seq / CALL / bind_event / hud_screen, logic: op / AND / NOT / bool_* / int_eq / length / arr_fn,
#   text: fmt_text / int_text / print_text, widgets: set_vis / set_text / set_opacity / tint / canvas_slot / slot_call / vec2,
#   bunny / camera: bunny_mesh / play_anim / dilation / fade / cam_sub / recalibrate
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType
def L(*a):
    unreal.log('CLAUDE| TRL ' + ' '.join(str(x) for x in a))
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

ANIMP = '/Game/_SourceArt/bunny_v3/Anims/'
def G(g, var, x, y):
    # getter of a member variable -> its output pin
    return pin(get_self(g, var, x, y), var, True)
def SET(g, prev, prevpin, var, x, y, val=None, lit=None):
    # prev ▷ Set <var> (val pin or literal) -> the setter node
    n = set_self(g, var, x, y)
    link(prev, prevpin, n, 'execute')
    if val is not None:
        link(val, None, n, var)
    elif lit is not None:
        setv(n, var, lit)
    return n
def INC(g, prev, prevpin, var, x, y, by=1):
    a = op(g, 'Add', G(g, var, x, y + 220), None, x + 170, y + 220, str(by))
    return SET(g, prev, prevpin, var, x + 260, y, val=a)
def CALL(g, prev, prevpin, fn, x, y, **args):
    n = call(g, fn, 'CallFunction|' + fn, x, y)
    link(prev, prevpin, n, 'execute')
    for k, v in args.items():
        if isinstance(v, unreal.BlueprintGraphPin):
            link(v, None, n, k)
        else:
            setv(n, k, v)
    return n
def AGET(g, arr_var, idx_pin, x, y):
    return arr_item(g, get_self(g, arr_var, x, y), arr_var, idx_pin, x + 220, y)
def AND(g, pins_, x, y):
    out = pins_[0]
    for k, p in enumerate(pins_[1:]):
        out = bool_and(g, out, p, x + 160 * k, y)
    return out
def NOT(g, var, x, y):
    return bool_not(g, G(g, var, x, y), x + 160, y)
def can_count(g, x, y):
    # TrainOn and not paused / blocked / switching / done
    return AND(g, [G(g, 'TrainOn', x, y), NOT(g, 'TrainPaused', x, y + 90), NOT(g, 'TrainBlocked', x, y + 180),
                   NOT(g, 'TrainSwitching', x, y + 270), NOT(g, 'TrainDone', x, y + 360)], x + 360, y + 120)
def kind_is(g, k, x, y):
    return op(g, 'Equal(==)', G(g, 'CurKind', x, y), None, x + 180, y, str(k))
def str_is(g, s_pin, s, x, y):
    n = node(g, find_tid(g, 'EqualExactly(String)', 'Utilities|String|EqualExactly(String)'), x, y)
    link(s_pin, None, n, 'A'); setv(n, 'B', s)
    return opin(n, 'ReturnValue')
def bunny_mesh(g, x, y):
    gb = get_self(g, 'Bunny', x, y)
    m = node(g, find_tid(g, 'GetSkeletalMeshComponent', 'Class|SkeletalMeshActor|GetSkeletalMeshComponent'), x + 200, y)
    link(gb, 'Bunny', m, 'self')
    return pins(m, OUT)[0]                     # a component getter: its one output pin is named SkeletalMeshComponent
def play_anim(g, prev, prevpin, anim_pin, x, y, loop=True):
    pa = node(g, find_tid(g, 'PlayAnimation', 'Components|Animation|PlayAnimation'), x + 420, y)
    link(prev, prevpin, pa, 'execute'); link(bunny_mesh(g, x, y + 240), None, pa, 'self'); link(anim_pin, None, pa, 'NewAnimToPlay')
    setv(pa, 'bLooping', 'true' if loop else 'false')
    return pa
def dilation(g, prev, prevpin, value, x, y):
    # pause / resume the bunny's animation: SetPlayRate on its mesh (an external Custom Time Dilation setter cannot be made here:
    # create_node always gives the manager's own setter). PlayAnimation sets the rate back to 1 for the next exercise.
    n = node(g, find_tid(g, 'SetPlayRate', 'Components|Animation|SetPlayRate'), x + 260, y)
    link(prev, prevpin, n, 'execute'); link(bunny_mesh(g, x, y + 220), None, n, 'self'); setv(n, 'Rate', str(value))
    return n
def cam_sub(g, x, y):
    n = node(g, find_tid(g, 'GetJellyCameraFeedSubsystem', 'GameInstanceSubsystems|GetJellyCameraFeedSubsystem'), x, y)
    return opin(n, 'ReturnValue')
def recalibrate(g, prev, prevpin, x, y):
    n = node(g, find_tid(g, 'RequestRecalibrate', 'Jelly|Camera|RequestRecalibrate'), x, y)
    link(prev, prevpin, n, 'execute'); link(cam_sub(g, x - 40, y + 200), None, n, 'self')
    return n
def valid_branch(g, prev, prevpin, obj_pin, x, y):
    # 'Utilities|IsValid' names three nodes (the exec macro, the pure object / class functions): use whichever create_node gives
    # -> (node, exec pin when valid, exec pin when not valid)
    n = node(g, 'Utilities|IsValid', x, y)
    names = [str(p.get_pin_name()) for p in n.list_all_pins()]
    if 'InputObject' in names:
        link(prev, prevpin, exec_pin(n), None); link(obj_pin, None, n, 'InputObject')
        return n, 'Is Valid', 'Is Not Valid'
    if 'Object' in names and 'ReturnValue' in names:
        link(obj_pin, None, n, 'Object')
        br = branch(g, prev, prevpin, opin(n, 'ReturnValue'), x + 220, y)
        return br, 'then', 'else'
    BT.delete_node(n)
    raise RuntimeError('IsValid node has pins %s' % names)
def seq(g, prev, prevpin, n_out, x, y):
    s = node(g, find_tid(g, 'Sequence', 'Utilities|FlowControl|Sequence'), x, y)
    link(prev, prevpin, s, 'execute')
    for _ in range(8):
        if len([p for p in pins(s, OUT)]) >= n_out:
            break
        BT.add_node_pin(s)
    if len([p for p in pins(s, OUT)]) < n_out:
        raise RuntimeError('Sequence has %d outputs' % len(pins(s, OUT)))
    return s
def fade(g, prev, prevpin, a0, a1, dur, hold, x, y):
    pcm = node(g, find_tid(g, 'GetPlayerCameraManager', 'GetPlayerCameraManager'), x, y + 200)
    sf = node(g, find_tid(g, 'StartCameraFade', 'StartCameraFade'), x + 260, y)
    link(prev, prevpin, sf, 'execute'); link(pcm, 'ReturnValue', sf, 'self')
    setv(sf, 'FromAlpha', str(a0)); setv(sf, 'ToAlpha', str(a1)); setv(sf, 'Duration', str(dur))
    setv(sf, 'bHoldWhenFinished', 'true' if hold else 'false')
    return sf
def exec_tail(ev):
    # follow 'then' from an event to the last node of its chain
    n = ev
    for _ in range(200):
        nxt = None
        for p in pins(n, OUT):
            if str(p.get_pin_name()) == 'then' and p.list_connected_pins():
                nxt = p.list_connected_pins()[0].get_owning_node(); break
        if nxt is None:
            return n
        n = nxt
    return n
def node_xy(n):
    try:
        return int(n.get_editor_property('node_pos_x')), int(n.get_editor_property('node_pos_y'))
    except Exception:
        return 0, 0
def is_exec(p):
    try:
        return str(p.get_pin_type_display_string()).lower() == 'exec'
    except Exception:
        return str(p.get_pin_name()) in ('execute', 'then', 'exec', 'Pressed', 'Released')
def has_exec(n):
    return any(is_exec(p) for p in n.list_all_pins())
def owned_nodes(ev):
    # the nodes an event runs: its exec chain + the pure nodes (no exec pins) that feed their data inputs.
    # Unlike chain_nodes it does not walk backwards through exec / object links (11/24: chain_nodes from the OSC event went
    # OutputDelegate -> assign node -> Set OscServer -> CreateOSCServer -> the whole BeginPlay chain and deleted it)
    seen = {ev.get_path_name()}; out = []; stack = [ev]
    while stack:
        n = stack.pop()
        for p in n.list_all_pins():
            fwd_exec = p.get_pin_direction() == OUT and is_exec(p)
            data_in = p.get_pin_direction() == IN and not is_exec(p)
            if not (fwd_exec or data_in):
                continue
            for q in p.list_connected_pins():
                m = q.get_owning_node(); k = m.get_path_name()
                if k in seen or (data_in and has_exec(m)):
                    continue
                seen.add(k); out.append(m); stack.append(m)
    return out
def drop_orphans(g):
    n0 = 0
    for n in list(BT.find_nodes(g, '')):
        if isinstance(n, (unreal.K2Node_Event, unreal.K2Node_CustomEvent, unreal.K2Node_InputKey)):
            continue
        if sum(len(p.list_connected_pins()) for p in n.list_all_pins()) == 0:
            BT.delete_node(n); n0 += 1
    return n0
def lin_str(c):
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return '(SpecifiedColor=(R=%.5f,G=%.5f,B=%.5f,A=1.0),ColorUseRule=UseColor_Specified)' % (f(c[0]), f(c[1]), f(c[2]))
def set_cls(n, pname, cls_path):
    # class pins: load the class first, then check the pin really holds it (CLAUDE.md 4장)
    unreal.load_class(None, cls_path)
    p = pin(n, pname)
    p.set_pin_value(cls_path)
    if cls_path.split('.')[-1] not in str(p.get_pin_value()):
        raise RuntimeError('class pin %s empty (%s)' % (pname, p.get_pin_value()))
def first_in(n):
    return [p for p in pins(n, IN) if not is_exec(p)][0]
def WV(g, name, x, y):
    # widget variable (or any member) of this widget -> its output pin
    return pin(get_self(g, name, x, y), disp(name), True)
def MV(g, mgr_pin, var, x, y):
    # a BP_HomeManager variable read through Mgr
    return pin(get_ext(g, var, mgr_pin, x, y, 'BPHomeManager'), disp(var), True)
def set_vis(g, prev, prevpin, wpin, x, y, lit=None, cond=None, onv=VIS_ON):
    sv = node(g, find_tid(g, 'SetVisibility', 'Widget|SetVisibility'), x, y)
    link(prev, prevpin, sv, 'execute'); link(wpin, None, sv, 'self')
    if cond is not None:
        tv = node(g, find_tid(g, 'ToVisibility(Boolean)', 'Widget|ToVisibility(Boolean)'), x - 40, y + 220)
        link(cond, None, tv, 'bIsVisible'); setv(tv, 'TrueVisibility', onv); setv(tv, 'FalseVisibility', 'Collapsed')
        link(tv, 'ReturnValue', sv, 'InVisibility')
    else:
        setv(sv, 'InVisibility', lit)
    return sv
def set_text(g, prev, prevpin, wpin, tpin, x, y):
    st = node(g, find_tid(g, 'SetText(Text)', 'Widget|SetText(Text)'), x, y)
    link(prev, prevpin, st, 'execute'); link(wpin, None, st, 'self'); link(tpin, None, st, 'InText')
    return st
def set_opacity(g, prev, prevpin, wpin, vpin, x, y):
    so = node(g, find_tid(g, 'SetRenderOpacity', 'Widget|SetRenderOpacity'), x, y)
    link(prev, prevpin, so, 'execute'); link(wpin, None, so, 'self'); link(vpin, None, so, 'InOpacity')
    return so
def fmt_text(g, f, args, x, y):
    ft = node(g, find_tid(g, 'FormatText', 'Utilities|Text|FormatText'), x, y); setv(ft, 'Format', f)
    for k, a in enumerate(args):
        link(a, None, ft, str(k))
    return opin(ft, 'Result')
def int_text(g, ipin, x, y):
    n = node(g, find_tid(g, 'ToText(Integer)', 'Utilities|Text|ToText(Integer)'), x, y); link(ipin, None, n, 'Value')
    return opin(n, 'ReturnValue')
def to_float(g, ipin, x, y):
    n = node(g, find_tid(g, 'ToFloat(Integer)', 'Math|Conversions|ToFloat(Integer)'), x, y); link(ipin, None, n, 'InInt')
    return opin(n, 'ReturnValue')
def vec2(g, xp, yp, x, y, xl=None, yl=None):
    n = node(g, find_tid(g, 'MakeVector2D', 'Math|Vector2D|MakeVector2D'), x, y)
    if xp is not None:
        link(xp, None, n, 'X')
    else:
        setv(n, 'X', '%.4f' % xl)
    if yp is not None:
        link(yp, None, n, 'Y')
    else:
        setv(n, 'Y', '%.4f' % yl)
    return opin(n, 'ReturnValue')
def canvas_slot(g, wpin, x, y):
    n = node(g, find_tid(g, 'SlotasCanvasSlot', 'Slot|SlotasCanvasSlot', ctx=wpin), x, y); link(wpin, None, n, 'Widget')
    return opin(n, 'ReturnValue')
def slot_call(g, prev, prevpin, what, slot_pin, v_pin, x, y):
    n = node(g, find_tid(g, what, 'Layout|CanvasSlot|' + what, ctx=slot_pin), x, y)
    link(prev, prevpin, n, 'execute'); link(slot_pin, None, n, 'self')
    link(v_pin, None, n, 'InSize' if what == 'SetSize' else 'InPosition')
    return n
def tint(g, prev, prevpin, wpin, col, x, y):
    n = node(g, find_tid(g, 'SetBrushTintColor', 'Appearance|SetBrushTintColor', ctx=wpin), x, y)
    link(prev, prevpin, n, 'execute'); link(wpin, None, n, 'self')
    if not pin(n, 'TintColor').set_pin_value(col):
        raise RuntimeError('tint value refused')
    return n
def hud_screen(g, prev, prevpin, cls_name, x, y, zorder=0, start_tab=None, remove_self=False):
    # prev ▷ Create Widget (Owning Player = Get Owning Player) ▷ (StartTab) ▷ Add to Viewport (ZOrder) ▷ (Remove from Parent = this HUD)
    cw = node(g, find_tid(g, 'CreateWidget', 'UserInterface|CreateWidget'), x, y)
    set_cls(cw, 'Class', UIP + '/%s.%s_C' % (cls_name, cls_name))
    gop = node(g, find_tid(g, 'GetOwningPlayer', '|GetOwningPlayer', ['Pawn']), x - 60, y + 220); link(gop, 'ReturnValue', cw, 'OwningPlayer')
    link(prev, prevpin, cw, 'execute'); last = cw; x += 360
    if start_tab is not None:
        stb = set_ext(g, 'StartTab', opin(cw, 'ReturnValue'), x, y, 'WBPHome'); link(cw, 'then', stb, 'execute'); setv(stb, 'StartTab', str(start_tab))
        last = stb; x += 300
    av = node(g, find_tid(g, 'AddtoViewport', 'UserInterface|Viewport|AddtoViewport'), x, y)
    link(last, 'then', av, 'execute'); link(cw, 'ReturnValue', av, 'self')
    if zorder:
        setv(av, 'ZOrder', str(zorder))
    if not remove_self:
        return av
    rf = node(g, find_tid(g, 'RemovefromParent', 'Widget|RemovefromParent'), x + 300, y); link(av, 'then', rf, 'execute')
    return rf
