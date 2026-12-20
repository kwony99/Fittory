# build_nojump.py - take the jump out of the game (2026-12-14, HANDOFF 63). The game never uses a plain jump (cards use the jump squat)
# In BP_GameManager three entries ran the same chain  DoJump(bunny) ▷ Delay 0.25 ▷ DoJump(player) ▷ CountUp :
#   OSC /jelly/jump (tutorial running: Switch on String 'jump' -> Branch(IsMainStage) False), the debug keys Space and W.
#   In the squat zone (player stopped) the camera's jump made the bunny leap and run on in the air (user 12/14 02:00).
# Steps (P = {'steps': [...]}):
#   'check'  read only: the nodes are the ones read on 12/14 (names + titles)
#   'apply'  delete the chain, the W key, the plain SpaceBar key that ran it (with its Ctrl guard), the 'jump' case's Branch
#            (the case pin stays, unconnected = nothing happens). Ctrl+Space (skip) and the other SpaceBar (CountUp) stay
#   'orphans' an old DoJump call nobody runs (no exec in or out) + the getter only it used
#   'verify' read only: no DoJump call left in the GM, keys left, compile status
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_nojump.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| NJB'
import unreal, json, os, traceback

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/wake_graph_helpers.py', encoding='utf-8').read(), globals())
OUTD = ROOT + 'Saved/ClaudeSurvey/skip/'
GM_PATH = '/Game/_Jelly/Blueprints/BP_GameManager'
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'log': []}
CHAIN = [('K2Node_CallFunction_19', 'DoJump'), ('K2Node_CallFunction_37', 'Delay'), ('K2Node_CallFunction_38', 'DoJump'),
         ('K2Node_CallFunction_22', 'CountUp')]
JUMP_CASE = ('K2Node_IfThenElse_9', 'Branch')


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| NJB ' + s)


def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '')


def keyname(k):
    return str(k.get_editor_property('input_key').get_editor_property('key_name'))


def ctrl_of(k):
    try:
        return bool(k.get_editor_property('control'))
    except Exception:
        return None


def nexts(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]


def exec_down(n, seen):
    # every node reached by exec lines from n
    out = []
    for p in pins(n, OUT):
        if not is_exec(p):
            continue
        for m in nexts(p):
            if m.get_name() not in seen:
                seen.add(m.get_name()); out.append(m); out += exec_down(m, seen)
    return out


def targets(g):
    nb = {n.get_name(): n for n in BT.find_nodes(g, '')}
    bad = []
    for nm, tt in CHAIN + [JUMP_CASE]:
        n = nb.get(nm)
        if n is None or not title(n).startswith(tt):
            bad.append('%s is %s not %s' % (nm, title(n) if n else None, tt))
    keys = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_InputKey)]
    w = [k for k in keys if keyname(k) == 'W']
    sp = [k for k in keys if keyname(k) == 'SpaceBar' and not ctrl_of(k)]
    first = nb.get(CHAIN[0][0])
    # the plain SpaceBar whose chain reaches the jump (through the Ctrl guard Branch)
    sp_jump = [k for k in sp if first is not None and first.get_name() in {m.get_name() for m in exec_down(k, set())}]
    case = nb.get(JUMP_CASE[0])
    if case is not None:
        src = [q for q in exec_pin(case).list_connected_pins()]
        if not (len(src) == 1 and str(src[0].get_pin_name()) == 'jump'):
            bad.append('the Branch is not on the jump case: %s' % [str(q.get_pin_name()) for q in src])
    return nb, w, sp_jump, bad


def step_check():
    gm = unreal.load_asset(GM_PATH); g = BT.get_graph(gm, 'EventGraph')
    nb, w, sp_jump, bad = targets(g)
    RES['w'] = [k.get_name() for k in w]; RES['space_jump'] = [k.get_name() for k in sp_jump]
    if len(w) != 1 or len(sp_jump) != 1:
        bad.append('keys W %d, jump Space %d' % (len(w), len(sp_jump)))
    RES['bad'] = bad
    L('W', RES['w'], 'Space->jump', RES['space_jump'], 'bad', bad)
    L('CHECK', 'OK' if not bad else 'BAD')


