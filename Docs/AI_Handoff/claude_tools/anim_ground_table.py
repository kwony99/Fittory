# anim_ground_table.py - for every bunny anim: how high its lowest foot stays above the floor (12/03, HANDOFF 27). Read-only, editor.
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/anim_ground_table.py',encoding='utf-8').read())
# Per anim (bunny_v3/Anims): every frame the lowest foot bone (component space) -> gap = that + MESH_Z (14) - SOLE (1.3) - FLOOR (8.2)
#   MESH_Z = BP_Bunny mesh offset, SOLE = sole below the toe bone (V4 reference pose), FLOOR = belt top above the bunny's BaseZ
#   (main stage 352.7 - 344.5, Play probe 12/03). 'p05' = the 5 % lowest frames (= where the foot touches), 'feet_lowest' = a foot is the
#   lowest bone in every frame (False = lying / falling: the body is lower than the feet)
# Result: Saved/ClaudeSurvey/floor/anim_ground.json, log 'CLAUDE| AG'
import unreal, json, os
ROOT = 'C:/UnrealProjects/Capstone1_Project/'
MESH_Z, SOLE, FLOOR = 14.0, 1.3, 8.2
FEET = ['LeftToeBase', 'RightToeBase', 'LeftFoot', 'RightFoot', 'LeftToe_End', 'RightToe_End']
BODY = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LeftHand', 'RightHand', 'LeftForeArm', 'RightForeArm', 'LeftLeg', 'RightLeg']
O = unreal.AnimPoseEvaluationOptions()
ar = unreal.AssetRegistryHelpers.get_asset_registry()
out = {}
for ad in ar.get_assets_by_path('/Game/_SourceArt/bunny_v3/Anims', False):
    if str(ad.asset_class_path.asset_name) != 'AnimSequence':
        continue
    a = unreal.load_asset(str(ad.package_name))
    sk = a.get_editor_property('skeleton')
    if sk is None or 'SK_Bunny_V3_Skeleton' not in sk.get_path_name():
        continue
    n = unreal.AnimationLibrary.get_num_frames(a)
    ln = unreal.AnimationLibrary.get_sequence_length(a)
    lows = []; feet_low = True; body_min = 1e9
    step = max(1, n // 60)
    for f in range(0, n + 1, step):
        p = unreal.AnimPoseExtensions.get_anim_pose_at_time(a, min(f / max(n, 1) * ln, ln), O)
        fz = min(unreal.AnimPoseExtensions.get_bone_pose(p, b, unreal.AnimPoseSpaces.WORLD).translation.z for b in FEET)
        bz = min(unreal.AnimPoseExtensions.get_bone_pose(p, b, unreal.AnimPoseSpaces.WORLD).translation.z for b in BODY)
        lows.append(fz); body_min = min(body_min, bz)
        if bz < fz + 2:
            feet_low = False
    s = sorted(lows)
    g = lambda q: round(s[int(q * (len(s) - 1))] + MESH_Z - SOLE - FLOOR, 2)
    out[a.get_name()] = {'frames': n, 'len': round(ln, 2), 'min': g(0), 'p05': g(0.05), 'p50': g(0.5), 'feet_lowest': feet_low,
                         'body_min_gap': round(body_min + MESH_Z - FLOOR, 2)}
os.makedirs(ROOT + 'Saved/ClaudeSurvey/floor', exist_ok=True)
with open(ROOT + 'Saved/ClaudeSurvey/floor/anim_ground.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=0)
unreal.log('CLAUDE| AG done %d anims' % len(out))
