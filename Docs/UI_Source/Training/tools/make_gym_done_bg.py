# T_Gym_DoneBg - the gym behind the 3D bunny on the 훈련 완료 screen (mockup n08, 2026-11-24, phase 6, HANDOFF 18-7)
# Run from a work folder holding n08_complete.png (Docs/UI_Source/Home/mockups_v2/) and an empty x/ folder:
#   python3 make_gym_done_bg.py  ->  T_Gym_DoneBg.png (1920x1080), x/gym_done_bg_1672.png, x/done_fill_mask.npy
#   python3 check_done_bg.py T_Gym_DoneBg.png x/done_fill_mask.npy  ->  CHECK PASS / FAIL
# n08 = the 훈련 완료 panel (right) over the gym, the cheering mockup bunny on the orange ring (left), title "훈련소" (top left).
# Same tools as make_gym_train_bg.py (phase 5):
#   1. holes: title box, the panel (border + 4 px; UMG draws an opaque panel there, so only its margins must look right),
#      mockup bunny (GrabCut, dilated 7 px) + its contact shadow
#   2. wall behind the bunny (above the floor line 602): smooth light field from the clean wall + seams (vertical 293 / 512,
#      horizontal 268 / 432, measured on the visible wall, 512 hidden: same look as 293) + grain, pasted as made (a Poisson
#      solve there pulled the blue foam rollers / yellow bench light into the wall)
#   3. floor + title + panel: ring-free row interpolation -> Poisson (guided); the ring band inside the hole = the excess of the
#      visible arc next to it, added on the fitted ellipse (cx 441.9, cy 773.6, a 289.4, b 55.0, visible ring ridge)
#   4. soft contact shadow where the 3D bunny stands (ring centre), 1672x941 -> 1920x1080 (Lanczos)
import numpy as np, cv2
from PIL import Image
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.ndimage import gaussian_filter, gaussian_filter1d, binary_dilation, distance_transform_edt, label

A = np.asarray(Image.open('n08_complete.png').convert('RGB').resize((1672, 941), Image.LANCZOS)).astype(np.float64)
H, W, _ = A.shape
rng = np.random.default_rng(8)
TITLE = (36, 8, 262, 82)
WINDOW = (148, 194, 297, 388)        # window + frame (outer)
EAR_ON_FRAME = (276, 222, 298, 306)  # the frame's right bar under the left ear (the rivet at y 218 and the bar below 306 show)
PANEL = (765, 31, 1641, 898)
RCX, RCY, RA, RB = 441.9, 773.6, 289.4, 55.0
FOOT = (448.0, 772.0)                 # where the 3D bunny stands (ring centre, a little right like the mockup bunny)
VSEAM = [293.0, 512.0]
HSEAM = [268.0, 432.0]
BEAM_Y = 138.0
FLOOR_Y = 612

def rect_mask(rects):
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in rects:
        m[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] = True
    return m

def bunny_hole():
    img = cv2.cvtColor(A.astype(np.uint8), cv2.COLOR_RGB2BGR)
    m = np.zeros((H, W), np.uint8); bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(img, m, (262, 112, 400, 690), bgd, fgd, 8, cv2.GC_INIT_WITH_RECT)
    fg = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    fg = lab == (1 + np.argmax(st[1:, cv2.CC_STAT_AREA]))
    hm = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    from scipy.ndimage import binary_fill_holes
    hm = binary_fill_holes(hm).astype(np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    shadow = (((xx - 455) / 150.0) ** 2 + ((yy - 778) / 22.0) ** 2) < 1.0           # the mockup's contact shadow
    hm = cv2.dilate(hm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))     # + the soft glow around the bunny
    tips = rect_mask([(425, 112, 545, 152),       # ear tips (GrabCut keeps a few bright px above them)
                      (284, 566, 350, 660)])      # the tail behind the left leg
    hole = hm.astype(bool) | shadow | tips
    win = rect_mask([WINDOW])
    ear_on_frame = rect_mask([EAR_ON_FRAME])                              # the left ear covers the frame's right bar there
    return (hole & ~win) | ear_on_frame, ear_on_frame

