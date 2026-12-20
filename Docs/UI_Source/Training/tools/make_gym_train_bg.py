# T_Gym_TrainBg - the gym behind the 3D bunny on the training screen (mockups n06 / n07, 2026-11-24, phase 5)
# Run from a work folder holding n06_hud.png and n07_pause.png (Docs/UI_Source/Home/mockups_v2/) and an empty x/ folder:
#   python3 make_gym_train_bg.py  ->  T_Gym_TrainBg.png (1920x1080), x/gym_train_bg_1672.png, x/fill_mask.npy
#   python3 check_gym_bg.py T_Gym_TrainBg.png x/fill_mask.npy  ->  CHECK PASS / FAIL
# n06 = the training HUD over the gym (bunny in the middle); n07 = the same with a pause popup and the camera panel folded,
# i.e. the right wall is visible there but dimmed: n07 = 0.45 n06 + navy (measured per channel where both show the gym).
#   1. right camera panel area  <- n07 brightened back (a, b fitted per channel), seamless (Poisson) into n06
#   2. UI boxes (title, progress pill, pause, banner, gift, calendar, order list, toast, subtitle, folded camera pill)
#      <- row interpolation (keeps horizontal floor / wall structure) + Poisson blend; ring arcs drawn back
#   3. mockup bunny (GrabCut + hand-drawn leg polygon, holes filled, dilated 6 px)
#      wall (y < floor line 625): model = smooth light field (harmonic from clean wall) + seams + rivets + grain,
#        grid measured from the visible panels: vertical seams x 690.5 / 965.3, horizontal 284.0 / 437.5 / 594.5,
#        rivets at every corner +-14.3 px, sprite / seam profiles averaged from visible ones; window frame edge copied down
#      floor (y >= 625): ring-free row interpolation + Poisson, ring arcs (fitted ellipse) drawn back, soft contact shadow
#   4. 1672x941 -> 1920x1080 (Lanczos)
import sys, numpy as np, cv2
from PIL import Image
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.ndimage import gaussian_filter, gaussian_filter1d, binary_fill_holes, binary_dilation, distance_transform_edt

A = np.asarray(Image.open('n06_hud.png').convert('RGB')).astype(np.float64)
B = np.asarray(Image.open('n07_pause.png').convert('RGB')).astype(np.float64)
H, W, _ = A.shape
rng = np.random.default_rng(11)

def rect_mask(rects):
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in rects:
        m[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] = True
    return m

# ---------------- UI boxes (mockup px, with ~6 px margin for edges / shadows) ----------------
UI6 = [(40, 8, 266, 80),       # title (dumbbell + 훈련소)
       (518, 3, 1156, 75),     # progress pill
       (1436, 3, 1649, 79),    # pause pill
       (361, 80, 1309, 204),   # banner
       (1428, 82, 1534, 182), (1540, 82, 1648, 182),   # gift, calendar
       (34, 266, 433, 679),    # order list panel
       (660, 755, 1004, 832),  # toast
       (420, 829, 1195, 919)]  # subtitle bar
CAM6 = (1293, 266, 1643, 845)  # camera panel (expanded) in n06
UI7 = [(1240, 270, 1644, 353),  # folded camera pill in n07
       (543, 278, 1130, 642)]   # pause popup in n07

