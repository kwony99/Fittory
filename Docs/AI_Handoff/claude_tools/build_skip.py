# build_skip.py - Ctrl+Space skip for the exhibition (2026-12-14, HANDOFF 62, spec specs/2026-12-14-skip-key-design.md)
# Steps (P = {'steps': [...]}), each can run again (finds what it made before):
#   'check'  read only: every guard target node (name + title) is where the spec says, the node types this file uses exist,
#            K2Node_InputKey has the 'control' property -> Saved/ClaudeSurvey/skip/build_skip.json. Nothing changes if it fails
#   'player' BP_Player: variables SkipLock / TutEndDone (bool); events CancelChallenge (card / timer / 3-2-1 off, challenge flags off),
#            SkipRun (main: warming -> SkipWarm, running -> CancelChallenge -> SkipPoll / tutorial running -> practice flags off,
#            SavedRunSpeed 0, panels hidden -> TutorialEnd), SkipWarm (AddWarmup every 0.12 s until IsWarmingUp is false -> SkipPoll),
#            SkipPoll (every 0.15 s: running, not jumping, not stumbling -> CancelChallenge -> GM.DebugJumpToBoss -> SkipLock false);
#            6 guards Branch(SkipLock) + TutorialEnd entry Branch(TutEndDone) -> TutEndDone true
#   'arena'  BP_BossArena: event SkipFight (wind / laser / warning / part / item / card / line off, camera BossCamBack, bunny to the
#            middle lane + Boss_FightIdle, DroneHP 0 + HP bar -> DroneDefeated); 34 guards Branch(DroneDown)
#   'wake'   WBP_BunnyWake: event SkipScene = Branch(Phase < 7) -> Phase 6 -> GoTogether
#   'gm'     BP_GameManager: variable SkipQueued; events SkipKey (title / opening / wake / start screens / boss / main / tutorial),
#            BossSkipWait (every 0.2 s until BossActive -> SkipFight); key Ctrl+Space -> SkipKey; the plain SpaceBar keys
#            -> Branch(Ctrl not held)
#   'home'   BP_HomeManager: key Ctrl+Space -> event SkipKey -> Branch(TrainOn) -> FinishExit
#   'verify' read only: keys, events, guard counts, compile status
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_skip.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| SKB'
import unreal, json, os, traceback

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/wake_graph_helpers.py', encoding='utf-8').read(), globals())
OUTD = ROOT + 'Saved/ClaudeSurvey/skip/'
PL_PATH = '/Game/_Jelly/Blueprints/BP_Player'
BA_PATH = '/Game/_Jelly/Blueprints/BP_BossArena'
GM_PATH = '/Game/_Jelly/Blueprints/BP_GameManager'
HM_PATH = '/Game/_Jelly/Home/Blueprints/BP_HomeManager'
WB_PATH = '/Game/_Jelly/Wake/WBP_BunnyWake'
BA_CLS = BA_PATH + '.BP_BossArena_C'
FIGHT_IDLE = '/Game/_SourceArt/bunny_v3/Anims/Boss_FightIdle_V3.Boss_FightIdle_V3'
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'log': []}

# (event it lives in, node name, title prefix) - the first node after a Delay / move; read 12/14 (skip_probe3.txt)
ARENA_GUARDS = [
    ('NextAttack', 'K2Node_IfThenElse_16', 'Branch'), ('FireLaser', 'K2Node_IfThenElse_23', 'Branch'),
    ('LaserBlink', 'K2Node_IfThenElse_24', 'Branch'), ('LaserFire', 'K2Node_CallFunction_185', 'SetVisibility'),
    ('LaserEnd', 'K2Node_IfThenElse_28', 'Branch'), ('StartWind', 'K2Node_VariableSet_34', 'SetWindOn'),
    ('WindSuccess', 'K2Node_CallFunction_140', 'Talk'), ('WindFail', 'K2Node_VariableSet_44', 'SetInputOn'),
    ('PlayLaserHit', 'K2Node_IfThenElse_31', 'Branch'),
    ('StartBoxBurst', 'K2Node_CallFunction_1027', 'AimLaserBeams'), ('StartBoxBurst', 'K2Node_VariableSet_73', 'SetRotorBoost'),
    ('PartLanded', 'K2Node_CallFunction_325', 'Say'),
    ('StartPickup', 'K2Node_CallFunction_330', 'AttachComponentToComponent'), ('StartPickup', 'K2Node_VariableSet_85', 'SetPicking'),
    ('DoThrow', 'K2Node_CallFunction_347', 'DetachFromComponent'), ('DoThrow', 'K2Node_VariableSet_101', 'SetThrowing'),
    ('DoPunch', 'K2Node_CallFunction_254', 'PunchHit'), ('DoPunch', 'K2Node_VariableSet_148', 'SetPunching'),
    ('PartHit', 'K2Node_CallFunction_365', 'MoveComponentTo'), ('PartHit', 'K2Node_CallFunction_367', 'Say'),
    ('PartHit', 'K2Node_VariableSet_109', 'SetStunMode'),
    ('StunEnd', 'K2Node_CallFunction_328', 'Snd_BgmPhase2'), ('StunEnd', 'K2Node_CallFunction_378', 'Say'),
    ('ThrowFail', 'K2Node_VariableSet_118', 'SetRotorBoost'),
    ('ShadowIntro', 'K2Node_CallFunction_284', 'VentCamCut'), ('ShadowIntro', 'K2Node_CallFunction_287', 'Say'),
    ('ShadowIntro', 'K2Node_CallFunction_289', 'ShadowSay'), ('ShadowIntro', 'K2Node_CallFunction_294', 'BossCamBack'),
    ('ShadowIntro', 'K2Node_CallFunction_410', 'ShadowSay'), ('ShadowIntro', 'K2Node_VariableSet_126', 'SetEyesTarget'),
    ('StartVentThrow', 'K2Node_VariableSet_129', 'SetGrillOpenTarget'), ('StartVentThrow', 'K2Node_VariableSet_130', 'SetPartFrom'),
    ('StartVentThrow', 'K2Node_CallFunction_429', 'ShadowSay'),
    ('DroneDefeated', 'K2Node_CallFunction_13', 'Snd_DroneOff')]
