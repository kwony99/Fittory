# pie_result_ui_test.py - (12/06 night, HANDOFF.md 38) Play test: new success / fail signs + no on-screen Print String
# L_MainStage, StartPIE, then:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_result_ui_test.py',encoding='utf-8').read())
# Fake OSC: BeginMainStage -> /jelly/hipcircle x5 -> card 1 answered (success), card 2 not answered (fail), card 3 answered,
# then stops. Checks (log 'CLAUDE| RUT', Saved/ClaudeSurvey/resultui/test_result.json):
#   result_ok    when a success shows: HUD CountdownImage visible with T_GH_Result_Success (render scale stays 0.4)
#   result_fail  when a fail shows: CountdownImage visible with T_GH_Result_Fail
#   result_gone  1.0 s later the CountdownImage is hidden again (0.8 s rule unchanged)
#   result_old   (fail only) an old UI-team result picture shows instead
# A photo is taken 0.15 s after each sign shows (editor window must be up, _safe_shot) - look at the top left: no debug text.
import unreal, time, socket, struct, json, os
OUTP = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/resultui/test_result.json'
os.makedirs(os.path.dirname(OUTP), exist_ok=True)
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
NEED = ['result_ok', 'result_fail', 'result_gone']
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| RUT ' + ' '.join(str(x) for x in a))
def _safe_shot(w, cmd='shot showui'):
    ok = False
    try:
        import ctypes, os as _os
        from ctypes import wintypes as _wt
        _u = ctypes.windll.user32; _pid, _hs = _os.getpid(), []
        def _cb(h, l):
            p = _wt.DWORD(); _u.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == _pid and _u.IsWindowVisible(h):
                n = _u.GetWindowTextLengthW(h); b = ctypes.create_unicode_buffer(n + 1); _u.GetWindowTextW(h, b, n + 1)
                if 'Unreal Editor' in b.value: _hs.append(h)
            return True
        _u.EnumWindows(ctypes.WINFUNCTYPE(_wt.BOOL, _wt.HWND, _wt.LPARAM)(_cb), 0)
        ok = bool(_hs) and not any(_u.IsIconic(h) for h in _hs)
    except Exception:
        ok = False
    if ok:
        unreal.SystemLibrary.execute_console_command(w, cmd)
    return ok
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips_sent': 0, 'next_hip': 0.0, 'run_t': None,
     'was_active': False, 'cards': 0, 'queue': [], 'checks': [], 'shots': [], 'showing': None, 'later': [], 'done': False}
def check(name, ok, info):
    S['checks'].append({'check': name, 'pass': bool(ok), 'info': info})
    _L('CHECK', name, 'PASS' if ok else 'FAIL', json.dumps(info, ensure_ascii=False))
def _stop(msg):
    S['done'] = True
    names = sorted({c['check'] for c in S['checks']})
    summary = {n: [sum(1 for c in S['checks'] if c['check'] == n and c['pass']), sum(1 for c in S['checks'] if c['check'] == n)] for n in names}
    missing = [n for n in NEED if n not in summary]
    green = not missing and all(v[0] == v[1] for v in summary.values())
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'green': green, 'summary': summary, 'missing': missing, 'checks': S['checks'], 'shots': S['shots']}, f, ensure_ascii=False, indent=1)
    unreal.unregister_slate_post_tick_callback(S['h'])
    _L('stop:', msg, 'GREEN' if green else 'RED', json.dumps(summary), 'missing', missing)
def sign_state(p):
    sub = p.get_editor_property('SubtitleWidget')
    img = sub.get_editor_property('CountdownImage')
    vis = img.get_visibility()
    res = img.get_editor_property('brush').get_editor_property('resource_object')
    sc = img.get_editor_property('render_transform').get_editor_property('scale')
    return vis not in (unreal.SlateVisibility.COLLAPSED, unreal.SlateVisibility.HIDDEN), (res.get_name() if res else None), round(sc.x, 3)
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('no game world'); return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        if p is None or gm is None:
            return
        S['w'] = w
        for item in list(S['later']):
            if now >= item[0]:
                S['later'].remove(item); item[1](p)
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage'); S['begun'] = True; _L('BeginMainStage'); return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now; S['next_hip'] = now + 2.5
                if S['hips_sent'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle'); S['hips_sent'] += 1; S['next_hip'] = now + 0.8
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now; _L('run started')
            if now - S['t0'] > 40 and S['run_t'] is None:
                _stop('run did not start')
            return
        # cards: 1 answered, 2 not answered, 3 answered
        active = p.get_editor_property('ChallengeActive'); act = str(p.get_editor_property('ChallengeAction'))
        if active and not S['was_active']:
            S['cards'] += 1
            answer = S['cards'] != 2
            if answer:
                if act == 'squat':
                    S['queue'] += [(now + 1.0, '/jelly/squatdown', 1), (now + 1.3, '/jelly/squatup', 1)]
                elif act.startswith('stretch'):
                    S['queue'] += [(now + 1.0, '/jelly/stretch', 1 if act == 'stretch_right' else -1)]
                elif act.startswith('jumpsquat'):
                    S['queue'] += [(now + 1.0, '/jelly/squatdown', 1), (now + 1.3, '/jelly/squatup', 1), (now + 1.45, '/jelly/jumpsquat', 1)]
            _L('card', S['cards'], act, 'answered' if answer else 'NOT answered')
        S['was_active'] = active
        for item in list(S['queue']):
            if now >= item[0]:
                S['queue'].remove(item); osc(item[1], item[2])
        # the sign
        vis, res, sc = sign_state(p)
        if vis and res and res.startswith('T_GH_Result') and S['showing'] is None:
            kind = 'result_ok' if res == 'T_GH_Result_Success' else 'result_fail'
            S['showing'] = kind
            want = 'T_GH_Result_Success' if kind == 'result_ok' else 'T_GH_Result_Fail'
            check(kind, res == want and sc == 0.4, {'card': S['cards'], 'texture': res, 'render_scale': sc})
            if kind not in S['shots']:
                def shoot(p2, kind=kind):
                    if _safe_shot(S['w']): S['shots'].append(kind)
                S['later'].append((now + 0.15, shoot))
            def gone(p2, kind=kind):
                v2, r2, _ = sign_state(p2)
                check('result_gone', not v2, {'after': kind, 'visible': v2, 'texture': r2})
                S['showing'] = None
            S['later'].append((now + 1.0, gone))
        if res and not res.startswith('T_GH_Result') and vis and S['showing'] is None and S['cards'] > 0:
            check('result_old', False, {'texture': res})
        if S['cards'] >= 3 and not active and S['showing'] is None and not S['queue'] and 'result_fail' in {c['check'] for c in S['checks']}:
            if sum(1 for c in S['checks'] if c['check'] == 'result_gone') >= 3:
                _stop('3 cards done'); return
        if now - S['run_t'] > 60:
            _stop('time limit')
    except Exception as ex:
        import traceback
        _L('ERR', traceback.format_exc().replace('\n', ' / ')[-600:]); _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
