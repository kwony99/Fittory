# knee_probe.py - per-frame leg shape of animation assets, frames 6-15: how straight the leg is and where the knee points (2026-11-18, HANDOFF.md 14-17)
# Read only. ext = hip-to-ankle distance / (thigh + shin length): 1 = straight, a sudden dip = the leg folds for a frame.
# pole step = how far the knee direction turns in one frame. 11/18: Boss_WindBack_V3 frame 11 ext 0.21 -> 0.90 after the fix.
# Result: log 'CLAUDE| KNEE'
# How: py ANIMS=[...]; SIDE='Right'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/knee_probe.py',encoding='utf-8').read())
import unreal, math
try:
    ANIMS
except NameError:
    ANIMS = ['/Game/_SourceArt/bunny_v3/Anims/Boss_WindBack_V3', '/Game/_SourceArt/BunnyMix/Boss_WindBack']
try:
    SIDE
except NameError:
    SIDE = 'Right'
def sub(a, b): return (a.x - b.x, a.y - b.y, a.z - b.z)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def ln(a): return math.sqrt(dot(a, a))
def nrm(a):
    l = ln(a) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)
def ang(a, b): return math.degrees(math.acos(max(-1.0, min(1.0, dot(nrm(a), nrm(b))))))
for ap in ANIMS:
    anim = unreal.load_asset(ap)
    L = unreal.AnimationLibrary.get_sequence_length(anim)
    nf = int(round(L * 30))
    opts = unreal.AnimPoseEvaluationOptions()
    names = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, 0.0, opts))]
    def bn(key):
        c = [n for n in names if n.endswith(SIDE + key)]
        return c[0] if c else None
    hipn, kneen, anklen = bn('UpLeg'), bn('Leg'), bn('Foot')
    W = unreal.AnimPoseSpaces.WORLD
    prev_pole = None; prev_shin = None
    rows = []
    for k in range(6, 16):
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, L * k / nf, opts)
        hp = unreal.AnimPoseExtensions.get_bone_pose(pose, hipn, W).translation
        kp = unreal.AnimPoseExtensions.get_bone_pose(pose, kneen, W).translation
        apos = unreal.AnimPoseExtensions.get_bone_pose(pose, anklen, W).translation
        ha = sub(apos, hp); hk = sub(kp, hp); ka = sub(apos, kp)
        ext = ln(ha) / (ln(hk) + ln(ka))
        u = nrm(ha)
        proj = dot(hk, u)
        pole = (hk[0] - u[0] * proj, hk[1] - u[1] * proj, hk[2] - u[2] * proj)
        ps = ang(pole, prev_pole) if prev_pole else 0.0
        ss = ang(ka, prev_shin) if prev_shin else 0.0
        rows.append('f%d ext %.3f pole off %.1f pole step %.0f shin dir step %.0f' % (k, ext, ln(pole), ps, ss))
        prev_pole = pole; prev_shin = ka
    unreal.log('CLAUDE| KNEE ' + ap.split('/')[-1] + ' ' + hipn + '/' + kneen + '/' + anklen + ' | ' + ' | '.join(rows))
unreal.log('CLAUDE| KNEE done')
