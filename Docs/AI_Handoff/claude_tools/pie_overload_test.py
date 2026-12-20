# pie_overload_test.py - Play test: the drone says "출력 과부하." once per laser round (12/11 dawn, HANDOFF.md 58, build_overload_fix.py).
# Changes nothing in the assets.
#   pie_sound_test.py SNT='pre' first, L_MainStage open, StartPIE (PlayMode_InEditorFloating), wait about 3 s, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_overload_test.py',encoding='utf-8').read(), {})
#   about 75 s, then StopPIE and SNT='post'.
# Drives the boss like pie_laser_result_test.py: warm-up, B-key jump to the boss, wind = squatdown held, every laser shot dodged.
# StartBoxBurst runs only on the old box path (arena ShadowOn off; it is on, and Python cannot change it in Play), so after the
# natural round the test calls StartBoxBurst itself and watches 4.5 s.
# Checks:
#   'once'      first laser round end (LaserOn true -> false) + 9 s: "출력 과부하." shown exactly once (LaserEnd, DRONE_10 voice)
#   'box_quiet' StartBoxBurst called: no "출력 과부하." in the next 4.5 s (before the fix it showed it again, subtitle only)
#   'burst'     the box still bursts: bunny "앗, 상자가 터졌다! 부품이야!" in those 4.5 s and the arena PartCount went up
# Result: Saved/ClaudeSurvey/voice/overload_test.json, log 'CLAUDE| OVT'
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/voice'
os.makedirs(OUTD, exist_ok=True)
LINE = '출력 과부하.'
BOX_LINE = '앗, 상자가 터졌다! 부품이야!'
WINDOW = 9.0
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| OVT ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'events': [], 'last': {}, 'wins': 0, 'lines': [], 'res': {}, 'sub_names': None,
     'off_t': None, 'parts0': None}
EXPECT = ['once', 'box_quiet', 'burst']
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
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    for name in EXPECT:
        if name not in S['res']:
            S['res'][name] = ['FAIL', 'not reached']
    npass = sum(1 for v in S['res'].values() if v[0] == 'PASS')
    nfail = sum(1 for v in S['res'].values() if v[0] == 'FAIL')
    with open(OUTD + '/overload_test.json', 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'pass': npass, 'fail': nfail, 'results': S['res'], 'events': S['events'], 'lines': S['lines']},
                  f, ensure_ascii=False, indent=1, default=str)
    _L('stop:', msg, 'pass', npass, 'fail', nfail, 'results', json.dumps({k: v[0] for k, v in S['res'].items()}))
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
            sw.get_editor_property('CameraPanel').set_render_opacity(0.0)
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
        if now - S['tp_t'] > 180:
            _stop('timeout')
            return
        won = bool(ar.get_editor_property('WindOn')); wins = ar.get_editor_property('WindWins')
        lon = bool(ar.get_editor_property('LaserOn')); shot = ar.get_editor_property('LaserShot')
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
        if n and not o and S['off_t'] is None:
            S['parts0'] = ar.get_editor_property('PartCount')
            S['events'].append([t, 'laser_on', 'parts', S['parts0']])
        if o and not n and S['off_t'] is None:
            S['off_t'] = t
            S['events'].append([t, 'laser_off', 'hits', ar.get_editor_property('LaserHits')])
            def chk(c, t0=t):
                ls = [(sp_, l.replace('\n', ' ')) for (tt, sp_, l) in S['lines'] if t0 - 0.5 <= tt <= t0 + WINDOW]
                over = [x for x in ls if x[1] == LINE]
                res('once', len(over) == 1, {'count': len(over), 'speakers': [x[0] for x in over], 'lines': ls})
                plan(time.time() + 0.2, 'box', None)
            plan(now + WINDOW, 'fn', chk)
        o, n = edge('shot', shot)
        if lon and o is not None and o != n and n > 0:
            S['events'].append([t, 'laser_shot', n, 'blane', blane])
            plan(now + 1.15, 'dodge', None)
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
            elif kind == 'fn':
                arg({})
            elif kind == 'box':
                pb, tb = ar.get_editor_property('PartCount'), t
                S['events'].append([t, 'call StartBoxBurst', 'parts', pb, 'ShadowOn', ar.get_editor_property('ShadowOn')])
                ar.call_method('StartBoxBurst')
                def chk2(c, pb=pb, tb=tb):
                    ls = [(sp_, l.replace('\n', ' ')) for (tt, sp_, l) in S['lines'] if tb - 0.05 <= tt <= tb + 4.5]
                    res('box_quiet', not any(x[1] == LINE for x in ls), {'lines': ls})
                    parts = ar.get_editor_property('PartCount')
                    res('burst', any(x[1] == BOX_LINE for x in ls) and parts > pb,
                        {'box_line': any(x[1] == BOX_LINE for x in ls), 'PartCount': [pb, parts]})
                    plan(time.time() + 0.2, 'end', 'box')
                plan(now + 4.5, 'fn', chk2)
            elif kind == 'end':
                _stop('done ' + arg)
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
