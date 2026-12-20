# sound_check.py - finds the game's sounds in a recording of the game mix (2026-11-28, HANDOFF 22)
#  Runs anywhere with python3 + numpy + scipy (not in the editor). For every source WAV (Saved/SoundSource/<CAT>/*.wav) it
#  slides the start of the sound over the recording (normalized cross-correlation) and lists where it matches.
#   python3 sound_check.py <recording.wav> <SoundSource dir> [out.json] [--thr 0.55]
#  A one-shot sound gives a sharp peak where it starts; a loop gives matches all the time it plays. Overlapping sounds lower the
#  score, so a threshold of about 0.5 - 0.6 finds a sound that plays on top of the ambience and the footsteps.
import sys, os, json, wave
import numpy as np
from scipy.signal import fftconvolve, resample_poly
def load(path):
    from scipy.io import wavfile
    sr, x = wavfile.read(path)
    x = x.astype(np.float64)
    if x.dtype.kind in 'iu' or np.abs(x).max() > 2.0:
        x = x / 32768.0
    if x.ndim > 1:
        x = x.mean(axis=1)
    return sr, x
def to_rate(x, sr, sr2):
    if sr == sr2:
        return x
    from math import gcd
    g = gcd(sr, sr2)
    return resample_poly(x, sr2 // g, sr // g)
def ncc(x, h):
    h = h - h.mean()
    hn = np.sqrt((h ** 2).sum()) + 1e-12
    c = fftconvolve(x, h[::-1], mode='valid')
    e = np.concatenate([[0.0], np.cumsum(x ** 2)])
    n = len(h)
    s = np.cumsum(np.concatenate([[0.0], x]))
    win_e = e[n:] - e[:-n]
    win_m = (s[n:] - s[:-n]) / n
    win_var = np.maximum(win_e - n * win_m ** 2, 1e-12)
    return c / (hn * np.sqrt(win_var))
def peaks(score, sr, thr, gap):
    out = []
    idx = np.where(score > thr)[0]
    if len(idx) == 0:
        return out
    g = int(gap * sr)
    start = idx[0]; best = idx[0]
    for i in idx[1:]:
        if i - best > g and i - start > g:
            out.append(best); start = i; best = i
        elif score[i] > score[best]:
            best = i
    out.append(best)
    return out
def template(x, sr, seconds=0.5):
    # the loudest 'seconds' long part near the start (skip leading silence)
    a = np.abs(x)
    thr = a.max() * 0.05
    i0 = int(np.argmax(a > thr))
    return x[i0:i0 + int(seconds * sr)], i0 / sr
def main():
    rec, src = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else None
    thr = float(sys.argv[sys.argv.index('--thr') + 1]) if '--thr' in sys.argv else 0.55
    sr, x = load(rec)
    dec = 4                                  # work at a quarter of the rate: 12 kHz is enough to tell the sounds apart
    x = resample_poly(x, 1, dec); sr_w = sr // dec
    res = {'recording': rec, 'sr': sr, 'seconds': round(len(x) / sr_w, 2), 'rms_db_per_s': [], 'found': {}}
    for k in range(0, len(x) - sr_w, sr_w):
        r = np.sqrt(np.mean(x[k:k + sr_w] ** 2)) + 1e-9
        res['rms_db_per_s'].append(round(20 * np.log10(r), 1))
    for cat in sorted(os.listdir(src)):
        d = os.path.join(src, cat)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith('.wav'):
                continue
            s2, h = load(os.path.join(d, f))
            h = to_rate(h, s2, sr_w)
            loop = f[:-4].endswith('_loop')
            tp, lead = template(h, sr_w, 1.0 if loop else 0.4)
            if len(tp) < sr_w * 0.05 or len(tp) >= len(x):
                continue
            sc = ncc(x, tp)
            pk = peaks(sc, sr_w, thr, 1.0 if loop else 0.25)
            res['found'][f[:-4]] = [[round(i / sr_w - lead, 2), round(float(sc[i]), 2)] for i in pk]
    txt = json.dumps(res, ensure_ascii=False, indent=1)
    if out:
        open(out, 'w', encoding='utf-8').write(txt)
    for k, v in res['found'].items():
        if v:
            print('%-28s %3d  %s' % (k, len(v), ' '.join('%.1f(%.2f)' % (a, b) for a, b in v[:14]) + (' ...' if len(v) > 14 else '')))
    print('not found:', [k for k, v in res['found'].items() if not v])
if __name__ == '__main__':
    main()
