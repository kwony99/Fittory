# pie_boss30_test.py - Play test of the boss polish (build_boss30.py / build_boss_fx.py, 12/04, HANDOFF.md 30). Changes nothing.
#   pie_victory_test.py VT='pre' first (throttle off), L_MainStage open, StartPIE, editor window ON SCREEN (real pictures), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss30_test.py',encoding='utf-8').read(), {})
#   It stops by itself (about 3 min; {'STOP_AFTER': 'xeyes'} = right after the X eyes pictures); then StopPIE and VT='post'.
# Flow (the same driver as pie_shadow_test.py): BeginMainStage -> 5 x hipcircle -> run -> DebugJumpToBoss -> intro -> wind (squat)
#   -> ShadowIntro (vent cut) -> laser (dodges +1, -1, +1) -> part out of the vent (3 hops) -> middle lane -> pickup -> jumpsquat
#   throw -> stun -> punches -> ... -> DroneDefeated -> X eyes close-up -> victory -> exit.
# Real pictures ('shot showui', game-time schedule, only when the editor window is on screen) -> Saved/Screenshots/WindowsEditor/
#   ScreenShotNNNNN.png; the name of every picture with its number: Saved/ClaudeSurvey/bossfx/test30/boss30_test.json
#   laser1_*: the first laser shots (impact on the floor) / intro_*: the vent cut + the boss camera with the vent /
#   throw1_*: the part leaving the vent, bouncing twice, landing / xeyes_*: the X coming on in the close-up, then the boss camera
# Log 'CLAUDE| P30'
import unreal, traceback, time, socket, struct, json, os, math
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/bossfx/test30'
SHOTD = ROOT + 'Saved/Screenshots/WindowsEditor'
os.makedirs(OUTD, exist_ok=True)
try:
    PUNCHES
except NameError:
    PUNCHES = [4, 3, 3, 3, 3]
try:
    STOP_AFTER
except NameError:
    STOP_AFTER = ''      # 'xeyes': stop right after the X eyes pictures
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| P30 ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'events': [], 'last': {}, 'wins': 0, 'turn': 0, 'cap': None, 'cap_n': 0, 'caps': [], 'rows': [],
     'next_row': 0.0, 'exit_t': None, 'sub_names': None, 'lasers': 0, 'gplan': [], 'shots': [], 'shot_no': None, 'beams': 0,
     'throws': 0, 'xon': False}
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def r3(r):
    return [round(r.roll, 1), round(r.pitch, 1), round(r.yaw, 1)]
def edge(key, val):
    old = S['last'].get(key)
    S['last'][key] = val
    return old, val
def plan(at, kind, name):
    S['plan'].append((at, kind, name))
    S['plan'].sort(key=lambda x: x[0])
def txt(wd, name):
    try:
        return str(wd.get_editor_property(name).get_text())
    except Exception:
        return None
def sub_now(sw):
    if S['sub_names'] is None:
        S['sub_names'] = [n for n in ('SpeakerText', 'NameText', 'SpeakerName', 'Speaker') if txt(sw, n) is not None]
        _L('speaker widget', S['sub_names'])
    sp = txt(sw, S['sub_names'][0]) if S['sub_names'] else '?'
    return sp, txt(sw, 'SubtitleText')
def _on_screen():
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
        return bool(_hs) and not any(_u.IsIconic(h) for h in _hs)
    except Exception:
        return False
def _next_shot_no():
    best = 0
    try:
        for f in os.listdir(SHOTD):
            if f.startswith('ScreenShot') and f.endswith('.png'):
                best = max(best, int(f[10:15]))
    except Exception:
        pass
    return best + 1
def gplan(w, after, name):
    S['gplan'].append((unreal.GameplayStatics.get_time_seconds(w) + after, name))
    S['gplan'].sort(key=lambda x: x[0])
def cap(w, owner, name):
    gt = round(unreal.GameplayStatics.get_time_seconds(w), 2)
    if not _on_screen():
        S['shots'].append([name, gt, 'skipped: editor window not on screen'])
        return
    if S['shot_no'] is None:
        S['shot_no'] = _next_shot_no()
    unreal.SystemLibrary.execute_console_command(w, 'shot showui')
    S['shots'].append([name, gt, 'ScreenShot%05d.png' % S['shot_no']])
    _L('shot', name, 'ScreenShot%05d' % S['shot_no'])
    S['shot_no'] += 1
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTD + '/boss30_test.json', 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'punches': PUNCHES, 'events': S['events'], 'shots': S['shots'], 'rows': S['rows']}, f, ensure_ascii=False)
    _L('stop:', msg, 'events', len(S['events']), 'shots', len(S['shots']))
