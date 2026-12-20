# locker2_backdrop.py - the locker room picture behind the 3D bunny (2026-11-24, HANDOFF 18-4). Not in Play, L_Home open:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/locker2_backdrop.py',encoding='utf-8').read())
# The locker mockup (n12) shows the bunny in a locker room. L_Home is the night factory, so the locker camera gets a post process
# material that replaces everything but the bunny with a painted room (Docs/UI_Source/Locker/textures_v2/T_Locker_RoomBg.png =
# n12 with the UI and the mockup bunny painted out, tools/make_locker_bg.py):
#  1) texture /Game/_Jelly/Home/Locker/T_Locker_RoomBg (sRGB off: it is mixed after the tonemapper, where colours are already
#     display values; BC7, no mips, never streamed)
#  2) material M_Home_LockerBackdrop: Post Process, after tonemapping.
#     mask = Home_Bunny in Custom Depth (4 taps 0.8 px apart = soft edge), picture UV = screen UV kept at 16:9 (cover by width,
#     same as the camera's horizontal FOV), colour = lerp(picture, scene, mask), then lerp(scene, that, Opacity) (Opacity 1)
#  3) HomeCamLocker: spot / FOV for the mockup framing + the material as its post process blendable (only seen through this camera;
#     BP_HomeManager switches cameras under a short black fade, so the picture never blends half way)
#  4) Home_Bunny renders Custom Depth (only it, so the mask is only the bunny)
#  5) HomeManager: LockerYaw 62 (bunny faces the camera like n12), bUnlockAll false (skins locked, HANDOFF 18-4)
#  then Save Current Level (= L_Home only). Log 'CLAUDE| LBD'
#  New picture only (make_locker_bg.py changed): py P={'tex_only':True}; exec(...)   (re-imports the texture, leaves the rest)
import unreal, traceback
def L(*a):
    unreal.log('CLAUDE| LBD ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
DEF = dict(cam=(-403.8, 211.8, 192.4), rot=(0.0, -20.7), fov=55.0, yaw=62.0, save=True, far=60000.0, tap=0.8, tex_only=False)
for k, v in DEF.items():
    P.setdefault(k, v)
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
DST = '/Game/_Jelly/Home/Locker'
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
def enum(cls, *names):
    for n in names:
        if hasattr(cls, n):
            return getattr(cls, n)
    raise RuntimeError('no %s in %s' % (names, cls))
try:
    if LES.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_name() != 'L_Home':
        raise RuntimeError('open L_Home first (now %s)' % world.get_name())
    # ---- 1) texture ----
    t = unreal.AssetImportTask()
    t.filename = ROOT + 'Docs/UI_Source/Locker/textures_v2/T_Locker_RoomBg.png'; t.destination_path = DST; t.destination_name = 'T_Locker_RoomBg'
    t.automated = True; t.save = False; t.replace_existing = True
    AT.import_asset_tasks([t])
    tex = unreal.load_asset(DST + '/T_Locker_RoomBg')
    if tex is None:
        raise RuntimeError('texture import failed')
    tex.set_editor_property('srgb', False)
    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_BC7)
    tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property('never_stream', True)
    EAL.save_asset(DST + '/T_Locker_RoomBg', only_if_is_dirty=False)
    L('texture', tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
    if P['tex_only']:
        L('DONE (texture only)')
        raise SystemExit
    # ---- 2) material ----
    mpath = DST + '/M_Home_LockerBackdrop'
    if EAL.does_asset_exist(mpath):
        EAL.delete_asset(mpath)
    mat = AT.create_asset('M_Home_LockerBackdrop', DST, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('material_domain', unreal.MaterialDomain.MD_POST_PROCESS)
    mat.set_editor_property('blendable_location', enum(unreal.BlendableLocation, 'BL_SCENE_COLOR_AFTER_TONEMAPPING', 'BL_AFTER_TONEMAPPING'))
    def X(cls, x, y):
        return MEL.create_material_expression(mat, cls, x, y)
    def C(a, ao, b, bi):
        if not MEL.connect_material_expressions(a, ao, b, bi):
            raise RuntimeError('connect failed %s.%s -> %s.%s' % (a.get_name(), ao, b.get_name(), bi))
    sp = X(unreal.MaterialExpressionScreenPosition, -2000, 0)
    vs = X(unreal.MaterialExpressionViewSize, -2000, 260)
    inv = X(unreal.MaterialExpressionDivide, -1800, 260); inv.set_editor_property('const_a', 1.0); C(vs, '', inv, 'B')
    # Custom Depth taps -> coverage
    ms = []
    for k, (dx, dy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        y = 480 + k * 220
        c2 = X(unreal.MaterialExpressionConstant2Vector, -1800, y); c2.set_editor_property('r', dx * P['tap']); c2.set_editor_property('g', dy * P['tap'])
        mu = X(unreal.MaterialExpressionMultiply, -1600, y); C(c2, '', mu, 'A'); C(inv, '', mu, 'B')
        ad = X(unreal.MaterialExpressionAdd, -1400, y); C(sp, 'ViewportUV', ad, 'A'); C(mu, '', ad, 'B')
        st = X(unreal.MaterialExpressionSceneTexture, -1200, y)
        st.set_editor_property('scene_texture_id', unreal.SceneTextureId.PPI_CUSTOM_DEPTH)
        C(ad, '', st, 'UVs')
        cm = X(unreal.MaterialExpressionComponentMask, -1000, y)
        for ch, on in (('r', True), ('g', False), ('b', False), ('a', False)):
            cm.set_editor_property(ch, on)
        C(st, 'Color', cm, '')
        sb = X(unreal.MaterialExpressionSubtract, -800, y); sb.set_editor_property('const_a', float(P['far'])); C(cm, '', sb, 'B')
        sa = X(unreal.MaterialExpressionSaturate, -600, y); C(sb, '', sa, '')
        ms.append(sa)
    a1 = X(unreal.MaterialExpressionAdd, -400, 560); C(ms[0], '', a1, 'A'); C(ms[1], '', a1, 'B')
    a2 = X(unreal.MaterialExpressionAdd, -400, 900); C(ms[2], '', a2, 'A'); C(ms[3], '', a2, 'B')
    a3 = X(unreal.MaterialExpressionAdd, -250, 700); C(a1, '', a3, 'A'); C(a2, '', a3, 'B')
    mask = X(unreal.MaterialExpressionMultiply, -100, 700); mask.set_editor_property('const_b', 0.25); C(a3, '', mask, 'A')
    # picture UV: x = screen x, y kept at 16:9 around the middle (cover by width)
    cu = X(unreal.MaterialExpressionCustom, -1600, -260)
    ci1 = unreal.CustomInput(); ci1.set_editor_property('input_name', 'UV')
    ci2 = unreal.CustomInput(); ci2.set_editor_property('input_name', 'VS')
    cu.set_editor_property('inputs', [ci1, ci2])
    cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    cu.set_editor_property('code', 'float k = (VS.y / max(VS.x, 1.0)) * 1.7777778;\nreturn float2(UV.x, 0.5 + (UV.y - 0.5) * k);')
    cu.set_editor_property('description', 'BackdropUV')
    C(sp, 'ViewportUV', cu, 'UV'); C(vs, '', cu, 'VS')
    tx = X(unreal.MaterialExpressionTextureSampleParameter2D, -1200, -300)
    tx.set_editor_property('parameter_name', 'Backdrop'); tx.set_editor_property('texture', tex)
    tx.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    C(cu, '', tx, 'UVs')
    pp = X(unreal.MaterialExpressionSceneTexture, -1200, -40)
    pp.set_editor_property('scene_texture_id', unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    pm = X(unreal.MaterialExpressionComponentMask, -1000, -40)
    for ch, on in (('r', True), ('g', True), ('b', True), ('a', False)):
        pm.set_editor_property(ch, on)
    C(pp, 'Color', pm, '')
    l1 = X(unreal.MaterialExpressionLinearInterpolate, -100, -200); C(tx, 'RGB', l1, 'A'); C(pm, '', l1, 'B'); C(mask, '', l1, 'Alpha')
    op = X(unreal.MaterialExpressionScalarParameter, -100, 100); op.set_editor_property('parameter_name', 'Opacity'); op.set_editor_property('default_value', 1.0)
    l2 = X(unreal.MaterialExpressionLinearInterpolate, 150, -100); C(pm, '', l2, 'A'); C(l1, '', l2, 'B'); C(op, '', l2, 'Alpha')
    if not MEL.connect_material_property(l2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError('emissive connect failed')
    MEL.recompile_material(mat)
    EAL.save_asset(mpath, only_if_is_dirty=False)
    L('material', mat.get_editor_property('material_domain'), mat.get_editor_property('blendable_location'), 'expressions', MEL.get_num_material_expressions(mat))
    # ---- 3) camera ----
    cam = find('HomeCamLocker')
    if cam is None:
        raise RuntimeError('no HomeCamLocker (add_locker_cam.py)')
    loc = unreal.Vector(*[float(v) for v in P['cam']])
    rot = unreal.Rotator(roll=0.0, pitch=float(P['rot'][0]), yaw=float(P['rot'][1]))
    cam.set_actor_location_and_rotation(loc, rot, False, True)
    cc = cam.get_editor_property('camera_component')
    cc.set_editor_property('field_of_view', float(P['fov'])); cc.set_editor_property('constrain_aspect_ratio', False)
    pps = cc.get_editor_property('post_process_settings')
    wb = unreal.WeightedBlendable(); wb.set_editor_property('weight', 1.0); wb.set_editor_property('object', mat)
    wbs = unreal.WeightedBlendables(); wbs.set_editor_property('array', [wb])
    pps.set_editor_property('weighted_blendables', wbs)
    cc.set_editor_property('post_process_settings', pps)
    cc.set_editor_property('post_process_blend_weight', 1.0)
    got = cc.get_editor_property('post_process_settings').get_editor_property('weighted_blendables').get_editor_property('array')
    L('camera', [round(v, 1) for v in (cam.get_actor_location().x, cam.get_actor_location().y, cam.get_actor_location().z)],
      round(cam.get_actor_rotation().yaw, 2), cc.get_editor_property('field_of_view'), 'blendables', [(b.get_editor_property('object').get_name() if b.get_editor_property('object') else None) for b in got])
    # ---- 4) bunny custom depth ----
    bun = find('Home_Bunny')
    smc = bun.skeletal_mesh_component
    smc.set_editor_property('render_custom_depth', True)
    L('bunny custom depth', smc.get_editor_property('render_custom_depth'), 'mesh', smc.get_editor_property('skeletal_mesh_asset').get_name())
    # ---- 5) manager ----
    mg = find('HomeManager')
    mg.set_editor_property('LockerYaw', float(P['yaw'])); mg.set_editor_property('bUnlockAll', False)
    L('manager', mg.get_editor_property('LockerYaw'), mg.get_editor_property('bUnlockAll'), mg.get_editor_property('LockerCam').get_actor_label())
    if P['save']:
        L('save level', LES.save_current_level())
    L('DONE')
except SystemExit:
    pass
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
