# wake_rec_check.py - checks a recording of the wake scene (pie_wake_test.py 'flow' -> wkt_flow.wav), 2026-12-15, HANDOFF 67
#   python3 -I wake_rec_check.py <wkt_flow.wav> <Content/Movies folder> <voice folder (game copies)> [out.json] [--no-guide]
#   --no-guide: the run turned the hip before the wait, so the guide line (EN_04) is not said (pie_wake_test.py 'flow' does)
#   * the clips' own (machine) voices must be gone: every spoken part of Wake01 / 02 / 06 (times measured 12/13, design doc)
#     is slid over the recording (normalized cross-correlation); its best score must stay low
#   * the sound member's voices must be there, once each, in the scene's order: the first 0.6 s of each game copy
#   Prints a table, PASS / FAIL per check, writes out.json. Needs python3 + numpy + scipy + ffmpeg (not in the editor).
import sys, os, json, subprocess
import numpy as np
from scipy.signal import fftconvolve, resample_poly
from scipy.io import wavfile

rec_path, movies, voices = sys.argv[1:4]
args = [a for a in sys.argv[4:] if not a.startswith('--')]
out_path = args[0] if args else None
NO_GUIDE = '--no-guide' in sys.argv
SR = 16000
CLIP_TALK = {'Wake01': [(0.32, 2.00)], 'Wake02': [(0.08, 1.30), (1.70, 4.58), (4.98, 6.96)],
             'Wake06': [(2.58, 4.66), (5.28, 7.42), (7.46, 8.98)]}
ORDER = ['VO_BUNNY_S2_03', 'VO_BUNNY_S2_04', 'VO_BUNNY_S3_01', 'VO_BUNNY_EN_04', 'VO_BUNNY_S3_02_1', 'VO_BUNNY_S3_02_2',
         'VO_BUNNY_S3_02_3', 'VO_BUNNY_S4_01', 'VO_BUNNY_S4_05']
ORDER = [v for v in ORDER if not (NO_GUIDE and v == 'VO_BUNNY_EN_04')]
CLIP_MAX = 0.35               # a clip voice part scoring above this is still in the mix
VOICE_MIN = 0.5               # a bunny voice scoring below this is missing


def load_wav(p):
    sr, x = wavfile.read(p)
    x = x.astype(np.float64)
    if np.abs(x).max() > 2.0:
        x = x / 32768.0
    if x.ndim > 1:
        x = x.mean(axis=1)
    from math import gcd
    g = gcd(sr, SR)
    return resample_poly(x, SR // g, sr // g) if sr != SR else x


def load_mp4(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                       capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)


def ncc(x, h):
    h = h - h.mean()
    hn = np.sqrt((h ** 2).sum()) + 1e-12
    c = fftconvolve(x, h[::-1], mode='valid')
    n = len(h)
    e = np.concatenate([[0.0], np.cumsum(x ** 2)])
    s = np.concatenate([[0.0], np.cumsum(x)])
    var = np.maximum((e[n:] - e[:-n]) - n * ((s[n:] - s[:-n]) / n) ** 2, 1e-12)
    return c / (hn * np.sqrt(var))


rec = load_wav(rec_path)
res = {'rec_seconds': round(len(rec) / SR, 2), 'clip_parts': [], 'voices': [], 'checks': []}
print('recording %.1f s' % (len(rec) / SR))
for clip, parts in CLIP_TALK.items():
    a = load_mp4(os.path.join(movies, clip + '.mp4'))
    for t0, t1 in parts:
        h = a[int(t0 * SR):int(min(t1, t0 + 1.0) * SR)]
        sc = ncc(rec, h)
        k = int(np.argmax(sc))
        res['clip_parts'].append([clip, t0, round(float(sc[k]), 3), round(k / SR, 2)])
        print('  clip %s %.2f s  best %.3f at %.2f s' % (clip, t0, sc[k], k / SR))
found = []
for v in ORDER:
    x = load_wav(os.path.join(voices, v + '.wav'))
    nz = np.nonzero(np.abs(x) > 0.003)[0]
    h = x[nz[0]:nz[0] + int(0.6 * SR)] if len(nz) else x[:int(0.6 * SR)]
    sc = ncc(rec, h)
    k = int(np.argmax(sc))
    # a second place more than 1 s away from the best = played twice?
    mask = sc.copy(); mask[max(0, k - SR):k + SR] = -1
    k2 = int(np.argmax(mask))
    res['voices'].append([v, round(float(sc[k]), 3), round(k / SR, 2), round(float(mask[k2]), 3)])
    found.append((v, float(sc[k]), k / SR, float(mask[k2])))
    print('  voice %-18s best %.3f at %6.2f s  (2nd %.3f)' % (v, sc[k], k / SR, mask[k2]))


def chk(name, ok, info):
    res['checks'].append([name, bool(ok), info])
    print('%s %s %s' % ('PASS' if ok else 'FAIL', name, info))


worst = max(p[2] for p in res['clip_parts'])
chk('no clip (machine) voice in the mix (best < %.2f)' % CLIP_MAX, worst < CLIP_MAX, worst)
miss = [v for v, s, t, s2 in found if s < VOICE_MIN]
chk('every bunny voice is in the mix (score >= %.2f)' % VOICE_MIN, not miss, miss)
times = [t for v, s, t, s2 in found]
chk('bunny voices in the scene order', times == sorted(times), [round(t, 2) for t in times])
twice = [v for v, s, t, s2 in found if s2 >= VOICE_MIN]
chk('each bunny voice once', not twice, twice)
if out_path:
    json.dump(res, open(out_path, 'w'), indent=1)
print('RESULT pass %d fail %d' % (sum(1 for c in res['checks'] if c[1]), sum(1 for c in res['checks'] if not c[1])))
