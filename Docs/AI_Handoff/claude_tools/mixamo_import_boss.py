# mixamo_import_boss.py - import Mixamo FBX made on the Mixamo character BUNNY_FOR_MIXAMO and retarget to bunny V3 (2026-11-18, HANDOFF.md 14-17)
# BUNNY_FOR_MIXAMO is NOT the September bunny (SK_Bunny, 49 bones): 33 bones, shorter legs -> its own skeleton SK_BunnyMix.
# Steps (each step is skipped when its asset already exists):
#   1) SK_BunnyMix (mesh + skeleton) from the first "With Skin" FBX (MESH_FROM)           -> /Game/_SourceArt/BunnyMix/
#   2) every FBX in Saved/Mixamo (NAMES or all) -> animation only on SK_BunnyMix_Skeleton -> /Game/_SourceArt/BunnyMix/<Name>
#   3) IK_BunnyMix (auto retarget definition) + RTG_BunnyMixV3 (source IK_BunnyMix, target existing IK_BunnyV3,
#      default ops, fuzzy chain map, auto align, 'Root Motion' op off like RTG_BunnyV3)      -> /Game/_Jelly/Anims/
#   4) duplicate_and_retarget -> /Game/_SourceArt/bunny_v3/Anims/<Name>_V3 (skips names that already have _V3 unless REDO)
# Run in the editor (not in PIE): py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/mixamo_import_boss.py',encoding='utf-8').read())
#   re-import one file that was downloaded again: py REDO=['Boss_WindBack']; NAMES=None; exec(open(...).read())
#   NOTE: names set on the py line stay in the editor's Python globals -> always give REDO / NAMES / MIXDIR on the line
# Animations are sampled at 30 fps (use_default_sample_rate). Mixamo bakes a few leg curves (RightLeg / RightFoot rotation,
#   157-158 keys on a 1/300 s grid) next to the normal 30 fps keys -> the automatic rate was LCM(30, 94) = 1410 fps
#   and every anim became 6.6 MB (V3 copy too) instead of ~0.3 MB (found 11/18 on Boss_WindBack).
# Result: Saved/ClaudeSurvey/s4/mixamo_import.json, log 'CLAUDE| MIX'
import unreal, os, json, traceback, math
try:
    MIXDIR
except NameError:
    MIXDIR = r'C:/UnrealProjects/Capstone1_Project/Saved/Mixamo'
MESH_FROM = 'Boss_WindBack.fbx'
try:
    NAMES
except NameError:
    NAMES = None      # None = every .fbx in MIXDIR (set before exec: py NAMES=['Boss_Walk']; exec(...))
try:
    REDO
except NameError:
    REDO = []         # names to import / retarget again even if they exist (py REDO=['Boss_WindBack']; exec(...))
D_SRC = '/Game/_SourceArt/BunnyMix'
D_RIG = '/Game/_Jelly/Anims'
D_OUT = '/Game/_SourceArt/bunny_v3/Anims'
OUTJ = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/mixamo_import.json'
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| MIX ' + s)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()

def cvar_bool(name):
    try:
        return unreal.SystemLibrary.get_console_variable_bool_value(name)
    except Exception:
        return None

