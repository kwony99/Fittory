# shadow_ex_prep.py - game-ready copy of the modeler's final Shadow_Exercises.fbx (2026-12-11, HANDOFF 60)
# Shadow_Exercises.fbx = Shadow model + 13 exercise animations (AnimationStack 'Shadow_<Name>'). Unlike Shadow.fbx (12/08, unit 1 cm
# + x100 on Armature / meshes) it comes in metres (UnitScaleFactor 100) with Armature 'Shadow_Armature' scale 1: the lengths are the
# same numbers as Shadow.fbx after shadow_fbx_prep.py took the x100 out (Spine local 0.29), so only the bunny factor is applied:
#   * every length x37.75 (bone Lcl Translation, mesh Lcl Translation, vertices, bind pose + cluster matrix translations)
#   * animation: every translation curve ('T' AnimationCurveNode: its d|X d|Y d|Z defaults and its AnimationCurve key values) x37.75
#     (scale curves stay 1, rotation curves are angles)
#   * the armature Null is removed (with its constant 0 / 0 / 1 anim curves): Hips and the meshes hang from the scene root, otherwise
#     Unreal's anim import loses the Y-up -> Z-up turn and the anims lie on their back (12/11)
#   * embedded textures are written next to the output as PNG (Shadow_<Part>_<Color|Normal>.png) and removed from the FBX
# -> 1 FBX unit = 1 cm in Unreal (import with convert scene unit off, uniform scale 1), Shadow 140 cm, Spine local 10.95 cm like SK_Shadow
# Usage: python3 shadow_ex_prep.py <skin_fbx_prep.py> <Shadow_Exercises.fbx> <out_dir>   -> out_dir/Shadow_Ex_x37.fbx + PNGs + prep_report.json
import sys, os, json, collections
src_prep, src, outd = sys.argv[1], sys.argv[2], sys.argv[3]
sys.argv = ['x']
exec(open(src_prep).read().split("\nif __name__")[0])
K = 37.75
os.makedirs(outd, exist_ok=True)
d, ver, big, nodes, null_end = read(src)
T = {n['name'].decode(): n for n in nodes}
rep = {'unit': [], 'limbs': 0, 'meshes_moved': [], 'big_scale': [], 'verts': 0, 'matrices': 0, 'tcurves': 0, 'tkeys': 0, 'png': {}, 'removed': 0, 'stacks': []}
for p in kid(T['GlobalSettings'], b'Properties70')['kids']:
    if sname(p['props'][0]) in ('UnitScaleFactor', 'OriginalUnitScaleFactor'):
        rep['unit'].append(p['props'][4][1])
objs = T['Objects']
byid = {o['props'][0][1]: o for o in objs['kids']}
child = collections.defaultdict(list); parent = collections.defaultdict(list)
for c in T['Connections']['kids']:
    a, b = c['props'][1][1], c['props'][2][1]
    child[b].append(a); parent[a].append(b)
# the armature Null is 'Shadow_Armature' here, 'Armature' in Shadow.fbx: Unreal skips a Blender root called 'Armature' (SK_Shadow_Skeleton's
# root bone is Hips); under another name it could come in as an extra root bone, so it gets the old name back
for o in objs['kids']:
    if o['name'] in (b'Model', b'NodeAttribute') and o['props'][1][1].split(b'\x00')[0] == b'Shadow_Armature':
        o['props'][1] = ('S', b'Armature' + o['props'][1][1][len(b'Shadow_Armature'):])
        rep.setdefault('renamed', []).append(o['name'].decode())
for o in objs['kids']:
    nm = o['name']
    if nm == b'Model':
        s = p70_find(o, 'Lcl Scaling')
        if s and any(abs(s['props'][i][1] - 1.0) > 1e-4 for i in (4, 5, 6)):
            rep['big_scale'].append([sname(o['props'][1]), [s['props'][i][1] for i in (4, 5, 6)]])
        t = p70_find(o, 'Lcl Translation')
        if t:
            t['props'][4:7] = [('D', t['props'][i][1] * K) for i in (4, 5, 6)]
            if sname(o['props'][2]) == 'LimbNode':
                rep['limbs'] += 1
            else:
                rep['meshes_moved'].append(sname(o['props'][1]))
    elif nm == b'Geometry':
        v = kid(o, b'Vertices')
        if v:
            vals = arr_get(v['props'][0]); rep['verts'] += len(vals) // 3
            arr_set(v, 0, [x * K for x in vals])
    elif nm == b'Pose':
        for pn in o['kids']:
            if pn['name'] == b'PoseNode':
                m = kid(pn, b'Matrix'); arr_set(m, 0, fix_matrix(arr_get(m['props'][0]))); rep['matrices'] += 1
    elif nm == b'Deformer' and sname(o['props'][2]) == 'Cluster':
        for key in (b'Transform', b'TransformLink'):
            m = kid(o, key)
            if m:
                arr_set(m, 0, fix_matrix(arr_get(m['props'][0]))); rep['matrices'] += 1
    elif nm == b'AnimationCurveNode' and sname(o['props'][1]) == 'T':
        rep['tcurves'] += 1
        pp = kid(o, b'Properties70')
        for p in (pp['kids'] if pp else []):
            if sname(p['props'][0]) in ('d|X', 'd|Y', 'd|Z'):
                p['props'][4] = (p['props'][4][0], p['props'][4][1] * K)
        for cid in child[o['props'][0][1]]:
            cv = byid.get(cid)
            if cv is not None and cv['name'] == b'AnimationCurve':
                kv = kid(cv, b'KeyValueFloat')
                vals = arr_get(kv['props'][0]); rep['tkeys'] += len(vals)
                arr_set(kv, 0, [x * K for x in vals])
    elif nm == b'AnimationStack':
        rep['stacks'].append(sname(o['props'][1]))
