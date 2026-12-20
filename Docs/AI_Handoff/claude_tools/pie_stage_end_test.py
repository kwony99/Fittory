# pie_stage_end_test.py - PIE check of the stage end with the boss arena (2026-11-17, HANDOFF.md 14-10)
# How: StartPIE on L_MainStage, then editor python. Log 'CLAUDE| ED', result Saved/ClaudeSurvey/arena/end_driver.json
# Normal (11/17): stage end at player x ~49461, drone IntroState 1..6 from its home (52350, 0, 850), no errors.
# Since stage 3 (BP_BossArena in the level) MainStageEnd runs BP_BossArena.StartIntro instead of BossIntro:
#   the drone stays IntroState 0 until it flies in through the window, then 6 (no 1..5). Full check: pie_boss_intro_test.py
# BeginMainStage -> hipcircle x5 -> run starts -> teleport player + bunny to X 47500 (after the last trigger)
# -> they run into BP_MainStageEndZone -> MainStageEnd -> BossIntro. Logs drone IntroState / position, takes 'shot showui'.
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
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/arena'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/end_driver.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| ED ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'end_t': None, 'done': False, 'samples': [], 'shots': [], 'queue': [], 'last_s': 0.0, 'intro_done_t': None}
def _save():
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({k: S[k] for k in ('samples', 'shots')}, f, ensure_ascii=False, indent=1)
def _stop(msg):
    S['done'] = True
    _save()
    unreal.unregister_slate_post_tick_callback(S['h'])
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
        d = one('/Game/_Jelly/Blueprints/BP_Drone.BP_Drone_C')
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
        if S['tp_t'] is None and now - S['run_t'] > 1.0:
            pl = p.get_actor_location()
            bl = b.get_actor_location()
            off = bl.x - pl.x
            p.set_actor_location(unreal.Vector(47500.0, 0.0, pl.z), False, True)
            b.set_actor_location(unreal.Vector(47500.0 + off, 0.0, bl.z), False, True)
            S['tp_t'] = now
            _L('teleported player', round(p.get_actor_location().x), 'bunny', round(b.get_actor_location().x), 'off', round(off))
            return
        if S['tp_t'] is None:
            return
        t = now - S['tp_t']
        run = bool(gm.get_editor_property('RunStarted'))
        st = d.get_editor_property('IntroState') if d else None
        if S['end_t'] is None and not run:
            S['end_t'] = now
            S['queue'] += [(now + 0.3, 'end_0'), (now + 1.6, 'end_1'), (now + 3.0, 'end_2'), (now + 5.0, 'end_3')]
            _L('stage end at t=%.2f player x=%.0f bunny x=%.0f' % (t, p.get_actor_location().x, b.get_actor_location().x))
        for item in list(S['queue']):
            if now >= item[0]:
                S['queue'].remove(item)
                _safe_shot(w)
                S['shots'].append([item[1], round(t, 2)])
                _L('shot', item[1], 't=%.2f' % t)
        if now - S['last_s'] >= 0.1:
            S['last_s'] = now
            dl = d.get_actor_location() if d else None
            S['samples'].append({'t': round(t, 2), 'run': run, 'px': round(p.get_actor_location().x), 'bx': round(b.get_actor_location().x),
                                 'bz': round(b.get_actor_location().z), 'st': st,
                                 'd': [round(dl.x), round(dl.y), round(dl.z)] if dl else None,
                                 'dhid': bool(d.is_hidden_ed()) if d else None})
        if st == 6 and S['intro_done_t'] is None:
            S['intro_done_t'] = now
        if S['intro_done_t'] is not None and now - S['intro_done_t'] > 1.5 and not S['queue']:
            _stop('intro done')
        elif t > 30:
            _stop('time limit')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
