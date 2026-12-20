# pie_bosswall_test.py - Play test of the new boss room models (build_bosswall.py, 12/06, HANDOFF 32). Changes nothing.
#   Made from pie_shadow_test.py (same driving): pie_victory_test.py VT='pre' first (throttle off), L_MainStage open, StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_bosswall_test.py',encoding='utf-8').read(), {})
#   It stops by itself (about 4 min; {'STOP_AFTER': 'intro'} = after the first vent cut); then StopPIE and VT='post'.
# Extra pictures: fixed views of the room right after the jump to the boss (overview / wall / deck / door side), the vent cut,
#   every vent throw, the door opening (exit) - SceneCapture (3D only, no UI, LDR = dark: brighten when looking).
# Extra log: which old level pieces HideOldArena hid, the arena's voices (bunny / drone / shadow sound names when they change).
# Result: Saved/ClaudeSurvey/bossmodel/test/bosswall_test.json + NN_name.png, log 'CLAUDE| PBW'
import unreal, traceback, time, socket, struct, json, os, math
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/bossmodel/test'
os.makedirs(OUTD, exist_ok=True)
try:
    PUNCHES
except NameError:
    PUNCHES = [4, 3, 3, 3, 3]
try:
    STOP_AFTER
except NameError:
    STOP_AFTER = ''      # 'intro': stop after the Shadow's first vent cut pictures (about 1 min)
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| PBW ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'events': [], 'last': {}, 'wins': 0, 'turn': 0, 'cap': None, 'cap_n': 0, 'caps': [], 'rows': [],
     'next_row': 0.0, 'exit_t': None, 'sub_names': None, 'lasers': 0}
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
def cap(w, owner, name, fixed=None):
    pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
    if pcm is None:
        return
    if S['cap'] is None:
        rt = unreal.RenderingLibrary.create_render_target2d(w, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
        c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=owner)
        c.set_editor_property('texture_target', rt)
        c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        c.set_editor_property('capture_every_frame', False)
        c.set_editor_property('capture_on_movement', False)
        c.set_editor_property('always_persist_rendering_state', True)
        S['cap'] = (c, rt)
    c, rt = S['cap']
    if fixed:
        (lx, ly, lz), (rr, rp, ry), fv = fixed
        c.set_world_location_and_rotation(unreal.Vector(lx, ly, lz), unreal.Rotator(roll=rr, pitch=rp, yaw=ry), False, True)
        c.set_editor_property('fov_angle', fv)
    else:
        c.set_world_location_and_rotation(pcm.get_camera_location(), pcm.get_camera_rotation(), False, True)
        c.set_editor_property('fov_angle', pcm.get_fov_angle())
    c.capture_scene()
    S['cap_n'] += 1
    fn = '%02d_%s.png' % (S['cap_n'], name)
    unreal.RenderingLibrary.export_render_target(w, rt, OUTD, fn)
    S['caps'].append([fn, round(time.time() - S['t0'], 2), v3(c.get_world_location()), r3(c.get_world_rotation()), round(c.get_editor_property('fov_angle'), 1)])
    _L('cap', fn)
FIXED = {'overview': ((50000.0, 0.0, 1250.0), (0.0, -16.0, 0.0), 80.0), 'wall': ((51500.0, 0.0, 800.0), (0.0, 0.0, 0.0), 70.0),
         'vent_close': ((52200.0, 600.0, 900.0), (0.0, 1.0, 22.0), 50.0), 'door_side': ((52300.0, -900.0, 600.0), (0.0, 4.0, 50.0), 75.0),
         'deck_low': ((49700.0, -700.0, 520.0), (0.0, -12.0, 25.0), 85.0), 'rails': ((51150.0, 0.0, 600.0), (0.0, -25.0, 0.0), 90.0)}
