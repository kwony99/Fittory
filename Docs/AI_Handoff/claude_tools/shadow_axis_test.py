# shadow_axis_test.py - try one FBX anim import onto SK_Shadow_Skeleton into /Game/_Jelly/Characters/Shadow/Anims/_test and print
# Hips / Head / LeftFoot world positions (12/11, HANDOFF 60: imported anims lay on their back). P = {'file': <fbx>, 'name': <asset>, 'mesh': False}
#   'mesh': True = import as a skeletal mesh with animations onto the same skeleton (temporary mesh, deleted after)
import unreal, json
P = globals().get('P') or {}
ROOT = 'C:/UnrealProjects/Capstone1_Project/'
TD = '/Game/_Jelly/Characters/Shadow/Anims/_test'
EAL = unreal.EditorAssetLibrary
skel = unreal.load_asset('/Game/_Jelly/Characters/Shadow/SK_Shadow_Skeleton')
flag = 'Interchange.FeatureFlags.Import.FBX'
was = unreal.SystemLibrary.get_console_variable_bool_value(flag)
if was:
    unreal.SystemLibrary.execute_console_command(None, flag + ' false')
try:
    t = unreal.AssetImportTask()
    t.set_editor_property('filename', ROOT + 'Saved/SkinAssets/shadow_ex/' + P['file'])
    t.set_editor_property('destination_path', TD); t.set_editor_property('destination_name', P['name'])
    t.set_editor_property('automated', True); t.set_editor_property('replace_existing', True); t.set_editor_property('save', False)
    ui = unreal.FbxImportUI()
    ui.set_editor_property('automated_import_should_detect_type', False)
    ui.set_editor_property('import_materials', False); ui.set_editor_property('import_textures', False); ui.set_editor_property('create_physics_asset', False)
    mesh = P.get('mesh', False)
    ui.set_editor_property('import_mesh', mesh); ui.set_editor_property('import_as_skeletal', True); ui.set_editor_property('import_animations', True)
    ty = unreal.FBXImportType.FBXIT_SKELETAL_MESH if mesh else unreal.FBXImportType.FBXIT_ANIMATION
    ui.set_editor_property('mesh_type_to_import', ty); ui.set_editor_property('original_import_type', ty)
    ui.set_editor_property('skeleton', skel)
    ad = ui.get_editor_property('anim_sequence_import_data')
    ad.set_editor_property('use_default_sample_rate', False); ad.set_editor_property('custom_sample_rate', 24)
    ad.set_editor_property('animation_length', unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    for dname in ('anim_sequence_import_data', 'skeletal_mesh_import_data'):
        dd = ui.get_editor_property(dname)
        for k, v in [('import_uniform_scale', 1.0), ('convert_scene', True), ('convert_scene_unit', False), ('force_front_x_axis', False)]:
            dd.set_editor_property(k, v)
        if dname == 'skeletal_mesh_import_data':
            dd.set_editor_property('update_skeleton_reference_pose', False); dd.set_editor_property('import_meshes_in_bone_hierarchy', True)
        ui.set_editor_property(dname, dd)
    t.set_editor_property('options', ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
finally:
    if was:
        unreal.SystemLibrary.execute_console_command(None, flag + ' true')
made = [str(p).split('.')[0] for p in EAL.list_assets(TD, recursive=False, include_folder=False)]
W = unreal.AnimPoseSpaces.WORLD
opts = unreal.AnimPoseEvaluationOptions()
res = {'made': made}
for p in made:
    a = unreal.load_asset(p)
    if isinstance(a, unreal.AnimSequence) and p.split('/')[-1].startswith(P['name']):
        for tm in (0.0, 1.2):
            pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(a, tm, opts)
            res['%s@%s' % (p.split('/')[-1], tm)] = {b: [round(c, 2) for c in (lambda v: (v.x, v.y, v.z))(unreal.AnimPoseExtensions.get_bone_pose(pose, b, W).translation)] for b in ('Hips', 'Head', 'LeftFoot')}
unreal.log('CLAUDE| SAT ' + json.dumps(res))
