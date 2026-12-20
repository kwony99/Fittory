# pie_boss_gameover_test.py - PIE test: boss wind fail with only 1 wind key left -> BossDamage -> MainGameOver (2026-11-18, HANDOFF.md 14-16)
# How: StartPIE on L_MainStage (throttle off: Default__EditorPerformanceSettings bThrottleCPUWhenNotForeground false), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss_gameover_test.py',encoding='utf-8').read())
#   It stops by itself; then StopPIE and throttle back to true.
# Flow: BeginMainStage -> fake hipcircle x5 -> run -> DebugJumpToBoss -> boss intro -> when the boss input turns on:
#   call BossDamage until 1 wind key is left (WindGauge cannot be set from Python: "cannot be edited on instances")
#   -> first wind: do nothing -> fail at 6 s -> BossDamage: wind key 1 -> 0 -> MainGameOver (IsDead, game over screen 1.2 s later)
#   -> no second wind may start (WindCount stays 1, WindFail stops at Branch(PlayerRef.IsDead))
# Result: Saved/ClaudeSurvey/s4/boss_gameover_test.json, log lines 'CLAUDE| BGO'. Shots: go_fail, go_screen, go_screen2.
# The webcam picture (CameraPanel.CameraView) is made transparent every frame.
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
OUTP = OUTD + '/boss_gameover_test.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| BGO ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'shots': [], 'events': [], 'log': [], 'last_on': False, 'last_anim': '',
     'gauge_set': False, 'fail_t': None, 'count_seen': 0, 'last_dead': False, 'last_go': False}
def _stop(msg, final=None):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'final': final, 'shots': S['shots'], 'events': S['events'], 'log': S['log']}, f, ensure_ascii=False)
    _L('stop:', msg, 'final', json.dumps(final, ensure_ascii=False), 'shots', len(S['shots']))
def anim_state(b):
    m = b.get_editor_property('SkeletalMesh')
    an = ''
    try:
        a = m.get_anim_instance().get_animation_asset()
        an = a.get_name() if a else ''
    except Exception:
        an = 'ERR'
    return an, m.get_position(), m.get_play_rate()
def plan(at, kind, name):
    S['plan'].append((at, kind, name))
    S['plan'].sort(key=lambda x: x[0])
def gm_over(gm):
    try:
        return bool(gm.get_editor_property('GameOverShown'))
    except Exception:
        return None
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
        t = round(now - S['t0'], 3)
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
            if now - S['t0'] > 45 and S['run_t'] is None:
                _stop('run did not start')
            return
        if S['tp_t'] is None:
            if now - S['run_t'] > 1.0:
                gm.call_method('DebugJumpToBoss')
                S['tp_t'] = now
            return
        if now - S['tp_t'] > 150:
            _stop('timeout')
            return
        on = ar.get_editor_property('WindOn')
        count = ar.get_editor_property('WindCount')
        fails = ar.get_editor_property('WindFails')
        inp = ar.get_editor_property('InputOn')
        dead = p.get_editor_property('IsDead')
        gauge = p.get_editor_property('WindGauge')
        go = gm_over(gm)
        an, pos, rate = anim_state(b)
        # boss input just turned on (end of intro): leave only 1 wind key.
        # WindGauge cannot be set from Python on an instance, so call BossDamage until 1 is left (also tests BossDamage itself)
        if inp and not S['gauge_set'] and count == 0:
            S['gauge_set'] = True
            g0 = p.get_editor_property('WindGauge')
            n = 0
            while p.get_editor_property('WindGauge') > 1 and n < 6:
                p.call_method('BossDamage')
                n += 1
            g1 = p.get_editor_property('WindGauge')
            S['events'].append([t, 'gauge_down', g0, n, g1, int(p.get_editor_property('IsDead'))])
            _L('gauge', g0, '-> BossDamage x', n, '->', g1, 'dead', int(p.get_editor_property('IsDead')))
        if an != S['last_anim']:
            S['events'].append([t, 'anim', an, round(pos, 2), round(rate, 2)])
            S['last_anim'] = an
        if count > S['count_seen']:
            S['count_seen'] = count
            S['events'].append([t, 'start_wind', count])
        if on and not S['last_on']:
            S['events'].append([t, 'wind_on', count])
        if (not on) and S['last_on']:
            S['events'].append([t, 'wind_off', count, fails])
        S['last_on'] = on
        if dead and not S['last_dead']:
            S['events'].append([t, 'is_dead', gauge])
            S['last_dead'] = True
        if go and not S['last_go']:
            S['events'].append([t, 'game_over_shown'])
            S['last_go'] = True
        if S['gauge_set']:
            S['log'].append([t, int(on), round(ar.get_editor_property('WindTime'), 2), count, fails, int(inp), int(dead),
                             go, gauge, an[:8], round(pos, 2), round(rate, 2)])
        if fails > 0 and S['fail_t'] is None:
            S['fail_t'] = now
            S['events'].append([t, 'fail', gauge, int(dead)])
            plan(now + 0.3, 'shot', 'go_fail')
            plan(now + 2.6, 'shot', 'go_screen')
            plan(now + 4.5, 'shot', 'go_screen2')
            plan(now + 9.0, 'end', '')
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name = item[1], item[2]
            if kind == 'shot':
                _safe_shot(w)
                S['shots'].append([name, t, an, round(pos, 2), round(rate, 2), gauge, int(dead), go])
                _L('shot', name, an, 'gauge', gauge, 'dead', int(dead), 'go', go)
            elif kind == 'end':
                final = {'WindCount': count, 'WindFails': fails, 'WindOn': bool(on), 'InputOn': bool(inp), 'IsDead': bool(dead),
                         'GameOverShown': go, 'WindGauge': gauge, 'anim': an}
                _stop('done', final)
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
