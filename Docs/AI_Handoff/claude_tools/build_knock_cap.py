# build_knock_cap.py - boss fight polish (12/15 오후 3, HANDOFF 69). Editor Python, NOT during Play, on a map WITHOUT the boss
#   arena (L_Home) -> L_MainStage keeps following the class defaults (its .umap has no AttackMax / Knock* values saved).
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_knock_cap.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# User 15:00: "크로스 크런치를 빠르게 5번 해버리면 총 2번의 페이즈로 끝나버릴 수 있어 -> 한 번에 최대 4번" and "바람 공격에서 버니가
#   버티지 못하고 뒤로 쓰러지고 나서 너무 빠르게 후다닥 일어나서 돌아와. 천천히 일어나게."
# Steps (P['steps']):
#   'check' read only: AttackMax, the Knock* values, the PlayKnockDown chain, WindFail's wait before ReturnHome
#   'cap'   BP_BossArena class default AttackMax 5 -> 4 (HP 10: 4 + 4 + 2 = the drone falls in the 3rd stun; PunchHit already ends
#           the stun 1 s after the AttackMax-th punch)
#   'vars'  new float variables (Instance Editable, category Knock): KnockFallTime 1.5 (s of Boss_KnockDown_V3 forward, as before),
#           KnockHold 0.6 (s it lies still), KnockRiseRate 0.6 (backwards speed = getting up; it takes KnockFallTime / KnockRiseRate
#           = 2.5 s, before 0.75 s at -2), KnockAfter 0.4 (s it stands before walking home)
#   'knock' PlayKnockDown:  Play Animation (KnockDown) -> Delay (KnockFallTime) -> [new] Branch (DroneDown) False -> [new] Set Play
#           Rate 0 -> [new] Delay (KnockHold) -> [new] Branch (DroneDown) False -> Set Play Rate (KnockRiseRate x -1)
#           (the DroneDown guards: a Ctrl+Space skip while the bunny is down must not play the victory anim backwards, HANDOFF 62-5)
#   'wait'  WindFail: the Delay 2.4 after the drone's MoveComponentTo (1.2 s) and before Branch (DroneDown) > InputOn > ReturnHome:
#           Duration <- max(KnockFallTime + KnockHold + KnockFallTime / KnockRiseRate + KnockAfter - 1.2, 0.2)  (1.2 = that move's
#           OverTime, read from the node) -> the walk starts 5.0 s after the fail (before about 3.6 s)
#   'save'  compile, node errors 0 -> save BP_BossArena
# Runs once: a step that finds its change already there only says so. Log 'CLAUDE| BKC', Saved/ClaudeSurvey/knock/build_<steps>.json
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| BKC ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['check'])
AR = '/Game/_Jelly/Blueprints/BP_BossArena'
ARC = AR + '.BP_BossArena_C'
OUTD = ROOT + 'Saved/ClaudeSurvey/knock/'
KNOCK_ANIM = 'Boss_KnockDown_V3'
FLOATS = [('KnockFallTime', 1.5), ('KnockHold', 0.6), ('KnockRiseRate', 0.6), ('KnockAfter', 0.4)]
CAP = 4
WAIT_DELAY = 'K2Node_CallFunction_97'          # WindFail's Delay 2.4 (12/15 probe) - checked below before it is touched
WAIT_MOVE = 'K2Node_CallFunction_95'           # the MoveComponentTo (drone home, 1.2 s) right before it

def title(n):
    return str(n.get_node_title()).lower().replace(' ', '').replace('\n', '')
def npos(n):
    v = BT.get_node_infos([n])[0].position
    return int(v.x), int(v.y)
def nxt(n, name=None):
    p = pin(n, name, True) if name else exec_pin(n, True)
    q = p.list_connected_pins()
    if len(q) != 1:
        raise RuntimeError('%s %s has %d links' % (n.get_name(), p.get_pin_name(), len(q)))
    return q[0].get_owning_node()
def src_of(p):
    q = p.list_connected_pins()
    return q[0] if len(q) == 1 else None
def GV(g, var, x, y):
    n = get_self(g, var, x, y)
    for p in pins(n, OUT):
        if 'exec' not in str(p.get_pin_type_display_string()).lower():
            return p
    raise RuntimeError('no data out on Get ' + var)
def by_name(g, name):
    for n in BT.find_nodes(g, ''):
        if n.get_name() == name:
            return n
    return None
def graph():
    return BT.get_graph(unreal.load_asset(AR), 'EventGraph')
