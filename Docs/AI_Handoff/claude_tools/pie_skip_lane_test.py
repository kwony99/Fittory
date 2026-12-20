# pie_skip_lane_test.py - Play test: skip (Ctrl+Space / remote A = BP_GameManager SkipKey) during the main-stage run from a side lane
# (12/15 밤, HANDOFF 73). L_MainStage open, `SNT='pre'` first. Changes no asset.
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_skip_lane_test.py',encoding='utf-8').read(), {'RUN': 'side'})
# User 20:14 12/15 (two pictures: the bunny running on past the boss room into the sky): "가운데 레인에서 건너뛰기를 하면 괜찮은데 좌우 레인에서
#   건너뛰기를 해 버리면 … 보스전을 뛰어넘어 달리고 있어. 건너뛰기를 하면 항시 가운데 레인으로 와서 진행하게 하자."
# Cause: DebugJumpToBoss kept the lane (Y); the end trigger BP_MainStageEndZone covers Y -400 ~ 400 only, the side lanes are Y +-460.
# RUN 'side'  : start -> warm-up (WindKey x5) -> run -> card 2 (jump squat right) times out = the player leaps to the right lane
#               -> SkipKey while in lane +1 (before card 3)
# RUN 'center': the same but SkipKey 2 s after the run starts (lane 0) = what already worked
# RUN 'race'  : SkipKey in the ~0.8 s of a jump-squat GapLeap when the bunny has leapt and the player's leap still waits in its Delay;
#               extra check race_lane0 (3.5 s after the skip the player is still in the center lane)
# Checks: skip_lane0 (1 s after the skip: player and bunny CurrentLane 0 and |Y| < 30), end_reached (within 10 s: MainStageEnd =
#   RunStarted false + BP_BossArena IntroStarted, player X < 50000), boss_on (within 45 s: BossActive, bunny |Y| < 30)
# Result: Saved/ClaudeSurvey/skip/skip_lane_<RUN>.json, log 'CLAUDE| SLT'
import unreal, time, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/skip'
os.makedirs(OUTD, exist_ok=True)
try:
    RUN
except NameError:
    RUN = 'side'
S = {'h': None, 't0': time.time(), 'i': 0, 'step_t': None, 'done': False, 'checks': {}, 'log': [], 'v': {}}
def _L(*a):
    unreal.log('CLAUDE| SLT ' + ' '.join(str(x) for x in a))
def prop(o, n, d=None):
    try:
        return o.get_editor_property(n)
    except Exception:
        return d
def ck(name, ok, info=''):
    S['checks'][name] = ('PASS ' if ok else 'FAIL ') + str(info)
    _L('check', name, S['checks'][name])
def note(*a):
    s = ' '.join(str(x) for x in a); S['log'].append(s); _L(s)
def el():
    return time.time() - S['step_t']
def pos(a):
    v = a.get_actor_location()
    return round(v.x), round(v.y), round(v.z)
def where(c):
    return 'player lane %s %s / bunny lane %s %s' % (prop(c['p'], 'CurrentLane'), pos(c['p']), prop(c['b'], 'CurrentLane'), pos(c['b']))

def s_start(c):
    if el() < 1.0:
        return 'wait'
    c['gm'].call_method('BeginMainStage')
def s_warm(c):
    if not prop(c['p'], 'IsWarmingUp'):
        return 'wait' if el() < 20 else None
    n = S['v'].setdefault('wn', 0)
    if n < 5:
        if el() < 0.8 + 0.4 * n:
            return 'wait'
        c['gm'].call_method('WindKey')
        S['v']['wn'] = n + 1
        return 'wait'
def s_run(c):
    if not prop(c['gm'], 'RunStarted'):
        return 'wait' if el() < 12 else None
    note('running', where(c))