def poisson(img, mask, guide=None):
    lab, n = label(mask)
    out = img.copy()
    for i in range(1, n + 1):
        out = _poisson1(out, lab == i, guide)
    return out

def _poisson1(img, mask, guide=None):
    ys, xs = np.nonzero(mask)
    n = len(ys)
    idx = -np.ones((H, W), np.int64); idx[ys, xs] = np.arange(n)
    rows, cols, vals = [], [], []
    b = np.zeros((n, 3)); diag = np.zeros(n)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        qy, qx = ys + dy, xs + dx
        ok = (qy >= 0) & (qy < H) & (qx >= 0) & (qx < W)
        p = np.nonzero(ok)[0]; qy, qx = qy[ok], qx[ok]
        diag[p] += 1
        inside = idx[qy, qx] >= 0
        pi, qi = p[inside], idx[qy[inside], qx[inside]]
        rows.append(pi); cols.append(qi); vals.append(-np.ones(len(pi)))
        po = p[~inside]
        b[po] += img[qy[~inside], qx[~inside]]
        if guide is not None:
            b[pi] += guide[ys[pi], xs[pi]] - guide[qy[inside], qx[inside]]
    rows.append(np.arange(n)); cols.append(np.arange(n)); vals.append(diag)
    M = sparse.csc_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    lu = splu(M)
    out = img.copy()
    for c in range(3):
        out[ys, xs, c] = lu.solve(b[:, c])
    return out

def row_interp(img, mask, vsig=2.0):
    out = img.copy()
    for y in np.nonzero(mask.any(1))[0]:
        r = mask[y]
        xs = np.nonzero(np.diff(np.concatenate([[0], r.astype(np.int8), [0]])))[0]
        for x0, x1 in zip(xs[::2], xs[1::2]):
            L = img[y, max(0, x0 - 4):x0].mean(0) if x0 > 0 else None
            R = img[y, x1:min(W, x1 + 4)].mean(0) if x1 < W else None
            if L is None: L = R
            if R is None: R = L
            t = (np.arange(x0, x1) - x0 + 0.5) / float(x1 - x0)
            out[y, x0:x1] = L[None] * (1 - t)[:, None] + R[None] * t[:, None]
    if vsig > 0:
        bl = np.stack([gaussian_filter1d(out[..., c], vsig, axis=0) for c in range(3)], -1)
        out[mask] = bl[mask]
    return out

xs_all = np.arange(W)
tt = np.clip(1 - ((xs_all - RCX) / RA) ** 2, 0, None)
ARC = {'back': RCY - RB * np.sqrt(tt), 'front': RCY + RB * np.sqrt(tt)}
INRING = np.abs(xs_all - RCX) < RA * 0.985
HALF = {'back': 8, 'front': 10}

def ring_free_all(img, hole):
    """the whole ring band (both arcs, every column) replaced by a straight blend between the px just above and below it -
    so a row fill next to the hole never picks up ring colour"""
    rf = img.copy()
    for x in xs_all[INRING]:
        for k in ('back', 'front'):
            yc, h = ARC[k][x], HALF[k] + 6                            # + the ring's glow
            y0 = int(np.floor(yc - h)) - 1; y1 = int(np.ceil(yc + h)) + 1
            top, bot = img[y0, x], img[y1, x]
            if hole[y0, x] and hole[y1, x]:
                continue
            if hole[y0, x]: top = bot                                  # never blend in a bunny px
            if hole[y1, x]: bot = top
            w = (np.arange(y0, y1 + 1) - y0) / float(y1 - y0)
            rf[y0:y1 + 1, x] = top * (1 - w)[:, None] + bot * w[:, None]
    return rf

