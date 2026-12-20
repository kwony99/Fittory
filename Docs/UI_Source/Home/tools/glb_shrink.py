# glb_shrink.py - rewrite a single-mesh GLB: resize embedded JPEG textures, put the pivot at the bottom centre,
# optionally rotate it flat (floor). Usage: glb_shrink.py in.glb out.glb base mr normal [flat]
import json, struct, io, sys, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src, dst, s_base, s_mr, s_n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
flat = len(sys.argv) > 6 and sys.argv[6] == 'flat'
d = open(src, 'rb').read()
clen, _ = struct.unpack('<II', d[12:20]); j = json.loads(d[20:20 + clen])
off = 20 + clen; blen, _ = struct.unpack('<II', d[off:off + 8]); B = d[off + 8:off + 8 + blen]
bvs = j['bufferViews']
def view_bytes(i):
    bv = bvs[i]; o = bv.get('byteOffset', 0); return bytearray(B[o:o + bv['byteLength']])
data = [view_bytes(i) for i in range(len(bvs))]
mat = j['materials'][0]; pbr = mat['pbrMetallicRoughness']
size_for = {}
size_for[j['textures'][pbr['baseColorTexture']['index']]['source']] = s_base
size_for[j['textures'][pbr['metallicRoughnessTexture']['index']]['source']] = s_mr
if 'normalTexture' in mat:
    size_for[j['textures'][mat['normalTexture']['index']]['source']] = s_n
for ii, im in enumerate(j['images']):
    i = im['bufferView']
    img = Image.open(io.BytesIO(bytes(data[i]))).convert('RGB')
    s = size_for.get(ii, 1024)
    if img.size[0] > s:
        img = img.resize((s, s), Image.LANCZOS)
    buf = io.BytesIO(); img.save(buf, 'JPEG', quality=90, optimize=True)
    data[i] = bytearray(buf.getvalue())
    im['mimeType'] = 'image/jpeg'
prim = j['meshes'][0]['primitives'][0]
pa = j['accessors'][prim['attributes']['POSITION']]; na = j['accessors'][prim['attributes']['NORMAL']]
assert pa.get('byteOffset', 0) == 0 and na.get('byteOffset', 0) == 0
P = np.frombuffer(bytes(data[pa['bufferView']]), np.float32).reshape(-1, 3).astype(np.float64)
N = np.frombuffer(bytes(data[na['bufferView']]), np.float32).reshape(-1, 3).astype(np.float64)
if flat:
    c = P.mean(0); u, s, vt = np.linalg.svd((P - c)[::5], full_matrices=False); n = vt[2]
    if (N.mean(0) @ n) < 0:
        n = -n
    # rotation taking n to +Y (Rodrigues)
    up = np.array([0.0, 1.0, 0.0]); v = np.cross(n, up); s_ = np.linalg.norm(v); c_ = n @ up
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    R = np.eye(3) + K + K @ K * ((1 - c_) / (s_ ** 2)) if s_ > 1e-9 else np.eye(3)
    P = P @ R.T; N = N @ R.T
    print('flat: normal', n.round(3), 'angle', round(float(np.degrees(np.arccos(c_))), 2))
mn, mx = P.min(0), P.max(0)
shift = np.array([-(mn[0] + mx[0]) / 2, -mn[1], -(mn[2] + mx[2]) / 2])
P = P + shift
data[pa['bufferView']] = bytearray(P.astype(np.float32).tobytes()); data[na['bufferView']] = bytearray(N.astype(np.float32).tobytes())
pa['min'] = [float(x) for x in P.min(0)]; pa['max'] = [float(x) for x in P.max(0)]
out = bytearray()
for i, bv in enumerate(bvs):
    while len(out) % 4:
        out += b'\x00'
    bv['byteOffset'] = len(out); bv['byteLength'] = len(data[i]); out += data[i]
while len(out) % 4:
    out += b'\x00'
j['buffers'] = [{'byteLength': len(out)}]
js = json.dumps(j, separators=(',', ':')).encode()
while len(js) % 4:
    js += b' '
glb = struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
open(dst, 'wb').write(glb)
print(dst, len(glb), 'bbox', [round(x, 3) for x in pa['min']], [round(x, 3) for x in pa['max']])
