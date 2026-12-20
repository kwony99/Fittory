# build_victory.py - the modeler's victory anim (Bunny_Victory in Bunny_Exercises v2, 12/03) -> V3 bunny + face curve (HANDOFF 26)
# Same road as import_bunny_ex.py (HANDOFF 21): the modeler's rig -> SK_BunnyEx skeleton -> RTG_BunnyExV3 -> V3 skeleton.
# The v2 file's bind pose is the same as the 11/28 file (checked in the container), so only the anim is imported, onto SK_BunnyEx_Skeleton.
# Before: python3 bunny_ex_prep.py Bunny_Exercises_Unreal.fbx Saved/BunnyEx/Bunny_Exercises_v2_x37.fbx
# Steps (STEPS on the py line, default all):
#   'import' anim only (11 takes) -> /Game/_SourceArt/BunnyEx/TmpVictory -> Bunny_Victory kept as /Game/_SourceArt/BunnyEx/Ex_Victory,
#            the other 10 takes + the temp folder deleted
#   'rig'    Ex_Victory -> RTG_BunnyExV3 -> /Game/_SourceArt/bunny_v3/Anims/Ex_Victory_V3 (knee morph curves taken out)
#   'loop'   copy of Ex_Victory_V3 with frames 0..28 cut off -> Ex_VictoryLoop_V3 (frames 28..124 = the happy loop, 4 s)
#   'curve'  float curve FaceBlend: Ex_Victory_V3 0 @ 0 s, 1 @ 0.5 s (frame 12) / Ex_VictoryLoop_V3 1 all the way, Constant keys;
#            SK_Bunny_V3_Skeleton curve meta data FaceBlend with the Material flag (the curve drives the material scalar FaceBlend)
#   'check'  read-only numbers: frames, length, standing, lowest foot, loop vs full poses, loop seam, curve values, meta data
# Run in the editor, not in Play:
#   py STEPS=['import']; REDO=[]; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_victory.py',encoding='utf-8').read())
#   REDO: names to make again even if they exist ('Ex_Victory', 'Ex_Victory_V3', 'Ex_VictoryLoop_V3')
# Result: Saved/ClaudeSurvey/vic/build_victory.json, log 'CLAUDE| BVIC'
import unreal, os, json, traceback
try:
    STEPS
except NameError:
    STEPS = ['import', 'rig', 'loop', 'curve', 'check']
try:
    REDO
except NameError:
    REDO = []
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/').rstrip('/')
FBX = ROOT + '/Saved/BunnyEx/Bunny_Exercises_v2_x37.fbx'
D_SRC = '/Game/_SourceArt/BunnyEx'
D_TMP = D_SRC + '/TmpVictory'
D_RIG = '/Game/_Jelly/Anims'
D_OUT = '/Game/_SourceArt/bunny_v3/Anims'
SRC = D_SRC + '/Ex_Victory'
FULL = D_OUT + '/Ex_Victory_V3'
LOOP = D_OUT + '/Ex_VictoryLoop_V3'
MESH_EX = D_SRC + '/SK_BunnyEx'
SKEL_EX = D_SRC + '/SK_BunnyEx_Skeleton'
MESH_V3 = '/Game/_SourceArt/bunny_v3/SK_Bunny_V3'
SKEL_V3 = '/Game/_SourceArt/bunny_v3/SK_Bunny_V3_Skeleton'
TAKE = 'Bunny_Victory'
LOOP_START = 28           # frame 28 = frame 124 (same pose in the file) -> 28..124 loops without a seam
CURVE = 'FaceBlend'
FACE_ON = 0.5             # frame 12 at 24 fps (the modeler's guide)
OUTJ = ROOT + '/Saved/ClaudeSurvey/vic/build_victory.json'
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BVIC ' + s)
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
ALIB = unreal.AnimationLibrary

def dirty():
    out = []
    for fn in ('get_dirty_content_packages', 'get_dirty_map_packages'):
        out += [p.get_name() for p in getattr(unreal.EditorLoadingAndSavingUtils, fn)()]
    return out

def listed(path):
    return [str(x).split('.')[0] for x in EAL.list_assets(path, recursive=False, include_folder=False)] if EAL.does_directory_exist(path) else []

def step_import():
    if EAL.does_asset_exist(SRC) and 'Ex_Victory' not in REDO:
        L('import skipped (Ex_Victory exists)')
        return
    if not os.path.exists(FBX):
        raise RuntimeError('missing ' + FBX)
    if EAL.does_asset_exist(SRC):
        L('delete old Ex_Victory', EAL.delete_asset(SRC))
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
        L('imported', [str(p) for p in t.get_editor_property('imported_object_paths')])
    finally:
        if was:
            unreal.SystemLibrary.execute_console_command(None, flag + ' true')
    have = listed(D_TMP)
    L('temp folder', [p.split('/')[-1] for p in have])
    vic = [p for p in have if p.endswith(TAKE)]
    if len(vic) != 1:
        raise RuntimeError('Bunny_Victory take not found once: %s' % vic)
    a = unreal.load_asset(vic[0])
    if not isinstance(a, unreal.AnimSequence):
        raise RuntimeError('not an AnimSequence: %s' % vic[0])
    L('rename', vic[0].split('/')[-1], '->', SRC, EAL.rename_asset(vic[0], SRC))
    for p in listed(D_TMP):
        L('delete temp', p.split('/')[-1], EAL.delete_asset(p))
    L('delete temp folder', EAL.delete_directory(D_TMP))
    EAL.save_asset(SRC, only_if_is_dirty=False)
    a = unreal.load_asset(SRC)
    L('Ex_Victory', 'frames', ALIB.get_num_frames(a), 'len', round(ALIB.get_sequence_length(a), 4), 'skeleton', a.get_editor_property('skeleton').get_path_name())
    L('dirty after import', dirty())

