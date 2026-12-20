# voice_check.py - are the voices the game started really in the recording, and how loud next to the rest? (2026-11-30, HANDOFF 23)
#  Runs anywhere with python3 + numpy + scipy (not in the editor):
#   python3 voice_check.py <rec.wav> <rec.json from pie_sound_test.py> <voice dir with BUNNY/ DRONE/> [out.json]
#  For every 'BunnyVoice' / 'DroneVoice' start in the json watch list (the game's own record of what it played):
#   score  = normalized cross-correlation of the file's first 1.2 s, 0.6 s around that time (and the best other voice file there)
#   gain   = how strong the file is in the mix (least squares at the exact lag; the same number for every voice = all mixed alike)
#   voice/rest = the voice's energy against everything else in the recording while it plays, dB (+ = the voice is louder)
#  'cut' marks a voice the next one stopped early (gain and voice/rest are then low because the file is longer than what played)
import sys, json, os
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly, fftconvolve
def load(p):
    sr, x = wavfile.read(p)
    x = x.astype(np.float64)
    if np.abs(x).max() > 2:
        x /= 32768.0
    if x.ndim > 1:
        x = x.mean(axis=1)
    return sr, x
rec, js, src = sys.argv[1:4]
sr, x = load(rec)
D = 2
x = resample_poly(x, 1, D); srw = sr // D
full = {}
for who in ('BUNNY', 'DRONE', 'SHADOW'):                 # SHADOW: 12/06 (HANDOFF 32), skipped when the folder is missing
    if not os.path.isdir(os.path.join(src, who)):
        continue
    for f in os.listdir(os.path.join(src, who)):
        if f.lower().endswith('.wav'):
            s2, h = load(os.path.join(src, who, f))
            full[f[:-4]] = resample_poly(h, srw, s2) if s2 != srw else h
def ncc_best(h, t0, t1):
    a, b = max(0, int(t0 * srw)), min(len(x), int(t1 * srw) + len(h))
    seg = x[a:b]
    if len(seg) <= len(h):
        return 0.0, t0
    hh = h - h.mean()
    c = fftconvolve(seg, hh[::-1], mode='valid')
    e = np.concatenate([[0.0], np.cumsum(seg ** 2)]); n = len(h)
    m = np.concatenate([[0.0], np.cumsum(seg)])
    var = np.maximum((e[n:] - e[:-n]) - (m[n:] - m[:-n]) ** 2 / n, 1e-12)
    r = c / (np.sqrt((hh ** 2).sum()) * np.sqrt(var))
    i = int(np.argmax(r))
    return float(r[i]), (a + i) / srw
def level(h, at):
    i0 = int((at - 0.05) * srw)
    seg = x[i0:i0 + len(h) + int(0.1 * srw)]
    if len(seg) < len(h) + 10:
        return 0.0, -99.0
    c = fftconvolve(seg, h[::-1], mode='valid')
    k = int(np.argmax(c))
    seg = seg[k:k + len(h)]
    a = float(np.dot(seg, h) / np.dot(h, h))
    ev = a * a * np.dot(h, h)
    er = max(np.dot(seg, seg) - ev, 1e-12)
    return a, 10 * np.log10(ev / er)
d = json.load(open(js, encoding='utf-8'))
w = d['watch']
out = []
tm = {k: h[:int(1.2 * srw)] for k, h in full.items()}
for i, (t, name, val) in enumerate(w):
    if name not in ('BunnyVoice', 'DroneVoice', 'ShadowVoice') or not val:
        continue
    end = next((t2 for t2, n2, v2 in w[i + 1:] if n2 == name), None)
    cut = end is not None and end - t < len(full[val]) / srw - 0.25
    s, at = ncc_best(tm[val], t - 0.6, t + 0.6)
    other = max(((ncc_best(h, t - 0.6, t + 0.6)[0], k) for k, h in tm.items() if k != val))
    g, vr = level(full[val], at)
    out.append({'t': t, 'voice': val, 'score': round(s, 2), 'at': round(at, 2), 'best_other': [other[1], round(other[0], 2)],
                'gain': round(g, 2), 'voice_rest_db': round(vr, 1), 'cut': cut})
    print('%7.2f %-20s score %.2f (other %.2f)  gain %.2f  voice/rest %+5.1f dB%s' % (t, val, s, other[0], g, vr, '  cut' if cut else ''))
if len(sys.argv) > 4:
    json.dump(out, open(sys.argv[4], 'w'), ensure_ascii=False, indent=1)
