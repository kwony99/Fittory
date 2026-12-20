# boss44_throw_path.py (was b44_throw_path.py) - read-only: right/left hand + hips path of Boss_Throw_V3 every 0.05 s, in mesh space (2026-11-22, HANDOFF.md 14-21)
#   Used to pick the release moment (1.65 s = hand highest and most forward). Out Saved/ClaudeSurvey/b44/throw_path.json
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss44_throw_path.py',encoding='utf-8').read())
import unreal, json, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
R = {}
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
try:
    AL = unreal.AnimationLibrary
    chainR = ['Hips', 'Spine', 'Spine1', 'Spine2', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand']
    seq = unreal.load_asset('/Game/_SourceArt/bunny_v3/Anims/Boss_Throw_V3')
    ln = seq.get_play_length(); rows = []
    for i in range(int(ln / 0.05) + 1):
        t = min(i * 0.05, ln - 0.001)
        xf = None
        for b in chainR:
            loc = AL.get_bone_pose_for_time(seq, b, t, False)
            xf = loc if xf is None else unreal.MathLibrary.compose_transforms(loc, xf)
        rows.append([round(t, 2), v3(xf.translation), v3(AL.get_bone_pose_for_time(seq, 'Hips', t, False).translation)])
    R['rows'] = rows; R['len'] = ln
    unreal.log('CLAUDE_B44TP DONE')
except Exception:
    R['err'] = traceback.format_exc(); unreal.log('CLAUDE_B44TP ERR ' + traceback.format_exc().replace('\n', ' / '))
json.dump(R, open(ROOT + 'Saved/ClaudeSurvey/b44/throw_path.json', 'w'), indent=0)
