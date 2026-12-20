# add_laser_comps.py - laser beam + floor warning components on BP_BossArena (2026-11-20, HANDOFF.md 14-20)
# Record + re-runnable (an existing component is only re-set, not added again). Not during Play.
#   LaserBeam : StaticMeshComponent, /Engine/BasicShapes/Cylinder (100 tall, pivot in the middle), M_Boss_LaserBeam
#   LaserWarn : StaticMeshComponent, /Engine/BasicShapes/Plane (100 x 100), M_Boss_LaserWarn
#   both: Movable, NoCollision, no shadow, Visible off (the laser events turn them on and place them every shot)
# How: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/add_laser_comps.py',encoding='utf-8').read())
# Result: log 'CLAUDE| LCOMP', BP_BossArena compiled + saved
import unreal, traceback
BP_PATH = '/Game/_Jelly/Blueprints/BP_BossArena'
SPECS = [('LaserBeam', '/Engine/BasicShapes/Cylinder.Cylinder', '/Game/_Jelly/FX/M_Boss_LaserBeam.M_Boss_LaserBeam', (0.12, 0.12, 5.0)),
         ('LaserWarn', '/Engine/BasicShapes/Plane.Plane', '/Game/_Jelly/FX/M_Boss_LaserWarn.M_Boss_LaserWarn', (5.0, 2.6, 1.0))]
def L(*a):
    unreal.log('CLAUDE| LCOMP ' + ' '.join(str(x) for x in a))
try:
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    bp = unreal.load_asset(BP_PATH)
    root = None; have = {}
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        nm = str(lib.get_variable_name(lib.get_data(h)))
        if nm == 'DefaultSceneRoot':
            root = h
        have[nm] = h
    for name, mesh, mat, scale in SPECS:
        h = have.get(name)
        if h is None:
            h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.StaticMeshComponent, blueprint_context=bp))
            L('add', name, 'fail reason:', fail)
            sds.rename_subobject(h, unreal.Text(name))
        comp = lib.get_object(lib.get_data(h))
        comp.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
        comp.set_editor_property('static_mesh', unreal.load_asset(mesh))
        comp.set_editor_property('override_materials', [unreal.load_asset(mat)])
        comp.set_collision_profile_name('NoCollision')
        comp.set_editor_property('generate_overlap_events', False)
        comp.set_editor_property('cast_shadow', False)
        comp.set_editor_property('visible', False)
        comp.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 300.0))
        comp.set_editor_property('relative_scale3d', unreal.Vector(*scale))
        L(name, comp.get_name(), comp.get_editor_property('static_mesh').get_name(), [m.get_name() for m in comp.get_editor_property('override_materials')], 'visible', comp.get_editor_property('visible'))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    L('saved', unreal.EditorAssetLibrary.save_asset(BP_PATH, only_if_is_dirty=False))
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
