# import_skins.py - the 5 bunny skins from the modeler (2026-11-20, HANDOFF 16)
#  FBX (made by claude_tools/skin_fbx_prep.py: x37.75 like V4, no wind-up key, no textures inside)
#    Saved/SkinAssets/fbx_v1/bunny_<skin>_x37.fbx -> /Game/_Jelly/Skins/<Skin>/SK_Bunny_<Skin> on SK_Bunny_V3_Skeleton
#  textures  Saved/SkinAssets/tex_v1/T_<Skin>_<Part>.png -> /Game/_Jelly/Skins/<Skin>/T_<Skin>_<Part>
#  masters   /Game/_Jelly/Skins/Materials/M_Skin_Tex (BaseTex, NormalTex, Roughness, Specular, Metallic) and
#            M_Skin_Color (Color, Roughness, Specular, Metallic), both two-sided (outfit pieces can be open cloth)
#  instances MI_<Skin>_<Part> (texture parts: V3 roughness/specular; colour parts: FBX colour + roughness from Shininess)
#  slots     V3 material when the skin uses the same texture/colour (Body_Mat, Hat_Mat, Bandana_Mat, Clothes_Mat, M_Gold, Stitch_Mat)
#  socket    KeySocket (Spine2) copied from SK_Bunny_V4 so BP_Bunny's wind-up key sits on the back of every skin
# Run (editor, not in Play): py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/import_skins.py',encoding='utf-8').read())
#   P={'only':['Cook']} one skin, P={'steps':['mi','assign']} only materials again. Result Saved/ClaudeSurvey/skins/import_skins.json, log 'CLAUDE| SKI'
import unreal, os, json, traceback
def L(*a):
    unreal.log('CLAUDE| SKI ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
P.setdefault('fbx_dir', ROOT + 'Saved/SkinAssets/fbx_v1/')
P.setdefault('tex_dir', ROOT + 'Saved/SkinAssets/tex_v1/')
P.setdefault('steps', ['tex', 'master', 'mi', 'mesh', 'assign', 'socket'])
P.setdefault('only', None)
OUTJ = ROOT + 'Saved/ClaudeSurvey/skins/import_skins.json'
SKD = '/Game/_Jelly/Skins'
V3 = '/Game/_SourceArt/bunny_v3'
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
SKINS = [('Cook', 'bunny_cookskin_x37.fbx'), ('Explorer', 'bunny_explorer_x37.fbx'), ('Police', 'bunny_police_x37.fbx'),
         ('Sailor', 'bunny_seraskin_x37.fbx'), ('Winter', 'bunny_winterskin_x37.fbx')]
TEXTURES = {'Cook': ['Head', 'Bandana', 'Clothes'], 'Explorer': ['Body', 'Head', 'Bandana', 'Clothes'],
            'Police': ['Body', 'Head', 'Clothes'], 'Sailor': ['Body', 'Head', 'Clothes', 'Collar'], 'Winter': []}
# texture parts: slot -> (part, texture skin/part, normal map, roughness, specular) ; values like the V3 materials
TP = {'Body_Mat': ('Body', 'Body', V3 + '/Body_Normal', 0.85, 0.25), 'Head_Mat': ('Head', 'Head', None, 0.8, 0.3),
      'Hair_Mat': ('Hair', 'Head', V3 + '/Head_Normal', 0.8, 0.3), 'Bandana_Mat': ('Bandana', 'Bandana', None, 0.85, 0.25),
      'Clothes_Mat': ('Clothes', 'Clothes', None, 0.8, 0.25), 'Collar_Mat': ('Collar', 'Collar', None, 0.85, 0.25)}
TEXSLOTS = {'Cook': ['Head_Mat', 'Hair_Mat', 'Bandana_Mat', 'Clothes_Mat'],
            'Explorer': ['Body_Mat', 'Head_Mat', 'Hair_Mat', 'Bandana_Mat', 'Clothes_Mat'],
            'Police': ['Body_Mat', 'Head_Mat', 'Hair_Mat', 'Clothes_Mat'],
            'Sailor': ['Body_Mat', 'Head_Mat', 'Hair_Mat', 'Clothes_Mat', 'Collar_Mat'],
            'Winter': ['Head_Mat', 'Hair_Mat']}
TEXFROM = {('Winter', 'Head'): ('Explorer', 'Head')}   # the winter head texture is the explorer one (same file, md5)
# colour parts: slot -> (linear colour from the FBX DiffuseColor, roughness from Shininess, metallic from ReflectionFactor)
# (the 5 marked 'picked' were 0.8 grey in the FBX = colour came from a node in Blender -> picked from the textures / outfit)
COLORS = {
    'Cook': {'Chef_RedFabric': ((0.55, 0.085, 0.08), 0.9, 0.0),   # picked: cook clothes red
             'Chef_Cream': ((0.84, 0.66, 0.47), 0.9, 0.0), 'Chef_Berry': ((0.62, 0.05, 0.05), 0.45, 0.0),
             'Chef_Leaf': ((0.12, 0.35, 0.05), 0.6, 0.0), 'Chef_Seed': ((0.95, 0.75, 0.25), 0.5, 0.0),
             'Chef_Green': ((0.1, 0.28, 0.05), 0.85, 0.0), 'Chef_Yellow': ((0.85, 0.55, 0.06), 0.45, 0.0),
             'Chef_Dark': ((0.15, 0.08, 0.01), 0.85, 0.0), 'Chef_Red': ((0.5, 0.085, 0.085), 0.9, 0.0)},
    'Explorer': {'Stitch_Mat': ((0.62, 0.3, 0.08), 0.8, 0.0), 'Explorer_BootRim': ((0.4, 0.19, 0.06), 0.85, 0.0),
                 'Explorer_Tan': ((0.4, 0.17, 0.045), 0.85, 0.0), 'Explorer_Green': ((0.016, 0.045, 0.011), 0.85, 0.0),
                 'Explorer_HatStitch': ((0.1, 0.045, 0.015), 0.8, 0.0), 'Explorer_Leaf': ((0.55, 0.1, 0.015), 0.8, 0.0),
                 'Explorer_LeafVein': ((0.22, 0.04, 0.008), 0.8, 0.0), 'Explorer_Vest': ((0.36, 0.15, 0.04), 0.85, 0.0),
                 'Explorer_VestDark': ((0.24, 0.095, 0.022), 0.85, 0.0), 'Explorer_Brass': ((0.55, 0.36, 0.1), 0.35, 0.85)},
    'Police': {'Police_Navy': ((0.032, 0.048, 0.13), 0.9, 0.0), 'Police_BadgeDark': ((0.35, 0.17, 0.02), 0.45, 0.8),
               'Police_Stitch': ((0.72, 0.7, 0.62), 0.8, 0.0), 'Police_Visor': ((0.008, 0.008, 0.01), 0.22, 0.0)},
    'Sailor': {'Stitch_Mat': ((0.7, 0.33, 0.09), 0.75, 0.0), 'BootCuff_Mat': ((0.85, 0.77, 0.62), 0.85, 0.0),
               'SailorHat_Cream': ((0.8, 0.7, 0.54), 0.85, 0.0), 'SailorHat_Navy': ((0.015, 0.022, 0.107), 0.85, 0.0),
               'Scarf_Mat': ((0.76, 0.09, 0.045), 0.8, 0.0), 'Shirt_Mat': ((0.88, 0.86, 0.8), 0.85, 0.0)},
    'Winter': {'Winter_Denim': ((0.021, 0.078, 0.171), 0.9, 0.0),          # picked: V3 denim
               'Winter_Sherpa': ((0.8, 0.72, 0.6), 0.95, 0.0),             # picked: cream fleece
               'Winter_Emblem': ((0.12, 0.05, 0.018), 0.7, 0.0), 'Winter_WhiteStitch': ((0.8, 0.78, 0.72), 0.8, 0.0),
               'Winter_Scarf': ((0.48, 0.085, 0.035), 0.95, 0.0),
               'Winter_KnitPattern': ((0.028, 0.09, 0.048), 0.95, 0.0),    # picked: a shade lighter than the sleeves
               'Winter_KnitCuff': ((0.85, 0.82, 0.74), 0.95, 0.0), 'Winter_Knit': ((0.022, 0.075, 0.04), 0.95, 0.0)}}
V3MATS = ['Body_Mat', 'Head_Mat', 'Hat_Mat', 'Hair_Mat', 'Bandana_Mat', 'Clothes_Mat', 'M_Gold', 'Stitch_Mat']
R = {'skins': {}, 'err': []}
def part_name(slot):
    n = slot
    for pre in ('Chef_', 'Explorer_', 'Police_', 'Winter_'):
        if n.startswith(pre):
            n = n[len(pre):]
    if n.endswith('_Mat'):
        n = n[:-4]
    return n.replace('_', '')
def tex_path(skin, part):
    s, p = TEXFROM.get((skin, part), (skin, part))
    return '%s/%s/T_%s_%s' % (SKD, s, s, p)
def save(path):
    EAL.save_asset(path, only_if_is_dirty=False)
def import_tex(skin, part):
    dest = SKD + '/' + skin; name = 'T_%s_%s' % (skin, part)
    t = unreal.AssetImportTask()
    t.set_editor_property('filename', P['tex_dir'] + name + '.png')
    t.set_editor_property('destination_path', dest); t.set_editor_property('destination_name', name)
    t.set_editor_property('automated', True); t.set_editor_property('replace_existing', True); t.set_editor_property('save', False)
    AT.import_asset_tasks([t])
    tex = unreal.load_asset(dest + '/' + name)
    tex.set_editor_property('srgb', True)
    tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
    save(dest + '/' + name)
    return [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
def make_master(name, textured):
    path = SKD + '/Materials/' + name
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    m = AT.create_asset(name, SKD + '/Materials', unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('two_sided', True)
    if textured:
        bt = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, -250)
        bt.set_editor_property('parameter_name', 'BaseTex')
        bt.set_editor_property('texture', unreal.load_asset(V3 + '/Body_Color'))
        MEL.connect_material_property(bt, 'RGB', MP.MP_BASE_COLOR)
        nt = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, 100)
        nt.set_editor_property('parameter_name', 'NormalTex')
        nt.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        nt.set_editor_property('texture', unreal.load_asset('/Engine/EngineMaterials/FlatNormal'))
        MEL.connect_material_property(nt, 'RGB', MP.MP_NORMAL)
    else:
        c = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -600, -250)
        c.set_editor_property('parameter_name', 'Color')
        c.set_editor_property('default_value', unreal.LinearColor(0.8, 0.8, 0.8, 1.0))
        MEL.connect_material_property(c, '', MP.MP_BASE_COLOR)
    for i, (pn, dv, prop) in enumerate([('Roughness', 0.8, MP.MP_ROUGHNESS), ('Specular', 0.3, MP.MP_SPECULAR), ('Metallic', 0.0, MP.MP_METALLIC)]):
        s = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -400, 350 + i * 130)
        s.set_editor_property('parameter_name', pn); s.set_editor_property('default_value', dv)
        MEL.connect_material_property(s, '', prop)
    MEL.recompile_material(m)
    save(path)
    L('master made', name)
    return m
