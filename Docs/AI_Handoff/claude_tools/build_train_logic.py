# build_train_logic.py - logic of the training screen (mockups n06 / n07, 2026-11-24, HANDOFF 18-6)
# 🆕 (2026-11-24 밤, phase 6) after 'mgr' here, run build_train_record.py again (its 'mgr' hooks into graphs this script rebuilds:
#     StartTraining -> MarkStart, BeginPlay -> LoadTraining, FinishExit = RecordSession + ShowDone, L -> ResetTraining). HANDOFF 18-7
#  steps (P['steps'], default all):
#   'mgr'    BP_HomeManager: one training session at a time (state the HUD reads: TrainOn / TrainPaused / TrainBlocked / TrainSwitching /
#            TrainDone, TrainIdx, CurEx / CurKind / CurTarget, TrainCount / TrainLeft / TrainRight, TrainTime, TrainLine (the bunny's line),
#            ToastText / ToastWarn / ToastSeq (an 알림 each time ToastSeq goes up), TrainVersion (+1 on every change))
#            - functions: HandleMotion(Motion, Dir) (only while counting; squatup -> 스쿼트 · 와이드, jumpsquat -> 점프 스쿼트, stretch +-1 ->
#              오블리크 each side up to target / 2, squatfail -> orange 알림; 🆕 phase 7: lunge +-1 -> 런지 (any foot +1, TrainLeft / TrainRight
#              for the pill), lungefail -> orange "조금 더 깊이 내려가 봐요" in the lunge only), AddRep, Counted, BeginSwitch (2 s "○○ 끝! 다음은 △△야!" or
#              훈련 끝 3 s), NextExercise, SkipExercise (N, the lunge), PauseTrain / ResumeTrain (bunny time dilation 0 / 1), TrainTick(Dt)
#              (TrainTime, switch / finish countdowns, waiting for the camera calibration), FinishExit (StopTraining + 훈련소 설정),
#              TrainToast, SetCur, ResetSession
#            - StartTraining: new session from the first exercise, camera re-calibration, black fade to HomeCamTrain, first exercise anim
#            - StopTraining: session off, black fade to HomeCam
#            - BeginPlay: OSC server 0.0.0.0:7000 (runner_pose.py) -> OnOscMessageReceived_Event -> HandleMotion(method, int 0)
#            - EndPlay: stop the OSC server (L_MainStage's GameManager opens the same port next)
#            - keys U (squat) J (jump squat) I / O (oblique right / left) N (next exercise) E (camera re-calibration)
#   'hud'    WBP_TrainingHUD graph (after hud2_prep.py + build_home_ui.py with Docs/UI_Source/Training/spec/): it only shows the manager's state
#            - Construct: Mgr (Get Actor Of Class) ▷ Mgr.TrainHud = self ▷ widget arrays (rows, segments, banners) ▷ Refresh
#            - Tick: TrainVersion changed -> Refresh / ToastSeq changed -> 알림 (green ToastGood or orange ToastWarn, 1.2 s, fade 0.2 s) /
#              gift or calendar popup in the viewport -> Mgr.TrainBlocked (no counting)
#            - Refresh: '1 / N', N segments in the 868..1093 track (done + now orange), rows (name, count, square icon ExIconsSq,
#              now = brown, done = check + 60 %), banner of the exercise, count / '/ 15회', side pill (oblique L / R, 🆕 lunge "왼발 n  ·  오른발 n",
#              kind 2 = N key text),
#              운동 순서 panel height for N rows, the bunny's line, pause popup
#            - buttons: 일시정지 / 계속하기 (PauseTrain / ResumeTrain), 홈 화면으로 (StopTraining + WBP_Home on the 훈련소 tab),
#              선물 / 달력 (old popups, ZOrder 10), 내 자세 보기 ^ / v (fold / unfold the camera panel, counting goes on)
#   'level'  L_Home HomeManager instance values (ExKinds / ExAnims / ExCues / TrainYaw 60) -> Save Current Level
#   'check'  BP_HomeManager event graph: each training node once (TrainTick 1, HandleMotion 5, SkipExercise 1, one OSC set,
#            EndPlay 1, keys U J I O N E 1 each) - reruns must not stack nodes (11/24: three TrainTick calls = 3x time)
#  Not in Play, L_Home open:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_train_logic.py',encoding='utf-8').read())
#  Log 'CLAUDE| TRL'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType
def L(*a):
    unreal.log('CLAUDE| TRL ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('rebuild', True); P.setdefault('steps', ['mgr', 'hud', 'level', 'check'])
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

# ---------------- phase 5 (training HUD) ----------------
ANIMP = '/Game/_SourceArt/bunny_v3/Anims/'
EX_KINDS = [0, 1, 4, 3, 0]                     # how each exercise is counted: 0 squatup, 1 jumpsquat, 2 N key only, 3 stretch +-1,
                                               # 🆕 4 lunge +-1 (phase 7, HANDOFF 18-8: any foot +1, TrainLeft / TrainRight only for the pill)
EX_ANIMS = ['Air_Squat_V3', 'Jumping_V3', 'Idle_V3', 'Idle_V3', 'Air_Squat_V3']
EX_CUES = ['좋아! 천천히 앉았다가 일어나 보자!', '앉았다가 힘껏 뛰어올라 보자!', '발을 번갈아 뒤로 빼며 앉아 보자!',
           '무릎을 들어 팔꿈치에 붙여 보자!', '다리를 넓게 벌리고 깊이 앉아 보자!']
CALIB_LINE = '카메라 앞에서 3초만 가만히 있어 줘!'
NEXT_FMT = '{0} 끝! 다음은 {1}야!'                # design 18-6: "○○ 끝! 다음은 △△야!" ({0} = the exercise just done)
FIN_LINE = '오늘의 훈련 끝! 정말 잘했어!'
GOOD = '좋은 자세예요!'; WARN = '조금 더 깊이 앉아 봐요'; DONE_TOAST = '훈련 완료!'
WARN_LUNGE = '조금 더 깊이 내려가 봐요'           # 🆕 phase 7: /jelly/lungefail (the lunge did not reach runner_pose's lunge line)
TRAIN_YAW = 60.0; SWITCH_TIME = 2.0; FINISH_TIME = 3.0; CALIB_MAX = 8.0; CALIB_MIN = 1.5
OSC_PORT = 7000
HUD_CLS = UIP + '/WBP_TrainingHUD.WBP_TrainingHUD_C'
BOOLS = ['TrainOn', 'TrainPaused', 'TrainBlocked', 'TrainSwitching', 'TrainDone', 'CalibWait', 'FinishGone', 'ToastWarn']
INTS = ['TrainIdx', 'TrainCount', 'TrainLeft', 'TrainRight', 'TrainVersion', 'ToastSeq', 'CurEx', 'CurKind', 'CurTarget']
FLOATS = ['TrainTime', 'SwitchLeft', 'FinishLeft', 'CalibLeft']
TEXTS = ['TrainLine', 'ToastText']
FUNCS = ['TrainToast', 'SetCur', 'ResetSession', 'HandleMotion', 'AddRep', 'Counted', 'BeginSwitch', 'NextExercise', 'SkipExercise',
         'PauseTrain', 'ResumeTrain', 'TrainTick', 'FinishExit']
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
def build_mgr():
    bp = unreal.load_asset(MGR_PATH)
    hud_cls = unreal.load_class(None, HUD_CLS)
    for v in BOOLS:
        ensure_var(bp, v, 'bool')
    for v in INTS:
        ensure_var(bp, v, 'int')
    for v in FLOATS:
        ensure_var(bp, v, 'float')
    for v in TEXTS:
        ensure_var(bp, v, 'text')
    ensure_var(bp, 'OscServer', 'obj', unreal.OSCServer)
    ensure_var(bp, 'TrainHud', 'obj', hud_cls)
    ensure_var(bp, 'ExKinds', 'int', array=True, editable=True)
    ensure_var(bp, 'ExAnims', 'obj', unreal.AnimSequence, array=True, editable=True)
    ensure_var(bp, 'ExCues', 'text', array=True, editable=True)
    for fn in FUNCS:
        clear_graph(BT.add_function_graph(bp, fn), keep_entry=True)
    BT.compile_blueprint(bp)
    # ---- signatures ----
    g = fgraph(bp, 'TrainToast', False); fparam(g, 'Line', 'text'); fparam(g, 'Warn', 'bool')
    g = fgraph(bp, 'HandleMotion', False); fparam(g, 'Motion', 'string'); fparam(g, 'Dir', 'int')
    g = fgraph(bp, 'AddRep', False); fparam(g, 'Dir', 'int')
    g = fgraph(bp, 'TrainTick', False); fparam(g, 'Dt', 'float')
    BT.compile_blueprint(bp)
    # ---- TrainToast(Line, Warn): ToastText = Line ▷ ToastWarn = Warn ▷ ToastSeq + 1 (the HUD sees ToastSeq change) ----
    g = fgraph(bp, 'TrainToast', False); en = entry(g); en.set_node_pos(IP(0, 0))
    a = SET(g, en, 'then', 'ToastText', 300, 0, val=pin(en, 'Line', True))
    b = SET(g, a, 'then', 'ToastWarn', 600, 0, val=pin(en, 'Warn', True))
    INC(g, b, 'then', 'ToastSeq', 900, 0)
    BT.compile_blueprint(bp)
    # ---- SetCur: CurEx = Routine[TrainIdx] ▷ CurKind = ExKinds[CurEx] ▷ CurTarget = ExReps[CurEx] ----
    g = fgraph(bp, 'SetCur', False); en = entry(g); en.set_node_pos(IP(0, 0))
    a = SET(g, en, 'then', 'CurEx', 600, 0, val=AGET(g, 'Routine', G(g, 'TrainIdx', 0, 300), 200, 200))
    b = SET(g, a, 'then', 'CurKind', 1200, 0, val=AGET(g, 'ExKinds', opin(a, 'Output_Get'), 800, 200))
    SET(g, b, 'then', 'CurTarget', 1800, 0, val=AGET(g, 'ExReps', opin(a, 'Output_Get'), 1400, 200))
    BT.compile_blueprint(bp)
    # ---- ResetSession: a new training from the first exercise ----
    g = fgraph(bp, 'ResetSession', False); en = entry(g); en.set_node_pos(IP(0, 0))
    prev, x = en, 300
    for v, lit in [('TrainOn', 'true'), ('TrainPaused', 'false'), ('TrainBlocked', 'false'), ('TrainSwitching', 'false'), ('TrainDone', 'false'),
                   ('FinishGone', 'false'), ('TrainIdx', '0'), ('TrainCount', '0'), ('TrainLeft', '0'), ('TrainRight', '0'), ('TrainTime', '0.0'),
                   ('CalibWait', 'true'), ('CalibLeft', str(CALIB_MAX)), ('TrainLine', CALIB_LINE)]:
        prev = SET(g, prev, 'then', v, x, 0, lit=lit); x += 280
    sc = CALL(g, prev, 'then', 'SetCur', x, 0)
    INC(g, sc, 'then', 'TrainVersion', x + 300, 0)
    BT.compile_blueprint(bp)
    # ---- HandleMotion(Motion, Dir): only while counting; the motion must fit the exercise (CurKind) ----
    g = fgraph(bp, 'HandleMotion', False); en = entry(g); en.set_node_pos(IP(0, 0))
    mot = pin(en, 'Motion', True); dr = pin(en, 'Dir', True)
    b0 = branch(g, en, 'then', can_count(g, 0, 300), 1100, 0)
    rules = [('squatup', 0, 'AddRep'), ('jumpsquat', 1, 'AddRep'), ('stretch', 3, 'AddRepDir'), ('squatfail', 0, 'Warn'),
             ('lunge', 4, 'AddRepDir'), ('lungefail', 4, 'WarnLunge')]                  # 🆕 phase 7: the camera lunge
    prev, prevpin, x = b0, 'then', 1400
    for k, (m, kind, act) in enumerate(rules):
        cond = bool_and(g, str_is(g, mot, m, x, 300), kind_is(g, kind, x, 420), x + 300, 360)
        br = branch(g, prev, prevpin, cond, x + 420, 0)
        if act == 'AddRep':
            CALL(g, br, 'then', 'AddRep', x + 700, 220, Dir='0')
        elif act == 'AddRepDir':
            CALL(g, br, 'then', 'AddRep', x + 700, 220, Dir=dr)
        else:
            CALL(g, br, 'then', 'TrainToast', x + 700, 220, Line=WARN_LUNGE if act == 'WarnLunge' else WARN, Warn='true')
        prev, prevpin, x = br, 'else', x + 900
    BT.compile_blueprint(bp)
    # ---- Counted: (oblique: TrainCount = Left + Right) ▷ version + 1 ▷ green 알림 ▷ full -> BeginSwitch ----
    g = fgraph(bp, 'Counted', False); en = entry(g); en.set_node_pos(IP(0, 0))
    bk = branch(g, en, 'then', kind_is(g, 3, 0, 300), 300, 0)
    sm = op(g, 'Add', G(g, 'TrainLeft', 500, 300), G(g, 'TrainRight', 500, 420), 700, 340)
    st = SET(g, bk, 'then', 'TrainCount', 900, 0, val=sm)
    vi = INC(g, st, 'then', 'TrainVersion', 1200, 0)
    link(bk, 'else', vi, 'execute')
    to = CALL(g, vi, 'then', 'TrainToast', 1800, 0, Line=GOOD, Warn='false')
    full = op(g, 'GreaterEqual(>=)', G(g, 'TrainCount', 1800, 300), G(g, 'CurTarget', 1800, 420), 2050, 340)
    bf = branch(g, to, 'then', full, 2200, 0)
    CALL(g, bf, 'then', 'BeginSwitch', 2500, 0)
    BT.compile_blueprint(bp)
    # ---- AddRep(Dir): oblique counts each side up to target / 2, 🆕 lunge (4) counts up + left / right for the pill, other kinds count up ----
    g = fgraph(bp, 'AddRep', False); en = entry(g); en.set_node_pos(IP(0, 0))
    dr = pin(en, 'Dir', True)
    bk = branch(g, en, 'then', kind_is(g, 3, 0, 300), 300, 0)
    half = op(g, 'Divide', G(g, 'CurTarget', 300, 700), None, 500, 700, '2')
    br = branch(g, bk, 'then', op(g, 'Greater(>)', dr, None, 500, 300, '0'), 700, 0)
    r_ok = branch(g, br, 'then', op(g, 'Less(<)', G(g, 'TrainRight', 800, 500), half, 1000, 500), 1100, 0)
    ir = INC(g, r_ok, 'then', 'TrainRight', 1400, 0)
    CALL(g, ir, 'then', 'Counted', 1900, 0)
    bl = branch(g, br, 'else', op(g, 'Less(<)', dr, None, 900, 900, '0'), 1100, 800)
    l_ok = branch(g, bl, 'then', op(g, 'Less(<)', G(g, 'TrainLeft', 1200, 1100), half, 1400, 1100), 1500, 800)
    il = INC(g, l_ok, 'then', 'TrainLeft', 1800, 800)
    CALL(g, il, 'then', 'Counted', 2300, 800)
    b4 = branch(g, bk, 'else', kind_is(g, 4, 300, 1600), 600, 1400)
    ic4 = INC(g, b4, 'then', 'TrainCount', 900, 1400)
    bl4 = branch(g, ic4, 'then', op(g, 'Less(<)', dr, None, 1200, 1700, '0'), 1400, 1400)
    il4 = INC(g, bl4, 'then', 'TrainLeft', 1700, 1400)
    CALL(g, il4, 'then', 'Counted', 2200, 1400)
    br4 = branch(g, bl4, 'else', op(g, 'Greater(>)', dr, None, 1500, 2000, '0'), 1700, 1800)
    ir4 = INC(g, br4, 'then', 'TrainRight', 2000, 1800)
    CALL(g, ir4, 'then', 'Counted', 2500, 1800)
    CALL(g, br4, 'else', 'Counted', 2500, 2100)
    ic = INC(g, b4, 'else', 'TrainCount', 900, 2400)
    CALL(g, ic, 'then', 'Counted', 1400, 2400)
    BT.compile_blueprint(bp)
    # ---- BeginSwitch: last exercise -> done (3 s), else 2 s line "○○ 끝! 다음은 △△야!" then NextExercise (TrainTick) ----
    g = fgraph(bp, 'BeginSwitch', False); en = entry(g); en.set_node_pos(IP(0, 0))
    last = op(g, 'GreaterEqual(>=)', G(g, 'TrainIdx', 0, 300),
              op(g, 'Subtract', length(g, G(g, 'Routine', 0, 420), 200, 420), None, 400, 420, '1'), 600, 340)
    # the exercise is over: the camera wait is too (a late calibration end must not overwrite the "다음은" line or the next cue)
    c0 = SET(g, en, 'then', 'CalibWait', 150, -250, lit='false')
    bl = branch(g, c0, 'then', last, 450, 0)
    d1 = SET(g, bl, 'then', 'TrainDone', 700, 0, lit='true')
    d2 = SET(g, d1, 'then', 'FinishLeft', 1000, 0, lit=str(FINISH_TIME))
    d3 = SET(g, d2, 'then', 'TrainLine', 1300, 0, lit=FIN_LINE)
    d4 = CALL(g, d3, 'then', 'TrainToast', 1600, 0, Line=DONE_TOAST, Warn='false')
    d5 = CALL(g, d4, 'then', 'PlayShowAnim', 1900, 0)
    INC(g, d5, 'then', 'TrainVersion', 2200, 0)
    s1 = SET(g, bl, 'else', 'TrainSwitching', 700, 600, lit='true')
    s2 = SET(g, s1, 'then', 'SwitchLeft', 1000, 600, lit=str(SWITCH_TIME))
    nxt_idx = op(g, 'Add', G(g, 'TrainIdx', 900, 900), None, 1100, 900, '1')
    nxt_ex = AGET(g, 'Routine', nxt_idx, 1200, 900)
    nm = AGET(g, 'ExNames', nxt_ex, 1500, 900)
    done_nm = AGET(g, 'ExNames', G(g, 'CurEx', 1300, 1150), 1500, 1150)
    ft = node(g, find_tid(g, 'FormatText', 'Utilities|Text|FormatText'), 1900, 900); setv(ft, 'Format', NEXT_FMT)
    link(done_nm, None, ft, '0'); link(nm, None, ft, '1')
    s3 = SET(g, s2, 'then', 'TrainLine', 2100, 600, val=opin(ft, 'Result'))
    INC(g, s3, 'then', 'TrainVersion', 2400, 600)
    BT.compile_blueprint(bp)
    # ---- NextExercise: index + 1, counts 0, bunny shows the new exercise, its cue line ----
    g = fgraph(bp, 'NextExercise', False); en = entry(g); en.set_node_pos(IP(0, 0))
    a = INC(g, en, 'then', 'TrainIdx', 300, 0)
    sc = CALL(g, a, 'then', 'SetCur', 700, 0)
    prev, x = sc, 1000
    for v, lit in [('TrainCount', '0'), ('TrainLeft', '0'), ('TrainRight', '0'), ('TrainSwitching', 'false')]:
        prev = SET(g, prev, 'then', v, x, 0, lit=lit); x += 280
    pa = play_anim(g, prev, 'then', AGET(g, 'ExAnims', G(g, 'CurEx', x, 600), x + 100, 600), x, 0)
    cue = AGET(g, 'ExCues', G(g, 'CurEx', x + 700, 600), x + 800, 600)
    sl = SET(g, pa, 'then', 'TrainLine', x + 1100, 0, val=cue)
    INC(g, sl, 'then', 'TrainVersion', x + 1400, 0)
    BT.compile_blueprint(bp)
    # ---- SkipExercise (N key, the lunge): fill the count and switch like a finished exercise ----
    g = fgraph(bp, 'SkipExercise', False); en = entry(g); en.set_node_pos(IP(0, 0))
    b0 = branch(g, en, 'then', can_count(g, 0, 300), 1100, 0)
    a = SET(g, b0, 'then', 'TrainCount', 1400, 0, val=G(g, 'CurTarget', 1300, 300))
    bk = branch(g, a, 'then', kind_is(g, 3, 1500, 300), 1700, 0)
    half = op(g, 'Divide', G(g, 'CurTarget', 1800, 500), None, 2000, 500, '2')
    l1 = SET(g, bk, 'then', 'TrainLeft', 2100, 0, val=half)
    r1 = SET(g, l1, 'then', 'TrainRight', 2400, 0, val=half)
    vi = INC(g, r1, 'then', 'TrainVersion', 2700, 0)
    link(bk, 'else', vi, 'execute')
    CALL(g, vi, 'then', 'BeginSwitch', 3300, 0)
    BT.compile_blueprint(bp)
    # ---- PauseTrain / ResumeTrain: counting stops (HandleMotion), the bunny freezes (time dilation 0), TrainTime stops ----
    g = fgraph(bp, 'PauseTrain', False); en = entry(g); en.set_node_pos(IP(0, 0))
    ok = AND(g, [G(g, 'TrainOn', 0, 300), NOT(g, 'TrainPaused', 0, 400), NOT(g, 'TrainDone', 0, 500)], 360, 400)
    b0 = branch(g, en, 'then', ok, 700, 0)
    a = SET(g, b0, 'then', 'TrainPaused', 1000, 0, lit='true')
    d = dilation(g, a, 'then', 0.0, 1300, 0)
    INC(g, d, 'then', 'TrainVersion', 1800, 0)
    g = fgraph(bp, 'ResumeTrain', False); en = entry(g); en.set_node_pos(IP(0, 0))
    b0 = branch(g, en, 'then', G(g, 'TrainPaused', 0, 300), 300, 0)
    a = SET(g, b0, 'then', 'TrainPaused', 600, 0, lit='false')
    d = dilation(g, a, 'then', 1.0, 900, 0)
    INC(g, d, 'then', 'TrainVersion', 1400, 0)
    BT.compile_blueprint(bp)
    # ---- FinishExit (3 s after 훈련 끝): StopTraining ▷ HUD away ▷ 훈련소 설정 (phase 6 puts the 완료 screen here) ----
    g = fgraph(bp, 'FinishExit', False); en = entry(g); en.set_node_pos(IP(0, 0))
    st = CALL(g, en, 'then', 'StopTraining', 300, 0)
    th = G(g, 'TrainHud', 500, 300)
    bv, ok_pin, no_pin = valid_branch(g, st, 'then', th, 700, 0)
    rf = node(g, find_tid(g, 'RemovefromParent', 'RemovefromParent'), 1100, 0); link(bv, ok_pin, rf, 'execute'); link(th, None, rf, 'self')
    cw = node(g, find_tid(g, 'CreateWidget', 'UserInterface|CreateWidget'), 1500, 200); setv(cw, 'Class', UIP + '/WBP_TrainingSetup.WBP_TrainingSetup_C')
    pc = node(g, find_tid(g, 'GetPlayerController', 'Game|GetPlayerController'), 1300, 450); link(pc, 'ReturnValue', cw, 'OwningPlayer')
    link(rf, 'then', cw, 'execute'); link(bv, no_pin, cw, 'execute')
    av = node(g, find_tid(g, 'AddtoViewport', 'UserInterface|Viewport|AddtoViewport'), 1800, 200); link(cw, 'then', av, 'execute'); link(cw, 'ReturnValue', av, 'self')
    BT.compile_blueprint(bp)
    # ---- TrainTick(Dt): training time, the 2 s switch, the 3 s finish, the calibration wait (all stop while paused) ----
    g = fgraph(bp, 'TrainTick', False); en = entry(g); en.set_node_pos(IP(0, 0))
    dt = pin(en, 'Dt', True)
    b0 = branch(g, en, 'then', G(g, 'TrainOn', 0, 300), 300, 0)
    sq = seq(g, b0, 'then', 4, 600, 0)
    outs = [p for p in pins(sq, OUT)]
    # 0: time
    c0 = branch(g, outs[0], None, AND(g, [NOT(g, 'TrainPaused', 700, 300), NOT(g, 'TrainDone', 700, 400)], 1000, 350), 1000, 0)
    t = SET(g, c0, 'then', 'TrainTime', 1300, 0, val=op(g, 'Add', G(g, 'TrainTime', 1200, 250), dt, 1350, 250))
    # 1: switch countdown
    y = 700
    c1 = branch(g, outs[1], None, AND(g, [G(g, 'TrainSwitching', 700, y + 300), NOT(g, 'TrainPaused', 700, y + 400)], 1000, y + 350), 1000, y)
    s1 = SET(g, c1, 'then', 'SwitchLeft', 1300, y, val=op(g, 'Subtract', G(g, 'SwitchLeft', 1200, y + 250), dt, 1350, y + 250))
    c1b = branch(g, s1, 'then', op(g, 'LessEqual(<=)', opin(s1, 'Output_Get'), None, 1600, y + 250, '0.0'), 1700, y)
    CALL(g, c1b, 'then', 'NextExercise', 2000, y)
    # 2: finish countdown
    y = 1400
    c2 = branch(g, outs[2], None, AND(g, [G(g, 'TrainDone', 700, y + 300), NOT(g, 'FinishGone', 700, y + 400)], 1000, y + 350), 1000, y)
    s2 = SET(g, c2, 'then', 'FinishLeft', 1300, y, val=op(g, 'Subtract', G(g, 'FinishLeft', 1200, y + 250), dt, 1350, y + 250))
    c2b = branch(g, s2, 'then', op(g, 'LessEqual(<=)', opin(s2, 'Output_Get'), None, 1600, y + 250, '0.0'), 1700, y)
    fg = SET(g, c2b, 'then', 'FinishGone', 2000, y, lit='true')
    CALL(g, fg, 'then', 'FinishExit', 2300, y)
    # 3: calibration wait -> the exercise cue (camera says body visible + calibration over, at least CALIB_MIN s; or CALIB_MAX s)
    y = 2100
    c3 = branch(g, outs[3], None, AND(g, [G(g, 'CalibWait', 700, y + 300), NOT(g, 'TrainPaused', 700, y + 400)], 1000, y + 350), 1000, y)
    s3 = SET(g, c3, 'then', 'CalibLeft', 1300, y, val=op(g, 'Subtract', G(g, 'CalibLeft', 1200, y + 250), dt, 1350, y + 250))
    left = opin(s3, 'Output_Get')
    timeout = op(g, 'LessEqual(<=)', left, None, 1600, y + 250, '0.0')
    old_enough = op(g, 'LessEqual(<=)', left, None, 1600, y + 350, str(CALIB_MAX - CALIB_MIN))
    sub = cam_sub(g, 1400, y + 500)
    vis = node(g, find_tid(g, 'IsBodyVisible', 'Jelly|Camera|IsBodyVisible'), 1650, y + 500); link(sub, None, vis, 'self')
    rem = node(g, find_tid(g, 'GetCalibrationRemaining', 'Jelly|Camera|GetCalibrationRemaining'), 1650, y + 620); link(sub, None, rem, 'self')
    calib_done = op(g, 'LessEqual(<=)', opin(rem, 'ReturnValue'), None, 1900, y + 620, '0.01')
    ready = AND(g, [old_enough, opin(vis, 'ReturnValue'), calib_done], 2100, y + 450)
    c3b = branch(g, s3, 'then', bool_or(g, timeout, ready, 2400, y + 300), 2400, y)
    w0 = SET(g, c3b, 'then', 'CalibWait', 2700, y, lit='false')
    w1 = SET(g, w0, 'then', 'TrainLine', 3000, y, val=AGET(g, 'ExCues', G(g, 'CurEx', 2800, y + 300), 2900, y + 300))
    INC(g, w1, 'then', 'TrainVersion', 3300, y)
    BT.compile_blueprint(bp)
    # ================= event graph =================
    g = BT.get_graph(bp, 'EventGraph')
    evs = {}
    for n in BT.find_nodes(g, '', unreal.K2Node_CustomEvent.static_class()):
        evs.setdefault(str(n.get_node_title()).replace('\n', ' ').split(' ')[0], []).append(n)
    # old OSC bits from earlier runs (and the stray event a type probe made) go first; the assign node names its event
    # OnOscMessageReceived_Event, _Event_0 ... and the node titles have no spaces (CreateOSCServer, Set OscServer)
    for n in list(BT.find_nodes(g, '', unreal.K2Node_CustomEvent.static_class())):
        if str(n.get_node_title()).startswith('OnOscMessageReceived_Event'):
            for m in owned_nodes(n):
                BT.delete_node(m)
            BT.delete_node(n)
    for n in list(BT.find_nodes(g, '')):
        t = str(n.get_node_title()).replace('\n', ' ').replace(' ', '')
        if any(k in t for k in ('CreateOSCServer', 'AssignOnOscMessageReceived', 'SetOscServer', 'GetOSCMessage', 'GetOSCAddress')):
            BT.delete_node(n)
    for n in list(BT.find_nodes(g, '', unreal.K2Node_InputKey.static_class())):
        if str(n.get_node_title()).strip() in ('U', 'J', 'I', 'O', 'N', 'E'):
            for m in owned_nodes(n):
                BT.delete_node(m)
            BT.delete_node(n)
    for n in list(BT.find_nodes(g, '')):
        # titles without spaces: the call node of our TrainTick function is titled 'TrainTick' (11/24: 'Train Tick' never matched,
        # so every rerun added one more call and the session clock ran 3x)
        t = str(n.get_node_title()).replace('\n', ' ').replace(' ', '')
        if t.startswith('EventEndPlay') or (t == 'TrainTick' and isinstance(n, unreal.K2Node_CallFunction)):
            if t.startswith('EventEndPlay'):
                for m in owned_nodes(n):
                    BT.delete_node(m)
            BT.delete_node(n)
    # ---- StartTraining: new session ▷ camera re-calibration ▷ black fade to HomeCamTrain, bunny turned + first exercise anim ----
    for name in ('StartTraining', 'StopTraining'):
        ev = evs[name][0]
        old = owned_nodes(ev)
        L(name, 'old chain', len(old))
        for n in old:
            BT.delete_node(n)
    L('orphans removed', drop_orphans(g))
    ev = evs['StartTraining'][0]; ex, ey = node_xy(ev)
    a = CALL(g, ev, 'then', 'EnsureRoutine', ex + 300, ey)
    b = CALL(g, a, 'then', 'ResetSession', ex + 600, ey)
    c = recalibrate(g, b, 'then', ex + 900, ey)
    f1 = fade(g, c, 'then', 0.0, 1.0, 0.18, True, ex + 1200, ey)
    dl = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay', ['Until']), ex + 1800, ey); link(f1, 'then', dl, 'execute'); setv(dl, 'Duration', '0.18')
    pc = node(g, find_tid(g, 'GetPlayerController', 'Game|GetPlayerController'), ex + 2000, ey + 200)
    vt = node(g, find_tid(g, 'SetViewTargetwithBlend', 'SetViewTargetwithBlend'), ex + 2200, ey)
    link(dl, 'then', vt, 'execute'); link(pc, 'ReturnValue', vt, 'self'); link(G(g, 'TrainCam', ex + 2000, ey + 300), None, vt, 'NewViewTarget'); setv(vt, 'BlendTime', '0.0')
    sty = SET(g, vt, 'then', 'TurnYaw', ex + 2600, ey, val=G(g, 'TrainYaw', ex + 2500, ey + 220))
    mr = node(g, find_tid(g, 'MakeRotator', 'Math|Rotator|MakeRotator'), ex + 2800, ey + 320); link(sty, 'Output_Get', mr, 'Yaw')
    sr = node(g, find_tid(g, 'SetActorRotation', 'Transformation|SetActorRotation'), ex + 3000, ey)
    link(sty, 'then', sr, 'execute'); link(G(g, 'Bunny', ex + 2800, ey + 220), None, sr, 'self'); link(mr, 'ReturnValue', sr, 'NewRotation')
    pa = play_anim(g, sr, 'then', AGET(g, 'ExAnims', G(g, 'CurEx', ex + 3300, ey + 600), ex + 3400, ey + 600), ex + 3300, ey)
    fade(g, pa, 'then', 1.0, 0.0, 0.3, False, ex + 4000, ey)
    # ---- StopTraining: session off (time back to 1) ▷ black fade to HomeCam, idle bunny facing the home way ----
    ev = evs['StopTraining'][0]; ex, ey = node_xy(ev)
    prev, x = ev, ex + 300
    for v, lit in [('TrainOn', 'false'), ('TrainPaused', 'false'), ('CalibWait', 'false'), ('TrainSwitching', 'false')]:
        prev = SET(g, prev, 'then', v, x, ey, lit=lit); x += 280
    d = dilation(g, prev, 'then', 1.0, x, ey); x += 500
    vi = INC(g, d, 'then', 'TrainVersion', x, ey); x += 600
    f1 = fade(g, vi, 'then', 0.0, 1.0, 0.18, True, x, ey); x += 600
    dl = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay', ['Until']), x, ey); link(f1, 'then', dl, 'execute'); setv(dl, 'Duration', '0.18'); x += 300
    pc = node(g, find_tid(g, 'GetPlayerController', 'Game|GetPlayerController'), x, ey + 200)
    vt = node(g, find_tid(g, 'SetViewTargetwithBlend', 'SetViewTargetwithBlend'), x + 200, ey)
    link(dl, 'then', vt, 'execute'); link(pc, 'ReturnValue', vt, 'self'); link(G(g, 'HomeCam', x, ey + 300), None, vt, 'NewViewTarget'); setv(vt, 'BlendTime', '0.0'); x += 600
    pa = play_anim(g, vt, 'then', G(g, 'IdleAnim', x, ey + 600), x, ey); x += 900
    sty = SET(g, pa, 'then', 'TurnYaw', x, ey, val=G(g, 'HomeYaw', x - 100, ey + 220)); x += 300
    mr = node(g, find_tid(g, 'MakeRotator', 'Math|Rotator|MakeRotator'), x, ey + 320); link(sty, 'Output_Get', mr, 'Yaw')
    sr = node(g, find_tid(g, 'SetActorRotation', 'Transformation|SetActorRotation'), x + 200, ey)
    link(sty, 'then', sr, 'execute'); link(G(g, 'Bunny', x, ey + 220), None, sr, 'self'); link(mr, 'ReturnValue', sr, 'NewRotation')
    fade(g, sr, 'then', 1.0, 0.0, 0.3, False, x + 500, ey)
    # ---- BeginPlay + OSC server (0.0.0.0:7000, the same address runner_pose.py sends to; L_MainStage's GameManager uses it after us) ----
    bpev = [n for n in BT.find_nodes(g, '') if str(n.get_node_title()).replace('\n', ' ').startswith('Event BeginPlay')][0]
    tail = exec_tail(bpev); tx, ty = node_xy(tail)
    cs = node(g, find_tid(g, 'CreateOSCServer', 'Audio|OSC|CreateOSCServer'), tx + 400, ty)
    link(tail, 'then', cs, 'execute')
    setv(cs, 'ReceiveIPAddress', '0.0.0.0'); setv(cs, 'Port', str(OSC_PORT)); setv(cs, 'bMulticastLoopback', 'false')
    setv(cs, 'bStartListening', 'true'); setv(cs, 'ServerName', 'HomeOSC')
    so = SET(g, cs, 'then', 'OscServer', tx + 800, ty, val=opin(cs, 'ReturnValue'))
    asg = node(g, 'Audio|OSC|AssignOnOscMessageReceived', tx + 1100, ty)
    link(so, 'then', asg, 'execute'); link(so, 'Output_Get', asg, 'self')
    dlg = pin(asg, 'Delegate').list_connected_pins()          # the assign node makes its own event and links it here
    if dlg:
        eo = dlg[0].get_owning_node()
    else:
        ev_osc = [n for n in BT.find_nodes(g, '', unreal.K2Node_CustomEvent.static_class()) if str(n.get_node_title()).startswith('OnOscMessageReceived_Event')]
        if len(ev_osc) != 1:
            raise RuntimeError('OSC events: %d' % len(ev_osc))
        eo = ev_osc[0]
        link(eo, 'OutputDelegate', asg, 'Delegate')
    eo.set_node_pos(IP(tx + 1100, ty + 500))
    L('osc event pins', [str(p.get_pin_name()) for p in pins(eo, OUT)])
    msg = pin(eo, 'Message', True)
    # the OSC library functions are not pure (they have exec pins): event ▷ address ▷ method ▷ int at 0 ▷ HandleMotion
    def chain(prev, prevpin, n):
        if any(str(q.get_pin_name()) == 'execute' for q in pins(n, IN)):
            link(prev, prevpin, n, 'execute'); return n, 'then'
        return prev, prevpin
    ga = node(g, find_tid(g, 'GetOSCMessageAddress', 'Audio|OSC|GetOSCMessageAddress'), tx + 1500, ty + 500); link(msg, None, ga, 'Message')
    prev, prevpin = chain(eo, 'then', ga)
    gm = node(g, find_tid(g, 'GetOSCAddressMethod', 'Audio|OSC|GetOSCAddressMethod'), tx + 1800, ty + 500); link(ga, 'ReturnValue', gm, 'Address')
    prev, prevpin = chain(prev, prevpin, gm)
    gi = node(g, find_tid(g, 'GetOSCMessageIntegeratIndex', 'Audio|OSC|GetOSCMessageIntegeratIndex'), tx + 2100, ty + 500)
    link(msg, None, gi, 'Message'); setv(gi, 'Index', '0')
    prev, prevpin = chain(prev, prevpin, gi)
    CALL(g, prev, prevpin, 'HandleMotion', tx + 2400, ty + 500, Motion=opin(gm, 'ReturnValue'), Dir=pin(gi, 'Value', True))
    # ---- EndPlay: stop the OSC server so L_MainStage can take port 7000 ----
    ep = node(g, find_tid(g, 'EventEndPlay', 'AddEvent|EventEndPlay'), tx, ty + 1100)
    osv = G(g, 'OscServer', tx + 200, ty + 1300)
    be, ok_pin, _ = valid_branch(g, ep, 'then', osv, tx + 400, ty + 1100)
    stp = node(g, find_tid(g, 'Stop', 'Audio|OSC|Stop', ctx=osv), tx + 900, ty + 1100)
    link(be, ok_pin, stp, 'execute'); link(osv, None, stp, 'self')
    # ---- Tick ▷ (bunny turn, as before) ▷ TrainTick(DeltaSeconds) ----
    tk = [n for n in BT.find_nodes(g, '') if str(n.get_node_title()).replace('\n', ' ').startswith('Event Tick')][0]
    ttail = exec_tail(tk); kx, ky = node_xy(ttail)
    tt = CALL(g, ttail, 'then', 'TrainTick', kx + 400, ky)
    link(pin(tk, 'DeltaSeconds', True), None, tt, 'Dt')
    # ---- keys (no camera): U squat, J jump squat, I / O oblique right / left, N next exercise, E re-calibrate ----
    ky0 = ty + 1700
    for i, (key, mot, dv) in enumerate([('U', 'squatup', '0'), ('J', 'jumpsquat', '0'), ('I', 'stretch', '1'), ('O', 'stretch', '-1')]):
        kn = node(g, 'Input|KeyboardEvents|' + key, tx, ky0 + i * 240)
        CALL(g, kn, 'Pressed', 'HandleMotion', tx + 300, ky0 + i * 240, Motion=mot, Dir=dv)
    kn = node(g, 'Input|KeyboardEvents|N', tx, ky0 + 4 * 240)
    CALL(g, kn, 'Pressed', 'SkipExercise', tx + 300, ky0 + 4 * 240)
    kn = node(g, 'Input|KeyboardEvents|E', tx, ky0 + 5 * 240)
    be = branch(g, kn, 'Pressed', G(g, 'TrainOn', tx + 100, ky0 + 5 * 240 + 200), tx + 300, ky0 + 5 * 240)
    recalibrate(g, be, 'then', tx + 600, ky0 + 5 * 240)
    BT.compile_blueprint(bp)
    # ---- defaults ----
    cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
    cdo.set_editor_property('ExKinds', EX_KINDS)
    cdo.set_editor_property('ExAnims', [unreal.load_asset(ANIMP + a) for a in EX_ANIMS])
    cdo.set_editor_property('ExCues', [unreal.Text(t) for t in EX_CUES])
    cdo.set_editor_property('TrainYaw', TRAIN_YAW)
    cdo.set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
    compile_save(bp, MGR_PATH)
    cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
    L('BP_HomeManager done', 'ExKinds', list(cdo.get_editor_property('ExKinds')), 'ExAnims', [a.get_name() if a else None for a in cdo.get_editor_property('ExAnims')],
      'cues', len(cdo.get_editor_property('ExCues')), 'TrainYaw', cdo.get_editor_property('TrainYaw'),
      'graph nodes', len(list(BT.find_nodes(BT.get_graph(bp, 'EventGraph'), ''))))
# ---------------- WBP_TrainingHUD graph ('hud') ----------------
HUD_PATH = UIP + '/WBP_TrainingHUD'
EXSQ = ['T_UI_ExSq_Squat', 'T_UI_ExSq_JumpSquat', 'T_UI_ExSq_Lunge', 'T_UI_ExSq_Oblique', 'T_UI_ExSq_WideSquat']   # = exercise ids 0..4
SC = 1920.0 / 1672.0                           # mockup px -> UMG units (build_home_ui.py S)
TOAST_TIME = 1.2                               # an 알림 stays 1.2 s, the last 0.2 s fade out
SIDE_OBL = '왼쪽 {0} / {2}  ·  오른쪽 {1} / {2}'
SIDE_LUNGE = '런지는 N 키를 누르면 완료'          # kind 2 (N key only) — no exercise uses it since phase 7
SIDE_LUNGE_LR = '왼발 {0}  ·  오른발 {1}'          # 🆕 phase 7: kind 4 (camera lunge), the foot that stepped back
HUD_ARRS = [('RowGroups', 'CanvasPanel', 'Row%d', 6), ('RowNames', 'TextBlock', 'Row%dName', 6), ('RowCounts', 'TextBlock', 'Row%dCount', 6),
            ('RowIcons', 'Image', 'Row%dIcon', 6), ('RowCurs', 'Image', 'Row%dCur', 6), ('RowDones', 'Image', 'Row%dDone', 6),
            ('Segs', 'Image', 'Seg%d', 6), ('Banners', 'CanvasPanel', 'BannerEx%d', 5)]
def lin_str(c):
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return '(SpecifiedColor=(R=%.5f,G=%.5f,B=%.5f,A=1.0),ColorUseRule=UseColor_Specified)' % (f(c[0]), f(c[1]), f(c[2]))
SEG_ON = lin_str((253, 141, 25)); SEG_OFF = lin_str((87, 108, 133))      # spec_training_hud.py SEG_ORANGE / SEG_GREY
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
def build_hud():
    w = unreal.load_asset(HUD_PATH)
    mgrc = unreal.load_object(None, MGR_CLS)
    ensure_var(w, 'Mgr', 'obj', mgrc)
    ensure_var(w, 'ExIconsSq', 'obj', unreal.Texture2D, array=True, editable=True)
    for v in ('SeenVersion', 'SeenToast'):
        ensure_var(w, v, 'int')
    ensure_var(w, 'ToastT', 'float')
    for nm, cls, _, _ in HUD_ARRS:
        ensure_var(w, nm, 'obj', getattr(unreal, cls), array=True)
    clear_graph(BT.get_graph(w, 'EventGraph'))
    clear_graph(BT.add_function_graph(w, 'Refresh'), keep_entry=True)
    BT.compile_blueprint(w)
    refresh_types(w)
    # ================= Refresh: draw everything from the manager's state =================
    g = fgraph(w, 'Refresh', False); en = entry(g); en.set_node_pos(IP(0, 0))
    gm = WV(g, 'Mgr', 0, 300)
    iv, ok_pin, _ = valid_branch(g, en, 'then', gm, 300, 0)
    def M(var, x, y):
        return MV(g, WV(g, 'Mgr', x - 200, y), var, x, y)
    n_pin = length(g, M('Routine', 600, 400), 820, 400)
    idx = M('TrainIdx', 600, 520)
    # (1) ProgressText "i / N"
    p1 = set_text(g, iv, ok_pin, WV(g, 'ProgressText', 900, 200),
                  fmt_text(g, '{0} / {1}', [op(g, 'Add', idx, None, 900, 520, '1'), n_pin], 1100, 400), 1300, 0)
    # (2) rows + segments, k = 0..5
    fl = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 1700, 0)
    link(p1, 'then', fl, 'execute'); setv(fl, 'FirstIndex', '0'); setv(fl, 'LastIndex', '5')
    k = opin(fl, 'Index')
    X0, Y0 = 2100, 0
    inr = op(g, 'Less(<)', k, length(g, M('Routine', X0 - 200, 900), X0, 900), X0 + 220, 860)
    def A(arr, x, y):
        return arr_item(g, get_self(g, arr, x, y), arr, k, x + 220, y)
    a1 = set_vis(g, fl, 'LoopBody', A('RowGroups', X0, 260), X0 + 200, Y0, cond=inr)
    a2 = set_vis(g, a1, 'then', A('Segs', X0 + 300, 260), X0 + 600, Y0, cond=inr)
    b0 = branch(g, a2, 'then', inr, X0 + 1000, Y0)
    X1 = X0 + 1400
    def EX(x, y):
        # Routine[k] (the exercise id of row k)
        return arr_item(g, get_ext(g, 'Routine', WV(g, 'Mgr', x - 200, y), x, y, 'BPHomeManager'), 'Routine', k, x + 220, y)
    def MA(arr, ex_pin, x, y):
        # manager array [exercise id]
        return arr_item(g, get_ext(g, arr, WV(g, 'Mgr', x - 200, y), x, y, 'BPHomeManager'), arr, ex_pin, x + 220, y)
    c1 = set_text(g, b0, 'then', A('RowNames', X1, 260), MA('ExNames', EX(X1 - 100, 700), X1 + 200, 500), X1 + 400, Y0)
    c2 = set_text(g, c1, 'then', A('RowCounts', X1 + 500, 260), MA('ExCounts', EX(X1 + 400, 700), X1 + 700, 500), X1 + 900, Y0)
    ri = A('RowIcons', X1 + 1000, 260)
    sq_tex = arr_item(g, get_self(g, 'ExIconsSq', X1 + 1000, 500), 'ExIconsSq', EX(X1 + 900, 700), X1 + 1220, 500)
    # Image "Set Brush Resource Object" (the "Set Brush from Texture" type id makes the Border one, 11/24 probe)
    c3 = node(g, find_tid(g, 'SetBrushResourceObject', 'Appearance|SetBrushResourceObject', ctx=ri), X1 + 1400, Y0)
    link(c2, 'then', c3, 'execute'); link(ri, None, c3, 'self'); link(sq_tex, None, c3, 'ResourceObject')
    # done = k < idx or (k == idx and (switching or done)); cur = k == idx and not done
    X2 = X1 + 1800
    eq = op(g, 'Equal(==)', k, M('TrainIdx', X2, 1100), X2 + 220, 1100)
    lt = op(g, 'Less(<)', k, M('TrainIdx', X2, 1250), X2 + 220, 1250)
    fin = bool_or(g, M('TrainSwitching', X2, 1400), M('TrainDone', X2, 1520), X2 + 220, 1450)
    done = bool_or(g, lt, bool_and(g, eq, fin, X2 + 420, 1300), X2 + 620, 1250)
    cur = bool_and(g, eq, bool_not(g, M('TrainDone', X2, 1650), X2 + 220, 1650), X2 + 420, 1600)
    c4 = set_vis(g, c3, 'then', A('RowCurs', X2, 260), X2 + 300, Y0, cond=cur, onv='HitTestInvisible')
    c5 = set_vis(g, c4, 'then', A('RowDones', X2 + 400, 260), X2 + 700, Y0, cond=done, onv='HitTestInvisible')
    c6 = set_vis(g, c5, 'then', A('RowIcons', X2 + 800, 260), X2 + 1100, Y0, cond=bool_not(g, done, X2 + 900, 700), onv='HitTestInvisible')
    sel = node(g, find_tid(g, 'SelectFloat', 'Math|Float|SelectFloat'), X2 + 1300, 500); setv(sel, 'A', '0.6'); setv(sel, 'B', '1.0')
    link(bool_and(g, done, bool_not(g, cur, X2 + 1000, 600), X2 + 1150, 560), None, sel, 'bPickA')
    c7 = set_opacity(g, c6, 'then', A('RowGroups', X2 + 1300, 260), opin(sel, 'ReturnValue'), X2 + 1600, Y0)
    # segment k of N in the 868..1093 track (gap 8): w = (225 - (N - 1) * 8) / N, left = 344 + k * (w + 8)  (x SC, inside Progress)
    X3 = X2 + 2000
    nf = to_float(g, length(g, M('Routine', X3 - 200, 1100), X3, 1100), X3 + 200, 1100)
    w1 = op(g, 'Subtract', nf, None, X3 + 400, 1100, '1.0')
    w2 = op(g, 'Multiply', w1, None, X3 + 600, 1100, '%.5f' % (-8.0 * SC))
    w3 = op(g, 'Add', w2, None, X3 + 800, 1100, '%.5f' % (225.0 * SC))
    segw = op(g, 'Divide', w3, nf, X3 + 1000, 1100)
    x1 = op(g, 'Add', segw, None, X3 + 1200, 1250, '%.5f' % (8.0 * SC))
    x2 = op(g, 'Multiply', x1, to_float(g, k, X3 + 1000, 1400), X3 + 1400, 1300)
    segx = op(g, 'Add', x2, None, X3 + 1600, 1300, '%.5f' % (344.0 * SC))
    sl = canvas_slot(g, A('Segs', X3, 260), X3 + 300, 500)
    d1 = slot_call(g, c7, 'then', 'SetPosition', sl, vec2(g, segx, None, X3 + 1800, 1300, yl=17.0 * SC), X3 + 2000, Y0)
    d2 = slot_call(g, d1, 'then', 'SetSize', sl, vec2(g, segw, None, X3 + 1800, 1100, yl=21.0 * SC), X3 + 2300, Y0)
    on = op(g, 'LessEqual(<=)', k, M('TrainIdx', X3 + 2300, 900), X3 + 2500, 900)
    b1 = branch(g, d2, 'then', on, X3 + 2600, Y0)
    tint(g, b1, 'then', A('Segs', X3 + 2700, 260), SEG_ON, X3 + 2950, Y0 - 150)
    tint(g, b1, 'else', A('Segs', X3 + 2700, 400), SEG_OFF, X3 + 2950, Y0 + 150)
    # (3) banner: the group of the current exercise
    Y = 2400
    fb = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 1700, Y)
    link(fl, 'Completed', fb, 'execute'); setv(fb, 'FirstIndex', '0'); setv(fb, 'LastIndex', '4')
    e_i = opin(fb, 'Index')
    ban = arr_item(g, get_self(g, 'Banners', 2000, Y + 260), 'Banners', e_i, 2220, Y + 260)
    set_vis(g, fb, 'LoopBody', ban, 2500, Y, cond=op(g, 'Equal(==)', e_i, M('CurEx', 2100, Y + 450), 2320, Y + 450))
    # (4) count, target, side pill, panel height, line, pause popup
    Y = 3200
    t1 = set_text(g, fb, 'Completed', WV(g, 'BannerCount', 1900, Y + 200), int_text(g, M('TrainCount', 1900, Y + 350), 2100, Y + 350), 2300, Y)
    t2 = set_text(g, t1, 'then', WV(g, 'BannerTarget', 2400, Y + 200), fmt_text(g, '/ {0}회', [M('CurTarget', 2400, Y + 350)], 2600, Y + 350), 2800, Y)
    kind = M('CurKind', 2900, Y + 450)
    obl = op(g, 'Equal(==)', kind, None, 3100, Y + 450, '3')
    lng = op(g, 'Equal(==)', kind, None, 3100, Y + 670, '4')
    side = bool_or(g, bool_or(g, obl, op(g, 'Equal(==)', kind, None, 3100, Y + 560, '2'), 3300, Y + 500), lng, 3450, Y + 560)
    t3 = set_vis(g, t2, 'then', WV(g, 'SidePill', 3100, Y + 200), 3400, Y, cond=side)
    half = op(g, 'Divide', M('CurTarget', 3500, Y + 700), None, 3700, Y + 700, '2')
    st = node(g, find_tid(g, 'SelectText', 'Utilities|String|SelectText'), 4100, Y + 400)
    link(fmt_text(g, SIDE_OBL, [M('TrainLeft', 3500, Y + 450), M('TrainRight', 3500, Y + 570), half], 3900, Y + 500), None, st, 'A')
    st2 = node(g, find_tid(g, 'SelectText', 'Utilities|String|SelectText'), 3950, Y + 800)
    link(fmt_text(g, SIDE_LUNGE_LR, [M('TrainLeft', 3500, Y + 850), M('TrainRight', 3500, Y + 970)], 3750, Y + 900), None, st2, 'A')
    setv(st2, 'B', SIDE_LUNGE); link(lng, None, st2, 'bPickA')
    link(st2, 'ReturnValue', st, 'B'); link(obl, None, st, 'bPickA')
    t4 = set_text(g, t3, 'then', WV(g, 'SideText', 3900, Y + 200), opin(st, 'ReturnValue'), 4300, Y)
    # OrderPanelBg height = 162 + (N - 1) * 78.67 (x SC); width stays 389.5 x SC
    nf2 = to_float(g, length(g, M('Routine', 4300, Y + 700), 4500, Y + 700), 4700, Y + 700)
    h1 = op(g, 'Multiply', op(g, 'Subtract', nf2, None, 4900, Y + 700, '1.0'), None, 5100, Y + 700, '%.5f' % (78.67 * SC))
    h2 = op(g, 'Add', h1, None, 5300, Y + 700, '%.5f' % (162.0 * SC))
    t5 = slot_call(g, t4, 'then', 'SetSize', canvas_slot(g, WV(g, 'OrderPanelBg', 4700, Y + 200), 4900, Y + 300),
                   vec2(g, None, h2, 5500, Y + 600, xl=389.5 * SC), 5700, Y)
    t6 = set_text(g, t5, 'then', WV(g, 'SubText', 5800, Y + 200), M('TrainLine', 5800, Y + 350), 6100, Y)
    set_vis(g, t6, 'then', WV(g, 'PausePopup', 6200, Y + 200), 6500, Y, cond=M('TrainPaused', 6200, Y + 350))
    BT.compile_blueprint(w)
    # ================= event graph =================
    g = BT.get_graph(w, 'EventGraph')
    # ---- Construct: manager ▷ Mgr.TrainHud = self ▷ widget arrays ▷ Refresh ▷ seen version / 알림 = now ----
    cst = node(g, find_tid(g, 'EventConstruct', 'UserInterface|EventConstruct', ['Pre']), 0, 0)
    ga = node(g, find_tid(g, 'GetActorOfClass', 'GetActorOfClass'), 260, 0); set_cls(ga, 'ActorClass', MGR_CLS); link(cst, 'then', ga, 'execute')
    sm = SET(g, ga, 'then', 'Mgr', 600, 0, val=opin(ga, 'ReturnValue'))
    vb, vok, _ = valid_branch(g, sm, 'then', opin(sm, 'Output_Get'), 900, 0)
    me = node(g, 'Variables|Getareferencetoself', 1100, 260)
    sh = set_ext(g, 'TrainHud', WV(g, 'Mgr', 1100, 400), 1300, 0, 'BPHomeManager'); link(vb, vok, sh, 'execute'); link(pins(me, OUT)[0], None, sh, 'TrainHud')
    prev, x = sh, 1700
    for arr, _, f, cnt in HUD_ARRS:
        mk = node(g, find_tid(g, 'MakeArray', 'Utilities|Array|MakeArray'), x, 300)
        for _ in range(cnt - 1):
            BT.add_node_pin(mk)
        for j in range(cnt):
            link(WV(g, f % j, x - 240, 300 + j * 90), None, mk, '[%d]' % j)
        prev = SET(g, prev, 'then', arr, x + 220, 0, val=opin(mk, 'Array')); x += 560
    s0 = SET(g, prev, 'then', 'ToastT', x, 0, lit='0.0')
    rf = CALL(g, s0, 'then', 'Refresh', x + 300, 0)
    s1 = SET(g, rf, 'then', 'SeenVersion', x + 600, 0, val=MV(g, WV(g, 'Mgr', x + 400, 300), 'TrainVersion', x + 500, 300))
    SET(g, s1, 'then', 'SeenToast', x + 900, 0, val=MV(g, WV(g, 'Mgr', x + 700, 450), 'ToastSeq', x + 800, 450))
    # ---- Tick: (0) state changed -> Refresh (1) new 알림 (2) 알림 time / fade (3) gift / calendar popup open -> no counting ----
    Y = 1400
    tk = node(g, find_tid(g, 'EventTick', 'UserInterface|EventTick'), 0, Y)
    dt = pin(tk, 'InDeltaTime', True)
    tb, tok, _ = valid_branch(g, tk, 'then', WV(g, 'Mgr', 0, Y + 250), 300, Y)
    sq = seq(g, tb, tok, 4, 600, Y)
    so = [p for p in pins(sq, OUT)]
    ver = MV(g, WV(g, 'Mgr', 700, Y + 300), 'TrainVersion', 900, Y + 300)
    b0 = branch(g, so[0], None, op(g, 'NotEqual(!=)', ver, WV(g, 'SeenVersion', 900, Y + 420), 1150, Y + 350), 1300, Y)
    sv = SET(g, b0, 'then', 'SeenVersion', 1600, Y, val=ver)
    CALL(g, sv, 'then', 'Refresh', 1900, Y)
    Y = 2200
    seqn = MV(g, WV(g, 'Mgr', 700, Y + 300), 'ToastSeq', 900, Y + 300)
    b1 = branch(g, so[1], None, op(g, 'NotEqual(!=)', seqn, WV(g, 'SeenToast', 900, Y + 420), 1150, Y + 350), 1300, Y)
    s1 = SET(g, b1, 'then', 'SeenToast', 1600, Y, val=seqn)
    s2 = SET(g, s1, 'then', 'ToastT', 1900, Y, lit=str(TOAST_TIME))
    bw = branch(g, s2, 'then', MV(g, WV(g, 'Mgr', 1900, Y + 300), 'ToastWarn', 2100, Y + 300), 2200, Y)
    txt = MV(g, WV(g, 'Mgr', 2300, Y + 600), 'ToastText', 2500, Y + 600)
    w1 = set_text(g, bw, 'then', WV(g, 'ToastWarnText', 2500, Y - 250), txt, 2800, Y - 150)
    w2 = set_vis(g, w1, 'then', WV(g, 'ToastWarn', 2900, Y - 250), 3200, Y - 150, lit='HitTestInvisible')
    set_vis(g, w2, 'then', WV(g, 'ToastGood', 3300, Y - 250), 3600, Y - 150, lit='Collapsed')
    g1 = set_text(g, bw, 'else', WV(g, 'ToastGoodText', 2500, Y + 250), txt, 2800, Y + 150)
    g2 = set_vis(g, g1, 'then', WV(g, 'ToastGood', 2900, Y + 250), 3200, Y + 150, lit='HitTestInvisible')
    set_vis(g, g2, 'then', WV(g, 'ToastWarn', 3300, Y + 250), 3600, Y + 150, lit='Collapsed')
    Y = 3000
    tt = WV(g, 'ToastT', 700, Y + 300)
    b2 = branch(g, so[2], None, op(g, 'Greater(>)', tt, None, 900, Y + 300, '0.0'), 1100, Y)
    s3 = SET(g, b2, 'then', 'ToastT', 1400, Y, val=op(g, 'Subtract', tt, dt, 1200, Y + 300))
    left = opin(s3, 'Output_Get')
    cl = node(g, find_tid(g, 'Clamp(Float)', 'Math|Float|Clamp(Float)'), 1700, Y + 300)
    link(op(g, 'Multiply', left, None, 1500, Y + 300, '5.0'), None, cl, 'Value'); setv(cl, 'Min', '0.0'); setv(cl, 'Max', '1.0')
    o1 = set_opacity(g, s3, 'then', WV(g, 'ToastGood', 1700, Y + 150), opin(cl, 'ReturnValue'), 1900, Y)
    o2 = set_opacity(g, o1, 'then', WV(g, 'ToastWarn', 2000, Y + 150), opin(cl, 'ReturnValue'), 2200, Y)
    b3 = branch(g, o2, 'then', op(g, 'LessEqual(<=)', left, None, 2300, Y + 300, '0.0'), 2500, Y)
    h1 = set_vis(g, b3, 'then', WV(g, 'ToastGood', 2600, Y + 150), 2800, Y, lit='Collapsed')
    set_vis(g, h1, 'then', WV(g, 'ToastWarn', 2900, Y + 150), 3100, Y, lit='Collapsed')
    Y = 3700
    gw1 = node(g, find_tid(g, 'GetAllWidgetsOfClass', 'Widget|GetAllWidgetsOfClass'), 900, Y)
    link(so[3], None, gw1, 'execute'); set_cls(gw1, 'WidgetClass', UIP + '/WBP_RewardPopup.WBP_RewardPopup_C'); setv(gw1, 'TopLevelOnly', 'true')
    gw2 = node(g, find_tid(g, 'GetAllWidgetsOfClass', 'Widget|GetAllWidgetsOfClass'), 1300, Y)
    link(gw1, 'then', gw2, 'execute'); set_cls(gw2, 'WidgetClass', UIP + '/WBP_RecordPopup.WBP_RecordPopup_C'); setv(gw2, 'TopLevelOnly', 'true')
    nopen = op(g, 'Add', length(g, opin(gw1, 'FoundWidgets'), 1500, Y + 300), length(g, opin(gw2, 'FoundWidgets'), 1500, Y + 420), 1700, Y + 350)
    sbk = set_ext(g, 'TrainBlocked', WV(g, 'Mgr', 1700, Y + 200), 1900, Y, 'BPHomeManager')
    link(gw2, 'then', sbk, 'execute'); link(op(g, 'Greater(>)', nopen, None, 1900, Y + 350, '0'), None, sbk, 'TrainBlocked')
    # ---- buttons ----
    Y = 4400
    def mcall(prev, prevpin, fn, x, y):
        c = call(g, fn, 'BPHomeManager', x, y); link(prev, prevpin, c, 'execute'); link(WV(g, 'Mgr', x - 200, y + 200), None, c, 'self')
        return c
    e = bind_event(w, g, 'Btn_Pause', 'OnClicked', 0, Y); mcall(e, 'then', 'PauseTrain', 400, Y)
    e = bind_event(w, g, 'Btn_Resume', 'OnClicked', 0, Y + 400); mcall(e, 'then', 'ResumeTrain', 400, Y + 400)
    e = bind_event(w, g, 'Btn_Home', 'OnClicked', 0, Y + 800); c = mcall(e, 'then', 'StopTraining', 400, Y + 800)
    hud_screen(g, c, 'then', 'WBP_Home', 800, Y + 800, start_tab=1, remove_self=True)
    e = bind_event(w, g, 'Btn_Gift', 'OnClicked', 0, Y + 1300); hud_screen(g, e, 'then', 'WBP_RewardPopup', 400, Y + 1300, zorder=10)
    e = bind_event(w, g, 'Btn_Calendar', 'OnClicked', 0, Y + 1700); hud_screen(g, e, 'then', 'WBP_RecordPopup', 400, Y + 1700, zorder=10)
    e = bind_event(w, g, 'Btn_CamClose', 'OnClicked', 0, Y + 2100)
    f1 = set_vis(g, e, 'then', WV(g, 'CamOpen', 300, Y + 2300), 500, Y + 2100, lit='Collapsed')
    set_vis(g, f1, 'then', WV(g, 'CamClosed', 700, Y + 2300), 900, Y + 2100, lit=VIS_ON)
    e = bind_event(w, g, 'Btn_CamOpen', 'OnClicked', 0, Y + 2500)
    f2 = set_vis(g, e, 'then', WV(g, 'CamClosed', 300, Y + 2700), 500, Y + 2500, lit='Collapsed')
    set_vis(g, f2, 'then', WV(g, 'CamOpen', 700, Y + 2700), 900, Y + 2500, lit=VIS_ON)
    BT.compile_blueprint(w)
    cdo = unreal.get_default_object(unreal.load_object(None, HUD_PATH + '.WBP_TrainingHUD_C'))
    cdo.set_editor_property('ExIconsSq', [unreal.load_asset(UIP + '/Textures/' + t) for t in EXSQ])
    compile_save(w, HUD_PATH)
    cdo = unreal.get_default_object(unreal.load_object(None, HUD_PATH + '.WBP_TrainingHUD_C'))
    L('WBP_TrainingHUD done', 'ExIconsSq', [t.get_name() if t else None for t in cdo.get_editor_property('ExIconsSq')],
      'event graph', len(list(BT.find_nodes(BT.get_graph(w, 'EventGraph'), ''))), 'refresh', len(list(BT.find_nodes(BT.add_function_graph(w, 'Refresh'), ''))))
