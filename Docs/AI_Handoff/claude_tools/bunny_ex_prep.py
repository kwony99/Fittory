# bunny_ex_prep.py - make a game-ready copy of the modeler's exercise FBX (Bunny_Exercises.fbx, 2026-11-28, HANDOFF 21)
# Same treatment as the skins (skin_fbx_prep.py, needs to sit next to this file) plus the animation curves:
#   * the file was exported with unit 1 cm + Armature/mesh scale 100 -> scale 100 taken out (Lcl Scaling, bind pose,
#     cluster Transform / TransformLink / TransformAssociateModel), UnitScaleFactor 1 -> 100
#   * the Armature node is taken out (its curves = constant T 0 / R 0 / S 100 too): Hips goes straight under the scene root.
#     With the Armature node in between, Unreal turned the mesh Y-up -> Z-up but not the animations (the bunny lay on its back)
#   * every length x37.75 (bone Lcl Translation, mesh + shape-key vertices, matrices, bone T curves + their defaults)
#     -> 1 FBX unit = 1 cm in Unreal, bunny ~170 cm like V4
#   * WindUp_Key mesh (rigid child of Spine2) removed with its curves; embedded textures removed (materials are not imported)
#   * rotations, shape-key (Fix_Knee_*) curves and the 8 takes are kept as they are
# Usage: python3 bunny_ex_prep.py <Bunny_Exercises.fbx> <out.fbx>
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skin_fbx_prep import read, write, kid, sname, p70_find, arr_get, arr_set, fix_matrix, K

def scale_curve(by_id, cid, f):
    cv = by_id[cid]
    kv = kid(cv, b'KeyValueFloat')
    arr_set(kv, 0, [x * f for x in arr_get(kv['props'][0])])
    df = kid(cv, b'Default')
    if df and df['props']:
        df['props'][0] = ('D', df['props'][0][1] * f)

