# mh_build.py - build a posable MakeHuman (CC0 assets from MPFB2 data) mannequin in Blender 5.0 without installing any add-on.
# Steps follow MPFB2's own logic: base.obj (dm, Y-up) -> scale 0.1, macro targets (macro.json rules), feet on ground,
# joint-cube centers -> game_engine rig (same bone names as the UE skeleton), weights, mask helpers, subdivision.
import bpy, json, gzip, os, sys, math
import os as _os
WORK = _os.environ.get('CARD_WORK', _os.path.join(_os.getcwd(), 'work')).replace('\\', '/')
_os.makedirs(WORK, exist_ok=True)
from mathutils import Vector
D = sys.argv[sys.argv.index('--') + 1]          # .../mpfb/data
A = json.loads(sys.argv[sys.argv.index('--') + 2]) if len(sys.argv) > sys.argv.index('--') + 2 else {}
def tp(k, d): return A.get(k, d)
SCALE = 0.1
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=os.path.join(D, '3dobjs', 'base.obj'), use_split_objects=False, use_split_groups=False)
hm = [o for o in bpy.context.selected_objects if o.type == 'MESH'][0]
hm.name = 'Human'
me = hm.data
n = len(me.vertices)
hm.rotation_euler = (0.0, 0.0, 0.0)  # the OBJ importer keeps Y-up coords and rotates the object; convert ourselves
co = [Vector((v.co.x, -v.co.z, v.co.y)) * SCALE for v in me.vertices]
print('BASE verts', n)
# ---- macro targets (TargetService.calculate_target_stack_from_macro_info_dict)
macro = json.load(open(os.path.join(D, 'targets', 'macrodetails', 'macro.json')))['macrotargets']
def comps(name, value):
    out = []
    for p in macro[name]['parts']:
        if p['lowest'] < value < p['highest']:
            pct = (value - p['lowest']) / (p['highest'] - p['lowest'])
            if p['low']: out.append([p['low'], round(1 - pct, 4)])
            if p['high']: out.append([p['high'], round(pct, 4)])
    return out
info = {'gender': tp('gender', 1.0), 'age': tp('age', 0.5), 'muscle': tp('muscle', 0.75), 'weight': tp('weight', 0.5),
        'proportions': tp('proportions', 1.0), 'height': tp('height', 0.5)}
race = tp('race', {'asian': 0.33, 'caucasian': 0.33, 'african': 0.33})
C = {k: comps(k, v) for k, v in info.items()}
targets = []
cut = 0.01
for r, rw in race.items():
    for a in C['age']:
        for g in C['gender']:
            w = rw * g[1] * a[1]
            if w > cut: targets.append(('macrodetails/%s-%s-%s' % (r, g[0], a[0]), w))
for g in C['gender']:
    for a in C['age']:
        for m in C['muscle']:
            for wt in C['weight']:
                w = g[1] * a[1] * m[1] * wt[1]
                if w > cut: targets.append(('macrodetails/universal-%s-%s-%s-%s' % (g[0], a[0], m[0], wt[0]), w))
                for h in C['height']:
                    w2 = w * h[1]
                    if w2 > cut: targets.append(('macrodetails/height/%s-%s-%s-%s-%s' % (g[0], a[0], m[0], wt[0], h[0]), w2))
                for pr in C['proportions']:
                    w3 = w * pr[1]
                    if w3 > cut and '-baby-' not in a[0]: targets.append(('macrodetails/proportions/%s-%s-%s-%s-%s' % (g[0], a[0], m[0], wt[0], pr[0]), w3))
for name, w in targets:
    f = os.path.join(D, 'targets', name + '.target.gz')
    if not os.path.isfile(f):
        print('MISSING target', name); continue
    with gzip.open(f, 'rb') as fh:
        for line in fh.read().decode('utf-8').splitlines():
            line = line.strip()
            if not line or line[0] in '#"': continue
            p = line.split(' ', 4)
            i = int(p[0])
            if i < n:
                co[i] += Vector((float(p[1]), -float(p[3]), float(p[2]))) * (SCALE * w)
    print('TARGET %.4f %s' % (w, name))
