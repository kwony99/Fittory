# home_backdrops2.py - home map backdrops from the designer's clean plates (2026-11-25, HANDOFF 19). Not in Play, L_Home open:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/home_backdrops2.py',encoding='utf-8').read())
#   check only (changes nothing):  py P={'steps':['check']}; exec(...)
# Same method as before (HANDOFF 18-4 / 18-6 / 18-7): each camera's post process MI (parent M_Home_LockerBackdrop, after the
# tonemapper) keeps the Custom-Depth bunny and paints the rest with a 1920x1080 picture. The pictures come from
# Docs/UI_Source/Backdrops/tools/make_backdrops.py (user's clean plates + rings like the mockups + contact shadows).
#   tex  : reimports by name (references stay): T_Gym_TrainBg, T_Gym_DoneBg (Home/Training), T_Locker_RoomBg (Home/Locker),
#          new T_Home_Bg (Home/Backdrops) -> sRGB off, BC7, no mips, UI group, never streamed;
#          T_UI_Gym_SetupBg (Home/UI/Textures, the UMG picture of WBP_TrainingSetup) keeps its own settings;
#          P['tex_only'] = ['T_Gym_TrainBg', ...] reimports only those (one picture changed: py P={'steps':['tex'],'tex_only':['T_Gym_TrainBg']})
#   mi   : /Game/_Jelly/Home/Backdrops/MI_Home_HomeBackdrop = M_Home_LockerBackdrop with Backdrop <- T_Home_Bg
#   cam  : HomeCam (yaw -10 kept, pitch 0, FOV 55, MI_Home_HomeBackdrop) and HomeCamTrain (yaw 0, FOV 55) placed so the 3D
#          bunny's feet (actor origin) and the point P['head'] cm above them land on the targets (mockup px 1672x941);
#          HomeCamDone / HomeCamLocker are not moved (their pictures keep the n08 / n12 places)
#   grade: camera post process (before the backdrop, so only the 3D bunny changes) - the bright gym gets a warmer (cream)
#          bunny: White Temp P['grade'][cam] on HomeCamTrain / HomeCamDone (6500 = neutral, higher = warmer). 9000 picked from a
#          Play sweep 6500 / 7000 / 8000 / 9000 / 10500 (Saved/ClaudeSurvey/bg/grade_sweep_plan.py): 7000 barely shows, 10500 turns beige
#   check: projects feet and head of the bunny through every home camera + line of sight + blendable + texture sizes
#   save : textures / MI saved in 'tex' / 'mi'; Save Current Level (L_Home only)
# Log 'CLAUDE| HB2'
import unreal, math, traceback
def L(*a):
    unreal.log('CLAUDE| HB2 ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
DEF = dict(steps=['check', 'tex', 'mi', 'cam', 'grade', 'check', 'save'], fov=55.0, head=272.0,
           grade={'HomeCamTrain': 9000.0, 'HomeCamDone': 9000.0},
           cams={'HomeCam': dict(yaw=-10.0, target=(452.0, 814.0, 289.0), mi='/Game/_Jelly/Home/Backdrops/MI_Home_HomeBackdrop'),
                 'HomeCamTrain': dict(yaw=0.0, target=(830.0, 760.0, 290.0), mi='/Game/_Jelly/Home/Training/MI_Home_GymBackdrop')},
           targets={'HomeCamDone': (448.0, 778.0, 256.0), 'HomeCamLocker': (620.0, 822.0, None)})
for k, v in DEF.items():
    P.setdefault(k, v)
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
TEX = [('Docs/UI_Source/Training/textures/T_Gym_TrainBg.png', '/Game/_Jelly/Home/Training', 'T_Gym_TrainBg', 'backdrop'),
       ('Docs/UI_Source/Training/textures/T_Gym_DoneBg.png', '/Game/_Jelly/Home/Training', 'T_Gym_DoneBg', 'backdrop'),
       ('Docs/UI_Source/Locker/textures_v2/T_Locker_RoomBg.png', '/Game/_Jelly/Home/Locker', 'T_Locker_RoomBg', 'backdrop'),
       ('Docs/UI_Source/Backdrops/textures/T_Home_Bg.png', '/Game/_Jelly/Home/Backdrops', 'T_Home_Bg', 'backdrop'),
       ('Docs/UI_Source/Training/textures/T_UI_Gym_SetupBg.png', '/Game/_Jelly/Home/UI/Textures', 'T_UI_Gym_SetupBg', 'keep')]
KEEP_PROPS = ['srgb', 'compression_settings', 'mip_gen_settings', 'lod_group', 'never_stream', 'filter']
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

def find(label):
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    return None

def project(cam, p):
    """world point -> mockup pixels (1672 x 941) through a CameraActor (horizontal FOV, 16:9)."""
    c = cam.get_actor_location(); r = cam.get_actor_rotation()
    f = r.get_forward_vector(); rt = r.get_right_vector(); up = r.get_up_vector()
    d = unreal.Vector(p.x - c.x, p.y - c.y, p.z - c.z)
    xc = d.dot(f); yc = d.dot(rt); zc = d.dot(up)
    th = math.tan(math.radians(cam.camera_component.field_of_view) / 2.0)
    tv = th * 9.0 / 16.0
    return (0.5 + 0.5 * (yc / xc) / th) * 1672.0, (0.5 - 0.5 * (zc / xc) / tv) * 941.0

def solve(b, yaw, target):
    """camera location (given yaw, pitch 0, FOV P['fov']) that puts the feet at target x / y and the head point at target head y"""
    tx, tfy, thy = target
    th = math.tan(math.radians(P['fov']) / 2.0); tv = th * 9.0 / 16.0
    dtv = 470.5 * P['head'] / (tfy - thy)          # depth * tv
    d = dtv / tv
    hc = (tfy - 470.5) / 470.5 * dtv               # camera height above the feet
    yc = (tx - 836.0) / 836.0 * d * th             # bunny along the camera's right vector
    s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    return unreal.Vector(b.x - d * c + yc * s, b.y - d * s - yc * c, b.z + hc)

def blendables(cam):
    bl = cam.camera_component.get_editor_property('post_process_settings').get_editor_property('weighted_blendables').get_editor_property('array')
    return [(x.get_editor_property('object').get_name() if x.get_editor_property('object') else None, x.get_editor_property('weight')) for x in bl]

def check(world):
    bun = find('Home_Bunny'); b = bun.get_actor_location()
    feet = unreal.Vector(b.x, b.y, b.z); head = unreal.Vector(b.x, b.y, b.z + P['head'])
    allok = True
    tg = dict(P['targets']); tg.update({k: v['target'] for k, v in P['cams'].items()})
    for name, t in tg.items():
        cam = find(name)
        if cam is None:
            L('CHECK FAIL missing', name); allok = False; continue
        fx, fy = project(cam, feet); hx, hy = project(cam, head)
        clear = True; c = cam.get_actor_location()
        for z in (20.0, 90.0, 160.0, 240.0):
            r = unreal.SystemLibrary.line_trace_single(world, c, unreal.Vector(b.x, b.y, b.z + z), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                       True, [bun], unreal.DrawDebugTrace.NONE, True)
            hit, hr = (bool(r[0]), r[1]) if isinstance(r, tuple) else (r is not None, r)
            if hit:
                clear = False
                ha = hr.to_tuple()[9] if hr is not None else None
                L('  ', name, 'blocked at z', z, 'by', ha.get_actor_label() if ha else '?')
        ok = abs(fx - t[0]) < 25 and abs(fy - t[1]) < 20 and (t[2] is None or abs(hy - t[2]) < 25) and clear and bool(blendables(cam))
        allok = allok and ok
        rot = cam.get_actor_rotation()
        L('CHECK', 'PASS' if ok else 'FAIL', name, 'feet (%.0f, %.0f) head (%.0f, %.0f) target %s clear %s cam %s rot %s fov %.0f blend %s' %
          (fx, fy, hx, hy, t, clear, [round(v, 1) for v in (c.x, c.y, c.z)], [round(v, 1) for v in (rot.pitch, rot.yaw)],
           cam.camera_component.field_of_view, blendables(cam)))
    for png, d, n, kind in TEX:
        t = unreal.load_asset(d + '/' + n) if EAL.does_asset_exist(d + '/' + n) else None
        L('  tex', n, (t.blueprint_get_size_x(), t.blueprint_get_size_y(), t.get_editor_property('srgb'), str(t.get_editor_property('compression_settings'))) if t else 'missing')
    L('CHECK ALL', 'PASS' if allok else 'FAIL')
    return allok

try:
    if LES.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_name() != 'L_Home':
        raise RuntimeError('open L_Home first (now %s)' % world.get_name())
    for step in P['steps']:
        if step == 'check':
            check(world)
        elif step == 'tex':
            for png, d, n, kind in TEX:
                if P.get('tex_only') and n not in P['tex_only']:
                    continue
                path = d + '/' + n
                keep = {}
                if kind == 'keep' and EAL.does_asset_exist(path):
                    old = unreal.load_asset(path)
                    keep = {p: old.get_editor_property(p) for p in KEEP_PROPS}
                t = unreal.AssetImportTask()
                t.filename = ROOT + png; t.destination_path = d; t.destination_name = n
                t.automated = True; t.save = False; t.replace_existing = True
                AT.import_asset_tasks([t])
                tex = unreal.load_asset(path)
                if tex is None:
                    raise RuntimeError('texture import failed: ' + n)
                if kind == 'backdrop':
                    tex.set_editor_property('srgb', False)
                    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_BC7)
                    tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
                    tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
                    tex.set_editor_property('never_stream', True)
                else:
                    for p, v in keep.items():
                        tex.set_editor_property(p, v)
                EAL.save_asset(path, only_if_is_dirty=False)
                L('texture', n, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), 'srgb', tex.get_editor_property('srgb'),
                  str(tex.get_editor_property('compression_settings')), 'kept' if keep else '')
        elif step == 'mi':
            parent = unreal.load_asset('/Game/_Jelly/Home/Locker/M_Home_LockerBackdrop')
            tex = unreal.load_asset('/Game/_Jelly/Home/Backdrops/T_Home_Bg')
            path = '/Game/_Jelly/Home/Backdrops/MI_Home_HomeBackdrop'
            mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else \
                AT.create_asset('MI_Home_HomeBackdrop', '/Game/_Jelly/Home/Backdrops', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, parent)
            MEL.set_material_instance_texture_parameter_value(mi, 'Backdrop', tex)
            MEL.update_material_instance(mi)
            EAL.save_asset(path, only_if_is_dirty=False)
            got = MEL.get_material_instance_texture_parameter_value(mi, 'Backdrop')
            L('mi', mi.get_name(), 'parent', mi.get_editor_property('parent').get_name(), 'Backdrop', got.get_name() if got else None)
        elif step == 'cam':
            bun = find('Home_Bunny'); b = bun.get_actor_location()
            for name, cfg in P['cams'].items():
                cam = find(name)
                loc = solve(b, cfg['yaw'], cfg['target'])
                cam.set_actor_location_and_rotation(loc, unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(cfg['yaw'])), False, True)
                cc = cam.camera_component
                cc.set_editor_property('field_of_view', float(P['fov'])); cc.set_editor_property('constrain_aspect_ratio', False)
                mi = unreal.load_asset(cfg['mi'])
                pps = cc.get_editor_property('post_process_settings')
                wb = unreal.WeightedBlendable(); wb.set_editor_property('weight', 1.0); wb.set_editor_property('object', mi)
                wbs = unreal.WeightedBlendables(); wbs.set_editor_property('array', [wb])
                pps.set_editor_property('weighted_blendables', wbs)
                cc.set_editor_property('post_process_settings', pps)
                cc.set_editor_property('post_process_blend_weight', 1.0)
                L('camera', name, [round(v, 1) for v in (loc.x, loc.y, loc.z)], 'yaw', cfg['yaw'], 'fov', cc.field_of_view, 'blend', blendables(cam))
        elif step == 'grade':
            for name, temp in P['grade'].items():
                cc = find(name).camera_component
                pps = cc.get_editor_property('post_process_settings')
                pps.set_editor_property('override_white_temp', temp is not None)
                if temp is not None:
                    pps.set_editor_property('white_temp', float(temp))
                cc.set_editor_property('post_process_settings', pps)
                got = cc.get_editor_property('post_process_settings')
                L('grade', name, 'white temp', got.get_editor_property('override_white_temp'), got.get_editor_property('white_temp'))
        elif step == 'save':
            L('save level', LES.save_current_level())
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
