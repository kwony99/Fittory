# import_bunny_ex3.py - the modeler's 3 new training anims (Bunny_Exercises (1).fbx, 12/08, HANDOFF 44) -> training bunny
#   Bunny_WideSquat -> exercise 4 (와이드 스쿼트), Bunny_SideLunge -> 5 (사이드 런지), Bunny_CrossCrunch -> 6 (크로스 크런치)
# Same road as build_victory.py (HANDOFF 26): the file's bind pose = the 11/28 and 12/03 files (checked in the container, difference 0),
#   so only the anims are imported onto SK_BunnyEx_Skeleton, then RTG_BunnyExV3 -> V3 skeleton. The game bunny (BP_Bunny) is not touched.
# Before: python3 -I bunny_ex_prep.py "Bunny_Exercises (1).fbx" Saved/BunnyEx/Bunny_Exercises_v3_x37.fbx
# Steps (STEPS on the py line, default ['import', 'rig', 'loop', 'check']):
#   'import' anim only (11 takes) -> /Game/_SourceArt/BunnyEx/TmpEx3 -> the 3 takes kept as /Game/_SourceArt/BunnyEx/Ex_<Name>,
#            the other 8 takes + the temp folder deleted
#   'rig'    Ex_<Name> -> RTG_BunnyExV3 -> /Game/_SourceArt/bunny_v3/Anims/Ex_<Name>_V3 (knee morph curves taken out)
#   'loop'   Ex_WideSquat_V3 frames 14..60 -> Ex_WideSquatLoop_V3. In the file the knees bend 46 deg in ONE frame at 14 (and straighten at 61)
#            right after the step out; frame 14 = frame 60 (difference 0) -> 14..60 loops without a seam and without the step / pop
#   'check'  read-only numbers: frames, length, standing, bone positions source vs V3, lowest foot, loop seam, ExAnims now
#   'apply'  BP_HomeManager ExAnims [4] [5] [6] (BP default + the HomeManager in L_Home) = APPLY, Save Current Level
#            (opens L_Home if needed, refuses when the open map has unsaved changes - L_Art / L_MainStage must never be saved)
# Run in the editor, not in Play:
#   py STEPS=['import','rig','loop','check']; REDO=[]; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/import_bunny_ex3.py',encoding='utf-8').read())
#   py STEPS=['apply','check']; REDO=[]; exec(open(r'...같은 경로...',encoding='utf-8').read())
#   REDO: names to make again even if they exist ('Ex_WideSquat' = import all 3 again, 'Ex_SideLunge_V3', 'Ex_WideSquatLoop_V3', ...)
# Result: Saved/ClaudeSurvey/bex3/import_bunny_ex3.json, log 'CLAUDE| BEX3'
import unreal, os, json, traceback
try:
    STEPS
except NameError:
    STEPS = ['import', 'rig', 'loop', 'check']
try:
    REDO
except NameError:
    REDO = []
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/').rstrip('/')
FBX = ROOT + '/Saved/BunnyEx/Bunny_Exercises_v3_x37.fbx'
D_SRC = '/Game/_SourceArt/BunnyEx'
D_TMP = D_SRC + '/TmpEx3'
D_RIG = '/Game/_Jelly/Anims'
D_OUT = '/Game/_SourceArt/bunny_v3/Anims'
MESH_EX = D_SRC + '/SK_BunnyEx'
SKEL_EX = D_SRC + '/SK_BunnyEx_Skeleton'
MESH_V3 = '/Game/_SourceArt/bunny_v3/SK_Bunny_V3'
TAKES = {'Bunny_WideSquat': 'Ex_WideSquat', 'Bunny_SideLunge': 'Ex_SideLunge', 'Bunny_CrossCrunch': 'Ex_CrossCrunch'}
LOOP_SRC = 'Ex_WideSquat_V3'
LOOP = 'Ex_WideSquatLoop_V3'
LOOP_START, LOOP_END = 14, 60
APPLY = {4: 'Ex_WideSquatLoop_V3', 5: 'Ex_SideLunge_V3', 6: 'Ex_CrossCrunch_V3'}
MGR_PATH = '/Game/_Jelly/Home/Blueprints/BP_HomeManager'
MGR_CLS = MGR_PATH + '.BP_HomeManager_C'
HOME_MAP = '/Game/_Jelly/Maps/L_Home'
OUTJ = ROOT + '/Saved/ClaudeSurvey/bex3/import_bunny_ex3.json'
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BEX3 ' + s)
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
ALIB = unreal.AnimationLibrary
LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