PLAYER_GUARDS = [
    ('EventActorBeginOverlap', 'K2Node_CallFunction_56', 'ShowLine'), ('EndPractice', 'K2Node_CallFunction_53', 'SetGauge'),
    ('SquatUp', 'K2Node_CallFunction_66', 'StartLeap'), ('StartLeap', 'K2Node_CallFunction_64', 'LeapTo'),
    ('EndObliquePractice', 'K2Node_CallFunction_124', 'HideGauge'), ('EndObliquePractice', 'K2Node_CallFunction_127', 'StartRunning')]
TUT_END_FIRST = ('TutorialEnd', 'K2Node_CallFunction_298', 'HideActionCard')


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| SKB ' + s)


def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '')


def nexts(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]


def cond_var(br):
    if not isinstance(br, unreal.K2Node_IfThenElse):
        return ''
    c = nexts(pin(br, 'Condition'))
    return title(c[0]).replace('Get', '', 1) if c and title(c[0]).startswith('Get') else ''


def lowest_y(g):
    ys = [node_xy(n)[1] for n in BT.find_nodes(g, '')]
    return max(ys) if ys else 0


def call_tid(g, name):
    want = name.replace('_', '').replace(' ', '').lower()
    for f in (name, name.replace('_', '')):
        ids = [str(t) for t in BT.find_node_types(g, f, [])]
        cand = sorted([t for t in ids if t.startswith('CallFunction|') and t.split('|')[-1].replace('_', '').replace(' ', '').lower() == want], key=len)
        if cand:
            return cand[0]
    raise RuntimeError('no call node for ' + name)


def gtid(g, filt, must):
    # node type by name: the exact id if it is listed, else the shortest one containing must
    ids = [str(t) for t in BT.find_node_types(g, filt, [])]
    if must in ids:
        return must
    cand = sorted([t for t in ids if must in t], key=len)
    if not cand:
        raise RuntimeError('no node type %s (%s); got %s' % (filt, must, ids[:12]))
    return cand[0]


# node types the arena step uses (filter, wanted id) - resolved in 'check' first
ARENA_TYPES = [('Deactivate', 'Components|Activation|Deactivate'), ('SetVisibility', 'Rendering|SetVisibility'),
               ('SetVisibility', 'Widget|SetVisibility'), ('SetPlayRate', 'Components|Animation|SetPlayRate'),
               ('DetachFromComponent', 'Transformation|DetachFromComponent'), ('PlayAnimation', 'Components|Animation|PlayAnimation'),
               ('WindFx', 'Class|BPDrone|WindFx'), ('SetHP', 'Class|WBPBossHP|SetHP'), ('StepLane', 'Class|BPBunny|StepLane'),
               ('GetCurrentLane', 'Class|BPBunny|GetCurrentLane'), ('GetSkeletalMesh', 'Class|BPBunny|GetSkeletalMesh'),
               ('GetSubtitleWidget', 'Class|BPPlayer|GetSubtitleWidget'), ('HideLine', 'Class|WBPSubtitle|HideLine')]


def cond_has(br, word, depth=4):
    # does the Branch's condition (its data inputs, a few nodes back) use a node titled word?
    todo, seen = [(br, 0)], set()
    while todo:
        n, d = todo.pop()
        for p in pins(n, IN):
            if is_exec(p):
                continue
            for q in p.list_connected_pins():
                m = q.get_owning_node()
                if m.get_name() in seen:
                    continue
                seen.add(m.get_name())
                if word in title(m):
                    return True
                if d < depth:
                    todo.append((m, d + 1))
    return False


