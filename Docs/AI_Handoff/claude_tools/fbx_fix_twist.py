# fbx_fix_twist.py - smooth over sudden leg/arm flips in a Mixamo FBX (2026-11-18, HANDOFF.md 14-17)
# Why: Mixamo's bake for BUNNY_FOR_MIXAMO can make a limb bone jump for 2-3 frames (Boss_WindBack: RightLeg spins ~170 deg per frame
#   at frames 10-12 and the knee swings sideways ~85 deg and back). On the game bunny (retargeted _V3) the right leg folds up to the hip
#   for one frame (leg length 0.68 -> 0.21 -> 0.86) = a visible pop.
# What it does, for every animated bone (parents first):
#   1) samples the bone's local rotation (PreRotation x Lcl Rotation) at 30 fps; a "flip" = in one frame a step > FLIP_DEG (default 100 deg)
#      or a turn around the bone's own length axis (+Y, twist) > TWIST_DEG (default 45 deg). Clean Mixamo motion stays under 30 deg of twist
#      per frame (11/18 check of 14 files); the broken frames are 53-178 deg.
#   2) window = 1 frame before the first flip frame .. 2 frames after the last one; inside it the bone AND all its children
#      (shin -> foot -> toe) get a smooth blend (slerp) of their own rotation from the window start to the window end.
#      Keys outside the window are not touched.
#   Bones whose X/Y/Z keys have different times, or with a RotationOrder other than XYZ, are skipped (reported).
# Binary FBX 7.x only (Mixamo). Writes a NEW file (whole file re-written, compressed curve arrays are fine); the source is not touched.
# How (editor python, or any python 3):
#   py SRC=r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/mixfix/Boss_WindBack.fbx'; DST=r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/mixfix2/Boss_WindBack.fbx'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/fbx_fix_twist.py',encoding='utf-8').read())
#   check only (no file written): py SRC=r'...'; DST=None; exec(...)
#   extra windows by hand (frames that look bad on the game bunny, from anim_check.py): py ...; FORCE={'LeftUpLeg': [(16, 23)]}; exec(...)
#     -> that bone and all its children are blended from the window start pose to the window end pose
#     a window with start > end, e.g. (27, 3), goes over the loop seam of a looping clip (frames 28..last and 0..2)
#   knee limit (for poses where BUNNY_FOR_MIXAMO's very short shin is folded 160-180 deg onto the thigh): py ...; KNEE={'LeftLeg': 140.0}; exec(...)
#     -> keys where that knee bends more than the limit are turned back to the limit, always to the same side (the clip's usual
#        bend direction), and the knee's twist (turn around the shin) is moved to the foot (foot keeps the same world turn).
#        Why: the retargeter (FK chain, Interpolated) blends thigh and shin rotations for the game bunny's calf; when they are
#        ~180 deg apart (bend + twist) the shortest blend jumps from one side to the other = the game bunny's knee pops every few
#        frames (Boss_WindLean frames 3-38 and 73, 11/18). Done BEFORE the flip search, so the flip search sees the new knee.
#   then import from the DST folder with mixamo_import_boss.py (MIXDIR=...; REDO=[name]; NAMES=[name])
# Result: log 'CLAUDE| TWIST' (per bone: flip frames, window, max step per frame before -> after, for the bone and its children)
import struct, zlib, os, math
try:
    FLIP_DEG
except NameError:
    FLIP_DEG = 100.0
try:
    TWIST_DEG
except NameError:
    TWIST_DEG = 45.0
TPS = 46186158000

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

# ---- full re-write of the FBX (every byte copied, only the changed curve arrays replaced; offsets + footer padding redone,
#      so zlib-compressed arrays can change size). A re-write with no changes gives the same bytes (checked on 14 Mixamo files).