def anim_name(b):
    try:
        a = b.get_editor_property('SkeletalMesh').get_anim_instance().get_animation_asset()
        return a.get_name() if a else ''
    except Exception:
        return 'ERR'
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
            sw.get_editor_property('CameraPanel').set_render_opacity(0.0)
        except Exception:
            pass
        t = round(now - S['t0'], 2)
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
                S['events'].append([t, 'jump_to_boss', 'cdo-follow check', 'ShadowOn', ar.get_editor_property('ShadowOn'),
                                    'HopT1', ar.get_editor_property('HopT1'), 'HopS1', ar.get_editor_property('HopS1'),
                                    'GrillSpeed', ar.get_editor_property('GrillSpeed'), 'PartVentFlyTime', ar.get_editor_property('PartVentFlyTime'),
                                    'VentCamLoc', v3(ar.get_editor_property('VentCamLoc')),
                                    'VentRoot', v3(ar.get_editor_property('VentRoot').get_world_location())])
            return
        if now - S['tp_t'] > 430:
            _stop('timeout')
            return
        dr = ar.get_editor_property('Drone')
        if dr is None:
            return
        pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        vt = pc.get_view_target() if pc else None
        vtn = vt.get_name() if vt else None
        won = bool(ar.get_editor_property('WindOn')); wins = ar.get_editor_property('WindWins')
        lon = bool(ar.get_editor_property('LaserOn')); shot = ar.get_editor_property('LaserShot')
        pm = ar.get_editor_property('PartMode'); ready = bool(ar.get_editor_property('ThrowReady'))
        stun = ar.get_editor_property('StunMode'); att = bool(ar.get_editor_property('AttackOn'))
        hp = round(ar.get_editor_property('DroneHP'), 2); down = bool(ar.get_editor_property('DroneDown'))
        met = bool(ar.get_editor_property('ShadowMet')); pcount = ar.get_editor_property('PartCount')
        grill = ar.get_editor_property('GrillOpen'); eyes = ar.get_editor_property('EyesNow')
        exit_on = bool(ar.get_editor_property('ExitOn'))
        blane = b.get_editor_property('CurrentLane')
        inp = bool(ar.get_editor_property('InputOn'))
        dead = bool(p.get_editor_property('IsDead')) if p.get_editor_property('IsDead') is not None else False
        part = ar.get_editor_property('PartMesh')
        try:
            xeyes = round(dr.get_editor_property('Body').get_material(0).get_scalar_parameter_value('XEyes'), 2)
        except Exception:
            xeyes = -1
        beams = bool(ar.get_editor_property('BeamsOn'))
        gnow = unreal.GameplayStatics.get_time_seconds(w)
        eyl = ar.get_editor_property('ShadowEyeL')
        sp, line = sub_now(sw)
        # ---- edges
        o, n = edge('line', (sp, line))
        if o is not None and o != n and line:
            S['events'].append([t, 'line', sp, line, 'view', vtn])
            _L('line', sp, line)
        o, n = edge('vt', vtn)
        if o is not None and o != n:
            S['events'].append([t, 'view', o, '->', n, v3(pcm.get_camera_location()), r3(pcm.get_camera_rotation()), round(pcm.get_fov_angle(), 1)])
        o, n = edge('met', met)
        if n and not o:
            S['events'].append([t, 'shadow_met', 'vent', v3(ar.get_editor_property('VentRoot').get_world_location())])
            for d, nm in ((1.0, 'intro_ventcut'), (2.4, 'intro_eyes'), (8.6, 'intro_bosscam')):
                gplan(w, d, nm)
            if STOP_AFTER == 'intro':
                plan(now + 3.4, 'end', '')
        o, n = edge('pcount', pcount)
        if o is not None and o != n:
            S['events'].append([t, 'vent_throw', n, 'hp', hp, 'round_kind', ar.get_editor_property('RoundKind'), 'lastSaid', ar.get_editor_property('LastSaid')])
        o, n = edge('won', won)
        if n and not o:
            S['events'].append([t, 'wind_on', 'hp', hp])
            plan(now + 0.35, 'osc', 'squatdown')
        if wins > S['wins']:
            S['wins'] = wins
            S['events'].append([t, 'wind_win'])
            plan(now + 0.6, 'osc', 'squatup')
        o, n = edge('lon', lon)
        if n and not o:
            S['lasers'] += 1
            S['events'].append([t, 'laser_on', S['lasers'], 'blane', blane])
        if o and not n:
            S['events'].append([t, 'laser_off', 'hits', ar.get_editor_property('LaserHits'), 'gauge', p.get_editor_property('WindGauge'), 'blane', blane])
        o, n = edge('beams', beams)
        if n and not o:
            S['beams'] += 1
            S['events'].append([t, 'beams_on', S['beams'], 'target', v3(ar.get_editor_property('LaserTarget')), 'blane', blane])
            if S['beams'] <= 2:
                k = S['beams']
                for d, nm in ((0.05, 'laser%d_hit' % k), (0.3, 'laser%d_burn' % k), (1.0, 'laser%d_after' % k)):
                    gplan(w, d, nm)
        o, n = edge('shot', shot)
        if o is not None and o != n and n > 0:
            S['events'].append([t, 'laser_shot', n, 'blane', blane])
            plan(now + 1.69, 'stretch', '1' if n in (1, 3) else '-1')
        o, n = edge('pm', pm)
        if o is not None and o != n:
            S['events'].append([t, 'part_mode', o, n, 'part', v3(part.get_world_location()), 'blane', blane, 'input', inp])
            if n == 1:
                S['throws'] += 1
                S['fly_t0'] = gnow
                if S['throws'] == 1:
                    for d, nm in ((0.15, 'throw1_out'), (0.6, 'throw1_arc'), (1.08, 'throw1_bounce1'), (1.35, 'throw1_hop2'),
                                  (1.6, 'throw1_bounce2'), (2.1, 'throw1_landed')):
                        gplan(w, d, nm)
            if n == 2:
                S['events'].append([t, 'landed', 'fly_time', round(gnow - S.get('fly_t0', gnow), 2), 'part', v3(part.get_world_location())])
                if blane != 0:
                    plan(now + 0.5, 'stretch', '-1' if blane > 0 else '1')
        o, n = edge('ready', ready)
        if n and not o:
            S['events'].append([t, 'throw_ready', 'hand', v3(part.get_world_location())])
            plan(now + 1.8, 'osc', 'jumpsquat')
        o, n = edge('stun', stun)
        if o is not None and o != n:
            S['events'].append([t, 'stun_mode', o, n, 'hp', hp])
        o, n = edge('att', att)
        if n and not o:
            S['turn'] += 1
            k = S['turn']; npun = PUNCHES[min(k - 1, len(PUNCHES) - 1)]
            S['events'].append([t, 'attack_on', k, 'hp', hp, 'punches', npun])
            for i in range(npun):
                tt = now + 1.0 + i * 1.4
                plan(tt, 'osc', 'squatdown')
                plan(tt + 0.55, 'osc', 'squatup')
        if o and not n:
            S['events'].append([t, 'attack_off', S['turn'], 'hp', hp])
        o, n = edge('hp', hp)
        if o is not None and o != n:
            S['events'].append([t, 'drone_hp', o, n])
        o, n = edge('down', down)
        if n and not o:
            S['events'].append([t, 'drone_down', v3(dr.get_actor_location())])
            pass
        o, n = edge('xeyes', xeyes)
        if o is not None and o != n:
            S['events'].append([t, 'x_eyes', o, '->', n, 'drone', v3(dr.get_actor_location()), 'view', vtn])
            if n >= 1.0 and not S['xon']:
                S['xon'] = True
                for d, nm in ((0.1, 'xeyes_0.1'), (0.45, 'xeyes_0.45'), (1.0, 'xeyes_1.0'), (1.7, 'xeyes_1.7'), (2.6, 'xeyes_bosscam')):
                    gplan(w, d, nm)
                if STOP_AFTER == 'xeyes':
                    plan(now + 4.5, 'end', '')
        o, n = edge('exit', exit_on)
        if n and not o:
            S['exit_t'] = now
            S['events'].append([t, 'exit_on'])
            plan(now + 4.5, 'end', '')
        o, n = edge('dead', dead)
        if n and not o:
            S['events'].append([t, 'player_dead'])
            plan(now + 2.0, 'end', '')
        # ---- rows: vent / eyes / part (0.1 s), every frame while the part flies or the grill moves
        busy = pm in (1, 3) or (0.01 < grill < 0.99) or (0.01 < eyes < 0.99) or ar.get_editor_property('VentShakeT') < 0.6
        if now >= S['next_row'] or busy:
            S['next_row'] = now + 0.1
            S['rows'].append([t, round(grill, 3), round(eyes, 3), round(ar.get_editor_property('VentShakeT'), 2),
                              r3(ar.get_editor_property('VentGrill').get_editor_property('relative_rotation')),
                              int(eyl.is_visible()), v3(eyl.get_world_scale()), pm, v3(part.get_world_location()), int(part.is_visible()),
                              blane, anim_name(b)[:16], vtn, round(hp, 1), int(met), int(ar.get_editor_property('VentLight').is_visible())])
        for item in list(S['gplan']):
            if gnow < item[0]:
                break
            S['gplan'].remove(item)
            cap(w, ar, item[1])
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name = item[1], item[2]
            if kind == 'cap':
                cap(w, ar, name)
            elif kind == 'osc':
                osc('/jelly/' + name, 1)
                S['events'].append([t, 'osc', name])
            elif kind == 'stretch':
                osc('/jelly/stretch', int(name))
                S['events'].append([t, 'osc_stretch', int(name), 'blane', blane])
            elif kind == 'end':
                cap(w, ar, 'end')
                _stop('done')
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered', PUNCHES)
