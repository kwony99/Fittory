# bgm_prep.py - BGM 파일 손질 (컨테이너 파이썬: numpy · scipy · soundfile · librosa · pyloudnorm, 언리얼 아님) (2026-12-04, HANDOFF 31)
#  사운드 팀원 BGM WAV -> 게임용 사본 + 반복 구간 (MetaSound Wave Player 의 Loop Start / Loop Duration)
#   python3 bgm_prep.py <BGM 폴더> <나갈 폴더>            모든 *.wav
#   python3 bgm_prep.py <BGM 폴더> <나갈 폴더> BGM_05      이름에 BGM_05 가 든 것만
#  하는 일 (곡마다):
#   1) 이름 = 파일 이름에서 한글 앞까지 (BGM_01_Home_메인화면.wav -> BGM_01_Home)
#   2) 앞 무음 (완전한 0 근처) 을 자름
#   3) 박자 (librosa beat_track) 마다 화음 (chroma) · 음색 (mfcc) 을 뽑아, 반복 시작 S 와 끝 E 의 앞 8박 · 뒤 16박이
#      가장 닮은 짝을 찾음 (E - S = 8박의 배수, E 는 곡 끝 페이드 · 마무리 전, 반복 길이 >= 곡의 45 %).
#      점수가 1등 - 0.03 안인 짝 중 가장 긴 반복을 고름. 그다음 S · E 주변 박 자리 (onset) 를 맞대어 E 를 ±25 ms 안에서 맞춤
#   4) 파일 = 처음 ~ E. 마지막 2박 [E-C, E) 은 원래 소리를 줄이며 [S-C, S) 를 키워 섞음 (sin/cos) -> E 에서 S 로 넘어갈 때
#      이음새가 원래 곡의 S 직전 -> S 처럼 이어짐. 언리얼에서는 처음 한 번은 0 부터, 그다음은 S ~ E 를 반복
#   5) 크기: 반복 구간의 LUFS 를 TARGET_LUFS 로 맞춤 (게인을 파일에 넣음 — MetaSound Wave Player 는 웨이브의 Volume 을 안 씀)
#   6) 48 kHz · 16 bit 스테레오 WAV (TPDF 디더) + <나갈 폴더>/bgm_loops.json (S, E, 게인, 박자, 점수) + 이음새 그림 seam_<이름>.png
import sys, os, re, glob, json
import numpy as np, soundfile as sf, librosa, pyloudnorm as pyln
TARGET_LUFS = -16.0      # 파일 크기 (반복 구간). 게임 녹음에서는 배경음 슬라이더 0.6 일 때 약 -26 LUFS (HANDOFF 31-3)
SR_A, HOP = 22050, 256   # 분석용
PRE, POST = 8, 16        # 닮음을 볼 박 수 (S/E 앞, 뒤)
XF_BEATS = 2             # 이음새 크로스페이드 길이 (박)
MIN_FRAC = 0.45          # 반복 길이 최소 (곡 길이 대비)
def short_name(fn):
    b = os.path.splitext(os.path.basename(fn))[0]
    m = re.match(r'[A-Za-z0-9_]+', b)
    return m.group(0).rstrip('_') if m else b
def analyse(x, sr):
    y = librosa.resample(x.mean(axis=1), orig_sr=sr, target_sr=SR_A)
    oenv = librosa.onset.onset_strength(y=y, sr=SR_A, hop_length=HOP)
    tempo, bf = librosa.beat.beat_track(onset_envelope=oenv, sr=SR_A, hop_length=HOP, tightness=200)
    bt = librosa.frames_to_time(bf, sr=SR_A, hop_length=HOP)
    chroma = librosa.feature.chroma_cqt(y=y, sr=SR_A, hop_length=HOP)
    mfcc = librosa.feature.mfcc(y=y, sr=SR_A, hop_length=HOP, n_mfcc=20)[1:]
    rms = librosa.feature.rms(y=y, hop_length=HOP)[0]
    cs = librosa.util.sync(chroma, bf, aggregate=np.mean)
    ms = librosa.util.sync(mfcc, bf, aggregate=np.mean)
    rs = librosa.util.sync(rms[None, :], bf, aggregate=np.mean)[0]
    nb = min(cs.shape[1], len(bt))
    c = cs[:, :nb] / (np.linalg.norm(cs[:, :nb], axis=0, keepdims=True) + 1e-9)
    m = ms[:, :nb] - ms[:, :nb].mean(axis=1, keepdims=True)
    m /= (m.std(axis=1, keepdims=True) + 1e-9)
    m /= (np.linalg.norm(m, axis=0, keepdims=True) + 1e-9)
    S = 0.5 * (c.T @ c) + 0.5 * (m.T @ m)
    return bt[:nb], S, 20 * np.log10(rs[:nb] + 1e-9), float(np.atleast_1d(tempo)[0])
