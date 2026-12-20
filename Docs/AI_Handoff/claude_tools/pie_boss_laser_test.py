# pie_boss_laser_test.py - PIE auto test for the drone laser attack (2026-11-20, HANDOFF.md 14-20)
# How: StartPIE on L_MainStage (throttle off: Default__EditorPerformanceSettings bThrottleCPUWhenNotForeground false), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss_laser_test.py',encoding='utf-8').read())
#   It stops by itself; then StopPIE and throttle back to true.
# Flow: BeginMainStage -> warmup (hipcircle x5) -> run -> DebugJumpToBoss -> intro -> wind 1 (squat 0.35 s and hold = success)
#   -> NextAttack (AttackCount 1 = odd) -> StartLaser, 3 shots:
#      shot 1: do nothing                          -> hit (LaserHits 1, wind-up -1, Boss_Hit_V3)
#      shot 2: /jelly/stretch +1 0.5 s after the red floor shows -> the bunny hops to a side lane -> miss
#      shot 3: /jelly/stretch -1 0.6 s after the red floor shows -> back to the middle lane      -> miss
#   -> LaserEnd (ShowResult fail) -> NextAttack (AttackCount 2 = even) -> StartWind (wind 2) -> stop.
# Result: Saved/ClaudeSurvey/s6/boss_laser_test.json, log lines 'CLAUDE| BLZ'. The webcam picture is made transparent.
# Pictures: 'shot showui' -> Saved/Screenshots/WindowsEditor/ (only when the editor window is on screen, not minimized).
#   With USE_CAP = True also a SceneCaptureComponent2D (new_object, not registered) that follows the player camera
#   -> Saved/ClaudeSurvey/s6/caps/NN_name.png (3D only, no UI; works while the editor is minimized).
# STOP_AFTER = 'l0_start': stop 0.5 s after that picture (quick look at one moment).
# USE_CAP = True: also save SceneCapture pictures (use it when the editor window is minimized; default False).
# DODGE_TRY = True (default False): shot 3 calls BossStretch(-1) from here and right after plays Boss_DodgeLeft/Right_V3 (rate 1.5) instead of the hop,
#   to compare it with the hop of shot 2 (pictures *_hop* / *_dodge*). Nothing is saved.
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
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s6'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/boss_laser_test.json'
CAPD = OUTD + '/caps'
os.makedirs(CAPD, exist_ok=True)
try:
    DODGE_TRY
except NameError:
    DODGE_TRY = False
try:
    USE_CAP
except NameError:
    USE_CAP = False
try:
    STOP_AFTER
except NameError:
    STOP_AFTER = ''
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| BLZ ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'shots': [], 'events': [], 'log': [], 'last': {}, 'wins': 0, 'laser_off_t': None,
     'cap': None, 'cap_c': None, 'rt': None, 'cap_n': 0, 'cap_owned': False, 'caps': []}
def cap_setup(w, ar):
    if S['cap_c'] is not None:
        return
    S['rt'] = unreal.RenderingLibrary.create_render_target2d(w, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
    c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=ar)
    c.set_editor_property('texture_target', S['rt'])
    c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    c.set_editor_property('capture_every_frame', False)
    c.set_editor_property('capture_on_movement', False)
    c.set_editor_property('always_persist_rendering_state', True)
    S['cap_c'] = c
    _L('cap comp', c.get_name())
def cap_follow(w):
    pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
    if pcm is None or S['cap_c'] is None:
        return
    S['cap_c'].set_world_location_and_rotation(pcm.get_camera_location(), pcm.get_camera_rotation(), False, True)
    S['cap_c'].set_editor_property('fov_angle', pcm.get_fov_angle())
    S['cap_c'].capture_scene()
def cap_save(w, name):
    if S['rt'] is None:
        return
    S['cap_n'] += 1
    fn = '%02d_%s.png' % (S['cap_n'], name)
    unreal.RenderingLibrary.export_render_target(w, S['rt'], CAPD, fn)
    S['caps'].append(fn)
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    S['cap_c'] = None
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'shots': S['shots'], 'events': S['events'], 'log': S['log'], 'caps': S['caps']}, f, ensure_ascii=False)
    _L('stop:', msg, 'shots', len(S['shots']), 'events', len(S['events']))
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
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def r3(r):
    return [round(r.roll, 1), round(r.pitch, 1), round(r.yaw, 1)]
