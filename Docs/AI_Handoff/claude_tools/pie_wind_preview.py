# pie_wind_preview.py - Play only, changes nothing: how the drone looks from the boss camera at wind-attack poses (12/06, HANDOFF 34)
#   L_MainStage open, throttle off (pie_sound_test.py SNT='pre'), StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_wind_preview.py',encoding='utf-8').read(), {})
# Flow: BeginMainStage -> 5 x hipcircle -> run -> DebugJumpToBoss -> wait for Phase 1 (intro over) -> pause -> for every pose in POSES
#   (drone location, pitch) and every FOV in FOVS: the drone is put there by hand, a SceneCapture from Cam_Boss's spot takes a picture
#   -> the drone goes back home -> unpause. Pictures are 3D only (no HUD), LDR = dark.
# Result: Saved/ClaudeSurvey/wind/preview/<pose>_f<fov>.png + wind_preview.json, log 'CLAUDE| WPV'
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
try:
    WPV_OUT
except NameError:
    WPV_OUT = 'wind/preview'
OUTD = ROOT + 'Saved/ClaudeSurvey/' + WPV_OUT
os.makedirs(OUTD, exist_ok=True)
try:
    POSES
except NameError:
    # name, (x, y offset from the bunny, z), pitch (minus = nose down = the top and the rotor discs turn toward the bunny)
    POSES = [('now', (51350.0, 0.0, 650.0), 0.0), ('p30', (51350.0, 0.0, 650.0), -30.0), ('p45', (51350.0, 0.0, 650.0), -45.0),
             ('p60', (51350.0, 0.0, 650.0), -60.0), ('n45', (51150.0, 0.0, 760.0), -45.0), ('n55', (51150.0, 0.0, 760.0), -55.0)]
try:
    FOVS
except NameError:
    FOVS = [80.0, 70.0]
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| WPV ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'phase_t': None, 'done': False, 'cap': None, 'rows': [], 'err': None}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTD + '/wind_preview.json', 'w', encoding='utf-8') as f:
        json.dump({'rows': S['rows'], 'msg': msg, 'err': S['err'], 'POSES': POSES, 'FOVS': FOVS}, f, ensure_ascii=False, indent=1)
    _L('stop', msg, len(S['rows']))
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
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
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
        if S['phase_t'] is None:
            if int(ar.get_editor_property('Phase')) >= 1:
                S['phase_t'] = now; _L('phase 1')
            elif now - S['tp_t'] > 60:
                _stop('no phase 1')
            return
        if now - S['phase_t'] < 1.6:          # the camera blend to Cam_Boss (1.5 s) is over
            return
        unreal.GameplayStatics.set_game_paused(w, True)
        pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
        cl, cr = pcm.get_camera_location(), pcm.get_camera_rotation()
        bl = b.get_actor_location()
        home = d.get_actor_location(); hrot = d.get_actor_rotation()
        S['rows'].append({'what': 'cam', 'loc': v3(cl), 'rot': [round(cr.pitch, 2), round(cr.yaw, 2)], 'fov': round(pcm.get_fov_angle(), 1),
                          'bunny': v3(bl), 'drone_home': v3(home)})
        for nm, pos, pitch in POSES:
            loc = unreal.Vector(pos[0], bl.y + pos[1], pos[2])
            d.set_actor_location_and_rotation(loc, unreal.Rotator(roll=0.0, pitch=pitch, yaw=180.0), False, True)
            for fov in FOVS:
                cap(w, ar, '%s_f%d' % (nm, int(fov)), cl, cr, fov)
            S['rows'].append({'what': 'pose', 'name': nm, 'loc': v3(loc), 'pitch': pitch, 'rot_now': str(d.get_actor_rotation())})
        d.set_actor_location_and_rotation(home, hrot, False, True)
        unreal.GameplayStatics.set_game_paused(w, False)
        _stop('done')
    except Exception:
        S['err'] = traceback.format_exc()
        try:
            unreal.GameplayStatics.set_game_paused(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(), False)
        except Exception:
            pass
        _stop('error ' + S['err'].replace('\n', ' / '))
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', [p_[0] for p_ in POSES], FOVS)
