# import_shadow.py - Shadow (the cat plush that peeks from the vent) from the modeler's Shadow.fbx (2026-12-08, HANDOFF 41)
#   Source: Saved/SkinAssets/shadow/Shadow.fbx (Blender 5.1, unit 1 cm + Armature / mesh scale 100, Mixamo bones 'mixamorig:*' + Tail,
#   25 meshes, 5 materials, 8 PNG textures embedded = the same files next to it as Shadow_<Part>_<Color|Normal>.png)
#   -> Shadow_x37.fbx made in the container by shadow_fbx_prep.py (x100 taken out, lengths x37.75 like the bunny) is what gets imported:
#   the raw file at import scale 0.378 gave a skeleton with the x100 inside the root bone, and retargeted bunny animations collapsed.
#   -> /Game/_Jelly/Characters/Shadow/
#      T_Shadow_<Part>_Color (sRGB) / _Normal (normal map, green flipped: Blender bakes OpenGL normals, Unreal wants DirectX)
#      MI_Shadow_<Body|Clothes|Head|Shoes|Zipper> (parent M_Skin_Tex like the bunny outfits; Zipper = clothes picture, shiny metal)
#      SK_Shadow + SK_Shadow_Skeleton (its own skeleton: Mixamo bone names, not the bunny's), no physics asset
#   Size: Shadow's bones are the bunny's bones (same names Hips ... RightToe_End, + Tail1) in the same proportions: with x37.75 (the
#   bunny's factor) hips / head / shoulders / feet sit where SK_Bunny_V4's are (bunny Head 81.9 cm, Shadow 82.0 cm) = 140 cm tall
#   (the bunny is 170 cm with its long ears). 'mesh' imports fresh: it deletes Idle_Shadow, RTG_BunnyV3Shadow, IK_Shadow, SK_Shadow and
#   its skeleton first (build_shadow_idle.py makes the rig / retargeter / idle again).
# Steps (P = {'steps': [...]}) run again safely (re-import replaces):
#   'tex' 'mesh' 'mi' 'assign' 'check'   (check = read only)
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/import_shadow.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| SHD', result Saved/ClaudeSurvey/shadow/import_shadow.json
import unreal, json, os, traceback

ROOT = 'C:/UnrealProjects/Capstone1_Project/'
SRC = ROOT + 'Saved/SkinAssets/shadow/'
DIR = '/Game/_Jelly/Characters/Shadow'
OUTD = ROOT + 'Saved/ClaudeSurvey/shadow/'
SCALE = 1.0
FBX = 'Shadow_x37.fbx'
PARTS = ['Body', 'Clothes', 'Head', 'Shoes']
# material slot (FBX material name) -> (MI name, texture part, roughness, specular, metallic)
SLOTS = {'Shadow_Body_Baked': ('Body', 'Body', 0.85, 0.25, 0.0), 'Shadow_Clothes_Baked': ('Clothes', 'Clothes', 0.85, 0.25, 0.0),
         'Shadow_Head_Baked': ('Head', 'Head', 0.85, 0.25, 0.0), 'Shadow_Shoes_Baked': ('Shoes', 'Shoes', 0.8, 0.3, 0.0),
         'Shadow_Zipper_Baked': ('Zipper', 'Clothes', 0.35, 0.5, 0.6)}
MASTER = '/Game/_Jelly/Skins/Materials/M_Skin_Tex'
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'errors': [], 'log': []}
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| SHD ' + s)


def load(path):
    return unreal.load_asset(path) if EAL.does_asset_exist(path) else None


def step_tex():
    out = {}
    for part in PARTS:
        for kind in ('Color', 'Normal'):
            name = 'T_Shadow_%s_%s' % (part, kind)
            t = unreal.AssetImportTask()
            t.set_editor_property('filename', SRC + 'Shadow_%s_%s.png' % (part, kind))
            t.set_editor_property('destination_path', DIR); t.set_editor_property('destination_name', name)
            t.set_editor_property('automated', True); t.set_editor_property('replace_existing', True); t.set_editor_property('save', False)
            AT.import_asset_tasks([t])
            tex = unreal.load_asset(DIR + '/' + name)
            if kind == 'Normal':
                tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
                tex.set_editor_property('srgb', False)
                tex.set_editor_property('flip_green_channel', True)
                tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP)
            else:
                tex.set_editor_property('srgb', True)
                tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
            EAL.save_asset(DIR + '/' + name, only_if_is_dirty=False)
            out[name] = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
    L('tex', json.dumps(out))


