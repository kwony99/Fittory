# boss45_punch_path.py - read-only: both hands + chest path of Boss_Punch_V3 every 0.025 s, in mesh space (2026-11-22, HANDOFF.md 14-23)
#   Used to pick the hit moment of the bunny punch (hand farthest from the chest). Out Saved/ClaudeSurvey/b45/punch_path.json, log CLAUDE_B45PP
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss45_punch_path.py',encoding='utf-8').read())
#   (ANIM = '/Game/...' before exec() reads another animation)
import unreal, json, math, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/b45/'
os.makedirs(OUTD, exist_ok=True)
try:
    ANIM
except NameError:
    ANIM = '/Game/_SourceArt/bunny_v3/Anims/Boss_Punch_V3'
R = {'anim': ANIM}
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
try:
    AL = unreal.AnimationLibrary
    seq = unreal.load_asset(ANIM)
    base = ['Hips', 'Spine', 'Spine1', 'Spine2']
    chains = {'chest': base, 'R': base + ['RightShoulder', 'RightArm', 'RightForeArm', 'RightHand'],
              'L': base + ['LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand']}
    ln = seq.get_play_length(); rows = []
    best = {'R': [0.0, -1.0], 'L': [0.0, -1.0]}
    for i in range(int(ln / 0.025) + 1):
        t = min(i * 0.025, ln - 0.001)
        pos = {}
        for k, ch in chains.items():
            xf = None
            for b in ch:
                loc = AL.get_bone_pose_for_time(seq, b, t, False)
                xf = loc if xf is None else unreal.MathLibrary.compose_transforms(loc, xf)
            pos[k] = xf.translation
        row = [round(t, 3)]
        for k in ('R', 'L'):
            d = pos[k] - pos['chest']
            dist = math.sqrt(d.x * d.x + d.y * d.y + d.z * d.z)
            row += [v3(pos[k]), round(dist, 1)]
            if dist > best[k][1]:
                best[k] = [round(t, 3), round(dist, 1)]
        row.append(v3(pos['chest']))
        rows.append(row)
    R['rows'] = rows; R['len'] = round(ln, 3); R['best'] = best
    R['rate_scale'] = seq.get_editor_property('rate_scale')
    unreal.log('CLAUDE_B45PP len %.3f best R %s L %s' % (ln, best['R'], best['L']))
except Exception:
    R['err'] = traceback.format_exc(); unreal.log('CLAUDE_B45PP ERR ' + traceback.format_exc().replace('\n', ' / '))
json.dump(R, open(OUTD + 'punch_path.json', 'w'), indent=0)
