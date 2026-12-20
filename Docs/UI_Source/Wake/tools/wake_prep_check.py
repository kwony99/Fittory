# wake_prep_check.py - checks what wake_prep.py made for the bunny wake scene (2026-12-13, HANDOFF 61)
#   python3 wake_prep_check.py <clips dir> <Play_v11.html> <out dir> <movies dir>
#   (out dir = Docs/UI_Source/Wake, movies dir = the files that go to Content/Movies)
# Prints PASS / FAIL per check and exits 1 when anything fails.
import sys, os, json, hashlib, subprocess, re, base64, io, wave
import numpy as np
from PIL import Image

CLIPS, HTML, OUT, MOV = sys.argv[1:5]
FAILS = []


def ok(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(info)) if info else ''))
    if not cond:
        FAILS.append(name)


def clip(n):
    for f in os.listdir(CLIPS):
        if f.startswith('%02d_' % n) and f.endswith('.mp4'):
            return os.path.join(CLIPS, f)
    raise FileNotFoundError('clip %02d' % n)


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def frames(path, idx):
    # decoded RGB frames at the given indexes (bt709 tv range, as tagged in the files)
    sel = '+'.join('eq(n\\,%d)' % i for i in idx)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', 'select=' + sel, '-vsync', '0',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8)
    return a.reshape(-1, 1080, 1920, 3)


def probe(path):
    js = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_entries',
                         'stream=codec_type,nb_read_frames,duration:format=duration', '-of', 'json', path],
                        capture_output=True, text=True).stdout
    return json.loads(js)


def wav(path):
    with wave.open(path) as w:
        n, ch, sr = w.getnframes(), w.getnchannels(), w.getframerate()
        a = np.frombuffer(w.readframes(n), np.int16).reshape(-1, ch).astype(np.float32).mean(1)
    return a, sr


def clip_audio(n):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', clip(n), '-vn', '-ac', '1', '-ar', '48000', '-f', 's16le', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32)


def html_media():
    s = open(HTML, encoding='utf-8').read()
    return [base64.b64decode(m.group(2)) for m in re.finditer(r'data:([a-z/0-9.+-]+);base64,([A-Za-z0-9+/=]+)', s)]


# ---- movies
for n in (1, 2, 3, 6, 7):
    ok('movie Wake%02d exists' % n, os.path.isfile(os.path.join(MOV, 'Wake%02d.mp4' % n)))
for n in (1, 2, 6):
    p = os.path.join(MOV, 'Wake%02d.mp4' % n)
    ok('movie Wake%02d = clip %02d (md5)' % (n, n), os.path.isfile(p) and md5(p) == md5(clip(n)))
for n in (3, 7):
    p = os.path.join(MOV, 'Wake%02d.mp4' % n)
    if not os.path.isfile(p):
        ok('movie Wake%02d loop x8' % n, False, 'missing'); continue
    pr = probe(p)
    st = pr['streams']
    v = [x for x in st if x['codec_type'] == 'video']
    ok('movie Wake%02d has no audio' % n, not [x for x in st if x['codec_type'] == 'audio'])
    ok('movie Wake%02d 768 frames' % n, v and int(v[0]['nb_read_frames']) == 768, v and v[0]['nb_read_frames'])
    ok('movie Wake%02d 25.6 s' % n, abs(float(pr['format']['duration']) - 25.6) < 0.03, pr['format']['duration'])
    a = frames(p, [0, 95, 96, 191, 672, 767])
    o = frames(clip(n), [0, 95])
    same = [int(np.abs(a[i].astype(int) - o[j].astype(int)).max()) for i, j in ((0, 0), (1, 1), (2, 0), (3, 1), (4, 0), (5, 1))]
    ok('movie Wake%02d copies are the original frames' % n, max(same) == 0, same)

