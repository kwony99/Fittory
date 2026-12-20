# train_backdrop.py - the gym picture behind the 3D bunny on the training screen (2026-11-24, HANDOFF 18-6). Not in Play, L_Home open:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/train_backdrop.py',encoding='utf-8').read())
#   check only (changes nothing):  py P={'steps':['check']}; exec(...)
# Same method as the locker (locker2_backdrop.py / HANDOFF 18-4): a post process material after the tonemapper keeps the bunny
# (Custom Depth) and paints everything else with a picture. The training picture = mockup n06 with the UI and the mockup bunny
# painted out (Docs/UI_Source/Training/tools/make_gym_train_bg.py -> textures/T_Gym_TrainBg.png, 1920x1080).
#   tex   : /Game/_Jelly/Home/Training/T_Gym_TrainBg (sRGB off, BC7, no mips, UI group, never streamed - like T_Locker_RoomBg)
#   mi    : /Game/_Jelly/Home/Training/MI_Home_GymBackdrop = M_Home_LockerBackdrop with Backdrop <- T_Gym_TrainBg
#   cam   : HomeCamTrain (the training camera of BP_HomeManager.TrainCam) moved so the 3D bunny stands where the mockup bunny
#           stands (feet on the ring centre at mockup y 740, standing head top y 270, centred), FOV 55, the MI as its blendable
#   check : projects the bunny (actor feet, head top 272 cm above, after BP_HomeManager.TrainYaw) through HomeCamTrain into
#           mockup pixels (1672x941) and traces the line of sight; PASS = centre x 836 +-25, feet y 740 +-20, head y 270 +-25, clear
#   save  : Save Current Level (L_Home only)
# Log 'CLAUDE| TBD'
import unreal, math, traceback
def L(*a):
    unreal.log('CLAUDE| TBD ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
DEF = dict(steps=['check', 'tex', 'mi', 'cam', 'check', 'save'], dist=929.0, height=155.0, pitch=0.0, fov=55.0,
           head=272.0, target=(836.0, 740.0, 270.0))
for k, v in DEF.items():
    P.setdefault(k, v)
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
DST = '/Game/_Jelly/Home/Training'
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

def check(world):
    cam = find('HomeCamTrain'); bun = find('Home_Bunny')
    b = bun.get_actor_location()
    feet = unreal.Vector(b.x, b.y, b.z); head = unreal.Vector(b.x, b.y, b.z + P['head'])
    fx, fy = project(cam, feet); hx, hy = project(cam, head)
    tx, tfy, thy = P['target']
    clear = True
    c = cam.get_actor_location()
    for z in (20.0, 90.0, 160.0, 240.0):
        r = unreal.SystemLibrary.line_trace_single(world, c, unreal.Vector(b.x, b.y, b.z + z), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                   True, [bun], unreal.DrawDebugTrace.NONE, True)
        hit, hr = (bool(r[0]), r[1]) if isinstance(r, tuple) else (r is not None, r)
        if hit:
            clear = False
            ha = hr.to_tuple()[9] if hr is not None else None
            L('blocked at z', z, 'by', ha.get_actor_label() if ha else '?')
    ok = abs(fx - tx) < 25 and abs(fy - tfy) < 20 and abs(hy - thy) < 25 and clear
    L('CHECK', 'PASS' if ok else 'FAIL', 'feet (%.0f, %.0f) head (%.0f, %.0f) target x %.0f feet %.0f head %.0f clear %s cam %s fov %.0f' %
      (fx, fy, hx, hy, tx, tfy, thy, clear, [round(v, 1) for v in (c.x, c.y, c.z)], cam.camera_component.field_of_view))
    return ok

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
            t = unreal.AssetImportTask()
            t.filename = ROOT + 'Docs/UI_Source/Training/textures/T_Gym_TrainBg.png'; t.destination_path = DST
            t.destination_name = 'T_Gym_TrainBg'; t.automated = True; t.save = False; t.replace_existing = True
            AT.import_asset_tasks([t])
            tex = unreal.load_asset(DST + '/T_Gym_TrainBg')
            if tex is None:
                raise RuntimeError('texture import failed')
            tex.set_editor_property('srgb', False)
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_BC7)
            tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property('never_stream', True)
            EAL.save_asset(DST + '/T_Gym_TrainBg', only_if_is_dirty=False)
            L('texture', tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), tex.get_editor_property('srgb'))
        elif step == 'mi':
            parent = unreal.load_asset('/Game/_Jelly/Home/Locker/M_Home_LockerBackdrop')
            tex = unreal.load_asset(DST + '/T_Gym_TrainBg')
            path = DST + '/MI_Home_GymBackdrop'
            mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else \
                AT.create_asset('MI_Home_GymBackdrop', DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, parent)
            MEL.set_material_instance_texture_parameter_value(mi, 'Backdrop', tex)
            MEL.update_material_instance(mi)
            EAL.save_asset(path, only_if_is_dirty=False)
            got = MEL.get_material_instance_texture_parameter_value(mi, 'Backdrop')
            L('mi', mi.get_name(), 'parent', mi.get_editor_property('parent').get_name(), 'Backdrop', got.get_name() if got else None)
        elif step == 'cam':
            cam = find('HomeCamTrain'); bun = find('Home_Bunny')
            b = bun.get_actor_location()
            loc = unreal.Vector(b.x - P['dist'], b.y, b.z + P['height'])
            cam.set_actor_location_and_rotation(loc, unreal.Rotator(roll=0.0, pitch=float(P['pitch']), yaw=0.0), False, True)
            cc = cam.camera_component
            cc.set_editor_property('field_of_view', float(P['fov'])); cc.set_editor_property('constrain_aspect_ratio', False)
            mi = unreal.load_asset(DST + '/MI_Home_GymBackdrop')
            pps = cc.get_editor_property('post_process_settings')
            wb = unreal.WeightedBlendable(); wb.set_editor_property('weight', 1.0); wb.set_editor_property('object', mi)
            wbs = unreal.WeightedBlendables(); wbs.set_editor_property('array', [wb])
            pps.set_editor_property('weighted_blendables', wbs)
            cc.set_editor_property('post_process_settings', pps)
            cc.set_editor_property('post_process_blend_weight', 1.0)
            got = cc.get_editor_property('post_process_settings').get_editor_property('weighted_blendables').get_editor_property('array')
            L('camera', [round(v, 1) for v in (loc.x, loc.y, loc.z)], 'fov', cc.get_editor_property('field_of_view'),
              'blendables', [(x.get_editor_property('object').get_name() if x.get_editor_property('object') else None) for x in got])
        elif step == 'save':
            L('save level', LES.save_current_level())
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
