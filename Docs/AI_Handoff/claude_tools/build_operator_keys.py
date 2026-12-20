# build_operator_keys.py - operator key F7 (wind +1) + tutorial oblique practice picture (12/15 저녁, HANDOFF 71).
# Editor Python, NOT during Play, with L_Home open (BP_Player / BP_GameManager are placed in L_JellyRoom / L_MainStage: compiling
# them with those maps open marks the maps changed).
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_operator_keys.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# User 17:57 12/15: "힘들어서 보스까지 가지 못하는 사용자 … 단축키를 누르면 태엽 HP 게이지가 한 칸 채워 주는 단축키" and
#   "오블리크 두 번 … 한 번 한 번 총 두 번 하고 나면 예시 사진이 한 번 더 바뀌어 … 사진이 안 바뀌는 거야"
# Steps (P['steps'], each re-runnable: a change that is already there is only reported):
#   'check'   read only: F7 key / WindKey / OperatorWind there?, OnStretch practice links, what the P key's AddWarmup targets
#   'oblique' BP_Player OnStretch (practice): Set ObliqueRightDone ▷ [new] Branch (ObliqueLeftDone) False ▷ ShowObliqueSide (false)
#             ▷ ObliqueRep / True ▷ ObliqueRep (no picture change: both sides are done); the left side the same way with
#             Branch (ObliqueRightDone) before ShowObliqueSide (true)
#   'player'  BP_Player new event OperatorWind:
#             Branch (IsWarmingUp) True ▷ AddWarmup (= one hip circle) / False ▷ IsValid (ManagerRef.GameOverWidget) Is Not Valid ▷
#             Branch (NOT IsDead AND (ManagerRef.RunStarted OR ManagerRef.BossActive) AND WindGauge < WindMax) True ▷ Set WindGauge
#             (WindGauge + 1) ▷ UpdateCells (SubtitleWidget.WindGauge, Current = WindGauge) ▷ WindKeyTurn (BunnyRef) ▷ SndRep ▷
#             Print String ("operator wind +1", log only)
#   'gm'      BP_GameManager new event WindKey ▷ IsValid (PlayerRef) ▷ PlayerRef.OperatorWind, and key F7 (Pressed) ▷ WindKey
#   'save'    compile both, node errors 0 -> save BP_Player and BP_GameManager
# A step that fails half way leaves unsaved changes: throw them away with reload_from_disk.py (BP_Player / BP_GameManager), then
# run again. (12/15: a quick 'undo' that deleted nodes by height read every node at height 0 - node_xy cannot read node positions
# from Python here - and removed the whole graph in memory; reload_from_disk.py brought it back, nothing was saved.)
# Log 'CLAUDE| OPK', Saved/ClaudeSurvey/operator/build_<steps>.json
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| OPK ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['check'])
PL = '/Game/_Jelly/Blueprints/BP_Player'
GM = '/Game/_Jelly/Blueprints/BP_GameManager'
OUTD = ROOT + 'Saved/ClaudeSurvey/operator/'
KEY = 'F7'

def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '').lower()
def nexts(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]
def eg(path):
    return BT.get_graph(unreal.load_asset(path), 'EventGraph')
def events(g):
    out = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_CustomEvent):
            # CustomFunctionName cannot be read from Python here: the node title's first line is the name (wake_graph_helpers.py)
            out.setdefault(str(n.get_node_title()).split('\n')[0].strip(), []).append(n)
    return out
def one_event(g, name):
    e = events(g).get(name, [])
    if len(e) != 1:
        raise RuntimeError('event %s found %d times' % (name, len(e)))
    return e[0]
def keys_of(g):
    out = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_InputKey):
            out.setdefault(str(n.get_editor_property('input_key').get_editor_property('key_name')), []).append(n)
    return out
def npos(n):
    # node_xy (bp_build_helpers) reads node_pos_x / _y, which Python cannot read here -> always (0, 0)
    v = BT.get_node_infos([n])[0].position
    return int(v.x), int(v.y)
def lowest_y(g):
    ys = [npos(n)[1] for n in BT.find_nodes(g, '')]
    return max(ys) if ys else 0
