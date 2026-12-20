# pie_boss_attack_test.py - PIE auto test for boss step 4-5: bunny punches the stunned drone + drone HP bar (2026-11-22, HANDOFF.md 14-23)
# How: StartPIE on L_MainStage (throttle off: Default__EditorPerformanceSettings bThrottleCPUWhenNotForeground false), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss_attack_test.py',encoding='utf-8').read())
#   It stops by itself; then StopPIE and throttle back to true.
# Flow: BeginMainStage -> warmup (hipcircle x5) -> run -> DebugJumpToBoss -> intro (HP bar slides in) -> wind (squat and hold)
#   -> laser (shot 1 hit, shot 2 hop +1, shot 3 hop -1) -> box -> pickup in the middle lane -> /jelly/jumpsquat -> throw -> drone dizzy
#   -> attack turn: squatdown/squatup x5 (+ one stretch and one jumpsquat that must be ignored, + a 6th squat that must be ignored)
#   -> 5 punches, HP 10 -> 5, the stun ends 1 s after the 5th punch -> reboot -> NextAttack
#   -> round 2 (wind, laser, box, throw, stun) -> 5 punches -> HP 0 -> DroneDefeated (pop up, crash, victory) -> stop 7 s later.
#   FAST = True: stops when the drone is back home after the first attack turn (HP 5).
# Result: Saved/ClaudeSurvey/b45/attack_test.json, log lines 'CLAUDE| BAT'. The webcam picture is made transparent.
# Pictures: 'shot showui' -> Saved/Screenshots/WindowsEditor/ (only when the editor window is on screen, see _safe_shot / HANDOFF 14-22).
#   USE_CAP = True: also SceneCapture pictures (3D only) -> Saved/ClaudeSurvey/b45/caps/NN_name.png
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
OUTD = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/') + 'Saved/ClaudeSurvey/b45'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/attack_test.json'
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
    unreal.log('CLAUDE| BAT ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'shots': [], 'events': [], 'alog': [], 'hlog': [], 'last': {}, 'wins': 0, 'lasers': 0, 'box': 0, 'turn': 0,
     'next_alog': 0.0, 'next_hlog': 0.0, 'cap_c': None, 'rt': None, 'cap_n': 0, 'caps': [], 'down_t': None}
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
        json.dump({'msg': msg, 'fast': FAST, 'shots': S['shots'], 'events': S['events'], 'alog': S['alog'], 'hlog': S['hlog'], 'caps': S['caps']}, f, ensure_ascii=False)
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
def hp_state(ar):
    hw = ar.get_editor_property('HPWidget')
    if hw is None:
        return None
    try:
        root = hw.get_editor_property('HPRoot')
        tr = root.get_editor_property('render_transform').translation
        return {'vis': str(root.get_visibility()).split('.')[-1], 'tx': round(tr.x, 1), 'mode': hw.get_editor_property('Mode'),
                'hp': round(hw.get_editor_property('HP'), 2), 'lag': round(hw.get_editor_property('Lag'), 2),
                'main': round(hw.get_editor_property('MainBar').get_editor_property('percent'), 3),
                'lagbar': round(hw.get_editor_property('LagBar').get_editor_property('percent'), 3),
                'flash': round(hw.get_editor_property('FlashImg').get_render_opacity(), 2)}
    except Exception as ex:
        return {'err': str(ex)[:60]}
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
        if now - S['tp_t'] > (170 if FAST else 330):
            _stop('timeout')
            return
        dr = ar.get_editor_property('Drone')
        if dr is None:
            return
        phase = ar.get_editor_property('Phase')
        won = ar.get_editor_property('WindOn')
        wins = ar.get_editor_property('WindWins')
        lon = ar.get_editor_property('LaserOn')
        shot = ar.get_editor_property('LaserShot')
        acount = ar.get_editor_property('AttackCount')
        pm = ar.get_editor_property('PartMode')
        ready = ar.get_editor_property('ThrowReady')
        stun = ar.get_editor_property('StunMode')
        hits = ar.get_editor_property('ThrowHits')
        att = bool(ar.get_editor_property('AttackOn'))
        ahits = ar.get_editor_property('AttackHits')
        punching = bool(ar.get_editor_property('Punching'))
        hp = ar.get_editor_property('DroneHP')
        down = bool(ar.get_editor_property('DroneDown'))
        burst = ar.get_editor_property('HitBurst')
        hlight = ar.get_editor_property('HitLight')
        an, pos, rate = anim_state(b)
        bl = b.get_actor_location()
        blane = b.get_editor_property('CurrentLane')
        gauge = p.get_editor_property('WindGauge')
        # ---- edges
        o, n = edge('anim', an)
        if o != n:
            S['events'].append([t, 'anim', an, round(pos, 2), round(rate, 2), v3(bl)])
        o, n = edge('phase', phase)
        if o is not None and o != n:
            S['events'].append([t, 'phase', n, 'hp_widget', hp_state(ar)])
            if n == 1:
                plan(now + 0.1, 'shot', 'hp_slide')
                plan(now + 0.6, 'shot', 'hp_shown')
        o, n = edge('acount', acount)
        if o is not None and o != n:
            S['events'].append([t, 'attack_count', o, n])
        o, n = edge('lane', blane)
        if o is not None and o != n:
            S['events'].append([t, 'bunny_lane', o, n, v3(bl), 'attack', att])
        o, n = edge('won', bool(won))
        if n and not o:
            S['events'].append([t, 'wind_on', acount, 'hp', hp, hp_state(ar)])
            plan(now + 0.35, 'osc', 'squatdown')
        if wins > S['wins']:
            S['wins'] = wins
            S['events'].append([t, 'wind_win'])
            plan(now + 0.6, 'osc', 'squatup')
        o, n = edge('lon', bool(lon))
        if n and not o:
            S['lasers'] += 1
            S['events'].append([t, 'laser_on', S['lasers'], acount])
        if o and not n:
            S['events'].append([t, 'laser_off', S['lasers'], 'gauge', gauge, 'blane', blane])
            S['box'] += 1
        o, n = edge('shot', shot)
        if o is not None and o != n and n > 0:
            S['events'].append([t, 'laser_shot', n, 'blane', blane])
            if n == 2:
                plan(now + 0.35 + 0.84 + 0.5, 'stretch', '1')
            elif n == 3:
                plan(now + 0.35 + 0.84 + 0.6, 'stretch', '-1')
        o, n = edge('pm', pm)
        if o is not None and o != n:
            S['events'].append([t, 'part_mode', o, n, 'blane', blane])
        o, n = edge('ready', bool(ready))
        if n and not o:
            S['events'].append([t, 'throw_ready', S['box']])
            plan(now + 1.8, 'osc', 'jumpsquat')
        o, n = edge('stun', stun)
        if o is not None and o != n:
            S['events'].append([t, 'stun_mode', o, n, v3(dr.get_actor_location()), 'stunT', round(ar.get_editor_property('StunT'), 2), 'hp', hp])
            if n == 2:
                plan(now + 0.2, 'shot', 'r%d_stun' % (S['turn'] + 1))
            elif n == 3:
                plan(now + 0.2, 'shot', 'r%d_reboot' % S['turn'])
            elif n == 4:
                plan(now + 0.15, 'shot', 'down_pop')
                plan(now + 0.75, 'shot', 'down_crash')
                plan(now + 1.6, 'shot', 'down_victory')
                plan(now + 3.5, 'shot', 'down_victory2')
        o, n = edge('att', att)
        if n and not o:
            S['turn'] += 1
            k = S['turn']
            S['events'].append([t, 'attack_on', k, 'hp', hp, 'blane', blane, 'card', True])
            plan(now + 0.5, 'shot', 'r%d_card' % k)
            for i in range(5):
                tt = now + 1.0 + i * 1.4
                plan(tt, 'osc', 'squatdown')
                plan(tt + 0.22, 'shot', 'r%d_punch%d' % (k, i + 1))
                plan(tt + 0.55, 'osc', 'squatup')
                plan(tt + 0.75, 'shot', 'r%d_hp%d' % (k, i + 1)) if i in (0, 4) else None
            if k == 1:
                plan(now + 1.7, 'stretch', '1')          # must be ignored while AttackOn
                plan(now + 3.1, 'osc', 'jumpsquat')      # must be ignored while AttackOn
                plan(now + 7.35, 'osc', 'squatdown')     # 6th squat: must be ignored (AttackMax 5)
                plan(now + 7.7, 'osc', 'squatup')
        if o and not n:
            S['events'].append([t, 'attack_off', S['turn'], 'hits', ahits, 'hp', hp, 'stunT', round(ar.get_editor_property('StunT'), 2)])
        o, n = edge('ahits', ahits)
        if o is not None and o != n:
            S['events'].append([t, 'attack_hits', n, 'hp', hp, an, round(pos, 2), round(rate, 2)])
        o, n = edge('hp', round(hp, 2))
        if o is not None and o != n:
            S['events'].append([t, 'drone_hp', o, n, 'hitpoint', v3(ar.get_editor_property('HitPoint')), 'drone', v3(dr.get_actor_location()), hp_state(ar)])
        o, n = edge('down', down)
        if n and not o:
            S['down_t'] = now
            S['events'].append([t, 'drone_down', v3(dr.get_actor_location())])
            plan(now + 7.0, 'end', '')
        o, n = edge('bvis', bool(burst.is_visible()))
        if o != n and o is not None:
            S['events'].append([t, 'burst_vis', n, v3(burst.get_world_location()), round(burst.get_world_scale().x, 2)])
        # fast mode: stop when the drone is back home after the first attack turn
        if FAST and stun == 0 and S['turn'] >= 1 and not att and not S['last'].get('fast_end'):
            S['last']['fast_end'] = True
            plan(now + 1.0, 'end', '')
        # ---- logs (attack turn / defeat: every 0.05 s)
        if (att or stun in (2, 4) or punching or (S['down_t'] and now - S['down_t'] < 7.0)) and now >= S['next_alog']:
            S['next_alog'] = now + 0.05
            S['alog'].append([t, int(att), ahits, int(punching), stun, round(ar.get_editor_property('StunT'), 2), round(ar.get_editor_property('HitT'), 3),
                              round(hp, 1), v3(dr.get_actor_location()), r3(dr.get_actor_rotation()), int(burst.is_visible()), round(burst.get_world_scale().x, 2),
                              int(hlight.is_visible()), an[:14], round(pos, 2), round(rate, 2), blane, v3(bl)])
        if now >= S['next_hlog'] and phase >= 1:
            S['next_hlog'] = now + 0.1
            S['hlog'].append([t, hp_state(ar)])
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name = item[1], item[2]
            if kind == 'shot':
                _safe_shot(w)
                if USE_CAP:
                    cap_save(w, name)
                S['shots'].append([name, t, an, round(pos, 2), stun, round(hp, 1), ahits, hp_state(ar)])
                _L('shot', name, an, round(pos, 2), 'stun', stun, 'hp', round(hp, 1), 'hits', ahits)
            elif kind == 'osc':
                osc('/jelly/' + name, 1)
                S['events'].append([t, 'osc', name, 'att', att])
            elif kind == 'stretch':
                osc('/jelly/stretch', int(name))
                S['events'].append([t, 'osc_stretch', int(name), 'blane', blane, 'att', att])
            elif kind == 'end':
                _stop('done')
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered', 'FAST' if FAST else 'FULL')
