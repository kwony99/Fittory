# pie_card_boss_test.py - Play test of team feedback 3 + 5 (12/11 dawn, HANDOFF.md 59, build_card_boss_fix.py). Changes no asset.
#   pie_sound_test.py SNT='pre' first, L_MainStage open, StartPIE (PlayMode_InEditorFloating), wait about 3 s, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_card_boss_test.py',encoding='utf-8').read(), {})
#   about 75 s, then StopPIE and SNT='post'.
# Checks:
#   'bar_gray'     the HUD TimeBar's background (empty part) is gray
#   'warm_bar'     wind-up card: card shown with the bar visible at 0 % (gray)
#   'main_sign'    main run: the first card is left alone (missed) -> the fail sign still shows (running stage keeps signs)
#   'stay'         1.5 s after that result: card still shown, bar visible at 0 %
#   'end_hide'     B-key jump -> main run end: the card is gone
#   'hp_name'      boss HP bar shows "경비 드론" (NameText visible)
#   'boss_stay'    wind held to the win, 1.5 s later: card still shown, bar visible at 0 %
#   'boss_no_sign' from the jump to the end: the result sign (CountdownImage) never shows
# Result: Saved/ClaudeSurvey/card59/card_boss_test.json, log 'CLAUDE| CBT'
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/card59'
os.makedirs(OUTD, exist_ok=True)
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| CBT ' + ' '.join(str(x) for x in a))
EXPECT = ['bar_gray', 'warm_bar', 'main_sign', 'stay', 'end_hide', 'hp_name', 'boss_stay', 'boss_no_sign']
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'done': False,
     'res': {}, 'events': [], 'plan': [], 'last': {}, 'card1': None, 'res_t': None, 'sign_main': False, 'tp_t': None, 'end_t': None,
     'boss_signs': [], 'wins': 0, 'win_t': None}
def _safe_shot(w, name):
    # 'shot showui' only when the editor window is up (a minimized-window screenshot crashes UE 5.8 later, HANDOFF.md 14-22)
    ok = False
    try:
        import ctypes, os as _os
        from ctypes import wintypes as _wt
        _u = ctypes.windll.user32
        _pid, _hs = _os.getpid(), []
        def _cb(h, l):
            p_ = _wt.DWORD()
            _u.GetWindowThreadProcessId(h, ctypes.byref(p_))
            if p_.value == _pid and _u.IsWindowVisible(h):
                n_ = _u.GetWindowTextLengthW(h)
                b_ = ctypes.create_unicode_buffer(n_ + 1)
                _u.GetWindowTextW(h, b_, n_ + 1)
                if 'Unreal Editor' in b_.value:
                    _hs.append(h)
            return True
        _u.EnumWindows(ctypes.WINFUNCTYPE(_wt.BOOL, _wt.HWND, _wt.LPARAM)(_cb), 0)
        ok = bool(_hs) and not any(_u.IsIconic(h) for h in _hs)
    except Exception:
        ok = False
    if ok:
        unreal.SystemLibrary.execute_console_command(w, 'shot showui')
    S['events'].append([round(time.time() - S['t0'], 2), 'shot', name, ok])
    return ok
def res(name, ok, info):
    if name in S['res']:
        return
    S['res'][name] = ['PASS' if ok else 'FAIL', info]
    _L('check', name, 'PASS' if ok else 'FAIL', json.dumps(info, ensure_ascii=False, default=str))
def edge(key, val):
    old = S['last'].get(key)
    S['last'][key] = val
    return old, val
def plan(at, fn):
    S['plan'].append((at, fn)); S['plan'].sort(key=lambda x: x[0])
def vis(w):
    try:
        return str(w.get_visibility()).split('.')[-1].split(':')[0]
    except Exception:
        return str(w.get_editor_property('visibility')).split('.')[-1].split(':')[0]
def shown(w):
    return w is not None and vis(w) not in ('COLLAPSED', 'HIDDEN')
def card_state(sw):
    ac, bx, tb = sw.get_editor_property('ActionCard'), sw.get_editor_property('TimeBarBox'), sw.get_editor_property('TimeBar')
    return {'card': vis(ac), 'bar': vis(bx), 'pct': round(tb.get_editor_property('percent'), 3)}
