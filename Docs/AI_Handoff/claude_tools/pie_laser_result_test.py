# pie_laser_result_test.py - Play test of the laser result subtitles (12/11 dawn, HANDOFF.md 55, build_laser_result.py). Changes nothing
# in the assets (it only blanks the subtitle text in Play so the same line said twice is seen twice).
#   pie_sound_test.py SNT='pre' first, L_MainStage open, StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_laser_result_test.py',encoding='utf-8').read(), {})
#   then StopPIE and SNT='post'. About 3 min.
# Drives the boss like pie_boss_moves_test.py (wind = squatdown held, part = oblique to the middle, throw = jumpsquat,
# punch = 1 crosscrunch per attack turn so the drone lives through 3 lasers). Laser rounds:
#   round 1: dodge all 3 shots          -> 피했다! after every shot, end 휴~ 버텼다!
#   round 2: dodge, stay (hit), dodge   -> 피했다! after shots 1 / 3 only, end 2발 피했어! 다음엔 다 피하자!
#   round 3: dodge, stay, stay          -> 피했다! after shot 1 only, end 1발 피했어! 다음엔 다 피하자!
# Checks: shot<k>_<n> (피했다! said only for a dodged shot), hits<k> (LaserHits), end<k> (the round's end line, never 앗, 따가워..!)
# Result: Saved/ClaudeSurvey/laser/laser_result_test.json, log 'CLAUDE| LRT'. Pictures ('shot showui', only when the editor window is up).
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/laser'
os.makedirs(OUTD, exist_ok=True)
DODGE = {1: [True, True, True], 2: [True, False, True], 3: [True, False, False]}
END = {1: '휴~ 버텼다!', 2: '2발 피했어! 다음엔 다 피하자!', 3: '1발 피했어! 다음엔 다 피하자!'}
ALL_HIT = '앗, 따가워..!'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| LRT ' + ' '.join(str(x) for x in a))
def _safe_shot(w, name):
    ok = False
    try:
        import ctypes, os as _os
        from ctypes import wintypes as _wt
        _u = ctypes.windll.user32
        _pid, _hs = _os.getpid(), []
        def _cb(h, l):
            p = _wt.DWORD()
            _u.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == _pid and _u.IsWindowVisible(h):
                n = _u.GetWindowTextLengthW(h)
                b = ctypes.create_unicode_buffer(n + 1)
                _u.GetWindowTextW(h, b, n + 1)
                if 'Unreal Editor' in b.value:
                    _hs.append(h)
            return True
        _u.EnumWindows(ctypes.WINFUNCTYPE(_wt.BOOL, _wt.HWND, _wt.LPARAM)(_cb), 0)
        ok = bool(_hs) and not any(_u.IsIconic(h) for h in _hs)
    except Exception:
        ok = False
    if ok:
        unreal.SystemLibrary.execute_console_command(w, 'shot showui')
        S['shots'].append([name, round(time.time() - S['t0'], 2)])
    return ok
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'events': [], 'last': {}, 'wins': 0, 'turn': 0, 'lasers': 0, 'shots': [], 'sub_names': None,
     'lines': [], 'res': {}, 'shot_t': None, 'shot_k': None}
def edge(key, val):
    old = S['last'].get(key)
    S['last'][key] = val
    return old, val
def plan(at, kind, arg):
    S['plan'].append((at, kind, arg))
    S['plan'].sort(key=lambda x: x[0])
def res(name, ok, info):
    S['res'][name] = ['PASS' if ok else 'FAIL', info]
    _L('check', name, 'PASS' if ok else 'FAIL', json.dumps(info, ensure_ascii=False, default=str))
def txt(wd, name):
    try:
        return str(wd.get_editor_property(name).get_text())
    except Exception:
        return None
def sub_now(sw):
    if S['sub_names'] is None:
        S['sub_names'] = [n for n in ('SpeakerText', 'NameText', 'SpeakerName', 'Speaker') if txt(sw, n) is not None]
    sp = txt(sw, S['sub_names'][0]) if S['sub_names'] else '?'
    return sp, txt(sw, 'SubtitleText')
def blank(sw):
    try:
        sw.get_editor_property('SubtitleText').set_text(unreal.Text(''))
    except Exception as e:
        _L('blank failed', e)
def lines_between(t0, t1):
    return [l.replace('\n', ' ') for (t, sp, l) in S['lines'] if t0 <= t <= t1]
EXPECT = ['shot%d_%d' % (k, n) for k in (1, 2, 3) for n in (1, 2, 3)] + ['hits1', 'end1', 'hits2', 'end2', 'hits3', 'end3']
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    for name in EXPECT:
        if name not in S['res']:
            S['res'][name] = ['FAIL', 'not reached']
    npass = sum(1 for v in S['res'].values() if v[0] == 'PASS')
    nfail = sum(1 for v in S['res'].values() if v[0] == 'FAIL')
    with open(OUTD + '/laser_result_test.json', 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'pass': npass, 'fail': nfail, 'results': S['res'], 'events': S['events'], 'lines': S['lines'],
                   'shots': S['shots']}, f, ensure_ascii=False, indent=1, default=str)
    _L('stop:', msg, 'pass', npass, 'fail', nfail, 'results', json.dumps({k: v[0] for k, v in S['res'].items()}))
