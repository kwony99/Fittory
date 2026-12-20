# shadow_fbx_prep.py - game-ready copy of the modeler's Shadow.fbx (2026-12-08, HANDOFF 41)
# Same treatment as the bunny skins (skin_fbx_prep.py, which this reuses): Shadow.fbx comes from Blender with unit 1 cm and a x100
# scale on the Armature and every mesh. Imported as it is, Unreal keeps that x100 inside the root bone (Hips scale 37.8, Spine local
# 0.29 cm): bunny animations retargeted onto it carry a root scale of 1 and every bone collapses onto the hips.
#   * the x100 is taken out (Armature / mesh Lcl Scaling 100 -> 1, bind pose + cluster matrices / 100, mesh Lcl Translation / 100)
#   * every length x37.75 like the bunny V4 (bone Lcl Translation, mesh vertices, mesh Lcl Translation, matrices)
#     -> 1 FBX unit = 1 cm, Shadow 140 cm with the bunny's bone heights (Hips 34, Head 82)
#   * embedded textures are removed (they are next to the FBX as PNG files)
# Usage: python3 shadow_fbx_prep.py <skin_fbx_prep.py> <Shadow.fbx> <out.fbx>
import sys, os, json
src_prep, src, dst = sys.argv[1], sys.argv[2], sys.argv[3]
sys.argv = ['x']
exec(open(src_prep).read().split("\nif __name__")[0])
K = 37.75
d, ver, big, nodes, null_end = read(src)
T = {n['name'].decode(): n for n in nodes}
rep = {'unit': [], 'unscaled': [], 'moved': [], 'removed': 0}
for p in kid(T['GlobalSettings'], b'Properties70')['kids']:
    if sname(p['props'][0]) in ('UnitScaleFactor', 'OriginalUnitScaleFactor'):
        rep['unit'].append(p['props'][4][1]); p['props'][4] = ('D', 100.0)
objs = T['Objects']
remove = set(o['props'][0][1] for o in objs['kids'] if o['name'] in (b'Video', b'Texture'))
for o in objs['kids']:
    nm = o['name']
    if nm == b'Model':
        typ = sname(o['props'][2]); name = sname(o['props'][1])
        s = p70_find(o, 'Lcl Scaling')
        big_scale = bool(s and abs(s['props'][4][1]) > 10)
        t = p70_find(o, 'Lcl Translation')
        if typ == 'LimbNode':
            if t:
                t['props'][4:7] = [('D', t['props'][i][1] * K) for i in (4, 5, 6)]
        elif t and big_scale:
            t['props'][4:7] = [('D', t['props'][i][1] / 100.0 * K) for i in (4, 5, 6)]
            rep['moved'].append(name)
        if big_scale:
            s['props'][4:7] = [('D', s['props'][i][1] / 100.0) for i in (4, 5, 6)]
            rep['unscaled'].append(name)
    elif nm == b'Geometry':
        v = kid(o, b'Vertices')
        if v:
            arr_set(v, 0, [x * K for x in arr_get(v['props'][0])])
    elif nm == b'Pose':
        for pn in o['kids']:
            if pn['name'] == b'PoseNode':
                m = kid(pn, b'Matrix'); arr_set(m, 0, fix_matrix(arr_get(m['props'][0])))
    elif nm == b'Deformer' and sname(o['props'][2]) == 'Cluster':
        for key in (b'Transform', b'TransformLink'):
            m = kid(o, key)
            if m:
                arr_set(m, 0, fix_matrix(arr_get(m['props'][0])))
objs['kids'] = [o for o in objs['kids'] if o['props'][0][1] not in remove]
T['Connections']['kids'] = [c for c in T['Connections']['kids'] if c['props'][1][1] not in remove and c['props'][2][1] not in remove]
rep['removed'] = len(remove)
defs = T.get('Definitions')
if defs:
    counts = {}
    for o in objs['kids']:
        counts[o['name']] = counts.get(o['name'], 0) + 1
    for ot in defs['kids']:
        if ot['name'] == b'ObjectType':
            c = kid(ot, b'Count')
            if c:
                c['props'][0] = ('I', counts.get(ot['props'][0][1], 0)) if ot['props'][0][1] in counts or ot['props'][0][1] in (b'Video', b'Texture') else c['props'][0]
write(dst, d, ver, big, nodes, null_end)
rep['out_mb'] = round(os.path.getsize(dst) / 1048576, 2)
print(json.dumps(rep))