def card_ok(cs):
    return cs['card'] not in ('COLLAPSED', 'HIDDEN') and cs['bar'] not in ('COLLAPSED', 'HIDDEN') and cs['pct'] == 0.0
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    if S['tp_t'] is not None and 'boss_no_sign' not in S['res']:
        res('boss_no_sign', not S['boss_signs'], {'signs': S['boss_signs']})
    for name in EXPECT:
        if name not in S['res']:
            S['res'][name] = ['FAIL', 'not reached']
    npass = sum(1 for v in S['res'].values() if v[0] == 'PASS')
    nfail = sum(1 for v in S['res'].values() if v[0] == 'FAIL')
    with open(OUTD + '/card_boss_test.json', 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'pass': npass, 'fail': nfail, 'results': S['res'], 'events': S['events']}, f, ensure_ascii=False, indent=1, default=str)
    _L('stop:', msg, 'pass', npass, 'fail', nfail, 'results', json.dumps({k: v[0] for k, v in S['res'].items()}))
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
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        if p is None or gm is None or ar is None:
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
            tb = sw.get_editor_property('TimeBar')
            c = tb.get_editor_property('widget_style').get_editor_property('background_image').get_editor_property('tint_color').get_editor_property('specified_color')
            rgb = [round(c.r, 3), round(c.g, 3), round(c.b, 3)]
            res('bar_gray', abs(rgb[0] - rgb[1]) < 0.05 and abs(rgb[1] - rgb[2]) < 0.06 and rgb[0] > 0.12, {'linear': rgb})
            gm.call_method('BeginMainStage')
            S['begun'] = True
            return
        cd = sw.get_editor_property('CountdownImage')
        o, n = edge('sign', shown(cd))
        if n and not o:
            S['events'].append([t, 'sign'])
            if S['tp_t'] is not None:
                S['boss_signs'].append(t)
            elif S['card1'] is not None:
                S['sign_main'] = True
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now
                    S['next_hip'] = now + 2.5
                if now - S['warm_t'] > 1.5 and 'warm_bar' not in S['res']:
                    cs = card_state(sw)
                    res('warm_bar', card_ok(cs), cs)
                if S['hips'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 1.2
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now
            if now - S['t0'] > 45 and S['run_t'] is None:
                _stop('run did not start')
            return
        if S['tp_t'] is None:
            ca = bool(p.get_editor_property('ChallengeActive'))
            o, n = edge('ca', ca)
            if n and not o and S['card1'] is None:
                S['card1'] = t
                S['events'].append([t, 'card1', str(p.get_editor_property('ChallengeAction'))])
            if o and not n and S['card1'] is not None and S['res_t'] is None:
                S['res_t'] = now
                S['events'].append([t, 'result1'])
            if S['res_t'] is not None and now - S['res_t'] > 1.5 and 'stay' not in S['res']:
                res('main_sign', S['sign_main'], {'sign_seen': S['sign_main']})
                cs = card_state(sw)
                res('stay', card_ok(cs), cs)
                _safe_shot(w, 'main_stay')
                gm.call_method('DebugJumpToBoss')
                S['tp_t'] = now
                S['events'].append([t, 'jump'])
            if now - S['run_t'] > 25 and S['tp_t'] is None:
                _stop('no first card result')
            return
        if now - S['tp_t'] > 120:
            _stop('timeout'); return
        if S['end_t'] is None and not gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') == 0:
            S['end_t'] = now
            S['events'].append([t, 'main_end'])
            def chk_end():
                cs = card_state(sw)
                res('end_hide', cs['card'] in ('COLLAPSED', 'HIDDEN'), cs)
            plan(now + 0.6, chk_end)
        hw = None
        try:
            hw = ar.get_editor_property('HPWidget')
        except Exception:
            pass
        if hw is not None and 'hp_name' not in S['res']:
            try:
                hr = hw.get_editor_property('HPRoot')
                if shown(hr):
                    nt, why = None, ''
                    try:
                        nt = hw.get_widget_from_name('NameText')
                    except Exception as e:
                        why = 'get_widget_from_name: %s' % str(e)[:160]
                    if nt is None:
                        try:
                            nt = hw.get_editor_property('NameText')
                        except Exception as e:
                            why += ' / property: %s' % str(e)[:120]
                    txt = str(nt.get_text()) if nt is not None else None
                    res('hp_name', txt == '경비 드론' and shown(nt), {'text': txt, 'vis': vis(nt) if nt is not None else None,
                                                                    'why': why, 'widget_class': hw.get_class().get_path_name()})
            except Exception as e:
                res('hp_name', False, {'err': str(e)[:120]})
        won = bool(ar.get_editor_property('WindOn')); wins = ar.get_editor_property('WindWins')
        o, n = edge('won', won)
        if n and not o:
            S['events'].append([t, 'wind_on'])
            plan(now + 0.35, lambda: osc('/jelly/squatdown'))
        if wins > S['wins']:
            S['wins'] = wins
            S['events'].append([t, 'wind_win'])
            plan(now + 0.6, lambda: osc('/jelly/squatup'))
            def chk_boss():
                cs = card_state(sw)
                res('boss_stay', card_ok(cs), cs)
                _safe_shot(w, 'boss_stay')
                plan(time.time() + 0.5, lambda: _stop('done'))
            plan(now + 1.5, chk_boss)
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            item[1]()
            if S['done']:
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
