# build_skip_center.py - skip from a side lane goes to the CENTER lane (12/15 밤, HANDOFF 73). Editor Python, NOT during Play,
# with L_Home open (BP_GameManager is placed in L_JellyRoom / L_MainStage: compiling it with those maps open marks them changed).
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_skip_center.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# User 20:14 12/15: "좌우 레인에서 건너뛰기를 해 버리면 … 보스전을 뛰어넘어 달리고 있어. 건너뛰기를 하면 항시 가운데 레인으로 와서 진행하게 하자."
# Cause: BP_GameManager.DebugJumpToBoss (skip = SkipKey > PlayerRef.SkipRun > SkipPoll > here; also the B debug key) teleported the
#   player to X 47500 and the bunny to X 47730 but KEPT their Y (lane). The end trigger BP_MainStageEndZone (X 49635) is Y -400 ~ 400,
#   a side lane is Y +-460 (player HitBox +-30) -> no overlap -> no MainStageEnd -> both run on past the boss room.
# Steps:
#   'check'  read only: the DebugJumpToBoss chain, the two Make Vector Y pins, MoveToLane / LeapDir already there?
#   'center' DebugJumpToBoss: Branch (IsMainStage) True ▷ [new] PlayerRef.MoveToLane (Lane 0) ▷ [new] JellyRef.MoveToLane (Lane 0)
#            ▷ [new] Set LeapDir = 0 (Target PlayerRef: a GapLeap whose player half is still waiting in its Delay would otherwise
#            leap the player back to a side lane) ▷ SetActorLocation (player, Y 0) ▷ SetActorLocation (bunny, Y 0)
#            (the two Make Vector Y pins: the link to "Y of where it stands now" is cut and Y = 0)
#   'save'   compile BP_GameManager, node errors 0 -> save
# Log 'CLAUDE| SKC', Saved/ClaudeSurvey/skip/build_<steps>.json
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| SKC ' + s)
P = globals().get('P') or {}
STEPS = P.get('steps', ['check'])
GM = '/Game/_Jelly/Blueprints/BP_GameManager'
OUTD = ROOT + 'Saved/ClaudeSurvey/skip/'

def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '').lower()
def nexts(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]
def npos(n):
    v = BT.get_node_infos([n])[0].position          # node_xy cannot read positions here (71-4)
    return int(v.x), int(v.y)
def the_event(g, name):
    evs = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent)
           and str(n.get_node_title()).split('\n')[0].strip() == name]
    if len(evs) != 1:
        raise RuntimeError('event %s found %d times' % (name, len(evs)))
    return evs[0]
def GV(g, var, x, y):
    n = get_self(g, var, x, y)
    return [p for p in pins(n, OUT) if not is_exec(p)][0]

def parts(g):
    ev = the_event(g, 'DebugJumpToBoss')
    chain = [n for n in owned_nodes(ev) if has_exec(n)]
    sets = [n for n in chain if title(n) == 'setactorlocation']
    if len(sets) != 2:
        raise RuntimeError('DebugJumpToBoss has %d SetActorLocation (want 2): %s' % (len(sets), [title(n) for n in chain]))
    out = {'event': ev, 'chain': chain, 'sets': sets}
    for key, s in (('player', sets[0]), ('bunny', sets[1])):
        mv = nexts(pin(s, 'NewLocation'))[0]
        if title(mv) != 'makevector':
            raise RuntimeError('NewLocation of %s comes from %s' % (key, title(mv)))
        y = pin(mv, 'Y')
        out[key] = {'set': s, 'make': mv, 'y_links': [title(m) for m in nexts(y)], 'y_value': str(y.get_pin_value()),
                    'self': [title(m) for m in nexts(pin(s, 'self'))]}
    srcs = [q.get_owning_node() for q in exec_pin(sets[0]).list_connected_pins()]
    out['before_first_set'] = [title(m) for m in srcs]
    out['src_nodes'] = srcs
    return out
def state():
    g = BT.get_graph(unreal.load_asset(GM), 'EventGraph')
    p = parts(g)
    return {'chain': [title(n) for n in p['chain']],
            'player': {k: v for k, v in p['player'].items() if k in ('y_links', 'y_value', 'self')},
            'bunny': {k: v for k, v in p['bunny'].items() if k in ('y_links', 'y_value', 'self')},
            'before_first_set': p['before_first_set']}