def make_mi(skin, part, parent, params):
    folder = SKD + '/' + skin; name = 'MI_%s_%s' % (skin, part); path = folder + '/' + name
    if EAL.does_asset_exist(path):
        mi = unreal.load_asset(path)
    else:
        mi = AT.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    for k, v in params.items():
        if isinstance(v, unreal.Texture):
            MEL.set_material_instance_texture_parameter_value(mi, k, v)
        elif isinstance(v, (tuple, list)):
            MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(float(v[0]), float(v[1]), float(v[2]), 1.0))
        else:
            MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    MEL.update_material_instance(mi)
    save(path)
    return mi
def skin_materials(skin, mt, mc):
    # slot name -> material for this skin (MIs are made/updated here)
    out = {}
    for slot in TEXSLOTS[skin]:
        part, tpart, nrm, rough, spec = TP[slot]
        prm = {'BaseTex': unreal.load_asset(tex_path(skin, tpart)), 'Roughness': rough, 'Specular': spec, 'Metallic': 0.0}
        prm['NormalTex'] = unreal.load_asset(nrm) if nrm else unreal.load_asset('/Engine/EngineMaterials/FlatNormal')
        out[slot] = make_mi(skin, part, mt, prm)
    for slot, (col, rough, metal) in COLORS[skin].items():
        out[slot] = make_mi(skin, part_name(slot), mc, {'Color': col, 'Roughness': min(max(rough, 0.2), 0.95), 'Specular': 0.25, 'Metallic': metal})
    for slot in V3MATS:
        if slot not in out:
            out[slot] = unreal.load_asset(V3 + '/' + slot)
    return out
