# build_follow.py - the training bunny follows the player (교수님 피드백 B, 2026-12-14, HANDOFF 65)
# Design: Docs/AI_Handoff/specs/2026-12-14-training-follow-design.md (states, segment table), plan: plans/2026-12-14-training-follow-plan.md
# BP_HomeManager only. New variables are NOT instance editable -> class defaults only, L_Home never needs saving.
# Steps (P = {'steps': [...]}):
#   'check'   read only: the hook nodes have the 12/14 names / titles / exec links, node types exist, which Follow* already exist
#   'vars'    13 variables (FollowMode, FollowIdle, FollowSegEnd, FollowSegDown, FollowPendUp, FollowQueued, FollowQueueDir,
#             FollowIdleDemo, arrays FollowA0 / A1 / B0 / B1 / FollowRate) + 5 function graphs with their inputs, compile
#   'funcs'   the bodies of FollowDemo / FollowPlay(T0, T1, Down) / FollowRep(Dir) / FollowSignal(Motion, Dir) / FollowTick(Dt)
#             (each graph cleared and built again = can be run again), compile
#   'defaults' the segment table + FollowIdleDemo 6 into the class defaults
#   'hooks'   StartTraining / NextExercise: Play Animation (Looping) -> FollowDemo; TrainTick: Sequence pin -> FollowTick(Dt),
#             calibration end (after Vo_Cue) -> Branch(FollowMode != 2) -> FollowDemo; HandleMotion: after the gate Branch ->
#             FollowSignal(Motion, Dir) -> the old counting. Each hook is skipped when it is already in
#   'verify'  read only: compile status, node errors in the touched graphs, hook links, defaults
#   'save'    compile + save BP_HomeManager (nothing else)
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_follow.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
#   all: {'P': {'steps': ['check', 'vars', 'funcs', 'defaults', 'hooks', 'verify', 'save']}}
# Log 'CLAUDE| FLB', result Saved/ClaudeSurvey/follow/build_follow.json
import unreal, json, os, traceback

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/wake_graph_helpers.py', encoding='utf-8').read(), globals())
OUTD = ROOT + 'Saved/ClaudeSurvey/follow/'
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'log': []}

# the segment table of the design, exercise numbers 0 .. 6 (A = left -1 / squat down / jump squat, B = right +1 / squat up)
TABLE = {'FollowA0': [0.2, 0.1, 2.0, 0.0, 0.1, 0.0, 0.0], 'FollowA1': [1.267, 2.2, 4.0, 1.2, 0.967, 2.0, 1.2],
         'FollowB0': [1.433, 0.1, 0.0, 1.333, 1.067, 2.0, 1.333], 'FollowB1': [2.333, 2.2, 2.0, 2.5, 1.867, 4.0, 2.5],
         'FollowRate': [1.4, 1.4, 1.6, 1.2, 1.2, 1.6, 1.2]}
IDLE_DEMO = 6.0
VARS = [('FollowMode', 'int', False), ('FollowIdle', 'float', False), ('FollowSegEnd', 'float', False), ('FollowSegDown', 'bool', False),
        ('FollowPendUp', 'bool', False), ('FollowQueued', 'bool', False), ('FollowQueueDir', 'int', False), ('FollowIdleDemo', 'float', False)] + \
       [(n, 'float', True) for n in TABLE]
FUNCS = {'FollowDemo': [], 'FollowPlay': [('T0', 'float'), ('T1', 'float'), ('Down', 'bool')], 'FollowRep': [('Dir', 'int')],
         'FollowSignal': [('Motion', 'string'), ('Dir', 'int')], 'FollowTick': [('Dt', 'float')]}
# hook nodes read on 12/14 (graph, node name, title without spaces / underscores, lower case)
HOOKS = {'start': ('EventGraph', ['K2Node_CallFunction_346', 'K2Node_CallFunction_347', 'K2Node_CallFunction_349'],
                   ['setactorrotation', 'playanimation', 'startcamerafade']),
         'next': ('NextExercise', ['K2Node_VariableSet_39', 'K2Node_CallFunction_11', 'K2Node_VariableSet_40'],
                  ['settrainswitching', 'playanimation', 'settrainline']),
         'tick': ('TrainTick', ['K2Node_ExecutionSequence_5'], ['sequence']),
         'calib': ('TrainTick', ['K2Node_CallFunction_0', 'K2Node_VariableSet_47'], ['vocue', 'settrainversion']),
         'motion': ('HandleMotion', ['K2Node_IfThenElse_25', 'K2Node_IfThenElse_26'], ['branch', 'branch'])}