def close_shot(t):
    # the shot that started at S['shot_t'] is over (next shot or the round's end): 피했다! only when it was dodged.
    # Times here are seconds since the test began (like the line log), not time.time()
    if S['shot_t'] is None:
        return
    k, n = S['shot_k']
    ls = lines_between(S['shot_t'] + 0.2, t)
    want = DODGE.get(k, [False] * 3)[n - 1]
    res('shot%d_%d' % (k, n), ('피했다!' in ls) == want, {'dodge': want, 'lines': ls})
    S['shot_t'] = None
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('no game world')
            return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        b = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        if p is None or b is None or gm is None or ar is None:
            return
        sw = p.get_editor_property('SubtitleWidget')
        if sw is None:
            return
        try:
            sw.get_editor_property('CameraPanel').set_render_opacity(0.0)      # the user's webcam stays out of the pictures
        except Exception:
            pass
        t = round(now - S['t0'], 2)
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage')
            S['begun'] = True
            return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now
                    S['next_hip'] = now + 2.0
                if S['hips'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle')
                    S['hips'] += 1
                    S['next_hip'] = now + 1.2
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now
            if now - S['t0'] > 45 and S['run_t'] is None:
                _stop('run did not start')
            return
        if S['tp_t'] is None:
            if now - S['run_t'] > 1.0:
                gm.call_method('DebugJumpToBoss')
                S['tp_t'] = now
            return
        if now - S['tp_t'] > 420:
            _stop('timeout')
            return
        won = bool(ar.get_editor_property('WindOn')); wins = ar.get_editor_property('WindWins')
        lon = bool(ar.get_editor_property('LaserOn')); shot = ar.get_editor_property('LaserShot')
        pm = ar.get_editor_property('PartMode'); ready = bool(ar.get_editor_property('ThrowReady'))
        att = bool(ar.get_editor_property('AttackOn'))
        blane = b.get_editor_property('CurrentLane')
        sp, line = sub_now(sw)
        o, n = edge('line', (sp, line))
        if o != n and line:
            S['lines'].append([t, sp, line])
            _L('line', sp, line)
        o, n = edge('won', won)
        if n and not o:
            S['events'].append([t, 'wind_on'])
            plan(now + 0.35, 'osc', ('squatdown', 1))
        if wins > S['wins']:
            S['wins'] = wins
            S['events'].append([t, 'wind_win'])
            plan(now + 0.6, 'osc', ('squatup', 1))
        o, n = edge('lon', lon)
        if n and not o:
            S['lasers'] += 1
            S['events'].append([t, 'laser_on', S['lasers'], 'blane', blane])
        if o and not n:
            k = S['lasers']
            close_shot(t)
            hits = ar.get_editor_property('LaserHits')
            S['events'].append([t, 'laser_off', k, 'hits', hits, 'gauge', p.get_editor_property('WindGauge')])
            if k in END:
                res('hits%d' % k, hits == DODGE[k].count(False), {'hits': hits, 'want': DODGE[k].count(False)})
                def chk_end(c, k=k, t0=t):
                    ls = lines_between(t0, t0 + 6.0)
                    res('end%d' % k, END[k] in ls and ALL_HIT not in ls and all(END[j] not in ls for j in END if j != k),
                        {'want': END[k], 'lines': ls})
                    _safe_shot(w, 'end%d' % k)
                    if k == 3:
                        plan(time.time() + 0.5, 'end', 'laser 3')
                plan(now + 6.0, 'fn', chk_end)
        o, n = edge('shot', shot)
        if lon and o is not None and o != n and n > 0:
            close_shot(t)
            k = S['lasers']
            S['shot_t'], S['shot_k'] = t, (k, n)
            S['events'].append([t, 'laser_shot', k, n, 'blane', blane])
            plan(now + 0.3, 'blank', None)
            if DODGE.get(k, [True] * 3)[n - 1]:
                plan(now + 1.15, 'dodge', None)
        o, n = edge('pm', pm)
        if o is not None and o != n:
            S['events'].append([t, 'part_mode', o, n, 'blane', blane])
            if n == 2 and blane != 0:
                plan(now + 0.6, 'osc', ('stretch', -1 if blane > 0 else 1))
        o, n = edge('ready', ready)
        if n and not o:
            plan(now + 1.8, 'osc', ('jumpsquat', 1))
        o, n = edge('att', att)
        if n and not o:
            S['turn'] += 1
            S['events'].append([t, 'attack_on', S['turn']])
            plan(now + 1.6, 'osc', ('crosscrunch', 1))
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, arg = item[1], item[2]
            if kind == 'osc':
                osc('/jelly/' + arg[0], arg[1])
                S['events'].append([t, 'osc', arg[0], arg[1], 'blane', blane])
            elif kind == 'dodge':
                d = 1 if blane <= 0 else -1
                osc('/jelly/stretch', d)
                S['events'].append([t, 'dodge', d, 'blane', blane])
            elif kind == 'blank':
                blank(sw)
                S['last']['line'] = (sp, '')
            elif kind == 'fn':
                arg({})
            elif kind == 'end':
                _stop('done ' + arg)
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