def import_mesh(skin, fbx):
    folder = SKD + '/' + skin; name = 'SK_Bunny_' + skin
    t = unreal.AssetImportTask()
    t.set_editor_property('filename', P['fbx_dir'] + fbx)
    t.set_editor_property('destination_path', folder); t.set_editor_property('destination_name', name)
    t.set_editor_property('automated', True); t.set_editor_property('replace_existing', True); t.set_editor_property('save', False)
    ui = unreal.FbxImportUI()
    ui.set_editor_property('automated_import_should_detect_type', False)
    ui.set_editor_property('import_materials', False); ui.set_editor_property('import_textures', False)
    ui.set_editor_property('create_physics_asset', False)
    ui.set_editor_property('import_mesh', True); ui.set_editor_property('import_as_skeletal', True); ui.set_editor_property('import_animations', False)
    ui.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property('original_import_type', unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property('skeleton', unreal.load_asset(V3 + '/SK_Bunny_V3_Skeleton'))
    sd = ui.get_editor_property('skeletal_mesh_import_data')
    for k, v in [('import_uniform_scale', 1.0), ('convert_scene', True), ('convert_scene_unit', False), ('force_front_x_axis', False),
                 ('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS), ('preserve_smoothing_groups', True),
                 ('import_meshes_in_bone_hierarchy', True), ('import_morph_targets', False), ('update_skeleton_reference_pose', False),
                 ('use_t0_as_ref_pose', False)]:
        sd.set_editor_property(k, v)
    ui.set_editor_property('skeletal_mesh_import_data', sd)
    t.set_editor_property('options', ui)
    AT.import_asset_tasks([t])
    return [str(p) for p in t.get_editor_property('imported_object_paths')]
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    skins = [s for s in SKINS if not P['only'] or s[0] in P['only']]
    if 'tex' in P['steps']:
        for skin, _ in skins:
            for part in TEXTURES[skin]:
                R['skins'].setdefault(skin, {}).setdefault('tex', {})[part] = import_tex(skin, part)
            L('textures', skin, R['skins'].get(skin, {}).get('tex'))
    mt = make_master('M_Skin_Tex', True) if ('master' in P['steps'] or 'mi' in P['steps']) else unreal.load_asset(SKD + '/Materials/M_Skin_Tex')
    mc = make_master('M_Skin_Color', False) if ('master' in P['steps'] or 'mi' in P['steps']) else unreal.load_asset(SKD + '/Materials/M_Skin_Color')
    flag = 'Interchange.FeatureFlags.Import.FBX'
    was = unreal.SystemLibrary.get_console_variable_bool_value(flag)
    if 'mesh' in P['steps'] and was:
        unreal.SystemLibrary.execute_console_command(None, flag + ' false')
    try:
        v4 = unreal.load_asset(V3 + '/SK_Bunny_V4')
        v4sock = v4.find_socket('KeySocket')
        for skin, fbx in skins:
            r = R['skins'].setdefault(skin, {})
            mats = skin_materials(skin, mt, mc) if ('mi' in P['steps'] or 'assign' in P['steps']) else {}
            mpath = '%s/%s/SK_Bunny_%s' % (SKD, skin, skin)
            if 'mesh' in P['steps']:
                r['imported'] = import_mesh(skin, fbx)
            mesh = unreal.load_asset(mpath)
            if mesh is None:
                R['err'].append(skin + ' mesh missing'); continue
            if 'assign' in P['steps']:
                # elements of mesh.materials are copies: change a Python list of them and set the whole list back
                mesh.modify()
                sl = list(mesh.get_editor_property('materials'))
                miss = []
                for sm in sl:
                    nm = str(sm.get_editor_property('material_slot_name'))
                    m = mats.get(nm)
                    if m is None:
                        miss.append(nm); continue
                    sm.set_editor_property('material_interface', m)
                mesh.set_editor_property('materials', sl)
                r['slots'] = [[str(sm.get_editor_property('material_slot_name')), sm.get_editor_property('material_interface').get_name() if sm.get_editor_property('material_interface') else None] for sm in mesh.get_editor_property('materials')]
                r['missing'] = miss
            try:
                if 'socket' in P['steps'] and mesh.find_socket('KeySocket') is None:
                    # socket_name / bone_name are read-only from Python (same trick as editor_toolset SkeletalMeshTools.add_socket):
                    # new socket -> set_socket_parent (bone) -> add_socket (name None) -> SkeletalMeshEditorSubsystem.rename_socket
                    s = unreal.new_object(unreal.SkeletalMeshSocket, outer=mesh)
                    s.set_socket_parent(mesh, str(v4sock.get_editor_property('bone_name')))
                    mesh.modify()
                    before = set(str(mesh.get_socket_by_index(i).get_editor_property('socket_name')) for i in range(mesh.num_sockets()))
                    mesh.add_socket(s, False)
                    after = set(str(mesh.get_socket_by_index(i).get_editor_property('socket_name')) for i in range(mesh.num_sockets()))
                    added = list(after - before)
                    if not added or not unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).rename_socket(mesh, added[0], 'KeySocket'):
                        raise RuntimeError('socket rename failed %s' % added)
                ks = mesh.find_socket('KeySocket')
                if ks is not None:
                    for k in ('relative_location', 'relative_rotation', 'relative_scale'):
                        ks.set_editor_property(k, v4sock.get_editor_property(k))
                r['socket'] = [str(ks.get_editor_property('bone_name')), str(ks.get_editor_property('relative_location')), str(ks.get_editor_property('relative_rotation'))] if ks else None
            except Exception as ex:
                r['socket'] = 'ERR ' + str(ex); R['err'].append(skin + ' socket ' + str(ex))
            try:
                r['skeleton'] = mesh.get_editor_property('skeleton').get_path_name()
                b = mesh.get_bounds()
                r['bounds'] = [round(b.origin.x, 2), round(b.origin.y, 2), round(b.origin.z, 2), round(b.box_extent.x, 2), round(b.box_extent.y, 2), round(b.box_extent.z, 2)]
                r['phys'] = str(mesh.get_editor_property('physics_asset'))
            except Exception as ex:
                r['info_err'] = str(ex)
            save(mpath)
            L(skin, 'slots', len(r.get('slots', [])), 'missing', r.get('missing'), 'socket', r.get('socket'), 'bounds', r.get('bounds'))
    finally:
        if 'mesh' in P['steps'] and was:
            unreal.SystemLibrary.execute_console_command(None, flag + ' true')
    R['assets'] = [str(p) for p in EAL.list_assets(SKD, recursive=True, include_folder=False)]
    L('assets', len(R['assets']))
    L('DONE')
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERR', traceback.format_exc().replace('\n', ' / '))
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
json.dump(R, open(OUTJ, 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=str)
