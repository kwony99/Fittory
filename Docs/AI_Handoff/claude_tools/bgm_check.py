# bgm_check.py - BGM 를 게임 녹음에서 확인 (컨테이너 파이썬: numpy · scipy · soundfile · pyloudnorm, 언리얼 아님) (2026-12-04, HANDOFF 31)
#  pie_sound_test.py 녹음 (snd_<mode>.wav + .json, 'Music' = 매니저가 트는 곡) 과 bgm_prep.py 가 만든 곡 파일로:
#   1) 곡이 바뀐 순간마다 그 곡의 첫 3초가 녹음에 나오는지 (정규화 상호상관, 12 kHz) -> 실제 시작 시각 · 점수
#   2) 크기: 곡마다 목소리 없는 구간의 LUFS (3초 창), 목소리 나는 동안의 LUFS
#   3) 'loop' 녹음: 곡이 처음부터 나온 자리 t0 를 찾고, 0.5초마다 "지금 나와야 할 곡 자리" (E 를 넘으면 S 로) 와 녹음을 맞대어
#      닮음 (상호상관) 을 잼 -> 이음새 (t0 + E) 앞뒤가 다른 곳만큼 높으면 반복이 끊김 없이 S 로 넘어간 것
#  python3 bgm_check.py <snd_x.wav> <snd_x.json> <곡 폴더 (BGM_xx.wav + bgm_loops.json)> [out.json]
import sys, os, json
import numpy as np, soundfile as sf
from scipy.signal import fftconvolve, resample_poly
import pyloudnorm as pyln
DEC = 4
def mono12(x, sr):
    m = x.mean(axis=1) if x.ndim > 1 else x
    return resample_poly(m, 1, DEC), sr // DEC
def ncc(x, h):
    h = h - h.mean()
    hn = np.sqrt((h ** 2).sum()) + 1e-12
    c = fftconvolve(x, h[::-1], mode='valid')
    n = len(h)
    e = np.concatenate([[0.0], np.cumsum(x ** 2)])
    s = np.cumsum(np.concatenate([[0.0], x]))
    var = np.maximum((e[n:] - e[:-n]) - n * ((s[n:] - s[:-n]) / n) ** 2, 1e-12)
    return c / (hn * np.sqrt(var))
def track_name(ms_name):
    return ms_name[3:] if ms_name and ms_name.startswith('MS_') else ms_name
def segments(watch, key):
    seg, cur, t0 = [], None, 0.0
    for t, k, v in watch:
        if k != key:
            continue
        if cur is not None:
            seg.append((t0, t, cur))
        cur, t0 = v, t
    if cur is not None:
        seg.append((t0, None, cur))
    return seg