def capfix(w, owner, name):
    cap(w, owner, name, FIXED[name])
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    S['cap'] = None
    with open(OUTD + '/bosswall_test.json', 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'punches': PUNCHES, 'events': S['events'], 'caps': S['caps'], 'rows': S['rows']}, f, ensure_ascii=False)
    _L('stop:', msg, 'events', len(S['events']), 'caps', len(S['caps']))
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
                                    'ExitLine', str(ar.get_editor_property('ExitLine')), 'VentCamLoc', v3(ar.get_editor_property('VentCamLoc')),
                                    'WallDoor', ar.get_editor_property('WallDoor')])
                hid = {}
                for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
                    m = a.static_mesh_component.static_mesh
                    nm = m.get_name() if m else ''
                    if nm in ('stair_Platform', 'Hazard_Gate', 'Industrial_Door_Closed', 'Wall_Light_Caged'):
                        hid.setdefault(nm, []).append(bool(a.get_editor_property('hidden')))
                S['events'].append([t, 'old_pieces_hidden', hid])
                for k, nm in enumerate(FIXED):
                    plan(now + 1.5 + 0.3 * k, 'capfix', nm)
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
            plan(now + 0.12, 'cap', 'view_%s' % n)
        o, n = edge('met', met)
        if n and not o:
            S['events'].append([t, 'shadow_met', 'vent', v3(ar.get_editor_property('VentRoot').get_world_location())])
            for d, nm in ((0.3, 'intro_rattle'), (1.0, 'intro_ventcut'), (2.2, 'intro_eyes'), (3.0, 'intro_later'), (8.5, 'intro_bosscam'), (10.4, 'intro_wait')):
                plan(now + d, 'cap', nm)
            if STOP_AFTER == 'intro':
                plan(now + 3.4, 'end', '')
        o, n = edge('pcount', pcount)
        if o is not None and o != n:
            S['events'].append([t, 'vent_throw', n, 'hp', hp, 'round_kind', ar.get_editor_property('RoundKind'), 'lastSaid', ar.get_editor_property('LastSaid')])
            for d, nm in ((0.4, 'throw%d_line' % n), (0.95, 'throw%d_grill' % n), (1.3, 'throw%d_fly' % n), (2.0, 'throw%d_fly2' % n)):
                plan(now + d + (1.9 if n == 2 else 0.0), 'cap', nm)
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
        o, n = edge('shot', shot)
        if o is not None and o != n and n > 0:
            S['events'].append([t, 'laser_shot', n, 'blane', blane])
            plan(now + 1.69, 'stretch', '1' if n in (1, 3) else '-1')
        o, n = edge('pm', pm)
        if o is not None and o != n:
            S['events'].append([t, 'part_mode', o, n, 'part', v3(part.get_world_location()), 'blane', blane, 'input', inp])
            if n == 2:
                plan(now + 0.3, 'cap', 'landed%d' % pcount)
                if blane != 0:
                    plan(now + 0.5, 'stretch', '-1' if blane > 0 else '1')
            if n == 3:
                for d in (0.05, 0.12, 0.25, 0.5):
                    plan(now + d, 'cap', 'pickup%d_%02d' % (pcount, int(d * 100)))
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
            for d, nm in ((1.0, 'down_land'), (1.9, 'down_xcut'), (2.6, 'down_xcut2'), (3.6, 'down_back')):
                plan(now + d, 'cap', nm)
        o, n = edge('exit', exit_on)
        if n and not o:
            S['exit_t'] = now
            S['events'].append([t, 'exit_on', 'hinge', v3(ar.get_editor_property('DoorHinge').get_world_location()),
                                'leaf_vis', ar.get_editor_property('ExitLeaf').is_visible(), 'glow_vis', ar.get_editor_property('DoorGlow').is_visible()])
            for d in (0.95, 1.4, 1.9, 2.5, 3.2, 3.9):
                plan(now + d, 'cap', 'exit_%02d' % int(d * 10))
            plan(now + 4.6, 'end', '')
        o, n = edge('dead', dead)
        if n and not o:
            S['events'].append([t, 'player_dead'])
            plan(now + 2.0, 'end', '')
        for vn in ('BunnyVoice', 'DroneVoice', 'ShadowVoice'):
            vc = gm.get_editor_property(vn)
            o, n = edge(vn, vc.get_editor_property('sound').get_name() if vc is not None and vc.is_playing() else None)
            if o != n and n:
                S['events'].append([t, 'voice', vn, n])
        o, n = edge('door_yaw', round(ar.get_editor_property('DoorHinge').get_world_rotation().yaw, 1))
        if o is not None and o != n and exit_on:
            pass
        # ---- rows: vent / eyes / part (0.1 s), every frame while the part flies or the grill moves
        busy = pm in (1, 3) or (0.01 < grill < 0.99) or (0.01 < eyes < 0.99) or ar.get_editor_property('VentShakeT') < 0.6
        if now >= S['next_row'] or busy:
            S['next_row'] = now + 0.1
            S['rows'].append([t, round(grill, 3), round(eyes, 3), round(ar.get_editor_property('VentShakeT'), 2),
                              r3(ar.get_editor_property('VentGrill').get_editor_property('relative_rotation')),
                              int(eyl.is_visible()), v3(eyl.get_world_scale()), pm, v3(part.get_world_location()), int(part.is_visible()),
                              blane, anim_name(b)[:16], vtn, round(hp, 1), int(met), int(ar.get_editor_property('VentLight').is_visible()),
                              round(ar.get_editor_property('DoorHinge').get_world_rotation().yaw, 1)])
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name = item[1], item[2]
            if kind == 'cap':
                cap(w, ar, name)
            elif kind == 'capfix':
                capfix(w, ar, name)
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