def step_rig():
    if EAL.does_asset_exist(FULL) and 'Ex_Victory_V3' not in REDO:
        L('rig skipped (Ex_Victory_V3 exists)')
        return
    if EAL.does_asset_exist(FULL):
        L('delete old Ex_Victory_V3', EAL.delete_asset(FULL))
    mesh = unreal.load_asset(MESH_EX)
    tgt = unreal.load_asset(MESH_V3)
    rtg = unreal.load_asset(D_RIG + '/RTG_BunnyExV3')
    if mesh is None or tgt is None or rtg is None:
        raise RuntimeError('missing mesh / target / RTG_BunnyExV3')
    res = unreal.IKRetargetBatchOperation.duplicate_and_retarget([EAL.find_asset_data(SRC)], mesh, tgt, rtg, '', '', '', '_V3', D_OUT, False, False, True)
    L('retarget', [str(x.package_name) for x in res])
    a = unreal.load_asset(FULL)
    names = [str(x) for x in ALIB.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT)]
    for c in names:
        if c.startswith('Fix_Knee'):
            ALIB.remove_curve(a, c, False)
    L('curves', names, '->', [str(x) for x in ALIB.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT)])
    EAL.save_asset(FULL, only_if_is_dirty=False)
    L('dirty after rig', dirty())

def fnum(n):
    f = unreal.FrameNumber()
    f.set_editor_property('value', int(n))
    return f

def step_loop():
    if EAL.does_asset_exist(LOOP) and 'Ex_VictoryLoop_V3' not in REDO:
        L('loop skipped (Ex_VictoryLoop_V3 exists)')
        return
    if EAL.does_asset_exist(LOOP):
        L('delete old loop', EAL.delete_asset(LOOP))
    full = unreal.load_asset(FULL)
    n = ALIB.get_num_frames(full)
    L('duplicate', EAL.duplicate_asset(FULL, LOOP) is not None)
    a = unreal.load_asset(LOOP)
    c = a.get_editor_property('controller')
    # resize_in_frames only shortens the end (keeps frames 0..96, checked 12/03) -> shorten, then copy the bone keys of frames 28..124 in
    c.resize_in_frames(fnum(n - LOOP_START), fnum(0), fnum(LOOP_START), True)
    tracks = [str(x) for x in ALIB.get_animation_track_names(full)]
    # get_raw_track_data gives 0 keys for the retargeted anim (12/03) -> read local bone poses frame by frame
    keys = {tr: ([], [], []) for tr in tracks}
    for f in range(LOOP_START, n + 1):
        poses = ALIB.get_bone_poses_for_frame(full, tracks, f, False)
        for tr, x in zip(tracks, poses):
            keys[tr][0].append(x.translation)
            keys[tr][1].append(x.rotation)
            keys[tr][2].append(x.scale3d)
    c.open_bracket('loop keys', True)
    bad = []
    for tr in tracks:
        pos, rot, scl = keys[tr]
        if len(pos) != n + 1 - LOOP_START:
            bad.append([tr, len(pos)])
            continue
        c.set_bone_track_keys(tr, pos, rot, scl, True)
    c.close_bracket(True)
    L('loop keys from frames %d..%d' % (LOOP_START, n), 'tracks', len(tracks), 'bad', bad, 'frames now', ALIB.get_num_frames(a), 'len', round(ALIB.get_sequence_length(a), 4))
    EAL.save_asset(LOOP, only_if_is_dirty=False)

def key(t, v):
    k = unreal.RichCurveKey()
    k.set_editor_property('time', float(t))
    k.set_editor_property('value', float(v))
    k.set_editor_property('interp_mode', unreal.RichCurveInterpMode.RCIM_CONSTANT)
    return k

def set_face(path, keys):
    a = unreal.load_asset(path)
    if ALIB.does_curve_exist(a, CURVE, unreal.RawCurveTrackTypes.RCT_FLOAT):
        ALIB.remove_curve(a, CURVE, False)
    ALIB.add_curve(a, CURVE, unreal.RawCurveTrackTypes.RCT_FLOAT, False)
    cid = unreal.AnimationCurveIdentifierExtensions.find_curve_identifier(a.get_editor_property('skeleton'), CURVE, unreal.RawCurveTrackTypes.RCT_FLOAT)
    ok = a.get_editor_property('controller').set_curve_keys(cid, [key(t, v) for t, v in keys], True)
    L('curve', path.split('/')[-1], keys, 'set', ok)
    EAL.save_asset(path, only_if_is_dirty=False)