# extra (non-macro) targets, e.g. {"stomach/stomach-pregnant-decr|incr": w}
for name, w in tp('extra_targets', {}).items():
    f = os.path.join(D, 'targets', name + '.target.gz')
    with gzip.open(f, 'rb') as fh:
        for line in fh.read().decode('utf-8').splitlines():
            line = line.strip()
            if not line or line[0] in '#"': continue
            p = line.split(' ', 4); i = int(p[0])
            if i < n: co[i] += Vector((float(p[1]), -float(p[3]), float(p[2]))) * (SCALE * w)
    print('EXTRA %.3f %s' % (w, name))
# ---- feet on ground (body vertices are 0..13379)
low = min(c.z for c in co[:13380])
for c in co: c.z -= low
for i, v in enumerate(me.vertices): v.co = co[i]
me.update()
# ---- vertex groups (ranges)
vg_def = json.load(open(os.path.join(D, 'mesh_metadata', 'basemesh_vertex_groups.json')))
groups = {}
for g, ranges in vg_def.items():
    idx = []
    for a, b in ranges: idx.extend(range(a, b + 1))
    groups[g] = idx
keep = groups['body'] + groups.get('helper-l-eye', []) + groups.get('helper-r-eye', [])
vgk = hm.vertex_groups.new(name='card_visible'); vgk.add(keep, 1.0, 'REPLACE')
# joint cube centers
cubes = {}
for g, idx in groups.items():
    if g.startswith('joint-') and idx:
        s = Vector((0, 0, 0))
        for i in idx: s += co[i]
        cubes[g] = s / len(idx)
# ---- armature from rig.game_engine.json
rig = json.load(open(os.path.join(D, 'rigs', 'standard', 'rig.game_engine.json')))
def loc(e):
    st = e['strategy']
    if st == 'CUBE' and e.get('cube_name') in cubes: p = cubes[e['cube_name']]
    elif st == 'VERTEX': p = co[e['vertex_index']]
    elif st == 'MEAN' and e.get('vertex_indices'):
        p = Vector((0, 0, 0))
        for i in e['vertex_indices']: p += co[i]
        p = p / len(e['vertex_indices'])
    else:
        print('DEFAULT pos for', e); p = Vector(e['default_position']); p.z -= low
    if 'offset' in e: p = p + Vector(e['offset'])
    return Vector(p)
bpy.ops.object.armature_add(location=(0, 0, 0))
arm = bpy.context.object; arm.name = 'MH_Rig'
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
for b in list(eb): eb.remove(b)
for name, bi in rig.items():
    b = eb.new(name); b.head = loc(bi['head']); b.tail = loc(bi['tail']); b.roll = bi.get('roll', 0.0)
for name, bi in rig.items():
    if bi.get('parent'): eb[name].parent = eb[bi['parent']]; eb[name].use_connect = bi.get('use_connect', False)
bpy.ops.object.mode_set(mode='OBJECT')
# ---- weights
W = json.load(open(os.path.join(D, 'rigs', 'standard', 'weights.game_engine.json')))['weights']
for bone, lst in W.items():
    vg = hm.vertex_groups.new(name=bone)
    for i, w in lst:
        if i < n: vg.add([i], w, 'REPLACE')
mk = hm.modifiers.new('card_mask', 'MASK'); mk.vertex_group = 'card_visible'
am = hm.modifiers.new('Armature', 'ARMATURE'); am.object = arm
sd = hm.modifiers.new('card_subsurf', 'SUBSURF'); sd.levels = 1; sd.render_levels = tp('subsurf', 2)
for p in me.polygons: p.use_smooth = True
hm.parent = arm
# report
bb = [co[i] for i in groups['body']]
print('BODY height %.3f  width %.3f depth %.3f' % (max(c.z for c in bb), max(c.x for c in bb) - min(c.x for c in bb), max(c.y for c in bb) - min(c.y for c in bb)))
for nm in ('pelvis', 'spine_01', 'spine_03', 'neck_01', 'head', 'upperarm_l', 'lowerarm_l', 'hand_l', 'thigh_l', 'calf_l', 'foot_l', 'ball_l'):
    b = arm.data.bones[nm]; print('BONE %-11s head %s tail %s parent %s' % (nm, tuple(round(x, 3) for x in b.head_local), tuple(round(x, 3) for x in b.tail_local), b.parent.name if b.parent else '-'))
bpy.ops.wm.save_as_mainfile(filepath=tp('out', WORK + '/human.blend'))
print('MH build done')
