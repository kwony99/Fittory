# pie_warmup_card_test.py - main stage PIE test for the hip-circle card (2026-11-23, HANDOFF 17)
# How: StartPIE on L_MainStage, then editor python:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_warmup_card_test.py',encoding='utf-8').read())
# 1) start screen: after the intro animation (2.6 s) reads Tile1's picture + shot 'start'
# 2) BeginMainStage -> StartWarmup: the action card must be visible with "태엽 감기!" / "허리 돌리기 5회" / T_UI_Warmup_Hip_Circle_Tile_Long, shot 'warm'
# 3) AddWarmup x5 (direct calls, 0.6 s apart): right after the 5th the card is gone (shot 'done') and the run starts
# 4) the first challenge (Trig_01_Steam, ~0.9 s later) shows its own card, and it must stay up (sampled ~every frame for 3.5 s, shot 'first')
# Result: Saved/ClaudeSurvey/warmcard/warmcard_test.json, log 'CLAUDE| WCT'. Stop with StopPIE afterwards.
# Shots only when the editor window is on screen (_safe_shot, HANDOFF 14-22). The camera preview panel shows the user: mask it before sharing.
import unreal, traceback, time, json, os
def _safe_shot(w, cmd='shot showui'):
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
        unreal.SystemLibrary.execute_console_command(w, cmd)
    else:
        unreal.log('CLAUDE| SHOT skipped (editor window minimized or not found)')
    return ok
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/warmcard'
os.makedirs(OUTD, exist_ok=True)
def _L(*a):
    unreal.log('CLAUDE| WCT ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'stage': 'wait', 'next': 0.0, 'adds': 0, 'warm_t': None, 'done_t': None, 'log': [], 'shots': []}
def _vis(wd):
    try:
        return str(wd.get_visibility()).split('.')[-1]
    except Exception:
        return 'err'
def _card(p):
    r = {}
    try:
        sw = p.get_editor_property('SubtitleWidget')
        r['card'] = _vis(sw.get_editor_property('ActionCard'))
        r['title'] = str(sw.get_editor_property('CardTitle').get_text())
        r['name'] = str(sw.get_editor_property('CardName').get_text())
        res = sw.get_editor_property('CardImage').get_editor_property('brush').get_editor_property('resource_object')
        r['img'] = res.get_name() if res else None
        r['result'] = _vis(sw.get_editor_property('CountdownImage'))
        r['cam'] = _vis(sw.get_editor_property('CameraPanel'))
    except Exception as e:
        r['err'] = str(e)[:160]
    r['warming'] = bool(p.get_editor_property('IsWarmingUp'))
    r['wind'] = p.get_editor_property('WindGauge')
    return r
def _save():
    with open(OUTD + '/warmcard_test.json', 'w', encoding='utf-8') as f:
        json.dump({'log': S['log'], 'shots': S['shots']}, f, ensure_ascii=False, indent=1)
def _stop(msg):
    S['stage'] = 'end'
    _save()
    unreal.unregister_slate_post_tick_callback(S['h'])
    _L('stop:', msg)
def _rec(tag, p, w=None, shot=False):
    st = _card(p)
    st['tag'] = tag; st['t'] = round(time.time() - S['t0'], 2)
    if shot and w is not None:
        st['shot'] = _safe_shot(w)
        S['shots'].append(tag)
    S['log'].append(st)
    _L(tag, json.dumps(st, ensure_ascii=False))
def _tick(dt):
    try:
        if S['stage'] == 'end':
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
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        if p is None or gm is None:
            return
        if S['stage'] == 'wait' and now - S['t0'] > 2.6:
            ms = gm.get_editor_property('MainStartWidget')
            t1 = None
            try:
                t1 = ms.get_editor_property('Tile1').get_editor_property('brush').get_editor_property('resource_object').get_name()
            except Exception as e:
                t1 = 'err ' + str(e)[:100]
            S['log'].append({'tag': 'start', 'tile1': t1, 't': round(now - S['t0'], 2)})
            _L('start tile1', t1)
            _safe_shot(w); S['shots'].append('start')
            S['stage'] = 'begin'; S['next'] = now + 0.6
            return
        if S['stage'] == 'begin' and now >= S['next']:
            gm.call_method('BeginMainStage')
            _L('BeginMainStage')
            S['stage'] = 'warmwait'
            return
        if S['stage'] == 'warmwait':
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now
                    _rec('warm_0', p)
                if now - S['warm_t'] > 1.0:
                    _rec('warm', p, w, shot=True)
                    S['stage'] = 'adds'; S['next'] = now + 1.0
            elif now - S['t0'] > 20:
                _stop('warm-up did not start')
            return
        if S['stage'] == 'adds' and now >= S['next']:
            p.call_method('AddWarmup')
            S['adds'] += 1
            _rec('add%d' % S['adds'], p)
            S['next'] = now + 0.6
            if S['adds'] >= 5:
                S['stage'] = 'done'; S['done_t'] = now
            return
        if S['stage'] == 'done':
            if 'done' not in S['shots'] and now - S['done_t'] > 0.25:
                _rec('done', p, w, shot=True)
            st = _card(p)
            act = bool(p.get_editor_property('ChallengeActive'))
            key = (st.get('card'), act, st.get('title'))
            if key != S.get('last_key'):
                st['active'] = act; st['tag'] = 'change'; st['t'] = round(now - S['t0'], 3); st['dt_done'] = round(now - S['done_t'], 3)
                S['log'].append(st)
                _L('change', json.dumps(st, ensure_ascii=False))
                S['last_key'] = key
                if act and S.get('first_t') is None:
                    S['first_t'] = now
            if S.get('first_t') is not None and 'first' not in S['shots'] and now - S['first_t'] > 1.0:
                _rec('first', p, w, shot=True)
            if now - S['done_t'] > 3.5:
                st = _card(p)
                st['run'] = bool(gm.get_editor_property('RunStarted'))
                st['tag'] = 'after'; st['t'] = round(now - S['t0'], 2)
                S['log'].append(st)
                _L('after', json.dumps(st, ensure_ascii=False))
                _stop('done')
            return
        if now - S['t0'] > 40:
            _stop('time limit')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