def call_tid(g, name):
    want = name.lower()
    ids = [str(t) for t in BT.find_node_types(g, name, [])]
    cand = sorted([t for t in ids if t.startswith('CallFunction|') and t.split('|')[-1].replace(' ', '').lower() == want], key=len)
    if not cand:
        raise RuntimeError('no call node for %s; got %s' % (name, ids[:10]))
    return cand[0]
def GV(g, var, x, y):
    n = get_self(g, var, x, y)
    for p in pins(n, OUT):
        if not is_exec(p):
            return p
    raise RuntimeError('no data out on Get ' + var)
def ext(g, tid, self_pin, x, y):
    n = node(g, tid, x, y)
    link(self_pin, None, n, 'self')
    return n
def ext_out(g, tid, self_pin, x, y):
    n = ext(g, tid, self_pin, x, y)
    return [p for p in pins(n, OUT) if not is_exec(p)][0]
# ---------------- oblique ----------------
def oblique_sides(g):
    # the two ShowObliqueSide calls of OnStretch's practice branch, each with its Set *Done node, the other side's flag and ObliqueRep
    ev = one_event(g, 'OnStretch')
    out = []
    for n in owned_nodes(ev):
        if title(n) != 'showobliqueside':
            continue
        srcs = [q.get_owning_node() for q in exec_pin(n).list_connected_pins()]
        after = nexts(exec_pin(n, True))
        right = str(pin(n, 'Right').get_pin_value()).lower()
        other = 'ObliqueLeftDone' if right == 'false' else 'ObliqueRightDone'
        out.append({'node': n, 'srcs': srcs, 'after': after, 'right': right, 'other': other})
    if len(out) != 2:
        raise RuntimeError('OnStretch has %d ShowObliqueSide calls (want 2)' % len(out))
    return out
def guarded(s):
    return (len(s['srcs']) == 1 and isinstance(s['srcs'][0], unreal.K2Node_IfThenElse)
            and title(nexts(pin(s['srcs'][0], 'Condition'))[0]) == 'get' + s['other'].lower())
def step_oblique():
    g = eg(PL)
    for s in oblique_sides(g):
        if guarded(s):
            L('oblique: ShowObliqueSide (Right=%s) already behind Branch (%s)' % (s['right'], s['other'])); continue
        if len(s['srcs']) != 1 or not title(s['srcs'][0]).startswith('setoblique'):
            raise RuntimeError('ShowObliqueSide (Right=%s) comes from %s' % (s['right'], [title(m) for m in s['srcs']]))
        if len(s['after']) != 1 or title(s['after'][0]) != 'obliquerep':
            raise RuntimeError('after ShowObliqueSide (Right=%s) comes %s' % (s['right'], [title(m) for m in s['after']]))
        st, sh, rep = s['srcs'][0], s['node'], s['after'][0]
        x, y = npos(sh)
        br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x - 40, y - 260)
        link(GV(g, s['other'], x - 260, y - 160), None, br, 'Condition')
        out = exec_pin(st, True)
        out.break_pin_links()
        link(out, None, exec_pin(br), None)
        link(pin(br, 'else', True), None, exec_pin(sh), None)
        link(pin(br, 'then', True), None, exec_pin(rep), None)
        L('oblique: %s ▷ Branch (%s) False ▷ ShowObliqueSide (Right=%s) ▷ ObliqueRep / True ▷ ObliqueRep' % (title(st), s['other'], s['right']))

