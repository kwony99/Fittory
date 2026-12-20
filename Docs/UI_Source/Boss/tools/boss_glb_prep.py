# boss_glb_prep.py - the planning team's boss battle GLBs -> game-ready GLBs (2026-12-06, HANDOFF 32)
#   python3 -I boss_glb_prep.py <folder with BossBattle_*.glb> <out folder>
# Every output is in "UE layout" (the axes the UE glTF import gives: UE X = glTF X, UE Y = glTF Z, UE Z = glTF Y, x100 cm):
#   front of a wall / louver / leaf = -X (toward the arena), width along Y (the model's right = +Y), up = +Z.
#   BossWall.glb        the wall without the door leaf (a through hole + 3 jamb quads) and without the vent louver
#                       pivot = back plane, width centre, bottom. Textures 4096 / 2048 / 2048 (base / metal-rough / normal)
#   BossWall_Leaf.glb   the door leaf (full wall thickness piece + side quads), pivot = hinge (right edge, front plane, bottom)
#   BossWall_Louver.glb the vent slats, pivot = their top edge (front plane, width centre) - hangs down, opens with Pitch < 0
#   BossDeck_1.glb / BossDeck_2.glb  deck tiles, stripes along X, pivot = top centre (top at Z 0). 2048 / 1024 / 1024
#   BossGuardrail.glb   guard rail along Y, pivot = bottom centre. 1024
#   Leaf / louver carry 64 px textures only: in UE they use BossWall's material.
#   boss_glb_prep.json  numbers in these mesh units (x100 = cm before the component scale): sizes, hinge / vent / hole spots
import sys, os, io, json, struct
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
SRC, DST = sys.argv[1], sys.argv[2]
os.makedirs(DST, exist_ok=True)

