# pie_dronecam_test.py - Play test of the boss intro shots (build_dronecam.py, 12/03 evening, HANDOFF 28). Changes nothing.
#   VT='pre' (pie_victory_test.py: throttle off), L_MainStage open, StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_dronecam_test.py',encoding='utf-8').read(), {})
# Flow: BeginMainStage -> 5 x hipcircle -> run -> DebugJumpToBoss -> intro. Every frame from the intro start: game time, the camera the
#   player sees (camera manager location / rotation / FOV), where the drone is on that picture (x, y: -1 .. 1 = inside), the arena's
#   IntroCamOn, the bunny's anim, its time, the mesh height, FloorRel and GroundDrop (build_ground.py / build_scared.py). Pictures (SceneCapture from the camera manager, 3D only, LDR = dark)
#   with the game paused at the times SNAPS (game seconds after the drone shows up) and SCARED (after PlayScared starts: the anim is
#   Stumble_Backwards_V3). Stops 3 s after Phase 1.
# Result: Saved/ClaudeSurvey/dronecam/test/pv_*.png + dronecam_test.json, log 'CLAUDE| DCT'
import unreal, traceback, time, socket, struct, json, os, math
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/dronecam/test'
os.makedirs(OUTD, exist_ok=True)
try:
    SNAPS
except NameError:
    SNAPS = [0.05, 0.25, 0.38, 0.5, 0.62, 0.75, 0.9, 1.3, 2.0, 2.8]
try:
    SCARED
except NameError:
    SCARED = [0.3, 1.0, 1.5, 2.0, 2.4, 2.8, 3.4, 4.0, 4.6, 5.2, 5.8, 6.4]
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| DCT ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'g0': None, 'spawn_g': None, 'scared_g': None, 'phase_g': None, 'snaps': list(SNAPS), 'scared': list(SCARED), 'paused': 0,
     'done': False, 'cap': None, 'rows': [], 'events': [], 'err': None, 'cam_on_seen': False, 'cut_back_g': None}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    try:
        unreal.GameplayStatics.set_game_paused(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(), False)
    except Exception:
        pass
    with open(OUTD + '/dronecam_test.json', 'w', encoding='utf-8') as f:
        json.dump({'rows': S['rows'], 'events': S['events'], 'msg': msg, 'err': S['err']}, f, ensure_ascii=False, indent=0)
    _L('stop', msg, 'rows', len(S['rows']), 'events', len(S['events']))
def cap(w, owner, name, loc, rot, fov):
    if S['cap'] is None:
        rt = unreal.RenderingLibrary.create_render_target2d(w, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8,
                                                            unreal.LinearColor(0, 0, 0, 1), False)
        c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=owner)
        c.set_editor_property('texture_target', rt)
        c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        c.set_editor_property('capture_every_frame', False)
        c.set_editor_property('capture_on_movement', False)
        c.set_editor_property('always_persist_rendering_state', True)
        S['cap'] = (c, rt)
    c, rt = S['cap']
    c.set_world_location_and_rotation(loc, rot, False, True)
    c.set_editor_property('fov_angle', fov)
    c.capture_scene()
    unreal.RenderingLibrary.export_render_target(w, rt, OUTD, name + '.png')