def step_curve():
    full = unreal.load_asset(FULL)
    loop = unreal.load_asset(LOOP)
    set_face(FULL, [(0.0, 0.0), (FACE_ON, 1.0), (ALIB.get_sequence_length(full), 1.0)])
    set_face(LOOP, [(0.0, 1.0), (ALIB.get_sequence_length(loop), 1.0)])
    sk = unreal.load_asset(SKEL_V3)
    if CURVE not in [str(x) for x in sk.get_curve_meta_data_names()]:
        L('add meta', sk.add_curve_meta_data(CURVE))
    sk.set_curve_meta_data_material(CURVE, True)
    L('meta material', sk.get_curve_meta_data_material(CURVE), 'morph', sk.get_curve_meta_data_morph_target(CURVE))
    EAL.save_asset(SKEL_V3, only_if_is_dirty=False)
    L('dirty after curve', dirty())

OPTS = unreal.AnimPoseEvaluationOptions()
try:
    OPTS.set_editor_property('evaluate_curves', True)
except Exception:
    pass
BONES = ['Hips', 'Spine2', 'Head', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase', 'LeftForeArm', 'RightForeArm']
def pose(a, t):
    return unreal.AnimPoseExtensions.get_anim_pose_at_time(a, t, OPTS)
def wpos(p, b):
    v = unreal.AnimPoseExtensions.get_bone_pose(p, b, unreal.AnimPoseSpaces.WORLD).translation
    return (v.x, v.y, v.z)
def pdiff(p, q):
    worst = (0.0, None)
    for b in BONES:
        a1 = wpos(p, b); a2 = wpos(q, b)
        d = sum((x - y) ** 2 for x, y in zip(a1, a2)) ** 0.5
        if d > worst[0]:
            worst = (round(d, 3), b)
    return worst
def curve_at(a, t):
    p = pose(a, t)
    for fn in ('get_curve_weight',):
        try:
            return round(getattr(unreal.AnimPoseExtensions, fn)(p, CURVE), 3)
        except Exception as e:
            err = str(e)[:60]
    return 'ERR ' + err

def step_check():
    full = unreal.load_asset(FULL)
    loop = unreal.load_asset(LOOP)
    src = unreal.load_asset(SRC)
    C = {}
    for n, a in [('src', src), ('full', full), ('loop', loop)]:
        C[n] = {'frames': ALIB.get_num_frames(a), 'len': round(ALIB.get_sequence_length(a), 4),
                'curves': [str(x) for x in ALIB.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT)]}
    lf = ALIB.get_sequence_length(full)
    ll = ALIB.get_sequence_length(loop)
    off = LOOP_START / 24.0
    worst = (0.0, None, None)
    k = 0
    while k <= 32:
        t = ll * k / 32.0
        d = pdiff(pose(loop, t), pose(full, min(t + off, lf)))
        if d[0] > worst[0]:
            worst = (d[0], d[1], round(t, 3))
        k += 1
    C['loop_vs_full_max_cm'] = worst
    C['loop_seam_cm'] = pdiff(pose(loop, 0.0), pose(loop, ll))
    C['full_end_vs_loop_start_cm'] = pdiff(pose(full, lf), pose(loop, 0.0))
    C['full_vs_src_max_cm'] = max(pdiff(pose(full, lf * k / 24.0), pose(src, lf * k / 24.0))[0] for k in range(25))
    C['hips0'] = [round(x, 2) for x in wpos(pose(full, 0.0), 'Hips')]
    C['standing'] = C['hips0'][2] > 25
    low = 1e9; high = -1e9
    for k in range(0, 125):
        p = pose(full, min(k / 24.0, lf))
        for b in ('LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase'):
            low = min(low, wpos(p, b)[2])
        high = max(high, wpos(p, 'Hips')[2])
    C['lowest_foot_z'] = round(low, 2)
    C['highest_hips_z'] = round(high, 2)
    C['face_full'] = {t: curve_at(full, t) for t in (0.0, 0.2, 0.45, 0.49, 0.5, 0.55, 1.0, 3.0, round(lf - 0.01, 3))}
    C['face_loop'] = {t: curve_at(loop, t) for t in (0.0, 1.0, 2.0, 3.0, round(ll - 0.01, 3))}
    sk = unreal.load_asset(SKEL_V3)
    C['meta'] = {'names_has': CURVE in [str(x) for x in sk.get_curve_meta_data_names()], 'material': sk.get_curve_meta_data_material(CURVE)}
    R['check'] = C
    L('check', json.dumps(C, ensure_ascii=False))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    L('steps', STEPS, 'redo', REDO)
    for s, fn in [('import', step_import), ('rig', step_rig), ('loop', step_loop), ('curve', step_curve), ('check', step_check)]:
        if s in STEPS:
            fn()
    L('DONE', 'errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
