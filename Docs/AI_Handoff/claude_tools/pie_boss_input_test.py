# pie_boss_input_test.py - PIE check of boss input step 4-1 (2026-11-18, HANDOFF.md 14-14)
# How: StartPIE on L_MainStage (throttle off), then editor python. Log 'CLAUDE| BI', result Saved/ClaudeSurvey/s4/boss_input_test2.json,
#      4 x 'shot showui'. Only the camera image (CameraPanel.CameraView) is set to opacity 0.
# Steps: BeginMainStage -> fake hipcircle x5 -> run -> GameManager.DebugJumpToBoss (= B key) -> end zone -> boss intro
#   -> when GameManager.BossActive and arena Phase 1: OSC stretch -1 / +1 x3 / -1, squatdown (2 s) / squatup, jumpsquat, trackok.
# Normal (11/18 afternoon): DebugJumpToBoss puts player X 47500 / bunny X 47730, boss input on ~19 s later,
#   lane -1 -> bunny Y -460, +1 x3 -> lane stays 1 (Y +460), -1 -> 0, squatdown -> Squatting and PlayRate 0 after 0.82 s,
#   squatup -> LastSquatHold ~2.0, jumpsquat -> BossJumpSquats 1, HUD stays SELF_HIT_TEST_INVISIBLE, no errors.
import unreal, traceback, time, socket, struct, json, os
def _safe_shot(w, cmd='shot showui'):
    # UE 5.8 bug (HANDOFF 14-22): 'shot showui' while the editor window is minimized leaves a dead pointer in the Slate
    # renderer, and the editor crashes minutes or hours later when the window is drawn again. Only shoot when it is on screen.
    ok = False
    try:
        import ctypes, os as _os
        from ctypes import wintypes as _wt
        _u = ctypes.windll.user32
        _pid, _hs = _os.getpid(), []
        def _cb(h, l):
            p = _wt.DWORD()
            _u.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == _pid and _u.IsWindowVisible(h):
                n = _u.GetWindowTextLengthW(h)
                b = ctypes.create_unicode_buffer(n + 1)
                _u.GetWindowTextW(h, b, n + 1)
                if 'Unreal Editor' in b.value:
                    _hs.append(h)
            return True
        _u.EnumWindows(ctypes.WINFUNCTYPE(_wt.BOOL, _wt.HWND, _wt.LPARAM)(_cb), 0)
        ok = bool(_hs) and not any(_u.IsIconic(h) for h in _hs)
    except Exception:
        ok = False
    if ok:
        unreal.SystemLibrary.execute_console_command(w, cmd)
    else:
        unreal.log('CLAUDE| SHOT skipped (editor window minimized or not found)')
    return ok
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/boss_input_test2.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| BI ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'boss_t': None, 'steps': set(), 'done': False, 'queue': [], 'shots': [], 'states': [], 'last': None, 'checks': {}}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({k: S[k] for k in ('shots', 'states', 'checks')}, f, ensure_ascii=False, indent=1)
    _L('stop:', msg)
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('no game world')
            return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        b = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        if p is None or b is None or gm is None or ar is None:
            return
        sw = p.get_editor_property('SubtitleWidget')
        if sw is None:
            return
        try:
            sw.get_editor_property('CameraPanel').get_editor_property('CameraView').set_render_opacity(0.0)
        except Exception:
            sw.get_editor_property('CameraPanel').set_render_opacity(0.0)
        t = round(now - S['t0'], 2)
        sk = b.get_editor_property('SkeletalMesh')
        st = (gm.get_editor_property('BossActive'), ar.get_editor_property('Phase'), ar.get_editor_property('InputOn'),
              b.get_editor_property('CurrentLane'), round(b.get_actor_location().y), ar.get_editor_property('Squatting'),
              ar.get_editor_property('BossSquats'), ar.get_editor_property('BossJumpSquats'), round(ar.get_editor_property('LastSquatHold'), 2),
              round(sk.get_play_rate(), 2), str(sw.get_visibility()).split('.')[-1].split(':')[0])
        if st != S['last']:
            # log only meaningful changes (Y every 40 cm)
            if S['last'] is None or st[:4] != S['last'][:4] or st[5:] != S['last'][5:] or abs(st[4] - S['last'][4]) >= 40:
                S['states'].append([t] + list(st))
                _L('t=%.2f bossActive=%s phase=%s inputOn=%s lane=%s y=%s squatting=%s squats=%s jumps=%s hold=%s rate=%s hud=%s' % ((t,) + st))
            S['last'] = st
        for item in list(S['queue']):
            if now >= item[0]:
                S['queue'].remove(item)
                _safe_shot(w)
                S['shots'].append([item[1], t] + list(st))
                _L('shot', item[1])
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage')
            S['begun'] = True
            return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now
                    S['next_hip'] = now + 2.0
                if S['hips'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle')
                    S['hips'] += 1
                    S['next_hip'] = now + 1.2
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now
                _L('run started')
            if now - S['t0'] > 45 and S['run_t'] is None:
                _stop('run did not start')
            return
        if S['tp_t'] is None:
            if now - S['run_t'] > 1.0:
                gm.call_method('DebugJumpToBoss')
                S['tp_t'] = now
                S['checks']['debug_jump_called'] = [round(p.get_actor_location().x), round(b.get_actor_location().x)]
                _L('DebugJumpToBoss called')
            return
        if 'after_debug_jump' not in S['checks'] and now - S['tp_t'] > 0.3:
            S['checks']['after_debug_jump'] = [round(p.get_actor_location().x), round(b.get_actor_location().x)]
            _L('after debug jump x player/bunny', S['checks']['after_debug_jump'])
        if S['boss_t'] is None:
            if gm.get_editor_property('BossActive') and ar.get_editor_property('Phase') == 1:
                S['boss_t'] = now
                _L('boss input on')
            elif now - S['tp_t'] > 45:
                _stop('boss input never turned on')
            return
        e = now - S['boss_t']
        def step(name, at, fn):
            if name not in S['steps'] and e >= at:
                S['steps'].add(name)
                fn()
                _L('step', name)
        step('left', 1.0, lambda: osc('/jelly/stretch', -1))
        step('chk_left', 2.1, lambda: S['checks'].update({'after_left': list(st)}))
        step('shot_left', 2.2, lambda: S['queue'].append((now, 'a_left')))
        step('right1', 2.5, lambda: osc('/jelly/stretch', 1))
        step('right2', 3.3, lambda: osc('/jelly/stretch', 1))
        step('right3', 3.9, lambda: osc('/jelly/stretch', 1))
        step('chk_right', 4.4, lambda: S['checks'].update({'after_right_x3': list(st)}))
        step('shot_right', 4.5, lambda: S['queue'].append((now, 'b_right')))
        step('center', 5.0, lambda: osc('/jelly/stretch', -1))
        step('down', 6.0, lambda: osc('/jelly/squatdown'))
        step('chk_hold', 7.2, lambda: S['checks'].update({'during_hold': list(st)}))
        step('shot_hold', 7.3, lambda: S['queue'].append((now, 'c_squat_hold')))
        step('up', 8.0, lambda: osc('/jelly/squatup'))
        step('chk_up', 8.3, lambda: S['checks'].update({'after_up': list(st)}))
        step('jump', 9.5, lambda: osc('/jelly/jumpsquat'))
        step('shot_jump', 10.2, lambda: S['queue'].append((now, 'd_jump')))
        step('chk_jump', 11.5, lambda: S['checks'].update({'after_jump': list(st)}))
        step('trackok', 12.0, lambda: osc('/jelly/trackok'))
        step('chk_trackok', 12.6, lambda: S['checks'].update({'after_trackok': list(st)}))
        if e > 13.0 and not S['queue']:
            _stop('done')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
