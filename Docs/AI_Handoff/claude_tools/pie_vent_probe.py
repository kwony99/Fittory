# pie_vent_probe.py - Play only, changes nothing saved: where to put the Shadow's vent in the boss arena (12/03 night, HANDOFF 29).
#   VT='pre' (pie_victory_test.py: throttle off), L_MainStage open, StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_vent_probe.py',encoding='utf-8').read(), {})
# 1 s after the call: the boss camera (BP_BossArena.BossCam = Cam_Boss) transform + FOV, the arena / door / drone home, actors high on the
#   far wall, line traces toward the far wall (+X) on a Y x Z grid (wall surface X, what was hit, normal)
#   -> 0.6 s later SceneCapture pictures (1280 x 720) from the boss camera and from EXTRA views (nothing is spawned or moved).
# Result: Saved/ClaudeSurvey/vent/probe.json + vp_*.png, log 'CLAUDE| VNP'
import unreal, json, os, time, math, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/vent'
os.makedirs(OUTD, exist_ok=True)
try:
    EXTRA
except NameError:
    EXTRA = []   # (name, location, rotator (roll, pitch, yaw), fov)
YS = list(range(-1050, 1051, 150))
ZS = list(range(700, 2201, 100))
def _L(*a):
    unreal.log('CLAUDE| VNP ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'stage': 'wait', 'cap': None, 'out': {}, 'err': None, 'next': 0.0}
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def r3(r):
    return [round(r.roll, 2), round(r.pitch, 2), round(r.yaw, 2)]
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
def trace(w, a, b, ignore):
    h = unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignore,
                                               unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h is not None else None
    if not t or not t[0]:
        return None
    act = t[9]
    return [round(t[5].x, 1), round(t[5].y, 1), round(t[5].z, 1), act.get_actor_label() if act else None,
            [round(t[7].x, 2), round(t[7].y, 2), round(t[7].z, 2)]]
def _stop(msg):
    if S['h'] is not None:
        unreal.unregister_slate_post_tick_callback(S['h'])
    S['out']['msg'] = msg
    S['out']['err'] = S['err']
    with open(OUTD + '/probe.json', 'w', encoding='utf-8') as f:
        json.dump(S['out'], f, ensure_ascii=False, indent=1)
    _L('stop', msg)
def _tick(dt):
    try:
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('Play stopped'); return
        if now < S['next']:
            return
        ars = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C'))
        if not ars:
            return
        ar = ars[0]
        cam = ar.get_editor_property('BossCam')
        cc = cam.get_editor_property('camera_component')
        if S['stage'] == 'wait':
            if now - S['t0'] < 1.0:
                return
            o = S['out']
            o['cam'] = {'label': cam.get_actor_label(), 'loc': v3(cc.get_world_location()), 'rot': r3(cc.get_world_rotation()),
                        'fov': round(cc.get_editor_property('field_of_view'), 2),
                        'aspect': round(cc.get_editor_property('aspect_ratio'), 3)}
            o['arena'] = {'loc': v3(ar.get_actor_location()), 'rot': r3(ar.get_actor_rotation()), 'scale': v3(ar.get_actor_scale3d())}
            for nm in ('DroneHome', 'DroneLaserPos', 'StunPos', 'TalkCamLoc', 'ShotALoc', 'ShotBLoc', 'ShotCLoc', 'WinCamLoc'):
                try:
                    o[nm] = v3(ar.get_editor_property(nm))
                except Exception as ex:
                    o[nm] = str(ex)[:60]
            for nm in ('HomeX', 'LaserFloorZ'):
                try:
                    o[nm] = round(float(ar.get_editor_property(nm)), 2)
                except Exception as ex:
                    o[nm] = str(ex)[:60]
            doors = []
            for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
                smc = a.static_mesh_component
                sm = smc.static_mesh if smc else None
                if sm and 'Door' in sm.get_name():
                    org, ext = a.get_actor_bounds(False)
                    doors.append({'label': a.get_actor_label(), 'mesh': sm.get_name(), 'loc': v3(a.get_actor_location()),
                                  'org': v3(org), 'ext': v3(ext)})
            o['doors'] = doors
            near = []
            for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
                l = a.get_actor_location()
                if 52500 < l.x < 53600 and -1400 < l.y < 1400 and l.z > 900:
                    org, ext = a.get_actor_bounds(False)
                    near.append({'label': a.get_actor_label(), 'cls': a.get_class().get_name(), 'loc': v3(l), 'org': v3(org), 'ext': v3(ext)})
            o['upper_far'] = near[:60]
            grid = {}
            for y in YS:
                for z in ZS:
                    h = trace(w, unreal.Vector(52300.0, float(y), float(z)), unreal.Vector(54500.0, float(y), float(z)), [])
                    grid['%d,%d' % (y, z)] = h
            o['grid'] = grid
            S['stage'] = 'cap'
            S['next'] = now + 0.6
            _L('probe done')
            return
        if S['stage'] == 'cap':
            loc = cc.get_world_location(); rot = cc.get_world_rotation(); fov = cc.get_editor_property('field_of_view')
            cap(w, ar, 'vp_boss', loc, rot, fov)
            for nm, l, r, f in EXTRA:
                cap(w, ar, 'vp_x_' + nm, unreal.Vector(*l), unreal.Rotator(roll=r[0], pitch=r[1], yaw=r[2]), f)
            _stop('ok')
    except Exception:
        S['err'] = traceback.format_exc()[-1500:]
        _L('ERR', S['err'])
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
