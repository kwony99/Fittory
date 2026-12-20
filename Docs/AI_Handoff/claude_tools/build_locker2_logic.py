# build_locker2_logic.py - logic of the new locker (mockups n11 / n12, 2026-11-24, HANDOFF 18-4)
#  steps (P['steps'], default all three):
#   'mgr'    BP_HomeManager: skins start locked (bUnlockAll false) and open one by one
#            - variables SkinsVersion (+1 on every lock change, WBP_Locker watches it), RewardOrder (editable) = [1, 4, 2, 3, 5]
#              (요리사 3일 / 세일러 7일 / 탐험가 14일 / 경찰 21일 / 겨울 28일 - the order the training rewards open them), bKeyUnlocked
#            - LoadSkins rebuilt: + if the saved skin is locked -> EquipSkin(0) (the default again)
#            - UnlockNextSkin: the first locked skin in RewardOrder -> open + save (test key K)
#            - RelockSkins: every skin but the default locked again + EquipSkin(0) (test key L)
#            - StartLocker / StopLocker: camera switch under a short black fade (0.18 s out, 0.3 s in) - the locker camera has the
#              room picture (post process, locker2_backdrop.py), a half blend would show it half way; the bunny turns at once
#            - K / L key events (Auto Receive Input = Player 0 on the class default and the L_Home instance)
#   'locker' WBP_Locker graph (after locker2_prep.py + build_home_ui.py with Docs/UI_Source/Locker/spec_v2/):
#            Construct (manager, StartLocker, equipped = chosen, card arrays) / Tick (SkinsVersion changed -> Refresh) /
#            Refresh (card looks: chosen frame + brown back, worn check, picture or grey + lock; label; one of the 3 buttons) /
#            SelectCard (open skin -> the bunny tries it on and faces the camera; locked -> only the card and "N일차 훈련 보상") /
#            장착하기 -> EquipSkin / 나가기 -> StopLocker + WBP_Home
#   'level'  L_Home HomeManager instance: RewardOrder, Auto Receive Input, bUnlockAll false, LockerYaw 62 -> Save Current Level
#  Not in Play, L_Home open:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_locker2_logic.py',encoding='utf-8').read())
#  Log 'CLAUDE| L2L'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType
def L(*a):
    unreal.log('CLAUDE| L2L ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('rebuild', True); P.setdefault('steps', ['mgr', 'locker', 'level'])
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
REWARD_ORDER = [1, 4, 2, 3, 5]
NAMES = ['기본', '요리사', '탐험가', '경찰', '세일러', '겨울']
REWARD_DAYS = [0, 3, 14, 21, 7, 28]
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
    return pt
try:
    LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if LES.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    # ================= BP_HomeManager =================
    if 'mgr' in P['steps']:
        bp = unreal.load_asset(MGR_PATH)
        ensure_var(bp, 'SkinsVersion', 'int')
        ensure_var(bp, 'RewardOrder', 'int', array=True, editable=True)
        ensure_var(bp, 'bKeyUnlocked', 'bool')
        for fn in ('UnlockNextSkin', 'RelockSkins'):
            clear_graph(BT.add_function_graph(bp, fn), keep_entry=True)
        clear_graph(BT.add_function_graph(bp, 'LoadSkins'), keep_entry=True)
        BT.compile_blueprint(bp)
        # ---- LoadSkins: save -> Save, SkinUnlocked ([0] always open), CurrentSkin (clamped);
        #      the saved skin open (or bUnlockAll) -> ApplySkin(CurrentSkin), locked -> EquipSkin(0) ----
        g = fgraph(bp, 'LoadSkins', True)
        en = entry(g); en.set_node_pos(IP(0, 0))
        ll = call(g, 'LoadLocker', 'LoadLocker', 220, 0); link(en, 'then', ll, 'execute')
        ss = set_self(g, 'Save', 520, 0); link(ll, 'then', ss, 'execute'); link(opin(ll, 'Locker'), None, ss, 'Save')
        gsv = get_self(g, 'Save', 520, 220)
        gun = get_ext(g, 'Unlocked', opin(gsv, 'Save'), 760, 220, 'SG')
        gms = get_self(g, 'SkinMeshes', 760, 380)
        ln = node(g, find_tid(g, 'Length', 'Utilities|Array|Length'), 1000, 380); link(gms, 'SkinMeshes', ln, 'TargetArray')
        rz = node(g, find_tid(g, 'Resize', 'Utilities|Array|Resize'), 1000, 0)
        link(ss, 'then', rz, 'execute'); link(gun, 'Unlocked', rz, 'TargetArray'); link(ln, 'ReturnValue', rz, 'Size')
        sa = node(g, find_tid(g, 'SetArrayElem', 'Utilities|Array|SetArrayElem'), 1300, 0)
        link(rz, 'then', sa, 'execute'); link(gun, 'Unlocked', sa, 'TargetArray'); setv(sa, 'Index', '0'); setv(sa, 'Item', 'true')
        su = set_self(g, 'SkinUnlocked', 1600, 0); link(sa, 'then', su, 'execute'); link(gun, 'Unlocked', su, 'SkinUnlocked')
        geq = get_ext(g, 'EquippedSkin', opin(gsv, 'Save'), 1600, 220, 'SG')
        sub = node(g, find_tid(g, 'Subtract', 'Utilities|Operators|Subtract'), 1600, 380); link(ln, 'ReturnValue', sub, 'A'); setv(sub, 'B', '1')
        cl = node(g, find_tid(g, 'Clamp(Integer)', 'Math|Integer|Clamp(Integer)'), 1860, 220)
        link(geq, 'EquippedSkin', cl, 'Value'); setv(cl, 'Min', '0'); link(sub, 'ReturnValue', cl, 'Max')
        sc = set_self(g, 'CurrentSkin', 2100, 0); link(su, 'then', sc, 'execute'); link(cl, 'ReturnValue', sc, 'CurrentSkin')
        gsu = get_self(g, 'SkinUnlocked', 2100, 260)
        op = arr_item(g, gsu, 'SkinUnlocked', opin(sc, 'Output_Get'), 2340, 260)
        gal = get_self(g, 'bUnlockAll', 2340, 420)
        ok = bool_or(g, opin(gal, 'bUnlockAll'), op, 2580, 300)
        br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 2400, 0); link(sc, 'then', br, 'execute'); link(ok, None, br, 'Condition')
        ap = call(g, 'ApplySkin', 'CallFunction|ApplySkin', 2800, 0); link(br, 'then', ap, 'execute'); link(sc, 'Output_Get', ap, 'Index')
        e0 = call(g, 'EquipSkin', 'CallFunction|EquipSkin', 2800, 220); link(br, 'else', e0, 'execute'); setv(e0, 'Index', '0')
        BT.compile_blueprint(bp)
        # ---- UnlockNextSkin (K): first locked skin in RewardOrder -> SkinUnlocked + save, SkinsVersion + 1, message ----
        g = fgraph(bp, 'UnlockNextSkin', True)
        en = entry(g); en.set_node_pos(IP(0, 0))
        sk0 = set_self(g, 'bKeyUnlocked', 220, 0); link(en, 'then', sk0, 'execute'); setv(sk0, 'bKeyUnlocked', 'false')
        fe = node(g, find_tid(g, 'ForEachLoopWithBreak', 'ForEachLoopwithBreak'), 500, 0)   # type id: 'Utilities|Array|ForEachLoopwithBreak'
        try:
            fe_in = pin(fe, 'Exec')
        except RuntimeError:
            fe_in = exec_pin(fe)
        link(sk0, 'then', fe_in, None)
        gro = get_self(g, 'RewardOrder', 300, 220); link(gro, 'RewardOrder', fe, 'Array')
        el = opin(fe, 'Array Element')
        gsu = get_self(g, 'SkinUnlocked', 800, 260)
        isopen = arr_item(g, gsu, 'SkinUnlocked', el, 1000, 260)
        br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 1000, 0); link(fe, 'LoopBody', br, 'execute'); link(isopen, None, br, 'Condition')
        s1 = node(g, find_tid(g, 'SetArrayElem', 'Utilities|Array|SetArrayElem'), 1300, 0)
        link(br, 'else', s1, 'execute'); link(gsu, 'SkinUnlocked', s1, 'TargetArray'); link(el, None, s1, 'Index'); setv(s1, 'Item', 'true')
        gsv = get_self(g, 'Save', 1300, 300)
        gun = get_ext(g, 'Unlocked', opin(gsv, 'Save'), 1500, 300, 'SG')
        s2 = node(g, find_tid(g, 'SetArrayElem', 'Utilities|Array|SetArrayElem'), 1600, 0)
        link(s1, 'then', s2, 'execute'); link(gun, 'Unlocked', s2, 'TargetArray'); link(el, None, s2, 'Index'); setv(s2, 'Item', 'true')
        sl = call(g, 'SaveLocker', 'SaveLocker', 1900, 0); link(s2, 'then', sl, 'execute'); link(opin(gsv, 'Save'), None, sl, 'Locker')
        gv = get_self(g, 'SkinsVersion', 2150, 220)
        ad = node(g, find_tid(g, 'Add', 'Utilities|Operators|Add'), 2350, 220); link(gv, 'SkinsVersion', ad, 'A'); setv(ad, 'B', '1')
        sv = set_self(g, 'SkinsVersion', 2200, 0); link(sl, 'then', sv, 'execute'); link(ad, 'ReturnValue', sv, 'SkinsVersion')
        pt = print_text(g, sv, 'then', '테스트 (K): {0}번 스킨 열림', el, 2500, 0)
        sk1 = set_self(g, 'bKeyUnlocked', 2900, 0); link(pt, 'then', sk1, 'execute'); setv(sk1, 'bKeyUnlocked', 'true')
        link(sk1, 'then', fe, 'Break')
        gk = get_self(g, 'bKeyUnlocked', 800, 600)
        br2 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 1000, 600); link(fe, 'Completed', br2, 'execute'); link(gk, 'bKeyUnlocked', br2, 'Condition')
        print_text(g, br2, 'else', '테스트 (K): 더 열 스킨이 없어요', None, 1300, 600)
        BT.compile_blueprint(bp)
        # ---- RelockSkins (L): skins 1.. locked again (SkinUnlocked + save), EquipSkin(0), SkinsVersion + 1, message ----
        g = fgraph(bp, 'RelockSkins', True)
        en = entry(g); en.set_node_pos(IP(0, 0))
        fl = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 400, 0)
        link(en, 'then', fl, 'execute'); setv(fl, 'FirstIndex', '1')
        gms = get_self(g, 'SkinMeshes', 0, 220)
        ln = node(g, find_tid(g, 'Length', 'Utilities|Array|Length'), 160, 220); link(gms, 'SkinMeshes', ln, 'TargetArray')
        sub = node(g, find_tid(g, 'Subtract', 'Utilities|Operators|Subtract'), 300, 220); link(ln, 'ReturnValue', sub, 'A'); setv(sub, 'B', '1')
        link(sub, 'ReturnValue', fl, 'LastIndex')
        gsu = get_self(g, 'SkinUnlocked', 700, 220)
        s1 = node(g, find_tid(g, 'SetArrayElem', 'Utilities|Array|SetArrayElem'), 900, 0)
        link(fl, 'LoopBody', s1, 'execute'); link(gsu, 'SkinUnlocked', s1, 'TargetArray'); link(fl, 'Index', s1, 'Index'); setv(s1, 'Item', 'false')
        gsv = get_self(g, 'Save', 900, 300)
        gun = get_ext(g, 'Unlocked', opin(gsv, 'Save'), 1100, 300, 'SG')
        s2 = node(g, find_tid(g, 'SetArrayElem', 'Utilities|Array|SetArrayElem'), 1200, 0)
        link(s1, 'then', s2, 'execute'); link(gun, 'Unlocked', s2, 'TargetArray'); link(fl, 'Index', s2, 'Index'); setv(s2, 'Item', 'false')
        e0 = call(g, 'EquipSkin', 'CallFunction|EquipSkin', 900, 600); link(fl, 'Completed', e0, 'execute'); setv(e0, 'Index', '0')
        gv = get_self(g, 'SkinsVersion', 1150, 800)
        ad = node(g, find_tid(g, 'Add', 'Utilities|Operators|Add'), 1350, 800); link(gv, 'SkinsVersion', ad, 'A'); setv(ad, 'B', '1')
        sv = set_self(g, 'SkinsVersion', 1200, 600); link(e0, 'then', sv, 'execute'); link(ad, 'ReturnValue', sv, 'SkinsVersion')
        print_text(g, sv, 'then', '테스트 (L): 기본 스킨만 남기고 다시 잠금', None, 1500, 600)
        BT.compile_blueprint(bp)
        # ---- event graph: StartLocker / StopLocker under a black fade, K / L keys ----
        g = BT.get_graph(bp, 'EventGraph')
        evs = {}
        for n in BT.find_nodes(g, '', unreal.K2Node_CustomEvent.static_class()):
            t = str(n.get_node_title()).replace('\n', ' ').split(' ')[0]
            evs[t] = n
        for name in ('StartLocker', 'StopLocker'):
            ev = evs.get(name)
            if ev is None:
                raise RuntimeError('no event ' + name + ' in ' + str(list(evs.keys())))
            old = chain_nodes(ev)
            L(name, 'old chain', len(old), [str(n.get_node_title()).replace('\n', ' ')[:30] for n in old])
            for n in old:
                BT.delete_node(n)
        for n in list(BT.find_nodes(g, '', unreal.K2Node_InputKey.static_class())):
            t = str(n.get_node_title())
            if t.strip() in ('K', 'L'):
                BT.delete_node(n); L('old key node removed', t)
        def fade(prev, prevpin, a0, a1, dur, hold, x, y):
            pcm = node(g, find_tid(g, 'GetPlayerCameraManager', 'GetPlayerCameraManager'), x, y + 200)
            sf = node(g, find_tid(g, 'StartCameraFade', 'StartCameraFade'), x + 260, y)
            link(prev, prevpin, sf, 'execute'); link(pcm, 'ReturnValue', sf, 'self')
            setv(sf, 'FromAlpha', str(a0)); setv(sf, 'ToAlpha', str(a1)); setv(sf, 'Duration', str(dur))
            setv(sf, 'bHoldWhenFinished', 'true' if hold else 'false')
            return sf
        for name, on, cam, yawv in [('StartLocker', 'true', 'LockerCam', 'LockerYaw'), ('StopLocker', 'false', 'HomeCam', 'HomeYaw')]:
            ev = evs[name]
            try:
                ex, ey = int(ev.get_editor_property('node_pos_x')), int(ev.get_editor_property('node_pos_y'))
            except Exception:
                ex, ey = 0, 1500 if name == 'StartLocker' else 1920
            so = set_self(g, 'bLockerOn', ex + 260, ey); link(ev, 'then', so, 'execute'); setv(so, 'bLockerOn', on)
            f1 = fade(so, 'then', 0.0, 1.0, 0.18, True, ex + 520, ey)
            dl = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay', ['Until']), ex + 1080, ey)
            link(f1, 'then', dl, 'execute'); setv(dl, 'Duration', '0.18')
            prev = dl; x = ex + 1340
            if name == 'StopLocker':
                gcs = get_self(g, 'CurrentSkin', x, ey + 200)
                ap = call(g, 'ApplySkin', 'CallFunction|ApplySkin', x, ey); link(dl, 'then', ap, 'execute'); link(gcs, 'CurrentSkin', ap, 'Index')
                prev = ap; x += 300
            pc = node(g, find_tid(g, 'GetPlayerController', '|GetPlayerController'), x, ey + 200)
            gc = get_self(g, cam, x + 200, ey + 300)
            vt = node(g, find_tid(g, 'SetViewTargetwithBlend', 'SetViewTargetwithBlend'), x + 300, ey)
            link(prev, 'then', vt, 'execute'); link(pc, 'ReturnValue', vt, 'self'); link(gc, cam, vt, 'NewViewTarget'); setv(vt, 'BlendTime', '0.0')
            gy = get_self(g, yawv, x + 620, ey + 220)
            sty = set_self(g, 'TurnYaw', x + 640, ey); link(vt, 'then', sty, 'execute'); link(gy, yawv, sty, 'TurnYaw')
            gb = get_self(g, 'Bunny', x + 900, ey + 220)
            mr = node(g, find_tid(g, 'MakeRotator', 'Math|Rotator|MakeRotator'), x + 900, ey + 320); link(sty, 'Output_Get', mr, 'Yaw')
            sr = node(g, find_tid(g, 'SetActorRotation', 'Transformation|SetActorRotation'), x + 1100, ey)
            link(sty, 'then', sr, 'execute'); link(gb, 'Bunny', sr, 'self'); link(mr, 'ReturnValue', sr, 'NewRotation')
            fade(sr, 'then', 1.0, 0.0, 0.3, False, x + 1400, ey)
        # test keys
        y0 = 3600
        for i, (key, fn) in enumerate([('K', 'UnlockNextSkin'), ('L', 'RelockSkins')]):
            kn = node(g, 'Input|KeyboardEvents|' + key, 0, y0 + i * 260)
            c = call(g, fn, 'CallFunction|' + fn, 320, y0 + i * 260); link(kn, 'Pressed', c, 'execute')
        BT.compile_blueprint(bp)
        cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
        cdo.set_editor_property('bUnlockAll', False)
        cdo.set_editor_property('LockerYaw', 62.0)
        cdo.set_editor_property('RewardOrder', REWARD_ORDER)
        cdo.set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
        compile_save(bp, MGR_PATH)
        cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
        L('BP_HomeManager done', 'bUnlockAll', cdo.get_editor_property('bUnlockAll'), 'LockerYaw', cdo.get_editor_property('LockerYaw'),
          'RewardOrder', list(cdo.get_editor_property('RewardOrder')), 'input', cdo.get_editor_property('auto_receive_input'))
    # ================= WBP_Locker =================
    if 'locker' in P['steps']:
        path = UIP + '/WBP_Locker'
        w = unreal.load_asset(path)
        mgrc = unreal.load_object(None, MGR_CLS)
        ensure_var(w, 'Mgr', 'obj', mgrc)
        ensure_var(w, 'Selected', 'int'); ensure_var(w, 'Equipped', 'int'); ensure_var(w, 'SeenVersion', 'int')
        ensure_var(w, 'Names', 'text', array=True, editable=True)
        ensure_var(w, 'RewardDays', 'int', array=True, editable=True)
        ARRS = [('CardSelBgs', 'Card%dSelBg'), ('CardSelFrames', 'Card%dSelFrame'), ('CardChecks', 'Card%dCheck'), ('CardHeads', 'Card%dHead'), ('CardLocks', 'Card%dLock')]
        for nm, _ in ARRS:
            ensure_var(w, nm, 'obj', unreal.CanvasPanel, array=True)
        if P['rebuild']:
            clear_graph(BT.get_graph(w, 'EventGraph'))
            for fn in ('Refresh', 'SelectCard'):
                clear_graph(BT.add_function_graph(w, fn), keep_entry=True)
        BT.compile_blueprint(w)
        refresh_types(w)
        # ---- Refresh ----
        g = fgraph(w, 'Refresh', P['rebuild'])
        en = entry(g); en.set_node_pos(IP(0, 0))
        fl = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 260, 0)
        link(en, 'then', fl, 'execute'); setv(fl, 'FirstIndex', '0'); setv(fl, 'LastIndex', '5')
        idx = opin(fl, 'Index')
        gmg = get_self(g, 'Mgr', 260, 420)
        gall = get_ext(g, 'bUnlockAll', opin(gmg, 'Mgr'), 480, 420, 'BPHomeManager')
        gsu = get_ext(g, 'SkinUnlocked', opin(gmg, 'Mgr'), 480, 540, 'BPHomeManager')
        gsel = get_self(g, 'Selected', 480, 660); geq = get_self(g, 'Equipped', 480, 760)
        open_i = bool_or(g, opin(gall, 'bUnlockAll'), arr_item(g, gsu, 'SkinUnlocked', idx, 700, 560), 940, 520)
        lock_i = bool_not(g, open_i, 1160, 560)
        sel_i = int_eq(g, idx, opin(gsel, 'Selected'), 940, 680)
        eq_i = int_eq(g, idx, opin(geq, 'Equipped'), 940, 800)
        prev, prevpin, x = fl, 'LoopBody', 1400
        for (arr, _), cond in zip(ARRS, [sel_i, sel_i, eq_i, open_i, lock_i]):
            ga = get_self(g, arr, x, 220)
            item = arr_item(g, ga, arr, idx, x + 200, 220)
            tv = node(g, find_tid(g, 'ToVisibility(Boolean)', 'Widget|ToVisibility(Boolean)'), x + 200, 360)
            link(cond, None, tv, 'bIsVisible'); setv(tv, 'TrueVisibility', VIS_ON); setv(tv, 'FalseVisibility', 'Collapsed')
            sv = node(g, find_tid(g, 'SetVisibility', 'Widget|SetVisibility'), x + 440, 0)
            link(prev, prevpin, sv, 'execute'); link(item, None, sv, 'self'); link(tv, 'ReturnValue', sv, 'InVisibility')
            prev, prevpin, x = sv, 'then', x + 640
        # Completed: label, locked text, the bottom button
        y = 1300
        gsel2 = get_self(g, 'Selected', 400, y + 300)
        gnm = get_self(g, 'Names', 600, y + 200)
        nm_t = arr_item(g, gnm, 'Names', opin(gsel2, 'Selected'), 800, y + 200)
        ft = node(g, find_tid(g, 'FormatText', 'Utilities|Text|FormatText'), 1000, y + 200); setv(ft, 'Format', '{0} 스킨'); link(nm_t, None, ft, '0')
        glb = get_self(g, 'SkinLabel', 1000, y + 360)
        st = node(g, find_tid(g, 'SetText(Text)', 'Widget|SetText(Text)'), 1300, y)
        link(fl, 'Completed', st, 'execute'); link(glb, 'SkinLabel', st, 'self'); link(ft, 'Result', st, 'InText')
        grd = get_self(g, 'RewardDays', 1500, y + 200)
        day = arr_item(g, grd, 'RewardDays', opin(gsel2, 'Selected'), 1700, y + 200)
        ft2 = node(g, find_tid(g, 'FormatText', 'Utilities|Text|FormatText'), 1900, y + 200); setv(ft2, 'Format', '{0}일차 훈련 보상'); link(day, None, ft2, '0')
        glt = get_self(g, 'LockedText', 1900, y + 360)
        st2 = node(g, find_tid(g, 'SetText(Text)', 'Widget|SetText(Text)'), 2200, y)
        link(st, 'then', st2, 'execute'); link(glt, 'LockedText', st2, 'self'); link(ft2, 'Result', st2, 'InText')
        gmg2 = get_self(g, 'Mgr', 2200, y + 500)
        gall2 = get_ext(g, 'bUnlockAll', opin(gmg2, 'Mgr'), 2400, y + 500, 'BPHomeManager')
        gsu2 = get_ext(g, 'SkinUnlocked', opin(gmg2, 'Mgr'), 2400, y + 620, 'BPHomeManager')
        open_s = bool_or(g, opin(gall2, 'bUnlockAll'), arr_item(g, gsu2, 'SkinUnlocked', opin(gsel2, 'Selected'), 2620, y + 640), 2860, y + 560)
        geq2 = get_self(g, 'Equipped', 2400, y + 760)
        on_s = int_eq(g, opin(gsel2, 'Selected'), opin(geq2, 'Equipped'), 2620, y + 780)
        can_eq = bool_and(g, open_s, bool_not(g, on_s, 2860, y + 800), 3080, y + 640)
        lock_s = bool_not(g, open_s, 3080, y + 760)
        vis_chain(g, st2, 'then', [('Btn_Equip', can_eq, 'Visible'), ('EquipOn', on_s, VIS_ON), ('EquipLocked', lock_s, VIS_ON)], 2500, y)
        BT.compile_blueprint(w)
        # ---- SelectCard(Index) ----
        g = fgraph(w, 'SelectCard', P['rebuild']); fparam(g, 'Index', 'int')
        en = entry(g); en.set_node_pos(IP(0, 0))
        ss = set_self(g, 'Selected', 260, 0); link(en, 'then', ss, 'execute'); link(en, 'Index', ss, 'Selected')
        gmg = get_self(g, 'Mgr', 260, 240)
        gall = get_ext(g, 'bUnlockAll', opin(gmg, 'Mgr'), 480, 240, 'BPHomeManager')
        gsu = get_ext(g, 'SkinUnlocked', opin(gmg, 'Mgr'), 480, 360, 'BPHomeManager')
        op = bool_or(g, opin(gall, 'bUnlockAll'), arr_item(g, gsu, 'SkinUnlocked', pin(en, 'Index', True), 700, 380), 920, 300)
        br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 560, 0); link(ss, 'then', br, 'execute'); link(op, None, br, 'Condition')
        ap = call(g, 'ApplySkin', 'BPHomeManager', 900, 0); link(br, 'then', ap, 'execute'); link(gmg, 'Mgr', ap, 'self'); link(en, 'Index', ap, 'Index')
        gly = get_ext(g, 'LockerYaw', opin(gmg, 'Mgr'), 1150, 220, 'BPHomeManager')
        sty = set_ext(g, 'TurnYaw', opin(gmg, 'Mgr'), 1200, 0, 'BPHomeManager'); link(ap, 'then', sty, 'execute'); link(gly, 'LockerYaw', sty, 'TurnYaw')
        r1 = call(g, 'Refresh', 'CallFunction|Refresh', 1500, 0); link(sty, 'then', r1, 'execute')
        r2 = call(g, 'Refresh', 'CallFunction|Refresh', 900, 300); link(br, 'else', r2, 'execute')
        BT.compile_blueprint(w)
        # ---- event graph ----
        g = BT.get_graph(w, 'EventGraph')
        cst = node(g, find_tid(g, 'EventConstruct', 'UserInterface|EventConstruct', ['Pre']), 0, 0)
        ga = node(g, find_tid(g, 'GetActorOfClass', 'GetActorOfClass'), 260, 0); setv(ga, 'ActorClass', MGR_CLS); link(cst, 'then', ga, 'execute')
        sm = set_self(g, 'Mgr', 560, 0); link(ga, 'then', sm, 'execute'); link(ga, 'ReturnValue', sm, 'Mgr')
        sl = node(g, find_tid(g, 'StartLocker', 'BPHomeManager|StartLocker'), 820, 0); link(sm, 'then', sl, 'execute'); link(sm, 'Output_Get', sl, 'self')
        gcs = get_ext(g, 'CurrentSkin', opin(sm, 'Output_Get'), 1080, 220, 'BPHomeManager')
        se = set_self(g, 'Equipped', 1120, 0); link(sl, 'then', se, 'execute'); link(gcs, 'CurrentSkin', se, 'Equipped')
        ssel = set_self(g, 'Selected', 1380, 0); link(se, 'then', ssel, 'execute'); link(se, 'Output_Get', ssel, 'Selected')
        gsvn = get_ext(g, 'SkinsVersion', opin(sm, 'Output_Get'), 1600, 220, 'BPHomeManager')
        sver = set_self(g, 'SeenVersion', 1640, 0); link(ssel, 'then', sver, 'execute'); link(gsvn, 'SkinsVersion', sver, 'SeenVersion')
        prev = sver; x = 1900
        for arr, fmt in ARRS:
            mk = node(g, find_tid(g, 'MakeArray', 'Utilities|Array|MakeArray'), x, 260)
            for k in range(5):
                BT.add_node_pin(mk)
            for k in range(6):
                gk = get_self(g, fmt % k, x - 220, 260 + k * 90)
                link(gk, fmt % k, mk, '[%d]' % k)
            sa = set_self(g, arr, x + 200, 0); link(prev, 'then', sa, 'execute'); link(mk, 'Array', sa, arr)
            prev = sa; x += 520
        rf = call(g, 'Refresh', 'CallFunction|Refresh', x, 0); link(prev, 'then', rf, 'execute')
        # Tick: the manager changed the locks (K / L, later the training rewards) -> Refresh
        tk = node(g, find_any(g, [('EventTick', 'UserInterface|EventTick'), ('EventTick', 'EventTick'), ('Tick', 'Tick')]), 0, 700)
        gm3 = get_self(g, 'Mgr', 200, 900)
        iv = node(g, 'Utilities|IsValid', 300, 700); link(tk, 'then', iv, 'exec'); link(gm3, 'Mgr', iv, 'InputObject')
        gv3 = get_ext(g, 'SkinsVersion', opin(gm3, 'Mgr'), 560, 900, 'BPHomeManager')
        gsn = get_self(g, 'SeenVersion', 560, 1000)
        ne = node(g, find_any(g, [('NotEqual(!=)', 'Operators|NotEqual'), ('!=', 'Operators'), ('NotEqual', None)]), 800, 920)
        link(gv3, 'SkinsVersion', ne, 'A'); link(gsn, 'SeenVersion', ne, 'B')
        br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 640, 700); link(iv, 'Is Valid', br, 'execute'); link(ne, 'ReturnValue', br, 'Condition')
        ssn = set_self(g, 'SeenVersion', 900, 700); link(br, 'then', ssn, 'execute'); link(gv3, 'SkinsVersion', ssn, 'SeenVersion')
        gcs3 = get_ext(g, 'CurrentSkin', opin(gm3, 'Mgr'), 1100, 900, 'BPHomeManager')
        seq = set_self(g, 'Equipped', 1160, 700); link(ssn, 'then', seq, 'execute'); link(gcs3, 'CurrentSkin', seq, 'Equipped')
        r3 = call(g, 'Refresh', 'CallFunction|Refresh', 1420, 700); link(seq, 'then', r3, 'execute')
        # cards
        for i in range(6):
            e = on_click(w, g, 'Btn_Card%d' % i, 0, 1300 + i * 200)
            c = call(g, 'SelectCard', 'CallFunction|SelectCard', 360, 1300 + i * 200); link(e, 'then', c, 'execute'); setv(c, 'Index', str(i))
        # 장착하기 ▷ Mgr.EquipSkin(Selected) ▷ Mgr.TurnYaw = Mgr.LockerYaw ▷ Equipped = Selected ▷ Refresh
        y = 2600
        e = on_click(w, g, 'Btn_Equip', 0, y)
        gmg = get_self(g, 'Mgr', 200, y + 200); gsel = get_self(g, 'Selected', 200, y + 300)
        eqc = call(g, 'EquipSkin', 'BPHomeManager', 400, y); link(e, 'then', eqc, 'execute'); link(gmg, 'Mgr', eqc, 'self'); link(gsel, 'Selected', eqc, 'Index')
        gly = get_ext(g, 'LockerYaw', opin(gmg, 'Mgr'), 680, y + 220, 'BPHomeManager')
        sty = set_ext(g, 'TurnYaw', opin(gmg, 'Mgr'), 720, y, 'BPHomeManager'); link(eqc, 'then', sty, 'execute'); link(gly, 'LockerYaw', sty, 'TurnYaw')
        se2 = set_self(g, 'Equipped', 1040, y); link(sty, 'then', se2, 'execute'); link(gsel, 'Selected', se2, 'Equipped')
        rf2 = call(g, 'Refresh', 'CallFunction|Refresh', 1300, y); link(se2, 'then', rf2, 'execute')
        # 나가기 ▷ Mgr.StopLocker ▷ WBP_Home ▷ remove this screen
        y = 3000
        e = on_click(w, g, 'Btn_Exit', 0, y)
        gmg = get_self(g, 'Mgr', 200, y + 160)
        stp = node(g, find_tid(g, 'StopLocker', 'BPHomeManager|StopLocker'), 400, y); link(e, 'then', stp, 'execute'); link(gmg, 'Mgr', stp, 'self')
        go_screen(g, stp, 'WBP_Home', 760, y)
        BT.compile_blueprint(w)
        cdo = unreal.get_default_object(unreal.load_object(None, path + '.WBP_Locker_C'))
        cdo.set_editor_property('Names', [unreal.Text(t) for t in NAMES])
        cdo.set_editor_property('RewardDays', REWARD_DAYS)
        compile_save(w, path)
        cdo = unreal.get_default_object(unreal.load_object(None, path + '.WBP_Locker_C'))
        L('WBP_Locker done', [str(t) for t in cdo.get_editor_property('Names')], list(cdo.get_editor_property('RewardDays')), 'vars', var_names(w))
    # ================= L_Home instance =================
    if 'level' in P['steps']:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        if world.get_name() != 'L_Home':
            raise RuntimeError('open L_Home first (now %s)' % world.get_name())
        EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        mgrs = [a for a in EAS.get_all_level_actors() if a.get_class().get_name() == 'BP_HomeManager_C']
        for a in mgrs:
            a.set_editor_property('RewardOrder', REWARD_ORDER)
            a.set_editor_property('bUnlockAll', False)
            a.set_editor_property('LockerYaw', 62.0)
            a.set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
            L('instance', a.get_actor_label(), list(a.get_editor_property('RewardOrder')), a.get_editor_property('bUnlockAll'),
              a.get_editor_property('LockerYaw'), a.get_editor_property('auto_receive_input'))
        L('save level', LES.save_current_level())
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