def fbx_task(src, name, as_anim, skeleton=None):
    t = unreal.AssetImportTask()
    t.set_editor_property('filename', src)
    t.set_editor_property('destination_path', D_SRC)
    t.set_editor_property('destination_name', name)
    t.set_editor_property('automated', True)
    t.set_editor_property('replace_existing', True)
    t.set_editor_property('save', False)
    ui = unreal.FbxImportUI()
    ui.set_editor_property('automated_import_should_detect_type', False)
    ui.set_editor_property('import_materials', False)
    ui.set_editor_property('import_textures', False)
    ui.set_editor_property('create_physics_asset', False)
    if as_anim:
        ui.set_editor_property('import_mesh', False)
        ui.set_editor_property('import_as_skeletal', True)
        ui.set_editor_property('import_animations', True)
        ui.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property('original_import_type', unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property('skeleton', skeleton)
        ad = ui.get_editor_property('anim_sequence_import_data')
        ad.set_editor_property('import_bone_tracks', True)
        ad.set_editor_property('animation_length', unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        ad.set_editor_property('use_default_sample_rate', True)   # 30 fps (see the note at the top)
    else:
        ui.set_editor_property('import_mesh', True)
        ui.set_editor_property('import_as_skeletal', True)
        ui.set_editor_property('import_animations', False)
        ui.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        ui.set_editor_property('original_import_type', unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    t.set_editor_property('options', ui)
    return t

def run_tasks(tasks):
    at.import_asset_tasks(tasks)
    out = []
    for t in tasks:
        out.append([str(p) for p in t.get_editor_property('imported_object_paths')])
    return out

def rate_info(path):
    # [frames, import file rate, import resample rate] of an anim asset (asset registry tags)
    out = []
    try:
        out.append(unreal.AnimationLibrary.get_num_frames(unreal.load_asset(path)))
    except Exception as e:
        out.append('frames? ' + str(e)[:60])
    ad = eal.find_asset_data(path)
    for tag in ('ImportFileFramerate', 'ImportResampleFramerate'):
        try:
            out.append(str(ad.get_tag_value(tag)))
        except Exception as e:
            out.append(tag + '? ' + str(e)[:60])
    return out

def make_rig(name, mesh):
    path = D_RIG + '/' + name
    if eal.does_asset_exist(path) and name not in REDO:
        return unreal.load_asset(path), False
    rig = at.create_asset(name, D_RIG, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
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
    return rig, True

try:
    # FBX importer: use the legacy importer so FbxImportUI options are respected
    flag = 'Interchange.FeatureFlags.Import.FBX'
    was = cvar_bool(flag)
    L('interchange fbx flag was', was)
    if was:
        unreal.SystemLibrary.execute_console_command(None, flag + ' false')
    try:
        files = sorted(f for f in os.listdir(MIXDIR) if f.lower().endswith('.fbx'))
        names = [os.path.splitext(f)[0] for f in files]
        if NAMES:
            names = [n for n in names if n in NAMES]
        L('fbx files', names)
        mesh_path = D_SRC + '/SK_BunnyMix'
        if not eal.does_asset_exist(mesh_path) or 'SK_BunnyMix' in REDO:
            res = run_tasks([fbx_task(MIXDIR + '/' + MESH_FROM, 'SK_BunnyMix', False)])
            L('mesh import', res)
        mesh = unreal.load_asset(mesh_path)
        skel = mesh.get_editor_property('skeleton')
        L('mesh', mesh.get_path_name(), 'skeleton', skel.get_path_name())
        tasks = []
        for n in names:
            if eal.does_asset_exist(D_SRC + '/' + n) and n not in REDO:
                continue
            tasks.append(fbx_task(MIXDIR + '/' + n + '.fbx', n, True, skel))
        if tasks:
            L('anim import', run_tasks(tasks))
    finally:
        if was:
            unreal.SystemLibrary.execute_console_command(None, flag + ' true')
            L('interchange fbx flag restored', cvar_bool(flag))
    # list what is in the BunnyMix folder
    have = [str(p) for p in eal.list_assets(D_SRC, recursive=False, include_folder=False)]
    L('BunnyMix assets', have)
    # rigs + retargeter
    src_rig, new_src = make_rig('IK_BunnyMix', mesh)
    tgt_rig = unreal.load_asset(D_RIG + '/IK_BunnyV3')
    tgt_mesh = unreal.load_asset('/Game/_SourceArt/bunny_v3/SK_Bunny_V3')
    SRC = unreal.RetargetSourceOrTarget.SOURCE
    TGT = unreal.RetargetSourceOrTarget.TARGET
    rtg_path = D_RIG + '/RTG_BunnyMixV3'
    if not eal.does_asset_exist(rtg_path) or 'RTG_BunnyMixV3' in REDO:
        rtg = at.create_asset('RTG_BunnyMixV3', D_RIG, unreal.IKRetargeter, unreal.IKRetargetFactory())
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
        mapping = []
        for ch in unreal.IKRigController.get_controller(tgt_rig).get_retarget_chains():
            mapping.append('%s<-%s' % (ch.chain_name, rc.get_source_chain(ch.chain_name)))
        L('RTG map', ' '.join(mapping))
    except Exception as e:
        L('map err', e)
    # retarget
    todo = []
    for n in names:
        if eal.does_asset_exist(D_OUT + '/' + n + '_V3') and n not in REDO:
            continue
        if eal.does_asset_exist(D_SRC + '/' + n):
            todo.append(eal.find_asset_data(D_SRC + '/' + n))
    if todo:
        res = unreal.IKRetargetBatchOperation.duplicate_and_retarget(todo, mesh, tgt_mesh, rtg, '', '', '', '_V3', D_OUT, False, False, True)
        L('retarget', [str(a.package_name) for a in res])
    # save
    for p in [mesh_path, D_RIG + '/IK_BunnyMix', rtg_path] + [D_SRC + '/' + n for n in names] + [D_OUT + '/' + n + '_V3' for n in names]:
        if eal.does_asset_exist(p):
            eal.save_asset(p, only_if_is_dirty=False)
    sk = unreal.load_asset(D_SRC + '/SK_BunnyMix_Skeleton')
    if sk:
        L('skeleton saved', sk.get_path_name())
        eal.save_asset(sk.get_path_name().split('.')[0], only_if_is_dirty=False)
    # checks on the result
    LOC = unreal.AnimPoseSpaces.LOCAL
    W = unreal.AnimPoseSpaces.WORLD
    R['check'] = {}
    for n in names + ['Idle']:
        ap = D_OUT + '/' + n + '_V3'
        if not eal.does_asset_exist(ap):
            continue
        try:
            anim = unreal.load_asset(ap)
            ln = unreal.AnimationLibrary.get_sequence_length(anim)
            rows = []
            def bp(pose, b):
                try:
                    v = unreal.AnimPoseExtensions.get_bone_pose(pose, b, W).translation
                    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
                except Exception:
                    return None
            for i in range(9):
                tt = ln * i / 8.0
                pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, tt, unreal.AnimPoseEvaluationOptions())
                rows.append([round(tt, 2), bp(pose, 'Hips'), bp(pose, 'LeftFoot'), bp(pose, 'RightFoot'), bp(pose, 'Head'), bp(pose, 'LeftHand')])
            rate = {'v3': rate_info(ap)}
            if eal.does_asset_exist(D_SRC + '/' + n):
                rate['src'] = rate_info(D_SRC + '/' + n)
            R['check'][n] = {'len': round(ln, 3), 'rate': rate, 'rows': rows}
            L('check', n, 'len', round(ln, 3), 'rate', rate, 'hips0', rows[0][1], 'lfoot0', rows[0][2], 'head0', rows[0][4])
        except Exception as e:
            L('check err', n, str(e)[:120])
    L('DONE')
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
