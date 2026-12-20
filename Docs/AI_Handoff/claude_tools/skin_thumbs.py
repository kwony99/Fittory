# skin_thumbs.py - card pictures of the 6 bunny skins (2026-11-20, HANDOFF 16)
#  L_Home's Home_Bunny wears each skin in turn (home lights = the same look as the stage), a SceneCapture that shows only
#  the bunny takes two pictures per skin: FinalColorLDR (colour over black) and SceneColorHDR (alpha = inverse opacity).
#  The PNGs go to Saved/ClaudeSurvey/skins/thumbs/ and are cut out / composed into UI textures outside Unreal
#  (Docs/UI_Source/Locker/tools/make_thumbs.py). Home_Bunny gets SK_Bunny_V4 + its fight idle back at the end.
#  The mesh swap needs a frame to update the pose -> one console line per picture:
#    py P={'step':'begin'}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/skin_thumbs.py',encoding='utf-8').read())   (puts on skin 0)
#    py P={'step':'shot'}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/skin_thumbs.py',encoding='utf-8').read())    x6 (shoot, put on the next skin)
#  Not during Play. Do not save L_Home in the middle (the bunny wears a skin); after the last 'shot' it is V4 again.
#  Log 'CLAUDE| THB'
import unreal, os, json, math, traceback
def L(*a):
    unreal.log('CLAUDE| THB ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/skins/thumbs/'
DEF = dict(step='begin', w=800, h=960, ss=2, dist=700.0, dir_yaw=152.0, cz=180.0, tz=180.0, fov=30.0,
           anim='/Game/_SourceArt/bunny_v3/Anims/Idle_V3', t=0.5, ev=None, only=None, tag='')
for k, v in DEF.items():
    P.setdefault(k, v)
SKINS = [('Default', '/Game/_SourceArt/bunny_v3/SK_Bunny_V4'), ('Cook', '/Game/_Jelly/Skins/Cook/SK_Bunny_Cook'),
         ('Explorer', '/Game/_Jelly/Skins/Explorer/SK_Bunny_Explorer'), ('Police', '/Game/_Jelly/Skins/Police/SK_Bunny_Police'),
         ('Sailor', '/Game/_Jelly/Skins/Sailor/SK_Bunny_Sailor'), ('Winter', '/Game/_Jelly/Skins/Winter/SK_Bunny_Winter')]
if P['only']:
    SKINS = [s for s in SKINS if s[0] in P['only']]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
G = globals()
def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))
def find_actor(label):
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    raise RuntimeError('no actor ' + label)
def put_on(i):
    bun = find_actor('Home_Bunny'); smc = bun.skeletal_mesh_component
    smc.set_skeletal_mesh_asset(unreal.load_asset(SKINS[i][1]))
    smc.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    smc.play_animation(unreal.load_asset(P['anim']), False)
    smc.set_position(float(P['t']), False)
    smc.stop()
    L('wearing', SKINS[i][0])
def shoot(i):
    world = UES.get_editor_world()
    bun = find_actor('Home_Bunny')
    b = bun.get_actor_location()
    yaw = math.radians(P['dir_yaw'])
    cam = V(b.x + P['dist'] * math.cos(yaw), b.y + P['dist'] * math.sin(yaw), P['cz'])
    rot = unreal.MathLibrary.find_look_at_rotation(cam, V(b.x, b.y, P['tz']))
    W, H = int(P['w'] * P['ss']), int(P['h'] * P['ss'])
    c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=bun)
    c.set_editor_property('capture_every_frame', False)
    c.set_editor_property('always_persist_rendering_state', True)
    c.set_editor_property('fov_angle', float(P['fov']))
    c.set_editor_property('primitive_render_mode', unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
    c.show_only_actor_components(bun, False)   # (show_only_actors cannot be set on this unregistered component from Python)
    c.set_editor_property('show_flag_settings', [unreal.EngineShowFlagsSetting(show_flag_name=n, enabled=False) for n in ('Fog', 'Atmosphere', 'VolumetricFog', 'Bloom', 'Vignette', 'MotionBlur')])
    pps = c.get_editor_property('post_process_settings')
    pps.set_editor_property('override_vignette_intensity', True); pps.set_editor_property('vignette_intensity', 0.0)
    pps.set_editor_property('override_bloom_intensity', True); pps.set_editor_property('bloom_intensity', 0.0)
    if P['ev'] is not None:
        pps.set_editor_property('override_auto_exposure_method', True); pps.set_editor_property('auto_exposure_method', unreal.AutoExposureMethod.AEM_MANUAL)
        pps.set_editor_property('override_auto_exposure_apply_physical_camera_exposure', True); pps.set_editor_property('auto_exposure_apply_physical_camera_exposure', False)
        pps.set_editor_property('override_auto_exposure_bias', True); pps.set_editor_property('auto_exposure_bias', float(P['ev']))
    c.set_editor_property('post_process_settings', pps)
    c.set_world_location_and_rotation(cam, rot, False, True)
    name = SKINS[i][0] + P['tag']
    for src, fmt, suf in [(unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR, unreal.TextureRenderTargetFormat.RTF_RGBA8, 'ldr'),
                          (unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR, unreal.TextureRenderTargetFormat.RTF_RGBA8, 'hdr')]:
        rt = unreal.RenderingLibrary.create_render_target2d(world, W, H, fmt, unreal.LinearColor(0, 0, 0, 1), False)
        c.set_editor_property('texture_target', rt)
        c.set_editor_property('capture_source', src)
        for k in range(3):
            c.capture_scene()
        unreal.RenderingLibrary.export_render_target(world, rt, OUT, 'thumb_%s_%s.png' % (name, suf))
    c.destroy_component(c)
    G['THB']['cams'][name] = [[cam.x, cam.y, cam.z], [rot.pitch, rot.yaw, rot.roll], P['fov'], W, H]
    L('shot', name, [round(cam.x, 1), round(cam.y, 1), round(cam.z, 1)], [round(rot.pitch, 2), round(rot.yaw, 2)])
def restore():
    bun = find_actor('Home_Bunny'); smc = bun.skeletal_mesh_component
    st = G['THB']
    smc.set_skeletal_mesh_asset(st['mesh'])
    smc.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    smc.play_animation(st['anim'], True)
    smc.set_position(0.0, False)
    L('restored', st['mesh'].get_name(), st['anim'].get_name())
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    os.makedirs(OUT, exist_ok=True)
    if P['step'] == 'begin':
        smc = find_actor('Home_Bunny').skeletal_mesh_component
        G['THB'] = {'i': 0, 'mesh': smc.get_editor_property('skeletal_mesh_asset'),
                    'anim': smc.get_editor_property('animation_data').get_editor_property('anim_to_play'), 'cams': {}}
        put_on(0)
    elif P['step'] == 'shot':
        st = G['THB']
        shoot(st['i'])
        st['i'] += 1
        if st['i'] < len(SKINS):
            put_on(st['i'])
        else:
            restore()
            json.dump({'P': {k: P[k] for k in DEF}, 'cams': st['cams']}, open(OUT + 'thumbs%s.json' % P['tag'], 'w'), indent=1)
            L('DONE')
    elif P['step'] == 'restore':
        restore()
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
