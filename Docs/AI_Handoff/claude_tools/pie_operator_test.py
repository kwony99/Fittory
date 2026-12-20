# pie_operator_test.py - Play test of the operator keys (12/15 저녁, HANDOFF 71). Changes no asset.
#   pie_sound_test.py SNT='pre' (throttle off + save backup) -> StartPIE -> this -> StopPIE -> SNT='post'
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_operator_test.py',encoding='utf-8').read(), {'RUN': 'wind'})
# User 17:57 12/15: "키보드에 앉은 사람이 힘을 더 준다는 느낌으로 단축키를 누르면 태엽 HP 게이지가 한 칸 채워 주는 단축키" and
#   "게임 타이틀 화면으로 돌아가는 단축키 … 아예 타이틀에서 시작하여 영상도 새롭게 보여 주는 키".
# The real keys are not pressed (SlateInspectorToolset.PressKey is banned): F7 runs BP_GameManager.WindKey, F10 runs
# JellyRemoteSubsystem.ExhibitReset -> this test calls those two.
# RUN='wind' (L_MainStage open):
#   start_blocked  start screen (before the warm-up): WindKey changes nothing (gauge 0, not warming up)
#   warm_counts    warm-up: WindKey = one hip circle (gauge 0 -> 1, still warming up)
#   warm_done_runs four more WindKey -> gauge 5 and the run starts (RunStarted)
#   run_plus       running, after ObstacleHit (gauge -1): WindKey -> +1 in the same frame
#   cells_follow   the HUD cells after that +1: all 5 cells show the full-cell texture
#   full_stays     WindKey at 5 -> still 5
#   boss_plus      boss fight (Phase >= 1, RunStarted is false there): BossDamage then WindKey -> back up by 1
#   dead_blocked   BossDamage down to 0 -> game over (IsDead, game-over screen after 1.2 s): WindKey -> still 0
# RUN='f10' (L_JellyRoom open):
#   first_title     the game starts on the title (TitleOn, top screen WBP_Title)
#   first_video     TitleStart -> the opening video runs (MP_Opening time >= 1 s after 2.5 s)
#   mid_game        OpeningEnd -> 3 s later neither title nor video (= someone stopped half way)
#   f10_title       ExhibitReset (= F10) -> a new game world with the title again (TitleOn, top WBP_Title) within 6 s
#   f10_video       TitleStart again -> the video plays again from the start (time 1 ~ 4 s after 2.5 s)
# Result: Saved/ClaudeSurvey/operator/operator_<RUN>.json, log 'CLAUDE| OPT'
import unreal, time, json, os, socket, struct, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/operator'
os.makedirs(OUTD, exist_ok=True)
try:
    RUN
except NameError:
    RUN = 'wind'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| OPT ' + ' '.join(str(x) for x in a))
MP = unreal.load_asset('/Game/_Jelly/Opening/MP_Opening')
S = {'h': None, 't0': time.time(), 'i': 0, 'step_t': None, 'done': False, 'checks': {}, 'log': [], 'v': {}}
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
def gauge(c):
    return int(prop(c['p'], 'WindGauge', -1))
def wind_key(c):
    # = the F7 key: BP_GameManager.WindKey. False when the event does not exist (before the build)
    try:
        c['gm'].call_method('WindKey')
        return True
    except Exception as e:
        if not S['v'].get('nokey'):
            S['v']['nokey'] = str(e)[:160]; note('WindKey call failed:', S['v']['nokey'])
        return False
def cells(c):
    out = []
    try:
        wg = c['p'].get_editor_property('SubtitleWidget').get_editor_property('WindGauge')
        for i in range(1, 6):
            ro = wg.get_editor_property('Cell%d' % i).get_editor_property('brush').get_editor_property('resource_object')
            out.append(ro.get_name() if ro else None)
    except Exception as e:
        out = ['ERR ' + str(e)[:80]]
    return out
def remote(w):
    gi = unreal.GameplayStatics.get_game_instance(w)
    for i in range(4):
        o = unreal.find_object(None, gi.get_path_name() + '.JellyRemoteSubsystem_%d' % i)
        if o is not None:
            return o
    return None
def mp_time():
    try:
        return round(unreal.MathLibrary.get_total_seconds(MP.get_time()), 2)
    except Exception:
        return -1
def el(c):
    return time.time() - S['step_t']

