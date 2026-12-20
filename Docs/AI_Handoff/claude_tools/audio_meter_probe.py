# audio_meter_probe.py - read only (2026-12-01, HANDOFF 22-10 "소리가 안 들릴 때"): what Windows actually receives, per playback
# device and per program, through the Windows audio API (WASAPI / Core Audio, ctypes):
#   every active playback device: id, device volume (0~1) + mute, peak level / every program sound session on it (UnrealEditor,
#   chrome, ...): state, program volume + mute, peak level. The Windows default output (Console role) is the one Unreal uses
#   when Play starts.
# During Play it also records Unreal's own mix (AudioMixerLibrary) and, with AM_SND=1, plays UI_Confirm every 0.8 s.
#   not in Play:  py AM_SEC=4; AM_SND=0; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/audio_meter_probe.py',encoding='utf-8').read())
#   in Play:      py AM_SEC=6; AM_SND=0; exec(...)   (game only)   /   AM_SND=1 (also the test click)
# -> Saved/ClaudeSurvey/p25/audio_meter.json (max peaks) + aud_meter_<AM_SND>.wav (Play only) + log 'CLAUDE| AUDM'
# Loudness of the wav: pyloudnorm in the container (12/01: start screen -38 LUFS, first 16 s of the main stage -28 LUFS,
# YouTube plays at about -14 LUFS).
import unreal, ctypes, uuid, json, os, time
from ctypes import wintypes, POINTER, byref, c_void_p, c_float, c_uint, c_long

AM_SEC = float(globals().get('AM_SEC', 5.0))
OUT = 'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/p25/audio_meter.json'
ole32 = ctypes.windll.ole32
k32 = ctypes.windll.kernel32

class GUID(ctypes.Structure):
    _fields_ = [('a', ctypes.c_ulong), ('b', ctypes.c_ushort), ('c', ctypes.c_ushort), ('d', ctypes.c_ubyte * 8)]

def G(s):
    g = GUID()
    ctypes.memmove(byref(g), uuid.UUID(s).bytes_le, 16)
    return g

CLSID_Enum = G('BCDE0395-E52F-467C-8E3D-C4579291692E')
IID_Enum = G('A95664D2-9614-4F35-A746-DE8DB63617E6')
IID_SessMgr2 = G('77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F')
IID_Ctl2 = G('bfb7ff88-7239-4fc9-8fa2-07c950be9c6d')
IID_Simple = G('87CE5498-68D6-44E5-9215-6DA47EF883D8')
IID_Meter = G('C02216F6-8C67-4B5B-9D00-D008E73E0064')
IID_EpVol = G('5CDF2C82-841E-4546-9722-0CF74078229A')

def call(p, idx, *args, argtypes=()):
    vt = ctypes.cast(p, POINTER(POINTER(c_void_p)))[0]
    f = ctypes.WINFUNCTYPE(c_long, c_void_p, *argtypes)(vt[idx])
    return f(p, *args)

def release(p):
    if p:
        call(p, 2)

def qi(p, iid):
    out = c_void_p()
    hr = call(p, 0, byref(iid), byref(out), argtypes=(POINTER(GUID), POINTER(c_void_p)))
    return out if hr == 0 else None

def activate(dev, iid):
    out = c_void_p()
    hr = call(dev, 3, byref(iid), 23, None, byref(out), argtypes=(POINTER(GUID), wintypes.DWORD, c_void_p, POINTER(c_void_p)))
    return out if hr == 0 else None

def peak(meter):
    v = c_float(0)
    call(meter, 3, byref(v), argtypes=(POINTER(c_float),))
    return v.value

def pname(pid):
    if pid == 0:
        return 'system sounds'
    h = k32.OpenProcess(0x1000, False, pid)
    if not h:
        return 'pid %d' % pid
    buf = ctypes.create_unicode_buffer(520)
    sz = wintypes.DWORD(520)
    ok = k32.QueryFullProcessImageNameW(h, 0, buf, byref(sz))
    k32.CloseHandle(h)
    return os.path.basename(buf.value) if ok else 'pid %d' % pid

ole32.CoInitializeEx(None, 2)
enum = c_void_p()
hr = ole32.CoCreateInstance(byref(CLSID_Enum), None, 23, byref(IID_Enum), byref(enum))
devs = []          # [(id, epvol, epmeter, [(pid, ctl2, simple, meter)])]
default_id = ''
if hr == 0:
    d = c_void_p()
    if call(enum, 4, 0, 0, byref(d), argtypes=(c_uint, c_uint, POINTER(c_void_p))) == 0:
        s = ctypes.c_wchar_p()
        call(d, 5, byref(s), argtypes=(POINTER(ctypes.c_wchar_p),))
        default_id = s.value
        release(d)
    col = c_void_p()
    call(enum, 3, 0, 1, byref(col), argtypes=(c_uint, c_uint, POINTER(c_void_p)))
    n = c_uint(0)
    call(col, 3, byref(n), argtypes=(POINTER(c_uint),))
    for i in range(n.value):
        dev = c_void_p()
        call(col, 4, i, byref(dev), argtypes=(c_uint, POINTER(c_void_p)))
        s = ctypes.c_wchar_p()
        call(dev, 5, byref(s), argtypes=(POINTER(ctypes.c_wchar_p),))
        did = s.value
        epv = activate(dev, IID_EpVol)
        epm = activate(dev, IID_Meter)
        sm = activate(dev, IID_SessMgr2)
        sess = []
        if sm:
            se = c_void_p()
            if call(sm, 5, byref(se), argtypes=(POINTER(c_void_p),)) == 0:
                sc = c_long(0)
                call(se, 3, byref(sc), argtypes=(POINTER(c_long),))
                for j in range(sc.value):
                    ctl = c_void_p()
                    call(se, 4, j, byref(ctl), argtypes=(c_long, POINTER(c_void_p)))
                    c2 = qi(ctl, IID_Ctl2)
                    pid = wintypes.DWORD(0)
                    if c2:
                        call(c2, 14, byref(pid), argtypes=(POINTER(wintypes.DWORD),))
                    sess.append((pid.value, ctl, qi(ctl, IID_Simple), qi(ctl, IID_Meter)))
        devs.append((did, epv, epm, sess))