ANIM_T = {'play': ('PlayAnimation', 'Components|Animation|PlayAnimation'), 'setpos': ('SetPosition', 'Components|Animation|SetPosition'),
          'rate': ('SetPlayRate', 'Components|Animation|SetPlayRate'), 'getpos': ('GetPosition', 'Components|Animation|GetPosition'),
          'stop': ('Stop', 'Components|Animation|Stop'), 'len': ('GetPlayLength', 'GetPlayLength'),
          'valid': ('IsValidIndex', 'Utilities|Array|IsValidIndex'), 'streq': ('EqualExactly(String)', 'Utilities|String|EqualExactly(String)')}


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| FLB ' + s)


def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '').replace('_', '').lower()


def by_name(g):
    return {n.get_name(): n for n in BT.find_nodes(g, '')}


def nexts(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]


def bp_():
    return unreal.load_asset(MGR_PATH)


def graph(bp, name):
    g = BT.get_graph(bp, name)
    if g is None:
        raise RuntimeError('no graph ' + name)
    return g


def tid(g, key):
    f, must = ANIM_T[key]
    return find_tid(g, f, must)


def exec_next(n):
    # nodes on the 'then' exec line of n
    try:
        return [m.get_name() for m in nexts(pin(n, 'then', True))]
    except RuntimeError:
        return [m.get_name() for m in nexts(exec_pin(n, True))]


def hook_state(bp):
    # per hook: 'old' (12/14 shape, not done), 'done' (already hooked), or an error text
    st = {}
    for key, (gname, names, titles) in HOOKS.items():
        g = graph(bp, gname); nb = by_name(g)
        if key in ('start', 'next'):
            a, old, b = (nb.get(n) for n in names)
            if a is None or b is None:
                st[key] = 'missing ends %s' % names; continue
            if old is not None and title(old) == titles[1] and exec_next(a) == [names[1]] and exec_next(old) == [names[2]]:
                st[key] = 'old'
            elif old is None and len(exec_next(a)) == 1 and 'followdemo' in title(nb[exec_next(a)[0]]) and \
                    exec_next(nb[exec_next(a)[0]]) == [names[2]]:
                st[key] = 'done'
            else:
                st[key] = 'unexpected: %s -> %s' % (title(a), [title(nb[m]) for m in exec_next(a)])
        elif key == 'tick':
            s = nb.get(names[0])
            if s is None or title(s) != 'sequence':
                st[key] = 'missing sequence'; continue
            outs = [str(p.get_pin_name()) for p in pins(s, OUT)]
            tails = {o: [title(m) for m in nexts(pin(s, o, True))] for o in outs}
            st[key] = 'done' if any('followtick' in t for v in tails.values() for t in v) else ('old' if len(outs) == 4 else 'unexpected %s' % tails)
        elif key == 'calib':
            vc, sv = nb.get(names[0]), nb.get(names[1])
            if vc is None or sv is None or title(vc) != titles[0] or title(sv) != titles[1]:
                st[key] = 'missing %s' % [title(x) if x else None for x in (vc, sv)]; continue
            nx = exec_next(vc)
            st[key] = 'old' if nx == [names[1]] else ('done' if len(nx) == 1 and title(nb[nx[0]]) == 'branch' else 'unexpected %s' % nx)
        elif key == 'motion':
            b25, b26 = nb.get(names[0]), nb.get(names[1])
            if b25 is None or b26 is None:
                st[key] = 'missing branches'; continue
            nx = [m.get_name() for m in nexts(pin(b25, 'then', True))]
            if nx == [names[1]]:
                st[key] = 'old'
            elif len(nx) == 1 and 'followsignal' in title(nb[nx[0]]) and exec_next(nb[nx[0]]) == [names[1]]:
                st[key] = 'done'
            else:
                st[key] = 'unexpected %s' % [title(nb[m]) for m in nx]
    return st