def _read_full(d, off, big):
    start = off
    if big:
        end, npr, plen = struct.unpack_from('<QQQ', d, off); off += 24
    else:
        end, npr, plen = struct.unpack_from('<III', d, off); off += 12
    nl = d[off]; off += 1
    if end == 0:
        return None, off
    name = bytes(d[off:off + nl]); off += nl
    props = []
    for _ in range(npr):
        t = chr(d[off])
        if t in 'fdlib':
            alen, enc, clen = struct.unpack_from('<III', d, off + 1)
            props.append(('A', t, alen, enc, off + 13, clen))
            off += 13 + clen
        else:
            s = off; off += 1
            if t == 'Y': off += 2
            elif t == 'C': off += 1
            elif t in 'IF': off += 4
            elif t in 'DL': off += 8
            elif t in 'SR': off += 4 + struct.unpack_from('<I', d, off)[0]
            else: raise ValueError('bad prop %r at %d' % (t, s))
            props.append(('R', bytes(d[s:off])))
    kids = []; sentinel = False
    nulls = 25 if big else 13
    while off < end:
        if end - off == nulls and d[off:off + nulls] == b'\0' * nulls:
            sentinel = True; off += nulls
            break
        k, off = _read_full(d, off, big)
        if k is None:
            raise ValueError('unexpected null record at %d' % off)
        kids.append(k)
    if off != end:
        raise ValueError('node %r size mismatch %d != %d' % (name, off, end))
    return {'name': name, 'props': props, 'kids': kids, 'sentinel': sentinel}, end

def _write_full(out, node, d, big, repl):
    start = len(out)
    out += b'\0' * (24 if big else 12)
    out.append(len(node['name'])); out += node['name']
    pstart = len(out)
    for p in node['props']:
        if p[0] == 'R':
            out += p[1]
            continue
        _, t, alen, enc, dstart, clen = p
        if dstart in repl:
            vals, fmt = repl[dstart]
            raw = struct.pack('<%d%s' % (len(vals), fmt), *vals)
            if enc == 1:
                raw = zlib.compress(raw)
            out += t.encode('ascii') + struct.pack('<III', len(vals), enc, len(raw)) + raw
        else:
            out += t.encode('ascii') + struct.pack('<III', alen, enc, clen) + d[dstart:dstart + clen]
    plen = len(out) - pstart
    for k in node['kids']:
        _write_full(out, k, d, big, repl)
    if node['sentinel']:
        out += b'\0' * (25 if big else 13)
    if big:
        struct.pack_into('<QQQ', out, start, len(out), len(node['props']), plen)
    else:
        struct.pack_into('<III', out, start, len(out), len(node['props']), plen)

def _rewrite(d, repl):
    # d: original file bytes; repl: {array data start offset: (values, fmt)}
    ver = struct.unpack_from('<I', d, 23)[0]
    big = ver >= 7500
    off = 27; nodes = []
    while True:
        n, off = _read_full(d, off, big)
        if n is None:
            break
        nodes.append(n)
    null_end = off
    out = bytearray(d[:27])
    for n in nodes:
        _write_full(out, n, d, big, repl)
    out += b'\0' * (25 if big else 13)
    out += d[null_end:null_end + 16]                 # footer id, as in the source
    pad = (16 - len(out) % 16) % 16                  # FBX SDK layout: pad to 16, then 4 zero bytes, then the version
    if pad == 0:
        pad = 16
    out += b'\0' * (pad + 4)
    out += struct.pack('<I', ver) + b'\0' * 120 + d[-16:]
    return bytes(out)

# ---- quaternion helpers (w, x, y, z) ----
def qmul(a, b):
    w1, x1, y1, z1 = a; w2, x2, y2, z2 = b
    return (w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2)

def qinv(q):
    return (q[0], -q[1], -q[2], -q[3])

def qaxis(ax, deg):
    h = math.radians(deg) / 2.0
    s = math.sin(h)
    return (math.cos(h), s if ax == 'X' else 0.0, s if ax == 'Y' else 0.0, s if ax == 'Z' else 0.0)

def qeuler(x, y, z):
    # FBX eEulerXYZ: X first, then Y, then Z  (R = Rz * Ry * Rx)
    return qmul(qaxis('Z', z), qmul(qaxis('Y', y), qaxis('X', x)))

def qangle(a, b):
    d = abs(sum(p * q for p, q in zip(a, b)))
    return math.degrees(2.0 * math.acos(min(1.0, d)))

def qrot(q, v):
    p = qmul(qmul(q, (0.0, v[0], v[1], v[2])), qinv(q))
    return p[1:]

def vangle(a, b):
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(x * x for x in b))
    return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)) / (na * nb)))))

