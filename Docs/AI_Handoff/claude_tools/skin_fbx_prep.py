# skin_fbx_prep.py - make game-ready copies of the modeler's bunny skin FBX files (2026-11-20, HANDOFF 16)
# Same treatment as the game bunny V4 (bunny_rig_final_v2.fbx -> bunny_v4_x37.fbx):
#   * every length x37.75 (bone Lcl Translation, mesh vertices, bind pose + cluster matrices) -> 1 FBX unit = 1 cm in Unreal, bunny ~170 cm
#   * bunny_explorer.fbx was exported with unit 1 cm + Armature/mesh scale 100: that scale is taken out first (matrices / 100,
#     Lcl Scaling 100 -> 1, UnitScaleFactor 1 -> 100) so it ends up exactly like the others
#   * the WindUp_Key mesh (rigid child of Spine2) is removed: the game key is BP_Bunny's WindKey component on KeySocket
#   * embedded textures (Video/Texture objects) are removed from the FBX and written out as PNG files instead
#     (materials are made in Unreal; textures identical to the V3 bunny ones are not written, see tex_map.json)
# Usage: python3 skin_fbx_prep.py <out_dir> <bunny_rig_final_v2.fbx (V3 bunny, for the texture md5 list)> <skin.fbx> [...]
#   11/20: out = <out_dir>/<name>_x37.fbx + tex_<md5>_<texture>.png + prep_report.json; PNGs were renamed T_<Skin>_<Part>.png by hand
#   (HANDOFF 16-2 table) and copied with the FBX to Saved/SkinAssets/fbx_v1 / tex_v1 for import_skins.py
import struct, zlib, os, sys, json, hashlib, math
K = 37.75
def _rd_props(d, off, n):
    out = []
    for _ in range(n):
        t = chr(d[off]); off += 1
        if t == 'Y': out.append(('Y', struct.unpack_from('<h', d, off)[0])); off += 2
        elif t == 'C': out.append(('C', d[off])); off += 1
        elif t == 'I': out.append(('I', struct.unpack_from('<i', d, off)[0])); off += 4
        elif t == 'F': out.append(('F', struct.unpack_from('<f', d, off)[0])); off += 4
        elif t == 'D': out.append(('D', struct.unpack_from('<d', d, off)[0])); off += 8
        elif t == 'L': out.append(('L', struct.unpack_from('<q', d, off)[0])); off += 8
        elif t in 'fdlib':
            alen, enc, clen = struct.unpack_from('<III', d, off); off += 12
            raw = d[off:off + clen]; off += clen
            out.append(('A', t, alen, enc, raw, None))
        elif t in 'SR':
            ln = struct.unpack_from('<I', d, off)[0]; off += 4
            out.append((t, bytes(d[off:off + ln]))); off += ln
        else:
            raise ValueError('bad prop %r' % t)
    return out, off
def _rd_node(d, off, big):
    if big:
        end, npr, plen = struct.unpack_from('<QQQ', d, off); off += 24
    else:
        end, npr, plen = struct.unpack_from('<III', d, off); off += 12
    nl = d[off]; off += 1
    if end == 0:
        return None, off
    name = bytes(d[off:off + nl]); off += nl
    props, off = _rd_props(d, off, npr)
    kids = []; sentinel = False
    nulls = 25 if big else 13
    while off < end:
        if end - off == nulls and d[off:off + nulls] == b'\0' * nulls:
            sentinel = True; off += nulls; break
        k, off = _rd_node(d, off, big)
        kids.append(k)
    return {'name': name, 'props': props, 'kids': kids, 'sentinel': sentinel}, end
def arr_get(p):
    _, t, alen, enc, raw, vals = p
    if vals is not None:
        return vals
    if enc == 1:
        raw = zlib.decompress(raw)
    fmt = {'f': 'f', 'd': 'd', 'l': 'q', 'i': 'i', 'b': 'b'}[t]
    return list(struct.unpack('<%d%s' % (alen, fmt), raw))
def arr_set(node, i, vals):
    p = node['props'][i]
    node['props'][i] = ('A', p[1], len(vals), p[3], None, list(vals))