def dirty():
    out = []
    for fn in ('get_dirty_content_packages', 'get_dirty_map_packages'):
        out += [p.get_name() for p in getattr(unreal.EditorLoadingAndSavingUtils, fn)()]
    return out

def listed(path):
    return [str(x).split('.')[0] for x in EAL.list_assets(path, recursive=False, include_folder=False)] if EAL.does_directory_exist(path) else []

def step_import():
    srcs = [D_SRC + '/' + n for n in TAKES.values()]
    if all(EAL.does_asset_exist(p) for p in srcs) and not any(n in REDO for n in TAKES.values()):
        L('import skipped (all 3 exist)')
        return
    if not os.path.exists(FBX):
        raise RuntimeError('missing ' + FBX)
    for p in srcs:
        if EAL.does_asset_exist(p):
            L('delete old', p.split('/')[-1], EAL.delete_asset(p))
    if EAL.does_directory_exist(D_TMP):
        L('delete old temp folder', EAL.delete_directory(D_TMP))
    skel = unreal.load_asset(SKEL_EX)
    if skel is None:
        raise RuntimeError('missing ' + SKEL_EX)
    flag = 'Interchange.FeatureFlags.Import.FBX'
    was = unreal.SystemLibrary.get_console_variable_bool_value(flag)
    if was:
        unreal.SystemLibrary.execute_console_command(None, flag + ' false')
    try:
        t = unreal.AssetImportTask()
        t.set_editor_property('filename', FBX)
        t.set_editor_property('destination_path', D_TMP)
        t.set_editor_property('automated', True)
        t.set_editor_property('replace_existing', True)
        t.set_editor_property('save', False)
        ui = unreal.FbxImportUI()
        ui.set_editor_property('automated_import_should_detect_type', False)
        ui.set_editor_property('import_mesh', False)
        ui.set_editor_property('import_as_skeletal', True)
        ui.set_editor_property('import_animations', True)
        ui.set_editor_property('import_materials', False)
        ui.set_editor_property('import_textures', False)
        ui.set_editor_property('create_physics_asset', False)
        ui.set_editor_property('skeleton', skel)
        ui.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property('original_import_type', unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        ad = ui.get_editor_property('anim_sequence_import_data')
        ad.set_editor_property('import_bone_tracks', True)
        ad.set_editor_property('import_uniform_scale', 1.0)
        ad.set_editor_property('convert_scene', True)
        ad.set_editor_property('animation_length', unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        ad.set_editor_property('use_default_sample_rate', False)
        ad.set_editor_property('custom_sample_rate', 24)
        ui.set_editor_property('anim_sequence_import_data', ad)
        t.set_editor_property('options', ui)
        AT.import_asset_tasks([t])
        L('imported', len(t.get_editor_property('imported_object_paths')))
    finally:
        if was:
            unreal.SystemLibrary.execute_console_command(None, flag + ' true')
    have = listed(D_TMP)
    L('temp folder', [p.split('/')[-1] for p in have])
    for take, name in TAKES.items():
        hit = [p for p in have if p.split('/')[-1].endswith(take)]
        if len(hit) != 1:
            raise RuntimeError('%s take not found once: %s' % (take, hit))
        a = unreal.load_asset(hit[0])
        if not isinstance(a, unreal.AnimSequence):
            raise RuntimeError('not an AnimSequence: %s' % hit[0])
        L('rename', hit[0].split('/')[-1], '->', name, EAL.rename_asset(hit[0], D_SRC + '/' + name))
    for p in listed(D_TMP):
        L('delete temp', p.split('/')[-1], EAL.delete_asset(p))
    L('delete temp folder', EAL.delete_directory(D_TMP))
    for name in TAKES.values():
        EAL.save_asset(D_SRC + '/' + name, only_if_is_dirty=False)
        a = unreal.load_asset(D_SRC + '/' + name)
        L(name, 'frames', ALIB.get_num_frames(a), 'len', round(ALIB.get_sequence_length(a), 4), 'skeleton', a.get_editor_property('skeleton').get_name())
    L('dirty after import', dirty())

def step_rig():
    todo = []
    for name in TAKES.values():
        out = D_OUT + '/' + name + '_V3'
        if EAL.does_asset_exist(out) and (name + '_V3') not in REDO and not any(n in REDO for n in TAKES.values()):
            L('rig skipped (%s_V3 exists)' % name)
            continue
        if EAL.does_asset_exist(out):
            L('delete old', name + '_V3', EAL.delete_asset(out))
        todo.append(EAL.find_asset_data(D_SRC + '/' + name))
    if not todo:
        return
    mesh = unreal.load_asset(MESH_EX)
    tgt = unreal.load_asset(MESH_V3)
    rtg = unreal.load_asset(D_RIG + '/RTG_BunnyExV3')
    if mesh is None or tgt is None or rtg is None:
        raise RuntimeError('missing mesh / target / RTG_BunnyExV3')
    res = unreal.IKRetargetBatchOperation.duplicate_and_retarget(todo, mesh, tgt, rtg, '', '', '', '_V3', D_OUT, False, False, True)
    L('retarget', [str(x.package_name) for x in res])
    for name in TAKES.values():
        p = D_OUT + '/' + name + '_V3'
        a = unreal.load_asset(p)
        if a is None:
            raise RuntimeError('retarget made no ' + p)
        names = [str(x) for x in ALIB.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT)]
        for c in names:
            if c.startswith('Fix_Knee'):
                ALIB.remove_curve(a, c, False)
        L('curves', name + '_V3', names, '->', [str(x) for x in ALIB.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT)])
        EAL.save_asset(p, only_if_is_dirty=False)
    L('dirty after rig', dirty())