def by_name(g):
    return {n.get_name(): n for n in BT.find_nodes(g, '')}


def keys_of(g):
    out = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_InputKey):
            out.setdefault(str(n.get_editor_property('input_key').get_editor_property('key_name')), []).append(n)
    return out


def ctrl_of(k):
    try:
        return bool(k.get_editor_property('control'))
    except Exception:
        return None


def check_targets(g, specs):
    nb = by_name(g)
    bad = []
    for ev, nm, tt in specs:
        n = nb.get(nm)
        if n is None:
            bad.append('%s/%s missing' % (ev, nm)); continue
        if not title(n).startswith(tt):
            bad.append('%s/%s is %s not %s' % (ev, nm, title(n), tt)); continue
        if not exec_pin(n).list_connected_pins():
            bad.append('%s/%s has no incoming exec' % (ev, nm))
    return bad


def guarded(n, flag):
    srcs = list(exec_pin(n).list_connected_pins())
    return bool(srcs) and all(isinstance(s.get_owning_node(), unreal.K2Node_IfThenElse) and cond_var(s.get_owning_node()) == flag
                              and str(s.get_pin_name()) == 'else' for s in srcs)


def insert_guard(g, n, flag):
    # every exec line into n now goes into Branch(flag): True = stop here, False -> n (as before)
    if guarded(n, flag):
        return False
    inp = exec_pin(n)
    srcs = list(inp.list_connected_pins())
    x, y = node_xy(n)
    br = node(g, TID['branch'], x - 40, y - 230)
    link(vget(g, flag, x - 240, y - 150), None, br, 'Condition')
    for s in srcs:
        s.break_single_pin_link(inp)
        if not s.try_create_connection(pin(br, 'execute')):
            raise RuntimeError('guard relink failed at ' + title(n))
    if not pin(br, 'else', True).try_create_connection(inp):
        raise RuntimeError('guard else link failed at ' + title(n))
    return True


def ensure_events(bp, g, names):
    evs = events_of(g)
    added = [nm for nm in names if nm not in evs]
    for i, nm in enumerate(added):
        BT.add_event(bp, nm, IP(0, lowest_y(g) + 2500 + 600 * i))
    if added:
        BT.compile_blueprint(bp)
        L('events added', added)
    return events_of(g)


def gb(g, ev):
    clear_event_body(ev)
    x, y = node_xy(ev)
    return GB(g, x, y).at(ev, 'then')


def compile_save(bp, path, graphs=('EventGraph',)):
    BT.compile_blueprint(bp)
    errs = graph_errors(bp, list(graphs))
    L(path.split('/')[-1], 'compiled', str(bp.get_editor_property('status')), 'errors', errs[:8])
    if errs:
        raise RuntimeError('%s has node errors - not saved' % path)
    L(path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False))


def ctrl_key(g, x, y):
    k = node(g, tid_or(g, 'Input|KeyboardEvents|SpaceBar', 'SpaceBar', 'KeyboardEvents|SpaceBar'), x, y)
    k.set_editor_property('control', True)
    if not ctrl_of(k):
        raise RuntimeError('Ctrl did not stick on the new SpaceBar key')
    return k


def hook_ctrl_space(bp, g, skip_ev):
    # one Ctrl+Space key -> SkipKey (made once)
    ks = [k for k in keys_of(g).get('SpaceBar', []) if ctrl_of(k)]
    if ks:
        k = ks[0]
        for q in list(pin(k, 'Pressed', True).list_connected_pins()):
            m = q.get_owning_node()
            pin(k, 'Pressed', True).break_single_pin_link(q)
            if title(m) == 'SkipKey' and not isinstance(m, unreal.K2Node_CustomEvent):
                BT.delete_node(m)
    else:
        x, y = node_xy(skip_ev)
        k = ctrl_key(g, x - 700, y)
        L('Ctrl+Space key added')
    c = node(g, call_tid(g, 'SkipKey'), node_xy(k)[0] + 320, node_xy(k)[1])
    link(k, 'Pressed', c, 'execute')
    return k