# ---------------- steps ----------------
def step_check():
    bp = bp_()
    have = var_names(bp)
    RES['vars_exist'] = [n for n, _, _ in VARS if n in have]
    RES['funcs_exist'] = [n for n in FUNCS if BT.get_graph(bp, n) is not None]
    RES['hooks'] = hook_state(bp)
    g = graph(bp, 'EventGraph')
    RES['types'] = {}
    for k in ANIM_T:
        try:
            RES['types'][k] = tid(g, k)
        except RuntimeError as ex:
            RES['types'][k] = 'MISSING ' + str(ex)[:120]
    for k in ('vars_exist', 'funcs_exist', 'hooks', 'types'):
        L('check', k, json.dumps(RES[k], ensure_ascii=False))
    RES['check_ok'] = all(v in ('old', 'done') for v in RES['hooks'].values()) and not any(str(v).startswith('MISSING') for v in RES['types'].values())
    L('check ok', RES['check_ok'])


def step_vars():
    bp = bp_()
    for n, kind, arr in VARS:
        ensure_var(bp, n, kind, array=arr)
    for fn, params in FUNCS.items():
        g = fgraph(bp, fn, False)
        for pn, pk in params:
            fparam(g, pn, pk)
    BT.compile_blueprint(bp)
    L('vars', [n for n, _, _ in VARS if n in var_names(bp)], 'funcs', [f for f in FUNCS if BT.get_graph(bp, f) is not None],
      'status', bp.get_editor_property('status'))


def mesh(b):
    x, y = b._pxy()
    return bunny_mesh(b.g, x, y)


def pure(b, key, target=None, **args):
    n = b.mk(tid(b.g, key))
    if has_exec(n):
        raise RuntimeError('%s is not pure here' % key)
    if target is not None:
        link(target, None, n, 'self')
    for k, v in args.items():
        b.arg(n, k, v)
    return opin(n, 'ReturnValue')


def cur(b, var):
    return b.aget(var, b.v('CurEx'))


def valid_ex(b):
    return pure(b, 'valid', TargetArray=b.v('FollowA0'), IndexToTest=b.v('CurEx'))


def streq(b, spin, s):
    n = b.mk(tid(b.g, 'streq'))
    link(spin, None, n, 'A'); setv(n, 'B', s)
    return opin(n, 'ReturnValue')


def fcall(b, name, **args):
    return b.call(selfcall_tid(b.g, name), **args)


def body_demo(bp):
    g = fgraph(bp, 'FollowDemo', True); e = entry(g)
    b = GB(g, 0, 0).at(e)
    b.call(tid(g, 'play'), target=mesh(b), NewAnimToPlay=cur(b, 'ExAnims'), bLooping=False)
    b.call(tid(g, 'setpos'), target=mesh(b), InPos=0.0, bFireNotifies=False)
    b.call(tid(g, 'rate'), target=mesh(b), Rate=1.0)
    for v, val in (('FollowMode', 0), ('FollowQueued', False), ('FollowPendUp', False), ('FollowIdle', 0.0)):
        b.setvar(v, val)


def body_play(bp):
    g = fgraph(bp, 'FollowPlay', True); e = entry(g)
    t0, t1, dn = pin(e, 'T0', True), pin(e, 'T1', True), pin(e, 'Down', True)
    b = GB(g, 0, 0).at(e)
    b.call(tid(g, 'play'), target=mesh(b), NewAnimToPlay=cur(b, 'ExAnims'), bLooping=False)
    b.call(tid(g, 'setpos'), target=mesh(b), InPos=t0, bFireNotifies=False)
    b.call(tid(g, 'rate'), target=mesh(b), Rate=cur(b, 'FollowRate'))
    b.setvar('FollowSegEnd', t1)
    b.setvar('FollowSegDown', dn)
    for v, val in (('FollowMode', 2), ('FollowIdle', 0.0), ('FollowPendUp', False)):
        b.setvar(v, val)


def body_rep(bp):
    g = fgraph(bp, 'FollowRep', True); e = entry(g)
    d = pin(e, 'Dir', True)
    b = GB(g, 0, 0).at(e)
    br = b.branch(b.eq(b.v('FollowMode'), 2))
    # playing a segment: keep one, drop the rest
    b.branch(b.not_(b.v('FollowQueued')))
    b.setvar('FollowQueued', True)
    b.setvar('FollowQueueDir', d)
    # not playing: the segment of this side (Dir < 0 = A)
    c = GB(g, 0, 900).at(br, 'else')
    c.branch(valid_ex(c))
    left = c.lt(d, 0)
    fcall(c, 'FollowPlay', T0=c.selectf(cur(c, 'FollowA0'), cur(c, 'FollowB0'), left),
          T1=c.selectf(cur(c, 'FollowA1'), cur(c, 'FollowB1'), left), Down=False)