def fnum(n):
    f = unreal.FrameNumber()
    f.set_editor_property('value', int(n))
    return f

def step_loop():
    full_p, loop_p = D_OUT + '/' + LOOP_SRC, D_OUT + '/' + LOOP
    if EAL.does_asset_exist(loop_p) and LOOP not in REDO:
        L('loop skipped (%s exists)' % LOOP)
        return
    if EAL.does_asset_exist(loop_p):
        L('delete old loop', EAL.delete_asset(loop_p))
    full = unreal.load_asset(full_p)
    n = ALIB.get_num_frames(full)
    if n < LOOP_END:
        raise RuntimeError('%s has %d frames, loop needs %d' % (LOOP_SRC, n, LOOP_END))
    L('duplicate', EAL.duplicate_asset(full_p, loop_p) is not None)
    a = unreal.load_asset(loop_p)
    c = a.get_editor_property('controller')
    # resize_in_frames only shortens the end (build_victory.py, 12/03) -> shorten to LOOP_END - LOOP_START, then copy the keys in
    c.resize_in_frames(fnum(LOOP_END - LOOP_START), fnum(0), fnum(n - (LOOP_END - LOOP_START)), True)
    tracks = [str(x) for x in ALIB.get_animation_track_names(full)]
    # get_raw_track_data gives 0 keys for a retargeted anim (12/03) -> read local bone poses frame by frame
    keys = {tr: ([], [], []) for tr in tracks}
    for f in range(LOOP_START, LOOP_END + 1):
        poses = ALIB.get_bone_poses_for_frame(full, tracks, f, False)
        for tr, x in zip(tracks, poses):
            keys[tr][0].append(x.translation)
            keys[tr][1].append(x.rotation)
            keys[tr][2].append(x.scale3d)
    c.open_bracket('loop keys', True)
    bad = []
    for tr in tracks:
        pos, rot, scl = keys[tr]
        if len(pos) != LOOP_END - LOOP_START + 1:
            bad.append([tr, len(pos)])
            continue
        c.set_bone_track_keys(tr, pos, rot, scl, True)
    c.close_bracket(True)
    L('loop keys from frames %d..%d' % (LOOP_START, LOOP_END), 'tracks', len(tracks), 'bad', bad,
      'frames now', ALIB.get_num_frames(a), 'len', round(ALIB.get_sequence_length(a), 4))
    EAL.save_asset(loop_p, only_if_is_dirty=False)