def _wr_node(out, n, big):
    start = len(out)
    out += b'\0' * (24 if big else 12)
    out.append(len(n['name'])); out += n['name']
    pstart = len(out)
    for p in n['props']:
        t = p[0]
        if t == 'A':
            _, tc, alen, enc, raw, vals = p
            if vals is not None:
                fmt = {'f': 'f', 'd': 'd', 'l': 'q', 'i': 'i', 'b': 'b'}[tc]
                raw = struct.pack('<%d%s' % (len(vals), fmt), *vals)
                if enc == 1:
                    raw = zlib.compress(raw)
                alen = len(vals)
            out += tc.encode() + struct.pack('<III', alen, enc, len(raw)) + raw
        elif t in 'SR':
            out += t.encode() + struct.pack('<I', len(p[1])) + p[1]
        elif t == 'Y': out += b'Y' + struct.pack('<h', p[1])
        elif t == 'C': out += b'C' + bytes([p[1]])
        elif t == 'I': out += b'I' + struct.pack('<i', p[1])
        elif t == 'F': out += b'F' + struct.pack('<f', p[1])
        elif t == 'D': out += b'D' + struct.pack('<d', p[1])
        elif t == 'L': out += b'L' + struct.pack('<q', p[1])
    plen = len(out) - pstart
    for k in n['kids']:
        _wr_node(out, k, big)
    if n['sentinel']:
        out += b'\0' * (25 if big else 13)
    if big:
        struct.pack_into('<QQQ', out, start, len(out), len(n['props']), plen)
    else:
        struct.pack_into('<III', out, start, len(out), len(n['props']), plen)
def read(path):
    d = open(path, 'rb').read()
    ver = struct.unpack_from('<I', d, 23)[0]; big = ver >= 7500
    off = 27; nodes = []
    while True:
        n, off = _rd_node(d, off, big)
        if n is None:
            break
        nodes.append(n)
    return d, ver, big, nodes, off
def write(path, d, ver, big, nodes, null_end):
    out = bytearray(d[:27])
    for n in nodes:
        _wr_node(out, n, big)
    out += b'\0' * (25 if big else 13)
    out += d[null_end:null_end + 16]
    pad = (16 - len(out) % 16) % 16
    if pad == 0:
        pad = 16
    out += b'\0' * (pad + 4)
    out += struct.pack('<I', ver) + b'\0' * 120 + d[-16:]
    open(path, 'wb').write(out)
def kid(n, name):
    for k in n['kids']:
        if k['name'] == name:
            return k
    return None
def sname(p):
    return p[1].split(b'\x00')[0].decode('utf-8', 'replace')
def p70_find(n, key):
    pp = kid(n, b'Properties70')
    if not pp:
        return None
    for p in pp['kids']:
        if sname(p['props'][0]) == key:
            return p
    return None
def fix_matrix(m):
    # m: 16 doubles, FBX row-major with translation at 12..14; remove a x100 scale if present, then lengths x K
    m = list(m)
    sc = math.sqrt(m[0] ** 2 + m[1] ** 2 + m[2] ** 2)
    if sc > 10:
        for i in (0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14):
            m[i] /= 100.0
    for i in (12, 13, 14):
        m[i] *= K
    return m