# ---------------- player ----------------
def step_player():
    bp = unreal.load_asset(PL)
    g = BT.get_graph(bp, 'EventGraph')
    if 'OperatorWind' in events(g):
        ev = one_event(g, 'OperatorWind')
        if exec_pin(ev, True).list_connected_pins():
            chain = [title(m) for m in owned_nodes(ev) if has_exec(m)]
            if 'printstring' not in chain:
                raise RuntimeError('OperatorWind is half made %s - reload_from_disk.py BP_Player, then run again' % chain)
            L('player: OperatorWind already built'); return
    else:
        BT.add_event(bp, 'OperatorWind', IP(0, lowest_y(g) + 2400))
        ev = one_event(g, 'OperatorWind')
    x, y = npos(ev)
    b1 = branch(g, ev, 'then', GV(g, 'IsWarmingUp', x + 120, y + 180), x + 320, y)
    aw = node(g, call_tid(g, 'AddWarmup'), x + 620, y - 220)
    link(pin(b1, 'then', True), None, exec_pin(aw), None)
    mgr = GV(g, 'ManagerRef', x + 200, y + 700)
    rs = ext_out(g, 'Class|BPGameManager|GetRunStarted', mgr, x + 420, y + 600)
    ba = ext_out(g, 'Class|BPGameManager|GetBossActive', mgr, x + 420, y + 720)
    gow = ext_out(g, 'Class|BPGameManager|GetGameOverWidget', mgr, x + 420, y + 840)
    playing = bool_or(g, rs, ba, x + 700, y + 640)
    alive = NOT(g, 'IsDead', x + 500, y + 460)
    room = op(g, 'Less(<)', GV(g, 'WindGauge', x + 600, y + 1000), GV(g, 'WindMax', x + 600, y + 1100), x + 820, y + 1000)
    cond = AND(g, [alive, playing, room], x + 1100, y + 600)
    # the pure object IsValid cannot be made here (create_node gives the exec macro for every 'Utilities|IsValid' id):
    # Branch (IsWarmingUp) False ▷ IsValid (GameOverWidget) Is Not Valid ▷ Branch (cond)
    vb, _, vno = valid_branch(g, b1, 'else', gow, x + 1000, y + 200)
    b2 = branch(g, vb, vno, cond, x + 1500, y + 200)
    plus = op(g, 'Add', GV(g, 'WindGauge', x + 1500, y + 520), None, x + 1700, y + 520, bval='1')
    sw = SET(g, b2, 'then', 'WindGauge', x + 1800, y + 200, val=plus)
    sub = GV(g, 'SubtitleWidget', x + 1900, y + 560)
    wg = ext_out(g, 'Class|WBPSubtitle|GetWindGauge', sub, x + 2100, y + 560)
    uc = node(g, 'Class|WBPWindGauge|UpdateCells', x + 2300, y + 200)
    link(exec_pin(sw, True), None, exec_pin(uc), None)
    link(wg, None, uc, 'self')
    link(GV(g, 'WindGauge', x + 2100, y + 700), None, uc, 'Current')
    kt = node(g, 'Class|BPBunny|WindKeyTurn', x + 2650, y + 200)
    link(exec_pin(uc, True), None, exec_pin(kt), None)
    link(GV(g, 'BunnyRef', x + 2450, y + 480), None, kt, 'self')
    sr = node(g, call_tid(g, 'SndRep'), x + 2950, y + 200)
    link(exec_pin(kt, True), None, exec_pin(sr), None)
    ps = node(g, find_tid(g, 'PrintString', 'PrintString'), x + 3200, y + 200)
    link(exec_pin(sr, True), None, exec_pin(ps), None)
    setv(ps, 'InString', 'operator wind +1 (F7)')
    setv(ps, 'bPrintToScreen', 'false')
    setv(ps, 'bPrintToLog', 'true')
    L('player: OperatorWind built (Branch IsWarmingUp > AddWarmup / guarded +1 > UpdateCells > WindKeyTurn > SndRep > Print)')

# ---------------- gm ----------------
def step_gm():
    bp = unreal.load_asset(GM)
    g = BT.get_graph(bp, 'EventGraph')
    if 'WindKey' not in events(g):
        BT.add_event(bp, 'WindKey', IP(0, lowest_y(g) + 2400))
        L('gm: event WindKey added')
    ev = one_event(g, 'WindKey')
    x, y = npos(ev)
    if exec_pin(ev, True).list_connected_pins():
        L('gm: WindKey already has a body')
    else:
        pr = GV(g, 'PlayerRef', x + 60, y + 220)
        vb, vp, _ = valid_branch(g, ev, 'then', pr, x + 300, y)
        ow = node(g, 'Class|BPPlayer|OperatorWind', x + 700, y)
        link(pin(vb, vp, True), None, exec_pin(ow), None)
        link(GV(g, 'PlayerRef', x + 500, y + 220), None, ow, 'self')
        L('gm: WindKey ▷ IsValid (PlayerRef) ▷ PlayerRef.OperatorWind')
    ks = keys_of(g).get(KEY, [])
    if ks:
        L('gm: key', KEY, 'already there ->', [title(m) for k in ks for m in nexts(pin(k, 'Pressed', True))])
    else:
        k = node(g, 'Input|KeyboardEvents|' + KEY, x - 700, y)
        c = node(g, call_tid(g, 'WindKey'), x - 380, y)
        link(k, 'Pressed', c, 'execute')
        L('gm: key', KEY, 'Pressed ▷ WindKey')

