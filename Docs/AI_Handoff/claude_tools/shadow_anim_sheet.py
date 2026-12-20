# shadow_anim_sheet.py - pictures of Shadow's animations (2026-12-11, HANDOFF 60). Run DURING Play on L_Home.
#   Nothing in the level is changed: only the Play copy of Home_Shadow (tag ShadowPreview, Hidden In Game in the level) is shown,
#   posed at a few times of each anim and photographed by a SceneCapture that shows only it (same settings as skin_thumbs.py).
#   One pose per few frames: a Slate tick callback sets the pose, waits 3 frames, captures, goes on.
#   (The first version posed the EDITOR copy -> L_Home became "modified" and the pictures were black because the actor is
#    hidden in game. Do not pose editor actors for pictures. And never reload_packages the open map to undo it - that crashed
#    the editor on 12/11, HANDOFF 60.)
#   How: open L_Home, throttle off, StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/shadow_anim_sheet.py',encoding='utf-8').read(), {'P': {}})
#   then StopPIE when the log says 'stop'.
#   P: 'anims' (names in /Game/_Jelly/Characters/Shadow/Anims, default the 13 Shadow_*), 'fr' (fractions of the length, default
#      0 / 0.25 / 0.5 / 0.75), 'yaws' (camera directions in degrees around the actor, relative to its yaw, default [30]),
#      'w' 'h' (400 x 480), 'fov' 32, 'dist_h' (camera distance in model heights, 2.6), 'tz_h' (look-at height in model heights, 0.62)
#   PNGs: Saved/ClaudeSurvey/shadow/sheet/<anim>_<k>_y<yaw>.png, list sheet.json, log 'CLAUDE| SAS'
import unreal, os, json, math, traceback
P = globals().get('P') or {}
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/shadow/sheet/'
ADIR = '/Game/_Jelly/Characters/Shadow/Anims/'
NAMES = ['Shadow_Squat', 'Shadow_JumpSquat', 'Shadow_WideSquat', 'Shadow_Lunge', 'Shadow_SideLunge', 'Shadow_Oblique', 'Shadow_CrossCrunch',
         'Shadow_CrossBodyCrunch', 'Shadow_WaistRoll', 'Shadow_KneeRoll', 'Shadow_ShoulderRoll', 'Shadow_WristAnkleRoll', 'Shadow_Victory']
for k, v in dict(anims=NAMES, fr=[0.0, 0.25, 0.5, 0.75], yaws=[30.0], w=400, h=480, fov=32.0, dist_h=2.6, tz_h=0.62).items():
    P.setdefault(k, v)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
def L(*a):
    unreal.log('CLAUDE| SAS ' + ' '.join(str(x) for x in a))
S = {'h': None, 'items': [(n, f, y) for n in P['anims'] for f in P['fr'] for y in P['yaws']], 'i': 0, 'wait': 0, 'shots': [],
     'done': False, 'act': None, 'frame': None}
def game_world():
    w = UES.get_game_world()
    if w is None:
        raise RuntimeError('Play is not running - start Play on L_Home first')
    return w
def shadow(w):
    if S['act'] is None:
        acts = unreal.GameplayStatics.get_all_actors_with_tag(w, 'ShadowPreview')
        if not acts:
            raise RuntimeError('no ShadowPreview actor in the Play world (is L_Home open?)')
        a = acts[0]
        a.set_actor_hidden_in_game(False)
        smc = a.skeletal_mesh_component
        smc.set_hidden_in_game(False)
        smc.set_visibility(True)
        o, e = a.get_actor_bounds(False)
        base = o.z - e.z
        hgt = 2.0 * e.z
        S['act'] = a
        S['frame'] = {'loc': [round(a.get_actor_location().x, 1), round(a.get_actor_location().y, 1), round(a.get_actor_location().z, 1)],
                      'yaw': round(a.get_actor_rotation().yaw, 2), 'scale': round(a.get_actor_scale3d().z, 3),
                      'bounds_origin': [round(o.x, 1), round(o.y, 1), round(o.z, 1)], 'bounds_extent': [round(e.x, 1), round(e.y, 1), round(e.z, 1)],
                      'base': round(base, 1), 'height': round(hgt, 1)}
        L('shadow', S['frame'])
    return S['act']
def pose(item):
    smc = shadow(game_world()).skeletal_mesh_component
    a = unreal.load_asset(ADIR + item[0])
    ln = unreal.AnimationLibrary.get_sequence_length(a)
    smc.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    smc.play_animation(a, False)
    smc.set_position(float(item[1]) * ln, False)
    smc.stop()
def shoot(item):
    w = game_world()
    act = shadow(w)
    f = S['frame']
    b = act.get_actor_location()
    cx, cy = f['bounds_origin'][0], f['bounds_origin'][1]
    hgt = f['height']
    tz = f['base'] + P['tz_h'] * hgt
    yaw = math.radians(f['yaw'] + float(item[2]))
    d = P['dist_h'] * hgt
    cam = unreal.Vector(cx + d * math.cos(yaw), cy + d * math.sin(yaw), tz)
    rot = unreal.MathLibrary.find_look_at_rotation(cam, unreal.Vector(cx, cy, tz))
    c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=act)
    c.set_editor_property('capture_every_frame', False)
    c.set_editor_property('always_persist_rendering_state', True)
    c.set_editor_property('fov_angle', float(P['fov']))
    c.set_editor_property('primitive_render_mode', unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
    c.show_only_actor_components(act, False)
    c.set_editor_property('show_flag_settings', [unreal.EngineShowFlagsSetting(show_flag_name=n, enabled=False) for n in ('Fog', 'Atmosphere', 'VolumetricFog', 'Bloom', 'Vignette', 'MotionBlur')])
    c.set_world_location_and_rotation(cam, rot, False, True)
    rt = unreal.RenderingLibrary.create_render_target2d(w, int(P['w']), int(P['h']), unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
    c.set_editor_property('texture_target', rt)
    c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    for _ in range(3):
        c.capture_scene()
    fn = '%s_%d_y%d.png' % (item[0], P['fr'].index(item[1]), int(round(item[2])))
    unreal.RenderingLibrary.export_render_target(w, rt, OUT, fn)
    c.destroy_component(c)
    S['shots'].append([item[0], item[1], item[2], fn])
def finish(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    json.dump({'P': P, 'frame': S['frame'], 'shots': S['shots'], 'msg': msg}, open(OUT + 'sheet.json', 'w'), indent=1)
    L('stop', msg, 'shots', len(S['shots']))
def _tick(dt):
    if S['done']:
        return
    try:
        if S['i'] >= len(S['items']):
            finish('done'); return
        item = S['items'][S['i']]
        if S['wait'] == 0:
            pose(item); S['wait'] = 1
        elif S['wait'] < 4:
            S['wait'] += 1
        else:
            shoot(item); S['i'] += 1; S['wait'] = 0
    except Exception:
        L('ERR', traceback.format_exc().replace('\n', ' / '))
        finish('error')
try:
    game_world()
    os.makedirs(OUT, exist_ok=True)
    for fn in os.listdir(OUT):
        if fn.lower().endswith('.png'):
            os.remove(OUT + fn)
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    L('registered', len(S['items']))
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
