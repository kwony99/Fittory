# import_bunny_ex.py - the modeler's exercise animations (Bunny_Exercises.fbx, 11/28) -> training bunny only (2026-11-28, HANDOFF 21)
# The modeler's new rig = V4 bones + a Tail bone, and different thigh / shin bind pose (thigh roll ~41 deg, knee 3.7 cm lower):
#   the anims can't go on SK_Bunny_V3_Skeleton as they are (legs would twist) -> own skeleton SK_BunnyEx + IK retarget to V3,
#   like the Mixamo anims (mixamo_import_boss.py). The game bunny (BP_Bunny) is not touched; only BP_HomeManager.ExAnims.
# Before: python3 bunny_ex_prep.py Bunny_Exercises.fbx Saved/BunnyEx/Bunny_Exercises_x37.fbx (scale 100 out, lengths x37.75, no WindUp_Key)
# Steps (STEPS on the py line, default ['import', 'rig']):
#   'import' SK_BunnyEx (mesh + skeleton + 2 knee morph targets) + the 8 takes -> /Game/_SourceArt/BunnyEx/Ex_<Take> (24 fps, file rate)
#   'rig'    IK_BunnyEx + RTG_BunnyExV3 (/Game/_Jelly/Anims, same setup as RTG_BunnyMixV3) -> retarget RETARGET
#            -> /Game/_SourceArt/bunny_v3/Anims/Ex_<Take>_V3, knee morph curves taken out of the _V3 copies (V3/V4 have no such morphs),
#            then numbers: source vs V3 bone positions, lowest foot, length / frames
#   'apply'  BP_HomeManager ExAnims (BP default + the HomeManager in L_Home) = APPLY, Save Current Level (opens L_Home if needed,
#            refuses when the open map has unsaved changes - L_Art must never be saved)
#   'mats'   (also run by 'import') engine DefaultMaterial on SK_BunnyEx + V3 materials the import touched reloaded from disk
#   'check'  read-only: numbers of 'rig' again + ExAnims now
# Run in the editor, not in Play:
#   py STEPS=['import','rig']; REDO=[]; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/import_bunny_ex.py',encoding='utf-8').read())
#   py STEPS=['apply']; REDO=[]; exec(open(r'...같은 경로...',encoding='utf-8').read())
#   REDO: names to make again even if they exist ('SK_BunnyEx' = import again + retarget all 4 again, 'IK_BunnyEx', 'RTG_BunnyExV3',
#         'Ex_Squat' = retarget only that one again)
# Result: Saved/ClaudeSurvey/p21/import_bunny_ex.json, log 'CLAUDE| BEX'
import unreal, os, json, traceback
try:
    STEPS
except NameError:
    STEPS = ['import', 'rig']
try:
    REDO
except NameError:
    REDO = []
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/').rstrip('/')
FBX = ROOT + '/Saved/BunnyEx/Bunny_Exercises_x37.fbx'
D_SRC = '/Game/_SourceArt/BunnyEx'
D_RIG = '/Game/_Jelly/Anims'
D_OUT = '/Game/_SourceArt/bunny_v3/Anims'
MESH = 'SK_BunnyEx'
TAKES = ['Bunny_Squat', 'Bunny_JumpSquat', 'Bunny_Lunge', 'Bunny_Oblique', 'Bunny_KneeRoll', 'Bunny_ShoulderRoll', 'Bunny_WaistRoll', 'Bunny_WristAnkleRoll']
def ex_name(take):
    return 'Ex_' + take.replace('Bunny_', '')