def step_mesh():
    # fresh import: a re-import over the old skeleton would keep the old skeleton reference pose (another scale)
    for old in (DIR + '/Anims/Idle_Shadow', '/Game/_Jelly/Anims/RTG_BunnyV3Shadow', '/Game/_Jelly/Anims/IK_Shadow',
                DIR + '/SK_Shadow', DIR + '/SK_Shadow_Skeleton', DIR + '/SK_Shadow_PhysicsAsset'):
        if EAL.does_asset_exist(old):
            L('mesh deleting old', old, EAL.delete_asset(old))
    flag = 'Interchange.FeatureFlags.Import.FBX'
    was = unreal.SystemLibrary.get_console_variable_bool_value(flag)
    if was:
        unreal.SystemLibrary.execute_console_command(None, flag + ' false')
    try:
        t = unreal.AssetImportTask()
        t.set_editor_property('filename', SRC + FBX)
        t.set_editor_property('destination_path', DIR); t.set_editor_property('destination_name', 'SK_Shadow')
        t.set_editor_property('automated', True); t.set_editor_property('replace_existing', True); t.set_editor_property('save', False)
        ui = unreal.FbxImportUI()
        ui.set_editor_property('automated_import_should_detect_type', False)
        ui.set_editor_property('import_materials', False); ui.set_editor_property('import_textures', False)
        ui.set_editor_property('create_physics_asset', False)
        ui.set_editor_property('import_mesh', True); ui.set_editor_property('import_as_skeletal', True); ui.set_editor_property('import_animations', False)
        ui.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        ui.set_editor_property('original_import_type', unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        sd = ui.get_editor_property('skeletal_mesh_import_data')
        for k, v in [('import_uniform_scale', SCALE), ('convert_scene', True), ('convert_scene_unit', False), ('force_front_x_axis', False),
                     ('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ('preserve_smoothing_groups', True),
                     ('import_meshes_in_bone_hierarchy', True), ('import_morph_targets', False), ('update_skeleton_reference_pose', False),
                     ('use_t0_as_ref_pose', False)]:
            sd.set_editor_property(k, v)
        ui.set_editor_property('skeletal_mesh_import_data', sd)
        t.set_editor_property('options', ui)
        AT.import_asset_tasks([t])
        got = [str(p) for p in t.get_editor_property('imported_object_paths')]
    finally:
        if was:
            unreal.SystemLibrary.execute_console_command(None, flag + ' true')
    for p in got:
        EAL.save_asset(p.split('.')[0], only_if_is_dirty=False)
    L('mesh imported', got)


def step_mi():
    parent = unreal.load_asset(MASTER)
    for slot, (nm, tpart, rough, spec, metal) in SLOTS.items():
        path = DIR + '/MI_Shadow_' + nm
        mi = load(path) or AT.create_asset('MI_Shadow_' + nm, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, parent)
        MEL.set_material_instance_texture_parameter_value(mi, 'BaseTex', unreal.load_asset('%s/T_Shadow_%s_Color' % (DIR, tpart)))
        MEL.set_material_instance_texture_parameter_value(mi, 'NormalTex', unreal.load_asset('%s/T_Shadow_%s_Normal' % (DIR, tpart)))
        MEL.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
        MEL.set_material_instance_scalar_parameter_value(mi, 'Specular', spec)
        MEL.set_material_instance_scalar_parameter_value(mi, 'Metallic', metal)
        MEL.update_material_instance(mi)
        EAL.save_asset(path, only_if_is_dirty=False)
    L('mi done', list(SLOTS))


def step_assign():
    mesh = unreal.load_asset(DIR + '/SK_Shadow')
    mesh.modify()
    sl = list(mesh.get_editor_property('materials'))
    miss = []
    for sm in sl:
        nm = str(sm.get_editor_property('material_slot_name'))
        if nm in SLOTS:
            sm.set_editor_property('material_interface', unreal.load_asset(DIR + '/MI_Shadow_' + SLOTS[nm][0]))
        else:
            miss.append(nm)
    mesh.set_editor_property('materials', sl)
    EAL.save_asset(DIR + '/SK_Shadow', only_if_is_dirty=False)
    L('assign missing', miss)


def check():
    out = {}
    out['src'] = {f: os.path.getsize(SRC + f) for f in sorted(os.listdir(SRC))} if os.path.isdir(SRC) else None
    texs = {}
    for part in PARTS:
        for kind in ('Color', 'Normal'):
            t = load('%s/T_Shadow_%s_%s' % (DIR, part, kind))
            texs[kind[0] + part] = None if t is None else [t.blueprint_get_size_x(), t.get_editor_property('srgb'), t.get_editor_property('flip_green_channel'),
                                                          str(t.get_editor_property('compression_settings')).split('.')[-1].split(':')[0]]
    out['tex'] = texs
    mesh = load(DIR + '/SK_Shadow')
    if mesh is not None:
        b = mesh.get_bounds()
        out['bounds'] = {'origin': [round(b.origin.x, 1), round(b.origin.y, 1), round(b.origin.z, 1)],
                         'extent': [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1)]}
        sk = mesh.get_editor_property('skeleton')
        out['skeleton'] = sk.get_path_name() if sk else None
        try:
            from editor_toolset.toolsets.skeletal_mesh import SkeletalMeshTools as SMT
            bones = list(SMT.get_bone_names(mesh))
            out['bones'] = [len(bones), bones]
        except Exception as ex:
            out['bones'] = 'ERR %s' % ex
        try:
            ref = unreal.AnimPoseExtensions.get_reference_pose(sk)
            hips = unreal.AnimPoseExtensions.get_bone_pose(ref, 'Hips', unreal.AnimPoseSpaces.LOCAL)
            sp = unreal.AnimPoseExtensions.get_bone_pose(ref, 'Spine', unreal.AnimPoseSpaces.LOCAL).translation
            hd = unreal.AnimPoseExtensions.get_bone_pose(ref, 'Head', unreal.AnimPoseSpaces.WORLD).translation
            out['ref'] = {'hips_scale': round(hips.scale3d.x, 3), 'spine_local': [round(sp.x, 2), round(sp.y, 2), round(sp.z, 2)],
                          'head_world_z': round(hd.z, 1)}
        except Exception as ex:
            out['ref'] = 'ERR %s' % ex
        out['slots'] = [[str(sm.get_editor_property('material_slot_name')),
                         sm.get_editor_property('material_interface').get_name() if sm.get_editor_property('material_interface') else None]
                        for sm in mesh.get_editor_property('materials')]
        out['physics'] = str(mesh.get_editor_property('physics_asset'))
    out['mi'] = {nm: bool(load(DIR + '/MI_Shadow_' + nm)) for nm, *_ in SLOTS.values()}
    st = {'tex': 'new' if all(v and v[0] == 2048 for v in texs.values()) else 'old',
          'mesh': 'new' if mesh is not None and isinstance(out.get('ref'), dict) and abs(out['ref']['hips_scale'] - 1) < 0.01
                  and abs(out['ref']['head_world_z'] - 82) < 2 else 'old',
          'mi': 'new' if all(out['mi'].values()) else 'old',
          'assign': 'new' if mesh is not None and all(s[1] and s[1].startswith('MI_Shadow_') for s in out['slots']) else 'old'}
    out['state'] = st
    L('check', json.dumps(out, ensure_ascii=False))
    RES['check'] = out


STEP_FN = {'tex': step_tex, 'mesh': step_mesh, 'mi': step_mi, 'assign': step_assign, 'check': check}
try:
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None and P['steps'] != ['check']:
        raise RuntimeError('Play is running - stop it first')
    for st in P['steps']:
        L('step', st)
        STEP_FN[st]()
except Exception as ex:
    RES['errors'].append(str(ex))
    L('ERROR', ex, traceback.format_exc().replace('\n', ' / ')[-1200:])
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'import_shadow.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
L('done', P['steps'], 'errors', len(RES['errors']))
