# pie_boss_push_test.py - PIE auto test for the wind push-back (2026-11-18, HANDOFF.md 14-17)
# How: StartPIE on L_MainStage (throttle off: Default__EditorPerformanceSettings bThrottleCPUWhenNotForeground false), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss_push_test.py',encoding='utf-8').read())
#   It stops by itself; then StopPIE and throttle back to true.
# Same 3 winds as pie_boss_wind_test.py:
#   wind 1: squat 0.35 s after the wind starts and hold     -> only the first gust pushes (about 0.35 s x BlastSpeed 160)
#   wind 2: do nothing                                       -> gust + 40/s walk back up to WindPushMax 220, fail -> +60 more (cap 280),
#                                                               after getting up (3.6 s) the bunny runs back home (220/s)
#   wind 3: squat 1.6 s, stand 1.0 s (gust + walk back), squat -> success, after squat up runs back home
# Every wind must start with the bunny at HomeX (50650).
# Result: Saved/ClaudeSurvey/s4/boss_push_test.json, log lines 'CLAUDE| BPU'. The webcam picture is made transparent.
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
OUTP = OUTD + '/boss_push_test.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| BPU ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'shots': [], 'ends': [], 'events': [], 'log': [], 'last_on': False, 'last_anim': '', 'last_ret': False,
     'wins': 0, 'fails': 0, 'count_seen': 0, 'minx': {}, 'startx': {}, 'w3_end': None}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'shots': S['shots'], 'ends': S['ends'], 'events': S['events'], 'minx': S['minx'], 'startx': S['startx'], 'log': S['log']}, f, ensure_ascii=False)
    _L('stop:', msg, 'shots', len(S['shots']), 'minx', json.dumps(S['minx']), 'startx', json.dumps(S['startx']))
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
        if now - S['tp_t'] > 160:
            _stop('timeout')
            return
        on = ar.get_editor_property('WindOn')
        count = ar.get_editor_property('WindCount')
        wins = ar.get_editor_property('WindWins')
        fails = ar.get_editor_property('WindFails')
        ret = ar.get_editor_property('Returning')
        blast = ar.get_editor_property('BlastTime')
        home = ar.get_editor_property('HomeX')
        an, pos, rate = anim_state(b)
        bl = b.get_actor_location()
        gauge = p.get_editor_property('WindGauge')
        if an != S['last_anim']:
            S['events'].append([t, 'anim', an, round(pos, 2), round(rate, 2), round(bl.x, 1)])
            S['last_anim'] = an
        if count > 0:
            k = str(count)
            S['minx'][k] = min(S['minx'].get(k, 1e9), round(bl.x, 1))
            S['log'].append([t, int(on), round(ar.get_editor_property('WindTime'), 2), round(ar.get_editor_property('WindHold'), 2), count,
                             int(ar.get_editor_property('Squatting')), int(ar.get_editor_property('InputOn')), int(ret), round(blast, 2),
                             an[:10], round(pos, 2), round(rate, 2), round(bl.x, 1), round(bl.y), gauge])
        if count > S['count_seen']:
            S['count_seen'] = count
            S['startx'][str(count)] = round(bl.x, 1)
            S['events'].append([t, 'start_wind', count, round(bl.x, 1), round(home, 1)])
        if on and not S['last_on']:
            S['events'].append([t, 'wind_on', count, round(bl.x, 1)])
            if count == 1:
                plan(now + 0.3, 'shot', 'w1_gust')
                plan(now + 0.35, 'osc', 'squatdown')
                plan(now + 1.85, 'shot', 'w1_hold')
            elif count == 2:
                plan(now + 0.3, 'shot', 'w2_gust')
                plan(now + 2.0, 'shot', 'w2_back1')
                plan(now + 5.5, 'shot', 'w2_back2')
            elif count == 3:
                plan(now + 0.3, 'osc', 'squatdown')
                plan(now + 1.9, 'osc', 'squatup')
                plan(now + 2.75, 'shot', 'w3_stood_up')
                plan(now + 2.9, 'osc', 'squatdown')
        if (not on) and S['last_on']:
            S['events'].append([t, 'wind_off', count, wins, fails, round(bl.x, 1)])
        S['last_on'] = on
        if ret and not S['last_ret']:
            S['events'].append([t, 'return_start', count, round(bl.x, 1), an])
            plan(now + 0.35, 'shot', 'w%d_return' % count)
        if (not ret) and S['last_ret']:
            S['events'].append([t, 'return_end', count, round(bl.x, 1), an])
            if count >= 3 and S['w3_end'] is None:
                S['w3_end'] = now
                plan(now + 1.0, 'end', '')
        S['last_ret'] = ret
        if wins > S['wins']:
            S['wins'] = wins
            S['ends'].append(['win', count, t, round(ar.get_editor_property('WindTime'), 2), round(ar.get_editor_property('WindHold'), 2), gauge, round(bl.x, 1)])
            plan(now + 0.15, 'shot', 'w%d_success' % count)
            plan(now + 0.6, 'osc', 'squatup')
        if fails > S['fails']:
            S['fails'] = fails
            S['ends'].append(['fail', count, t, round(ar.get_editor_property('WindTime'), 2), round(ar.get_editor_property('WindHold'), 2), gauge, round(bl.x, 1)])
            plan(now + 0.25, 'shot', 'w%d_fail' % count)
            plan(now + 1.6, 'shot', 'w%d_fall' % count)
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name = item[1], item[2]
            if kind == 'shot':
                _safe_shot(w)
                S['shots'].append([name, t, an, round(pos, 2), round(rate, 2), round(bl.x, 1), int(ret), gauge, count])
                _L('shot', name, an, round(pos, 2), 'x', round(bl.x, 1))
            elif kind == 'osc':
                osc('/jelly/' + name, 1)
                S['events'].append([t, 'osc', name, round(bl.x, 1)])
            elif kind == 'end':
                _stop('done')
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
