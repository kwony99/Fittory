# wake_voice_prep.py - the sound member's voices for the bunny wake scene -> game copies (2026-12-15, HANDOFF 67)
#   python3 -I wake_voice_prep.py <drive folder "01_스토리_튜토리얼 (태엽 감기 첫 만남)"> <out folder>
#   * takes VO_BUNNY_S2_03 / S2_04 / S3_01 / S3_02 / S4_01 / S4_05 / S4_06 (the 12/03 takes in that folder; the game had the
#     11/30 takes from Downloads/VOICE, except S2_04 = the 12/05 take, same as this one). S2_00 is left out: the user keeps
#     "온몸이 화면에 보이도록 서 줘." as a subtitle only (not a bunny line). Other files in the folder are not used.
#   * silence before the first sound -> 0.02 s, the end is not touched (like voice_prep3.py).
#   * level: one gain for the batch so its median loudness = -18.3 LUFS (the 11/30 voices), the balance inside stays.
#   * S3_02 "귀가 움직여… 팔도! 조금만 더, 조금만…" is also cut at its two pauses -> S3_02_1 / _2 / _3 (2nd, 3rd, 4th turn of
#     the wake scene), 5 ms fade at each cut.
#   * out/BUNNY/<name>.wav (44.1 kHz mono 16-bit) + out/wake_voice.json: len (s) of each file and 'next' = where the next
#     phrase starts in the game copy (s), for the subtitles that are split in two (S2_03, S2_04, S4_05).
import os, sys, re, wave, json
import numpy as np
import pyloudnorm as pyln
src, dst = sys.argv[1:3]
SR = 44100
LEAD = 0.02
THR = 0.003                 # 'sound' = |sample| above -50 dB
TARGET_LUFS = -18.3
WANT = ['VO_BUNNY_S2_03', 'VO_BUNNY_S2_04', 'VO_BUNNY_S3_01', 'VO_BUNNY_S3_02', 'VO_BUNNY_S4_01', 'VO_BUNNY_S4_05',
        'VO_BUNNY_S4_06']
# where the next phrase starts in the drive file (s, measured: the quiet gap before it is under -60 dB)
NEXT = {'VO_BUNNY_S2_03': 1.67,      # 앗! 보인다…! | 너 움직일 수 있구나. 다행이다…
        'VO_BUNNY_S2_04': 4.47,      # 근데 나는… … 안 움직여. | 으, 저 소리 점점 가까워지는데…
        'VO_BUNNY_S4_05': 3.26}      # 나 혼자서는 태엽이 금방 풀리니까… | 같이 가 줄 수 있어?
# S3_02 pauses (s, drive file): 귀가 움직여… [1.29 .. 1.54] 팔도! [2.29 .. 2.52] 조금만 더, 조금만…
S3_02_CUTS = [(1.29, 1.54), (2.29, 2.52)]
meter = pyln.Meter(SR)


def read(p):
    w = wave.open(p); prm = w.getparams()
    if prm.sampwidth != 2 or prm.nchannels != 1 or prm.framerate != SR:
        raise SystemExit('unexpected format %s %s' % (p, prm))
    x = np.frombuffer(w.readframes(prm.nframes), dtype=np.int16).astype(np.float64) / 32768.0
    w.close()
    return x


def lufs(x):
    return meter.integrated_loudness(np.concatenate([x, np.zeros(SR // 2)]))


def trim(x):
    nz = np.nonzero(np.abs(x) > THR)[0]
    cut = max(0, int(nz[0] - LEAD * SR))
    return x[cut:], cut / float(SR)


def fade(x):
    n = int(0.005 * SR)
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def gname(f):
    keep = []
    for t in f[:-4].split('_'):
        if not re.fullmatch(r'[A-Za-z0-9]+', t):
            break
        keep.append(t)
    return '_'.join(keep)


def write(name, x):
    os.makedirs(os.path.join(dst, 'BUNNY'), exist_ok=True)
    y = np.clip(np.round(x * 32768.0), -32768, 32767).astype(np.int16)
    o = wave.open(os.path.join(dst, 'BUNNY', name + '.wav'), 'wb')
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes(y.tobytes()); o.close()


files = {}
for f in sorted(os.listdir(src)):
    if f.lower().endswith('.wav') and gname(f) in WANT:
        if gname(f) in files:
            raise SystemExit('two files for ' + gname(f))
        files[gname(f)] = read(os.path.join(src, f))
miss = [n for n in WANT if n not in files]
if miss:
    raise SystemExit('missing ' + ', '.join(miss))
med = float(np.median([lufs(files[n]) for n in WANT]))
gain = TARGET_LUFS - med
print('wake voices: %d files, median %.1f LUFS, gain %+.1f dB' % (len(WANT), med, gain))
out = {'len': {}, 'next': {}}
for n in WANT:
    x, cut = trim(files[n])
    x = x * 10 ** (gain / 20.0)
    write(n, x)
    out['len'][n] = round(len(x) / float(SR), 2)
    if n in NEXT:
        out['next'][n] = round(NEXT[n] - cut, 2)
    print('  %-16s cut %.3f s  len %.2f s  peak %.1f dB  %.1f LUFS%s' % (
        n, cut, out['len'][n], 20 * np.log10(np.abs(x).max()), lufs(x),
        '  next %.2f s' % out['next'][n] if n in out['next'] else ''))
# S3_02 in three parts (from the drive file, same gain)
x = files['VO_BUNNY_S3_02'] * 10 ** (gain / 20.0)
edges = [0.0] + [b for _, b in S3_02_CUTS]
ends = [a for a, _ in S3_02_CUTS] + [len(x) / float(SR)]
for i, (a, b) in enumerate(zip(edges, ends)):
    seg = x[int(max(0.0, a - 0.02) * SR):int(min(len(x) / float(SR), b + 0.05) * SR)]
    seg, _ = trim(seg)
    seg = fade(seg)
    n = 'VO_BUNNY_S3_02_%d' % (i + 1)
    write(n, seg)
    out['len'][n] = round(len(seg) / float(SR), 2)
    print('  %-16s %.2f .. %.2f s  len %.2f s  peak %.1f dB' % (n, a, b, out['len'][n], 20 * np.log10(np.abs(seg).max())))
json.dump(out, open(os.path.join(dst, 'wake_voice.json'), 'w', encoding='utf-8'), indent=1, sort_keys=True)
print('files', len(out['len']))