def knock_chain(g):
    ev = [n for n in BT.find_nodes(g, 'PlayKnockDown') if isinstance(n, unreal.K2Node_CustomEvent)]
    if len(ev) != 1:
        raise RuntimeError('PlayKnockDown event found %d times' % len(ev))
    pa = nxt(ev[0]); d1 = nxt(pa)
    if not (title(pa).startswith('playanimation') and title(d1).startswith('delay')):
        raise RuntimeError('PlayKnockDown does not start Play Animation > Delay: %s %s' % (title(pa), title(d1)))
    return ev[0], pa, d1
def wait_nodes(g):
    d = by_name(g, WAIT_DELAY); m = by_name(g, WAIT_MOVE)
    if d is None or m is None or not title(d).startswith('delay') or not title(m).startswith('movecomponentto'):
        raise RuntimeError('WindFail wait nodes moved (%s %s) - read the graph again (bp_event_probe WindFail)' % (d, m))
    outs = [q.get_owning_node().get_name() for p in pins(m, OUT) if 'exec' in str(p.get_pin_type_display_string()).lower()
            for q in p.list_connected_pins()]
    if d.get_name() not in outs:
        raise RuntimeError('the MoveComponentTo does not lead to the Delay (%s)' % outs)
    br = nxt(d)
    cnd = src_of(pin(br, 'Condition'))
    if not title(br).startswith('branch') or cnd is None or 'dronedown' not in title(cnd.get_owning_node()):
        raise RuntimeError('the Delay is not followed by Branch (DroneDown)')
    si = nxt(br, 'else')
    if 'inputon' not in title(si) or 'returnhome' not in title(nxt(si)):
        raise RuntimeError('Branch False is not Set InputOn > ReturnHome: %s' % title(si))
    return m, d
def state():
    g = graph()
    cdo = unreal.get_default_object(unreal.load_class(None, ARC))
    st = {'AttackMax': cdo.get_editor_property('AttackMax')}
    for nm, _ in FLOATS:
        try:
            st[nm] = round(cdo.get_editor_property(nm), 3)
        except Exception:
            st[nm] = None
    ev, pa, d1 = knock_chain(g)
    chain = []
    n = d1
    for _ in range(8):
        chain.append(title(n))
        try:
            n = nxt(n, 'else') if title(n).startswith('branch') else nxt(n)
        except Exception:
            break
    st['knock_chain'] = chain
    st['knock_delay_from_var'] = src_of(pin(d1, 'Duration')) is not None
    m, d = wait_nodes(g)
    st['wait_from_vars'] = src_of(pin(d, 'Duration')) is not None
    st['move_overtime'] = pin(m, 'OverTime').get_pin_value() if hasattr(pin(m, 'OverTime'), 'get_pin_value') else None
    return st

def step_check():
    R['state'] = state(); L('check', json.dumps(R['state'], ensure_ascii=False))

def step_cap():
    cdo = unreal.get_default_object(unreal.load_class(None, ARC))
    old = cdo.get_editor_property('AttackMax')
    cdo.set_editor_property('AttackMax', CAP)
    L('AttackMax', old, '->', cdo.get_editor_property('AttackMax'))

def step_vars():
    bp = unreal.load_asset(AR)
    have = var_names(bp)
    for nm, _ in FLOATS:
        if nm not in have:
            ensure_var(bp, nm, 'float', editable=True)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ARC))
    for nm, v in FLOATS:
        cdo.set_editor_property(nm, v)
    L('vars', [(nm, round(cdo.get_editor_property(nm), 3)) for nm, _ in FLOATS])

