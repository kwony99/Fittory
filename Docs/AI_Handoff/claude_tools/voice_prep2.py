# voice_prep2.py - the 12/05 voice files of the planning team -> game copies (2026-12-06, HANDOFF 32)
#   python3 voice_prep2.py <bunny wav folder> <shadow mp3 folder> <VO_DRONE_10 wav> <out folder>
#   * name: bunny = the file name up to the first Korean part (VO_BUNNY_BS_14_지금이야공격해.wav -> VO_BUNNY_BS_14),
#     shadow = 섀도우_1.3_<NN>_... -> VO_SHADOW_<NN>, drone = VO_DRONE_10
#   * bunny + shadow: the silence before the first sound is cut to 0.02 s (like voice_prep.py). The end is not touched.
#   * bunny: -2.6 dB. The new bunny files were mastered louder than the 11/30 set (median -15.7 LUFS against -18.3), so the
#     whole new set goes down by the difference (their balance among themselves stays). Shadow (-18.5) and drone 10 (-22.6,
#     the same as the other drone files) as they came.
#   * shadow mp3 -> 44.1 kHz mono 16-bit wav (ffmpeg)
#   * out/<BUNNY|DRONE|SHADOW>/<name>.wav. The originals are not changed.
import os, sys, re, wave, subprocess, tempfile
import numpy as np
bsrc, ssrc, dsrc, dst = sys.argv[1:5]
LEAD = 0.02
THR = 0.003                # 'sound' = |sample| above -50 dB
BUNNY_GAIN_DB = -2.6
def read(p):
    w = wave.open(p); prm = w.getparams()
    if prm.sampwidth != 2 or prm.nchannels != 1 or prm.framerate != 44100:
        raise SystemExit('unexpected format %s %s' % (p, prm))
    x = np.frombuffer(w.readframes(prm.nframes), dtype=np.int16).astype(np.float64) / 32768.0
    w.close()
    return x
def write(x, who, name):
    os.makedirs(os.path.join(dst, who), exist_ok=True)
    y = np.clip(np.round(x * 32768.0), -32768, 32767).astype(np.int16)
    o = wave.open(os.path.join(dst, who, name + '.wav'), 'wb')
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(44100); o.writeframes(y.tobytes()); o.close()
def trim(x):
    nz = np.nonzero(np.abs(x) > THR)[0]
    cut = max(0, int(nz[0] - LEAD * 44100))
    return x[cut:], cut / 44100.0
def done(who, name, x, cut, gain):
    pk = 20 * np.log10(np.abs(x).max())
    print('%-22s cut %.3f s  gain %+.1f dB  len %.2f s  peak %.1f dB' % (name, cut, gain, len(x) / 44100.0, pk))
n = 0
for f in sorted(os.listdir(bsrc)):
    if not f.lower().endswith('.wav'):
        continue
    keep = []
    for t in f[:-4].split('_'):
        if not re.fullmatch(r'[A-Za-z0-9]+', t):
            break
        keep.append(t)
    name = '_'.join(keep)
    if not name.startswith('VO_BUNNY_'):
        raise SystemExit('not a bunny file ' + f)
    x, cut = trim(read(os.path.join(bsrc, f)))
    x = x * 10 ** (BUNNY_GAIN_DB / 20.0)
    write(x, 'BUNNY', name); done('BUNNY', name, x, cut, BUNNY_GAIN_DB); n += 1
tmp = tempfile.mkdtemp()
for f in sorted(os.listdir(ssrc)):
    if not f.lower().endswith('.mp3'):
        continue
    m = re.search(r'_(\d\d)_', f)
    name = 'VO_SHADOW_' + m.group(1)
    wav = os.path.join(tmp, name + '.wav')
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(ssrc, f), '-ac', '1', '-ar', '44100', '-c:a', 'pcm_s16le', wav])
    x, cut = trim(read(wav))
    write(x, 'SHADOW', name); done('SHADOW', name, x, cut, 0.0); n += 1
x = read(dsrc)
write(x, 'DRONE', 'VO_DRONE_10'); done('DRONE', 'VO_DRONE_10', x, 0.0, 0.0); n += 1
print('files', n)