# =================== check ===================
def step_check():
    pl = unreal.load_asset(PL_PATH); gp = BT.get_graph(pl, 'EventGraph')
    ba = unreal.load_asset(BA_PATH); ga = BT.get_graph(ba, 'EventGraph')
    gm = unreal.load_asset(GM_PATH); gg = BT.get_graph(gm, 'EventGraph')
    bad = check_targets(ga, ARENA_GUARDS) + check_targets(gp, PLAYER_GUARDS + [TUT_END_FIRST])
    # targets already guarded (a rerun) are fine: their incoming line is our Branch
    RES['bad_targets'] = bad
    L('guard targets bad', bad)
    sp = keys_of(gg).get('SpaceBar', [])
    RES['gm_space'] = [[k.get_name(), ctrl_of(k), [title(m) for m in nexts(pin(k, 'Pressed', True))]] for k in sp]
    L('GM SpaceBar keys', RES['gm_space'])
    for bpn, g_, words in ((PL_PATH, gp, ['Class|WBPSubtitle|StopCountdown', 'Class|WBPSubtitle|HideDemo', 'Class|BPGameManager|DebugJumptoBoss']),
                           (BA_PATH, ga, ['Class|BPDrone|WindFx', 'Class|WBPBossHP|SetHP', 'Class|BPBunny|StepLane', 'Components|Animation|PlayAnimation']),
                           (GM_PATH, gg, ['Game|Player|IsInputKeyDown', 'Class|WBPMainStageStart|Begin', 'Input|KeyboardEvents|SpaceBar'])):
        for w in words:
            ids = [str(t) for t in BT.find_node_types(g_, w.split('|')[-1], [])]
            ok = w in ids
            RES.setdefault('types', {})[w] = ok
            if not ok:
                bad.append('type %s missing (%s)' % (w, ids[:6]))
    for filt, want in ARENA_TYPES:
        try:
            got = gtid(ga, filt, want)
            RES['types'][want] = got
            if got != want:
                L('type', want, 'resolved as', got)
        except RuntimeError as ex:
            RES['types'][want] = False
            bad.append(str(ex)[:160])
    L('types', RES['types'])
    su = unreal.load_asset('/Game/_Jelly/UI/WBP_Subtitle')
    se = events_of(BT.get_graph(su, 'EventGraph'))
    for nm in ('StopCountdown', 'HideDemo'):
        RES['sub_' + nm] = [title(m) for m in owned_nodes(se[nm])][:14] if nm in se else 'missing'
        L('subtitle', nm, RES['sub_' + nm])
    try:
        k0 = sp[0] if sp else None
        RES['control_prop'] = ctrl_of(k0) is not None if k0 else None
    except Exception:
        RES['control_prop'] = False
    L('InputKey control property readable', RES['control_prop'])
    if not RES['control_prop']:
        bad.append('K2Node_InputKey control property not readable')
    vs = var_names(ba)
    RES['arena_vars'] = {v: v in vs for v in ('DroneDown', 'ExitOn', 'WindOn', 'WindFovOn', 'LaserOn', 'PartMode', 'ThrowReady', 'Throwing',
                                                'Picking', 'Squatting', 'Dodging', 'Returning', 'BlastTime', 'Punching', 'AttackOn', 'EyesTarget',
                                                'GrillOpenTarget', 'IntroCamOn', 'DroneHP', 'Bunny', 'Drone', 'PlayerRef', 'HPWidget', 'ItemWidget',
                                                'LaserWarn', 'PartMesh', 'WindDust', 'IntroStarted')}
    L('arena vars', RES['arena_vars'])
    for k in [k for k, v in RES['arena_vars'].items() if not v]:
        try:                                       # components are not in var_names: their getter is enough
            RES['arena_vars'][k] = var_tid(ga, 'Get', k)
        except RuntimeError as ex:
            bad.append('arena var %s (%s)' % (k, str(ex)[:120]))
    L('arena vars (components)', {k: v for k, v in RES['arena_vars'].items() if v is not True})
    RES['ok'] = not bad
    L('CHECK', 'OK' if not bad else 'BAD', bad)