def ring_free(img, known):
    rf = img.copy()
    for x in xs_all[INRING]:
        for k in ('back', 'front'):
            yc, h = ARC[k][x], HALF[k]
            y0 = int(np.floor(yc - h)) - 1; y1 = int(np.ceil(yc + h)) + 1
            if 0 <= y0 and y1 < H and known[y0, x] and known[y1, x]:
                w = (np.arange(y0, y1 + 1) - y0) / float(y1 - y0)
                rf[y0:y1 + 1, x] = img[y0, x] * (1 - w)[:, None] + img[y1, x] * w[:, None]
    return rf

def ring_back(dst, img, rf, known, fillmask):
    warm = img[..., 0] - img[..., 2]
    dys = np.arange(-13, 14)
    def ridge(x, yc):
        y0, y1 = int(yc) - 9, int(yc) + 10
        col = gaussian_filter1d(warm[y0:y1, x], 1.0); i = int(np.argmax(col))
        off = 0.0
        if 0 < i < len(col) - 1:
            a, b, c = col[i - 1], col[i], col[i + 1]
            if (a - 2 * b + c) != 0: off = 0.5 * (a - c) / (a - 2 * b + c)
        return y0 + i + off
    def sample(arr, x, y):
        yi = np.floor(y).astype(int); f = (y - yi)[:, None]
        return arr[yi, x] * (1 - f) + arr[yi + 1, x] * f
    for k in ('back', 'front'):
        arc = ARC[k]
        gap = np.array([INRING[x] and fillmask[int(round(arc[x])), x] for x in range(W)])
        runs = np.nonzero(np.diff(np.concatenate([[0], gap.astype(np.int8), [0]])))[0]
        for xa, xb in zip(runs[::2], runs[1::2]):
            sides = []
            for xs_ in (range(xa - 16, xa - 3), range(xb + 3, xb + 16)):
                es, offs = [], []
                for x in xs_:
                    if 0 <= x < W and INRING[x] and known[int(arc[x]) - 14:int(arc[x]) + 15, x].all():
                        r = ridge(x, arc[x])
                        P = sample(img, x, r + dys); F = sample(rf, x, r + dys)
                        core = P[12:15].mean(0)
                        wP = P[:, 0] - P[:, 2]; wF = F[:, 0] - F[:, 2]; wc = core[0] - core[2]
                        al = np.clip((wP - wF) / max(wc - wF.mean(), 1e-3), 0, 1)
                        es.append(np.concatenate([al[:, None], np.repeat(core[None], len(dys), 0)], 1)); offs.append(r - arc[x])
                sides.append((np.mean(es, 0), np.mean(offs)) if es else None)
            if sides[0] is None and sides[1] is None:
                continue
            if sides[0] is None: sides[0] = sides[1]
            if sides[1] is None: sides[1] = sides[0]
            (eL, oL), (eR, oR) = sides
            for x in range(xa, xb):
                t = (x - xa + 0.5) / float(xb - xa)
                e = eL * (1 - t) + eR * t
                yc = arc[x] + oL * (1 - t) + oR * t
                al = np.interp(np.arange(int(yc) - 14, int(yc) + 15), yc + dys, e[:, 0])
                al = np.clip((al - 0.12) / 0.76, 0, 1)
                col = e[13, 1:]
                for j, yy_ in enumerate(range(int(yc) - 14, int(yc) + 15)):
                    if fillmask[yy_, x] and al[j] > 0:
                        dst[yy_, x] = dst[yy_, x] * (1 - al[j]) + col * al[j]
    return dst