def onset_env_hi(x, sr, t0, t1):
    a, b = max(0, int(t0 * sr)), min(len(x), int(t1 * sr))
    seg = x[a:b].mean(axis=1)
    return librosa.onset.onset_strength(y=seg, sr=sr, hop_length=64)
def refine(x, sr, S_t, E_t, beat):
    # E 를 +-25 ms 안에서 옮겨 S 주변과 E 주변의 onset 모양이 가장 잘 겹치게
    w0, w1 = 2 * beat, 2 * beat
    a = onset_env_hi(x, sr, S_t - w0, S_t + w1)
    best = (-1e9, 0.0)
    for d in np.arange(-0.025, 0.0251, 0.0005):
        b = onset_env_hi(x, sr, E_t + d - w0, E_t + d + w1)
        n = min(len(a), len(b))
        if n < 10:
            continue
        aa, bb = a[:n] - a[:n].mean(), b[:n] - b[:n].mean()
        sc = float(np.dot(aa, bb) / (np.linalg.norm(aa) * np.linalg.norm(bb) + 1e-9))
        if sc > best[0]:
            best = (sc, float(d))
    return best
def seam_plot(loop_stream, sr, seam_t, path, title):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    a, b = int((seam_t - 4) * sr), int((seam_t + 4) * sr)
    seg = loop_stream[max(0, a):b].mean(axis=1)
    D = librosa.amplitude_to_db(np.abs(librosa.stft(seg, n_fft=2048, hop_length=256)), ref=np.max)
    fig, ax = plt.subplots(2, 1, figsize=(12, 6))
    librosa.display.specshow(D, sr=sr, hop_length=256, x_axis='time', y_axis='log', ax=ax[0])
    ax[0].axvline(4.0, color='w', ls='--'); ax[0].set_title(title)
    t = np.arange(len(seg)) / sr
    ax[1].plot(t, seg, lw=0.3); ax[1].axvline(4.0, color='r', ls='--'); ax[1].set_xlim(0, 8)
    plt.tight_layout(); plt.savefig(path, dpi=70); plt.close(fig)