def body_signal(bp):
    g = fgraph(bp, 'FollowSignal', True); e = entry(g)
    mo, d = pin(e, 'Motion', True), pin(e, 'Dir', True)
    b = GB(g, 0, 0).at(e)
    b.branch(valid_ex(b))
    bk = b.branch(b.eq(b.v('CurKind'), 0))
    # ---- squat / wide squat (kind 0)
    bd = b.branch(streq(b, mo, 'squatdown'))
    b.branch(b.or_(b.eq(b.v('FollowMode'), 0), b.eq(b.v('FollowMode'), 1)))
    fcall(b, 'FollowPlay', T0=cur(b, 'FollowA0'), T1=cur(b, 'FollowA1'), Down=True)
    u = GB(g, 600, 900).at(bd, 'else')
    u.branch(streq(u, mo, 'squatup'))
    b3 = u.branch(u.eq(u.v('FollowMode'), 3))
    fcall(u, 'FollowPlay', T0=cur(u, 'FollowB0'), T1=cur(u, 'FollowB1'), Down=False)          # at the bottom -> up
    m2 = GB(g, 1500, 1700).at(b3, 'else')
    b2 = m2.branch(m2.eq(m2.v('FollowMode'), 2))
    m2.branch(m2.v('FollowSegDown'))
    m2.setvar('FollowPendUp', True)                                                          # going down -> up when there
    st = GB(g, 1800, 2500).at(b2, 'else')                                                     # standing: the down was missed
    fcall(st, 'FollowPlay', T0=cur(st, 'FollowA0'), T1=cur(st, 'FollowA1'), Down=True)
    st.setvar('FollowPendUp', True)
    # ---- one rep per signal (kinds 1, 3, 4, 5, 6)
    r = GB(g, 300, 3300).at(bk, 'else')
    ck = r.v('CurKind')
    rules = [('jumpsquat', 1), ('stretch', 3), ('lunge', 4), ('sidelunge', 5), ('crosscrunch', 6)]
    conds = [r.and_(streq(r, mo, s), r.eq(ck, k)) for s, k in rules]
    r.branch(r.or_(*conds))
    fcall(r, 'FollowRep', Dir=d)


def body_tick(bp):
    g = fgraph(bp, 'FollowTick', True); e = entry(g)
    dt = pin(e, 'Dt', True)
    b = GB(g, 0, 0).at(e)
    b.branch(b.and_(b.not_(b.v('TrainPaused')), b.not_(b.v('TrainDone'))))
    s = b.seq(3)
    # then_0: a segment reached its end -> hold that pose
    b.branch(b.eq(b.v('FollowMode'), 2))
    b.call(tid(g, 'rate'), target=mesh(b), Rate=cur(b, 'FollowRate'))
    b.branch(b.ge(pure(b, 'getpos', target=mesh(b)), b.sub(b.v('FollowSegEnd'), 0.01)))
    b.call(tid(g, 'setpos'), target=mesh(b), InPos=b.v('FollowSegEnd'), bFireNotifies=False)
    b.call(tid(g, 'stop'), target=mesh(b))
    b.setvar('FollowIdle', 0.0)
    bd = b.branch(b.v('FollowSegDown'))
    b.setvar('FollowMode', 3)                                                    # squat: hold the bottom
    b.branch(b.v('FollowPendUp'))
    b.setvar('FollowPendUp', False)
    fcall(b, 'FollowPlay', T0=cur(b, 'FollowB0'), T1=cur(b, 'FollowB1'), Down=False)
    c = GB(g, 2400, 1000).at(bd, 'else')
    c.setvar('FollowMode', 1)                                                    # rep done: stand and wait
    c.branch(c.v('FollowQueued'))
    c.setvar('FollowQueued', False)
    fcall(c, 'FollowRep', Dir=c.v('FollowQueueDir'))
    # then_1: the demo reached the end of the anim -> standing pose (0 s), wait
    d = GB(g, 300, 2000).at(s, 'then_1')
    d.branch(d.eq(d.v('FollowMode'), 0))
    d.branch(d.ge(pure(d, 'getpos', target=mesh(d)), d.sub(pure(d, 'len', target=cur(d, 'ExAnims')), 0.02)))
    d.call(tid(g, 'setpos'), target=mesh(d), InPos=0.0, bFireNotifies=False)
    d.call(tid(g, 'stop'), target=mesh(d))
    d.setvar('FollowMode', 1)
    d.setvar('FollowIdle', 0.0)
    # then_2: standing or holding the squat without a signal for FollowIdleDemo s (not in the switch) -> the demo again
    f = GB(g, 300, 3000).at(s, 'then_2')
    fm = f.v('FollowMode')
    f.branch(f.and_(f.or_(f.eq(fm, 1), f.eq(fm, 3)), f.not_(f.v('TrainSwitching'))))
    f.setvar('FollowIdle', f.add(f.v('FollowIdle'), dt))
    f.branch(f.ge(f.v('FollowIdle'), f.v('FollowIdleDemo')))
    fcall(f, 'FollowDemo')