def to_euler(q, prev):
    w, x, y, z = q
    m00 = 1 - 2 * (y * y + z * z); m10 = 2 * (x * y + w * z); m20 = 2 * (x * z - w * y)
    m21 = 2 * (y * z + w * x); m22 = 1 - 2 * (x * x + y * y)
    ey = math.degrees(math.asin(max(-1.0, min(1.0, -m20))))
    ex = math.degrees(math.atan2(m21, m22))
    ez = math.degrees(math.atan2(m10, m00))
    best = None
    for c in ((ex, ey, ez), (ex + 180.0, 180.0 - ey, ez + 180.0)):
        c = [v + 360.0 * round((p - v) / 360.0) for v, p in zip(c, prev)]
        dist = sum((v - p) ** 2 for v, p in zip(c, prev))
        if best is None or dist < best[0]:
            best = (dist, c)
    return best[1]

def _interp(ts, vs, t):
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    lo, hi = 0, len(ts) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ts[mid] <= t:
            lo = mid
        else:
            hi = mid
    a = (t - ts[lo]) / (ts[hi] - ts[lo])
    return vs[lo] + (vs[hi] - vs[lo]) * a

def fbx_fix_twist(src, dst=None, flip_deg=100.0, twist_deg=45.0, force=None, knee=None):
    d = bytearray(open(src, 'rb').read())
    if not d.startswith(b'Kaydara FBX Binary'):
        raise ValueError('not a binary FBX')
    big = struct.unpack_from('<I', d, 23)[0] >= 7500
    off = 27; top = {}
    while True:
        n, off = _node(d, off, big)
        if n is None:
            break
        top[n[0]] = n
    objs = top['Objects'][2]; conns = top['Connections'][2]
    byid = {c[1][0]: c for c in objs if c[1] and isinstance(c[1][0], int)}
    models = {}
    for c in objs:
        if c[0] != 'Model':
            continue
        m = {'name': str(c[1][1]).split('\x00')[0], 'pre': (0.0, 0.0, 0.0), 'order': 0, 't': (0.0, 0.0, 0.0), 'parent': None, 'kids': [], 'rot': None}
        for p in ([k for k in c[2] if k[0] == 'Properties70'] or [('', [], [])])[0][2]:
            if p[1][0] == 'PreRotation':
                m['pre'] = tuple(p[1][4:7])
            elif p[1][0] == 'RotationOrder':
                m['order'] = p[1][4]
            elif p[1][0] == 'Lcl Translation':
                m['t'] = tuple(p[1][4:7])
        models[c[1][0]] = m
    for c in conns:
        p = c[1]
        if p[0] == 'OO' and p[1] in models and p[2] in models:
            models[p[1]]['parent'] = p[2]
            models[p[2]]['kids'].append(p[1])
    # rotation curves: model <- curve node ('Lcl Rotation') <- curves ('d|X' ...)
    cn_of = {}
    for c in conns:
        p = c[1]
        if p[0] == 'OP' and p[2] in models and p[3] == 'Lcl Rotation':
            cn_of[p[1]] = p[2]
    for c in conns:
        p = c[1]
        if p[0] == 'OP' and p[2] in cn_of and p[1] in byid and byid[p[1]][0] == 'AnimationCurve':
            cur = byid[p[1]]
            kv = [k for k in cur[2] if k[0] == 'KeyValueFloat'][0][1][0]
            kt = [k for k in cur[2] if k[0] == 'KeyTime'][0][1][0]
            vals, fmt, enc, start, clen = _arr(d, kv)
            times = [t / TPS for t in _arr(d, kt)[0]]
            m = models[cn_of[p[2]]]
            if m['rot'] is None:
                m['rot'] = {}
            m['rot'][p[3][-1]] = {'t': times, 'v': vals, 'fmt': fmt, 'enc': enc, 'start': start, 'clen': clen}
    def q_at(m, t):
        r = m['rot']
        e = [(_interp(r[a]['t'], r[a]['v'], t) if r and a in r else 0.0) for a in 'XYZ']
        return qmul(qeuler(*m['pre']), qeuler(*e))
    def frame_steps(m, nf):
        # per frame: total turn, and the part around the bone's own +Y axis (twist)
        qs = [q_at(m, k / 30.0) for k in range(nf + 1)]
        tot = []; tw = []
        for k in range(nf):
            r = qmul(qinv(qs[k]), qs[k + 1])
            if r[0] < 0:
                r = tuple(-v for v in r)
            tot.append(math.degrees(2.0 * math.acos(min(1.0, r[0]))))
            tw.append(abs(math.degrees(2.0 * math.atan2(r[2], r[0]))))
        return tot, tw
    # length of the clip from the keys
    t_end = max(max(ch['t'][-1] for ch in m['rot'].values()) for m in models.values() if m['rot'])
    nf = int(round(t_end * 30.0))
    # parents first
    order = []
    def walk(i):
        order.append(i)
        for k in models[i]['kids']:
            walk(k)
    for i, m in models.items():
        if m['parent'] is None:
            walk(i)
    report = []; changed = False
    def slerp(p, q, u):
        dd = sum(x * y for x, y in zip(p, q))
        if dd < 0:
            q = tuple(-x for x in q); dd = -dd
        if dd > 0.9995:
            r = tuple(x + (y - x) * u for x, y in zip(p, q))
        else:
            th = math.acos(dd); s = math.sin(th)
            r = tuple((math.sin((1 - u) * th) * x + math.sin(u * th) * y) / s for x, y in zip(p, q))
        n = math.sqrt(sum(x * x for x in r))
        return tuple(x / n for x in r)
    def descendants(i):
        out = []
        for k in models[i]['kids']:
            out.append(k)
            out.extend(descendants(k))
        return out
    def blend(mm, ta, tb):
        rr = mm['rot']
        pre = qeuler(*mm['pre'])
        qa = q_at(mm, ta); qb = q_at(mm, tb)
        kts = rr['X']['t']
        newv = {'X': list(rr['X']['v']), 'Y': list(rr['Y']['v']), 'Z': list(rr['Z']['v'])}
        prev = None
        for j, t in enumerate(kts):
            if t <= ta:
                prev = [newv['X'][j], newv['Y'][j], newv['Z'][j]]
                continue
            if t >= tb:
                break   # after the window: keys untouched
            q = slerp(qa, qb, (t - ta) / (tb - ta))
            e = to_euler(qmul(qinv(pre), q), prev if prev is not None else [rr['X']['v'][j], rr['Y']['v'][j], rr['Z']['v'][j]])
            newv['X'][j], newv['Y'][j], newv['Z'][j] = e
            prev = e
        for ax in 'XYZ':
            rr[ax]['v'] = newv[ax]
            rr[ax]['dirty'] = True
    def worst(k):
        s, w = frame_steps(models[k], nf)
        return '%.0f/%.0f' % (max(s), max(w))
    def blend_wrap(mm, fa, fb):
        # loop seam window (fa > fb): frames fa+1 .. last and 0 .. fb-1 blend from the pose at fa to the pose at fb of the next loop
        rr = mm['rot']
        pre = qeuler(*mm['pre'])
        qa = q_at(mm, fa / 30.0); qb = q_at(mm, fb / 30.0)
        span = float(fb + nf - fa)
        kts = rr['X']['t']
        newv = {'X': list(rr['X']['v']), 'Y': list(rr['Y']['v']), 'Z': list(rr['Z']['v'])}
        prev = None
        for j, t in enumerate(kts):
            f = t * 30.0
            if f > fa + 1e-6:
                u = (f - fa) / span
            elif f < fb - 1e-6:
                u = (f + nf - fa) / span
            else:
                prev = [newv['X'][j], newv['Y'][j], newv['Z'][j]]
                continue
            q = slerp(qa, qb, u)
            e = to_euler(qmul(qinv(pre), q), prev if prev is not None else [rr['X']['v'][j], rr['Y']['v'][j], rr['Z']['v'][j]])
            newv['X'][j], newv['Y'][j], newv['Z'][j] = e
            prev = e
        for ax in 'XYZ':
            rr[ax]['v'] = newv[ax]
            rr[ax]['dirty'] = True
    def ok_curves(mm):
        r = mm['rot']
        return r and len(r) == 3 and r['X']['t'] == r['Y']['t'] == r['Z']['t'] and mm['order'] in (0, None)
    # knee limit first (see the header): {'LeftLeg': 140.0, ...}
    def vsub(a, b): return tuple(x - y for x, y in zip(a, b))
    def vdot(a, b): return sum(x * y for x, y in zip(a, b))
    def vcross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    def vlen(a): return math.sqrt(vdot(a, a))
    def vunit(a):
        n = vlen(a)
        return tuple(x / n for x in a) if n > 1e-12 else (0.0, 0.0, 0.0)
    def vturn(v, n, deg):
        # v turned about the unit axis n by deg (Rodrigues)
        c = math.cos(math.radians(deg)); s = math.sin(math.radians(deg)); k = vdot(n, v) * (1.0 - c); nx = vcross(n, v)
        return tuple(v[i] * c + nx[i] * s + n[i] * k for i in range(3))
    def qfromto(a, b):
        ax = vcross(a, b); ang = vangle(a, b)
        if vlen(ax) < 1e-12 or ang < 1e-9:
            return (1.0, 0.0, 0.0, 0.0)
        ax = vunit(ax); h = math.radians(ang) / 2.0
        return (math.cos(h), ax[0] * math.sin(h), ax[1] * math.sin(h), ax[2] * math.sin(h))
    for bname, limit in (knee or {}).items():
        hit = [i for i, m in models.items() if m['name'] in (bname, 'mixamorig:' + bname)]
        if not hit:
            report.append('%s not found (knee limit skipped)' % bname)
            continue
        mm = models[hit[0]]
        fm = models[mm['kids'][0]] if mm['kids'] else None   # the foot
        if fm is None or not ok_curves(mm) or not ok_curves(fm):
            report.append('%s knee limit SKIPPED (no foot bone, or keys/rotation order not usable)' % bname)
            continue
        v = vunit(fm['t'])            # shin direction in the knee's own space
        up = vunit(mm['t'])           # thigh direction (knee position in the thigh's space)
        pre_k = qeuler(*mm['pre']); pre_f = qeuler(*fm['pre'])
        kts = mm['rot']['X']['t']; fts = fm['rot']['X']['t']
        ref = (0.0, 0.0, 0.0)
        for t in kts:
            dv = qrot(q_at(mm, t), fm['t']); bb = vangle(up, dv)
            if 20.0 <= bb <= 150.0:
                w = math.sin(math.radians(bb)); n = vunit(vcross(up, dv))
                ref = tuple(ref[i] + n[i] * w for i in range(3))
        if vlen(ref) < 1e-9:
            report.append('%s knee limit SKIPPED (no clear bend direction in the clip)' % bname)
            continue
        ref = vunit(ref)
        def solve(t):
            # -> new knee rotation (a pure swing v -> clamped shin direction, no twist) and the twist T that moves to the foot
            q = q_at(mm, t)
            dv = qrot(q, fm['t']); bb = vangle(up, dv); ax = vcross(up, dv)
            dt = dv
            if bb > limit:
                n = vunit(ax) if vlen(ax) > 1e-9 else ref
                s = min(1.0, max(0.0, (180.0 - bb) / max(1e-6, 180.0 - limit))) if vdot(n, ref) > 0 else 0.0
                n = vunit(tuple(n[i] * s + ref[i] * (1.0 - s) for i in range(3)))
                dt = vturn(up, n, limit)
            kn = qfromto(v, dt)
            tw = qmul(qinv(kn), qmul(qfromto(dv, dt), q))   # turns v onto itself = twist about the shin
            return kn, tw, bb, vangle(up, dt), q
        out_k = {'X': [], 'Y': [], 'Z': []}; prev = None; bmax = 0.0; bmax2 = 0.0; tot1 = 0.0; tot2 = 0.0
        for j, t in enumerate(kts):
            kn, tw, bb, b2, q = solve(t)
            e = to_euler(qmul(qinv(pre_k), kn), prev if prev is not None else [mm['rot'][c]['v'][j] for c in 'XYZ'])
            for c, x in zip('XYZ', e):
                out_k[c].append(x)
            prev = e; bmax = max(bmax, bb); bmax2 = max(bmax2, b2)
            tot1 = max(tot1, math.degrees(2.0 * math.acos(min(1.0, abs(q[0]))))); tot2 = max(tot2, math.degrees(2.0 * math.acos(min(1.0, abs(kn[0])))))
        out_f = {'X': [], 'Y': [], 'Z': []}; prev = None; twmax = 0.0
        for j, t in enumerate(fts):
            kn, tw, bb, b2, q = solve(t)
            nf_ = qmul(tw, q_at(fm, t))
            e = to_euler(qmul(qinv(pre_f), nf_), prev if prev is not None else [fm['rot'][c]['v'][j] for c in 'XYZ'])
            for c, x in zip('XYZ', e):
                out_f[c].append(x)
            prev = e; twmax = max(twmax, math.degrees(2.0 * math.acos(min(1.0, abs(tw[0])))))
        for bone, vals in ((mm, out_k), (fm, out_f)):
            for c in 'XYZ':
                bone['rot'][c]['v'] = vals[c]
                bone['rot'][c]['dirty'] = True
        changed = True
        report.append('%s knee limit %.0f: bend max %.0f -> %.0f, knee turn incl. twist max %.0f -> %.0f (twist up to %.0f moved to %s)' % (
            bname, limit, bmax, bmax2, tot1, tot2, twmax, fm['name'].replace('mixamorig:', '')))
    for i in order:
        m = models[i]
        if not m['rot'] or len(m['rot']) != 3:
            continue
        steps, twists = frame_steps(m, nf)
        flips = [k for k in range(nf) if steps[k] > flip_deg or twists[k] > twist_deg]
        if not flips:
            continue
        name = m['name'].replace('mixamorig:', '')
        groups = [[flips[0]]]
        for k in flips[1:]:
            if k - groups[-1][-1] <= 2:
                groups[-1].append(k)
            else:
                groups.append([k])
        chain = [i] + [k for k in descendants(i) if models[k]['rot']]
        bad = [models[k]['name'] for k in chain if not ok_curves(models[k])]
        if bad:
            report.append('%s flip frames %s SKIPPED (keys/rotation order not usable on %s)' % (name, flips, bad))
            continue
        before = [worst(k) for k in chain]
        wins = []
        for g in groups:
            fa = max(0, g[0] - 1); fb = min(nf, g[-1] + 2)
            wins.append('%d-%d' % (fa, fb))
            for k in chain:
                blend(models[k], fa / 30.0, fb / 30.0)
        after = [worst(k) for k in chain]
        changed = True
        report.append('%s flip frames %s window %s, max turn/twist per frame (%s) %s -> %s' % (
            name, flips, ','.join(wins), ' '.join(models[k]['name'].replace('mixamorig:', '') for k in chain), before, after))
    # windows given by hand (frames seen bad on the game bunny, e.g. by anim_check.py): {'LeftUpLeg': [(16, 23)], ...}
    for bname, wins in (force or {}).items():
        hit = [i for i, m in models.items() if m['name'] in (bname, 'mixamorig:' + bname)]
        if not hit:
            report.append('%s not found (forced window skipped)' % bname)
            continue
        i = hit[0]
        chain = [i] + [k for k in descendants(i) if models[k]['rot']]
        bad = [models[k]['name'] for k in chain if not ok_curves(models[k])]
        if bad:
            report.append('%s forced window SKIPPED (keys/rotation order not usable on %s)' % (bname, bad))
            continue
        before = [worst(k) for k in chain]
        for fa, fb in wins:
            for k in chain:
                if fa > fb:
                    blend_wrap(models[k], fa, fb)
                else:
                    blend(models[k], max(0, fa) / 30.0, min(nf, fb) / 30.0)
        after = [worst(k) for k in chain]
        changed = True
        report.append('%s forced window %s, max turn/twist per frame (%s) %s -> %s' % (
            bname, ','.join('%d-%d' % w for w in wins), ' '.join(models[k]['name'].replace('mixamorig:', '') for k in chain), before, after))
    if changed and dst:
        repl = {}
        for m in models.values():
            for ch in (m['rot'] or {}).values():
                if ch.get('dirty'):
                    repl[ch['start']] = (ch['v'], ch['fmt'])
        out = _rewrite(bytes(d), repl)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(out)
    return '; '.join(report) or 'no flip found'

if 'SRC' in globals():
    _msg = fbx_fix_twist(SRC, globals().get('DST'), FLIP_DEG, TWIST_DEG, globals().get('FORCE'), globals().get('KNEE'))
    try:
        import unreal
        unreal.log('CLAUDE| TWIST ' + os.path.basename(SRC) + ' ' + _msg)
    except ImportError:
        print(_msg)
