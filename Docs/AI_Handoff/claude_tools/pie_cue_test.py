# pie_cue_test.py - main stage PIE test for the bunny cue lines + time bar (2026-11-17, HANDOFF.md 14-9)
# How: StartPIE on L_MainStage, then editor python:  py exec(open(r'...\pie_cue_test.py',encoding='utf-8').read())
# BeginMainStage -> /jelly/hipcircle x5 -> run. Challenges 1, 3, 4 succeed, challenge 2 is left to fail on purpose.
# Logs bubble text / visibility and time bar percent ~10 Hz and requests 'shot showui' screenshots
# (the whole editor window incl. UMG -> Saved/Screenshots/WindowsEditor/ScreenShotNNNNN.png; HighResShot has no UI).
# Result: Saved/ClaudeSurvey/cue/cue_driver.json, log 'CLAUDE| CD'. Stop with StopPIE afterwards.
# Normal (11/17): cue line at card time, bar 1.0 -> 0 over 3 s, bar hides at success, success line 1.6 s / fail line 1.8 s
# exactly 3 s after the card, wind 5 -> 4 on the failed card, CountdownImage only shows the result, bottom subtitle hidden.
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
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/cue'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/cue_driver.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| CD ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips_sent': 0, 'next_hip': 0.0, 'run_t': None,
     'was_active': False, 'queue': [], 'events': [], 'cur': None, 'n': 0, 'done': False, 'samples': [], 'shots': [],
     'last_s': 0.0}
FAIL_ON = 2          # leave this challenge without any motion
STOP_AFTER = 4       # stop after this many challenges
SHOTS = {1: [(0.6, 'c1_cue'), (1.3, 'c1_bar'), (3.35, 'c1_ok')],
         2: [(0.6, 'c2_cue'), (3.35, 'c2_fail')],
         3: [(3.35, 'c3_ok')],
         4: [(0.6, 'c4_cue'), (3.35, 'c4_ok')]}
def _save():
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({k: S[k] for k in ('events', 'samples', 'shots')}, f, ensure_ascii=False, indent=1)
def _stop(msg):
    S['done'] = True
    _save()
    unreal.unregister_slate_post_tick_callback(S['h'])
    _L('stop:', msg)
def _vis(wd):
    try:
        return str(wd.get_visibility()).split('.')[-1]
    except Exception as e:
        return 'err'
def _state(p, b):
    r = {}
    try:
        comp = b.get_component_by_class(unreal.WidgetComponent)
        uw = comp.get_user_widget_object() if comp else None
        if uw is not None:
            r['line'] = str(uw.get_editor_property('LineText').get_text())
            r['bub'] = _vis(uw.get_editor_property('BubbleRoot'))
        else:
            r['line'] = None
    except Exception as e:
        r['bub_err'] = str(e)[:120]
    try:
        sw = p.get_editor_property('SubtitleWidget')
        tb = sw.get_editor_property('TimeBar')
        r['bar'] = round(tb.get_editor_property('percent'), 3)
        r['barvis'] = _vis(sw.get_editor_property('TimeBarBox'))
        r['card'] = _vis(sw.get_editor_property('ActionCard'))
        r['cnt'] = _vis(sw.get_editor_property('CountdownImage'))
        r['sub'] = _vis(sw.get_editor_property('SubtitleBox'))
    except Exception as e:
        r['bar_err'] = str(e)[:120]
    return r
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
        if p is None or b is None or gm is None:
            return
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage')
            S['begun'] = True
            _L('BeginMainStage')
            return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now
                    S['next_hip'] = now + 2.5
                    _L('warm-up started')
                if S['hips_sent'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle')
                    S['hips_sent'] += 1
                    S['next_hip'] = now + 1.6
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now
                _L('run started')
            if now - S['t0'] > 45 and S['run_t'] is None:
                _stop('run did not start')
            return
        t = now - S['run_t']
        active = p.get_editor_property('ChallengeActive')
        act = str(p.get_editor_property('ChallengeAction'))
        if active and not S['was_active']:
            S['n'] += 1
            ev = {'n': S['n'], 'action': act, 't_fire': round(t, 2), 'sent': []}
            S['events'].append(ev)
            S['cur'] = ev
            if S['n'] != FAIL_ON:
                if act == 'squat':
                    S['queue'] += [(now + 1.6, '/jelly/squatdown', 1), (now + 1.9, '/jelly/squatup', 1)]
                elif act.startswith('stretch'):
                    S['queue'] += [(now + 1.0, '/jelly/stretch', 1 if act == 'stretch_right' else -1)]
                elif act.startswith('jumpsquat'):
                    S['queue'] += [(now + 1.0, '/jelly/squatdown', 1), (now + 1.3, '/jelly/squatup', 1), (now + 1.45, '/jelly/jumpsquat', 1)]
            for dt_, name in SHOTS.get(S['n'], []):
                S['queue'].append((now + dt_, 'SHOT', name))
            _L('FIRE', S['n'], act, 't=%.2f' % t)
        if (not active) and S['was_active'] and S['cur'] is not None:
            S['cur']['success'] = bool(p.get_editor_property('ChallengeSuccess'))
            S['cur']['gauge'] = p.get_editor_property('WindGauge')
            S['cur']['t_end'] = round(t, 2)
            _L('END', S['cur']['n'], S['cur']['action'], 'success=%s gauge=%s' % (S['cur']['success'], S['cur']['gauge']))
        S['was_active'] = active
        for item in list(S['queue']):
            if now >= item[0]:
                S['queue'].remove(item)
                if item[1] == 'SHOT':
                    _safe_shot(w)
                    S['shots'].append([item[2], round(t, 2), _state(p, b)])
                    _L('shot', item[2], 't=%.2f' % t)
                else:
                    osc(item[1], item[2])
                    if S['cur'] is not None:
                        S['cur']['sent'].append(item[1].split('/')[-1])
        if now - S['last_s'] >= 0.1 and S['n'] > 0:
            S['last_s'] = now
            st = _state(p, b)
            st['t'] = round(t, 2)
            st['n'] = S['n']
            st['active'] = bool(active)
            S['samples'].append(st)
        if S['n'] >= STOP_AFTER and not active and not S['queue']:
            _stop('done %d challenges' % S['n'])
        elif t > 70:
            _stop('time limit')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
