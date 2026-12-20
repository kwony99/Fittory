# card_pose.py - pose the MakeHuman mannequin (game_engine rig, meters) for the hip-circle warm-up card.
import bpy, math, sys, json
import os as _os
WORK = _os.environ.get('CARD_WORK', _os.path.join(_os.getcwd(), 'work')).replace('\\', '/')
_os.makedirs(WORK, exist_ok=True)
import numpy as np
from mathutils import Vector, Matrix, Quaternion
A = json.loads(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else {}
def tp(k, d): return A.get(k, d)
bpy.ops.wm.open_mainfile(filepath=tp('src', WORK + '/human.blend'))
arm = bpy.data.objects['MH_Rig']; hm = bpy.data.objects['Human']
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
PB = arm.pose.bones
def upd(): bpy.context.view_layer.update()
def H(n): return PB[n].head.copy()
def rot_about_head(n, q):
    pb = PB[n]; h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ pb.matrix
    upd()
def frame_rot(a, b, a2, b2):
    a = a.normalized(); b = (b - b.dot(a) * a).normalized(); c = a.cross(b)
    a2 = a2.normalized(); b2 = (b2 - b2.dot(a2) * a2).normalized(); c2 = a2.cross(b2)
    F1 = Matrix((a, b, c)).transposed(); F2 = Matrix((a2, b2, c2)).transposed()
    return (F2 @ F1.transposed()).to_quaternion()
def two_bone(up, lo, end, target, pole):
    Ap, B, C = H(up), H(lo), H(end)
    la, lb = (B - Ap).length, (C - B).length
    n_c = (B - Ap).cross(C - B)
    d = target - Ap; dist = min(d.length, la + lb - 1e-4); dn = d.normalized()
    cosA = (la * la + dist * dist - lb * lb) / (2 * la * dist); sinA = math.sqrt(max(0.0, 1 - cosA * cosA))
    pp = (pole - pole.dot(dn) * dn).normalized()
    E = Ap + dn * (la * cosA) + pp * (la * sinA); Tt = Ap + dn * dist
    u_t = (E - Ap).normalized(); v_t = (Tt - E).normalized(); n_t = u_t.cross(v_t)
    q1 = frame_rot(B - Ap, n_c, u_t, n_t) if n_c.length > 1e-6 else (B - Ap).normalized().rotation_difference(u_t)
    rot_about_head(up, q1)
    B2, C2 = H(lo), H(end)
    rot_about_head(lo, (C2 - B2).normalized().rotation_difference(v_t))
    return E, Tt
upd()
rest = {pb.name: pb.matrix.copy() for pb in PB}
rh = {pb.name: pb.head.copy() for pb in PB}
# torso half width near the hips from the rest mesh (visible verts, arms excluded by |x|<0.26)
me = hm.data
vis = hm.vertex_groups['card_visible'].index
co = np.array([v.co[:] for v in me.vertices if any(g.group == vis for g in v.groups)])
tw = {}
for z0 in (0.92, 0.96, 1.00, 1.04, 1.08, 1.12):
    m = (np.abs(co[:, 0]) < 0.26) & (np.abs(co[:, 2] - z0) < 0.008)
    s = co[m]; tw['%.2f' % z0] = [round(float(s[:, 0].max()), 3), round(float(s[:, 1].min()), 3), round(float(s[:, 1].max()), 3)]
print('TORSO halfwidth/front/back by z', tw)
# 1 pelvis: shift to the figure's left (+X), lower a little, raise the left hip (negative roll about +Y)
shift = Vector((tp('shift', 0.07), 0.0, -tp('drop', 0.02)))
pb = PB['pelvis']; pb.matrix = Matrix.Translation(shift) @ pb.matrix; upd()
rot_about_head('pelvis', Quaternion((0, 1, 0), math.radians(tp('roll', -7.0))))
# 2 spine counter-roll (S curve) + a little extension
for n, a in zip(['spine_01', 'spine_02', 'spine_03'], tp('spine', [4.0, 4.5, 3.5])):
    rot_about_head(n, Quaternion((0, 1, 0), math.radians(a)))
for n, a in zip(['spine_02', 'spine_03'], tp('extend', [-1.5, -1.5])):
    rot_about_head(n, Quaternion((1, 0, 0), math.radians(a)))
# 3 neck/head back to the rest orientation (level, facing front), then optional chin
for n, f in (('neck_01', 0.6), ('head', 1.0)):
    cur = PB[n].matrix.to_quaternion(); want = rest[n].to_quaternion(); q = want @ cur.inverted()
    rot_about_head(n, Quaternion().slerp(q, f) if f < 1 else q)
rot_about_head('head', Quaternion((1, 0, 0), math.radians(tp('chin_up', 0.0))))
# 3b shoulders a little down (no shrug)
for s, sg in (('l', 1), ('r', -1)):
    rot_about_head('clavicle_' + s, Quaternion((0, 1, 0), math.radians(sg * tp('clav_down', 4.0))))
# 4 legs: feet planted a bit wider, toes slightly out
fw = tp('feet', 0.20); toe = tp('toe', 8.0)
for s, sg in (('l', 1), ('r', -1)):
    tgt = rh['foot_' + s].copy(); tgt.x = sg * fw
    E, Tt = two_bone('thigh_' + s, 'calf_' + s, 'foot_' + s, tgt, Vector((sg * 0.25, -1.0, 0.0)))
    pbf = PB['foot_' + s]; pbf.matrix = Matrix.Translation(pbf.head) @ rest['foot_' + s].to_3x3().to_4x4(); upd()
    rot_about_head('foot_' + s, Quaternion((0, 0, 1), math.radians(-sg * toe)))
    print('LEG', s, 'err', round((H('foot_' + s) - tgt).length, 4), 'knee', tuple(round(v, 3) for v in E))
# 5 arms: hands on the hips (targets in the rest-pelvis frame, carried by the posed pelvis)
Mp = PB['pelvis'].matrix @ rest['pelvis'].inverted(); Rp = Mp.to_quaternion()
hz, hx, hy = tp('hand_z', 1.06), tp('hand_x', 0.19), tp('hand_y', 0.03)
for s, sg in (('l', 1), ('r', -1)):
    tgt = Mp @ Vector((sg * tp('hand_x_' + s, hx), tp('hand_y_' + s, hy), tp('hand_z_' + s, hz)))
    pl = tp('pole_' + s, [1.0, tp('elbow_back', 0.45), -0.15])
    pole = Rp @ Vector((sg * pl[0], pl[1], pl[2]))
    E, Tt = two_bone('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, tgt, pole)
    # hand: fingers forward/down along the hip, palm on the hip; split the forearm twist (no twist bones in this rig)
    def frame():
        f = (H('middle_01_' + s) - H('hand_' + s)).normalized(); a = (H('pinky_01_' + s) - H('index_01_' + s)).normalized(); return f, a
    f0, a0 = frame()
    f_t = Rp @ Vector((-sg * tp('finger_in', 0.12), -tp('finger_fwd', 0.85), -tp('finger_down', 0.55))).normalized()
    a_t = Rp @ Vector((0.0, tp('acr_back', 0.35), -1.0)).normalized()
    ax = (H('hand_' + s) - H('lowerarm_' + s)).normalized()
    q = frame_rot(f0, a0, f_t, a_t)
    a1 = q @ a0
    def proj(v): return (v - v.dot(ax) * ax).normalized()
    ang = math.atan2(ax.dot(proj(a0).cross(proj(a1))), proj(a0).dot(proj(a1)))
    rot_about_head('lowerarm_' + s, Quaternion(ax, ang * tp('twist_share', 0.5)))
    f0, a0 = frame()
    rot_about_head('hand_' + s, frame_rot(f0, a0, f_t, a_t))
    f2, a2 = frame()
    print('ARM', s, 'err', round((H('hand_' + s) - tgt).length, 4), 'elbow', tuple(round(v, 3) for v in E), 'twist', round(math.degrees(ang), 1),
          'palm(f x a)', tuple(round(v, 2) for v in f2.cross(a2)))
# 6 fingers: light curl so the hand wraps the hip; thumb back a little
curl = math.radians(tp('curl', 10.0))
for s, sg in (('l', 1), ('r', -1)):
    acr = (H('pinky_01_' + s) - H('index_01_' + s)).normalized()
    for f in ('index', 'middle', 'ring', 'pinky'):
        for j in ('01', '02', '03'):
            rot_about_head('%s_%s_%s' % (f, j, s), Quaternion(acr * sg * tp('curl_sign', 1.0), curl))
bpy.ops.object.mode_set(mode='OBJECT')
lm = {n: list(H(n)) for n in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'foot_l', 'foot_r', 'thigh_l', 'thigh_r', 'ball_l', 'ball_r')}
lm['pelvis_matrix_world'] = [list(r) for r in PB['pelvis'].matrix]
json.dump(lm, open(WORK + '/landmarks.json', 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=tp('out', WORK + '/posed.blend'))
print('POSE done')
