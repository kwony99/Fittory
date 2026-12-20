# pie_boss_part_test.py - PIE auto test for boss step 4-4: box -> part -> pickup -> throw -> stun (2026-11-22, HANDOFF.md 14-21)
# How: StartPIE on L_MainStage (throttle off: Default__EditorPerformanceSettings bThrottleCPUWhenNotForeground false), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss_part_test.py',encoding='utf-8').read())
#   It stops by itself; then StopPIE and throttle back to true.
# Flow: BeginMainStage -> warmup (hipcircle x5) -> run -> DebugJumpToBoss -> intro -> wind 1 (squat and hold)
#   -> laser 1 (shot 1 hit, shot 2 hop +1, shot 3 hop -1) -> LaserEnd -> /jelly/stretch +1 (bunny to the right lane)
#   -> StartBoxBurst (left front box) -> part lands in the middle lane -> card "부품 줍기!" -> stretch -1 -> pickup -> item slot
#   -> card "부품 던지기!" -> /jelly/jumpsquat -> throw -> hit -> drone dizzy at StunPos with stars 10 s -> StunEnd -> NextAttack
#   -> wind 2 -> laser 2 -> box 2 (right front box) -> pickup in the middle lane -> no throw -> 8 s -> ThrowFail -> NextAttack -> wind 3 -> stop.
#   FAST = True: the same flow, but it stops when the drone is back home after the first stun (wind 1 + laser 1 + box 1, about 100 s).
#   (InputOn cannot be switched from Python - it is not instance-editable - so the wind/laser before the box always run.)
# Result: Saved/ClaudeSurvey/b44/part_test.json, log lines 'CLAUDE| BPA'. The webcam picture is made transparent.
# Pictures: 'shot showui' -> Saved/Screenshots/WindowsEditor/ (only when the editor window is on screen, not minimized).
#   USE_CAP = True: also SceneCapture pictures (3D only) -> Saved/ClaudeSurvey/b44/caps/NN_name.png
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
OUTD = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/') + 'Saved/ClaudeSurvey/b44'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/part_test.json'
CAPD = OUTD + '/caps'
os.makedirs(CAPD, exist_ok=True)
try:
    FAST
except NameError:
    FAST = False
try:
    USE_CAP