# ---------------- check / save ----------------
def state():
    st = {}
    gp, gg = eg(PL), eg(GM)
    try:
        st['oblique'] = [[s['right'], s['other'], guarded(s)] for s in oblique_sides(gp)]
    except Exception as ex:
        st['oblique'] = 'ERR %s' % ex
    ev = events(gp).get('OperatorWind')
    st['OperatorWind'] = [title(m) for m in owned_nodes(ev[0]) if has_exec(m)] if ev else None
    ev = events(gg).get('WindKey')
    st['WindKey'] = [title(m) for m in owned_nodes(ev[0]) if has_exec(m)] if ev else None
    st['F7'] = [[title(m) for m in nexts(pin(k, 'Pressed', True))] for k in keys_of(gg).get(KEY, [])]
    # what the P key's AddWarmup targets (PlayerRef?)
    try:
        pk = keys_of(gg).get('P', [])
        tg = []
        for k in pk:
            for n in owned_nodes(k):
                if title(n) == 'addwarmup':
                    tg.append([title(m) for m in nexts(pin(n, 'self'))])
        st['P_key_addwarmup_self'] = tg
    except Exception as ex:
        st['P_key_addwarmup_self'] = 'ERR %s' % ex
    return st
TYPES = [(PL, 'GetRunStarted', 'Class|BPGameManager|GetRunStarted'), (PL, 'GetBossActive', 'Class|BPGameManager|GetBossActive'),
         (PL, 'GetGameOverWidget', 'Class|BPGameManager|GetGameOverWidget'), (PL, 'GetWindGauge', 'Class|WBPSubtitle|GetWindGauge'),
         (PL, 'UpdateCells', 'Class|WBPWindGauge|UpdateCells'), (PL, 'WindKeyTurn', 'Class|BPBunny|WindKeyTurn'),
         (PL, 'Less', 'Utilities|Operators|Less(<)'), (GM, 'F7', 'Input|KeyboardEvents|F7')]
def step_check():
    st = state()
    R['state'] = st
    L('state', json.dumps(st, ensure_ascii=False))
    tys = {}
    for path, filt, want in TYPES:
        ids = [str(t) for t in BT.find_node_types(eg(path), filt, [])]
        tys[want] = want in ids or [t for t in ids if filt.lower() in t.lower()][:6]
    R['types'] = tys
    L('types', json.dumps(tys, ensure_ascii=False))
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
            errs.append([n.get_name(), str(n.get_node_title()).split('\n')[0], em[:160]])
    return total, errs
def step_save():
    st = state()
    R['state'] = st
    ok = (isinstance(st['oblique'], list) and all(s[2] for s in st['oblique']) and st['OperatorWind'] and st['WindKey']
          and st['F7'] == [['windkey']])
    for path in (PL, GM):
        bp = unreal.load_asset(path)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        total, errs = node_errors(bp)
        L(path.split('/')[-1], 'compile', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:6])
        if errs or 'ERROR' in str(bp.get_editor_property('status')).upper():
            raise RuntimeError('%s not saved: %s' % (path, errs[:3]))
    L('state', json.dumps(st, ensure_ascii=False))
    if not ok:
        raise RuntimeError('state not complete - not saved')
    for path in (PL, GM):
        L('saved', path.split('/')[-1], EAL.save_asset(path, only_if_is_dirty=False))

STEP_FN = {'check': step_check, 'oblique': step_oblique, 'player': step_player, 'gm': step_gm, 'save': step_save}
for s_name in STEPS:
    try:
        L('step', s_name)
        STEP_FN[s_name]()
    except Exception as ex:
        R['err'].append('%s: %s\n%s' % (s_name, ex, traceback.format_exc()))
        L('ERROR in', s_name, ex, traceback.format_exc().replace('\n', ' / ')[-700:])
        break
os.makedirs(OUTD, exist_ok=True)
with open(OUTD + 'build_' + '_'.join(STEPS) + '.json', 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(R['err']))