# =================== player ===================
def step_player():
    pl = unreal.load_asset(PL_PATH)
    g = BT.get_graph(pl, 'EventGraph')
    bad = check_targets(g, PLAYER_GUARDS + [TUT_END_FIRST])
    if bad:
        raise RuntimeError('player guard targets moved: %s' % bad)
    ensure_var(pl, 'SkipLock', 'bool')
    ensure_var(pl, 'TutEndDone', 'bool')
    evs = ensure_events(pl, g, ['CancelChallenge', 'SkipRun', 'SkipWarm', 'SkipPoll'])
    BT.compile_blueprint(pl)
    hud = lambda b: b.v('SubtitleWidget')
    mgr = lambda b: b.v('ManagerRef')
    # CancelChallenge: the card, its timer bar and the 3-2-1 go; ChallengeTimeout then finds nothing to do
    b = gb(g, evs['CancelChallenge'])
    b.setvar('ChallengeActive', False)
    b.setvar('ChallengeSuccess', False)
    for fn in ('HideActionCard', 'StopTimeBar', 'StopCountdown'):
        b.call('Class|WBPSubtitle|' + fn, target=hud(b))
    # SkipRun
    b = gb(g, evs['SkipRun'])
    br0 = b.branch(b.v('SkipLock'))
    b.at(br0, 'else')
    br1 = b.branch(b.ext('IsMainStage', mgr(b), 'BPGameManager'))
    bm = b.fork(br1, 'then', 0)
    brw = bm.branch(bm.v('IsWarmingUp'))
    bw = bm.fork(brw, 'then', 0)
    bw.setvar('SkipLock', True)
    bw.call(call_tid(g, 'SkipWarm'))
    br_ = bm.fork(brw, 'else', 500)
    brr = br_.branch(br_.ext('RunStarted', mgr(br_), 'BPGameManager'))
    br_.at(brr, 'then')
    br_.setvar('SkipLock', True)
    br_.call(call_tid(g, 'CancelChallenge'))
    br_.call(call_tid(g, 'SkipPoll'))
    bt = b.fork(br1, 'else', 1100)
    brt = bt.branch(bt.ext('RunStarted', mgr(bt), 'BPGameManager'))
    bt.at(brt, 'then')
    bt.setvar('SkipLock', True)
    bt.call(call_tid(g, 'CancelChallenge'))
    for v in ('IsPracticing', 'IsWaiting', 'ObliquePracticing', 'IsWarmingUp'):
        bt.setvar(v, False)
    bt.setvar('SavedRunSpeed', 0.0)
    bt.call('Class|WBPSubtitle|HideDemo', target=hud(bt))
    bt.call('Class|WBPSubtitle|HideGauge', target=hud(bt))
    bt.call(call_tid(g, 'TutorialEnd'))
    # SkipWarm: one more turn every 0.12 s until the warm-up ends (the 5th AddWarmup starts the run), then SkipPoll
    b = gb(g, evs['SkipWarm'])
    br = b.branch(b.v('IsWarmingUp'))
    bw = b.fork(br, 'then', 0)
    bw.call(call_tid(g, 'AddWarmup'))
    bw.call(TID['delay'], Duration=0.12)
    bw.call(call_tid(g, 'SkipWarm'))
    b.at(br, 'else')
    b.call(call_tid(g, 'SkipPoll'))
    # SkipPoll: dead -> give up; running and on the ground -> card off -> X 47500; else again in 0.15 s
    b = gb(g, evs['SkipPoll'])
    brd = b.branch(b.v('IsDead'))
    bd = b.fork(brd, 'then', 0)
    bd.setvar('SkipLock', False)
    b.at(brd, 'else')
    ok = b.and_(b.ext('RunStarted', mgr(b), 'BPGameManager'), b.not_(b.v('IsJumping')), b.not_(b.v('IsStumbling')))
    br = b.branch(ok)
    bg = b.fork(br, 'then', 0)
    bg.call(call_tid(g, 'CancelChallenge'))
    bg.call(tid_or(g, 'Class|BPGameManager|DebugJumptoBoss', 'DebugJumptoBoss', 'BPGameManager'), target=mgr(bg))
    bg.setvar('SkipLock', False)
    b.at(br, 'else')
    b.call(TID['delay'], Duration=0.15)
    b.call(call_tid(g, 'SkipPoll'))
    # guards
    nb = by_name(g)
    n_new = sum(1 for _, nm, _ in PLAYER_GUARDS if insert_guard(g, nb[nm], 'SkipLock'))
    L('player guards added', n_new, 'of', len(PLAYER_GUARDS))
    # TutorialEnd entry: Branch(TutEndDone) True = stop / False -> TutEndDone true -> as before
    first = by_name(g)[TUT_END_FIRST[1]]
    if guarded(first, 'TutEndDone') or any(cond_var(s.get_owning_node()) == 'TutEndDone' for s in exec_pin(first).list_connected_pins()):
        L('TutorialEnd entry already guarded')
    else:
        srcs = list(exec_pin(first).list_connected_pins())
        x, y = node_xy(first)
        br = node(g, TID['branch'], x - 40, y - 260)
        link(vget(g, 'TutEndDone', x - 240, y - 160), None, br, 'Condition')
        sv = vset(g, 'TutEndDone', x + 160, y - 260)
        setv(sv, 'TutEndDone', 'true')
        for s in srcs:
            s.break_single_pin_link(exec_pin(first)); link(s, None, br, 'execute')
        link(br, 'else', sv, 'execute')
        link(sv, 'then', first, 'execute')
        L('TutorialEnd entry guarded')
    compile_save(pl, PL_PATH)


