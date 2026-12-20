# import_shadow_ex.py - Shadow's 13 exercise animations from the modeler's final Shadow_Exercises.fbx (2026-12-11, HANDOFF 60)
#   The file's model is the 12/08 Shadow.fbx model (same vertices, textures, bind pose - checked in the container), so SK_Shadow stays
#   as it is; only the animations are new. Saved/SkinAssets/shadow_ex/Shadow_Ex_x37.fbx (shadow_ex_prep.py: lengths x37.75 like SK_Shadow,
#   armature named 'Armature' again, textures out) is imported onto SK_Shadow_Skeleton with the legacy FBX importer:
#   one AnimSequence per AnimationStack, 24 fps like the file -> /Game/_Jelly/Characters/Shadow/Anims/Shadow_<Name>
# Steps (P = {'steps': [...]}) run again safely (re-import replaces): 'anims' 'check' (check = read only)
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/import_shadow_ex.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| SHX', result Saved/ClaudeSurvey/shadow/import_shadow_ex_<steps>.json
import unreal, json, os, traceback, math
ROOT = 'C:/UnrealProjects/Capstone1_Project/'
SRC = ROOT + 'Saved/SkinAssets/shadow_ex/Shadow_Ex_x37.fbx'
DIR = '/Game/_Jelly/Characters/Shadow'
ADIR = DIR + '/Anims'
SKEL = DIR + '/SK_Shadow_Skeleton'
OUTD = ROOT + 'Saved/ClaudeSurvey/shadow/'
FPS = 24
# stack name -> seconds in the FBX (prep report)
NAMES = {'Shadow_CrossBodyCrunch': 2.500, 'Shadow_CrossCrunch': 2.667, 'Shadow_JumpSquat': 2.458, 'Shadow_KneeRoll': 10.500,
         'Shadow_Lunge': 4.000, 'Shadow_Oblique': 2.667, 'Shadow_ShoulderRoll': 13.500, 'Shadow_SideLunge': 4.000,
         'Shadow_Squat': 2.458, 'Shadow_Victory': 5.167, 'Shadow_WaistRoll': 13.000, 'Shadow_WideSquat': 3.125,
         'Shadow_WristAnkleRoll': 14.000}
# Hips height range in the FBX (Y keys x37.75, cm) - the imported anim must give the same (world Z of Hips)
HIPS = {'Shadow_Squat': (26.80, 33.98), 'Shadow_JumpSquat': (26.80, 67.95), 'Shadow_Lunge': (26.43, 33.98), 'Shadow_Victory': (30.96, 38.88),
        'Shadow_ShoulderRoll': (33.98, 33.98)}
P = globals().get('P') or {'steps': ['check']}
STEPS = P.get('steps', ['check'])
RES = {'steps': list(STEPS), 'errors': [], 'log': []}
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
os.makedirs(OUTD, exist_ok=True)


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| SHX ' + s)


def no_play():
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running')


