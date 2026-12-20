# build_home_level.py - L_Home (home screen map, 2026-11-20, HANDOFF 15): home GLB meshes placed like mockup 6, night lights,
# screen-space sky behind the window, yellow ring + crown on the floor, the bunny (fight idle) on the ring, cameras HomeCam /
# HomeCamTrain, HomeCamLocker (locker, HANDOFF 16), BP_HomeManager (refs) and World Settings GameMode GM_Home. Re-runnable: deletes actors tagged 'HomeBuild' and
# places them again, then saves only L_Home (Save Current Level). Not during Play.
# Placement of the bunny/ring/cabinet/camera comes from the mockup screen positions (Docs/UI_Source/Home/tools/layout.py).
# Light colours: unreal.Color positional order is B,G,R -> always C(r, g, b) (keywords).
# Exposure is tuned against Play (Lumen makes Play about 1 stop brighter than the SceneCapture preview).
# Overrides: py P={'ev':3.0}; exec(open(r'...build_home_level.py',encoding='utf-8').read())   (always pass P={} or a full dict)
# Preview: Saved/ClaudeSurvey/home/prev_<P['tag']>.png and prev_<tag>_train.png (SceneCapture). Log 'CLAUDE| HLV'
# The preview adds a SceneCapture component for a moment, so the L_Home tab shows '*' afterwards: the file on disk is
# already saved before the preview, so this '*' can be ignored (Ctrl+S on L_Home saves the same content).
# Textures T_Home_FloorMark / T_Home_SkyScreen are imported from Docs/UI_Source/Home/level/ only when the asset is missing.
# Run: py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_home_level.py',encoding='utf-8').read())
import unreal, math, os, traceback
def L(*a):
    unreal.log('CLAUDE| HLV ' + ' '.join(str(x) for x in a))
MAP = '/Game/_Jelly/Maps/L_Home'
H = '/Game/_Jelly/Home'
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')   # e.g. C:/UnrealProjects/Capstone1_Project/
TEX = ROOT + 'Docs/UI_Source/Home/level/'
TEX4 = TEX
PREV = ROOT + 'Saved/ClaudeSurvey/home'
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
try:
    P
except NameError:
    P = {}
DEF = dict(tag='final', wall_x=700.0, wall_yaw=90.0, wall_s=6.3, floor_x=150.0, floor_s=8.5,
           conv_x=850.0, conv_y=40.0, conv_s=5.8, cab_x=480.0, cab_y=-522.0, cab_yaw=90.0, cab_s=0.6,
           lamp1=(880.0, -96.0, 180.0), lamp2=(880.0, 250.0, 180.0), lamp_s=0.3, lamp_yaw=0.0,
           mark=(338.9, -222.4), mark_s=(1.569, 5.91), mark_yaw=-10.0,
           sky=(900.0, -760.0, 350.0), sky_s=(12.0, 5.0), sky_int=0.30, sky_dir='v4', sky_reimport=False,
           cam=(-120.0, 60.0, 215.0), cam_rot=(-4.0, -10.0), cam_fov=80.0, ev=2.8, save=True,
           fog=(0.002, 0.004, 0.009), fog_density=0.02, fill=1.6, fill_col=(185, 195, 225), fill_rot=(-32.0, -45.0), skyl=1.0, skyl_col=(190, 205, 235), moon=40.0, moon_col=(140, 175, 255),
           filler=(-30.0, -600.0, 300.0), filler_s=(10.0, 0.75, 6.0), filler_col=(0.05, 0.08, 0.14), vignette=0.6, floor_tint=(3.5, 3.8, 4.5),
           lamp_i=10.0, lamp_off=(-30.0, 0.0, 30.0), lamp_glow=0.42,
           bunny=(408.6, -220.2, 0.0), bunny_yaw=42.1, bunny_s=2.127, bunny_anim='/Game/_SourceArt/bunny_v3/Anims/Idle_V3', bunny_t=0.0,
           key=18.0, key_col=(255, 192, 142), train_cam=(-220.0, -220.0, 225.0), train_rot=(-7.0, 0.0), train_fov=80.0, train_yaw=90.0, rim=20.0, floor_rough=0.33, wall_metal=0.3,
           backdrop=True, backdrop_y=(720.0, 25.6),
           locker_cam=(-312.0, 163.0, 197.9), locker_rot=(0.0, -22.2), locker_fov=55.0, locker_yaw=52.0)