def process(fn, outdir):
    import librosa.display  # noqa (seam_plot)
    name = short_name(fn)
    x, sr = sf.read(fn, dtype='float64', always_2d=True)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    # 1) 앞 무음
    amp = np.abs(x).max(axis=1)
    nz = np.nonzero(amp > 10 ** (-60 / 20))[0]
    lead = max(0, int(nz[0]) - int(0.005 * sr)) if len(nz) else 0
    x = x[lead:]
    bt, Smat, rdb, tempo = analyse(x, sr)
    nb = len(bt)
    beat = float(np.median(np.diff(bt)))
    med = float(np.median(rdb))
    endb = nb - 1
    while endb > 0 and rdb[endb] < med - 6:
        endb -= 1
    endb = max(0, endb - 2)          # 마무리 직전 2박도 피함
    dur = len(x) / sr
    C = XF_BEATS * beat
    cands = []
    for i in range(nb):
        if bt[i] < C + 0.05:
            continue
        for j in range(i + 32, endb + 1):
            if (j - i) % 8:
                continue
            L = bt[j] - bt[i]
            if L < MIN_FRAC * dur:
                continue
            lo, hi = max(-PRE, -i), min(POST, nb - j)
            if hi - lo < 12:
                continue
            ks = np.arange(lo, hi)
            cands.append((float(np.mean(Smat[i + ks, j + ks])), i, j))
    if not cands:
        raise RuntimeError('no loop candidate for ' + name)
    top = max(c[0] for c in cands)
    good = [c for c in cands if c[0] >= top - 0.03]
    good.sort(key=lambda c: (bt[c[2]] - bt[c[1]], c[0]), reverse=True)
    score, i, j = good[0]
    S_t, E_t = float(bt[i]), float(bt[j])
    osc, d = refine(x, sr, S_t, E_t, beat)
    E_t += d
    S_n, E_n, C_n = int(round(S_t * sr)), int(round(E_t * sr)), int(round(C * sr))
    C_n = min(C_n, S_n)
    # 4) 파일 = 0 ~ E, 끝 C 를 [S-C, S) 와 섞음
    y = x[:E_n].copy()
    r = np.linspace(0, 1, C_n, endpoint=False)[:, None]
    fo, fi = np.cos(r * np.pi / 2), np.sin(r * np.pi / 2)
    y[E_n - C_n:E_n] = x[E_n - C_n:E_n] * fo + x[S_n - C_n:S_n] * fi
    # 5) 크기 (반복 구간 기준)
    meter = pyln.Meter(sr)
    lufs_loop = meter.integrated_loudness(y[S_n:E_n])
    gain_db = TARGET_LUFS - lufs_loop
    y *= 10 ** (gain_db / 20)
    peak = float(20 * np.log10(np.abs(y).max() + 1e-12))
    if peak > -1.0:                    # 찢어지지 않게
        y *= 10 ** ((-1.0 - peak) / 20)
        gain_db += -1.0 - peak
        peak = -1.0
    if y.shape[0] > 0:                 # 맨 앞 5 ms 페이드 인 (딸깍 방지)
        n5 = min(int(0.005 * sr), y.shape[0])
        y[:n5] *= np.linspace(0, 1, n5)[:, None]
    # 6) 16 bit + TPDF 디더
    lsb = 1.0 / 32768
    dith = (np.random.default_rng(7).random(y.shape) - np.random.default_rng(8).random(y.shape)) * lsb
    out16 = np.clip(np.round((y + dith) * 32767), -32768, 32767).astype(np.int16)
    op = os.path.join(outdir, name + '.wav')
    sf.write(op, out16, sr, subtype='PCM_16')
    # 이음새 점검: 0 -> E 다음에 S 로 넘어가는 흐름을 만들어 이음새 앞뒤 0.5 초 크기 차이 + 그림
    yy = out16.astype(np.float64) / 32768
    stream = np.concatenate([yy[:E_n], yy[S_n:E_n], yy[S_n:S_n + int(6 * sr)]])
    seam = E_n / sr
    def db(a, b):
        s = stream[int(a * sr):int(b * sr)]
        return float(20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-12))
    jump = db(seam, seam + 0.5) - db(seam - 0.5, seam)
    seam_plot(stream, sr, seam, os.path.join(outdir, 'seam_%s.png' % name), '%s  E %.2f -> S %.2f  (score %.3f, onset %.2f)' % (name, E_t, S_t, score, osc))
    info = {'name': name, 'source': os.path.basename(fn), 'lead_trim_s': lead / sr, 'tempo': tempo, 'beat_s': beat,
            'loop_start_s': S_n / sr, 'loop_end_s': E_n / sr, 'loop_dur_s': (E_n - S_n) / sr, 'file_dur_s': E_n / sr,
            'orig_dur_s': dur + lead / sr, 'xfade_s': C_n / sr, 'score': score, 'onset_match': osc, 'e_shift_ms': d * 1000,
            'gain_db': gain_db, 'lufs_loop_before': lufs_loop, 'peak_db': peak, 'seam_jump_db': jump,
            'alts': [(round(c[0], 3), round(float(bt[c[1]]), 2), round(float(bt[c[2]]), 2)) for c in sorted(cands, reverse=True)[:5]]}
    print('%-24s S %7.2f  E %7.2f  loop %6.2f / %6.2f s  score %.3f  onset %.2f  shift %+.1f ms  gain %+.1f dB  peak %.1f  seam jump %+.1f dB' % (
        name, info['loop_start_s'], info['loop_end_s'], info['loop_dur_s'], info['orig_dur_s'], score, osc, d * 1000, gain_db, peak, jump))
    return info
if __name__ == '__main__':
    src, outdir = sys.argv[1], sys.argv[2]
    only = sys.argv[3] if len(sys.argv) > 3 else ''
    os.makedirs(outdir, exist_ok=True)
    jp = os.path.join(outdir, 'bgm_loops.json')
    allinfo = json.load(open(jp, encoding='utf-8')) if os.path.exists(jp) else {}
    for fn in sorted(glob.glob(os.path.join(src, '*.wav'))):
        if only and only not in os.path.basename(fn):
            continue
        info = process(fn, outdir)
        allinfo[info['name']] = info
    json.dump(allinfo, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