def hidden(a):
    for fn in (lambda: a.is_hidden(), lambda: a.get_editor_property('hidden'), lambda: a.get_editor_property('bHidden')):
        try:
            return bool(fn())
        except Exception:
            pass
    return None
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def screen(loc, rot, fov, p):
    y, pt = math.radians(rot.yaw), math.radians(rot.pitch)
    f = (math.cos(pt) * math.cos(y), math.cos(pt) * math.sin(y), math.sin(pt))
    r = (-math.sin(y), math.cos(y), 0.0)
    u = (-math.sin(pt) * math.cos(y), -math.sin(pt) * math.sin(y), math.cos(pt))
    d = (p.x - loc.x, p.y - loc.y, p.z - loc.z)
    df = sum(d[i] * f[i] for i in range(3))
    if df <= 1.0:
        return None
    t = math.tan(math.radians(fov / 2.0))
    return [round(sum(d[i] * r[i] for i in range(3)) / df / t, 3), round(sum(d[i] * u[i] for i in range(3)) / df / (t * 9.0 / 16.0), 3)]
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('Play stopped'); return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        b = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        d = one('/Game/_Jelly/Blueprints/BP_Drone.BP_Drone_C')
        if p is None or b is None or gm is None or ar is None or d is None:
            return
        if S['paused']:
            S['paused'] -= 1
            if S['paused'] == 0:
                unreal.GameplayStatics.set_game_paused(w, False)
            return
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage'); S['begun'] = True; return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now; S['next_hip'] = now + 2.0
                if S['hips'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 1.2
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now
            if now - S['t0'] > 45 and S['run_t'] is None:
                _stop('run did not start')
            return
        if S['tp_t'] is None:
            if now - S['run_t'] > 1.0:
                gm.call_method('DebugJumpToBoss'); S['tp_t'] = now
            return
        g = unreal.GameplayStatics.get_time_seconds(w)
        if S['g0'] is None:
            if ar.get_editor_property('IntroStarted'):
                S['g0'] = g; S['events'].append(['intro', 0.0]); _L('intro started')
            elif now - S['tp_t'] > 40:
                _stop('intro never started')
            return
        t = g - S['g0']
        pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
        cl, cr, fov = pcm.get_camera_location(), pcm.get_camera_rotation(), pcm.get_fov_angle()
        try:
            vt = unreal.GameplayStatics.get_player_controller(w, 0).get_view_target()
        except Exception:
            vt = None
        dl = d.get_actor_location()
        m = b.get_editor_property('SkeletalMesh')
        an, at = None, None
        try:
            ai = m.get_anim_instance()
            a = ai.get_animation_asset(); an = a.get_name() if a else None
        except Exception:
            pass
        try:
            at = round(m.get_position(), 3)
        except Exception:
            pass
        cam_on = bool(ar.get_editor_property('IntroCamOn'))
        dh = hidden(d)
        row = {'t': round(t, 3), 'cam': v3(cl), 'rot': [round(cr.pitch, 2), round(cr.yaw, 2), round(cr.roll, 2)], 'fov': round(fov, 1),
               'vt': vt.get_name() if vt else None, 'cam_on': cam_on, 'drone': v3(dl), 'd_hidden': dh, 'd_scr': screen(cl, cr, fov, dl),
               'anim': an, 'at': at, 'mesh_z': round(m.get_editor_property('relative_location').z, 2), 'phase': ar.get_editor_property('Phase'),
               'bunny': v3(b.get_actor_location()), 'floor_rel': round(b.get_editor_property('FloorRel'), 2),
               'gdrop': round(b.get_editor_property('GroundDrop'), 2)}
        S['rows'].append(row)
        if S['spawn_g'] is None and dh is False:
            S['spawn_g'] = t; S['events'].append(['drone shown', round(t, 3)])
        if cam_on:
            S['cam_on_seen'] = True
        elif S['cam_on_seen'] and S['cut_back_g'] is None:
            S['cut_back_g'] = t; S['events'].append(['cut back to talk cam', round(t, 3)])
        if S['scared_g'] is None and an == 'Stumble_Backwards_V3':
            S['scared_g'] = t; S['events'].append(['PlayScared', round(t, 3)])
        if S['phase_g'] is None and int(row['phase']) >= 1:
            S['phase_g'] = t; S['events'].append(['Phase 1', round(t, 3)])
        shot = None
        if S['spawn_g'] is not None and S['snaps'] and t - S['spawn_g'] >= S['snaps'][0]:
            shot = 'pv_w%03d' % int(round(S['snaps'].pop(0) * 100))
        elif S['scared_g'] is not None and S['scared'] and t - S['scared_g'] >= S['scared'][0]:
            shot = 'pv_s%03d' % int(round(S['scared'].pop(0) * 100))
        if shot:
            unreal.GameplayStatics.set_game_paused(w, True)
            cap(w, ar, shot, cl, cr, fov)
            S['events'].append([shot, round(t, 3), row['d_scr'], an, at, row['mesh_z']])
            S['paused'] = 2
            return
        if S['phase_g'] is not None and t - S['phase_g'] > 3.0 and not S['scared']:
            _stop('done')
        elif t > 40:
            _stop('timeout')
    except Exception:
        S['err'] = traceback.format_exc()
        _stop('error ' + S['err'].replace('\n', ' / '))
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', SNAPS, SCARED)