R = {'default_render_console': default_id, 'devices': {}, 'samples': 0, 'play_world': False}
def snapshot(first):
    for did, epv, epm, sess in devs:
        D = R['devices'].setdefault(did, {'sessions': {}})
        if first and epv:
            sc, mu = c_float(0), wintypes.BOOL(0)
            call(epv, 9, byref(sc), argtypes=(POINTER(c_float),))
            call(epv, 15, byref(mu), argtypes=(POINTER(wintypes.BOOL),))
            D['device_volume'] = round(sc.value, 3)
            D['device_mute'] = bool(mu.value)
        if epm:
            D['device_peak_max'] = round(max(D.get('device_peak_max', 0.0), peak(epm)), 4)
        for pid, ctl, simple, meter in sess:
            key = '%s (%d)' % (pname(pid), pid)
            S = D['sessions'].setdefault(key, {})
            st = c_long(0)
            call(ctl, 3, byref(st), argtypes=(POINTER(c_long),))
            S['state'] = ['inactive', 'active', 'expired'][st.value] if 0 <= st.value <= 2 else st.value
            if first and simple:
                v, mu = c_float(0), wintypes.BOOL(0)
                call(simple, 4, byref(v), argtypes=(POINTER(c_float),))
                call(simple, 6, byref(mu), argtypes=(POINTER(wintypes.BOOL),))
                S['program_volume'] = round(v.value, 3)
                S['program_mute'] = bool(mu.value)
            if meter:
                S['peak_max'] = round(max(S.get('peak_max', 0.0), peak(meter)), 4)
    R['samples'] += 1

def finish():
    for did, epv, epm, sess in devs:
        for pid, ctl, simple, meter in sess:
            release(meter); release(simple); release(ctl)
        release(epv); release(epm)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    unreal.log('CLAUDE| AUDM done samples %d default %s world %s sounds %s wav %s' % (R['samples'], R['default_render_console'], R.get('world'), R.get('sounds_played'), R.get('wav')))
    for did, D in R['devices'].items():
        unreal.log('CLAUDE| AUDM dev %s vol %s mute %s peak %s' % (did[-40:], D.get('device_volume'), D.get('device_mute'), D.get('device_peak_max')))
        for k, S in D['sessions'].items():
            unreal.log('CLAUDE| AUDM    %s %s' % (k, json.dumps(S, ensure_ascii=False)))

AM_SND = int(globals().get('AM_SND', 1))      # 1 = also play UI_Confirm every 0.8 s, 0 = only listen to the game
REC_DIR = 'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/p25/'
snapshot(True)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
snd = unreal.load_asset('/Game/_Jelly/Sound/UI/UI_Confirm')
R['play_world'] = w is not None
if w is not None:
    R['world'] = w.get_name()
    unreal.AudioMixerLibrary.start_recording_output(w, AM_SEC + 1.0)
if not AM_SND:
    w_snd = None
else:
    w_snd = w
T = {'t0': time.time(), 'last': -9.0, 'last_snd': -9.0, 'sounds': 0}
def _tick(dt):
    try:
        t = time.time() - T['t0']
        if w_snd is not None and t - T['last_snd'] >= 0.8:
            gw = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            if gw is not None:
                unreal.GameplayStatics.play_sound2d(gw, snd)
                T['sounds'] += 1
            T['last_snd'] = t
        if t - T['last'] >= 0.1:
            snapshot(False)
            T['last'] = t
        if t >= AM_SEC:
            unreal.unregister_slate_post_tick_callback(T['h'])
            R['sounds_played'] = T['sounds']
            gw = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            if w is not None and gw is not None:
                unreal.AudioMixerLibrary.stop_recording_output(gw, unreal.AudioRecordingExportType.WAV_FILE, 'aud_meter_%d' % AM_SND, REC_DIR)
                R['wav'] = REC_DIR + 'aud_meter_%d.wav' % AM_SND
            finish()
    except Exception as e:
        unreal.unregister_slate_post_tick_callback(T['h'])
        unreal.log_warning('CLAUDE| AUDM error %r' % (e,))
T['h'] = unreal.register_slate_post_tick_callback(_tick)
unreal.log('CLAUDE| AUDM start, devices %d, play world %s' % (len(devs), R['play_world']))