def check_mgr():
    # every training node in the event graph exactly once (a rerun of 'mgr' must replace, not add)
    bp = unreal.load_asset(MGR_PATH)
    g = BT.get_graph(bp, 'EventGraph')
    alln = list(BT.find_nodes(g, ''))
    def title(n):
        return str(n.get_node_title()).replace('\n', ' ').replace(' ', '')
    def count(cls, t, prefix=False):
        return sum(1 for n in alln if isinstance(n, cls) and (title(n).startswith(t) if prefix else title(n) == t))
    CF, CE, EV, IK = unreal.K2Node_CallFunction, unreal.K2Node_CustomEvent, unreal.K2Node_Event, unreal.K2Node_InputKey
    want = [('call TrainTick', CF, 'TrainTick', False, 1), ('call HandleMotion', CF, 'HandleMotion', False, 5),
            ('call SkipExercise', CF, 'SkipExercise', False, 1), ('call CreateOSCServer', CF, 'CreateOSCServer', False, 1),
            ('OSC event', CE, 'OnOscMessageReceived_Event', True, 1), ('StartTraining', CE, 'StartTraining', False, 1),
            ('StopTraining', CE, 'StopTraining', False, 1), ('Event End Play', EV, 'EventEndPlay', False, 1),
            ('Event Tick', EV, 'EventTick', False, 1), ('Event BeginPlay', EV, 'EventBeginPlay', False, 1)]
    want += [('key ' + k, IK, k, False, 1) for k in ('U', 'J', 'I', 'O', 'N', 'E')]
    nassign = sum(1 for n in alln if type(n).__name__ == 'K2Node_AssignDelegate')
    fails = 0
    for tag, cls, t, pre, n_want in want:
        have = count(cls, t, pre)
        ok = have == n_want; fails += 0 if ok else 1
        L('CHECK', tag, 'want', n_want, 'have', have, 'OK' if ok else 'FAIL')
    ok = nassign == 1; fails += 0 if ok else 1
    L('CHECK', 'assign OSC delegate', 'want', 1, 'have', nassign, 'OK' if ok else 'FAIL')
    L('CHECK', 'PASS' if fails == 0 else 'FAIL', 'fails', fails, 'nodes', len(alln))
