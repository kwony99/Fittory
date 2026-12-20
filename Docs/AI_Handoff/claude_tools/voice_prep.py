# voice_prep.py - the VOICE folder of the sound member -> game copies (2026-11-30, HANDOFF 23)
#   python3 voice_prep.py <VOICE folder> <out folder>
#   * name: the file name up to the first Korean part (VO_BUNNY_CO_07_LAST_마지막.wav -> VO_BUNNY_CO_07_LAST.wav)
#   * bunny files: the silence before the first sound is cut to 0.02 s (counts and shouts start on time). Drone files start
#     at once already. The end of a file is not touched. The originals are not changed.
#   * out/<BUNNY|DRONE>/<name>.wav, 44.1 kHz mono 16-bit as they came
import os, sys, wave, re
import numpy as np
src, dst = sys.argv[1], sys.argv[2]
LEAD = 0.02
THR = 0.003            # 'sound' = |sample| above -50 dB
n = 0
for root, ds, fs in os.walk(src):
    for f in sorted(fs):
        if not f.lower().endswith('.wav'):
            continue
        toks = f[:-4].split('_')
        keep = []
        for t in toks:
            if not re.fullmatch(r'[A-Za-z0-9]+', t):
                break
            keep.append(t)
        name = '_'.join(keep)
        who = 'DRONE' if name.startswith('VO_DRONE') else 'BUNNY'
        w = wave.open(os.path.join(root, f))
        prm = w.getparams()
        if prm.sampwidth != 2 or prm.nchannels != 1:
            raise SystemExit('unexpected format ' + f)
        x = np.frombuffer(w.readframes(prm.nframes), dtype=np.int16)
        w.close()
        cut = 0
        if who == 'BUNNY':
            nz = np.nonzero(np.abs(x.astype(float)) / 32768 > THR)[0]
            cut = max(0, int(nz[0] - LEAD * prm.framerate))
            x = x[cut:]
        os.makedirs(os.path.join(dst, who), exist_ok=True)
        o = wave.open(os.path.join(dst, who, name + '.wav'), 'wb')
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(prm.framerate)
        o.writeframes(x.tobytes()); o.close()
        print('%-24s cut %.3f s  len %.2f s' % (name, cut / prm.framerate, len(x) / prm.framerate))
        n += 1
print('files', n)
