# flip_probe.py - per-frame rotation steps of the leg bones in animation assets: finds a bone that jumps (2026-11-18, HANDOFF.md 14-17)
# Read only. A step over ~100 deg in one 30 fps frame is a flip (normal walking: up to ~40). 'local' = against the parent bone,
# 'world' = component space. 11/18: Boss_WindBack_V3 RightLeg 153 -> 31 after claude_tools/fbx_fix_twist.py.
# How: py ANIMS=['/Game/_SourceArt/bunny_v3/Anims/Boss_WindBack_V3']; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/flip_probe.py',encoding='utf-8').read())
import unreal, json, math
try:
    ANIMS
except NameError:
    ANIMS = ['/Game/_SourceArt/bunny_v3/Anims/Boss_WindBack_V3', '/Game/_SourceArt/BunnyMix/Boss_WindBack']
# Result: Saved/ClaudeSurvey/s4/flip_probe.json, log 'CLAUDE| FLIP' (per bone: max step, frame, steps of frames 8-13)
OUT = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/flip_probe.json'
def ang(a, b):
    d = abs(a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w)
    return round(math.degrees(2 * math.acos(min(1.0, d))), 1)
res = {}
for ap in ANIMS:
    anim = unreal.load_asset(ap)
    ln = unreal.AnimationLibrary.get_sequence_length(anim)
    nf = int(round(ln * 30))
    opts = unreal.AnimPoseEvaluationOptions()
    poses = [unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, ln * k / nf, opts) for k in range(nf + 1)]
    names = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(poses[0])]
    want = [n for n in names if any(k in n for k in ('RightLeg', 'RightFoot', 'LeftLeg', 'LeftFoot', 'RightUpLeg', 'LeftUpLeg'))]
    r = {'frames': nf, 'bones': {}}
    for b in want:
        for sp, spn in ((unreal.AnimPoseSpaces.LOCAL, 'local'), (unreal.AnimPoseSpaces.WORLD, 'world')):
            qs = [unreal.AnimPoseExtensions.get_bone_pose(p, b, sp).rotation for p in poses]
            steps = [ang(qs[k], qs[k + 1]) for k in range(nf)]
            m = max(steps)
            r['bones'][b + ' ' + spn] = {'max': m, 'at': steps.index(m), 'steps': steps}
            unreal.log('CLAUDE| FLIP %s %s %s max %.1f at frame %d  f8-14 %s' % (ap.split('/')[-1], b, spn, m, steps.index(m), steps[8:14]))
    res[ap] = r
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(res, f, indent=1)
unreal.log('CLAUDE| FLIP done')