def step_knock():
    g = graph()
    ev, pa, d1 = knock_chain(g)
    if src_of(pin(d1, 'Duration')) is not None:
        L('knock: already uses KnockFallTime'); return
    r1 = nxt(d1)
    if not title(r1).startswith('setplayrate'):
        raise RuntimeError('after the Delay comes %s, not Set Play Rate' % title(r1))
    if exec_pin(r1, True).list_connected_pins():
        raise RuntimeError('Set Play Rate has something after it - not the 12/15 chain')
    mesh = src_of(pin(r1, 'self'))
    if mesh is None:
        raise RuntimeError('Set Play Rate has no target')
    x, y = npos(d1); y += 380
    b1 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x + 260, y)
    link(GV(g, 'DroneDown', x + 60, y + 160), None, b1, 'Condition')
    r0 = node(g, find_tid(g, 'SetPlayRate', 'Components|Animation|SetPlayRate'), x + 520, y)
    link(mesh, None, r0, 'self'); setv(r0, 'Rate', '0.0')
    dh = node(g, 'Utilities|FlowControl|Delay', x + 840, y)
    link(GV(g, 'KnockHold', x + 640, y + 200), None, dh, 'Duration')
    b2 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x + 1100, y)
    link(GV(g, 'DroneDown', x + 900, y + 200), None, b2, 'Condition')
    neg = op(g, 'Multiply', GV(g, 'KnockRiseRate', x + 1100, y + 340), None, x + 1320, y + 340, bval='-1.0')
    # rewire: Delay -> b1 (False) -> r0 -> dh -> b2 (False) -> r1
    out = exec_pin(d1, True)
    out.break_pin_links()
    link(out, None, exec_pin(b1), None)
    link(pin(b1, 'else', True), None, exec_pin(r0), None)
    link(exec_pin(r0, True), None, exec_pin(dh), None)
    link(exec_pin(dh, True), None, exec_pin(b2), None)
    link(pin(b2, 'else', True), None, exec_pin(r1), None)
    link(GV(g, 'KnockFallTime', x - 220, y - 200), None, d1, 'Duration')
    link(neg, None, r1, 'Rate')
    L('knock: Delay (KnockFallTime) > Branch DroneDown > Set Play Rate 0 > Delay (KnockHold) > Branch DroneDown > Set Play Rate (-KnockRiseRate)')

def step_wait():
    g = graph()
    m, d = wait_nodes(g)
    if src_of(pin(d, 'Duration')) is not None:
        L('wait: already computed'); return
    ot = float(pin(m, 'OverTime').get_pin_value())
    x, y = npos(d); y += 420
    fall = GV(g, 'KnockFallTime', x - 900, y)
    rise = op(g, 'Divide', GV(g, 'KnockFallTime', x - 900, y + 120), GV(g, 'KnockRiseRate', x - 900, y + 220), x - 650, y + 150)
    a1 = op(g, 'Add', fall, GV(g, 'KnockHold', x - 650, y - 40), x - 420, y)
    a2 = op(g, 'Add', a1, rise, x - 220, y + 60)
    a3 = op(g, 'Add', a2, GV(g, 'KnockAfter', x - 220, y + 220), x - 20, y + 100)
    s1 = op(g, 'Subtract', a3, None, x + 180, y + 100, bval=str(ot))
    mx = node(g, 'Math|Float|Max(Float)', x + 380, y + 100)
    link(s1, None, mx, 'A'); setv(mx, 'B', '0.2')
    link(opin(mx, 'ReturnValue'), None, d, 'Duration')
    L('wait: Delay', d.get_name(), 'Duration = max(KnockFallTime + KnockHold + KnockFallTime / KnockRiseRate + KnockAfter - %s, 0.2)' % ot)

def node_errors(bp):
    errs, total = [], 0
    for n in BT.find_nodes(BT.get_graph(bp, 'EventGraph'), ''):
        total += 1
        try:
            js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
            em = json.loads(js).get('ErrorMsg', '') if js else ''
        except Exception as ex:
            em = 'probe failed %s' % ex
        if em:
            errs.append([n.get_name(), str(n.get_node_title()), em[:160]])
    return total, errs

def step_save():
    bp = unreal.load_asset(AR)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    total, errs = node_errors(bp)
    st = state()
    R['state'] = st
    L('compile', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:6], 'state', json.dumps(st, ensure_ascii=False))
    ok = (st['AttackMax'] == CAP and all(st[nm] == v for nm, v in FLOATS) and st['knock_delay_from_var'] and st['wait_from_vars']
          and st['knock_chain'][:6] == ['delay', 'branch', 'setplayrate', 'delay', 'branch', 'setplayrate'])
    if errs or 'ERROR' in str(bp.get_editor_property('status')).upper() or not ok:
        raise RuntimeError('not saved: errors %s ok %s' % (errs[:3], ok))
    L('saved', EAL.save_asset(AR, only_if_is_dirty=False))

STEP_FN = {'check': step_check, 'cap': step_cap, 'vars': step_vars, 'knock': step_knock, 'wait': step_wait, 'save': step_save}
for s_name in STEPS:
    try:
        L('step', s_name)
        STEP_FN[s_name]()
    except Exception as ex:
        R['err'].append('%s: %s\n%s' % (s_name, ex, traceback.format_exc()))
        L('ERROR in', s_name, ex, traceback.format_exc().replace('\n', ' / ')[-600:])
        break
os.makedirs(OUTD, exist_ok=True)
with open(OUTD + 'build_' + '_'.join(STEPS) + '.json', 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(R['err']))