def prep(src, outdir, v3_md5):
    d, ver, big, nodes, null_end = read(src)
    T = {n['name'].decode(): n for n in nodes}
    rep = {'file': os.path.basename(src), 'removed': [], 'textures': []}
    gs = kid(T['GlobalSettings'], b'Properties70')
    for p in gs['kids']:
        if sname(p['props'][0]) in ('UnitScaleFactor', 'OriginalUnitScaleFactor'):
            old = p['props'][4][1]
            p['props'][4] = ('D', 100.0)
            rep.setdefault('unit', []).append(old)
    objs = T['Objects']
    by_id = {}
    for o in objs['kids']:
        by_id[o['props'][0][1]] = o
    conns = T['Connections']['kids']
    # ids to remove: WindUp_Key model + its geometry/materials used only by it, all Video/Texture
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
    if key_model is not None:
        remove.add(key_model)
        for c in conns:
            if sname(c['props'][0]) == 'OO' and c['props'][2][1] == key_model:
                child = c['props'][1][1]
                if child in by_id and by_id[child]['name'] in (b'Geometry', b'Material'):
                    if users.get(child, set()) <= {key_model}:
                        remove.add(child)
    # export embedded textures (before removal)
    for oid, o in by_id.items():
        if o['name'] == b'Video':
            c = kid(o, b'Content')
            if c and c['props'] and c['props'][0][0] == 'R' and len(c['props'][0][1]) > 0:
                b = c['props'][0][1]
                nm = sname(o['props'][1])
                md5 = hashlib.md5(b).hexdigest()
                rep['textures'].append([nm, md5, len(b), md5 in v3_md5])
                if md5 not in v3_md5:
                    open(os.path.join(outdir, 'tex_' + md5[:10] + '_' + nm), 'wb').write(b)
    # scale everything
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
                vals = arr_get(v['props'][0]); arr_set(v, 0, [x * K for x in vals])
        elif nm == b'Pose':
            for pn in o['kids']:
                if pn['name'] == b'PoseNode':
                    m = kid(pn, b'Matrix'); arr_set(m, 0, fix_matrix(arr_get(m['props'][0])))
        elif nm == b'Deformer' and sname(o['props'][2]) == 'Cluster':
            for key in (b'Transform', b'TransformLink'):
                m = kid(o, key)
                if m:
                    arr_set(m, 0, fix_matrix(arr_get(m['props'][0])))
    # drop removed objects, their connections, pose nodes
    objs['kids'] = [o for o in objs['kids'] if not (o['name'] in (b'Model', b'Geometry', b'Material', b'Video', b'Texture') and o['props'][0][1] in remove)]
    for o in objs['kids']:
        if o['name'] == b'Pose':
            o['kids'] = [pn for pn in o['kids'] if not (pn['name'] == b'PoseNode' and kid(pn, b'Node')['props'][0][1] in remove)]
            nb = kid(o, b'NbPoseNodes')
            if nb:
                nb['props'][0] = ('I', sum(1 for pn in o['kids'] if pn['name'] == b'PoseNode'))
    T['Connections']['kids'] = [c for c in conns if c['props'][1][1] not in remove and c['props'][2][1] not in remove]
    rep['removed'] = sorted(set(sname(by_id[i]['props'][1]) + ':' + by_id[i]['name'].decode() for i in remove))
    # Definitions counts are informational for the SDK; update Video/Texture/Model/Geometry/Material counts
    defs = T.get('Definitions')
    if defs:
        counts = {}
        for o in objs['kids']:
            counts[o['name']] = counts.get(o['name'], 0) + 1
        for ot in defs['kids']:
            if ot['name'] == b'ObjectType':
                tn = ot['props'][0][1]
                c = kid(ot, b'Count')
                if c and tn in counts:
                    c['props'][0] = ('I', counts[tn])
                elif c and tn in (b'Video', b'Texture'):
                    c['props'][0] = ('I', 0)
        tot = kid(defs, b'Count')
    base = os.path.splitext(os.path.basename(src))[0]
    dst = os.path.join(outdir, base + '_x37.fbx')
    write(dst, d, ver, big, nodes, null_end)
    rep['out'] = dst; rep['out_mb'] = round(os.path.getsize(dst) / 1048576, 2)
    return rep
if __name__ == '__main__':
    outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True)
    # md5 of the V3 bunny textures (embedded in bunny_rig_final_v2.fbx; V3 Unreal textures were made from the same images)
    v3 = {}
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    d0, ver0, big0, nodes0, _ = read(sys.argv[2])
    for n in nodes0:
        if n['name'] == b'Objects':
            for o in n['kids']:
                if o['name'] == b'Video':
                    c = kid(o, b'Content')
                    if c and c['props'][0][0] == 'R' and c['props'][0][1]:
                        v3[hashlib.md5(c['props'][0][1]).hexdigest()] = sname(o['props'][1])
    reps = []
    for src in sys.argv[3:]:
        r = prep(src, outdir, v3)
        reps.append(r)
        print(json.dumps({k: v for k, v in r.items() if k != 'textures'}, ensure_ascii=False))
        for t in r['textures']:
            print('   tex', t[0], t[1][:10], t[2], 'V3:' + v3.get(t[1], '-'))
    json.dump({'v3': v3, 'reports': reps}, open(os.path.join(outdir, 'prep_report.json'), 'w'), indent=1)
