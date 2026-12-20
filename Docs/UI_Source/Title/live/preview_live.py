# preview_live.py - renders the living title outside the editor with the same maths as the materials (numpy copy of the HLSL)
#   python preview_live.py <textures dir> <live_layout.json> <logo png> <out.mp4> [seconds] [scale]
import cv2, numpy as np, json, sys, os, subprocess

TEX, LAYF, LOGO, OUTF = sys.argv[1:5]
SECS = float(sys.argv[5]) if len(sys.argv) > 5 else 6.0
S = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
FPS = 30
lay = json.load(open(LAYF))
W, H = int(1920 * S), int(1080 * S)


def rd(name, flags=cv2.IMREAD_UNCHANGED):
    im = cv2.imread(os.path.join(TEX, name + '.png'), flags)
    return im


def lin(img8):            # sRGB 0..255 -> linear 0..1
    x = img8.astype(np.float32) / 255.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


bg = lin(cv2.resize(rd('T_TitleLive_BG', cv2.IMREAD_COLOR), (W, H), interpolation=cv2.INTER_AREA))
gray = {n: rd(n, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255.0 for n in ('T_TitleLive_Glow', 'T_TitleLive_Smoke', 'T_TitleLive_Dust', 'T_TitleLive_BeamMask')}
sprites = {n: rd(n) for n in ('T_TitleLive_Drone', 'T_TitleLive_Bunny', 'T_TitleLive_KeyBow', 'T_TitleLive_CatLid')}


def frac(x):
    return x - np.floor(x)


def pulse(T, p):
    t = T + p['Ph']
    s = 0.5 + 0.5 * np.sin(t * p.get('Spd', 0))
    ft = t * p.get('FR', 0); i0 = np.floor(ft); f = ft - i0
    h0 = frac(np.sin(i0 * 12.9898 + p['Ph'] * 3.1) * 43758.5453)
    h1 = frac(np.sin((i0 + 1) * 12.9898 + p['Ph'] * 3.1) * 43758.5453)
    h = h0 + (h1 - h0) * f * f * (3 - 2 * f)
    v = p['Base'] + p['Amp'] * (s + (h - s) * p.get('Flk', 0))
    if p.get('BlinkPeriod', 0) > 0:
        b = frac(t / p['BlinkPeriod'])
        v *= 1.0 if b < p['BlinkLen'] else p['BlinkLow']
    return max(v, 0.0)


def sample(img, u, v, wrap=True):
    h, w = img.shape[:2]
    if wrap:
        u = frac(u); v = frac(v)
    mx = (u * w - 0.5).astype(np.float32); my = (v * h - 0.5).astype(np.float32)
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP if wrap else cv2.BORDER_CONSTANT, borderValue=0)


def rect(it):
    x0 = int(round(it['x'] * S)); y0 = int(round(it['y'] * S)); w = int(round(it['w'] * S)); h = int(round(it['h'] * S))
    return x0, y0, w, h


def uvgrid(w, h):
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    return (u + 0.5) / w, (v + 0.5) / h


def place(img, x0, y0, add=None, over=None):
    # add: rgb (h,w,3) added; over: (rgb, a) blended
    h, w = (add if add is not None else over[0]).shape[:2]
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if X0 >= X1 or Y0 >= Y1:
        return
    sl = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
    if add is not None:
        img[Y0:Y1, X0:X1] += add[sl]
    else:
        rgb, a = over
        img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - a[sl][..., None]) + rgb[sl] * a[sl][..., None]


def bgr(c):
    return np.array([c[2], c[1], c[0]], np.float32)


def sprite_src(u, v, T, p):
    Sz = np.array(p['Size'], np.float32); Pv = np.array(p['Pivot'], np.float32)
    px = u * Sz[0]; py = v * Sz[1]
    t = T + p['Ph']
    ox = p['Sway'] * np.sin(t * p['SwaySpd']); oy = p['Bob'] * np.sin(t * p['BobSpd'])
    br = 0.5 + 0.5 * np.sin(t * p['BreathSpd'])
    oy -= p['Follow'] * br
    ang = np.radians(p['Tilt']) * np.sin(t * p['TiltSpd'] + 0.8)
    sx = 1 + p['BreathX'] * br; sy = 1 + p['Breath'] * br; shade = 1.0
    if p['Spin'] > 0.5:
        c = abs(np.cos(t * p['SpinSpd'])); sy *= max(c, p['MinScale']); shade = p['ShadeMin'] + (1 - p['ShadeMin']) * c
    qx = px - Pv[0] - ox; qy = py - Pv[1] - oy
    cs, sn = np.cos(-ang), np.sin(-ang)
    rx = qx * cs - qy * sn; ry = qx * sn + qy * cs
    return rx / sx + Pv[0], ry / sy + Pv[1], shade