def edge(key, val):
    old = S['last'].get(key)
    S['last'][key] = val
    return old, val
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
        if USE_CAP:
            cap_setup(w, ar)
            cap_follow(w)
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
        if now - S['tp_t'] > 200:
            _stop('timeout')
            return
        won = ar.get_editor_property('WindOn')
        wcount = ar.get_editor_property('WindCount')
        wins = ar.get_editor_property('WindWins')
        lon = ar.get_editor_property('LaserOn')
        shot = ar.get_editor_property('LaserShot')
        blink = ar.get_editor_property('LaserBlinkN')
        hits = ar.get_editor_property('LaserHits')
        llane = ar.get_editor_property('LaserLane')
        acount = ar.get_editor_property('AttackCount')
        beam = ar.get_editor_property('LaserBeam')
        warn = ar.get_editor_property('LaserWarn')
        dr = ar.get_editor_property('Drone')
        if dr is None:
            return
        bvis = bool(beam.is_visible())
        wvis = bool(warn.is_visible())
        eye = round(dr.get_editor_property('EyeGlowNow'), 2)
        an, pos, rate = anim_state(b)
        bl = b.get_actor_location()
        blane = b.get_editor_property('CurrentLane')
        gauge = p.get_editor_property('WindGauge')
        o, n = edge('anim', an)
        if o != n:
            S['events'].append([t, 'anim', an, round(pos, 2), round(rate, 2), v3(bl)])
        o, n = edge('acount', acount)
        if o is not None and o != n:
            S['events'].append([t, 'attack_count', o, n])
        o, n = edge('lane', blane)
        if o is not None and o != n:
            S['events'].append([t, 'bunny_lane', o, n, v3(bl)])
        o, n = edge('won', bool(won))
        if n and not o:
            S['events'].append([t, 'wind_on', wcount, acount, v3(bl)])
            if wcount == 1:
                plan(now + 0.35, 'osc', 'squatdown')
            elif wcount >= 2 and S['laser_off_t'] is not None:
                plan(now + 0.4, 'shot', 'w2_start')
                plan(now + 0.9, 'end', '')
        if wins > S['wins']:
            S['wins'] = wins
            S['events'].append([t, 'wind_win', wcount])
            plan(now + 0.6, 'osc', 'squatup')
        o, n = edge('lon', bool(lon))
        if n and not o:
            S['events'].append([t, 'laser_on', acount, v3(dr.get_actor_location())])
            plan(now + 0.8, 'shot', 'l0_start')
        if o and not n:
            S['events'].append([t, 'laser_off', hits, gauge])
            S['laser_off_t'] = now
            plan(now + 1.4, 'shot', 'l_result')
        o, n = edge('shot', shot)
        if o is not None and o != n and n > 0:
            S['events'].append([t, 'shot_start', n, 'llane', llane, 'blane', blane, v3(bl)])
        o, n = edge('wvis', wvis)
        if n and not o:
            S['events'].append([t, 'warn_on', shot, v3(warn.get_world_location()), v3(warn.get_editor_property('relative_scale3d')), 'llane', llane, 'blane', blane])
            if shot == 1:
                plan(now + 0.7, 'shot', 'l1_warn')
            elif shot == 2:
                plan(now + 0.5, 'stretch', '1')
                plan(now + 0.85, 'shot', 'l2_hop_a')
                plan(now + 1.2, 'shot', 'l2_hop_b')
                plan(now + 1.55, 'shot', 'l2_hop_c')
            elif shot == 3:
                plan(now + 0.3, 'shot', 'l3_warn')
                if DODGE_TRY:
                    plan(now + 0.6, 'trydodge', '-1')
                    plan(now + 0.65, 'shot', 'l3_dodge_a')
                    plan(now + 1.0, 'shot', 'l3_dodge_b')
                    plan(now + 1.35, 'shot', 'l3_dodge_c')
                else:
                    plan(now + 0.6, 'stretch', '-1')
        if o and not n:
            S['events'].append([t, 'warn_off', shot])
        o, n = edge('bvis', bvis)
        if n and not o:
            S['events'].append([t, 'beam_on', shot, v3(beam.get_world_location()), r3(beam.get_world_rotation()), v3(beam.get_editor_property('relative_scale3d')),
                                'drone', v3(dr.get_actor_location()), r3(dr.get_actor_rotation()), 'llane', llane, 'blane', blane, 'by', round(bl.y, 1), 'hits', hits, 'gauge', gauge])
            plan(now + 0.05, 'shot', 'l%d_fire' % shot)
        if o and not n:
            S['events'].append([t, 'beam_off', shot, 'hits', hits, 'gauge', gauge])
        o, n = edge('blink', blink)
        if o is not None and o != n and shot == 1 and n in (1, 2):
            plan(now + 0.03, 'shot', 'l1_blink%d_%s' % (n, 'off' if n == 1 else 'on'))
        o, n = edge('hits', hits)
        if o is not None and o != n:
            S['events'].append([t, 'hit', n, 'gauge', gauge, 'anim', an])
            plan(now + 0.6, 'shot', 'l%d_hitpose' % shot)
        if lon or S['last'].get('bvis'):
            S['log'].append([t, shot, blink, eye, hits, llane, blane, round(bl.y, 1), an[:12], round(pos, 2), int(bvis), int(wvis), gauge,
                             int(ar.get_editor_property('Dodging')), r3(dr.get_actor_rotation())[2]])
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name = item[1], item[2]
            if kind == 'shot':
                _safe_shot(w)
                if USE_CAP:
                    cap_save(w, name)
                S['shots'].append([name, t, an, round(pos, 2), v3(bl), blane, shot, hits, gauge, int(bvis), int(wvis)])
                _L('shot', name, an, round(pos, 2), 'lane', blane, 'hits', hits)
                if STOP_AFTER and name == STOP_AFTER:
                    plan(now + 0.5, 'end', '')
            elif kind == 'osc':
                osc('/jelly/' + name, 1)
                S['events'].append([t, 'osc', name])
            elif kind == 'stretch':
                osc('/jelly/stretch', int(name))
                S['events'].append([t, 'osc_stretch', int(name), 'blane', blane])
            elif kind == 'trydodge':
                d = int(name)
                ar.call_method('BossStretch', (d,))
                m = b.get_editor_property('SkeletalMesh')
                fwd = m.get_forward_vector()
                side = 'Left' if fwd.y * d > 0 else 'Right'
                an2 = unreal.load_asset('/Game/_SourceArt/bunny_v3/Anims/Boss_Dodge%s_V3' % side)
                m.play_animation(an2, False)
                m.set_play_rate(1.5)
                S['events'].append([t, 'trydodge', d, side, v3(fwd), 'blane', b.get_editor_property('CurrentLane')])
            elif kind == 'end':
                _stop('done')
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