for k, v in DEF.items():
    P.setdefault(k, v)
def mesh(n):
    return H + '/' + n + '/' + n + '/StaticMeshes/' + n
def mi(n):
    return unreal.load_asset(H + '/' + n + '/' + n + '/Materials/' + n + '_material_0')
def C(r, g, b):
    return unreal.Color(r=int(r), g=int(g), b=int(b), a=255)
def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))
def R(pitch, yaw, roll=0.0):
    return unreal.Rotator(roll=float(roll), pitch=float(pitch), yaw=float(yaw))
def tagit(a, label):
    a.set_actor_label(label)
    a.tags = [unreal.Name('HomeBuild')]
    a.set_folder_path(unreal.Name('Home'))
    return a
def sm_actor(label, mpath, loc, rot, scale):
    a = EAS.spawn_actor_from_object(unreal.load_asset(mpath), loc, rot)
    a.set_actor_scale3d(scale)
    return tagit(a, label)
def import_png(fn, dest, src=None):
    name = fn.split('.')[0]
    path = dest + '/' + name
    if not EAL.does_asset_exist(path):
        t = unreal.AssetImportTask()
        t.filename = (src or TEX) + fn; t.destination_path = dest; t.automated = True; t.save = True; t.replace_existing = True
        AT.import_asset_tasks([t])
    return unreal.load_asset(path)
def new_material(name):
    path = H + '/Materials/' + name
    if EAL.does_asset_exist(path):
        return None, path
    return AT.create_asset(name, H + '/Materials', unreal.Material, unreal.MaterialFactoryNew()), path
