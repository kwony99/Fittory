# build_shadow_idle.py - Shadow's idle animation from the bunny's Idle_V3 (2026-12-08, HANDOFF 41)
#   Shadow (import_shadow.py) has its own skeleton with the bunny's bone names and, at import scale 0.378, the bunny's proportions.
#   IK rig IK_Shadow (auto chains like IK_BunnyMix) + retargeter RTG_BunnyV3Shadow (IK_BunnyV3 -> IK_Shadow, root motion off)
#   -> duplicate_and_retarget Idle_V3 -> /Game/_Jelly/Characters/Shadow/Anims/Idle_Shadow
#   check: the bunny's and Shadow's Hips / Head / feet over the clip (same body proportions = within 8 cm; hands only shown - shorter arms)
# Steps: 'rig' 'rtg' 'anim' 'check' (P = {'steps': [...], 'redo': False}). Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_shadow_idle.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| SHI', result Saved/ClaudeSurvey/shadow/shadow_idle.json
import unreal, json, os, traceback

ROOT = 'C:/UnrealProjects/Capstone1_Project/'
DIR = '/Game/_Jelly/Characters/Shadow'
D_ANIM = DIR + '/Anims'
D_RIG = '/Game/_Jelly/Anims'
SHADOW = DIR + '/SK_Shadow'
SRC_MESH = '/Game/_SourceArt/bunny_v3/SK_Bunny_V3'
SRC_RIG = D_RIG + '/IK_BunnyV3'
RIG = D_RIG + '/IK_Shadow'
RTG = D_RIG + '/RTG_BunnyV3Shadow'
SRC_ANIM = '/Game/_SourceArt/bunny_v3/Anims/Idle_V3'
OUT_ANIM = D_ANIM + '/Idle_Shadow'
OUTD = ROOT + 'Saved/ClaudeSurvey/shadow/'
P = globals().get('P') or {'steps': ['check']}
REDO = P.get('redo', False)
RES = {'steps': list(P['steps']), 'errors': [], 'log': []}
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
SRC, TGT = unreal.RetargetSourceOrTarget.SOURCE, unreal.RetargetSourceOrTarget.TARGET


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| SHI ' + s)


def chains(rig):
    out = []
    for ch in unreal.IKRigController.get_controller(rig).get_retarget_chains():
        try:
            out.append('%s[%s>%s]' % (ch.chain_name, ch.start_bone.bone_name, ch.end_bone.bone_name))
        except Exception:
            try:
                out.append('%s[%s>%s]' % (ch.get_editor_property('chain_name'), ch.get_editor_property('start_bone').get_editor_property('bone_name'),
                                          ch.get_editor_property('end_bone').get_editor_property('bone_name')))
            except Exception:
                out.append(str(ch.chain_name) if hasattr(ch, 'chain_name') else str(ch))
    return out


