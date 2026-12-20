# skin_pose_check.py - read-only QA (2026-11-20, HANDOFF 16): every skin in game poses (run front / run back / squat / victory)
#  L_Home Home_Bunny wears each skin, a show-only SceneCapture takes a small picture per pose -> Saved/ClaudeSurvey/skins/poses/
#  Runs by itself on editor ticks (one console line). JOBS_OVERRIDE=[(name, skin, anim, fraction, cam yaw)] for other shots.
#  Run: py JOBS_OVERRIDE=None; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/skin_pose_check.py',encoding='utf-8').read())
#  Changing Home_Bunny marks L_Home dirty even though it is put back -> afterwards Save Current Level (L_Home only) or leave it unsaved Home_Bunny gets its mesh + anim back at the end. Not during Play. Log 'CLAUDE| SPC'
import unreal, os, json, math, traceback
def L(*a):
    unreal.log('CLAUDE| SPC ' + ' '.join(str(x) for x in a))
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/skins/poses/'
SKINS = [('Default', '/Game/_SourceArt/bunny_v3/SK_Bunny_V4'), ('Cook', '/Game/_Jelly/Skins/Cook/SK_Bunny_Cook'),
         ('Explorer', '/Game/_Jelly/Skins/Explorer/SK_Bunny_Explorer'), ('Police', '/Game/_Jelly/Skins/Police/SK_Bunny_Police'),
         ('Sailor', '/Game/_Jelly/Skins/Sailor/SK_Bunny_Sailor'), ('Winter', '/Game/_Jelly/Skins/Winter/SK_Bunny_Winter')]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
G = globals()
def find_actor(label):
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    raise RuntimeError('no actor ' + label)
def throttle(on):
    s = unreal.find_object(None, '/Script/UnrealEd.Default__EditorPerformanceSettings')
    unreal.ToolsetLibrary.set_object_properties(s, json.dumps({'bThrottleCPUWhenNotForeground': bool(on)}))
def anims():
    cdo = unreal.get_default_object(unreal.load_class(None, '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C'))
    squat = cdo.get_editor_property('SquatAnim'); show = cdo.get_editor_property('ShowAnim')
    names = unreal.EditorAssetLibrary.list_assets('/Game/_SourceArt/bunny_v3/Anims', recursive=True, include_folder=False)
    runs = sorted([n for n in names if 'run' in n.split('/')[-1].lower()], key=lambda n: (len(n.split('/')[-1]), n))
    L('run candidates', runs[:8])
    run = unreal.load_asset(runs[0].split('.')[0]) if runs else None
    return [('run_front', run, 0.30, 152.0), ('run_back', run, 0.30, 332.0), ('squat', squat, 0.50, 152.0), ('victory', show, 0.40, 152.0)]
def pose(skin, anim, frac):
    smc = find_actor('Home_Bunny').skeletal_mesh_component
    smc.set_skeletal_mesh_asset(unreal.load_asset(skin))
    smc.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    smc.play_animation(anim, False)
    smc.set_position(float(anim.get_play_length() * frac), False)
    smc.stop()
def shoot(name, dir_yaw):
    world = UES.get_editor_world(); bun = find_actor('Home_Bunny')
    o, e = bun.get_actor_bounds(False)
    if not G['SPC'].get('ext'):
        G['SPC']['ext'] = [round(o.z, 1), round(e.x, 1), round(e.y, 1), round(e.z, 1)]; L('bounds o.z / extent', G['SPC']['ext'])
    yaw = math.radians(dir_yaw); d = max(e.z * 1.2, 60.0) / math.tan(math.atan(math.tan(math.radians(15.0)) * 576.0 / 480.0))
    cam = unreal.Vector(o.x + d * math.cos(yaw), o.y + d * math.sin(yaw), o.z)
    rot = unreal.MathLibrary.find_look_at_rotation(cam, unreal.Vector(o.x, o.y, o.z))
    c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=bun)
    c.set_editor_property('capture_every_frame', False)
    c.set_editor_property('always_persist_rendering_state', True)
    c.set_editor_property('fov_angle', 30.0)
    c.set_editor_property('primitive_render_mode', unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
    c.show_only_actor_components(bun, False)
    c.set_editor_property('show_flag_settings', [unreal.EngineShowFlagsSetting(show_flag_name=n, enabled=False) for n in ('Fog', 'Atmosphere', 'VolumetricFog', 'Bloom', 'Vignette', 'MotionBlur')])
    c.set_world_location_and_rotation(cam, rot, False, True)
    rt = unreal.RenderingLibrary.create_render_target2d(world, 480, 576, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
    c.set_editor_property('texture_target', rt)
    c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    for k in range(3):
        c.capture_scene()
    unreal.RenderingLibrary.export_render_target(world, rt, OUT, 'pose_%s.png' % name)
    c.destroy_component(c)
def tick(dt):
    S = G['SPC']
    try:
        if S['done']:
            return
        S['n'] += 1
        if S['n'] < S['next']:
            return
        if S['k'] >= len(S['jobs']):
            smc = find_actor('Home_Bunny').skeletal_mesh_component
            smc.set_skeletal_mesh_asset(S['mesh']); smc.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            smc.play_animation(S['anim'], True); smc.set_position(0.0, False)
            S['done'] = True; unreal.unregister_slate_post_tick_callback(S['h']); throttle(True)
            json.dump({'jobs': [j[0] for j in S['jobs']], 'shots': S['shots']}, open(OUT + 'poses.json', 'w'), indent=1)
            L('DONE', len(S['shots']), 'restored', S['mesh'].get_name(), S['anim'].get_name() if S['anim'] else None)
            return
        name, skin, anim, frac, yaw = S['jobs'][S['k']]
        if not S['posed']:
            pose(skin, anim, frac); S['posed'] = True; S['next'] = S['n'] + 6
        else:
            shoot(name, yaw); S['shots'].append(name); S['posed'] = False; S['k'] += 1; S['next'] = S['n'] + 1
    except Exception:
        L('ERR', traceback.format_exc().replace('\n', ' / '))
        S['done'] = True; unreal.unregister_slate_post_tick_callback(S['h']); throttle(True)
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    os.makedirs(OUT, exist_ok=True)
    smc0 = find_actor('Home_Bunny').skeletal_mesh_component
    A = anims()
    L('anims', [(a[0], a[1].get_path_name() if a[1] else None) for a in A])
    jobs = [(sk + '_' + p, path, an, fr, yw) for (sk, path) in SKINS for (p, an, fr, yw) in A if an]
    try:
        JOBS_OVERRIDE
    except NameError:
        JOBS_OVERRIDE = None
    if JOBS_OVERRIDE:   # [(name, skin path, anim path, fraction, camera yaw), ...]
        jobs = [(n, sp, unreal.load_asset(ap), fr, yw) for (n, sp, ap, fr, yw) in JOBS_OVERRIDE]
    G['SPC'] = {'jobs': jobs, 'k': 0, 'n': 0, 'next': 2, 'posed': False, 'done': False, 'shots': [],
                'mesh': smc0.get_editor_property('skeletal_mesh_asset'), 'anim': smc0.get_editor_property('animation_data').get_editor_property('anim_to_play')}
    throttle(False)
    G['SPC']['h'] = unreal.register_slate_post_tick_callback(tick)
    L('registered', len(jobs), 'jobs')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