# the armature's own animation curves go: Unreal turns the Y-up scene into Z-up by rotating the top node (the armature) and skips it
# as a bone; its R curve (always 0) overrode that rotation on every frame, and the imported anims lay on their back (Hips at Y -34
# instead of Z 34, found 12/11 with shadow_pose_probe.py). Its T / R / S keys are constant 0 / 0 / 1, so nothing moves differently.
arm_ids = set(o['props'][0][1] for o in objs['kids'] if o['name'] == b'Model' and sname(o['props'][2]) == 'Null')
drop = set()
for o in objs['kids']:
    if o['name'] == b'AnimationCurveNode' and any(b_ in arm_ids for b_ in parent[o['props'][0][1]]):
        drop.add(o['props'][0][1])
        drop.update(c for c in child[o['props'][0][1]] if c in byid and byid[c]['name'] == b'AnimationCurve')
arm_vals = []
for i in drop:
    o = byid[i]
    if o['name'] == b'AnimationCurve':
        arm_vals += arr_get(kid(o, b'KeyValueFloat')['props'][0])
rep['armature_curves_removed'] = len(drop)
rep['armature_key_range'] = [round(min(arm_vals), 6), round(max(arm_vals), 6)] if arm_vals else None
# ... and that was not all: with only the curves gone the anims still lay on their back. Unreal's anim import takes the root bone
# relative to the armature Null (which carries the Y-up -> Z-up turn) while the mesh import (SK_Shadow, 12/08) took it in the scene.
# So the armature Null goes completely: Hips and the meshes hang from the scene root (the armature was identity: T 0, R ~0, S 1),
# its PoseNodes go. Tried 12/11 with one stack: Hips (0, 0, 33.97) at frame 0 = SK_Shadow reference pose (before: (0, -33.97, 0)).
for a_id in arm_ids:
    attr = [c for c in child[a_id] if c in byid and byid[c]['name'] == b'NodeAttribute']
    drop.add(a_id); drop.update(attr)
    for c in T['Connections']['kids']:
        if c['props'][2][1] == a_id and sname(c['props'][0]) == 'OO' and c['props'][1][1] not in attr:
            c['props'][2] = ('L', 0)
    for o in objs['kids']:
        if o['name'] == b'Pose':
            pns = [pn for pn in o['kids'] if pn['name'] == b'PoseNode' and kid(pn, b'Node')['props'][0][1] == a_id]
            if pns:
                o['kids'] = [k for k in o['kids'] if k not in pns]
                nb = kid(o, b'NbPoseNodes'); nb['props'][0] = ('I', nb['props'][0][1] - len(pns))
    rep['armature_removed'] = True
objs['kids'] = [o for o in objs['kids'] if o['props'][0][1] not in drop]
T['Connections']['kids'] = [c for c in T['Connections']['kids'] if c['props'][1][1] not in drop and c['props'][2][1] not in drop]
# textures out
for o in objs['kids']:
    if o['name'] == b'Video':
        name = sname(o['props'][1])
        c = kid(o, b'Content')
        if c and c['props'] and c['props'][0][0] == 'R' and len(c['props'][0][1]) > 0:
            fn = name + '.png'
            open(os.path.join(outd, fn), 'wb').write(c['props'][0][1])
            rep['png'][fn] = len(c['props'][0][1])
remove = set(o['props'][0][1] for o in objs['kids'] if o['name'] in (b'Video', b'Texture'))
objs['kids'] = [o for o in objs['kids'] if o['props'][0][1] not in remove]
T['Connections']['kids'] = [c for c in T['Connections']['kids'] if c['props'][1][1] not in remove and c['props'][2][1] not in remove]
rep['removed'] = len(remove)
defs = T.get('Definitions')
if defs:
    counts = collections.Counter(o['name'] for o in objs['kids'])
    for ot in defs['kids']:
        if ot['name'] == b'ObjectType':
            c = kid(ot, b'Count')
            if c and (ot['props'][0][1] in counts or ot['props'][0][1] in (b'Video', b'Texture', b'Model', b'NodeAttribute')):
                c['props'][0] = ('I', counts.get(ot['props'][0][1], 0))
dst = os.path.join(outd, 'Shadow_Ex_x37.fbx')
write(dst, d, ver, big, nodes, null_end)
rep['out_mb'] = round(os.path.getsize(dst) / 1048576, 2)
json.dump(rep, open(os.path.join(outd, 'prep_report.json'), 'w'), indent=1)
print(json.dumps({k: (v if k not in ('meshes_moved',) else len(v)) for k, v in rep.items()}))