def wpos(pose, b):
    try:
        v = unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD).translation
        return (v.x, v.y, v.z)
    except Exception:
        return None

def pose_at(a, t):
    return unreal.AnimPoseExtensions.get_anim_pose_at_time(a, t, unreal.AnimPoseEvaluationOptions())

BONES = ['Hips', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase', 'LeftHand', 'RightHand', 'Head']
def numbers(name):
    src = unreal.load_asset(D_SRC + '/' + name)
    dst = unreal.load_asset(D_OUT + '/' + name + '_V3')
    if src is None or dst is None:
        return {'missing': [src is None, dst is None]}
    ln_s, ln_d = ALIB.get_sequence_length(src), ALIB.get_sequence_length(dst)
    diff = {}
    low = {'src': 1e9, 'v3': 1e9}
    for k in range(25):
        t = ln_s * k / 24
        ps, pd = pose_at(src, t), pose_at(dst, min(t, ln_d))
        for b in BONES:
            a, c = wpos(ps, b), wpos(pd, b)
            if a is None or c is None:
                diff[b] = 'missing'
                continue
            dd = sum((x - y) ** 2 for x, y in zip(a, c)) ** 0.5
            if not isinstance(diff.get(b), str):
                diff[b] = max(diff.get(b, 0.0), dd)
            if b in ('LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase'):
                low['src'] = min(low['src'], a[2]); low['v3'] = min(low['v3'], c[2])
    h_s, h_d = wpos(pose_at(src, 0.0), 'Hips'), wpos(pose_at(dst, 0.0), 'Hips')
    up = {'src_hips0': [round(x, 2) for x in h_s], 'v3_hips0': [round(x, 2) for x in h_d]}
    up['standing'] = h_s[2] > 25 and h_d[2] > 25
    if not up['standing']:
        R['err'].append(name + ' not standing ' + str(up))
    return {'frames_v3': ALIB.get_num_frames(dst), 'len_src': round(ln_s, 3), 'len_v3': round(ln_d, 3),
            'max_diff_cm': {b: (round(v, 2) if not isinstance(v, str) else v) for b, v in diff.items()},
            'lowest_foot_z': {k: round(v, 2) for k, v in low.items()}, 'up': up,
            'curves_v3': [str(x) for x in ALIB.get_animation_curve_names(dst, unreal.RawCurveTrackTypes.RCT_FLOAT)]}

def loop_numbers():
    full, loop = unreal.load_asset(D_OUT + '/' + LOOP_SRC), unreal.load_asset(D_OUT + '/' + LOOP)
    if full is None or loop is None:
        return {'missing': [full is None, loop is None]}
    off = LOOP_START / 24.0
    worst = 0.0
    for k in range(LOOP_END - LOOP_START + 1):
        pl, pf = pose_at(loop, k / 24.0), pose_at(full, off + k / 24.0)
        for b in BONES:
            a, c = wpos(pl, b), wpos(pf, b)
            if a and c:
                worst = max(worst, sum((x - y) ** 2 for x, y in zip(a, c)) ** 0.5)
    ln = ALIB.get_sequence_length(loop)
    p0, p1 = pose_at(loop, 0.0), pose_at(loop, ln)
    seam = max(sum((x - y) ** 2 for x, y in zip(wpos(p0, b), wpos(p1, b))) ** 0.5 for b in BONES)
    return {'frames': ALIB.get_num_frames(loop), 'len': round(ln, 4), 'loop_vs_full_cm': round(worst, 3), 'seam_cm': round(seam, 3)}

def show_ex(obj, tag):
    try:
        L(tag, 'ExAnims', [a.get_name() if a else None for a in obj.get_editor_property('ExAnims')],
          'ExNames', [str(t) for t in obj.get_editor_property('ExNames')])
    except Exception as e:
        L(tag, 'read err', str(e)[:120])

def step_check():
    R['numbers'] = {}
    for name in TAKES.values():
        try:
            r = numbers(name)
            R['numbers'][name] = r
            L('numbers', name, json.dumps(r, ensure_ascii=False))
        except Exception as e:
            L('numbers err', name, str(e)[:160])
    try:
        R['loop'] = loop_numbers()
        L('loop', json.dumps(R['loop']))
    except Exception as e:
        L('loop err', str(e)[:160])
    show_ex(unreal.get_default_object(unreal.load_object(None, MGR_CLS)), 'BP now')
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_name() == 'L_Home':
        ms = [a for a in EAS.get_all_level_actors() if a.get_class().get_name() == 'BP_HomeManager_C']
        for m in ms:
            show_ex(m, 'L_Home now')
    L('dirty now', dirty())

def step_apply():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_name() != 'L_Home':
        dm = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
        if dm:
            raise RuntimeError('open map %s has unsaved changes %s - switch to L_Home by hand (Don\'t Save)' % (world.get_name(), dm))
        L('load L_Home from', world.get_name(), LS.load_level(HOME_MAP))
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        if world.get_name() != 'L_Home':
            raise RuntimeError('L_Home did not open (now %s)' % world.get_name())
    dm = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    if dm:
        raise RuntimeError('L_Home already has unsaved changes %s - not saving over them' % dm)
    anims = {i: unreal.load_asset(D_OUT + '/' + n) for i, n in APPLY.items()}
    miss = [APPLY[i] for i, a in anims.items() if a is None]
    if miss:
        raise RuntimeError('missing ' + str(miss))
    from editor_toolset.toolsets.blueprint import BlueprintTools as BT
    bp = unreal.load_asset(MGR_PATH)
    cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
    show_ex(cdo, 'BP before')
    lst = list(cdo.get_editor_property('ExAnims'))
    if len(lst) < 7:
        raise RuntimeError('BP ExAnims has %d entries, needs 7' % len(lst))
    for i, a in anims.items():
        lst[i] = a
    cdo.set_editor_property('ExAnims', lst)
    BT.compile_blueprint(bp)
    EAL.save_asset(MGR_PATH, only_if_is_dirty=False)
    show_ex(unreal.get_default_object(unreal.load_object(None, MGR_CLS)), 'BP after')
    ms = [a for a in EAS.get_all_level_actors() if a.get_class().get_name() == 'BP_HomeManager_C']
    if len(ms) != 1:
        raise RuntimeError('BP_HomeManager in L_Home: %d' % len(ms))
    m = ms[0]
    show_ex(m, 'L_Home before')
    ia = list(m.get_editor_property('ExAnims'))
    if len(ia) < 7:
        raise RuntimeError('L_Home ExAnims has %d entries, needs 7' % len(ia))
    for i, a in anims.items():
        ia[i] = a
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
    if 'rig' in STEPS:
        step_rig()
    if 'loop' in STEPS:
        step_loop()
    if 'apply' in STEPS:
        step_apply()
    if 'check' in STEPS:
        step_check()
    L('DONE', 'errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