def wall_model(img, hole):
    """Wall behind the bunny: light field = membrane (harmonic) over the hole, the objects, seams and rivets of the wall region,
    from the clean wall around them (no bleeding of the blue rollers / bench light, no ghost of the bunny's glow);
    then the seam profiles measured on visible seams and grain."""
    WX0, WX1, WY0, WY1 = 90, 720, int(BEAM_Y) + 2, FLOOR_Y
    reg = np.zeros((H, W), bool); reg[WY0:WY1, WX0:WX1] = True
    objects = rect_mask([(140, 195, 305, 385),     # window + frame
                         (620, 240, 700, 352),     # right lamp
                         (560, 445, 780, 650),     # bench + plates
                         (570, 128, 712, 246),     # right brace
                         (680, 120, 720, 650),     # right pillar
                         (188, 492, 272, 632),     # foam rollers
                         (18, 465, 212, 652),      # dumbbell rack
                         (88, 240, 160, 352),      # left lamp
                         (88, 128, 215, 246)])     # left brace
    seams = np.zeros((H, W), bool)
    for x in VSEAM: seams[:, int(x) - 4:int(x) + 5] = True
    for y in HSEAM: seams[int(y) - 4:int(y) + 5, :] = True
    holed = binary_dilation(hole, iterations=2)
    unknown = reg & (objects | seams | holed)
    Lf = poisson(img, unknown)                         # light field
    clean = reg & ~unknown
    hp = img - np.stack([gaussian_filter(img[..., c], 1.5) for c in range(3)], -1)
    gstd = hp[clean].std(0)
    vis = reg & ~objects & ~holed
    def hprof(y0):
        prof = []
        for dy in range(-5, 6):
            y = int(round(y0)) + dy
            cols = vis[y].copy()
            prof.append((img[y, cols] - Lf[y, cols]).mean(0) if cols.any() else np.zeros(3))
        return np.array(prof)
    def vprof(x0):
        prof = []
        for dx in range(-5, 6):
            x = int(round(x0)) + dx
            rr = vis[:, x].copy()
            for y in HSEAM: rr[int(y) - 6:int(y) + 7] = False
            rr[WY1 - 6:] = False
            prof.append((img[rr, x] - Lf[rr, x]).mean(0) if rr.any() else np.zeros(3))
        return np.array(prof)
    PH = {y: hprof(y) for y in HSEAM}
    PV = {x: vprof(x) for x in VSEAM}
    PV[512.0] = PV[293.0]                           # 512 is behind the bunny (a few px show between the ears): same look as 293
    syn = Lf.copy()
    for y0, pr in PH.items():
        for i, dy in enumerate(range(-5, 6)):
            syn[int(round(y0)) + dy, WX0:WX1] += pr[i]
    for x0, pr in PV.items():
        for i, dx in enumerate(range(-5, 6)):
            x = int(round(x0)) + dx
            col = np.ones(H, bool); col[:WY0] = False; col[WY1:] = False
            for y in HSEAM: col[int(y) - 5:int(y) + 6] = False
            syn[col, x] += pr[i]
    noise = rng.normal(0, 1, (H, W, 3)) * gstd[None, None, :]
    noise = np.stack([gaussian_filter(noise[..., c], 0.6) for c in range(3)], -1) * 1.6
    syn += noise
    return syn, {'grain': gstd.round(2).tolist(), 'seam_v': {k: v[5].round(1).tolist() for k, v in PV.items()},
                 'seam_h': {k: v[5].round(1).tolist() for k, v in PH.items()}}