def read_glb(path):
    d = open(path, 'rb').read()
    clen = struct.unpack('<I', d[12:16])[0]
    j = json.loads(d[20:20 + clen])
    off = 20 + clen
    blen = struct.unpack('<I', d[off:off + 4])[0]
    B = d[off + 8:off + 8 + blen]
    def acc(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
        o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
        stride = bv.get('byteStride')
        cnt = a['count']
        if stride and stride != n * np.dtype(dt).itemsize:
            raw = np.frombuffer(B, np.uint8, count=stride * cnt, offset=o).reshape(cnt, stride)
            return raw[:, :n * np.dtype(dt).itemsize].copy().view(dt).reshape(cnt, n)
        return np.frombuffer(B, dt, count=cnt * n, offset=o).reshape(cnt, n) if n > 1 else np.frombuffer(B, dt, count=cnt, offset=o)
    prim = j['meshes'][0]['primitives'][0]
    P = acc(prim['attributes']['POSITION']).astype(np.float64)
    N = acc(prim['attributes']['NORMAL']).astype(np.float64)
    UV = acc(prim['attributes']['TEXCOORD_0']).astype(np.float64)
    I = acc(prim['indices']).astype(np.int64).reshape(-1, 3)
    mat = j['materials'][prim.get('material', 0)]
    pbr = mat.get('pbrMetallicRoughness', {})
    def img_of(texinfo):
        if not texinfo:
            return None
        src = j['textures'][texinfo['index']]['source']
        bv = j['bufferViews'][j['images'][src]['bufferView']]
        o = bv.get('byteOffset', 0)
        return Image.open(io.BytesIO(B[o:o + bv['byteLength']])).convert('RGB')
    imgs = {'base': img_of(pbr.get('baseColorTexture')), 'mr': img_of(pbr.get('metallicRoughnessTexture')),
            'normal': img_of(mat.get('normalTexture'))}
    fac = {'metallic': pbr.get('metallicFactor', 1.0), 'rough': pbr.get('roughnessFactor', 1.0)}
    return P, N, UV, I, imgs, fac

def write_glb(path, name, P, N, UV, I, imgs, sizes, fac):
    # imgs: dict base/mr/normal (PIL or None), sizes: dict -> px
    P = P.astype(np.float32); N = N.astype(np.float32)
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    UV = UV.astype(np.float32); I = I.astype(np.uint32).reshape(-1)
    chunks = []; views = []; accs = []
    def add(data, target=None):
        while sum(len(c) for c in chunks) % 4:
            chunks.append(b'\x00')
        off = sum(len(c) for c in chunks)
        chunks.append(data)
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target:
            v['target'] = target
        views.append(v)
        return len(views) - 1
    def acc(arr, typ, ctype, target, mm=False):
        vi = add(arr.tobytes(), target)
        a = {'bufferView': vi, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': typ}
        if mm:
            a['min'] = [float(x) for x in arr.min(0)]; a['max'] = [float(x) for x in arr.max(0)]
        accs.append(a)
        return len(accs) - 1
    ap = acc(P, 'VEC3', 5126, 34962, True); an = acc(N, 'VEC3', 5126, 34962); au = acc(UV, 'VEC2', 5126, 34962)
    ai = acc(I, 'SCALAR', 5125, 34963)
    images = []; textures = []; tex_of = {}
    for k in ('base', 'mr', 'normal'):
        im = imgs.get(k)
        if im is None:
            continue
        s = sizes[k]
        if im.size[0] != s:
            im = im.resize((s, s), Image.LANCZOS)
        buf = io.BytesIO(); im.save(buf, 'JPEG', quality=92, optimize=True)
        vi = add(buf.getvalue())
        images.append({'bufferView': vi, 'mimeType': 'image/jpeg', 'name': name + '_' + k})
        textures.append({'source': len(images) - 1})
        tex_of[k] = len(textures) - 1
    mat = {'name': 'M_' + name, 'doubleSided': True,
           'pbrMetallicRoughness': {'metallicFactor': fac['metallic'], 'roughnessFactor': fac['rough']}}
    if 'base' in tex_of:
        mat['pbrMetallicRoughness']['baseColorTexture'] = {'index': tex_of['base']}
    if 'mr' in tex_of:
        mat['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': tex_of['mr']}
    if 'normal' in tex_of:
        mat['normalTexture'] = {'index': tex_of['normal']}
    j = {'asset': {'version': '2.0', 'generator': 'boss_glb_prep.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
         'nodes': [{'name': name, 'mesh': 0}],
         'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': ap, 'NORMAL': an, 'TEXCOORD_0': au},
                                                    'indices': ai, 'material': 0}]}],
         'materials': [mat], 'accessors': accs, 'bufferViews': views,
         'buffers': [{'byteLength': 0}]}
    if images:
        j['images'] = images; j['textures'] = textures; j['samplers'] = [{}]
        for t in textures:
            t['sampler'] = 0
    binb = b''.join(chunks)
    while len(binb) % 4:
        binb += b'\x00'
    j['buffers'][0]['byteLength'] = len(binb)
    js = json.dumps(j, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    glb = struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(binb)) + struct.pack('<II', len(js), 0x4E4F534A) + js + \
          struct.pack('<II', len(binb), 0x004E4942) + binb
    open(path, 'wb').write(glb)
    print('%-22s tris %7d  bbox %s %s  %d KB' % (os.path.basename(path), len(I) // 3, np.round(P.min(0), 3), np.round(P.max(0), 3), len(glb) // 1024))

# model (glTF: x right, y up, z front) -> UE layout written as glTF coords (gx, gy, gz) = (UE X, UE Z, UE Y):
#   UE X = -(z - zref) (front -> -X), UE Y = x - xref (right -> +Y), UE Z = y - yref (up)
#   => gx = -(z - zref), gy = y - yref, gz = x - xref   (a proper rotation: det +1, so the triangle winding stays)
def to_ue(P, ref):
    xr, yr, zr = ref
    return np.stack([-(P[:, 2] - zr), P[:, 1] - yr, P[:, 0] - xr], axis=1)
def nrm_ue(N):
    return np.stack([-N[:, 2], N[:, 1], N[:, 0]], axis=1)

def quad(p0, p1, p2, p3, n, uv):
    # 4 corners in glTF output coords (already UE layout), both windings (two-sided anyway), constant uv
    P = np.array([p0, p1, p2, p3], float)
    Nn = np.tile(np.array(n, float), (4, 1))
    U = np.tile(np.array(uv, float), (4, 1))
    I = np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]])
    return P, Nn, U, I
