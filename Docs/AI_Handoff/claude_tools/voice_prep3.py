# voice_prep3.py - the 12/14 voice files of the sound member -> game copies (2026-12-14, HANDOFF 66)
#   python3 -I voice_prep3.py <bunny 12/14 folder> <bunny 12/03 reuse folder> <shadow 1.3 folder> <out folder>
#   * name: the file name up to the first Korean part (VO_BUNNY_TU_01_오블리크연습시작.wav -> VO_BUNNY_TU_01,
#     VO_SHADOW_1.3_04_지금받아던져.wav -> VO_SHADOW_04). Files already named VO_BUNNY_<ID>.wav are taken as they are.
#   * skipped: VO_BUNNY_M1_10 (슉!) - the sound member left it out ("자연스럽게 안 나와서"), its file is in the folder anyway
#   * shadow: only 04 .. 08 (01 .. 03 are in the game from the 12/05 mp3s of the same 1.3 voice)
#   * silence before the first sound -> 0.02 s (like voice_prep.py / voice_prep2.py). The end is not touched.
#   * level: each batch goes down by one gain so its median loudness = the 11/30 voices (-18.3 LUFS), the balance inside a
#     batch stays (voice_prep2.py did the same with -2.6 dB). Shadow: -2.3 dB = what the game copies of 01 .. 03 are under the
#     1.3 WAV masters of the same takes (measured by lining them up: 01 -2.77 dB, 02 -1.91 dB).
#   * out/<BUNNY|SHADOW>/<name>.wav, 44.1 kHz mono 16-bit. The originals are not changed. Prints a table (+ LEN for build_voice3.py).
import os, sys, re, wave, json
import numpy as np
import pyloudnorm as pyln
src_new, src_old, src_sh, dst = sys.argv[1:5]
LEAD = 0.02
THR = 0.003                 # 'sound' = |sample| above -50 dB
TARGET_LUFS = -18.3
SHADOW_GAIN_DB = -2.3
SKIP = {'VO_BUNNY_M1_10'}
meter = pyln.Meter(44100)
def read(p):
    w = wave.open(p); prm = w.getparams()
    if prm.sampwidth != 2 or prm.nchannels != 1 or prm.framerate != 44100:
        raise SystemExit('unexpected format %s %s' % (p, prm))
    x = np.frombuffer(w.readframes(prm.nframes), dtype=np.int16).astype(np.float64) / 32768.0
    w.close()
    return x
def lufs(x):
    return meter.integrated_loudness(np.concatenate([x, np.zeros(22050)]))
def trim(x):
    nz = np.nonzero(np.abs(x) > THR)[0]
    cut = max(0, int(nz[0] - LEAD * 44100))
    return x[cut:], cut / 44100.0
def gname(f):
    keep = []
    for t in f[:-4].split('_'):
        if not re.fullmatch(r'[A-Za-z0-9.]+', t):
            break
        keep.append(t)
    name = '_'.join(keep)
    m = re.fullmatch(r'VO_SHADOW_1\.3_(\d\d)', name)
    if m:
        return 'VO_SHADOW_' + m.group(1)
    if not re.fullmatch(r'VO_BUNNY_[A-Z0-9]+_\d\d', name):
        raise SystemExit('unexpected name ' + f)
    return name
def batch(folder, want):
    out = []
    for f in sorted(os.listdir(folder)):
        if not f.lower().endswith('.wav'):
            continue
        n = gname(f)
        if n in SKIP or not want(n):
            continue
        out.append((n, read(os.path.join(folder, f))))
    return out
def write(who, name, x):
    os.makedirs(os.path.join(dst, who), exist_ok=True)
    y = np.clip(np.round(x * 32768.0), -32768, 32767).astype(np.int16)
    o = wave.open(os.path.join(dst, who, name + '.wav'), 'wb')
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(44100); o.writeframes(y.tobytes()); o.close()
lens = {}
seen = set()
for label, folder, who, want, fixed in [
        ('bunny 12/14', src_new, 'BUNNY', lambda n: n.startswith('VO_BUNNY_'), None),
        ('bunny 12/03', src_old, 'BUNNY', lambda n: n.startswith('VO_BUNNY_'), None),
        ('shadow 1.3', src_sh, 'SHADOW', lambda n: n in ('VO_SHADOW_04', 'VO_SHADOW_05', 'VO_SHADOW_06', 'VO_SHADOW_07', 'VO_SHADOW_08'), SHADOW_GAIN_DB)]:
    items = batch(folder, want)
    if fixed is None:
        med = float(np.median([lufs(x) for _, x in items]))
        gain = TARGET_LUFS - med
    else:
        med, gain = float('nan'), fixed
    print('%s: %d files, median %.1f LUFS, gain %+.1f dB' % (label, len(items), med, gain))
    for name, x in items:
        if name in seen:
            raise SystemExit('two files for ' + name)
        seen.add(name)
        x, cut = trim(x)
        x = x * 10 ** (gain / 20.0)
        write(who, name, x)
        lens[name] = round(len(x) / 44100.0, 2)
        print('  %-18s cut %.3f s  len %.2f s  peak %.1f dB  %.1f LUFS' % (name, cut, lens[name], 20 * np.log10(np.abs(x).max()), lufs(x)))
json.dump(lens, open(os.path.join(dst, 'len3.json'), 'w'), indent=0, sort_keys=True)
print('files', len(lens))
