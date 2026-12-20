# pie_boss_intro_test.py - PIE check of the boss intro (stage 3) (2026-11-17, HANDOFF.md 14-11)
# How: StartPIE on L_MainStage (throttle off), then editor python. Log 'CLAUDE| ID', result Saved/ClaudeSurvey/s3/intro_driver.json,
#      8 x 'shot showui' -> Saved/Screenshots/WindowsEditor/ (mask the camera preview panel before sharing).
# Normal (11/17): stage end player x ~49461 -> view target Cam_Boss (CameraActor_2) -> bunny walks to x 50650 by ~2.9 s, mesh yaw 180
#   -> drone unhidden ~7.4 s -> home (52350, 0, 850) ~8.3 s, IntroState 6 -> eye 0 -> 1 by ~9.1 s -> TurnYaw back to 90 after TurnToFront
#   -> bunny x 50629 after PlayScared -> Phase 1 at ~15.5 s, no errors.
# BeginMainStage -> hipcircle x5 -> run starts -> teleport player + bunny to X 47500 -> MainStageEnd
# -> BP_BossArena.StartIntro. Samples bunny / drone / camera every 0.1 s and takes 'shot showui' at key beats.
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
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s3'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/intro_driver.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| ID ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'end_t': None, 'done': False, 'samples': [], 'shots': [], 'queue': [], 'last_s': 0.0, 'unhide_t': None, 'phase_t': None, 'events': []}
def _save():
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({k: S[k] for k in ('samples', 'shots', 'events')}, f, ensure_ascii=False, indent=1)
def _stop(msg):
    S['done'] = True
    _save()
    unreal.unregister_slate_post_tick_callback(S['h'])
    _L('stop:', msg)
def _ev(t, msg):
    S['events'].append([round(t, 2), msg])
    _L('event t=%.2f %s' % (t, msg))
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
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        if p is None or b is None or gm is None:
            return
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage')
            S['begun'] = True
            _L('BeginMainStage arena', ar is not None, 'drone', d is not None)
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
        run = bool(gm.get_editor_property('RunStarted'))
        if S['end_t'] is None:
            if not run:
                S['end_t'] = now
                S['queue'] += [(now + 1.2, 'a_blend'), (now + 4.6, 'b_line1'), (now + 6.9, 'c_line2')]
                _L('stage end player x=%.0f bunny x=%.0f' % (p.get_actor_location().x, b.get_actor_location().x))
            elif now - S['tp_t'] > 20:
                _stop('stage end not reached')
            return
        t = now - S['end_t']
        dhid = bool(d.get_editor_property('hidden')) if d else None
        if d and S['unhide_t'] is None and not dhid:
            S['unhide_t'] = now
            _ev(t, 'drone unhidden')
            u = now
            S['queue'] += [(u + 0.35, 'd_swoop'), (u + 1.0, 'e_arrive'), (u + 2.6, 'f_talk'), (u + 4.5, 'g_scream'), (u + 6.3, 'h_final')]
        ph = ar.get_editor_property('Phase') if ar else None
        if ph == 1 and S['phase_t'] is None:
            S['phase_t'] = now
            _ev(t, 'phase 1')
        for item in list(S['queue']):
            if now >= item[0]:
                S['queue'].remove(item)
                _safe_shot(w)
                S['shots'].append([item[1], round(t, 2)])
                _L('shot', item[1], 't=%.2f' % t)
        if now - S['last_s'] >= 0.1:
            S['last_s'] = now
            dl = d.get_actor_location() if d else None
            dr = d.get_actor_rotation() if d else None
            sk = b.get_component_by_class(unreal.SkeletalMeshComponent)
            pc = unreal.GameplayStatics.get_player_controller(w, 0)
            vt = pc.get_view_target() if pc else None
            bl = b.get_actor_location()
            S['samples'].append({'t': round(t, 2), 'px': round(p.get_actor_location().x),
                                 'b': [round(bl.x), round(bl.y), round(bl.z)], 'byaw': round(sk.get_editor_property('relative_rotation').yaw, 1),
                                 'bspd': round(b.get_editor_property('RunSpeed')), 'turn': round(b.get_editor_property('TurnYaw')),
                                 'd': [round(dl.x), round(dl.y), round(dl.z)] if dl else None,
                                 'dr': [round(dr.pitch, 1), round(dr.yaw, 1), round(dr.roll, 1)] if dr else None,
                                 'dhid': dhid, 'st': d.get_editor_property('IntroState') if d else None,
                                 'eye': round(d.get_editor_property('EyeGlowNow'), 2) if d else None,
                                 'vt': vt.get_name() if vt else None, 'ph': ph,
                                 'is': bool(ar.get_editor_property('IntroStarted')) if ar else None})
        if S['phase_t'] is not None and now - S['phase_t'] > 0.8 and not S['queue']:
            _stop('intro done')
        elif t > 30:
            _stop('time limit')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