def merge(parts):
    Ps, Ns, Us, Is = [], [], [], []
    base = 0
    for P, N, U, I in parts:
        Ps.append(P); Ns.append(N); Us.append(U); Is.append(I + base); base += len(P)
    return np.concatenate(Ps), np.concatenate(Ns), np.concatenate(Us), np.concatenate(Is)
def subset(P, N, U, I, faces):
    F = I[faces]
    used, inv = np.unique(F.reshape(-1), return_inverse=True)
    return P[used], N[used], U[used], inv.reshape(-1, 3)


def clip(P, N, U, I, axis, value, keep_below):
    # split triangles by the plane P[:, axis] = value (attributes interpolated on cut edges)
    # -> (below part, above part) as (P, N, U, I) each
    d = P[:, axis] - value
    D = d[I]
    below_all = (D <= 1e-12).all(1); above_all = (D >= -1e-12).all(1)
    out = {True: [], False: []}
    for side, sel in ((True, below_all), (False, above_all & ~below_all)):
        if sel.any():
            out[side].append(subset(P, N, U, I, sel))
    cross = ~(below_all | (above_all & ~below_all))
    nP, nN, nU = [], [], []
    tb, ta = [], []
    base = 0
    def vert(p, n, u):
        nonlocal base
        nP.append(p); nN.append(n); nU.append(u); base += 1
        return base - 1
    for t in np.nonzero(cross)[0]:
        idx = I[t]; dd = d[idx]
        pts = [(P[k], N[k], U[k], dd[j]) for j, k in enumerate(idx)]
        poly_b, poly_a = [], []
        for j in range(3):
            p0, n0, u0, s0 = pts[j]; p1, n1, u1, s1 = pts[(j + 1) % 3]
            if s0 <= 0:
                poly_b.append((p0, n0, u0))
            if s0 >= 0:
                poly_a.append((p0, n0, u0))
            if (s0 < 0 < s1) or (s1 < 0 < s0):
                f = s0 / (s0 - s1)
                v = (p0 + f * (p1 - p0), n0 + f * (n1 - n0), u0 + f * (u1 - u0))
                poly_b.append(v); poly_a.append(v)
        for poly, tl in ((poly_b, tb), (poly_a, ta)):
            if len(poly) < 3:
                continue
            ids = [vert(*q) for q in poly]
            for k in range(1, len(ids) - 1):
                tl.append([ids[0], ids[k], ids[k + 1]])
    if nP:
        cP, cN, cU = np.array(nP), np.array(nN), np.array(nU)
        if tb:
            out[True].append((cP, cN, cU, np.array(tb)))
        if ta:
            out[False].append((cP, cN, cU, np.array(ta)))
    def m(lst):
        lst = [x for x in lst if len(x[3])]
        if not lst:
            return (np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 2)), np.zeros((0, 3), int))
        mm = merge(lst)
        return subset(*mm, np.ones(len(mm[3]), bool))
    return m(out[True]), m(out[False])