# ---------------- bunny hole ----------------
def bunny_hole():
    img = cv2.imread('n06_hud.png')
    m = np.zeros((H, W), np.uint8)
    bgd = np.zeros((1, 65)); fgd = np.zeros((1, 65))
    cv2.grabCut(img, m, (660, 170, 360, 590), bgd, fgd, 8, cv2.GC_INIT_WITH_RECT)
    fg = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    fg = lab == (1 + np.argmax(st[1:, cv2.CC_STAT_AREA]))
    add = np.zeros((H, W), np.uint8)       # right leg / overall front that GrabCut misses
    cv2.fillPoly(add, [np.array([[800, 540], [905, 545], [935, 600], [938, 700], [930, 742], [820, 745], [790, 690]], np.int32)], 1)
    cv2.fillPoly(add, [np.array([[735, 468], [792, 468], [792, 562], [726, 562]], np.int32)], 1)   # dark overall strap
    add[734:758, 752:968] = 1                                                                        # feet reflection on the floor
    hm = binary_fill_holes(fg | (add > 0))
    hm = cv2.morphologyEx(hm.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    hm = binary_fill_holes(hm).astype(np.uint8)
    hm = cv2.dilate(hm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    return hm > 0

# ---------------- Poisson (seamless) fill ----------------
def poisson(img, mask, guide=None):
    """Solve inside mask: Laplacian(X) = Laplacian(guide) (guide None = membrane), X = img outside. One system per blob."""
    from scipy.ndimage import label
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
    b = np.zeros((n, 3))
    diag = np.zeros(n)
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
        if guide is not None:     # guidance only between two unknown pixels
            b[pi] += guide[ys[pi], xs[pi]] - guide[qy[inside], qx[inside]]
    rows.append(np.arange(n)); cols.append(np.arange(n)); vals.append(diag)
    M = sparse.csc_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    lu = splu(M)
    out = img.copy()
    for c in range(3):
        out[ys, xs, c] = lu.solve(b[:, c])
    return out

def row_interp(img, mask, vsig=2.0):
    """Each row: straight line between the 4-px means just left / right of every hole run, then a light vertical blur."""
    out = img.copy()
    for y in np.nonzero(mask.any(1))[0]:
        r = mask[y]
        xs = np.nonzero(np.diff(np.concatenate([[0], r.astype(np.int8), [0]])))[0]
        for x0, x1 in zip(xs[::2], xs[1::2]):        # run [x0, x1)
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

def col_interp(img, mask):
    """Each column: straight line between the 4-px means just above / below every hole run."""
    out = img.copy()
    for x in np.nonzero(mask.any(0))[0]:
        c = mask[:, x]
        ys = np.nonzero(np.diff(np.concatenate([[0], c.astype(np.int8), [0]])))[0]
        for y0, y1 in zip(ys[::2], ys[1::2]):
            T = img[max(0, y0 - 4):y0, x].mean(0) if y0 > 0 else None
            Bm = img[y1:min(H, y1 + 4), x].mean(0) if y1 < H else None
            if T is None: T = Bm
            if Bm is None: Bm = T
            t = (np.arange(y0, y1) - y0 + 0.5) / float(y1 - y0)
            out[y0:y1, x] = T[None] * (1 - t)[:, None] + Bm[None] * t[:, None]
    bl = np.stack([gaussian_filter1d(out[..., c], 2.0, axis=1) for c in range(3)], -1)
    out[mask] = bl[mask]
    return out

# ---------------- ring (fitted on n06, see measure) ----------------
RCX, RCY, RA, RB = 818.2, 720.8, 380.3, 62.8
xs_all = np.arange(W)
tt = np.clip(1 - ((xs_all - RCX) / RA) ** 2, 0, None)
ARC = {'back': RCY - RB * np.sqrt(tt), 'front': RCY + RB * np.sqrt(tt)}
INRING = np.abs(xs_all - RCX) < RA * 0.985
HALF = {'back': 7, 'front': 9}

def ring_free(img, known):
    """Vertical blend across the ring band where both band ends are known."""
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
    """Draw the ring band back inside fillmask with the real (crisp) band profile measured just outside each gap:
    excess e(dy) = img - ring-free floor, sampled along the band's own ridge, averaged over ~10 columns per side,
    blended left -> right across the gap and placed on the ellipse (offset so it meets both ends)."""
    warm = img[..., 0] - img[..., 2]
    D = img - rf
    dys = np.arange(-12, 13)
    def ridge(x, yc):
        y0, y1 = int(yc) - 8, int(yc) + 9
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
        for xa, xb in zip(runs[::2], runs[1::2]):          # gap [xa, xb)
            sides = []
            for xs_ in (range(xa - 14, xa - 3), range(xb + 3, xb + 14)):
                es, offs = [], []
                for x in xs_:
                    if 0 <= x < W and INRING[x] and known[int(arc[x]) - 13:int(arc[x]) + 14, x].all():
                        r = ridge(x, arc[x])
                        P = sample(img, x, r + dys); F = sample(rf, x, r + dys)
                        core = P[11:14].mean(0)                                   # dy -1..1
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
                al = np.interp(np.arange(int(yc) - 13, int(yc) + 14), yc + dys, e[:, 0])     # alpha on whole rows
                al = np.clip((al - 0.12) / 0.76, 0, 1)                                           # undo the averaging blur
                col = e[12, 1:]
                for j, yy_ in enumerate(range(int(yc) - 13, int(yc) + 14)):
                    if fillmask[yy_, x] and al[j] > 0:
                        dst[yy_, x] = dst[yy_, x] * (1 - al[j]) + col * al[j]
    return dst

# ---------------- wall model for the bunny hole ----------------
VSEAM = [690.5, 965.3]
HSEAM = [284.0, 437.5, 594.5]
FLOOR_Y = 625
RIV = 14.3

def wall_model(img, hole):
    WX0, WX1, WY0, WY1 = 600, 1110, 200, FLOOR_Y
    reg = np.zeros((H, W), bool); reg[WY0:WY1, WX0:WX1] = True
    objects = rect_mask([(518, 210, 694, 420),     # window + frame
                         (1098, 245, 1205, 405),   # right lamp
                         (590, 486, 670, 650),     # foam rollers
                         (992, 428, 1210, 650)])   # bench
    seams = np.zeros((H, W), bool)
    for x in VSEAM: seams[:, int(x) - 4:int(x) + 5] = True
    for y in HSEAM: seams[int(y) - 4:int(y) + 5, :] = True
    seams[FLOOR_Y - 5:FLOOR_Y + 2, :] = True
    rivets = np.zeros((H, W), bool)
    corners = [(x + sx * RIV, y + sy * RIV) for x in VSEAM for y in HSEAM for sx in (-1, 1) for sy in (-1, 1)]
    yy, xx = np.mgrid[0:H, 0:W]
    for cx, cy in corners:
        rivets |= (xx - cx) ** 2 + (yy - cy) ** 2 < 8 ** 2
    holed = binary_dilation(hole, iterations=2)
    clean = reg & ~objects & ~seams & ~rivets & ~holed
    unknown = reg & ~clean
    # smooth light field: membrane from the clean wall, then blur inside the unknown part
    C = clean.astype(np.float64)
    def nconv(s):
        num = np.stack([gaussian_filter(img[..., c] * C, s) for c in range(3)], -1)
        den = gaussian_filter(C, s)
        return num / np.maximum(den, 1e-6)[..., None], den
    S1, d1 = nconv(10.0); S2, d2 = nconv(45.0)
    conf = np.clip(d1 / 0.3, 0, 1)[..., None]
    S = np.where(clean[..., None], img, conf * S1 + (1 - conf) * S2)
    # grain
    hp = img - np.stack([gaussian_filter(img[..., c], 1.5) for c in range(3)], -1)
    gstd = hp[clean].std(0)
    # seam profiles (img - S) measured where seams are visible
    vis = reg & ~objects & ~holed
    def hprof(y0):
        prof = []
        for dy in range(-5, 6):
            y = int(round(y0)) + dy
            cols = vis[y] & ~rivets[y]
            cols[:WX0] = False; cols[WX1:] = False
            prof.append((img[y, cols] - S[y, cols]).mean(0) if cols.any() else np.zeros(3))
        return np.array(prof)
    def vprof(x0):
        prof = []
        for dx in range(-5, 6):
            x = int(round(x0)) + dx
            rr = vis[:, x] & ~rivets[:, x]
            for y in HSEAM: rr[int(y) - 6:int(y) + 7] = False
            rr[:WY0] = False; rr[WY1 - 6:] = False
            prof.append((img[rr, x] - S[rr, x]).mean(0) if rr.any() else np.zeros(3))
        return np.array(prof)
    PH = {y: hprof(y) for y in HSEAM}
    PV = {x: vprof(x) for x in VSEAM}
    # rivet sprite: mean of visible rivets (13x13), relative to S
    spr, cnt = np.zeros((13, 13, 3)), 0
    for cx, cy in corners:
        ix, iy = int(round(cx)), int(round(cy))
        win = (slice(iy - 6, iy + 7), slice(ix - 6, ix + 7))
        if WX0 <= ix < WX1 and WY0 <= iy < WY1 and not holed[win].any() and not objects[win].any():
            spr += img[win] - S[win]; cnt += 1
    spr /= max(cnt, 1)
    syn = S.copy()
    # seams (horizontal across, vertical down) inside the wall region
    for y0, pr in PH.items():
        for i, dy in enumerate(range(-5, 6)):
            syn[int(round(y0)) + dy, WX0:WX1] += pr[i]
    for x0, pr in PV.items():
        for i, dx in enumerate(range(-5, 6)):
            x = int(round(x0)) + dx
            col = np.ones(H, bool); col[:WY0] = False; col[WY1:] = False
            for y in HSEAM: col[int(y) - 5:int(y) + 6] = False
            syn[col, x] += pr[i]
    for cx, cy in corners:
        ix, iy = int(round(cx)), int(round(cy))
        syn[iy - 6:iy + 7, ix - 6:ix + 7] += spr
    jcols = np.zeros(W, bool); jcols[940:996] = True; jcols[664:676] = True
    for y in range(612, WY1):
        ok = jcols & ~holed[y] & ~objects[y]
        if ok.any():
            syn[y, WX0:WX1] += (img[y, ok] - S[y, ok]).mean(0)
    noise = rng.normal(0, 1, (H, W, 3)) * gstd[None, None, :]
    noise = np.stack([gaussian_filter(noise[..., c], 0.6) for c in range(3)], -1) * 1.6
    syn += noise
    info = {'rivets_used': cnt, 'grain': gstd.round(2).tolist()}
    return syn, info

def main():
    # 1. right wall from n07 (brighten back) -------------------------------------------------
    bun = bunny_hole()
    ui6 = rect_mask(UI6)
    PILL = rect_mask([(1240, 262, 1648, 357)])            # n06 panel header + n07 folded pill: never seen
    camr = rect_mask([(1293, 357, 1643, 845)])            # rest of the camera panel: n07 shows the wall
    both = ~ui6 & ~rect_mask([CAM6]) & ~rect_mask(UI7) & ~binary_dilation(bun, iterations=6)
    both[:, :1100] = False
    Bd = np.zeros_like(B); ab = []
    for c in range(3):
        a, b = np.polyfit(A[both, c], B[both, c], 1)
        Bd[..., c] = (B[..., c] - b) / a
        ab.append((round(a, 3), round(b, 2)))
    G = A.copy()
    G[camr] = Bd[camr]
    # 2. one fill for every hole: rows (UI boxes, floor) + wall model (bunny, above the floor line) ----------
    FM = ui6 | PILL | bun
    known0 = ~FM
    rf = ring_free(G, known0)
    guide = row_interp(rf, FM)
    guide[PILL] = col_interp(rf, PILL)[PILL]
    vert = rect_mask([UI6[7], UI6[8]])                      # toast + subtitle: floor with lamp streaks running down
    vert_fill = vert & FM
    rf2 = rf.copy(); rf2[FM & ~vert] = guide[FM & ~vert]   # their top edge touches the bunny floor: use its row fill
    guide[vert_fill] = col_interp(rf2, vert_fill)[vert_fill]
    wall_part = bun.copy(); wall_part[:204] = False; wall_part[FLOOR_Y:] = False
    wall_part[:, :600] = False; wall_part[:, 1110:] = False
    syn, info = wall_model(G, bun)
    fr = (slice(330, 396), slice(674, 694))                # window frame right edge (visible rows)
    frame_prof = G[fr].mean(0)
    for y in range(212, 420):
        hid = wall_part[y, 674:694]
        if hid.any():
            syn[y, 674:694][hid] = frame_prof[hid] + rng.normal(0, 1.2, (hid.sum(), 3))
    guide[wall_part] = syn[wall_part]
    img = poisson(G, FM, guide=guide)
    img = poisson(img, vert_fill)                          # toast + subtitle again as a plain membrane between the
                                                           # filled bunny floor above and the real floor around / below
    floor_fill = FM.copy(); floor_fill[:600] = False
    img = ring_back(img, A, rf, known0, floor_fill)
    # 3. blend the brightened n07 wall into n06 along the camera panel edges -------------------
    img = poisson(img, camr, guide=img)
    # 4. contact shadow under the 3D bunny's feet --------------------------------------------
    yy, xx = np.mgrid[0:H, 0:W]
    sh = np.exp(-(((xx - 836) / 92.0) ** 2 + ((yy - 741) / 13.0) ** 2) * 1.4)
    img *= (1 - 0.30 * sh)[..., None]
    # 5. soften the seams of every filled area (values match, slopes may not) -----------------
    filled = FM | camr
    dist = distance_transform_edt(filled) + distance_transform_edt(~filled)
    band = np.clip(1.0 - dist / 5.0, 0, 1) ** 1.5
    blur = np.stack([gaussian_filter(img[..., c], 1.6) for c in range(3)], -1)
    img = img * (1 - band[..., None]) + blur * band[..., None]
    out = np.clip(img, 0, 255).round().astype(np.uint8)
    Image.fromarray(out).save('x/gym_train_bg_1672.png')
    Image.fromarray(out).resize((1920, 1080), Image.LANCZOS).save('T_Gym_TrainBg.png')
    np.save('x/fill_mask.npy', FM | camr)
    print('ok n07 a,b', ab, info)

if __name__ == '__main__':
    main()