except NameError:
    USE_CAP = False
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| BPA ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'shots': [], 'events': [], 'plog': [], 'slog': [], 'last': {}, 'wins': 0, 'lasers': 0,
     'box': 0, 'next_plog': 0.0, 'next_slog': 0.0,
     'cap_c': None, 'rt': None, 'cap_n': 0, 'caps': []}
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
        json.dump({'msg': msg, 'fast': FAST, 'shots': S['shots'], 'events': S['events'], 'plog': S['plog'], 'slog': S['slog'], 'caps': S['caps']}, f, ensure_ascii=False)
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
def item_state(ar):
    iw = ar.get_editor_property('ItemWidget')
    if iw is None:
        return 'none'
    try:
        ir = iw.get_editor_property('ItemRoot')
        return '%s/%s' % (str(ir.get_visibility()).split('.')[-1], round(ir.get_editor_property('render_transform').scale.x, 2))
    except Exception as ex:
        return 'ERR ' + str(ex)[:40]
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
        if now - S['tp_t'] > (150 if FAST else 300):
            _stop('timeout')
            return
        dr = ar.get_editor_property('Drone')
        if dr is None:
            return
        phase = ar.get_editor_property('Phase')
        won = ar.get_editor_property('WindOn')
        wcount = ar.get_editor_property('WindCount')
        wins = ar.get_editor_property('WindWins')
        lon = ar.get_editor_property('LaserOn')
        shot = ar.get_editor_property('LaserShot')
        acount = ar.get_editor_property('AttackCount')
        pm = ar.get_editor_property('PartMode')
        picking = ar.get_editor_property('Picking')
        throwing = ar.get_editor_property('Throwing')
        ready = ar.get_editor_property('ThrowReady')
        stun = ar.get_editor_property('StunMode')
        hits = ar.get_editor_property('ThrowHits')
        fails = ar.get_editor_property('ThrowFails')
        pcount = ar.get_editor_property('PartCount')
        inp = ar.get_editor_property('InputOn')
        part = ar.get_editor_property('PartMesh')
        beam = ar.get_editor_property('LaserBeam')
        star = ar.get_editor_property('Star0')
        bvis = bool(beam.is_visible())
        pvis = bool(part.is_visible())
        an, pos, rate = anim_state(b)
        bl = b.get_actor_location()
        blane = b.get_editor_property('CurrentLane')
        gauge = p.get_editor_property('WindGauge')
        # ---- edges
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
            plan(now + 0.35, 'osc', 'squatdown')
            if S['box'] >= 2 and fails >= 1:
                plan(now + 1.0, 'shot', 'w3_start')
                plan(now + 1.5, 'end', '')
        if wins > S['wins']:
            S['wins'] = wins
            S['events'].append([t, 'wind_win', wcount])
            plan(now + 0.6, 'osc', 'squatup')
        o, n = edge('lon', bool(lon))
        if n and not o:
            S['lasers'] += 1
            S['events'].append([t, 'laser_on', S['lasers'], acount])
        if o and not n:
            S['events'].append([t, 'laser_off', S['lasers'], 'gauge', gauge, 'blane', blane])
            S['box'] += 1
            if S['box'] == 1:
                plan(now + 0.6, 'stretch', '1')     # bunny to the right lane -> the part lands away from it
        o, n = edge('shot', shot)
        if o is not None and o != n and n > 0:
            S['events'].append([t, 'laser_shot', n, 'blane', blane])
            if n == 2:
                plan(now + 0.35 + 0.84 + 0.5, 'stretch', '1')
            elif n == 3:
                plan(now + 0.35 + 0.84 + 0.6, 'stretch', '-1')
        o, n = edge('bvis', bvis)
        if n and not o and not lon:
            S['events'].append([t, 'box_beam_on', 'box', S['box'], v3(beam.get_world_location()), 'drone', v3(dr.get_actor_location()), r3(dr.get_actor_rotation()),
                                'curbox', str(ar.get_editor_property('CurBox').get_name()) if ar.get_editor_property('CurBox') else None, 'pcount', pcount])
            plan(now + 0.04, 'shot', 'b%d_burst' % S['box'])
            plan(now + 0.25, 'shot', 'b%d_burst2' % S['box'])
        o, n = edge('pm', pm)
        if o is not None and o != n:
            S['events'].append([t, 'part_mode', o, n, v3(part.get_world_location()), 'vis', pvis, 'blane', blane, 'anim', an])
            k = S['box']
            if n == 1:
                plan(now + 0.5, 'shot', 'b%d_fly' % k)
            elif n == 2:
                plan(now + 0.6, 'shot', 'b%d_floor' % k)
                if k == 1 and blane != 0:
                    plan(now + 2.2, 'stretch', '-1')
            elif n == 4:
                pass
            elif n == 5:
                plan(now + 0.12, 'shot', 'b%d_throw' % k)
                plan(now + 0.35, 'shot', 'b%d_throw2' % k)
            elif n == 6:
                plan(now + 0.05, 'shot', 'b%d_hit' % k)
        o, n = edge('picking', bool(picking))
        if n and not o:
            S['events'].append([t, 'picking', 'blane', blane, v3(bl), v3(part.get_world_location())])
            plan(now + 0.65, 'shot', 'b%d_pick' % S['box'])
            plan(now + 1.25, 'shot', 'b%d_got' % S['box'])
        o, n = edge('ready', bool(ready))
        if n and not o:
            S['events'].append([t, 'throw_ready', S['box'], item_state(ar)])
            plan(now + 0.9, 'shot', 'b%d_throwcard' % S['box'])
            if S['box'] == 1:
                plan(now + 1.8, 'osc', 'jumpsquat')
        if o and not n:
            S['events'].append([t, 'throw_ready_off', round(ar.get_editor_property('ThrowT'), 2)])
        o, n = edge('throwing', bool(throwing))
        if o != n and o is not None:
            S['events'].append([t, 'throwing', n, an, round(pos, 2)])
        o, n = edge('stun', stun)
        if o is not None and o != n:
            S['events'].append([t, 'stun_mode', o, n, v3(dr.get_actor_location()), r3(dr.get_actor_rotation()), 'eye', round(dr.get_editor_property('EyeGlowNow'), 2),
                                'rotor', round(dr.get_editor_property('RotorBoost'), 2), 'star0', v3(star.get_world_location()), bool(star.is_visible())])
            if n == 2:
                plan(now + 0.1, 'shot', 'b%d_stun0' % S['box'])
                plan(now + 3.0, 'shot', 'b%d_stun' % S['box'])
                plan(now + 6.5, 'shot', 'b%d_stun2' % S['box'])
            elif n == 3:
                plan(now + 0.8, 'shot', 'b%d_reboot' % S['box'])
                plan(now + 2.6, 'shot', 'b%d_home' % S['box'])
        o, n = edge('hits', hits)
        if o is not None and o != n:
            S['events'].append([t, 'throw_hits', n])
        o, n = edge('fails', fails)
        if o is not None and o != n:
            S['events'].append([t, 'throw_fails', n, 'pm', pm, item_state(ar)])
            plan(now + 0.25, 'shot', 'b%d_fail' % S['box'])
            plan(now + 1.2, 'shot', 'b%d_fail2' % S['box'])
        # fast mode: stop when the drone is back home after the first stun
        if FAST and stun == 0 and hits >= 1 and not S['last'].get('fast_end'):
            S['last']['fast_end'] = True
            plan(now + 1.0, 'end', '')
        o, n = edge('item', item_state(ar))
        if o != n:
            S['events'].append([t, 'item_widget', n])
        o, n = edge('input', bool(inp))
        if o is not None and o != n:
            S['events'].append([t, 'input_on', n])
        # ---- logs
        if pm in (1, 2, 3, 4, 5) and now >= S['next_plog']:
            S['next_plog'] = now + 0.05
            S['plog'].append([t, pm, round(ar.get_editor_property('PartT'), 3), v3(part.get_world_location()), r3(part.get_world_rotation()), int(pvis),
                              an[:14], round(pos, 2), blane, round(bl.y, 1), item_state(ar)])
        if stun in (1, 2, 3) and now >= S['next_slog']:
            S['next_slog'] = now + 0.2
            S['slog'].append([t, stun, round(ar.get_editor_property('StunT'), 2), v3(dr.get_actor_location()), r3(dr.get_actor_rotation()),
                              round(dr.get_editor_property('EyeGlowNow'), 2), v3(star.get_world_location()), int(star.is_visible())])
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name = item[1], item[2]
            if kind == 'shot':
                _safe_shot(w)
                if USE_CAP:
                    cap_save(w, name)
                S['shots'].append([name, t, an, round(pos, 2), v3(bl), blane, pm, stun, v3(part.get_world_location()), int(pvis), v3(dr.get_actor_location())])
                _L('shot', name, an, round(pos, 2), 'lane', blane, 'pm', pm, 'stun', stun)
            elif kind == 'osc':
                osc('/jelly/' + name, 1)
                S['events'].append([t, 'osc', name])
            elif kind == 'stretch':
                osc('/jelly/stretch', int(name))
                S['events'].append([t, 'osc_stretch', int(name), 'blane', blane])
            elif kind == 'call':
                if name == 'StartBoxBurst':
                    S['box'] += 1
                ar.call_method(name)
                S['events'].append([t, 'call', name, S['box']])
            elif kind == 'end':
                _stop('done')
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered', 'FAST' if FAST else 'FULL')