def s_lane(c):
    if RUN == 'center':
        if el() < 2.0:
            return 'wait'
    elif RUN == 'race':
        # a jump-squat card's GapLeap: the bunny leaps first, the player's leap waits in a Delay (~0.8 s). Skip in that gap.
        p, b = c['p'], c['b']
        if prop(p, 'WindGauge', 5) < 4 and time.time() - S['v'].get('wind_t', 0) > 0.5:
            c['gm'].call_method('WindKey')          # F7: keep the gauge up so the failed cards do not end the run first
            S['v']['wind_t'] = time.time()
        if not (prop(b, 'IsJumping') and not prop(p, 'IsJumping') and prop(p, 'LeapDir', 0) != 0 and pos(p)[0] > 8000):
            if el() > 60:
                note('never caught a GapLeap gap:', where(c))
                return None
            return 'wait'
        S['v']['leapdir'] = prop(p, 'LeapDir')
    else:
        # wait for the leap of card 2 (jump squat right, times out) to land in lane +1, before card 3 (X 4410)
        p = c['p']
        if not (prop(p, 'CurrentLane') == 1 and not prop(p, 'IsJumping') and not prop(p, 'IsStumbling')
                and abs(pos(p)[1] - 460) < 20 and pos(c['b'])[1] > 440):
            if el() > 40:
                note('never reached lane +1:', where(c))
                return None
            return 'wait'
        if el() < S['v'].setdefault('lane_at', el()) + 0.5:
            return 'wait'
    S['v']['before'] = where(c)
    note('SkipKey at', where(c))
    c['gm'].call_method('SkipKey')
def s_after(c):
    if el() < 1.2:
        return 'wait'
    p, b = c['p'], c['b']
    ok = (prop(p, 'CurrentLane') == 0 and abs(pos(p)[1]) < 30 and prop(b, 'CurrentLane') == 0 and abs(pos(b)[1]) < 30
          and pos(p)[0] >= 47400)
    ck('skip_lane0', ok, 'before: %s / after 1.2 s: %s' % (S['v'].get('before'), where(c)))
def s_after2(c):
    # 'race' only: 3.5 s after the skip the player's delayed leap (if any) has landed - still the center lane?
    if RUN != 'race':
        return None
    if el() < 2.3:
        return 'wait'
    p = c['p']
    ck('race_lane0', prop(p, 'CurrentLane') == 0 and abs(pos(p)[1]) < 30 and not prop(p, 'IsJumping'),
       'LeapDir at skip %s, 3.5 s after the skip: %s' % (S['v'].get('leapdir'), where(c)))
def s_end(c):
    ar = c['ar']
    done = (not prop(c['gm'], 'RunStarted')) and bool(prop(ar, 'IntroStarted'))
    if not done:
        if el() < 10:
            return 'wait'
    ck('end_reached', done and pos(c['p'])[0] < 50000,
       'RunStarted %s IntroStarted %s after %.1f s, %s' % (prop(c['gm'], 'RunStarted'), prop(ar, 'IntroStarted'), el(), where(c)))
def s_boss(c):
    if not prop(c['gm'], 'BossActive'):
        if el() < 45:
            return 'wait'
    ck('boss_on', bool(prop(c['gm'], 'BossActive')) and abs(pos(c['b'])[1]) < 30,
       'BossActive %s after %.1f s, %s' % (prop(c['gm'], 'BossActive'), el(), where(c)))

PLAN = [s_start, s_warm, s_run, s_lane, s_after, s_after2, s_end, s_boss]
WANT = ['skip_lane0', 'end_reached', 'boss_on'] + (['race_lane0'] if RUN == 'race' else [])
def stop(msg):
    S['done'] = True
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    for k in WANT:
        S['checks'].setdefault(k, 'FAIL not reached')
    npass = sum(1 for v in S['checks'].values() if v.startswith('PASS'))
    open(OUTD + '/skip_lane_%s.json' % RUN, 'w', encoding='utf-8').write(
        json.dumps({'run': RUN, 'msg': msg, 'checks': S['checks'], 'log': S['log']}, ensure_ascii=False, indent=1))
    _L('RESULT', RUN, msg, 'pass', npass, 'fail', len(S['checks']) - npass)
def _tick(dt):
    try:
        if S['done']:
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            stop('Play stopped'); return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        c = {'gm': one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'), 'p': one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'),
             'b': one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C'), 'ar': one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')}
        if None in (c['gm'], c['p'], c['b']):
            if time.time() - S['t0'] > 60:
                stop('no manager / player / bunny')
            return
        if c['ar'] is None:
            stop('no BP_BossArena (open L_MainStage)'); return
        try:
            c['p'].get_editor_property('SubtitleWidget').get_editor_property('CameraPanel').set_render_opacity(0.0)
        except Exception:
            pass
        if S['i'] >= len(PLAN):
            stop('done'); return
        if S['step_t'] is None:
            S['step_t'] = time.time()
        r = PLAN[S['i']](c)
        if r == 'wait':
            return
        S['i'] += 1; S['step_t'] = None
    except Exception:
        stop('error ' + traceback.format_exc().replace('\n', ' / '))
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', RUN)