# =================== arena ===================
def step_arena():
    ba = unreal.load_asset(BA_PATH)
    g = BT.get_graph(ba, 'EventGraph')
    bad = check_targets(g, ARENA_GUARDS)
    if bad:
        raise RuntimeError('arena guard targets moved: %s' % bad)
    evs = ensure_events(ba, g, ['SkipFight'])
    b = gb(g, evs['SkipFight'])
    br = b.branch(b.or_(b.v('DroneDown'), b.v('ExitOn')))
    b.at(br, 'else')
    # wind off
    b.call(call_tid(g, 'Snd_WindOff'))
    b.call(gtid(g, 'WindFx', 'Class|BPDrone|WindFx'), target=b.v('Drone'), On=False)
    dust = b.v('WindDust')
    b.call(gtid(g, 'Deactivate', 'Components|Activation|Deactivate'), target=dust)
    for v, val in (('WindOn', False), ('WindFovOn', False), ('LaserOn', False)):
        b.setvar(v, val)
    # laser off
    warn = b.v('LaserWarn')
    n = b.call(gtid(g, 'SetVisibility', 'Rendering|SetVisibility'), target=warn)
    setv(n, 'bNewVisibility', 'false')
    b.call(call_tid(g, 'HideLaserBeams'))
    b.call(call_tid(g, 'Snd_ChargeOff'))
    # part / item off
    for v, val in (('PartMode', 0), ('ThrowReady', False), ('Throwing', False), ('Picking', False)):
        b.setvar(v, val)
    part = b.v('PartMesh')
    n = b.call(gtid(g, 'DetachFromComponent', 'Transformation|DetachFromComponent'), target=part)
    for k in ('LocationRule', 'RotationRule', 'ScaleRule'):
        setv(n, k, 'KeepWorld')
    part = b.v('PartMesh')
    n = b.call(gtid(g, 'SetVisibility', 'Rendering|SetVisibility'), target=part)
    setv(n, 'bNewVisibility', 'false'); setv(n, 'bPropagateToChildren', 'true')
    iv, okp, nop = valid_branch(g, b.cur[0], b.cur[1], b.v('ItemWidget'), b.x + 300, b.y)
    b.x += 600; b.at(iv, okp)
    b.vis(b.v('ItemWidget'), COL)
    # bunny state
    nx = b.setvar('Squatting', False)
    link(iv, nop, nx, 'execute')
    for v, val in (('Dodging', False), ('Returning', False), ('BlastTime', 0.0), ('Punching', False), ('AttackOn', False)):
        b.setvar(v, val)
    # HUD
    hud = b.ext('SubtitleWidget', b.v('PlayerRef'), 'BPPlayer')
    for fn in ('HideActionCard', 'StopTimeBar', 'HideLine'):
        b.call('Class|WBPSubtitle|' + fn, target=hud)
    # Shadow / camera
    for v, val in (('EyesTarget', 0.0), ('GrillOpenTarget', 0.0), ('IntroCamOn', False)):
        b.setvar(v, val)
    b.call(call_tid(g, 'BossCamBack'))
    # bunny back to the middle lane, standing
    lane = b.ext('CurrentLane', b.v('Bunny'), 'BPBunny')
    brl = b.branch(b.ne(lane, 0))
    bl = b.fork(brl, 'then', 0)
    bl.call('Class|BPBunny|StepLane', target=bl.v('Bunny'), Delta=bl.mul(bl.ext('CurrentLane', bl.v('Bunny'), 'BPBunny'), -1))
    after_lane = bl.cur
    mesh = b.ext('SkeletalMesh', b.v('Bunny'), 'BPBunny')
    x, y = b._exy()
    pa = node(g, gtid(g, 'PlayAnimation', 'Components|Animation|PlayAnimation'), x, y)
    link(brl, 'else', pa, 'execute')
    link(after_lane[0], after_lane[1], pa, 'execute')
    link(mesh, None, pa, 'self')
    set_obj_pin(pa, 'NewAnimToPlay', FIGHT_IDLE)
    setv(pa, 'bLooping', 'true')
    b.at(pa, 'then')
    mesh = b.ext('SkeletalMesh', b.v('Bunny'), 'BPBunny')
    b.call(gtid(g, 'SetPlayRate', 'Components|Animation|SetPlayRate'), target=mesh, Rate=1.0)
    # drone HP 0 (the bar runs down like a last hit) -> the usual ending
    b.setvar('DroneHP', 0.0)
    iv, okp, nop = valid_branch(g, b.cur[0], b.cur[1], b.v('HPWidget'), b.x + 300, b.y)
    b.x += 600; b.at(iv, okp)
    b.call(gtid(g, 'SetHP', 'Class|WBPBossHP|SetHP'), target=b.v('HPWidget'), Now=0.0)
    dd = b.call(call_tid(g, 'DroneDefeated'))
    link(iv, nop, dd, 'execute')
    # guards
    nb = by_name(g)
    n_new = sum(1 for _, nm, _ in ARENA_GUARDS if insert_guard(g, nb[nm], 'DroneDown'))
    L('arena guards added', n_new, 'of', len(ARENA_GUARDS))
    compile_save(ba, BA_PATH)