def main():
    rec, jp, bdir = sys.argv[1], sys.argv[2], sys.argv[3]
    outp = sys.argv[4] if len(sys.argv) > 4 else None
    x, sr = sf.read(rec, dtype='float64', always_2d=True)
    J = json.load(open(jp, encoding='utf-8'))
    loops = json.load(open(os.path.join(bdir, 'bgm_loops.json'), encoding='utf-8'))
    m12, sr12 = mono12(x, sr)
    meter = pyln.Meter(sr)
    dur = len(x) / sr
    res = {'recording': rec, 'seconds': round(dur, 2), 'integrated_lufs': round(meter.integrated_loudness(x), 1)}
    print('recording %.1f s, integrated %.1f LUFS' % (dur, res['integrated_lufs']))
    files = {}
    def fileof(name):
        if name not in files:
            y, s2 = sf.read(os.path.join(bdir, name + '.wav'), dtype='float64', always_2d=True)
            files[name] = (y, s2)
        return files[name]
    def lufs(a, b):
        a, b = max(0.0, a), min(dur, b)
        if b - a < 0.5:
            return None
        v = meter.integrated_loudness(x[int(a * sr):int(b * sr)])
        return None if not np.isfinite(v) else round(float(v), 1)
    # 1) music starts
    starts = []
    watch = J.get('watch', [])
    for t, k, v in watch:
        if k == 'Music' and v:
            name = track_name(v)
            if name not in loops:
                continue
            y, s2 = fileof(name)
            ym, _ = mono12(y, s2)
            a = int(0.5 * sr12)
            tp = ym[a:a + 3 * sr12]
            lo, hi = max(0, int((t - 1.0) * sr12)), min(len(m12), int((t + 8.0) * sr12))
            if hi - lo <= len(tp):
                continue
            sc = ncc(m12[lo:hi], tp)
            i = int(np.argmax(sc))
            st = (lo + i) / sr12 - 0.5
            starts.append({'t_game': t, 'track': name, 'found_start': round(st, 2), 'delay': round(st - t, 2), 'score': round(float(sc[i]), 3)})
            print('  music %-24s set at %6.2f -> heard from %6.2f (%+.2f s) score %.2f' % (name, t, st, st - t, sc[i]))
    res['starts'] = starts
    # 2) loudness per music segment, voice / no voice
    voice_on = []
    for key in ('BunnyVoice', 'DroneVoice'):
        for a, b, v in segments(watch, key):
            if v:
                voice_on.append((a, b if b is not None else a + 3.0))
    def has_voice(a, b):
        return any(not (vb <= a or va >= b) for va, vb in voice_on)
    seg_l = []
    for a, b, v in segments(watch, 'Music'):
        b = b if b is not None else dur
        if not v or b - a < 4:
            continue
        quiet, loud = [], []
        for w0 in np.arange(a + 2.0, b - 3.0, 1.5):
            l = lufs(w0, w0 + 3.0)
            if l is None:
                continue
            (loud if has_voice(w0, w0 + 3.0) else quiet).append(l)
        item = {'track': track_name(v), 'from': a, 'to': round(b, 2),
                'lufs_no_voice_median': round(float(np.median(quiet)), 1) if quiet else None,
                'lufs_with_voice_median': round(float(np.median(loud)), 1) if loud else None, 'n': [len(quiet), len(loud)]}
        seg_l.append(item)
        print('  loudness %-24s %6.1f-%6.1f  no voice %s LUFS (%d)  with voice %s (%d)' % (item['track'], a, b, item['lufs_no_voice_median'],
              len(quiet), item['lufs_with_voice_median'], len(loud)))
    res['loudness'] = seg_l
    # 3) loop recording
    if J.get('loop_ms'):
        name = track_name(J['loop_ms'].split('.')[-1])
        info = loops[name]
        y, s2 = fileof(name)
        ym, _ = mono12(y, s2)
        S, E = info['loop_start_s'], info['loop_end_s']
        a = int(0.5 * sr12)
        sc = ncc(m12[:int(8 * sr12)], ym[a:a + 3 * sr12])
        t0 = (int(np.argmax(sc))) / sr12 - 0.5
        print('  loop test %s: file start heard at %.3f s (score %.2f), seam expected at %.2f s' % (name, t0, sc.max(), t0 + E))
        L = E - S
        rows = []
        win = int(0.5 * sr12)
        for tw in np.arange(t0 + 1.0, dur - 1.0, 0.5):
            p = tw - t0
            p = p if p < E else S + ((p - E) % L)
            i_r = int(tw * sr12); i_f = int(p * sr12)
            if i_f + win + 64 > len(ym) or i_r + win > len(m12):
                continue
            seg = m12[i_r:i_r + win]
            best = -1.0
            for lag in range(-24, 25, 2):          # +- 2 ms at 12 kHz
                j = i_f + lag
                if j < 0:
                    continue
                ref = ym[j:j + win]
                c = np.corrcoef(seg, ref)[0, 1]
                best = max(best, c)
            rows.append((round(float(tw), 2), round(float(p), 2), round(float(best), 3)))
        seam = t0 + E
        near = [r[2] for r in rows if abs(r[0] - seam) <= 2.0]
        before = [r[2] for r in rows if r[0] < seam - 2.0]
        after = [r[2] for r in rows if r[0] > seam + 2.0]
        res['loop'] = {'track': name, 't0': round(t0, 3), 'seam_t': round(seam, 2), 'corr_before_median': round(float(np.median(before)), 3) if before else None,
                       'corr_near_seam_min': round(float(np.min(near)), 3) if near else None,
                       'corr_near_seam_median': round(float(np.median(near)), 3) if near else None,
                       'corr_after_median': round(float(np.median(after)), 3) if after else None, 'rows': rows}
        print('  corr before seam (median) %s | near seam min %s median %s | after seam (median) %s' % (
            res['loop']['corr_before_median'], res['loop']['corr_near_seam_min'], res['loop']['corr_near_seam_median'], res['loop']['corr_after_median']))
        res['loop']['lufs_music_alone'] = lufs(t0 + 2.0, min(dur, t0 + 50.0))
        print('  music alone %s LUFS (slider default)' % res['loop']['lufs_music_alone'])
    if outp:
        json.dump(res, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if __name__ == '__main__':
    main()