try:
    # ---- level ----
    world = UES.get_editor_world()
    cur = world.get_path_name() if world else ''
    if not cur.startswith(MAP):
        if EAL.does_asset_exist(MAP):
            LES.load_level(MAP)
        else:
            LES.new_level(MAP, False)
        world = UES.get_editor_world()
    L('level', world.get_path_name())
    # ---- textures + materials ----
    t_mark = import_png('T_Home_FloorMark.png', H + '/Textures')
    sky_src = TEX4
    if P['sky_reimport'] and EAL.does_asset_exist(H + '/Textures/T_Home_SkyScreen'):
        t = unreal.AssetImportTask(); t.filename = sky_src + 'T_Home_SkyScreen.png'; t.destination_path = H + '/Textures'
        t.automated = True; t.save = True; t.replace_existing = True; t.replace_existing_settings = False
        AT.import_asset_tasks([t]); L('sky reimport', sky_src)
    t_skys = import_png('T_Home_SkyScreen.png', H + '/Textures', sky_src)
    if t_skys.get_editor_property('mip_gen_settings') != unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS:
        t_skys.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        t_skys.set_editor_property('never_stream', True)
        EAL.save_asset(H + '/Textures/T_Home_SkyScreen', only_if_is_dirty=False)
    m, p_mark = new_material('M_Home_FloorMark')
    if m is not None:
        m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        ts = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -500, 0)
        ts.set_editor_property('texture', t_mark)
        MEL.connect_material_property(ts, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(ts, 'A', unreal.MaterialProperty.MP_OPACITY_MASK)
        rough = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 250)
        rough.set_editor_property('parameter_name', 'Roughness'); rough.set_editor_property('default_value', 0.45)
        MEL.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
        m.set_editor_property('opacity_mask_clip_value', 0.4)
        MEL.recompile_material(m); EAL.save_asset(p_mark, only_if_is_dirty=False)
    m, p_skys = new_material('M_Home_SkyScreen')
    if m is not None:
        m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
        m.set_editor_property('two_sided', True)
        sp = MEL.create_material_expression(m, unreal.MaterialExpressionScreenPosition, -900, 0)
        ts = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0)
        ts.set_editor_property('texture', t_skys)
        ok = MEL.connect_material_expressions(sp, 'ViewportUV', ts, 'UVs')
        L('sky uv link', ok)
        inten = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, 250)
        inten.set_editor_property('parameter_name', 'SkyIntensity'); inten.set_editor_property('default_value', 0.06)
        mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 100)
        MEL.connect_material_expressions(ts, 'RGB', mul, 'A'); MEL.connect_material_expressions(inten, '', mul, 'B')
        MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(m); EAL.save_asset(p_skys, only_if_is_dirty=False)
    # lamp: base colour/normal/roughness from the glTF textures + orange glass glows (mask = saturate((R - B) * 3))
    m, p_lamp = new_material('M_Home_LampGlow2')
    if m is not None:
        TP = H + '/Home_WallLamp/Home_WallLamp/Textures/Home_WallLamp_texture_'
        bc = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -900, -200)
        bc.set_editor_property('texture', unreal.load_asset(TP + '0'))
        mr = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -900, 100)
        mr.set_editor_property('texture', unreal.load_asset(TP + '1')); mr.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        nm = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -900, 400)
        nm.set_editor_property('texture', unreal.load_asset(TP + '2')); nm.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        MEL.connect_material_property(bc, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
        rgh = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 120); rgh.set_editor_property('r', 0.65)
        MEL.connect_material_property(rgh, '', unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.connect_material_property(nm, 'RGB', unreal.MaterialProperty.MP_NORMAL)
        sub = MEL.create_material_expression(m, unreal.MaterialExpressionSubtract, -600, -400)
        MEL.connect_material_expressions(bc, 'R', sub, 'A'); MEL.connect_material_expressions(bc, 'B', sub, 'B')
        k3 = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -450, -400); k3.set_editor_property('const_b', 3.0)
        MEL.connect_material_expressions(sub, '', k3, 'A')
        sat = MEL.create_material_expression(m, unreal.MaterialExpressionSaturate, -300, -400); MEL.connect_material_expressions(k3, '', sat, '')
        gl = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -450, -250)
        gl.set_editor_property('parameter_name', 'GlowStrength'); gl.set_editor_property('default_value', 8.0)
        e1 = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -150, -350)
        org = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, -550); org.set_editor_property('constant', unreal.LinearColor(1.0, 0.45, 0.12, 1))
        MEL.connect_material_expressions(org, '', e1, 'A'); MEL.connect_material_expressions(sat, '', e1, 'B')
        e2 = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, 0, -300)
        MEL.connect_material_expressions(e1, '', e2, 'A'); MEL.connect_material_expressions(gl, '', e2, 'B')
        MEL.connect_material_property(e2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(m); EAL.save_asset(p_lamp, only_if_is_dirty=False)
    fm = mi('Home_Floor')
    MEL.set_material_instance_scalar_parameter_value(fm, 'RoughnessFactor', float(P['floor_rough']))
    MEL.set_material_instance_scalar_parameter_value(fm, 'MetallicFactor', 0.0)
    ft = P['floor_tint']
    L('floor tint', MEL.set_material_instance_vector_parameter_value(fm, 'BaseColorFactor', unreal.LinearColor(ft[0], ft[1], ft[2], 1.0)))
    wm = mi('Home_FactoryWall_L')
    MEL.set_material_instance_scalar_parameter_value(wm, 'MetallicFactor', float(P['wall_metal']))
    for nn in ['Home_Floor', 'Home_FactoryWall_L']:
        EAL.save_asset(H + '/' + nn + '/' + nn + '/Materials/' + nn + '_material_0', only_if_is_dirty=False)
    # ---- clear old ----
    n = 0
    for a in EAS.get_all_level_actors():
        if unreal.Name('HomeBuild') in a.tags:
            EAS.destroy_actor(a); n += 1
    L('removed', n)
    # ---- meshes ----
    ws = P['wall_s']
    sm_actor('Home_Wall', mesh('Home_FactoryWall_L'), V(P['wall_x'], 0, 0), R(0, P['wall_yaw']), V(ws, ws, ws))
    fs = P['floor_s']
    sm_actor('Home_Floor', mesh('Home_Floor'), V(P['floor_x'], 0, -4.4), R(0, 0), V(fs, fs, 1))
    cs = P['conv_s']
    sm_actor('Home_Conveyor', mesh('Home_Conveyor_Long'), V(P['conv_x'], P['conv_y'], 0), R(0, 90), V(cs, cs, cs))
    cb = P['cab_s']
    sm_actor('Home_Cabinet', mesh('Home_ControlCabinet'), V(P['cab_x'], P['cab_y'], 0), R(0, P['cab_yaw']), V(cb, cb, cb))
    ls = P['lamp_s']
    for i, lp in enumerate([P['lamp1'], P['lamp2']]):
        la = sm_actor('Home_Lamp%d' % (i + 1), mesh('Home_WallLamp'), V(*lp), R(0, P['lamp_yaw']), V(ls, ls, ls))
        mid = la.static_mesh_component.create_dynamic_material_instance(0, unreal.load_asset(p_lamp))
        mid.set_scalar_parameter_value('GlowStrength', float(P['lamp_glow']))
    plane = '/Engine/BasicShapes/Plane'
    m, p_black = new_material('M_Home_Black')
    if m is not None:
        m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', True)
        k = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0)
        k.set_editor_property('constant', unreal.LinearColor(0.004, 0.006, 0.012, 1))
        MEL.connect_material_property(k, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(m); EAL.save_asset(p_black, only_if_is_dirty=False)
    m, p_nw = new_material('M_Home_NavyWall')
    if m is not None:
        k = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -400, 0)
        k.set_editor_property('parameter_name', 'Color'); k.set_editor_property('default_value', unreal.LinearColor(0.05, 0.08, 0.14, 1))
        MEL.connect_material_property(k, '', unreal.MaterialProperty.MP_BASE_COLOR)
        r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 150); r.set_editor_property('r', 0.55)
        MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(m); EAL.save_asset(p_nw, only_if_is_dirty=False)
    fw = sm_actor('Home_LeftFiller', '/Engine/BasicShapes/Cube', V(*P['filler']), R(0, 0), V(*P['filler_s']))
    fmid = fw.static_mesh_component.create_dynamic_material_instance(0, unreal.load_asset(p_nw))
    fmid.set_vector_parameter_value('Color', unreal.LinearColor(P['filler_col'][0], P['filler_col'][1], P['filler_col'][2], 1.0))
    if P['backdrop']:
        b1 = sm_actor('Home_Backdrop', plane, V(P['wall_x'] + 300, P['backdrop_y'][0], 300), R(90, 0, 0), V(12, P['backdrop_y'][1], 1))
        b1.static_mesh_component.set_material(0, unreal.load_asset(p_black)); b1.static_mesh_component.set_editor_property('cast_shadow', False)
    a = sm_actor('Home_FloorMark', plane, V(P['mark'][0], P['mark'][1], 0.6), R(0, P['mark_yaw']), V(P['mark_s'][0], P['mark_s'][1], 1))
    a.static_mesh_component.set_material(0, unreal.load_asset(p_mark))
    a = sm_actor('Home_NightSky', plane, V(*P['sky']), R(0, 0, -90), V(P['sky_s'][0], P['sky_s'][1], 1))
    smid = a.static_mesh_component.create_dynamic_material_instance(0, unreal.load_asset(p_skys))
    smid.set_scalar_parameter_value('SkyIntensity', float(P['sky_int']))
    a.static_mesh_component.set_editor_property('cast_shadow', False)
    # ---- lights ----
    fog = tagit(EAS.spawn_actor_from_class(unreal.ExponentialHeightFog, V(0, 0, 0), R(0, 0)), 'Home_Fog')
    fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    fc.set_editor_property('fog_density', float(P['fog_density']))
    fc.set_editor_property('fog_inscattering_luminance', unreal.LinearColor(P['fog'][0], P['fog'][1], P['fog'][2], 1))
    dl = tagit(EAS.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 600), R(*P['fill_rot'])), 'Home_FillLight')
    dc = dl.get_component_by_class(unreal.DirectionalLightComponent)
    dc.set_editor_property('intensity', float(P['fill'])); dc.set_editor_property('light_color', C(P['fill_col'][0], P['fill_col'][1], P['fill_col'][2]))
    dc.set_editor_property('cast_shadows', False)
    sky = tagit(EAS.spawn_actor_from_class(unreal.SkyLight, V(400, 0, 400), R(0, 0)), 'Home_SkyLight')
    sc = sky.get_component_by_class(unreal.SkyLightComponent)
    sc.set_editor_property('real_time_capture', False)
    sc.set_editor_property('intensity', float(P['skyl']))
    sc.set_editor_property('light_color', C(*P['skyl_col']))
    rl = tagit(EAS.spawn_actor_from_class(unreal.RectLight, V(700, -760, 420), R(-28, 90)), 'Home_MoonWindow')
    rc = rl.get_component_by_class(unreal.RectLightComponent)
    rc.set_editor_property('intensity', float(P['moon']))
    rc.set_editor_property('light_color', C(*P['moon_col']))
    rc.set_editor_property('source_width', 700.0); rc.set_editor_property('source_height', 300.0)
    rc.set_editor_property('attenuation_radius', 2500.0); rc.set_editor_property('barn_door_angle', 88.0)
    for i, lp in enumerate([P['lamp1'], P['lamp2']]):
        o = P['lamp_off']
        pl = tagit(EAS.spawn_actor_from_class(unreal.PointLight, V(lp[0] + o[0], lp[1] + o[1], lp[2] + o[2]), R(0, 0)), 'Home_LampLight%d' % (i + 1))
        pc = pl.get_component_by_class(unreal.PointLightComponent)
        pc.set_editor_property('intensity', float(P['lamp_i'])); pc.set_editor_property('light_color', C(255, 160, 80))
        pc.set_editor_property('attenuation_radius', 900.0); pc.set_editor_property('source_radius', 5.0)
        pc.set_editor_property('cast_shadows', False)
    ppv = tagit(EAS.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0), R(0, 0)), 'Home_PostProcess')
    ppv.set_editor_property('unbound', True)
    s = ppv.get_editor_property('settings')
    s.set_editor_property('override_auto_exposure_method', True); s.set_editor_property('auto_exposure_method', unreal.AutoExposureMethod.AEM_MANUAL)
    s.set_editor_property('override_auto_exposure_apply_physical_camera_exposure', True); s.set_editor_property('auto_exposure_apply_physical_camera_exposure', False)
    s.set_editor_property('override_auto_exposure_bias', True); s.set_editor_property('auto_exposure_bias', float(P['ev']))
    s.set_editor_property('override_bloom_intensity', True); s.set_editor_property('bloom_intensity', 0.7)
    s.set_editor_property('override_vignette_intensity', True); s.set_editor_property('vignette_intensity', float(P['vignette']))
    ppv.set_editor_property('settings', s)
    # ---- bunny (home pose) ----
    bun = tagit(EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, V(*P['bunny']), R(0, P['bunny_yaw'])), 'Home_Bunny')
    bun.set_actor_scale3d(V(P['bunny_s'], P['bunny_s'], P['bunny_s']))
    smc = bun.skeletal_mesh_component
    smc.set_editor_property('skeletal_mesh_asset', unreal.load_asset('/Game/_SourceArt/bunny_v3/SK_Bunny_V4'))
    smc.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    ad = smc.get_editor_property('animation_data')
    ad.set_editor_property('anim_to_play', unreal.load_asset(P['bunny_anim'])); ad.set_editor_property('saved_looping', True); ad.set_editor_property('saved_playing', True)
    smc.set_editor_property('animation_data', ad)
    try:
        smc.play_animation(unreal.load_asset(P['bunny_anim']), True)
        smc.set_position(float(P['bunny_t']), False)
    except Exception as e:
        L('play_animation', e)
    try:
        smc.set_update_animation_in_editor(True)
    except Exception as e:
        L('update_anim_in_editor', e)
    key_loc = V(P['bunny'][0] - 380, P['bunny'][1] + 150, 420)
    kl = tagit(EAS.spawn_actor_from_class(unreal.SpotLight, key_loc, unreal.MathLibrary.find_look_at_rotation(key_loc, V(P['bunny'][0], P['bunny'][1], 200))), 'Home_BunnyKey')
    kc = kl.get_component_by_class(unreal.SpotLightComponent)
    kc.set_editor_property('intensity', float(P['key'])); kc.set_editor_property('light_color', C(*P['key_col']))
    kc.set_editor_property('attenuation_radius', 1200.0); kc.set_editor_property('outer_cone_angle', 40.0); kc.set_editor_property('inner_cone_angle', 20.0)
    kc.set_editor_property('source_radius', 40.0)
    bx, by = P['bunny'][0], P['bunny'][1]
    rim_loc = V(bx + 260, by + 220, 360)
    rim_rot = unreal.MathLibrary.find_look_at_rotation(rim_loc, V(bx, by, 180))
    rl2 = tagit(EAS.spawn_actor_from_class(unreal.SpotLight, rim_loc, rim_rot), 'Home_BunnyRim')
    rc2 = rl2.get_component_by_class(unreal.SpotLightComponent)
    rc2.set_editor_property('intensity', float(P['rim'])); rc2.set_editor_property('light_color', C(255, 150, 70))
    rc2.set_editor_property('attenuation_radius', 900.0); rc2.set_editor_property('outer_cone_angle', 32.0); rc2.set_editor_property('inner_cone_angle', 14.0)
    rc2.set_editor_property('cast_shadows', False)
    # ---- camera ----
    cam = tagit(EAS.spawn_actor_from_class(unreal.CameraActor, V(*P['cam']), R(P['cam_rot'][0], P['cam_rot'][1])), 'HomeCam')
    cc = cam.get_editor_property('camera_component')
    cc.set_editor_property('field_of_view', float(P['cam_fov'])); cc.set_editor_property('constrain_aspect_ratio', False)
    tc = tagit(EAS.spawn_actor_from_class(unreal.CameraActor, V(*P['train_cam']), R(P['train_rot'][0], P['train_rot'][1])), 'HomeCamTrain')
    tcc = tc.get_editor_property('camera_component')
    tcc.set_editor_property('field_of_view', float(P['train_fov'])); tcc.set_editor_property('constrain_aspect_ratio', False)
    # locker camera (HANDOFF 16): bunny in the middle-left between the info card and the outfit panel, FOV 55
    lc = tagit(EAS.spawn_actor_from_class(unreal.CameraActor, V(*P['locker_cam']), R(P['locker_rot'][0], P['locker_rot'][1])), 'HomeCamLocker')
    lcc = lc.get_editor_property('camera_component')
    lcc.set_editor_property('field_of_view', float(P['locker_fov'])); lcc.set_editor_property('constrain_aspect_ratio', False)
    mgr_cls = unreal.load_object(None, '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C')
    if mgr_cls:
        mg = tagit(EAS.spawn_actor_from_class(mgr_cls, V(0, 0, 100), R(0, 0)), 'HomeManager')
        mg.set_editor_property('HomeCam', cam); mg.set_editor_property('TrainCam', tc); mg.set_editor_property('Bunny', bun)
        mg.set_editor_property('HomeYaw', float(P['bunny_yaw'])); mg.set_editor_property('TrainYaw', float(P['train_yaw']))
        mg.set_editor_property('LockerCam', lc); mg.set_editor_property('LockerYaw', float(P['locker_yaw']))
        L('manager refs', mg.get_editor_property('HomeCam').get_actor_label(), mg.get_editor_property('TrainCam').get_actor_label(), mg.get_editor_property('Bunny').get_actor_label())
    gm_cls = unreal.load_object(None, '/Game/_Jelly/Home/Blueprints/GM_Home.GM_Home_C')
    if gm_cls:
        wsx = world.get_world_settings(); wsx.set_editor_property('default_game_mode', gm_cls)
        L('gamemode override', wsx.get_editor_property('default_game_mode'))
    # ---- save ----
    if P['save']:
        L('save level', LES.save_current_level())
    # ---- preview from HomeCam ----
    os.makedirs(PREV, exist_ok=True)
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1672, 941, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
    c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=cam)
    c.set_editor_property('texture_target', rt)
    c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    c.set_editor_property('capture_every_frame', False)
    c.set_editor_property('always_persist_rendering_state', True)
    c.set_world_location_and_rotation(cam.get_actor_location(), cam.get_actor_rotation(), False, True)
    c.set_editor_property('fov_angle', float(P['cam_fov']))
    for i in range(4):
        c.capture_scene()
    unreal.RenderingLibrary.export_render_target(world, rt, PREV, 'prev_%s.png' % P['tag'])
    c.set_world_location_and_rotation(tc.get_actor_location(), tc.get_actor_rotation(), False, True)
    c.set_editor_property('fov_angle', float(P['train_fov']))
    for i in range(4):
        c.capture_scene()
    unreal.RenderingLibrary.export_render_target(world, rt, PREV, 'prev_%s_train.png' % P['tag'])
    c.destroy_component(c)   # the preview component must not stay in the level
    L('preview', 'prev_%s.png' % P['tag'])
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
