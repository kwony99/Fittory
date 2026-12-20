# pie_trackok_test.py - PIE check: calibration done (TrackOk) must not hide the whole HUD (2026-11-18, HANDOFF.md 14-12 end)
# How: StartPIE on L_MainStage (throttle off), then editor python. Log 'CLAUDE| HL', result Saved/ClaudeSurvey/cam/hideline_test.json,
#      4 x 'shot showui'. Only the camera image (CameraPanel.CameraView) is set to opacity 0, so the panel frame stays visible.
# Steps: BeginMainStage -> warm-up -> TrackLost (subtitle on) -> TrackOk (subtitle fades, HUD stays) -> same through OSC.
# Normal (11/18 afternoon, after the fix): HUD root SELF_HIT_TEST_INVISIBLE the whole time, CameraPanel HIT_TEST_INVISIBLE,
#   WindGauge SELF_HIT_TEST_INVISIBLE, ExercisePanel COLLAPSED. TrackLost -> SubAlpha 0 -> 1 in ~0.1 s with '몸 전체가 보이게 뒤로 물러나 줘!',
#   TrackOk -> SubAlpha 1 -> 0 in ~0.1 s and the HUD stays. Same through OSC /jelly/tracklost and /jelly/trackok.
#   Before the fix the HUD root became HIDDEN after TrackOk (camera preview and wind gauge gone).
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
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/cam'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/hideline_test.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| HL ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'steps': set(), 'done': False, 'queue': [], 'shots': [],
     'states': [], 'last': None, 'checks': {}, 'privacy': None}
def _vis(wd):
    try:
        return str(wd.get_visibility()).split('.')[-1].split(':')[0] if wd else None
    except Exception as e:
        return 'ERR ' + str(e)
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({k: S[k] for k in ('shots', 'states', 'checks', 'privacy')}, f, ensure_ascii=False, indent=1)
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
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        if p is None or gm is None:
            return
        sw = p.get_editor_property('SubtitleWidget')
        if sw is None:
            return
        cp = sw.get_editor_property('CameraPanel')
        # privacy: hide only the camera image, keep the panel frame
        try:
            cv = cp.get_editor_property('CameraView')
            cv.set_render_opacity(0.0)
            if S['privacy'] is None:
                S['privacy'] = 'CameraView opacity 0'
        except Exception:
            cp.set_render_opacity(0.0)
            if S['privacy'] is None:
                S['privacy'] = 'CameraPanel opacity 0 (fallback)'
        t = round(now - S['t0'], 2)
        st = (_vis(sw), _vis(cp), _vis(sw.get_editor_property('WindGauge')), _vis(sw.get_editor_property('ExercisePanel')),
              round(sw.get_editor_property('SubAlpha'), 1), str(sw.get_editor_property('SubtitleText').get_text())[:30])
        if st != S['last']:
            S['last'] = st
            S['states'].append([t] + list(st))
            _L('t=%.2f hud=%s cam=%s gauge=%s ex=%s alpha=%s text=%s' % ((t,) + st))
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
        if S['warm_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                S['warm_t'] = now
                S['queue'].append((now + 1.2, 'a_warm'))
            elif now - S['t0'] > 20:
                _stop('warm-up did not start')
            return
        e = now - S['warm_t']
        def step(name, at, fn):
            if name not in S['steps'] and e >= at:
                S['steps'].add(name)
                fn()
                _L('step', name)
        step('lost1', 6.0, lambda: p.call_method('TrackLost'))
        step('shot_lost1', 6.8, lambda: S['queue'].append((now, 'b_lost')))
        step('ok1', 8.0, lambda: p.call_method('TrackOk'))
        step('chk1', 8.6, lambda: S['checks'].update({'after_TrackOk': list(st)}))
        step('shot_ok1', 8.8, lambda: S['queue'].append((now, 'c_ok')))
        step('lost2', 10.0, lambda: osc('/jelly/tracklost'))
        step('chk_lost2', 10.8, lambda: S['checks'].update({'after_osc_tracklost': list(st)}))
        step('ok2', 12.0, lambda: osc('/jelly/trackok'))
        step('chk2', 12.6, lambda: S['checks'].update({'after_osc_trackok': list(st)}))
        step('shot_ok2', 12.8, lambda: S['queue'].append((now, 'd_osc_ok')))
        if e > 14.0 and not S['queue']:
            _stop('done')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