def frame(T, logo):
    img = bg.copy()
    for it in lay['items']:
        x0, y0, w, h = rect(it); u, v = uvgrid(w, h); p = it['p']; k = it['kind']
        if k == 'glow':
            g = cv2.resize(gray['T_TitleLive_Glow'], (w, h), interpolation=cv2.INTER_AREA)
            place(img, x0, y0, add=g[..., None] * bgr(p['Color']) * pulse(T, p))
        elif k == 'lid':
            sp = sprites['T_TitleLive_CatLid']; sp = cv2.resize(sp, (w, h), interpolation=cv2.INTER_AREA)
            a = sp[..., 3].astype(np.float32) / 255 * pulse(T, p)
            place(img, x0, y0, over=(lin(sp[..., :3]), a))
        elif k == 'smoke':
            t = T + p['Ph']
            u1 = u * p['TileX'] + 0.06 * np.sin(v * 4 + t * 0.5); v1 = v * p['TileY'] + t * p['Spd']
            u2 = u * p['TileX'] * 1.9 + 0.37 - t * 0.013; v2 = v * p['TileY'] * 1.9 + t * p['Spd'] * 1.45 + 0.21
            n = sample(gray['T_TitleLive_Smoke'], u1, v1) * 0.62 + sample(gray['T_TitleLive_Smoke'], u2, v2) * 0.38
            dens = np.clip((n - 0.28) * 1.7, 0, 1)
            e = np.hypot((u - 0.5) * 2, (v - 0.55) * 2)
            m = np.clip(1 - e, 0, 1) ** 1.4 * np.clip(v / 0.45, 0, 1)
            a = dens * m * p['Opacity']
            place(img, x0, y0, over=(np.ones((h, w, 3), np.float32) * bgr(p['Color']), a))
        elif k == 'dust':
            t = T
            ua = u * p['TileX'] + 0.010 * np.sin(t * 0.4); va = v * p['TileY'] - t * 0.018 * p['Spd']
            ub = u * p['TileX'] * 1.37 + 0.31 - t * 0.006 * p['Spd']; vb = v * p['TileY'] * 1.37 + 0.17 - t * 0.011 * p['Spd']
            d = sample(gray['T_TitleLive_Dust'], ua, va) + 0.7 * sample(gray['T_TitleLive_Dust'], ub, vb)
            mk = cv2.resize(gray[it['mask']], (w, h), interpolation=cv2.INTER_AREA)
            place(img, x0, y0, add=(d * mk * p['Intensity'])[..., None] * bgr(p['Color']))
        elif k == 'sprite':
            sp = sprites[it['tex']]
            sx, sy, shade = sprite_src(u, v, T, p)
            Sz = p['Size']
            rgba = cv2.remap(sp, (sx * sp.shape[1] / Sz[0] - 0.5).astype(np.float32), (sy * sp.shape[0] / Sz[1] - 0.5).astype(np.float32),
                             cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            a = rgba[..., 3].astype(np.float32) / 255; rgb = lin(rgba[..., :3]) * shade
            if p['BeaconR'] > 0:
                t = T + p['Ph']
                on = 1.0 if frac(t / p['BlinkPeriod']) < p['BlinkLen'] else 0.06
                db = np.hypot(sx - p['Beacon'][0], sy - p['Beacon'][1]) / p['BeaconR']
                gb = np.exp(-db * db * 2.5) * on * (0.85 + 0.15 * np.sin(t * 23))
                dl = np.hypot(sx - p['Lamp'][0], sy - p['Lamp'][1]) / p['LampR']
                gl = np.exp(-dl * dl * 2.5) * (0.75 + 0.1 * np.sin(t * 5) + 0.05 * np.sin(t * 13.7))
                gc = bgr([1.0, 0.1, 0.06])[None, None] * gb[..., None] + bgr([1.0, 0.75, 0.45])[None, None] * gl[..., None]
                ga = np.clip(gb * 0.75 + gl * 0.55, 0, 1)
                oa = np.clip(a + ga * (1 - a), 0, 1)
                rgb = (rgb * a[..., None] + gc * (ga * (1 - a))[..., None]) / np.maximum(oa, 1e-4)[..., None]
                a = oa
            place(img, x0, y0, over=(rgb, a))
    # logo + shine (board place of the mock: centre x, y 136)
    lg, (lx, ly) = logo
    sh = lay['shine']; t = T + sh['Ph']
    u, v = uvgrid(lg.shape[1], lg.shape[0])
    d = u + v * sh['Slant']
    c = -0.25 + (1.5 + sh['Slant']) * min(frac(t / sh['Period']) * sh['Period'] / sh['Dur'], 1.0)
    band = np.clip(1 - np.abs(d - c) / sh['Width'], 0, 1) ** 2
    a = lg[..., 3].astype(np.float32) / 255
    rgb = lin(lg[..., :3]) + (band * sh['Strength'] * a)[..., None] * bgr([1.0, 0.93, 0.78])
    place(img, lx, ly, over=(rgb, a))
    return (srgb(img) * 255 + 0.5).astype(np.uint8)


lgi = cv2.imread(LOGO, cv2.IMREAD_UNCHANGED)
lw, lh = int(895 * S), int(309 * S)
lgi = cv2.resize(lgi, (lw, lh), interpolation=cv2.INTER_AREA)
logo = (lgi, (int(960 * S - lw / 2), int(136 * S)))
tmp = OUTF + '.frames'
os.makedirs(tmp, exist_ok=True)
n = int(SECS * FPS)
for i in range(n):
    cv2.imwrite(os.path.join(tmp, '%04d.jpg' % i), frame(i / FPS, logo), [cv2.IMWRITE_JPEG_QUALITY, 92])
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(tmp, '%04d.jpg'),
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', OUTF], check=True)
print('wrote', OUTF, n, 'frames')
