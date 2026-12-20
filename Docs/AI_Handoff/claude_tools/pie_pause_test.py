# pie_pause_test.py - Play test of the stage pause (12/15 밤, HANDOFF 74). Changes no asset.
#   not in Play: py SNT='pre'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_sound_test.py',encoding='utf-8').read())
#   StartPIE (L_MainStage for main / home / boss, L_JellyRoom for tut), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_pause_test.py',encoding='utf-8').read(), {'RUN': 'main'})
#   after all runs: StopPIE, SNT='post'
# User 20:38 12/15: "스테이지 게임 중간에 게임 일시정지하는 버튼이 리모컨과 키보드에 없는것 같아 … 일시정지 시에 게임이 멈추고
#   계속 플레이하기랑 홈으로 돌아가기 기능도 넣자." Design: specs/2026-12-15-stage-pause-design.md
# The real keys (BackSpace, Esc in the build) are not pressed here (no key presses into the editor): the test calls the manager's
# PauseKey (what the keys call) and the remote manager's RemoteAccept / RemoteBack / RemoteMove (= OK / 뒤로 / 방향).
# RUN 'main' : pause_on, frozen, osc_ignored, skip_ignored, resume_ok, resume_input, moves_again, osc_after, back_resume, gameover_block
# RUN 'home' : home_ok (Btn_Home -> L_Home, not paused)
# RUN 'boss' : boss_frozen, boss_moves
# RUN 'tut'  : title_block, opening_block, wake_block (L_JellyRoom: title -> opening -> wake scene with fake OSC + remote OK),
#              tut_pause, tut_resume (tutorial run)
# The webcam Python is stopped first (fake OSC only). Result Saved/ClaudeSurvey/pause/pause_<RUN>.json, log 'CLAUDE| PZT'
import unreal, time, json, os, socket, struct, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/pause'
os.makedirs(OUTD, exist_ok=True)
try:
    RUN
except NameError:
    RUN = 'main'
try:
    SHOT
except NameError:
    SHOT = False      # {'RUN': 'main', 'SHOT': True} -> one screenshot of the pause screen (Saved/Screenshots/WindowsEditor)
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
S = {'h': None, 't0': time.time(), 'i': 0, 'step_t': None, 'done': False, 'checks': {}, 'log': [], 'v': {}, 'rt': False}
def _L(*a):
    unreal.log('CLAUDE| PZT ' + ' '.join(str(x) for x in a))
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
def gi_sub(w, name):
    gi = unreal.GameplayStatics.get_game_instance(w)
    for i in range(4):
        o = unreal.find_object(None, gi.get_path_name() + '.%s_%d' % (name, i))
        if o is not None:
            return o
    return None
def gtime(c):
    return round(unreal.GameplayStatics.get_time_seconds(c['w']), 2)
def paused(c):
    return bool(unreal.GameplayStatics.is_game_paused(c['w']))
def pw(c):
    return prop(c['gm'], 'PauseWidget')
def pw_shown(c):
    w = pw(c)
    try:
        return w is not None and w.is_in_viewport()
    except Exception:
        return False
def cursor(c):
    pc = unreal.GameplayStatics.get_player_controller(c['w'], 0)
    return prop(pc, 'show_mouse_cursor')
def top(c):
    r = c['rm']
    return (r.get_top_screen_name(), r.get_selected_name()) if r else (None, None)
def state(c):
    return 'paused %s widget %s top %s cursor %s' % (paused(c), pw_shown(c), top(c), cursor(c))
def pause_key(c):
    try:
        c['gm'].call_method('PauseKey')
        return True
    except Exception as e:
        note('PauseKey call failed:', str(e)[:160])
        return False

# ---------------- shared steps ----------------
def s_rt(c):
    rt = gi_sub(c['w'], 'FittoryRuntimeSubsystem')
    if rt:
        try:
            rt.stop_runtime(); note('webcam Python stopped')
        except Exception as e:
            note('stop_runtime failed', e)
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
    if el() < 3.0:
        return 'wait'
    note('running', pos(c['p']))

# ---------------- main ----------------
def m_pause(c):
    S['v']['rep0'] = prop(c['gm'], 'RepSquat')
    pause_key(c)