info = {}
# ---------------- wall ----------------
P, N, U, I, imgs, fac = read_glb(os.path.join(SRC, 'BossBattle_Wall.glb'))
x0, x1 = P[:, 0].min(), P[:, 0].max(); y0, y1 = P[:, 1].min(), P[:, 1].max(); z0, z1 = P[:, 2].min(), P[:, 2].max()
Wm, Hm = x1 - x0, y1 - y0
ZFRONT = 0.022                      # the flat wall face
ZBACK = z0                          # back plane
C = P[I].mean(1)
nx = (C[:, 0] - x0) / Wm; ny = (y1 - C[:, 1]) / Hm
Fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
Fn /= np.maximum(np.linalg.norm(Fn, axis=1, keepdims=True), 1e-12)
# door leaf box (groove centre lines): x 0.3868 .. 0.6118, from the top 0.2241 down to the bottom -> cut through the whole wall
LX0, LX1, LY0 = 0.3868, 0.6118, 0.2241
VX0, VX1, VY0, VY1 = 0.6925, 0.836, 0.3837, 0.5603
INSET = 0.004
xl_, xr_, yt_ = x0 + LX0 * Wm, x0 + LX1 * Wm, y1 - LY0 * Hm
M = (P, N, U, I)
A, rest = clip(*M, 0, xl_, True)
B, rest2 = clip(*rest, 0, xr_, True)          # B = between xl and xr (below xr), rest2 = right of xr
leafp, C = clip(*B, 1, yt_, True)             # leaf = below the top line
parts_base = [A, rest2, C]
# louver: clip the part right of the door to the inset vent box, keep what is in front of the cavity back
vx0, vx1 = x0 + (VX0 + INSET) * Wm, x0 + (VX1 - INSET) * Wm
vy1, vy0 = y1 - (VY0 + INSET * Wm / Hm) * Hm, y1 - (VY1 - INSET * Wm / Hm) * Hm   # model y: top / bottom
R = merge([rest2])
o1, r1 = clip(*R, 0, vx0, True)
r2, o2 = clip(*r1, 0, vx1, True)
o3, r3 = clip(*r2, 1, vy0, True)
r4, o4 = clip(*r3, 1, vy1, True)
Cz = r4[0][r4[3]].mean(1)[:, 2]
front = Cz > -0.028
louv = subset(*r4, front)
backv = subset(*r4, ~front)
parts_base = [A, C, o1, o2, o3, o4, backv]
base_m = merge([x for x in parts_base if len(x[3])])
ref = (x0 + Wm / 2, y0, ZBACK)        # wall pivot: width centre, bottom, back plane
def X(v):   # model -> mesh units (UE layout x100 later by the importer)
    return to_ue(np.array([v], float), ref)[0]
uv_frame = U[I[(nx > 0.375) & (nx < 0.381) & (ny > 0.5) & (ny < 0.7) & (Fn[:, 2] > 0.7)]].reshape(-1, 2).mean(0)
xl, xr = x0 + LX0 * Wm, x0 + LX1 * Wm; yt = y1 - LY0 * Hm
# jambs of the hole (in the wall) and the sides of the leaf: planes at the box edges, from the front face to the back plane
def jambs(sign):
    # sign +1: normals into the hole (wall side), -1: out of the leaf
    q = []
    q.append(quad(X((xl, y0, ZFRONT)), X((xl, yt, ZFRONT)), X((xl, yt, ZBACK)), X((xl, y0, ZBACK)), nrm_ue(np.array([[sign, 0, 0]]))[0], uv_frame))
    q.append(quad(X((xr, y0, ZFRONT)), X((xr, yt, ZFRONT)), X((xr, yt, ZBACK)), X((xr, y0, ZBACK)), nrm_ue(np.array([[-sign, 0, 0]]))[0], uv_frame))
    q.append(quad(X((xl, yt, ZFRONT)), X((xr, yt, ZFRONT)), X((xr, yt, ZBACK)), X((xl, yt, ZBACK)), nrm_ue(np.array([[0, -sign, 0]]))[0], uv_frame))
    return q
Pb, Nb, Ub, Ib = base_m
wall = merge([(to_ue(Pb, ref), nrm_ue(Nb), Ub, Ib)] + jambs(1))
write_glb(os.path.join(DST, 'BossWall.glb'), 'BossWall', *wall, imgs, {'base': 4096, 'mr': 2048, 'normal': 2048}, fac)
small = {'base': 64, 'mr': 64, 'normal': 64}
# leaf: pivot = hinge = right edge of the leaf box, front face, bottom
href = (xr, y0, ZFRONT)
Pl, Nl, Ul, Il = leafp
leafparts = [(to_ue(Pl, href), nrm_ue(Nl), Ul, Il)]
for (a, b, c, d) in jambs(-1):
    leafparts.append((a - (to_ue(np.array([href]), ref)[0]), b, c, d))