def step_anims():
    no_play()
    skel = unreal.load_asset(SKEL)
    if skel is None:
        raise RuntimeError('no ' + SKEL)
    flag = 'Interchange.FeatureFlags.Import.FBX'
    was = unreal.SystemLibrary.get_console_variable_bool_value(flag)
    if was:
        unreal.SystemLibrary.execute_console_command(None, flag + ' false')
    try:
        t = unreal.AssetImportTask()
        t.set_editor_property('filename', SRC)
        t.set_editor_property('destination_path', ADIR)
        t.set_editor_property('destination_name', 'Shadow_Exercises')
        t.set_editor_property('automated', True); t.set_editor_property('replace_existing', True); t.set_editor_property('save', False)
        ui = unreal.FbxImportUI()
        ui.set_editor_property('automated_import_should_detect_type', False)
        ui.set_editor_property('import_materials', False); ui.set_editor_property('import_textures', False)
        ui.set_editor_property('create_physics_asset', False)
        ui.set_editor_property('import_mesh', False); ui.set_editor_property('import_as_skeletal', True)
        ui.set_editor_property('import_animations', True)
        ui.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property('original_import_type', unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property('skeleton', skel)
        ad = ui.get_editor_property('anim_sequence_import_data')
        for k, v in [('import_uniform_scale', 1.0), ('convert_scene', True), ('convert_scene_unit', False), ('force_front_x_axis', False),
                     ('import_bone_tracks', True), ('animation_length', unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME),
                     ('use_default_sample_rate', False), ('custom_sample_rate', FPS), ('remove_redundant_keys', False),
                     ('import_custom_attribute', False), ('delete_existing_morph_target_curves', False), ('do_not_import_curve_with_zero', True)]:
            try:
                ad.set_editor_property(k, v)
            except Exception as e:
                L('  option skipped', k, str(e)[:80])
        ui.set_editor_property('anim_sequence_import_data', ad)
        t.set_editor_property('options', ui)
        AT.import_asset_tasks([t])
        got = [str(p).split('.')[0] for p in t.get_editor_property('imported_object_paths')]
    finally:
        if was:
            unreal.SystemLibrary.execute_console_command(None, flag + ' true')
    L('imported (the task lists only the last one)', got)
    # the importer names every sequence '<destination>_<stack>' = 'Shadow_Exercises_Shadow_<Name>' -> rename to the stack name
    made = [str(p).split('.')[0] for p in EAL.list_assets(ADIR, recursive=False, include_folder=False)
            if str(p).split('.')[0].split('/')[-1].startswith('Shadow_Exercises_')]
    L('made', len(made))
    for p in made:
        short = p.split('/')[-1]
        want = short[len('Shadow_Exercises_'):]
        if want in NAMES:
            dst = ADIR + '/' + want
            if EAL.does_asset_exist(dst):
                EAL.delete_asset(dst)
            L('  rename', short, '->', want, EAL.rename_asset(p, dst))
    for n in NAMES:
        if EAL.does_asset_exist(ADIR + '/' + n):
            EAL.save_asset(ADIR + '/' + n, only_if_is_dirty=False)


def check():
    out = {'anims': {}, 'missing': [], 'extra': []}
    have = sorted(str(p).split('.')[0].split('/')[-1] for p in EAL.list_assets(ADIR, recursive=False, include_folder=False))
    out['extra'] = [h for h in have if h not in NAMES and h != 'Idle_Shadow']
    skel = unreal.load_asset(SKEL)
    W = unreal.AnimPoseSpaces.WORLD
    opts = unreal.AnimPoseEvaluationOptions()
    for n, sec in NAMES.items():
        a = unreal.load_asset(ADIR + '/' + n) if EAL.does_asset_exist(ADIR + '/' + n) else None
        if a is None:
            out['missing'].append(n); continue
        ln = unreal.AnimationLibrary.get_sequence_length(a)
        nf = unreal.AnimationLibrary.get_num_frames(a)
        sk = a.get_editor_property('skeleton')
        tracks = [str(x) for x in unreal.AnimationLibrary.get_animation_track_names(a)]
        # 24 samples over the anim: Hips world height, Hips scale, Hips-Head and Hips-LeftFoot distances (bones bunched = distances ~0)
        zs, hh, hf, sc = [], [], [], []
        for k in range(25):
            pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(a, ln * k / 24.0, opts)
            hp = unreal.AnimPoseExtensions.get_bone_pose(pose, 'Hips', W)
            he = unreal.AnimPoseExtensions.get_bone_pose(pose, 'Head', W).translation
            lf = unreal.AnimPoseExtensions.get_bone_pose(pose, 'LeftFoot', W).translation
            h = hp.translation
            zs.append(h.z); sc.append(hp.scale3d.x)
            hh.append(math.dist((h.x, h.y, h.z), (he.x, he.y, he.z))); hf.append(math.dist((h.x, h.y, h.z), (lf.x, lf.y, lf.z)))
        ok_len = abs(ln - sec) < 0.06
        ok_hips = True
        if n in HIPS:
            lo, hi = HIPS[n]
            ok_hips = abs(min(zs) - lo) < 1.0 and abs(max(zs) - hi) < 1.0
        ok_body = min(hh) > 35 and max(hh) < 55 and min(hf) > 12 and all(abs(s - 1) < 0.01 for s in sc)
        out['anims'][n] = {'sec': round(ln, 3), 'frames': nf, 'skeleton_ok': sk is not None and sk.get_path_name().split('.')[0] == SKEL,
                           'tracks': len(tracks), 'extra_tracks': [t for t in tracks if t in ('Armature', 'Shadow_Armature')],
                           'hips_z': [round(min(zs), 2), round(max(zs), 2)], 'hips_head': [round(min(hh), 1), round(max(hh), 1)],
                           'hips_foot': [round(min(hf), 1), round(max(hf), 1)], 'hips_scale': [round(min(sc), 3), round(max(sc), 3)],
                           'ok': ok_len and ok_hips and ok_body and sk is not None}
    out['all_ok'] = not out['missing'] and all(v['ok'] for v in out['anims'].values())
    RES['check'] = out
    L('check missing', len(out['missing']), 'extra', out['extra'], 'all_ok', out['all_ok'])
    for n, v in out['anims'].items():
        L('  ', n, json.dumps(v))


try:
    for s in STEPS:
        L('step', s)
        {'anims': step_anims, 'check': check}[s]()
except Exception:
    RES['errors'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / ')[-700:])
with open(OUTD + 'import_shadow_ex_' + '_'.join(STEPS) + '.json', 'w', encoding='utf-8') as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(RES['errors']))
