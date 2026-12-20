# fbx_inplace.py - make a Mixamo FBX "In Place" by removing the hips travel (2026-11-18, HANDOFF.md 14-17)
# Use when a Mixamo walk/run was downloaded without "In Place": the clip moves the whole body away and snaps back on loop.
# What it does: on mixamorig:Hips 'Lcl Translation', for each axis in AXES (default X and Z = the floor plane in Mixamo's Y-up),
#   subtracts the straight line from the first key to the last key (keeps the small sway inside the step). Y (up/down bob) is kept.
# Only binary FBX 7.x with uncompressed curve arrays (Mixamo exports are like that); writes a NEW file, the source is not touched.
# How (editor python, or any python 3):
#   py SRC=r'C:/UnrealProjects/Capstone1_Project/Saved/Mixamo/Boss_Walk.fbx'; DST=r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/mixfix/Boss_Walk.fbx'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/fbx_inplace.py',encoding='utf-8').read())
#   then import from that folder: py MIXDIR=r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/mixfix'; REDO=['Boss_Walk']; NAMES=['Boss_Walk']; exec(open(r'.../mixamo_import_boss.py',encoding='utf-8').read())
# 11/18: used for Boss_WindBack (hips travelled -0.517 along Z over 1.667 s -> now loops in place).
import struct, zlib, os
try:
    AXES
except NameError:
    AXES = 'XZ'

def _props(d, off, n):
    out = []
    for _ in range(n):
        t = chr(d[off]); off += 1
        if t == 'Y': v = struct.unpack_from('<h', d, off)[0]; off += 2
        elif t == 'C': v = d[off]; off += 1
        elif t == 'I': v = struct.unpack_from('<i', d, off)[0]; off += 4
        elif t == 'F': v = struct.unpack_from('<f', d, off)[0]; off += 4
        elif t == 'D': v = struct.unpack_from('<d', d, off)[0]; off += 8
        elif t == 'L': v = struct.unpack_from('<q', d, off)[0]; off += 8
        elif t in 'fdlib':
            alen, enc, clen = struct.unpack_from('<III', d, off)
            v = ('ARR', t, alen, enc, off + 12, clen); off += 12 + clen
        elif t in 'SR':
            ln = struct.unpack_from('<I', d, off)[0]; off += 4
            v = d[off:off + ln].decode('utf-8', 'replace') if t == 'S' else None; off += ln
        else:
            raise ValueError('bad prop %r at %d' % (t, off))
        out.append(v)
    return out, off

def _node(d, off, big):
    if big:
        end, npr, plen = struct.unpack_from('<QQQ', d, off); off += 24
    else:
        end, npr, plen = struct.unpack_from('<III', d, off); off += 12
    nl = d[off]; off += 1
    if end == 0:
        return None, off
    name = d[off:off + nl].decode('ascii', 'replace'); off += nl
    props, off = _props(d, off, npr)
    kids = []
    nulls = 25 if big else 13
    while off < end:
        if end - off == nulls and d[off:off + nulls] == b'\0' * nulls:
            break
        k, off = _node(d, off, big)
        if k is None:
            break
        kids.append(k)
    return (name, props, kids), end

def _arr(d, a):
    _, t, alen, enc, start, clen = a
    raw = bytes(d[start:start + clen])
    if enc == 1:
        raw = zlib.decompress(raw)
    fmt = {'f': 'f', 'd': 'd', 'l': 'q', 'i': 'i'}[t]
    return list(struct.unpack('<%d%s' % (alen, fmt), raw)), fmt, enc, start, clen

def fbx_inplace(src, dst, axes='XZ'):
    d = bytearray(open(src, 'rb').read())
    if not d.startswith(b'Kaydara FBX Binary'):
        raise ValueError('not a binary FBX')
    ver = struct.unpack_from('<I', d, 23)[0]
    big = ver >= 7500
    off = 27; top = {}
    while True:
        n, off = _node(d, off, big)
        if n is None:
            break
        top[n[0]] = n
    objs = top['Objects'][2]; conns = top['Connections'][2]
    byid = {c[1][0]: c for c in objs}
    hips = [c for c in objs if c[0] == 'Model' and str(c[1][1]).startswith('mixamorig:Hips')]
    if not hips:
        raise ValueError('no mixamorig:Hips')
    hid = hips[0][1][0]
    cnode = [c[1][1] for c in conns if c[1][0] == 'OP' and c[1][2] == hid and c[1][3] == 'Lcl Translation']
    if not cnode:
        return 'hips translation is not animated - nothing to do'
    report = []
    for c in conns:
        if not (c[1][0] == 'OP' and c[1][2] == cnode[0]):
            continue
        ax = c[1][3][-1]
        if ax not in axes:
            continue
        cur = byid[c[1][1]]
        kv = [k for k in cur[2] if k[0] == 'KeyValueFloat'][0][1][0]
        kt = [k for k in cur[2] if k[0] == 'KeyTime'][0][1][0]
        vals, fmt, enc, start, clen = _arr(d, kv)
        times = _arr(d, kt)[0]
        if enc != 0:
            raise ValueError('compressed curve array - not supported')
        drift = vals[-1] - vals[0]
        t0, t1 = times[0], times[-1]
        new = [v - drift * (t - t0) / (t1 - t0) for v, t in zip(vals, times)]
        d[start:start + clen] = struct.pack('<%d%s' % (len(new), fmt), *new)
        report.append('%s drift %.4f -> 0' % (ax, drift))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(bytes(d))
    return '; '.join(report) or 'no axis changed'

if 'SRC' in globals() and 'DST' in globals():
    _msg = fbx_inplace(SRC, DST, AXES)
    try:
        import unreal
        unreal.log('CLAUDE| INPLACE ' + os.path.basename(SRC) + ' ' + _msg)
    except ImportError:
        print(_msg)