def step_check():
    R['state'] = state()
    L('state', json.dumps(R['state'], ensure_ascii=False))
    g = BT.get_graph(unreal.load_asset(GM), 'EventGraph')
    tys = {}
    for filt, want in (('MoveToLane', 'Class|BPPlayer|MovetoLane'), ('MoveToLane', 'Class|BPBunny|MovetoLane'),
                       ('SetLeapDir', 'Class|BPPlayer|SetLeapDir')):
        ids = [str(t) for t in BT.find_node_types(g, filt, [])]
        tys[want] = want in ids or [t for t in ids if filt.lower() in t.lower()][:6]
    R['types'] = tys
    L('types', json.dumps(tys, ensure_ascii=False))

def step_center():
    g = BT.get_graph(unreal.load_asset(GM), 'EventGraph')
    p = parts(g)
    chain = [title(n) for n in p['chain']]
    if 'movetolane' in chain:
        L('center: MoveToLane already in DebugJumpToBoss', chain)
    else:
        if p['before_first_set'] != ['branch']:
            raise RuntimeError('the first SetActorLocation comes from %s (want the IsMainStage Branch)' % p['before_first_set'])
        br, s0 = p['src_nodes'][0], p['player']['set']
        x, y = npos(s0)
        y += 420
        out = [q for q in br.list_all_pins() if q.get_pin_direction() == OUT and is_exec(q) and s0 in nexts(q)][0]
        out.break_pin_links()          # the IsMainStage True pin only went to this SetActorLocation
        mp = node(g, 'Class|BPPlayer|MovetoLane', x - 900, y)
        link(GV(g, 'PlayerRef', x - 1150, y + 120), None, mp, 'self')
        setv(mp, 'Lane', '0')
        mb = node(g, 'Class|BPBunny|MovetoLane', x - 600, y)
        link(GV(g, 'JellyRef', x - 850, y + 120), None, mb, 'self')
        setv(mb, 'Lane', '0')
        sd = node(g, 'Class|BPPlayer|SetLeapDir', x - 300, y)
        link(GV(g, 'PlayerRef', x - 550, y + 120), None, sd, 'self')
        setv(sd, 'LeapDir', '0')
        link(out, None, exec_pin(mp), None)
        link(exec_pin(mp, True), None, exec_pin(mb), None)
        link(exec_pin(mb, True), None, exec_pin(sd), None)
        link(exec_pin(sd, True), None, exec_pin(s0), None)
        L('center: Branch (IsMainStage) ▷ PlayerRef.MoveToLane (0) ▷ JellyRef.MoveToLane (0) ▷ PlayerRef.LeapDir = 0 ▷ SetActorLocation (player)')
    for key in ('player', 'bunny'):
        mv = p[key]['make']
        y = pin(mv, 'Y')
        if y.list_connected_pins():
            y.break_pin_links()
        setv(mv, 'Y', '0.0')
        L('center: %s Make Vector Y = 0 (was linked to %s)' % (key, p[key]['y_links']))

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
    ok = ('movetolane' in st['chain'] and st['chain'].count('movetolane') == 2 and 'setleapdir' in st['chain']
          and st['player']['y_links'] == [] and st['bunny']['y_links'] == [])
    bp = unreal.load_asset(GM)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    total, errs = node_errors(bp)
    L('BP_GameManager compile', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:6])
    L('state', json.dumps(st, ensure_ascii=False))
    if errs or not ok:
        raise RuntimeError('not saved: errors %s state ok %s' % (errs[:3], ok))
    L('saved', EAL.save_asset(GM, only_if_is_dirty=False))

STEP_FN = {'check': step_check, 'center': step_center, 'save': step_save}
for s_name in STEPS:
    try:
        L('step', s_name)
        STEP_FN[s_name]()
    except Exception as ex:
        R['err'].append('%s: %s' % (s_name, ex))
        L('ERROR in', s_name, ex, traceback.format_exc().replace('\n', ' / ')[-700:])
        break
os.makedirs(OUTD, exist_ok=True)
with open(OUTD + 'build_' + '_'.join(STEPS) + '.json', 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(R['err']))