RETARGET = ['Ex_Squat', 'Ex_JumpSquat', 'Ex_Lunge', 'Ex_Oblique']     # the training exercises (warm-up rolls stay for later)
MGR_PATH = '/Game/_Jelly/Home/Blueprints/BP_HomeManager'
MGR_CLS = MGR_PATH + '.BP_HomeManager_C'
HOME_MAP = '/Game/_Jelly/Maps/L_Home'
# ExAnims index = exercise number (ExNames: 0 스쿼트, 1 점프 스쿼트, 2 런지, 3 오블리크, 4 와이드 스쿼트 = no new anim, stays Air_Squat_V3)
APPLY = {0: 'Ex_Squat_V3', 1: 'Ex_JumpSquat_V3', 2: 'Ex_Lunge_V3', 3: 'Ex_Oblique_V3'}
OUTJ = ROOT + '/Saved/ClaudeSurvey/p21/import_bunny_ex.json'
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BEX ' + s)
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

def dirty():
    out = []
    for fn in ('get_dirty_content_packages', 'get_dirty_map_packages'):
        try:
            out += [p.get_name() for p in getattr(unreal.EditorLoadingAndSavingUtils, fn)()]
        except Exception as e:
            out.append(fn + '? ' + str(e)[:60])
    return out

def import_task():
    t = unreal.AssetImportTask()
    t.set_editor_property('filename', FBX)
    t.set_editor_property('destination_path', D_SRC)
    t.set_editor_property('destination_name', MESH)
    t.set_editor_property('automated', True)
    t.set_editor_property('replace_existing', True)
    t.set_editor_property('save', False)
    ui = unreal.FbxImportUI()
    ui.set_editor_property('automated_import_should_detect_type', False)
    ui.set_editor_property('import_materials', False)
    ui.set_editor_property('import_textures', False)
    ui.set_editor_property('create_physics_asset', False)
    ui.set_editor_property('import_mesh', True)
    ui.set_editor_property('import_as_skeletal', True)
    ui.set_editor_property('import_animations', True)
    ui.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property('original_import_type', unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    sd = ui.get_editor_property('skeletal_mesh_import_data')
    for k, v in [('import_uniform_scale', 1.0), ('convert_scene', True), ('convert_scene_unit', False), ('force_front_x_axis', False),
                 ('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS), ('preserve_smoothing_groups', True),
                 ('import_meshes_in_bone_hierarchy', True), ('import_morph_targets', True), ('update_skeleton_reference_pose', False),
                 ('use_t0_as_ref_pose', False)]:
        sd.set_editor_property(k, v)
    ui.set_editor_property('skeletal_mesh_import_data', sd)
    ad = ui.get_editor_property('anim_sequence_import_data')
    ad.set_editor_property('import_bone_tracks', True)
    ad.set_editor_property('import_uniform_scale', 1.0)
    ad.set_editor_property('convert_scene', True)
    ad.set_editor_property('animation_length', unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    ad.set_editor_property('use_default_sample_rate', False)
    try:
        ad.set_editor_property('custom_sample_rate', 24)     # the file is 24 fps, every frame keyed
    except Exception as e:
        L('custom_sample_rate?', str(e)[:80])
    ui.set_editor_property('anim_sequence_import_data', ad)
    t.set_editor_property('options', ui)
    return t

def rate_info(path):
    out = []
    try:
        out.append(unreal.AnimationLibrary.get_num_frames(unreal.load_asset(path)))
    except Exception as e:
        out.append('frames? ' + str(e)[:60])
    ad = EAL.find_asset_data(path)
    for tag in ('ImportFileFramerate', 'ImportResampleFramerate'):
        try:
            out.append(str(ad.get_tag_value(tag)))
        except Exception as e:
            out.append(tag + '? ' + str(e)[:40])
    return out

def step_import():
    mesh_path = D_SRC + '/' + MESH
    if EAL.does_asset_exist(mesh_path) and MESH not in REDO:
        L('import skipped (SK_BunnyEx exists, REDO to import again)')
        return
    if not os.path.exists(FBX):
        raise RuntimeError('missing ' + FBX)
    if EAL.does_asset_exist(mesh_path):
        # import again = start clean: an import over the old SK_BunnyEx brings no new takes (found 11/28) ->
        # delete what uses it first (retargeter, IK rig), then the takes, the mesh and its skeleton
        gone = []
        for p in [D_RIG + '/RTG_BunnyExV3', D_RIG + '/IK_BunnyEx'] + [D_SRC + '/' + ex_name(t) for t in TAKES] + [mesh_path, D_SRC + '/' + MESH + '_Skeleton']:
            if EAL.does_asset_exist(p):
                gone.append([p.split('/')[-1], EAL.delete_asset(p)])
        L('deleted before the new import', gone)
    flag = 'Interchange.FeatureFlags.Import.FBX'
    was = unreal.SystemLibrary.get_console_variable_bool_value(flag)
    L('interchange fbx flag was', was)
    if was:
        unreal.SystemLibrary.execute_console_command(None, flag + ' false')
    try:
        t = import_task()
        AT.import_asset_tasks([t])
        L('imported', [str(p) for p in t.get_editor_property('imported_object_paths')])
    finally:
        if was:
            unreal.SystemLibrary.execute_console_command(None, flag + ' true')
            L('interchange fbx flag restored', unreal.SystemLibrary.get_console_variable_bool_value(flag))
    # rename the takes: <whatever>_Bunny_Squat -> Ex_Squat (longest take name first: Bunny_Squat is not a suffix of Bunny_JumpSquat)
    have = [str(p).split('.')[0] for p in EAL.list_assets(D_SRC, recursive=False, include_folder=False)]
    L('BunnyEx assets after import', [p.split('/')[-1] for p in have])
    for p in have:
        nm = p.split('/')[-1]
        if nm.startswith('Ex_'):
            continue
        for take in sorted(TAKES, key=len, reverse=True):
            if nm.endswith(take):
                dst = D_SRC + '/' + ex_name(take)
                if EAL.does_asset_exist(dst):
                    EAL.delete_asset(dst)
                ok = EAL.rename_asset(p, dst)
                L('rename', nm, '->', ex_name(take), ok)
                break
    for take in TAKES:
        p = D_SRC + '/' + ex_name(take)
        if not EAL.does_asset_exist(p):
            R['err'].append('missing take ' + p)
    for p in [str(x).split('.')[0] for x in EAL.list_assets(D_SRC, recursive=False, include_folder=False)]:
        EAL.save_asset(p, only_if_is_dirty=False)
    step_mats()
    mesh = unreal.load_asset(mesh_path)
    b = mesh.get_bounds()
    morphs = []
    try:
        morphs = [str(n) for n in mesh.get_all_morph_target_names()]
    except Exception as e:
        morphs = ['? ' + str(e)[:60]]
    L('mesh', mesh.get_path_name(), 'skeleton', mesh.get_editor_property('skeleton').get_path_name(),
      'bounds origin', [round(b.origin.x, 1), round(b.origin.y, 1), round(b.origin.z, 1)],
      'extent', [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1)], 'morphs', morphs)
    R['mesh'] = {'extent_z2': round(2 * b.box_extent.z, 1), 'top': round(b.origin.z + b.box_extent.z, 1), 'morphs': morphs}

def step_mats():
    # The importer finds the V3 bunny materials by name (Body_Mat, Head_Mat, ...) and puts them on SK_BunnyEx; its knee morph
    # targets then turn on 'Used with Morph Targets' in Body_Mat / Clothes_Mat / Stitch_Mat (found 11/28: 3 V3 materials dirty).
    # SK_BunnyEx is only the retarget source -> engine DefaultMaterial on every slot, and the V3 materials are reloaded from disk.
    mesh = unreal.load_asset(D_SRC + '/' + MESH)
    dm = unreal.load_asset('/Engine/EngineMaterials/DefaultMaterial')
    mesh.modify()
    sl = list(mesh.get_editor_property('materials'))
    for sm in sl:
        sm.set_editor_property('material_interface', dm)
    mesh.set_editor_property('materials', sl)
    EAL.save_asset(D_SRC + '/' + MESH, only_if_is_dirty=False)
    v3 = [p for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages() if p.get_name().startswith('/Game/_SourceArt/bunny_v3/')
          and not p.get_name().split('/')[-1].startswith('Ex_')]
    L('V3 packages changed by the import (reloaded from disk, not saved)', [p.get_name() for p in v3])
    if v3:
        try:
            unreal.EditorLoadingAndSavingUtils.reload_packages(v3, unreal.ReloadPackagesInteractionMode.ASSUME_POSITIVE)
        except Exception as e:
            L('reload err', str(e)[:160])
    L('slots now', [str(sm.get_editor_property('material_interface').get_name()) for sm in mesh.get_editor_property('materials')], 'dirty', dirty())

def make_rig(name, mesh):
    path = D_RIG + '/' + name
    if EAL.does_asset_exist(path) and name not in REDO and MESH not in REDO:
        return unreal.load_asset(path)
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    rig = AT.create_asset(name, D_RIG, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(mesh)
    ok = c.apply_auto_generated_retarget_definition()
    fb = c.apply_auto_fbik()
    chains = []
    for ch in c.get_retarget_chains():
        try:
            chains.append('%s[%s>%s goal=%s]' % (ch.chain_name, ch.start_bone.bone_name, ch.end_bone.bone_name, ch.ik_goal_name))
        except Exception:
            chains.append(str(ch))
    L(name, 'auto', ok, 'fbik', fb, 'root', c.get_retarget_root(), 'chains', ' '.join(chains))
    return rig

def wpos(pose, b):
    try:
        v = unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD).translation
        return (v.x, v.y, v.z)
    except Exception:
        return None

BONES = ['Hips', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase', 'LeftHand', 'RightHand', 'Head']
def numbers(n):
    # source Ex_<n> (SK_BunnyEx) vs Ex_<n>_V3 (V3 bunny): biggest bone position difference, lowest foot / toe, length
    src = unreal.load_asset(D_SRC + '/' + n)
    dst = unreal.load_asset(D_OUT + '/' + n + '_V3')
    if src is None or dst is None:
        return {'missing': [src is None, dst is None]}
    ln_s = unreal.AnimationLibrary.get_sequence_length(src)
    ln_d = unreal.AnimationLibrary.get_sequence_length(dst)
    opts = unreal.AnimPoseEvaluationOptions()
    nf = 24
    diff = {}
    low = {'src': 1e9, 'v3': 1e9}
    rows = []
    for k in range(nf + 1):
        t = ln_s * k / nf
        ps = unreal.AnimPoseExtensions.get_anim_pose_at_time(src, t, opts)
        pd = unreal.AnimPoseExtensions.get_anim_pose_at_time(dst, min(t, ln_d), opts)
        row = [round(t, 2)]
        for b in BONES:
            a = wpos(ps, b); c = wpos(pd, b)
            if a is None or c is None:
                diff[b] = 'missing'
                continue
            dd = ((a[0] - c[0]) ** 2 + (a[1] - c[1]) ** 2 + (a[2] - c[2]) ** 2) ** 0.5
            if not isinstance(diff.get(b), str):
                diff[b] = max(diff.get(b, 0.0), dd)
            if b in ('LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase'):
                low['src'] = min(low['src'], a[2]); low['v3'] = min(low['v3'], c[2])
            if b in ('Hips', 'LeftFoot', 'RightFoot', 'LeftHand'):
                row.append([round(c[0], 1), round(c[1], 1), round(c[2], 1)])
        rows.append(row)
    # standing up? Hips height at frame 0 must be ~34 cm on Z (11/28 first import: Hips on -Y = lying on its back)
    p0s = unreal.AnimPoseExtensions.get_anim_pose_at_time(src, 0.0, opts); p0d = unreal.AnimPoseExtensions.get_anim_pose_at_time(dst, 0.0, opts)
    up = {'src_hips0': [round(x, 2) for x in wpos(p0s, 'Hips')], 'v3_hips0': [round(x, 2) for x in wpos(p0d, 'Hips')]}
    up['standing'] = up['src_hips0'][2] > 25 and up['v3_hips0'][2] > 25
    if not up['standing']:
        R['err'].append(n + ' not standing ' + str(up))
    curves = []
    try:
        curves = [str(x) for x in unreal.AnimationLibrary.get_animation_curve_names(dst, unreal.RawCurveTrackTypes.RCT_FLOAT)]
    except Exception as e:
        curves = ['? ' + str(e)[:60]]
    return {'len_src': round(ln_s, 3), 'len_v3': round(ln_d, 3), 'rate_src': rate_info(D_SRC + '/' + n), 'rate_v3': rate_info(D_OUT + '/' + n + '_V3'),
            'max_diff_cm': {b: (round(v, 2) if not isinstance(v, str) else v) for b, v in diff.items()},
            'lowest_foot_z': {k: round(v, 2) for k, v in low.items()}, 'up': up, 'curves_v3': curves, 'rows_v3': rows[::4]}

def step_rig():
    mesh = unreal.load_asset(D_SRC + '/' + MESH)
    if mesh is None:
        raise RuntimeError('run the import step first')
    src_rig = make_rig('IK_BunnyEx', mesh)
    tgt_rig = unreal.load_asset(D_RIG + '/IK_BunnyV3')
    tgt_mesh = unreal.load_asset('/Game/_SourceArt/bunny_v3/SK_Bunny_V3')
    SRC = unreal.RetargetSourceOrTarget.SOURCE
    TGT = unreal.RetargetSourceOrTarget.TARGET
    rtg_path = D_RIG + '/RTG_BunnyExV3'
    if not EAL.does_asset_exist(rtg_path) or 'RTG_BunnyExV3' in REDO:
        if EAL.does_asset_exist(rtg_path):
            EAL.delete_asset(rtg_path)
        rtg = AT.create_asset('RTG_BunnyExV3', D_RIG, unreal.IKRetargeter, unreal.IKRetargetFactory())
        rc = unreal.IKRetargeterController.get_controller(rtg)
        rc.set_ik_rig(SRC, src_rig)
        rc.set_ik_rig(TGT, tgt_rig)
        rc.set_preview_mesh(SRC, mesh)
        rc.set_preview_mesh(TGT, tgt_mesh)
        if rc.get_num_retarget_ops() == 0:
            rc.add_default_ops()
        rc.assign_ik_rig_to_all_ops(SRC, src_rig)
        rc.assign_ik_rig_to_all_ops(TGT, tgt_rig)
        rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
        rc.auto_align_all_bones(TGT, unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN)
        for i in range(rc.get_num_retarget_ops()):
            if str(rc.get_op_name(i)) == 'Root Motion':
                rc.set_retarget_op_enabled(i, False)
        L('RTG new')
    rtg = unreal.load_asset(rtg_path)
    rc = unreal.IKRetargeterController.get_controller(rtg)
    L('RTG ops', [(str(rc.get_op_name(i)), rc.get_retarget_op_enabled(i)) for i in range(rc.get_num_retarget_ops())])
    try:
        L('RTG map', ' '.join('%s<-%s' % (ch.chain_name, rc.get_source_chain(ch.chain_name))
                              for ch in unreal.IKRigController.get_controller(tgt_rig).get_retarget_chains()))
    except Exception as e:
        L('map err', e)
    todo = []
    for n in RETARGET:
        out = D_OUT + '/' + n + '_V3'
        if EAL.does_asset_exist(out) and n not in REDO and MESH not in REDO:
            continue
        if EAL.does_asset_exist(out):
            EAL.delete_asset(out)
        todo.append(EAL.find_asset_data(D_SRC + '/' + n))
    if todo:
        res = unreal.IKRetargetBatchOperation.duplicate_and_retarget(todo, mesh, tgt_mesh, rtg, '', '', '', '_V3', D_OUT, False, False, True)
        L('retarget', [str(a.package_name) for a in res])
        # knee morph curves (Fix_Knee_Left / Right) came along: V3 / V4 / skins have no such morph targets -> take them out of the copies
        for n in RETARGET:
            a = unreal.load_asset(D_OUT + '/' + n + '_V3')
            if a is None:
                continue
            names = [str(x) for x in unreal.AnimationLibrary.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT)]
            for c in names:
                if c.startswith('Fix_Knee'):
                    unreal.AnimationLibrary.remove_curve(a, c, False)
            L('curves', n + '_V3', names, '->', [str(x) for x in unreal.AnimationLibrary.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT)])
    for p in [D_RIG + '/IK_BunnyEx', rtg_path] + [D_OUT + '/' + n + '_V3' for n in RETARGET]:
        if EAL.does_asset_exist(p):
            EAL.save_asset(p, only_if_is_dirty=False)
    L('dirty after rig', dirty())

def step_numbers():
    R['numbers'] = {}
    for n in RETARGET:
        try:
            r = numbers(n)
            R['numbers'][n] = r
            L('numbers', n, json.dumps({k: v for k, v in r.items() if k != 'rows_v3'}, ensure_ascii=False))
        except Exception as e:
            L('numbers err', n, str(e)[:160])

def show_ex(obj, tag):
    try:
        L(tag, 'ExAnims', [a.get_name() if a else None for a in obj.get_editor_property('ExAnims')],
          'ExNames', [str(t) for t in obj.get_editor_property('ExNames')], 'ExKinds', list(obj.get_editor_property('ExKinds')))
    except Exception as e:
        L(tag, 'read err', str(e)[:120])

def step_apply():
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_name() != 'L_Home':
        dm = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
        if dm:
            raise RuntimeError('open map %s has unsaved changes %s - switch to L_Home by hand (Don\'t Save)' % (world.get_name(), dm))
        L('load L_Home from', world.get_name(), LS.load_level(HOME_MAP))
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        if world.get_name() != 'L_Home':
            raise RuntimeError('L_Home did not open (now %s)' % world.get_name())
    from editor_toolset.toolsets.blueprint import BlueprintTools as BT
    bp = unreal.load_asset(MGR_PATH)
    cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
    show_ex(cdo, 'BP before')
    anims = list(cdo.get_editor_property('ExAnims'))
    for i, n in APPLY.items():
        a = unreal.load_asset(D_OUT + '/' + n)
        if a is None:
            raise RuntimeError('missing ' + n)
        anims[i] = a
    cdo.set_editor_property('ExAnims', anims)
    BT.compile_blueprint(bp)
    EAL.save_asset(MGR_PATH, only_if_is_dirty=False)
    cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
    show_ex(cdo, 'BP after')
    ms = [a for a in EAS.get_all_level_actors() if a.get_class().get_name() == 'BP_HomeManager_C']
    if len(ms) != 1:
        raise RuntimeError('BP_HomeManager in L_Home: %d' % len(ms))
    m = ms[0]
    show_ex(m, 'L_Home before')
    ia = list(m.get_editor_property('ExAnims'))
    for i, n in APPLY.items():
        if i < len(ia):
            ia[i] = unreal.load_asset(D_OUT + '/' + n)
    m.set_editor_property('ExAnims', ia)
    show_ex(m, 'L_Home after')
    L('save level', LS.save_current_level())
    L('dirty after apply', dirty())

try:
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    L('steps', STEPS, 'redo', REDO)
    if 'import' in STEPS:
        step_import()
    if 'mats' in STEPS:
        step_mats()
    if 'rig' in STEPS:
        step_rig()
    if 'rig' in STEPS or 'check' in STEPS:
        step_numbers()
    if 'apply' in STEPS:
        step_apply()
    if 'check' in STEPS:
        cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
        show_ex(cdo, 'BP now')
    L('DONE', 'errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