def step_apply():
    gm = unreal.load_asset(GM_PATH); g = BT.get_graph(gm, 'EventGraph')
    nb, w, sp_jump, bad = targets(g)
    if bad or len(w) != 1 or len(sp_jump) != 1:
        if not w and not sp_jump and all(nb.get(nm) is None for nm, _ in CHAIN + [JUMP_CASE]):
            L('already done'); return
        raise RuntimeError('targets not as read on 12/14: %s W %d Space %d' % (bad, len(w), len(sp_jump)))
    kill = {}
    for k in w + sp_jump:
        kill[k.get_name()] = k
        for m in exec_down(k, set()):
            kill[m.get_name()] = m              # W: the chain, Space: its Ctrl guard Branch + the chain
    kill[JUMP_CASE[0]] = nb[JUMP_CASE[0]]
    for nm, _ in CHAIN:
        kill[nm] = nb[nm]
    # nothing else may run into what we delete (other than the three entries)
    for n in list(kill.values()):
        for p in pins(n, IN):
            if not is_exec(p):
                continue
            for q in p.list_connected_pins():
                o = q.get_owning_node()
                if o.get_name() not in kill and not isinstance(o, unreal.K2Node_SwitchString):
                    raise RuntimeError('%s is also reached from %s - stop' % (title(n), title(o)))
    # pure nodes that only feed what we delete
    changed = True
    while changed:
        changed = False
        for n in BT.find_nodes(g, ''):
            if n.get_name() in kill or has_exec(n):
                continue
            outs = [q.get_owning_node() for p in pins(n, OUT) for q in p.list_connected_pins()]
            if outs and all(o.get_name() in kill for o in outs):
                kill[n.get_name()] = n; changed = True
    L('deleting', len(kill), sorted(title(n) for n in kill.values()))
    for n in kill.values():
        BT.delete_node(n)
    BT.compile_blueprint(gm)
    errs = graph_errors(gm, ['EventGraph'])
    L('compiled', str(gm.get_editor_property('status')), 'errors', errs[:6])
    if errs:
        raise RuntimeError('GM has node errors - not saved')
    L('saved', EAL.save_asset(GM_PATH, only_if_is_dirty=False))


def step_orphans():
    # an old DoJump call with nothing running into it (12/14: K2Node_CallFunction_9 at 0,0, only its target linked) + its own getter
    gm = unreal.load_asset(GM_PATH); g = BT.get_graph(gm, 'EventGraph')
    kill = {}
    for n in BT.find_nodes(g, ''):
        if title(n) == 'DoJump' and not exec_pin(n).list_connected_pins() and not exec_pin(n, True).list_connected_pins():
            kill[n.get_name()] = n
    for n in BT.find_nodes(g, ''):
        if n.get_name() in kill or has_exec(n):
            continue
        outs = [q.get_owning_node() for p in pins(n, OUT) for q in p.list_connected_pins()]
        if outs and all(o.get_name() in kill for o in outs):
            kill[n.get_name()] = n
    L('orphans', sorted('%s %s' % (title(n), n.get_name()) for n in kill.values()))
    if not kill:
        return
    for n in kill.values():
        BT.delete_node(n)
    BT.compile_blueprint(gm)
    errs = graph_errors(gm, ['EventGraph'])
    L('compiled', str(gm.get_editor_property('status')), 'errors', errs[:6])
    if errs:
        raise RuntimeError('GM has node errors - not saved')
    L('saved', EAL.save_asset(GM_PATH, only_if_is_dirty=False))


def step_verify():
    gm = unreal.load_asset(GM_PATH); g = BT.get_graph(gm, 'EventGraph')
    jumps = [n for n in BT.find_nodes(g, '') if title(n) == 'DoJump']
    keys = sorted('%s%s' % ('Ctrl+' if ctrl_of(k) else '', keyname(k)) for k in BT.find_nodes(g, '') if isinstance(k, unreal.K2Node_InputKey))
    sw = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_SwitchString)]
    jump_pins = []
    for s in sw:
        for p in pins(s, OUT):
            if str(p.get_pin_name()) == 'jump':
                jump_pins.append(len(p.list_connected_pins()))
    RES['verify'] = {'DoJump_calls': len(jumps), 'keys': keys, 'jump_case_links': jump_pins, 'status': str(gm.get_editor_property('status'))}
    ok = not jumps and 'W' not in keys and 'Ctrl+SpaceBar' in keys and all(c == 0 for c in jump_pins)
    L('verify', RES['verify'])
    L('VERIFY', 'OK' if ok else 'BAD')


try:
    for st in P['steps']:
        {'check': step_check, 'apply': step_apply, 'orphans': step_orphans, 'verify': step_verify}[st]()
    L('DONE')
except Exception as ex:
    RES['error'] = traceback.format_exc()
    L('ERROR', ex, traceback.format_exc().replace('\n', ' / ')[-1200:])
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'build_nojump.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