# =================== wake ===================
def step_wake():
    wb = unreal.load_asset(WB_PATH)
    g = BT.get_graph(wb, 'EventGraph')
    evs = ensure_events(wb, g, ['SkipScene'])
    b = gb(g, evs['SkipScene'])
    br = b.branch(b.lt(b.v('Phase'), 7))
    b.at(br, 'then')
    b.setvar('Phase', 6)
    b.call(call_tid(g, 'GoTogether'))
    compile_save(wb, WB_PATH)


# =================== gm ===================
def step_gm():
    gm = unreal.load_asset(GM_PATH)
    g = BT.get_graph(gm, 'EventGraph')
    ensure_var(gm, 'SkipQueued', 'bool')
    evs = ensure_events(gm, g, ['SkipKey', 'BossSkipWait'])
    BT.compile_blueprint(gm)
    # SkipKey
    b = gb(g, evs['SkipKey'])
    br = b.branch(b.v('TitleOn'))
    b.fork(br, 'then', 0).call(call_tid(g, 'TitleStart'))
    b.at(br, 'else')
    br = b.branch(b.v('OpeningOn'))
    b.fork(br, 'then', 0).call(call_tid(g, 'OpeningEnd'))
    b.at(br, 'else')
    br = b.branch(b.v('WakeOn'))
    bk = b.fork(br, 'then', 0)
    bk.call(tid_or(g, 'Class|WBPBunnyWake|SkipScene', 'SkipScene', 'WBPBunnyWake'), target=bk.v('WakeWidget'))
    b.at(br, 'else')
    br = b.branch(b.v('GameOverShown'))                      # game over / stage clear: nothing
    b.at(br, 'else')
    iv, okp, nop = valid_branch(g, b.cur[0], b.cur[1], b.v('TutClearWidget'), b.x + 300, b.y)   # tutorial clear: nothing
    b.x += 600; b.at(iv, nop)
    br = b.branch(b.v('BossActive'))
    bb = b.fork(br, 'then', 0)
    bb.call(tid_or(g, 'Class|BPBossArena|SkipFight', 'SkipFight', 'BPBossArena'), target=bb.v('BossArena'))
    b.at(br, 'else')
    br = b.branch(b.v('IsMainStage'))
    # main
    bm = b.fork(br, 'then', 0)
    brs = bm.branch(bm.v('WaitingStart'))
    bs = bm.fork(brs, 'then', 0)
    bs.call(tid_or(g, 'Class|WBPMainStageStart|Begin', 'Begin', 'WBPMainStageStart'), target=bs.v('MainStartWidget'))
    bm.at(brs, 'else')
    brq = bm.branch(bm.v('SkipQueued'))
    bm.at(brq, 'else')
    ga = bm.call(TID['actorof'])
    set_cls(ga, 'ActorClass', BA_CLS)
    arena = opin(ga, 'ReturnValue')
    iv2, okp2, nop2 = valid_branch(g, bm.cur[0], bm.cur[1], arena, bm.x + 300, bm.y)
    bm.x += 600; bm.at(iv2, okp2)
    bri = bm.branch(bm.ext('IntroStarted', arena, 'BPBossArena'))
    bq = bm.fork(bri, 'then', 0)
    bq.setvar('SkipQueued', True)
    bq.call(call_tid(g, 'BossSkipWait'))
    bm.at(bri, 'else')
    sr = bm.call(tid_or(g, 'Class|BPPlayer|SkipRun', 'SkipRun', 'BPPlayer'), target=bm.v('PlayerRef'))
    link(iv2, nop2, sr, 'execute')
    # tutorial
    bt = b.fork(br, 'else', 1500)
    brs = bt.branch(bt.v('WaitingStart'))
    bt.fork(brs, 'then', 0).call(call_tid(g, 'BeginTutorial'))
    bt.at(brs, 'else')
    bt.call(tid_or(g, 'Class|BPPlayer|SkipRun', 'SkipRun', 'BPPlayer'), target=bt.v('PlayerRef'))
    # BossSkipWait: every 0.2 s until the boss intro has finished
    b = gb(g, evs['BossSkipWait'])
    br = b.branch(b.v('BossActive'))
    bb = b.fork(br, 'then', 0)
    bb.setvar('SkipQueued', False)
    bb.call(tid_or(g, 'Class|BPBossArena|SkipFight', 'SkipFight', 'BPBossArena'), target=bb.v('BossArena'))
    b.at(br, 'else')
    b.call(TID['delay'], Duration=0.2)
    b.call(call_tid(g, 'BossSkipWait'))
    # keys
    hook_ctrl_space(gm, g, evs['SkipKey'])
    n_sp = 0
    for k in keys_of(g).get('SpaceBar', []):
        if ctrl_of(k):
            continue
        pr = pin(k, 'Pressed', True)
        nx = nexts(pr)
        if nx and isinstance(nx[0], unreal.K2Node_IfThenElse) and cond_has(nx[0], 'IsInputKeyDown'):
            continue
        x, y = node_xy(k)
        gbk = GB(g, x + 200, y + 260)
        pc = opin(gbk.mk('Game|GetPlayerController'), 'ReturnValue')
        downs = []
        for key in ('LeftControl', 'RightControl'):
            d = gbk.mk('Game|Player|IsInputKeyDown')
            if has_exec(d):
                raise RuntimeError('IsInputKeyDown is not pure here')
            link(pc, None, d, 'self')
            kp = apin(d, ['Key', 'InKey'])
            kp.set_pin_value(key)
            if key not in str(kp.get_pin_value()):
                raise RuntimeError('key pin %s did not take %s (%s)' % (kp.get_pin_name(), key, kp.get_pin_value()))
            downs.append(opin(d, 'ReturnValue'))
        cond = gbk.not_(gbk.or_(*downs))
        brk = node(g, TID['branch'], x + 200, y)
        link(cond, None, brk, 'Condition')
        for q in nx:
            pr.break_single_pin_link(exec_pin(q))
        link(pr, None, brk, 'execute')
        for q in nx:
            link(brk, 'then', q, 'execute')
        n_sp += 1
    L('plain SpaceBar keys guarded', n_sp)
    compile_save(gm, GM_PATH)


