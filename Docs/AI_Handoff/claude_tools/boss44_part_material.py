# boss44_part_material.py (was b44_partmat.py) - gold material for the boss part (gear) + icon pictures with it (2026-11-22, HANDOFF.md 14-21). Not during Play.
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss44_part_material.py',encoding='utf-8').read())
#   Spawns a temporary gear + light in the open level for the pictures and deletes them again (the level then shows as modified - nothing stays).
#   /Game/_Jelly/FX/M_Boss_Part : Default Lit. BaseColor = PartColor (1, 0.6, 0.12), Metallic 0.9, Roughness 0.3,
#                                Emissive = PartColor * PartGlow (0.35) so it still reads in the dark arena
#   then pictures: temporary gear (with M_Boss_Part) + soft light in the open level -> Saved/ClaudeSurvey/b44/icon/gold_<view>_ldr/hdr.png, removed again
# Log CLAUDE_B44PM. Re-runnable (an existing material is kept unless P['rebuild'])
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/b44/icon/'
os.makedirs(OUT, exist_ok=True)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
try:
    P
except NameError:
    P = {}
def L(*a):
    unreal.log('CLAUDE_B44PM ' + ' '.join(str(x) for x in a))
tmp = []
try:
    path = '/Game/_Jelly/FX/M_Boss_Part'
    if P.get('rebuild') and EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    if not EAL.does_asset_exist(path):
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_Boss_Part', '/Game/_Jelly/FX', unreal.Material, unreal.MaterialFactoryNew())
        col = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -700, 0)
        col.set_editor_property('parameter_name', 'PartColor'); col.set_editor_property('default_value', unreal.LinearColor(1.0, 0.6, 0.12, 1.0))
        met = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 160)
        met.set_editor_property('parameter_name', 'Metallic'); met.set_editor_property('default_value', 0.9)
        rou = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 260)
        rou.set_editor_property('parameter_name', 'Roughness'); rou.set_editor_property('default_value', 0.3)
        glo = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 360)
        glo.set_editor_property('parameter_name', 'PartGlow'); glo.set_editor_property('default_value', 0.35)
        em = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -400, 300)
        MEL.connect_material_expressions(col, '', em, 'A'); MEL.connect_material_expressions(glo, '', em, 'B')
        MEL.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(met, '', unreal.MaterialProperty.MP_METALLIC)
        MEL.connect_material_property(rou, '', unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.connect_material_property(em, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(mat)
        L('material saved', EAL.save_asset(path, only_if_is_dirty=False))
    mat = unreal.load_asset(path)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    base = unreal.Vector(50650.0, -300.0, 700.0)
    g = EAS.spawn_actor_from_class(unreal.StaticMeshActor, base, unreal.Rotator(0, 0, 0)); tmp.append(g)
    smc = g.static_mesh_component
    smc.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
    smc.set_static_mesh(unreal.load_asset('/Game/_Jelly/Props/gear/StaticMeshes/gear'))
    smc.set_material(0, mat)
    lt = EAS.spawn_actor_from_class(unreal.PointLight, base + unreal.Vector(-300.0, -260.0, 300.0), unreal.Rotator(0, 0, 0)); tmp.append(lt)
    lc = lt.point_light_component
    lc.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    lc.set_editor_property('intensity', float(P.get('light', 220.0)))
    lc.set_editor_property('attenuation_radius', 1500.0)
    lc.set_editor_property('light_color', unreal.Color(255, 246, 236, 255))   # note: positional order is B, G, R -> this was a slightly cool white (kept as it was run)
    lc.set_editor_property('cast_shadows', False)
    views = {'tilt': unreal.Rotator(roll=18.0, pitch=0.0, yaw=-62.0), 'front': unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0)}
    for vn, rot in views.items():
        g.set_actor_rotation(rot, True)
        for src, tag in ((unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR, 'ldr'), (unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR, 'hdr')):
            c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=g)
            c.set_editor_property('capture_every_frame', False)
            c.set_editor_property('always_persist_rendering_state', True)
            c.set_editor_property('fov_angle', 30.0)
            c.set_editor_property('primitive_render_mode', unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
            c.show_only_actor_components(g, False)
            c.set_editor_property('show_flag_settings', [unreal.EngineShowFlagsSetting(show_flag_name=n, enabled=False) for n in ('Fog', 'Atmosphere', 'VolumetricFog', 'Bloom', 'Vignette', 'MotionBlur')])
            cam = base + unreal.Vector(-560.0, 0.0, 40.0)
            c.set_world_location_and_rotation(cam, unreal.MathLibrary.find_look_at_rotation(cam, base), False, True)
            rt = unreal.RenderingLibrary.create_render_target2d(w, 512, 512, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
            c.set_editor_property('texture_target', rt)
            c.set_editor_property('capture_source', src)
            for k in range(3):
                c.capture_scene()
            unreal.RenderingLibrary.export_render_target(w, rt, OUT, 'gold_%s_%s.png' % (vn, tag))
            c.destroy_component(c)
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
finally:
    for a in tmp:
        try:
            EAS.destroy_actor(a)
        except Exception:
            pass