def m_pause_chk(c):
    if el() < 0.5:
        return 'wait'
    tp, sel = top(c)
    ck('pause_on', paused(c) and pw_shown(c) and tp == 'WBP_StagePause' and bool(cursor(c)), state(c))
    S['v']['x0'] = (pos(c['p'])[0], pos(c['b'])[0])
    S['v']['gtm'] = gtime(c)
    for k in range(3):
        osc('/jelly/squatdown'); osc('/jelly/squatup')
    c['gm'].call_method('SkipKey')
    note('sent 3 squats + SkipKey while paused; selected', sel)
    if SHOT:
        # one picture of the pause screen (safe_shot.py skips it when an editor window is minimized, HANDOFF 14-22)
        exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/safe_shot.py', encoding='utf-8').read(), {})
def m_frozen(c):
    if el() < 1.5:
        return 'wait'
    x1 = (pos(c['p'])[0], pos(c['b'])[0])
    ck('frozen', x1 == S['v']['x0'] and paused(c) and gtime(c) == S['v']['gtm'],
       'player/bunny X %s -> %s, game time %.2f -> %.2f' % (S['v']['x0'], x1, S['v']['gtm'], gtime(c)))
    ck('osc_ignored', prop(c['gm'], 'RepSquat') == S['v']['rep0'], 'RepSquat %s -> %s' % (S['v']['rep0'], prop(c['gm'], 'RepSquat')))
def m_resume(c):
    r = c['rm']
    S['v']['acc'] = r.remote_accept() if r else 'no remote'
    note('RemoteAccept ->', S['v']['acc'])
def m_resume_chk(c):
    if el() < 0.4:
        return 'wait'
    ck('resume_ok', (not paused(c)) and not pw_shown(c), state(c))
    ck('resume_input', not cursor(c), 'cursor %s' % cursor(c))
    S['v']['x1'] = pos(c['p'])[0]
def m_moves(c):
    if el() < 1.0:
        return 'wait'
    x = pos(c['p'])[0]
    ck('moves_again', x > S['v']['x1'] + 50, 'X %s -> %s' % (S['v']['x1'], x))
    ck('skip_ignored', x < 40000, 'X after resume %s (a skip would put it at 47500+)' % x)
    S['v']['rep1'] = prop(c['gm'], 'RepSquat')
    osc('/jelly/squatdown'); osc('/jelly/squatup')
def m_osc_after(c):
    if el() < 0.6:
        return 'wait'
    ck('osc_after', prop(c['gm'], 'RepSquat') == S['v']['rep1'] + 1, 'RepSquat %s -> %s' % (S['v']['rep1'], prop(c['gm'], 'RepSquat')))
    pause_key(c)
def m_back(c):
    if el() < 0.5:
        return 'wait'
    S['v']['p_before_back'] = state(c)
    r = c['rm']
    note('RemoteBack ->', r.remote_back() if r else 'no remote')
def m_back_chk(c):
    if el() < 0.4:
        return 'wait'
    ck('back_resume', ('paused True' in S['v']['p_before_back']) and not paused(c) and not pw_shown(c),
       'before: %s / after: %s' % (S['v']['p_before_back'], state(c)))
    c['gm'].call_method('ShowGameOver')
def m_go(c):
    if el() < 2.0:
        return 'wait'
    pause_key(c)
def m_go_chk(c):
    if el() < 0.5:
        return 'wait'
    ck('gameover_block', not paused(c) and not pw_shown(c), 'GameOverShown %s, %s' % (prop(c['gm'], 'GameOverShown'), state(c)))

# ---------------- home ----------------
def h_pause(c):
    pause_key(c)
def h_down(c):
    if el() < 0.5:
        return 'wait'
    r = c['rm']
    r.remote_move(1)
    S['v']['sel'] = r.get_selected_name()
    note('after RemoteMove(down):', top(c))
def h_ok(c):
    if el() < 0.4:
        return 'wait'
    note('RemoteAccept ->', c['rm'].remote_accept())
    S['v']['home_t'] = time.time()
def h_wait(c):
    lv = unreal.GameplayStatics.get_current_level_name(c['w'])
    if lv != 'L_Home':
        return 'wait' if el() < 8 else None
    ck('home_ok', S['v'].get('sel') == 'Btn_Home' and not paused(c),
       'selected %s, level %s after %.1f s, paused %s' % (S['v'].get('sel'), lv, el(), paused(c)))