def ring_draw(dst, img, fillmask):
    """Back arc of the ring inside the bunny hole, drawn as a band: core colour and ridge offset measured on the visible arc just
    left / right of the hole, half thickness 2.6 px at the back (the band is thinner far away) growing to the sides, soft edges,
    sub-pixel position (no steps)."""
    arc = ARC['back']; warm = gaussian_filter(img[..., 0] - img[..., 2], 0.8)
    gap = np.array([INRING[x] and fillmask[int(round(arc[x])), x] for x in range(W)])
    runs = np.nonzero(np.diff(np.concatenate([[0], gap.astype(np.int8), [0]])))[0]
    for xa, xb in zip(runs[::2], runs[1::2]):
        side = []
        for xs_ in (range(xa - 14, xa - 2), range(xb + 2, xb + 14)):
            offs, cols, hs = [], [], []
            for x in xs_:
                y0 = int(arc[x]) - 12
                if fillmask[y0:y0 + 25, x].any():
                    continue
                col = warm[y0:y0 + 25, x]; i = int(np.argmax(col))
                base = np.median(np.r_[col[:4], col[-4:]])
                hs.append(0.5 * ((col - base) > 0.5 * (col[i] - base)).sum())      # half thickness at half height
                offs.append(y0 + i - arc[x]); cols.append(img[y0 + i - 1:y0 + i + 2, x].mean(0))
            side.append((np.mean(offs), np.mean(cols, 0), np.mean(hs)) if offs else None)
        if side[0] is None and side[1] is None:
            continue
        if side[0] is None: side[0] = side[1]
        if side[1] is None: side[1] = side[0]
        for x in range(xa, xb):
            t = (x - xa + 0.5) / float(xb - xa)
            off = side[0][0] * (1 - t) + side[1][0] * t
            core = side[0][1] * (1 - t) + side[1][1] * t
            u = abs(x - RCX) / RA
            h = 2.6 + 4.5 * u * u
            eL = np.clip(1 - (x - xa) / 40.0, 0, 1); eR = np.clip(1 - (xb - 1 - x) / 40.0, 0, 1)   # meet the real band at the joins
            h = h * (1 - eL - eR) + side[0][2] * eL + side[1][2] * eR if eL + eR <= 1 else h
            yc = arc[x] + off
            for y in range(int(yc - h - 4), int(yc + h + 5)):
                if not fillmask[y, x]:
                    continue
                d = abs(y - yc)
                al = np.clip((h + 0.7 - d) / 1.4, 0, 1)                    # soft edge 1.4 px
                glow = 0.18 * np.exp(-max(d - h, 0) ** 2 / 6.0)              # faint halo
                al = max(al, glow)
                dst[y, x] = dst[y, x] * (1 - al) + core * al
    return dst

def frame_fix(img, strip):
    """the window frame's right bar where the ear covered it: the visible bar below the ear, copied up (rows 306..356 averaged)"""
    ys, xs = np.nonzero(strip)
    col = A[306:357].mean(0)                         # per column: the vertical bar's profile
    for y, x in zip(ys, xs):
        img[y, x] = col[x] + rng.normal(0, 1.2, 3)
    return img

def main():
    bun, strip = bunny_hole()
    title = rect_mask([TITLE]); panel = rect_mask([PANEL])
    FM = title | panel | bun
    known0 = ~FM
    yy, xx = np.mgrid[0:H, 0:W]
    rf = ring_free_all(A, FM)
    guide = row_interp(rf, FM)
    body = bun & ~strip
    beam_part = body & (yy < int(BEAM_Y) + 2)
    wall_part = body & (yy >= int(BEAM_Y) + 2) & (yy < FLOOR_Y - 10)
    floor_part = body & (yy >= FLOOR_Y - 10)
    A1 = A.copy(); A1[FM] = guide[FM]                # every hole starts as rows (no bunny px left as a boundary for the next step)
    img = poisson(A1, title | panel | floor_part, guide=guide)
    img[beam_part] = guide[beam_part]
    syn, info = wall_model(img, wall_part | strip)
    img[wall_part] = syn[wall_part]
    img = frame_fix(img, strip)
    img = ring_draw(img, A, floor_part)
    sh = np.exp(-(((xx - FOOT[0]) / 88.0) ** 2 + ((yy - FOOT[1]) / 13.0) ** 2) * 1.4)
    img *= (1 - 0.30 * sh)[..., None]
    dist = distance_transform_edt(FM) + distance_transform_edt(~FM)
    band = np.clip(1.0 - dist / 5.0, 0, 1) ** 1.5
    blur = np.stack([gaussian_filter(img[..., c], 1.6) for c in range(3)], -1)
    img = img * (1 - band[..., None]) + blur * band[..., None]
    out = np.clip(img, 0, 255).round().astype(np.uint8)
    Image.fromarray(out).save('x/gym_done_bg_1672.png')
    Image.fromarray(out).resize((1920, 1080), Image.LANCZOS).save('T_Gym_DoneBg.png')
    np.save('x/done_fill_mask.npy', FM)
    print('ok', info, 'hole px', int(bun.sum()))

if __name__ == '__main__':
    main()