def step_funcs():
    bp = bp_()
    for fn in (body_demo, body_play, body_rep, body_signal, body_tick):
        fn(bp)
        L('built', fn.__name__)
    BT.compile_blueprint(bp)
    L('funcs compiled, status', bp.get_editor_property('status'))


def step_defaults():
    bp = bp_()
    cdo = unreal.get_default_object(bp.generated_class())
    for n, vals in TABLE.items():
        cdo.set_editor_property(n, [float(v) for v in vals])
    cdo.set_editor_property('FollowIdleDemo', IDLE_DEMO)
    BT.compile_blueprint(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    L('defaults', {n: [round(x, 3) for x in cdo.get_editor_property(n)] for n in TABLE}, 'idle', cdo.get_editor_property('FollowIdleDemo'))


def owned_pure_feeders(n):
    out, stack = [], [n]
    while stack:
        m = stack.pop()
        for p in pins(m, IN):
            if is_exec(p):
                continue
            for q in p.list_connected_pins():
                s = q.get_owning_node()
                if not has_exec(s) and s not in out:
                    out.append(s); stack.append(s)
    return out


def drop_if_unlinked(nodes):
    k = 0
    for _ in range(6):
        changed = False
        for n in list(nodes):
            if all(not p.list_connected_pins() for p in pins(n, OUT)):
                BT.delete_node(n); nodes.remove(n); k += 1; changed = True
        if not changed:
            break
    return k


def hook_demo(bp, key):
    gname, names, _ = HOOKS[key]
    g = graph(bp, gname); nb = by_name(g)
    a, old, b = (nb[n] for n in names)
    x, y = node_xy(old)
    feeders = owned_pure_feeders(old)
    BT.delete_node(old)
    gone = drop_if_unlinked(feeders)
    fd = node(g, selfcall_tid(g, 'FollowDemo'), x, y)
    if not pin(a, 'then', True).try_create_connection(exec_pin(fd)):
        raise RuntimeError(key + ': link to FollowDemo failed')
    if not pin(fd, 'then', True).try_create_connection(exec_pin(b)):
        raise RuntimeError(key + ': link from FollowDemo failed')
    L('hook', key, 'Play Animation ->', fd.get_name(), 'feeders removed', gone, 'kept', len(feeders))


def hook_tick(bp):
    g = graph(bp, 'TrainTick'); nb = by_name(g)
    s = nb[HOOKS['tick'][1][0]]
    BT.add_node_pin(s)
    outs = [p for p in pins(s, OUT)]
    newp = outs[-1]
    x, y = node_xy(s)
    ft = node(g, selfcall_tid(g, 'FollowTick'), x + 400, y + 900)
    if not newp.try_create_connection(exec_pin(ft)):
        raise RuntimeError('tick: sequence link failed')
    link(pin(entry(g), 'Dt', True), None, ft, 'Dt')
    L('hook tick', str(newp.get_pin_name()), '->', ft.get_name())


def hook_calib(bp):
    g = graph(bp, 'TrainTick'); nb = by_name(g)
    vc, sv = (nb[n] for n in HOOKS['calib'][1])
    out = pin(vc, 'then', True)
    out.break_single_pin_link(exec_pin(sv))
    x, y = node_xy(sv)
    b = GB(g, x - 200, y + 300).at(vc, 'then')
    br = b.branch(b.ne(b.v('FollowMode'), 2))
    fd = fcall(b, 'FollowDemo')
    if not pin(fd, 'then', True).try_create_connection(exec_pin(sv)):
        raise RuntimeError('calib: FollowDemo -> SetTrainVersion failed')
    if not pin(br, 'else', True).try_create_connection(exec_pin(sv)):
        raise RuntimeError('calib: else -> SetTrainVersion failed')
    L('hook calib', br.get_name(), fd.get_name())


def hook_motion(bp):
    g = graph(bp, 'HandleMotion'); nb = by_name(g)
    b25, b26 = (nb[n] for n in HOOKS['motion'][1])
    tp = pin(b25, 'then', True)
    tp.break_single_pin_link(exec_pin(b26))
    x, y = node_xy(b26)
    fs = node(g, selfcall_tid(g, 'FollowSignal'), x - 60, y - 320)
    if not tp.try_create_connection(exec_pin(fs)):
        raise RuntimeError('motion: gate -> FollowSignal failed')
    if not pin(fs, 'then', True).try_create_connection(exec_pin(b26)):
        raise RuntimeError('motion: FollowSignal -> counting failed')
    e = entry(g)
    link(pin(e, 'Motion', True), None, fs, 'Motion')
    link(pin(e, 'Dir', True), None, fs, 'Dir')
    L('hook motion', fs.get_name())


def step_hooks():
    bp = bp_()
    st = hook_state(bp)
    L('hooks before', json.dumps(st))
    bad = {k: v for k, v in st.items() if v not in ('old', 'done')}
    if bad:
        raise RuntimeError('hooks not in the expected shape: %s' % bad)
    if st['start'] == 'old':
        hook_demo(bp, 'start')
    if st['next'] == 'old':
        hook_demo(bp, 'next')
    if st['tick'] == 'old':
        hook_tick(bp)
    if st['calib'] == 'old':
        hook_calib(bp)
    if st['motion'] == 'old':
        hook_motion(bp)
    BT.compile_blueprint(bp)
    L('hooks after', json.dumps(hook_state(bp)), 'status', bp.get_editor_property('status'))


def step_verify():
    bp = bp_()
    BT.compile_blueprint(bp)
    v = {'status': str(bp.get_editor_property('status')), 'hooks': hook_state(bp),
         'errors': graph_errors(bp, ['EventGraph', 'HandleMotion', 'NextExercise', 'TrainTick'] + list(FUNCS))}
    cdo = unreal.get_default_object(bp.generated_class())
    v['table_ok'] = all([round(x, 3) for x in cdo.get_editor_property(n)] == vals for n, vals in TABLE.items()) and \
        abs(cdo.get_editor_property('FollowIdleDemo') - IDLE_DEMO) < 1e-6
    v['nodes'] = {f: len(BT.find_nodes(graph(bp, f), '')) for f in FUNCS}
    RES['verify'] = v
    RES['verify_ok'] = ('UP_TO_DATE' in v['status'].upper() or 'UPTODATE' in v['status'].upper().replace('_', '')) and \
        all(s == 'done' for s in v['hooks'].values()) and not v['errors'] and v['table_ok']
    L('verify', json.dumps(v, ensure_ascii=False, default=str)[:1500])
    L('verify ok', RES['verify_ok'])


def step_save():
    bp = bp_()
    BT.compile_blueprint(bp)
    L('save', MGR_PATH, EAL.save_asset(MGR_PATH, only_if_is_dirty=False), 'status', bp.get_editor_property('status'))


STEP = {'check': step_check, 'vars': step_vars, 'funcs': step_funcs, 'defaults': step_defaults, 'hooks': step_hooks,
        'verify': step_verify, 'save': step_save}
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for stp in P['steps']:
        L('step', stp)
        STEP[stp]()
    RES['ok'] = True
except Exception:
    RES['ok'] = False
    RES['error'] = traceback.format_exc()
    L('ERR', traceback.format_exc().replace('\n', ' / '))
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'build_follow.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
L('done', P['steps'], 'ok', RES['ok'])