write_glb(os.path.join(DST, 'BossWall_Leaf.glb'), 'BossWall_Leaf', *merge(leafparts), imgs, small, fac)
# louver: pivot = top edge of the opening, front face, width centre
vref = (x0 + (VX0 + VX1) / 2 * Wm, y1 - VY0 * Hm, ZFRONT)
Pv, Nv, Uv, Iv = louv
write_glb(os.path.join(DST, 'BossWall_Louver.glb'), 'BossWall_Louver', to_ue(Pv, vref), nrm_ue(Nv), Uv, Iv, imgs, small, fac)
# numbers (mesh units = model units; x100 after import)
gap_rows = [0.385, 0.42, 0.461, 0.502, 0.543]          # slat gaps (from the depth raster), from the top
info['wall'] = {'size_xyz': [float(z1 - z0), float(Wm), float(Hm)], 'front_x': float(-(ZFRONT - ZBACK)), 'min_x': float(-(z1 - ZBACK)),
                'faces_base': int(len(Ib)), 'faces_leaf': int(len(Il)), 'faces_louver': int(len(Iv))}
info['hinge'] = X(href).tolist()
info['hole'] = {'y0': float(xl - (x0 + Wm / 2)), 'y1': float(xr - (x0 + Wm / 2)), 'z1': float(yt - y0)}
info['vent'] = {'hinge': X(vref).tolist(), 'bottom_z': float(y1 - VY1 * Hm - y0), 'y0': float(x0 + VX0 * Wm - (x0 + Wm / 2)),
                'y1': float(x0 + VX1 * Wm - (x0 + Wm / 2)), 'cavity_x': float(-(-0.030 - ZBACK)),
                'gaps_z': [float(y1 - g * Hm - y0) for g in gap_rows]}
# ---------------- decks / rail ----------------
for src, dst, sizes in [('BossBattle_StageDeck_1.glb', 'BossDeck_1', {'base': 2048, 'mr': 1024, 'normal': 1024}),
                        ('BossBattle_StageDeck_2.glb', 'BossDeck_2', {'base': 2048, 'mr': 1024, 'normal': 1024}),
                        ('BossBattle_Guardrail.glb', 'BossGuardrail', {'base': 1024, 'mr': 1024, 'normal': 1024})]:
    P, N, U, I, imgs, fac = read_glb(os.path.join(SRC, src))
    mn, mx = P.min(0), P.max(0)
    if dst.startswith('BossDeck'):
        C = P[I].mean(1)
        Fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); Fn /= np.maximum(np.linalg.norm(Fn, axis=1, keepdims=True), 1e-12)
        A = np.linalg.norm(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), axis=1) / 2
        up = Fn[:, 1] > 0.8
        # the top surface: area-weighted median height of upward faces
        o = np.argsort(C[up, 1]); cw = np.cumsum(A[up][o]); top = float(C[up, 1][o][np.searchsorted(cw, cw[-1] / 2)])
        ref = ((mn[0] + mx[0]) / 2, top, (mn[2] + mx[2]) / 2)
        info[dst] = {'size_xyz': [float(mx[2] - mn[2]), float(mx[0] - mn[0]), float(mx[1] - mn[1])], 'top_above': float(mx[1] - top),
                     'below': float(top - mn[1])}
    else:
        ref = ((mn[0] + mx[0]) / 2, mn[1], (mn[2] + mx[2]) / 2)
        info[dst] = {'size_xyz': [float(mx[2] - mn[2]), float(mx[0] - mn[0]), float(mx[1] - mn[1])]}
    write_glb(os.path.join(DST, dst + '.glb'), dst, to_ue(P, ref), nrm_ue(N), U, I, imgs, sizes, fac)
json.dump(info, open(os.path.join(DST, 'boss_glb_prep.json'), 'w'), indent=1)
print(json.dumps(info, indent=1))