# ---------------- boss ----------------
def b_skip(c):
    c['gm'].call_method('SkipKey')
def b_wait(c):
    if not prop(c['gm'], 'BossActive'):
        return 'wait' if el() < 45 else None
    if el() < S['v'].setdefault('ba_t', el()) + 4.0:
        return 'wait'
    pause_key(c)
def b_frozen0(c):
    if el() < 0.4:
        return 'wait'
    S['v']['d0'] = pos(c['dr']) if c['dr'] else None
    S['v']['bn0'] = pos(c['b'])
    S['v']['gt0'] = gtime(c)
def b_frozen(c):
    if el() < 2.0:
        return 'wait'
    d1 = pos(c['dr']) if c['dr'] else None
    gt = gtime(c)
    ck('boss_frozen', paused(c) and d1 == S['v']['d0'] and pos(c['b']) == S['v']['bn0'] and gt == S['v']['gt0'],
       'game time %.2f -> %.2f, drone %s -> %s, bunny %s -> %s, %s' % (S['v']['gt0'], gt, S['v']['d0'], d1, S['v']['bn0'], pos(c['b']), state(c)))
    c['gm'].call_method('ResumeGame')
    S['v']['gt1'] = gt
def b_moves(c):
    # after ResumeGame the game time runs again (the drone itself can hang still on its spot during the wind attack, 12/15 run 2:
    # it did not move for 10 s while the wind attack went on to a game over - so the game clock is the measure, not the drone)
    if el() < 3.0:
        return 'wait'
    gt = gtime(c)
    ck('boss_moves', not paused(c) and not pw_shown(c) and gt - S['v']['gt1'] > 1.5,
       'after %.1f s: game time %.2f -> %.2f, BossActive %s, %s' % (el(), S['v']['gt1'], gt, prop(c['gm'], 'BossActive'), state(c)))

# ---------------- tutorial ----------------
def t_title(c):
    if not prop(c['gm'], 'TitleOn'):
        return 'wait' if el() < 15 else None
    if el() < 1.0:
        return 'wait'
    pause_key(c)
def t_title_chk(c):
    if el() < 0.4:
        return 'wait'
    ck('title_block', not paused(c) and not pw_shown(c), 'TitleOn %s, %s' % (prop(c['gm'], 'TitleOn'), state(c)))
    c['gm'].call_method('TitleStart')
def t_open(c):
    if not prop(c['gm'], 'OpeningOn'):
        return 'wait' if el() < 6 else None
    if el() < 1.0:
        return 'wait'
    pause_key(c)
def t_open_chk(c):
    if el() < 0.4:
        return 'wait'
    ck('opening_block', not paused(c) and not pw_shown(c), 'OpeningOn %s, %s' % (prop(c['gm'], 'OpeningOn'), state(c)))
    c['gm'].call_method('OpeningEnd')
def t_wake(c):
    # the wake scene (12/13) is the tutorial's warm-up now: video clips + 5 hip circles + the button "같이 가자". Pause stays off
    # there (the clips are media, they would not stop with the game - design: 타이틀 · 오프닝 · 깨어나기 장면에서는 안 열림)
    if not prop(c['gm'], 'WakeOn'):
        return 'wait' if el() < 10 else None
    if el() < S['v'].setdefault('wake_t', el()) + 2.0:
        return 'wait'
    pause_key(c)
def t_wake_chk(c):
    if el() < 0.4:
        return 'wait'
    ck('wake_block', not paused(c) and not pw_shown(c), 'WakeOn %s, %s' % (prop(c['gm'], 'WakeOn'), state(c)))
def t_wake_go(c):
    # fake camera: trackok once, then a hip circle every 1.2 s until the button screen WBP_WakeGo is up, then the remote OK
    if top(c)[0] == 'WBP_WakeGo':
        if el() < S['v'].setdefault('go_t', el()) + 1.0:
            return 'wait'
        note('wake button up after %.1f s, %d hip circles -> RemoteAccept %s' % (el(), S['v'].get('hips', 0), c['rm'].remote_accept()))
        return None
    if el() > 70:
        note('wake button never came:', state(c)); return None
    if time.time() - S['v'].get('osc_t', 0) > 1.2:
        S['v']['osc_t'] = time.time()
        if not S['v'].get('tracked'):
            osc('/jelly/trackok'); S['v']['tracked'] = True
        else:
            osc('/jelly/hipcircle'); S['v']['hips'] = S['v'].get('hips', 0) + 1
    return 'wait'
