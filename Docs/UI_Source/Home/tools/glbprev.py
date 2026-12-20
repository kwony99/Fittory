# glbprev.py - quick numpy splat preview of a single-mesh GLB (front / 3-4 / top views)
import json, struct, io, sys, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
def load(fn):
    d = open(fn, 'rb').read()
    clen, _ = struct.unpack('<II', d[12:20]); j = json.loads(d[20:20 + clen])
    off = 20 + clen; blen, _ = struct.unpack('<II', d[off:off + 8]); b = d[off + 8:off + 8 + blen]
    def acc(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
        o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        arr = np.frombuffer(b, dtype=dt, count=a['count'] * n, offset=o)
        return arr.reshape(a['count'], n) if n > 1 else arr
    p = j['meshes'][0]['primitives'][0]
    pos = acc(p['attributes']['POSITION']).astype(np.float64)
    uv = acc(p['attributes']['TEXCOORD_0']).astype(np.float64)
    idx = acc(p['indices']).astype(np.int64).reshape(-1, 3)
    im = j['images'][j['textures'][j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
    bv = j['bufferViews'][im['bufferView']]
    tex = Image.open(io.BytesIO(b[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])).convert('RGB').resize((1024, 1024))
    return pos, uv, idx, np.asarray(tex)
def render(pos, uv, idx, tex, yaw, pitch, W=640, H=640):
    c = (pos.min(0) + pos.max(0)) / 2; P = pos - c
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); cp, sp = np.cos(np.radians(pitch)), np.sin(np.radians(pitch))
    R1 = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); R2 = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Q = P @ R1.T @ R2.T
    tri = Q[idx]; cen = tri.mean(1); tuv = uv[idx].mean(1)
    # also sample vertices + edge midpoints to fill holes
    pts = np.concatenate([cen, Q, (tri[:, 0] + tri[:, 1]) / 2, (tri[:, 1] + tri[:, 2]) / 2, (tri[:, 0] + tri[:, 2]) / 2])
    uvs = np.concatenate([tuv, uv, (uv[idx][:, 0] + uv[idx][:, 1]) / 2, (uv[idx][:, 1] + uv[idx][:, 2]) / 2, (uv[idx][:, 0] + uv[idx][:, 2]) / 2])
    s = 0.95 * min(W, H) / (2 * np.abs(Q[:, :2]).max())
    x = (W / 2 + pts[:, 0] * s).astype(int); y = (H / 2 - pts[:, 1] * s).astype(int); z = pts[:, 2]
    tu = np.clip((uvs[:, 0] % 1) * 1023, 0, 1023).astype(int); tv = np.clip((uvs[:, 1] % 1) * 1023, 0, 1023).astype(int)
    col = tex[tv, tu]
    img = np.full((H, W, 3), 40, np.uint8); zb = np.full((H, W), -1e9)
    order = np.argsort(z)
    for dx in (0, 1):
        for dy in (0, 1):
            xx = np.clip(x[order] + dx, 0, W - 1); yy = np.clip(y[order] + dy, 0, H - 1)
            img[yy, xx] = col[order]  # later (nearer, larger z) overwrite
    return Image.fromarray(img)
if __name__ == '__main__':
    fn, out = sys.argv[1], sys.argv[2]
    pos, uv, idx, tex = load(fn)
    views = [render(pos, uv, idx, tex, 0, 0), render(pos, uv, idx, tex, 35, 15), render(pos, uv, idx, tex, 0, 89)]
    sheet = Image.new('RGB', (640 * 3, 640))
    for i, v in enumerate(views):
        sheet.paste(v, (640 * i, 0))
    sheet.resize((960, 320)).save(out, quality=85)
    print(fn, 'bbox', pos.min(0).round(3), pos.max(0).round(3), 'tris', len(idx))