def step_rig():
    if EAL.does_asset_exist(RIG) and not REDO:
        L('rig kept'); return
    if EAL.does_asset_exist(RIG):
        EAL.delete_asset(RIG)
    rig = AT.create_asset('IK_Shadow', D_RIG, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(unreal.load_asset(SHADOW))
    ok = c.apply_auto_generated_retarget_definition()
    fb = c.apply_auto_fbik()
    EAL.save_asset(RIG, only_if_is_dirty=False)
    L('rig made auto', ok, 'fbik', fb, 'root', c.get_retarget_root(), 'chains', chains(rig))


def step_rtg():
    if EAL.does_asset_exist(RTG) and not REDO:
        L('rtg kept'); return
    if EAL.does_asset_exist(RTG):
        EAL.delete_asset(RTG)
    rtg = AT.create_asset('RTG_BunnyV3Shadow', D_RIG, unreal.IKRetargeter, unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    src_rig, tgt_rig = unreal.load_asset(SRC_RIG), unreal.load_asset(RIG)
    rc.set_ik_rig(SRC, src_rig); rc.set_ik_rig(TGT, tgt_rig)
    rc.set_preview_mesh(SRC, unreal.load_asset(SRC_MESH)); rc.set_preview_mesh(TGT, unreal.load_asset(SHADOW))
    if rc.get_num_retarget_ops() == 0:
        rc.add_default_ops()
    rc.assign_ik_rig_to_all_ops(SRC, src_rig)
    rc.assign_ik_rig_to_all_ops(TGT, tgt_rig)
    rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    rc.auto_align_all_bones(TGT, unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN)
    for i in range(rc.get_num_retarget_ops()):
        if str(rc.get_op_name(i)) == 'Root Motion':
            rc.set_retarget_op_enabled(i, False)
    EAL.save_asset(RTG, only_if_is_dirty=False)
    mapping = []
    for ch in unreal.IKRigController.get_controller(tgt_rig).get_retarget_chains():
        mapping.append('%s<-%s' % (ch.chain_name, rc.get_source_chain(ch.chain_name)))
    L('rtg made ops', [(str(rc.get_op_name(i)), rc.get_retarget_op_enabled(i)) for i in range(rc.get_num_retarget_ops())], 'map', ' '.join(mapping))


def step_anim():
    if EAL.does_asset_exist(OUT_ANIM):
        if not REDO:
            L('anim kept'); return
        EAL.delete_asset(OUT_ANIM)
    res = unreal.IKRetargetBatchOperation.duplicate_and_retarget([EAL.find_asset_data(SRC_ANIM)], unreal.load_asset(SRC_MESH),
                                                                 unreal.load_asset(SHADOW), unreal.load_asset(RTG), '_V3', '', '', '_Shadow',
                                                                 D_ANIM, False, False, True)
    got = [str(a.package_name) for a in res]
    L('anim retargeted', got)
    for p in got:
        EAL.save_asset(p, only_if_is_dirty=False)
    if got and got[0] != OUT_ANIM and not EAL.does_asset_exist(OUT_ANIM):
        L('anim rename', got[0], '->', OUT_ANIM, EAL.rename_asset(got[0], OUT_ANIM))


def check():
    out = {'rig': EAL.does_asset_exist(RIG), 'rtg': EAL.does_asset_exist(RTG), 'anim': EAL.does_asset_exist(OUT_ANIM)}
    if out['rig']:
        out['chains'] = chains(unreal.load_asset(RIG))
    if out['anim']:
        W = unreal.AnimPoseSpaces.WORLD
        a, s = unreal.load_asset(OUT_ANIM), unreal.load_asset(SRC_ANIM)
        out['skeleton'] = a.get_editor_property('skeleton').get_name()
        ln = unreal.AnimationLibrary.get_sequence_length(a)
        out['len'] = [round(ln, 3), round(unreal.AnimationLibrary.get_sequence_length(s), 3)]
        rows, worst = [], 0.0
        for i in range(6):
            tt = ln * i / 5.0
            pa = unreal.AnimPoseExtensions.get_anim_pose_at_time(a, tt, unreal.AnimPoseEvaluationOptions())
            ps = unreal.AnimPoseExtensions.get_anim_pose_at_time(s, tt, unreal.AnimPoseEvaluationOptions())
            row = [round(tt, 2)]
            for b in ('Hips', 'Head', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot'):
                va = unreal.AnimPoseExtensions.get_bone_pose(pa, b, W).translation
                vs = unreal.AnimPoseExtensions.get_bone_pose(ps, b, W).translation
                d = ((va.x - vs.x) ** 2 + (va.y - vs.y) ** 2 + (va.z - vs.z) ** 2) ** 0.5
                if 'Hand' not in b:          # Shadow's arms are shorter than the bunny's: hands are shown, not judged
                    worst = max(worst, d)
                row.append([b, round(va.z, 1), round(vs.z, 1), round(d, 1)])
            rows.append(row)
        out['rows'] = rows
        out['worst_cm'] = round(worst, 1)
    out['state'] = {'rig': 'new' if out['rig'] else 'old', 'rtg': 'new' if out['rtg'] else 'old',
                    'anim': 'new' if out['anim'] and out.get('worst_cm', 99) < 8 else 'old'}
    L('check', json.dumps(out, ensure_ascii=False))
    RES['check'] = out


STEP_FN = {'rig': step_rig, 'rtg': step_rtg, 'anim': step_anim, 'check': check}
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
json.dump(RES, open(OUTD + 'shadow_idle.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
L('done', P['steps'], 'errors', len(RES['errors']))