def t_run(c):
    if not prop(c['gm'], 'RunStarted'):
        return 'wait' if el() < 20 else None
    # pause while the player really runs (12/15 run 3: 3 s after the start the tutorial player already stands at X 1062 with
    # RunSpeed 0 - the first tutorial stop - so a pause there cannot show that the run goes on after it)
    if not (prop(c['p'], 'RunSpeed', 0) > 0 and pos(c['p'])[0] > 100):
        return 'wait' if el() < 20 else None
    S['v']['tx0'] = pos(c['p'])[0]; S['v']['rs0'] = prop(c['p'], 'RunSpeed')
    pause_key(c)
def t_run_chk(c):
    if el() < 0.6:
        return 'wait'
    ck('tut_pause', paused(c) and pw_shown(c) and top(c)[0] == 'WBP_StagePause' and pos(c['p'])[0] == S['v']['tx0'],
       'X %s -> %s, %s' % (S['v']['tx0'], pos(c['p'])[0], state(c)))
    note('RemoteBack ->', c['rm'].remote_back() if c['rm'] else 'no remote')
def t_resume_chk(c):
    if el() < 1.0:
        return 'wait'
    ck('tut_resume', not paused(c) and not pw_shown(c) and not cursor(c) and pos(c['p'])[0] > S['v']['tx0'] + 50,
       'X %s -> %s (RunSpeed at the pause %s, now %s), %s' % (S['v']['tx0'], pos(c['p'])[0], S['v'].get('rs0'),
                                                            prop(c['p'], 'RunSpeed'), state(c)))

PLANS = {
    'main': ([s_rt, s_start, s_warm, s_run, m_pause, m_pause_chk, m_frozen, m_resume, m_resume_chk, m_moves, m_osc_after, m_back,
              m_back_chk, m_go, m_go_chk],
             ['pause_on', 'frozen', 'osc_ignored', 'resume_ok', 'resume_input', 'moves_again', 'skip_ignored', 'osc_after',
              'back_resume', 'gameover_block']),
    'home': ([s_rt, s_start, s_warm, s_run, h_pause, h_down, h_ok, h_wait], ['home_ok']),
    'boss': ([s_rt, s_start, s_warm, s_run, b_skip, b_wait, b_frozen0, b_frozen, b_moves], ['boss_frozen', 'boss_moves']),
    'tut': ([s_rt, t_title, t_title_chk, t_open, t_open_chk, t_wake, t_wake_chk, t_wake_go, t_run, t_run_chk, t_resume_chk],
            ['title_block', 'opening_block', 'wake_block', 'tut_pause', 'tut_resume']),
}
PLAN, WANT = PLANS[RUN]
def stop(msg):
    S['done'] = True
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    for k in WANT:
        S['checks'].setdefault(k, 'FAIL not reached')
    npass = sum(1 for v in S['checks'].values() if v.startswith('PASS'))
    open(OUTD + '/pause_%s.json' % RUN, 'w', encoding='utf-8').write(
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
        c = {'w': w, 'gm': one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'),
             'p': one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'), 'b': one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C'),
             'dr': one('/Game/_Jelly/Blueprints/BP_Drone.BP_Drone_C'), 'rm': gi_sub(w, 'JellyRemoteSubsystem')}
        if S['i'] >= len(PLAN):
            stop('done'); return
        if PLAN[S['i']] is h_wait:
            pass        # L_Home has no game manager: the last home step only needs the world
        elif None in (c['gm'], c['p'], c['b']):
            if time.time() - S['t0'] > 60:
                stop('no manager / player / bunny')
            return
        if c['p'] is not None:
            try:
                c['p'].get_editor_property('SubtitleWidget').get_editor_property('CameraPanel').set_render_opacity(0.0)
            except Exception:
                pass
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
