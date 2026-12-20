# pie_cam_load_test.py - does the webcam stop when the game gets heavy? (2026-12-10, HANDOFF 3장 "웹캠 끊김 다시 (12/10)")
#   User 12/10 17:33: "게임 후반부의 버니와 게임의 속도가 빨리지면서 카메라도 끊기고 로딩이 많이걸려"
#   Play in L_JellyRoom (title) -> this opens L_MainStage inside Play -> runs pie_run_timeline.py (fake OSC: warm-up + all 20 cards,
#   CHECK off) -> keeps going LINGER s after the run (boss intro). Meanwhile, every second: Unreal frames per second, whole-PC CPU %,
#   GPU % (nvidia-smi, in a thread), the webcam process (runner_pose.py) CPU %, run speed and X.
#   Afterwards compare with that Play's pose_log.csv (frames per second of the webcam) - the runner's start time is saved.
# Use: SNT='pre' (pie_sound_test.py), StartPIE (L_JellyRoom), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_cam_load_test.py',encoding='utf-8').read(), {})
#   ~3 min. Do not read the log while it runs. Result Saved/ClaudeSurvey/cam/load.json, log 'CLAUDE| CLT'. Stop Play after 'stop'.
import unreal, os, time, json, threading, subprocess, ctypes
from ctypes import wintypes

ROOT = r'C:/UnrealProjects/Capstone1_Project/'
RUNTIME = ROOT + 'Saved/Fittory/Runtime/'
OUT = ROOT + 'Saved/ClaudeSurvey/cam/load.json'
LINGER = globals().get('LINGER', 45.0)
k32 = ctypes.windll.kernel32


def _L(*a):
    unreal.log('CLAUDE| CLT ' + ' '.join(str(x) for x in a))


def _ft(f):
    return (f.dwHighDateTime << 32 | f.dwLowDateTime) / 1e7


def sys_times():
    i, k, u = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
    k32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
    return _ft(i), _ft(k), _ft(u)


def proc_times(h):
    c, e, k, u = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
    if not k32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u)):
        return None
    return _ft(c) - 11644473600.0, _ft(k) + _ft(u)     # creation as unix time, cpu seconds


S = {'h': None, 'state': 'open', 't0': time.time(), 'rows': [], 'frames': 0, 'sec_t': time.time(), 'gpu': None, 'stop': False,
     'sys': sys_times(), 'proc': None, 'pid': None, 'runner_start': None, 'dir': None, 'run_end': None, 'timeline_on': False}


def gpu_loop():
    while not S['stop']:
        try:
            r = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu,clocks.gr,power.draw', '--format=csv,noheader,nounits'],
                               capture_output=True, text=True, timeout=3, creationflags=0x08000000)
            S['gpu'] = r.stdout.strip()
        except Exception as ex:
            S['gpu'] = 'err %s' % ex
        time.sleep(1.0)


def find_runner():
    best = None
    for d in os.listdir(RUNTIME):
        f = RUNTIME + d + '/status.json'
        if os.path.exists(f) and not os.path.exists(RUNTIME + d + '/stop'):
            t = os.path.getmtime(f)
            if best is None or t > best[0]:
                best = (t, d)
    if not best:
        return
    try:
        st = json.load(open(RUNTIME + best[1] + '/status.json'))
        pid = int(st.get('pid') or 0)
    except Exception:
        return
    if pid:
        h = k32.OpenProcess(0x1000, False, pid)      # PROCESS_QUERY_LIMITED_INFORMATION
        if h:
            S['pid'], S['proc'], S['dir'] = pid, h, best[1]
            pt = proc_times(h)
            S['runner_start'] = pt[0] if pt else None
            S['proc_cpu'] = pt[1] if pt else 0.0


def sample(w):
    now = time.time()
    span = now - S['sec_t']
    i, k, u = sys_times(); pi, pk, pu = S['sys']
    busy = (k - pk) + (u - pu) - (i - pi); total = (k - pk) + (u - pu)
    S['sys'] = (i, k, u)
    row = {'t': round(now, 2), 'ue_fps': round(S['frames'] / span, 1), 'cpu': round(100 * busy / total, 1) if total > 0 else None,
           'gpu': S['gpu']}
    S['frames'] = 0; S['sec_t'] = now
    if S['proc'] is None:
        find_runner()
    if S['proc'] is not None:
        pt = proc_times(S['proc'])
        if pt:
            row['runner_cpu'] = round(100 * (pt[1] - S['proc_cpu']) / span, 1)   # % of one core
            S['proc_cpu'] = pt[1]
    try:
        a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'))
        if a:
            row['speed'] = round(a[0].get_editor_property('RunSpeed')); row['x'] = round(a[0].get_actor_location().x)
        row['level'] = unreal.GameplayStatics.get_current_level_name(w)
    except Exception:
        pass
    S['rows'].append(row)


def stop(msg):
    S['state'] = 'done'; S['stop'] = True
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({'msg': msg, 'runner_dir': S['dir'], 'runner_pid': S['pid'], 'runner_start': S['runner_start'], 'rows': S['rows']},
              open(OUT, 'w'), indent=0)
    _L('stop:', msg, 'rows', len(S['rows']), 'dir', S['dir'])


def _tick(dt):
    try:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            stop('Play ended'); return
        S['frames'] += 1
        if time.time() - S['sec_t'] >= 1.0:
            sample(w)
        if S['state'] == 'open':
            unreal.GameplayStatics.open_level(w, 'L_MainStage', True, '')
            S['state'] = 'wait'; _L('open L_MainStage'); return
        if S['state'] == 'wait':
            if unreal.GameplayStatics.get_current_level_name(w) == 'L_MainStage' and \
                    unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')):
                g = {'CHECK': False, 'JUMP': False}
                exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/pie_run_timeline.py', encoding='utf-8').read(), g)
                S['timeline'] = g; S['state'] = 'run'; _L('timeline started')
            return
        if S['state'] == 'run':
            g = S['timeline']
            if g['S'].get('done') and S['run_end'] is None:
                S['run_end'] = time.time(); _L('timeline done')
            if S['run_end'] is not None and time.time() - S['run_end'] > LINGER:
                stop('done')
            elif time.time() - S['t0'] > 330:
                stop('timeout')
    except Exception:
        import traceback
        _L('ERROR', traceback.format_exc().replace('\n', ' / ')); stop('error')


threading.Thread(target=gpu_loop, daemon=True).start()
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started')
