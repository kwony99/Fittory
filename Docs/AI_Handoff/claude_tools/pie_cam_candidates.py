# pie_cam_candidates.py - PIE: try boss camera candidates in every lane (2026-11-18, HANDOFF.md 14-15)
# Runtime only: moves BP_BossArena.BossCam during Play, the level is NOT changed.
# How: StartPIE on L_MainStage (throttle off), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_cam_candidates.py',encoding='utf-8').read())
# Flow: BeginMainStage -> fake hipcircle x5 -> run -> DebugJumpToBoss -> boss intro -> BossActive ->
#   for each lane (right, center, left): OSC stretch -> 1.4 s -> for each candidate: move BossCam -> 0.5 s -> shot showui.
# Edit CANDS: (name, (x, y, z)). Yaw stays 0, pitch looks at (bunny.x + 900, cam.y, bunny.z + 190).
# Result: Saved/ClaudeSurvey/s4/cam_try2.json (shot order: lane by lane, candidates in CANDS order),
#   pictures in Saved/Screenshots/WindowsEditor/. Log lines CLAUDE| CT2. The webcam picture is made transparent.
# 11/18: E2 (49850, 110, 620) pitch -2.9 was chosen -> move_cam_boss.py put it in the level.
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
OUTP = OUTD + '/cam_try2.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| CT2 ' + ' '.join(str(x) for x in a))
# (name, (x, y, z)) - yaw stays 0, pitch aims at (bunny.x + 900, cam.y, bunny.z + 190)
CANDS = [('A', (49650.0, 0.0, 760.0)), ('D', (49750.0, 80.0, 720.0)), ('E', (49850.0, 110.0, 690.0)), ('E2', (49850.0, 110.0, 620.0))]
LANES = [('right', 1), ('center', -1), ('left', -1)]
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'boss_t': None, 'done': False, 'plan': [], 'shots': [], 'info': {}}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'shots': S['shots'], 'info': S['info'], 'msg': msg}, f, ensure_ascii=False, indent=1)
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
        if S['boss_t'] is None:
            if gm.get_editor_property('BossActive'):
                S['boss_t'] = now
                cam = ar.get_editor_property('BossCam')
                bl = b.get_actor_location()
                S['info'] = {'cam_loc': [cam.get_actor_location().x, cam.get_actor_location().y, cam.get_actor_location().z],
                             'cam_rot': [cam.get_actor_rotation().pitch, cam.get_actor_rotation().yaw],
                             'bunny': [bl.x, bl.y, bl.z]}
                _L('info', json.dumps(S['info']))
                t = now + 0.5
                for lane, d in LANES:
                    S['plan'].append((t, 'osc', lane, d, None))
                    t += 1.4
                    for name, pos in CANDS:
                        tgt = unreal.Vector(bl.x + 900.0, pos[1], bl.z + 190.0)
                        S['plan'].append((t, 'cam', name, pos, tgt))
                        S['plan'].append((t + 0.5, 'shot', name + '_' + lane, None, None))
                        t += 1.0
                S['plan'].append((t + 0.5, 'end', '', None, None))
            elif now - S['tp_t'] > 45:
                _stop('boss input never turned on')
            return
        cam = ar.get_editor_property('BossCam')
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name, pos, tgt = item[1], item[2], item[3], item[4]
            if kind == 'cam':
                loc = unreal.Vector(pos[0], pos[1], pos[2])
                rot = unreal.MathLibrary.find_look_at_rotation(loc, tgt)
                cam.set_actor_location_and_rotation(loc, rot, False, True)
                _L('cam', name, loc, rot)
                S['info']['cand_' + name] = [pos[0], pos[1], pos[2], round(rot.pitch, 2), round(rot.yaw, 2)]
            elif kind == 'shot':
                _safe_shot(w)
                S['shots'].append([name, round(now - S['t0'], 2), round(b.get_actor_location().y)])
                _L('shot', name)
            elif kind == 'osc':
                osc('/jelly/stretch', pos)
                _L('osc stretch', pos)
            elif kind == 'end':
                _stop('done')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