# =================== home ===================
def step_home():
    hm = unreal.load_asset(HM_PATH)
    g = BT.get_graph(hm, 'EventGraph')
    evs = ensure_events(hm, g, ['SkipKey'])
    b = gb(g, evs['SkipKey'])
    br = b.branch(b.v('TrainOn'))
    b.at(br, 'then')
    b.call(call_tid(g, 'FinishExit'))
    hook_ctrl_space(hm, g, evs['SkipKey'])
    compile_save(hm, HM_PATH)


# =================== verify ===================
def step_verify():
    out = {}
    for path, evn in ((GM_PATH, 'SkipKey'), (HM_PATH, 'SkipKey')):
        bp = unreal.load_asset(path); g = BT.get_graph(bp, 'EventGraph')
        ks = keys_of(g).get('SpaceBar', [])
        out[path.split('/')[-1] + '_ctrl_space'] = [[ctrl_of(k), [title(m) for m in nexts(pin(k, 'Pressed', True))]] for k in ks]
        out[path.split('/')[-1] + '_status'] = str(bp.get_editor_property('status'))
    for path, names in ((PL_PATH, ['CancelChallenge', 'SkipRun', 'SkipWarm', 'SkipPoll']), (BA_PATH, ['SkipFight']),
                        (WB_PATH, ['SkipScene']), (GM_PATH, ['SkipKey', 'BossSkipWait']), (HM_PATH, ['SkipKey'])):
        bp = unreal.load_asset(path); g = BT.get_graph(bp, 'EventGraph')
        evs = events_of(g)
        out[path.split('/')[-1] + '_events'] = {n: (n in evs and len(owned_nodes(evs[n])) > 0) for n in names}
        out[path.split('/')[-1] + '_status'] = str(bp.get_editor_property('status'))
    ba = unreal.load_asset(BA_PATH); ga = BT.get_graph(ba, 'EventGraph'); nb = by_name(ga)
    out['arena_guards'] = sum(1 for _, nm, _ in ARENA_GUARDS if nm in nb and guarded(nb[nm], 'DroneDown'))
    pl = unreal.load_asset(PL_PATH); gp = BT.get_graph(pl, 'EventGraph'); nb = by_name(gp)
    out['player_guards'] = sum(1 for _, nm, _ in PLAYER_GUARDS if nm in nb and guarded(nb[nm], 'SkipLock'))
    first = nb.get(TUT_END_FIRST[1])
    out['tut_end_entry'] = [title(s.get_owning_node()) for s in exec_pin(first).list_connected_pins()] if first else None
    for k, v in out.items():
        L('verify', k, v)
    RES['verify'] = out
    RES['verify_ok'] = (out['arena_guards'] == len(ARENA_GUARDS) and out['player_guards'] == len(PLAYER_GUARDS)
                        and all(all(v.values()) for k, v in out.items() if k.endswith('_events'))
                        and any(c and 'SkipKey' in t for c, t in out['BP_GameManager_ctrl_space'])
                        and any(c and 'SkipKey' in t for c, t in out['BP_HomeManager_ctrl_space']))
    L('VERIFY', 'OK' if RES['verify_ok'] else 'BAD')


try:
    for st in P['steps']:
        {'check': step_check, 'player': step_player, 'arena': step_arena, 'wake': step_wake, 'gm': step_gm, 'home': step_home,
         'verify': step_verify}[st]()
    L('DONE')
except Exception as ex:
    RES['error'] = traceback.format_exc()
    L('ERROR', ex, traceback.format_exc().replace('\n', ' / ')[-1500:])
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'build_skip.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
