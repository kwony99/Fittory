# shadow_pose_probe.py - read only: world / local positions of a few bones in anims + the skeleton reference pose (12/11, HANDOFF 60)
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/shadow_pose_probe.py',encoding='utf-8').read(), {'P': {'anims': ['/Game/...'], 't': [0.0]}})
import unreal, json
P = globals().get('P') or {}
BONES = P.get('bones', ['Hips', 'Spine', 'Head', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase'])
W, LOC = unreal.AnimPoseSpaces.WORLD, unreal.AnimPoseSpaces.LOCAL
def r(v): return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
out = {}
sk = unreal.load_asset(P.get('skeleton', '/Game/_Jelly/Characters/Shadow/SK_Shadow_Skeleton'))
rp = unreal.AnimPoseExtensions.get_reference_pose(sk)
out['ref'] = {b: {'w': r(unreal.AnimPoseExtensions.get_bone_pose(rp, b, W).translation), 'l': r(unreal.AnimPoseExtensions.get_bone_pose(rp, b, LOC).translation)} for b in BONES}
out['ref_names'] = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(rp)][:4]
opts = unreal.AnimPoseEvaluationOptions()
for ap in P.get('anims', []):
    a = unreal.load_asset(ap)
    for t in P.get('t', [0.0]):
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(a, t, opts)
        out['%s@%s' % (ap.split('/')[-1], t)] = {b: {'w': r(unreal.AnimPoseExtensions.get_bone_pose(pose, b, W).translation), 'l': r(unreal.AnimPoseExtensions.get_bone_pose(pose, b, LOC).translation)} for b in BONES}
    try:
        out[ap.split('/')[-1] + '_flags'] = {k: str(a.get_editor_property(k)) for k in ('enable_root_motion', 'force_root_lock', 'root_motion_root_lock', 'interpolation')}
    except Exception as e:
        out[ap.split('/')[-1] + '_flags'] = str(e)[:100]
for k, v in out.items():
    unreal.log('CLAUDE| SPP %s %s' % (k, json.dumps(v)))
