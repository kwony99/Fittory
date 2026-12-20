# pie_talkcam_preview.py - Play only, changes nothing: candidate close cameras for the boss intro talk (12/03, HANDOFF 27)
#   StartPIE on L_MainStage (CPU throttle off), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_talkcam_preview.py',encoding='utf-8').read(), {})
# Flow: BeginMainStage -> 5 x hipcircle -> run -> DebugJumpToBoss -> the intro starts (IntroStarted) -> at TIMES after that,
#   SceneCapture pictures (3D only, no subtitles) from every candidate camera CANDS and from the game camera of that moment.
#   Candidates are placed once, at the first time: face = bunny Head bone - 10 in Z; camera = face + (dx, dy, dz),
#   looking at face + (0, aim_dy, aim_dz), field of view fov.
# Result: Saved/ClaudeSurvey/talkcam/tc_<time>_<cand>.png + talkcam.json, log 'CLAUDE| TCP'
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/talkcam'
os.makedirs(OUTD, exist_ok=True)
try:
    TIMES
except NameError:
    TIMES = [4.8, 8.6, 10.2, 12.4, 14.0, 16.8]
try:
    CANDS
except NameError:
    CANDS = [('A', -230.0, 60.0, 0.0, 60.0, 0.0, 0.0), ('B', -230.0, 60.0, 0.0, 60.0, 45.0, 8.0),
             ('C', -195.0, 85.0, -6.0, 55.0, 40.0, 6.0), ('D', -240.0, -75.0, 0.0, 60.0, -40.0, 8.0)]
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| TCP ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'intro_t': None, 'done': False, 'times': list(TIMES), 'cams': None, 'cap': None, 'rows': [], 'err': None}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTD + '/talkcam.json', 'w', encoding='utf-8') as f:
        json.dump({'rows': S['rows'], 'cams': S['cams'], 'msg': msg, 'err': S['err']}, f, ensure_ascii=False, indent=1)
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
def hidden(a):
    for fn in (lambda: a.is_hidden(), lambda: a.get_editor_property('hidden'), lambda: a.get_editor_property('bHidden')):
        try:
            return bool(fn())
        except Exception:
            pass
    return None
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
        if p is None or b is None or gm is None or ar is None:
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
        if S['intro_t'] is None:
            if ar.get_editor_property('IntroStarted'):
                S['intro_t'] = now; _L('intro started')
            elif now - S['tp_t'] > 40:
                _stop('intro never started')
            return
        t = now - S['intro_t']
        if not S['times']:
            _stop('done'); return
        if t < S['times'][0]:
            return
        T = S['times'].pop(0)
        m = b.get_editor_property('SkeletalMesh')
        head = m.get_socket_location('Head')
        bl = b.get_actor_location()
        if S['cams'] is None:
            face = unreal.Vector(bl.x, bl.y, head.z - 10.0)
            S['cams'] = {}
            for nm, dx, dy, dz, fov, ady, adz in CANDS:
                loc = unreal.Vector(face.x + dx, face.y + dy, face.z + dz)
                rot = unreal.MathLibrary.find_look_at_rotation(loc, unreal.Vector(face.x, face.y + ady, face.z + adz))
                S['cams'][nm] = {'loc': v3(loc), 'rot': [round(rot.roll, 2), round(rot.pitch, 2), round(rot.yaw, 2)], 'fov': fov}
            _L('cams', json.dumps(S['cams']))
        tag = 't%04.1f' % T
        for nm, cc in S['cams'].items():
            cap(w, ar, 'tc_%s_%s' % (tag, nm), unreal.Vector(*cc['loc']), unreal.Rotator(*cc['rot']), cc['fov'])
        pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
        cap(w, ar, 'tc_%s_game' % tag, pcm.get_camera_location(), pcm.get_camera_rotation(), pcm.get_fov_angle())
        an = None
        try:
            a = m.get_anim_instance().get_animation_asset(); an = a.get_name() if a else None
        except Exception:
            pass
        S['rows'].append({'t': T, 'bunny': v3(bl), 'head': v3(head), 'anim': an, 'mesh_z': round(m.get_editor_property('relative_location').z, 2),
                          'drone': v3(d.get_actor_location()) if d else None, 'drone_hidden': hidden(d) if d else None,
                          'game_cam': [v3(pcm.get_camera_location()), round(pcm.get_fov_angle(), 1)], 'phase': ar.get_editor_property('Phase')})
        _L('shot', tag, an, 'head', v3(head))
    except Exception:
        S['err'] = traceback.format_exc()
        _stop('error ' + S['err'].replace('\n', ' / '))
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', TIMES)