def build_level():
    # the placed HomeManager in L_Home: new arrays are empty on a placed instance and TrainYaw was 90 there
    EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_name() != 'L_Home':
        raise RuntimeError('open L_Home first (now %s)' % world.get_name())
    cls = unreal.load_object(None, MGR_CLS)
    inst = [a for a in EAS.get_all_level_actors() if a.get_class() == cls]
    if len(inst) != 1:
        raise RuntimeError('HomeManager instances: %d' % len(inst))
    m = inst[0]
    m.set_editor_property('ExKinds', EX_KINDS)
    m.set_editor_property('ExAnims', [unreal.load_asset(ANIMP + a) for a in EX_ANIMS])
    m.set_editor_property('ExCues', [unreal.Text(t) for t in EX_CUES])
    m.set_editor_property('TrainYaw', TRAIN_YAW)
    m.set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
    L('instance', m.get_actor_label(), 'ExKinds', list(m.get_editor_property('ExKinds')), 'ExAnims',
      [a.get_name() if a else None for a in m.get_editor_property('ExAnims')], 'cues', [str(t)[:8] for t in m.get_editor_property('ExCues')],
      'TrainYaw', m.get_editor_property('TrainYaw'), 'input', m.get_editor_property('auto_receive_input'))
    L('save level', LES.save_current_level())

try:
    LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if LES.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    if 'mgr' in P['steps']:
        build_mgr()
    if 'hud' in P['steps'] and 'build_hud' in globals():
        build_hud()
    if 'level' in P['steps']:
        build_level()
    if 'check' in P['steps']:
        check_mgr()
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