# ---------------- RUN = 'wind' ----------------
def w_start(c):
    if el(c) < 1.0:
        return 'wait'
    g0, warm0 = gauge(c), bool(prop(c['p'], 'IsWarmingUp'))
    had = wind_key(c)
    ck('start_blocked', had and gauge(c) == g0 == 0 and not warm0 and not bool(prop(c['p'], 'IsWarmingUp')),
       'key %s gauge %d -> %d warming %s' % (had, g0, gauge(c), warm0))
    c['gm'].call_method('BeginMainStage')
def w_warm_first(c):
    if not prop(c['p'], 'IsWarmingUp'):
        return 'wait' if el(c) < 20 else None
    if el(c) < 1.5 and 'w1' not in S['v']:
        return 'wait'
    g0 = gauge(c)
    had = wind_key(c)
    if not had:
        osc('/jelly/hipcircle')
    ck('warm_counts', had and g0 == 0 and gauge(c) == 1 and bool(prop(c['p'], 'IsWarmingUp')),
       'key %s gauge %d -> %d warming %s' % (had, g0, gauge(c), prop(c['p'], 'IsWarmingUp')))
    S['v']['w1'] = True
def w_warm_rest(c):
    n = S['v'].setdefault('wn', 0)
    if n < 4:
        if el(c) < 1.0 * (n + 1):
            return 'wait'
        if not wind_key(c):
            osc('/jelly/hipcircle')
        S['v']['wn'] = n + 1
        return 'wait'
    if not (prop(c['gm'], 'RunStarted') and prop(c['p'], 'RunSpeed', 0) > 0):
        if el(c) < 12:
            return 'wait'
    ck('warm_done_runs', bool(prop(c['gm'], 'RunStarted')) and 'nokey' not in S['v'],
       'gauge %d RunStarted %s speed %s' % (gauge(c), prop(c['gm'], 'RunStarted'), prop(c['p'], 'RunSpeed')))
def w_run(c):
    if el(c) < 1.5:
        return 'wait'
    c['p'].call_method('ObstacleHit')
    g0 = gauge(c)
    had = wind_key(c)
    g1 = gauge(c)
    ck('run_plus', had and 0 < g0 < 5 and g1 == g0 + 1, 'key %s gauge after hit %d -> %d' % (had, g0, g1))
    cs = cells(c)
    full = cs[0]
    ck('cells_follow', g1 == 5 and len(set(cs)) == 1 and full is not None, 'gauge %d cells %s' % (g1, cs))
    had = wind_key(c)
    ck('full_stays', had and gauge(c) == g1 == 5, 'key %s gauge %d -> %d' % (had, g1, gauge(c)))
    S['v']['full_tex'] = full
    c['gm'].call_method('DebugJumpToBoss')
def w_boss(c):
    if int(prop(c['ar'], 'Phase', 0)) < 1:
        return 'wait' if el(c) < 60 else None
    if el(c) < 0.5 + S['v'].setdefault('phase_at', el(c)):
        return 'wait'
    c['p'].call_method('BossDamage')
    g0 = gauge(c)
    had = wind_key(c)
    g1 = gauge(c)
    ck('boss_plus', had and g0 < 5 and g1 == g0 + 1,
       'key %s gauge %d -> %d (RunStarted %s BossActive %s)' % (had, g0, g1, prop(c['gm'], 'RunStarted'), prop(c['gm'], 'BossActive')))
    for _ in range(6):            # down to 0 -> MainGameOver (WindGauge cannot be set from here: not editable on instances)
        if gauge(c) <= 0:
            break
        c['p'].call_method('BossDamage')
    note('after BossDamage to 0: gauge', gauge(c), 'IsDead', prop(c['p'], 'IsDead'))
def w_dead(c):
    if el(c) < 2.2:
        return 'wait'
    g0 = gauge(c)
    had = wind_key(c)
    gow = prop(c['gm'], 'GameOverWidget')
    ck('dead_blocked', had and g0 == 0 and gauge(c) == 0 and bool(prop(c['p'], 'IsDead')),
       'key %s gauge %d -> %d IsDead %s game-over widget %s' % (had, g0, gauge(c), prop(c['p'], 'IsDead'), gow.get_name() if gow else None))

# ---------------- RUN = 'f10' ----------------
def f_title(c):
    if not prop(c['gm'], 'TitleOn'):
        return 'wait' if el(c) < 8 else None
    if el(c) < 1.0:
        return 'wait'
    top = str(c['rs'].get_top_screen_name()) if c['rs'] else None
    ck('first_title', top == 'WBP_Title', 'top %s TitleOn %s OpeningOn %s' % (top, prop(c['gm'], 'TitleOn'), prop(c['gm'], 'OpeningOn')))
    c['gm'].call_method('TitleStart')
