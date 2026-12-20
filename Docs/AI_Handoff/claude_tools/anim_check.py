# anim_check.py - quality check of animation assets: bones that jump, legs that fold for a frame (2026-11-18, HANDOFF.md 14-18)
# Read only. For every anim in ANIMS (default: every Boss_*_V3 in /Game/_SourceArt/bunny_v3/Anims):
#   - every bone: biggest turn per 30 fps frame against its parent ("local"), and the part of it around the bone's own
#     length axis ("twist"). Clean motion: twist < 30, turn < ~60. A flip shows as 100+ (11/18 Boss_WindBack_V3 RightLeg 153 before the fix).
#   - both legs (UpLeg -> Leg -> Foot): leg straightness ext = hip-to-ankle / (thigh + shin) per frame, its biggest one-frame drop,
#     and the biggest one-frame turn of the knee direction while the knee is clearly bent.
# How: py ANIMS=None; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/anim_check.py',encoding='utf-8').read())
#      or ANIMS=['/Game/_SourceArt/bunny_v3/Anims/Boss_Walk_V3', ...]
# Result: Saved/ClaudeSurvey/s4/anim_check.json, log 'CLAUDE| ACHK' (one line per anim: worst bones, legs)
import unreal, json, math
try:
    ANIMS
except NameError:
    ANIMS = None
OUT = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/anim_check.json'
if not ANIMS:
    ANIMS = sorted(str(p).split('.')[0] for p in unreal.EditorAssetLibrary.list_assets('/Game/_SourceArt/bunny_v3/Anims', recursive=False, include_folder=False)
                   if str(p).split('/')[-1].startswith('Boss_') and str(p).split('.')[0].endswith('_V3'))
def qmul(a, b):
    return (a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z, a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
            a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x, a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w)
def step(q0, q1, axis):
    inv = unreal.Quat(-q0.x, -q0.y, -q0.z, q0.w)
    w, x, y, z = qmul(inv, q1)
    if w < 0:
        w, x, y, z = -w, -x, -y, -z
    tot = math.degrees(2 * math.acos(min(1.0, w)))
    a = {'x': x, 'y': y, 'z': z}[axis]
    tw = abs(math.degrees(2 * math.atan2(a, w)))
    return tot, tw
def v(a, b): return (a.x - b.x, a.y - b.y, a.z - b.z)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def ln(a): return math.sqrt(dot(a, a))
def vang(a, b):
    l = ln(a) * ln(b)
    return math.degrees(math.acos(max(-1.0, min(1.0, dot(a, b) / l)))) if l else 0.0
R = {}
for ap in ANIMS:
    anim = unreal.load_asset(ap)
    if anim is None:
        unreal.log('CLAUDE| ACHK missing ' + ap)
        continue
    L = unreal.AnimationLibrary.get_sequence_length(anim)
    nf = max(1, int(round(L * 30)))
    opts = unreal.AnimPoseEvaluationOptions()
    poses = [unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, L * k / nf, opts) for k in range(nf + 1)]
    names = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(poses[0])]
    LOC = unreal.AnimPoseSpaces.LOCAL; W = unreal.AnimPoseSpaces.WORLD
    # bone length axis = direction to its child (limbs, by name) in the first pose (local space); other bones: turn only
    CHILD = (('UpLeg', 'Leg'), ('Leg', 'Foot'), ('Foot', 'ToeBase'), ('Shoulder', 'Arm'), ('ForeArm', 'Hand'), ('Arm', 'ForeArm'))
    bones = {}
    for b in names:
        axis = None
        for a, c in CHILD:
            if b.endswith(a) and not (a == 'Leg' and b.endswith('UpLeg')) and not (a == 'Arm' and b.endswith('ForeArm')):
                cn = b[:len(b) - len(a)] + c
                if cn in names:
                    t0 = unreal.AnimPoseExtensions.get_bone_pose(poses[0], cn, LOC).translation
                    comp = {'x': abs(t0.x), 'y': abs(t0.y), 'z': abs(t0.z)}
                    axis = max(comp, key=comp.get)
                break
        qs = [unreal.AnimPoseExtensions.get_bone_pose(p, b, LOC).rotation for p in poses]
        worst_t = (0.0, 0); worst_w = (0.0, 0)
        for k in range(nf):
            tot, tw = step(qs[k], qs[k + 1], axis or 'x')
            if axis is None:
                tw = 0.0
            if tot > worst_t[0]: worst_t = (tot, k)
            if tw > worst_w[0]: worst_w = (tw, k)
        bones[b] = {'turn': round(worst_t[0], 1), 'turn_f': worst_t[1], 'twist': round(worst_w[0], 1), 'twist_f': worst_w[1]}
    legs = {}
    for side in ('Left', 'Right'):
        hipn = [n for n in names if n.endswith(side + 'UpLeg')]; kn = [n for n in names if n.endswith(side + 'Leg') and not n.endswith('UpLeg')]
        an = [n for n in names if n.endswith(side + 'Foot')]
        if not (hipn and kn and an):
            continue
        exts = []; pole_w = (0.0, 0); prev = None; drop = (0.0, 0)
        for k, p in enumerate(poses):
            h = unreal.AnimPoseExtensions.get_bone_pose(p, hipn[0], W).translation
            kk = unreal.AnimPoseExtensions.get_bone_pose(p, kn[0], W).translation
            a = unreal.AnimPoseExtensions.get_bone_pose(p, an[0], W).translation
            ha, hk, ka = v(a, h), v(kk, h), v(a, kk)
            ext = ln(ha) / ((ln(hk) + ln(ka)) or 1.0)
            u = tuple(c / (ln(ha) or 1.0) for c in ha)
            pr = dot(hk, u)
            pole = (hk[0] - u[0] * pr, hk[1] - u[1] * pr, hk[2] - u[2] * pr)
            if exts and exts[-1] - ext > drop[0]:
                drop = (exts[-1] - ext, k)
            lim = 0.15 * ln(hk)
            if prev is not None and ln(pole) > lim and ln(prev) > lim:
                s = vang(pole, prev)
                if s > pole_w[0]: pole_w = (s, k)
            exts.append(ext); prev = pole
        legs[side] = {'ext_min': round(min(exts), 2), 'ext_max': round(max(exts), 2), 'drop': round(drop[0], 2), 'drop_f': drop[1],
                      'pole': round(pole_w[0], 1), 'pole_f': pole_w[1]}
    worst = sorted(bones.items(), key=lambda kv: -max(kv[1]['turn'], kv[1]['twist'] * 2))[:4]
    R[ap] = {'length': round(L, 3), 'frames': nf, 'bones': bones, 'legs': legs}
    unreal.log('CLAUDE| ACHK %s %.2fs | %s | %s' % (ap.split('/')[-1], L,
        ' '.join('%s %.0f/%.0f@%d' % (b, d['turn'], d['twist'], d['turn_f']) for b, d in worst),
        ' '.join('%s ext %.2f-%.2f drop %.2f@%d pole %.0f@%d' % (s, d['ext_min'], d['ext_max'], d['drop'], d['drop_f'], d['pole'], d['pole_f']) for s, d in legs.items())))
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(R, f, indent=1)
unreal.log('CLAUDE| ACHK done %d' % len(R))