# ---- pictures
T = os.path.join(OUT, 'textures')
p = os.path.join(T, 'T_Wake_Neutral.png')
if os.path.isfile(p):
    im = np.asarray(Image.open(p).convert('RGB')).astype(int)
    f0 = frames(clip(1), [0])[0].astype(int)
    ok('T_Wake_Neutral = clip 01 frame 0', im.shape == (1080, 1920, 3) and np.abs(im - f0).max() == 0)
    f3 = frames(clip(3), [0])[0].astype(int)
    ok('clip 01 frame 0 = clip 03 frame 0 (the lying neutral)', np.abs(f3 - f0).max() <= 2, np.abs(f3 - f0).max())
else:
    ok('T_Wake_Neutral exists', False)
media = html_media()
pngs = [m for m in media if m[:8] == b'\x89PNG\r\n\x1a\n']
for name, src in (('T_Wake_KeySheet', 0), ('T_Wake_MouthSheet', 1)):
    p = os.path.join(T, name + '.png')
    if not os.path.isfile(p):
        ok(name + ' exists', False); continue
    a = np.asarray(Image.open(p).convert('RGBA'))
    b = np.asarray(Image.open(io.BytesIO(pngs[src])).convert('RGBA'))
    ok(name + ' = HTML sheet (pixels)', a.shape == b.shape and (a == b).all(), a.shape)
ok('key sheet 960x576', os.path.isfile(os.path.join(T, 'T_Wake_KeySheet.png')) and Image.open(os.path.join(T, 'T_Wake_KeySheet.png')).size == (960, 576))
ok('mouth sheet 912x216', os.path.isfile(os.path.join(T, 'T_Wake_MouthSheet.png')) and Image.open(os.path.join(T, 'T_Wake_MouthSheet.png')).size == (912, 216))
for name in ('T_Wake_KeyArc', 'T_Wake_GoBtn', 'T_Wake_GoBtn_H', 'T_GH_Card_FullBody', 'T_GH_Card_Check'):
    p = os.path.join(T, name + '.png')
    good = os.path.isfile(p) and Image.open(p).mode == 'RGBA'
    if good:
        a = np.asarray(Image.open(p))[..., 3]
        good = (a == 0).any() and (a > 200).any()          # a real cut-out: clear and solid parts
    ok(name + ' RGBA cut-out', good)
mp = os.path.join(T, '_meta.json')
meta = json.load(open(mp)) if os.path.isfile(mp) else {}
for k in ('T_Wake_KeyArc', 'T_Wake_GoBtn', 'T_GH_Card_FullBody', 'T_GH_Card_Check'):
    ok('meta ' + k, k in meta and 'pos' in meta[k] and 'size' in meta[k], meta.get(k))
if 'T_Wake_GoBtn' in meta:
    w, h = meta['T_Wake_GoBtn']['size']
    ok('button about 613 x 115 on the 1920 screen', abs(w - 613) <= 12 and abs(h - 115) <= 8, (w, h))
for k in ('T_GH_Card_FullBody', 'T_GH_Card_Check'):
    if k in meta:
        ok(k + ' 102 high like the other card icons', meta[k]['size'][1] == 102, meta[k]['size'])

# ---- sounds
S = os.path.join(OUT, 'sounds')
for name, src, n, sec in (('S_Wake_Tick', 4, 4, 0.80), ('VO_BUNNY_WAKE_OneMore', 3, 5, 1.60)):
    p = os.path.join(S, name + '.wav')
    if not os.path.isfile(p):
        ok(name + ' exists', False); continue
    a, sr = wav(p)
    ok(name + ' %.2f s at 48 kHz' % sec, sr == 48000 and abs(len(a) / sr - sec) < 0.01, (sr, len(a) / sr))
    c = clip_audio(n)[:len(a)]
    m = min(len(a), len(c))
    r = float(np.corrcoef(a[:m], c[:m])[0, 1]) if m else 0
    ok(name + ' = clip %02d sound (corr > 0.95)' % n, r > 0.95, round(r, 4))

print('\n%d failed' % len(FAILS) if FAILS else '\nALL PASS')
sys.exit(1 if FAILS else 0)