def f_video(c):
    if el(c) < 2.5:
        return 'wait'
    t = mp_time()
    ck('first_video', t >= 1.0 and bool(prop(c['gm'], 'OpeningOn')), 'movie time %s OpeningOn %s' % (t, prop(c['gm'], 'OpeningOn')))
    c['gm'].call_method('OpeningEnd')
def f_mid(c):
    if el(c) < 3.0:
        return 'wait'
    top = str(c['rs'].get_top_screen_name()) if c['rs'] else None
    ck('mid_game', not prop(c['gm'], 'TitleOn') and not prop(c['gm'], 'OpeningOn'),
       'TitleOn %s OpeningOn %s top %s movie closed %s' % (prop(c['gm'], 'TitleOn'), prop(c['gm'], 'OpeningOn'), top, MP.is_closed()))
    S['v']['rt0'] = unreal.GameplayStatics.get_real_time_seconds(c['w'])   # a new world starts its clock again from 0
    c['rs'].exhibit_reset()
    note('ExhibitReset (= F10) called')
def f_after(c):
    new_world = unreal.GameplayStatics.get_real_time_seconds(c['w']) < S['v']['rt0'] - 2.0
    if not (new_world and prop(c['gm'], 'TitleOn')):
        return 'wait' if el(c) < 6 else None
    if el(c) < S['v'].setdefault('title_at', el(c)) + 1.0:
        return 'wait'
    top = str(c['rs'].get_top_screen_name()) if c['rs'] else None
    ck('f10_title', new_world and top == 'WBP_Title' and bool(prop(c['gm'], 'TitleOn')),
       'new world %s level %s top %s TitleOn %s OpeningOn %s after %.1f s' % (new_world, unreal.GameplayStatics.get_current_level_name(c['w']),
                                                                       top, prop(c['gm'], 'TitleOn'), prop(c['gm'], 'OpeningOn'), S['v']['title_at']))
    c['gm'].call_method('TitleStart')
def f_video2(c):
    if el(c) < 2.5:
        return 'wait'
    t = mp_time()
    ck('f10_video', 1.0 <= t <= 4.0 and bool(prop(c['gm'], 'OpeningOn')) and not prop(c['gm'], 'TitleOn'),
       'movie time %s OpeningOn %s TitleOn %s' % (t, prop(c['gm'], 'OpeningOn'), prop(c['gm'], 'TitleOn')))
    c['gm'].call_method('OpeningEnd')

PLANS = {'wind': [w_start, w_warm_first, w_warm_rest, w_run, w_boss, w_dead],
         'f10': [f_title, f_video, f_mid, f_after, f_video2]}
WANT = {'wind': ['start_blocked', 'warm_counts', 'warm_done_runs', 'run_plus', 'cells_follow', 'full_stays', 'boss_plus', 'dead_blocked'],
        'f10': ['first_title', 'first_video', 'mid_game', 'f10_title', 'f10_video']}
def stop(msg):
    S['done'] = True
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    for k in WANT[RUN]:
        S['checks'].setdefault(k, 'FAIL not reached')
    npass = sum(1 for v in S['checks'].values() if v.startswith('PASS'))
    open(OUTD + '/operator_%s.json' % RUN, 'w', encoding='utf-8').write(
        json.dumps({'run': RUN, 'msg': msg, 'checks': S['checks'], 'log': S['log']}, ensure_ascii=False, indent=1))
    _L('RESULT', RUN, msg, 'pass', npass, 'fail', len(S['checks']) - npass, json.dumps(S['checks'], ensure_ascii=False))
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
        c = {'w': w, 'gm': one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'),
             'p': one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'), 'ar': one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C'),
             'rs': remote(w)}
        if c['gm'] is None or c['p'] is None:
            if time.time() - S['t0'] > 90:
                stop('no game manager / player')
            return
        if RUN == 'wind' and c['ar'] is None:
            stop('no BP_BossArena (open L_MainStage)'); return
        try:
            c['p'].get_editor_property('SubtitleWidget').get_editor_property('CameraPanel').set_render_opacity(0.0)
        except Exception:
            pass
        plan = PLANS[RUN]
        if S['i'] >= len(plan):
            stop('done'); return
        if S['step_t'] is None:
            S['step_t'] = time.time()
        r = plan[S['i']](c)
        if r == 'wait':
            return
        S['i'] += 1; S['step_t'] = None
    except Exception:
        stop('error ' + traceback.format_exc().replace('\n', ' / '))
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', RUN)