def prep(src, dst):
    d, ver, big, nodes, null_end = read(src)
    T = {n['name'].decode(): n for n in nodes}
    rep = {'file': os.path.basename(src)}
    for p in kid(T['GlobalSettings'], b'Properties70')['kids']:
        if sname(p['props'][0]) in ('UnitScaleFactor', 'OriginalUnitScaleFactor'):
            rep.setdefault('unit', []).append(p['props'][4][1])
            p['props'][4] = ('D', 100.0)
    objs = T['Objects']
    by_id = {o['props'][0][1]: o for o in objs['kids']}
    conns = T['Connections']['kids']
    remove = set()
    key_model = None
    for oid, o in by_id.items():
        if o['name'] == b'Model' and sname(o['props'][1]) == 'WindUp_Key':
            key_model = oid
        if o['name'] in (b'Video', b'Texture'):
            remove.add(oid)
    users = {}
    for c in conns:
        if sname(c['props'][0]) == 'OO':
            users.setdefault(c['props'][1][1], set()).add(c['props'][2][1])
    # curve node -> (target id, property), curve -> curve node
    cn_tgt = {}
    curves = {}
    for c in conns:
        kind = sname(c['props'][0]); a = c['props'][1][1]; b = c['props'][2][1]
        if kind == 'OP' and a in by_id and by_id[a]['name'] == b'AnimationCurveNode':
            cn_tgt[a] = (b, sname(c['props'][3]))
        if kind == 'OP' and a in by_id and by_id[a]['name'] == b'AnimationCurve':
            curves.setdefault(b, []).append(a)
    if key_model is not None:
        remove.add(key_model)
        for c in conns:
            if sname(c['props'][0]) == 'OO' and c['props'][2][1] == key_model:
                child = c['props'][1][1]
                if child in by_id and by_id[child]['name'] in (b'Geometry', b'Material'):
                    if users.get(child, set()) <= {key_model}:
                        remove.add(child)
        for cn, (b, prop) in cn_tgt.items():
            if b == key_model:
                remove.add(cn)
                remove.update(curves.get(cn, []))
    # static data
    for oid, o in by_id.items():
        if oid in remove:
            continue
        nm = o['name']
        if nm == b'Model':
            typ = sname(o['props'][2])
            t = p70_find(o, 'Lcl Translation')
            if t and typ == 'LimbNode':
                t['props'][4:7] = [('D', t['props'][i][1] * K) for i in (4, 5, 6)]
            s = p70_find(o, 'Lcl Scaling')
            if s and abs(s['props'][4][1]) > 10:
                s['props'][4:7] = [('D', s['props'][i][1] / 100.0) for i in (4, 5, 6)]
                rep.setdefault('unscaled', []).append(sname(o['props'][1]))
        elif nm == b'Geometry':
            v = kid(o, b'Vertices')
            if v:
                arr_set(v, 0, [x * K for x in arr_get(v['props'][0])])
                rep.setdefault('geom', []).append(sname(o['props'][1]))
        elif nm == b'Pose':
            for pn in o['kids']:
                if pn['name'] == b'PoseNode':
                    m = kid(pn, b'Matrix'); arr_set(m, 0, fix_matrix(arr_get(m['props'][0])))
        elif nm == b'Deformer' and sname(o['props'][2]) == 'Cluster':
            for key in (b'Transform', b'TransformLink', b'TransformAssociateModel'):
                m = kid(o, key)
                if m:
                    arr_set(m, 0, fix_matrix(arr_get(m['props'][0])))
    # animation curves
    nT = nS = 0
    for cn, (b, prop) in cn_tgt.items():
        if cn in remove or b not in by_id:
            continue
        o = by_id[b]
        if o['name'] != b'Model':
            continue
        typ = sname(o['props'][2])
        if typ == 'Null':
            # the Armature node's own curves (T 0, R 0, S 100 every frame): dropped with the node (below)
            remove.add(cn)
            remove.update(curves.get(cn, []))
            nS += 1
            continue
        f = None
        if typ == 'LimbNode' and prop == 'Lcl Translation':
            f = K; nT += 1
        if f is None:
            continue
        for p in kid(by_id[cn], b'Properties70')['kids']:
            if sname(p['props'][0]) in ('d|X', 'd|Y', 'd|Z'):
                p['props'][4] = ('D', p['props'][4][1] * f)
        for cid in curves.get(cn, []):
            scale_curve(by_id, cid, f)
    rep['curve_nodes_T'] = nT; rep['armature_curve_nodes_dropped'] = nS
    # take the Armature node out of the hierarchy: Hips straight under the scene root (like a Mixamo file).
    # With Hips under 'Armature', Unreal put the Y-up -> Z-up turn on the Armature node: the mesh / skeleton got it,
    # the animations did not (every take lay on its back, Hips local rotation 0 instead of ~90, found 11/28).
    # The Armature node is identity once scale 100 is out, so nothing else moves.
    arm = [oid for oid, o in by_id.items() if o['name'] == b'Model' and sname(o['props'][1]) == 'Armature' and sname(o['props'][2]) == 'Null']
    if arm:
        arm = arm[0]
        remove.add(arm)
        for c in conns:
            if sname(c['props'][0]) == 'OO' and c['props'][1][1] in by_id and by_id[c['props'][1][1]]['name'] == b'NodeAttribute' and c['props'][2][1] == arm:
                remove.add(c['props'][1][1])
        moved = []
        for c in conns:
            if sname(c['props'][0]) == 'OO' and c['props'][2][1] == arm and c['props'][1][1] in by_id and by_id[c['props'][1][1]]['name'] == b'Model':
                c['props'][2] = ('L', 0)
                moved.append(sname(by_id[c['props'][1][1]]['props'][1]))
        rep['armature_node_removed_children_to_root'] = moved
    # drop removed objects + connections + pose nodes
    objs['kids'] = [o for o in objs['kids'] if o['props'][0][1] not in remove]
    for o in objs['kids']:
        if o['name'] == b'Pose':
            o['kids'] = [pn for pn in o['kids'] if not (pn['name'] == b'PoseNode' and kid(pn, b'Node')['props'][0][1] in remove)]
            nb = kid(o, b'NbPoseNodes')
            if nb:
                nb['props'][0] = ('I', sum(1 for pn in o['kids'] if pn['name'] == b'PoseNode'))
    T['Connections']['kids'] = [c for c in conns if c['props'][1][1] not in remove and c['props'][2][1] not in remove]
    rep['removed'] = len(remove)
    defs = T.get('Definitions')
    if defs:
        counts = {}
        for o in objs['kids']:
            counts[o['name']] = counts.get(o['name'], 0) + 1
        for ot in defs['kids']:
            if ot['name'] == b'ObjectType':
                c = kid(ot, b'Count'); tn = ot['props'][0][1]
                if c:
                    c['props'][0] = ('I', counts.get(tn, 0)) if tn != b'GlobalSettings' else c['props'][0]
    write(dst, d, ver, big, nodes, null_end)
    rep['out'] = dst; rep['out_mb'] = round(os.path.getsize(dst) / 1048576, 2)
    return rep

if __name__ == '__main__':
    print(json.dumps(prep(sys.argv[1], sys.argv[2]), ensure_ascii=False))
