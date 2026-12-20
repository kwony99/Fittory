# pie_gamehud_test.py - Play test of the new game HUD pieces (2026-11-30, HANDOFF 24)
# Start Play first (StartPIE, L_MainStage or L_JellyRoom), then editor python:
#   py GHT='hud'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_gamehud_test.py',encoding='utf-8').read())
# GHT='hud'   : start screen shot -> Begin (main or tutorial by level) -> calls the HUD directly: practice panel, real panel,
#               oblique practice, action cards (jump squat / oblique / squat / hip circle) with time bar, hold bar, wind gauge damage
# GHT='clear' : (L_JellyRoom) Begin -> teleport-free: calls BP_Player.TutorialEnd -> clear panel shot -> TutClearWidget check
# Each step records widget states (visibility, card icon + its size, texts) and takes 'shot showui' when the editor window is on screen.
# Result: Saved/ClaudeSurvey/p24/ght_<mode>.json, log 'CLAUDE| GHT'. StopPIE afterwards. Screenshots: Saved/Screenshots/WindowsEditor/.
import unreal, time, json, os
try:
    GHT
except NameError:
    GHT = 'hud'
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/p24'
os.makedirs(OUTD, exist_ok=True)
def _L(*a):
    unreal.log('CLAUDE| GHT ' + ' '.join(str(x) for x in a))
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
        _L('SHOT skipped (editor window minimized or not found)')
    return ok
TX = '/Game/_Jelly/UI/Textures/Tutorial/'
def tex(n):
    return unreal.load_asset(TX + n)
R = {'mode': GHT, 'log': [], 'shots': []}
S = {'h': None, 't0': time.time(), 'i': 0, 'next': 0.0}
def _vis(wd):
    try:
        return str(wd.get_visibility()).split('.')[-1]
    except Exception:
        return 'err'
def state(sw, p):
    r = {}
    for nm in ('ActionCard', 'ExercisePanel', 'CameraPanel', 'TimeBarBox', 'CountdownImage'):
        try:
            r[nm] = _vis(sw.get_editor_property(nm))
        except Exception as e:
            r[nm] = 'err'
    try:
        r['title'] = str(sw.get_editor_property('CardTitle').get_text()); r['name'] = str(sw.get_editor_property('CardName').get_text())
        b = sw.get_editor_property('CardImage').get_editor_property('brush'); ro = b.get_editor_property('resource_object')
        r['icon'] = ro.get_name() if ro else None
        r['icon_size'] = str(b.get_editor_property('image_size').export_text())
        r['bar'] = round(sw.get_editor_property('TimeBar').get_editor_property('percent'), 2)
    except Exception as e:
        r['card_err'] = str(e)[:120]
    try:
        ex = sw.get_editor_property('ExercisePanel')
        r['ex_title'] = str(ex.get_editor_property('TitleText').get_text()); r['ex_count'] = str(ex.get_editor_property('CountText').get_text())
        r['ex_now'] = str(ex.get_editor_property('CountNow').get_text()); r['ex_max'] = str(ex.get_editor_property('CountMax').get_text())
        ro = ex.get_editor_property('DemoImage').get_editor_property('brush').get_editor_property('resource_object'); r['ex_demo'] = ro.get_name() if ro else None
        r['ex_T'] = round(sw.get_editor_property('PanelT'), 2)
    except Exception as e:
        r['ex_err'] = str(e)[:120]
    try:
        r['wind'] = p.get_editor_property('WindGauge')
    except Exception:
        pass
    return r
def rec(tag, w, sw, p, shot=True):
    st = state(sw, p); st['tag'] = tag; st['t'] = round(time.time() - S['t0'], 2)
    if shot:
        st['shot'] = _safe_shot(w); R['shots'].append(tag)
    R['log'].append(st); _L(tag, json.dumps(st, ensure_ascii=False))
def save():
    open(OUTD + '/ght_%s.json' % GHT, 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1))
def stop(msg):
    S['i'] = 999; save()
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    _L('stop:', msg)
def plan_hud():
    T = unreal.Text
    def card(title, name, pic, bar):
        def f(c):
            c['sw'].call_method('ShowActionCard', (T(title), T(name), tex(pic)))
            if bar:
                c['sw'].call_method('StartTimeBar', (3.0,))
        return f
    return [
        (2.8, 'start', lambda c: None),
        (0.3, None, lambda c: c['gm'].call_method('BeginMainStage' if c['main'] else 'BeginTutorial')),
        (3.5, 'begun', lambda c: None),
        (0.1, None, lambda c: c['sw'].call_method('ShowDemo')),
        (1.2, 'practice', lambda c: None),
        (0.1, None, lambda c: c['sw'].call_method('SetGauge', (2, 5))),
        (1.2, 'real', lambda c: None),
        (0.1, None, lambda c: c['sw'].call_method('ShowObliquePractice')),
        (0.2, None, lambda c: c['sw'].call_method('SetObliqueCount')),
        (1.0, 'oblique', lambda c: None),
        (0.1, None, lambda c: c['sw'].call_method('HideGauge')),
        (0.1, None, card('3초 안에', '점프 스쿼트', 'T_UI_Squat_Tile_Long', True)),
        (1.2, 'card_jump', lambda c: None),
        (0.1, None, card('3초 안에', '오블리크 (옆구리운동)', 'T_UI_Oblique_Tile_Long', True)),
        (1.0, 'card_oblique', lambda c: None),
        (0.1, None, card('3초 안에', '스쿼트', 'T_UI_Squat_Tile_Long', False)),
        (1.0, 'card_squat_nobar', lambda c: None),
        (0.1, None, card('태엽 감기!', '허리 돌리기 5회', 'T_UI_Warmup_Hip_Circle_Tile_Long', False)),
        (0.1, None, lambda c: c['sw'].call_method('SetHoldBar', (0.6,))),
        (1.0, 'card_hip_hold', lambda c: None),
        (0.1, None, lambda c: c['sw'].call_method('HideActionCard')),
        (0.1, None, lambda c: (c['wg'].call_method('UpdateCells', (4,)), c['wg'].call_method('PlayDamage', (4,)))),
        (0.25, 'gauge_hit', lambda c: None),
        (1.0, 'gauge_after', lambda c: None),
    ]
def plan_clear():
    return [
        (2.8, 'start', lambda c: None),
        (0.3, None, lambda c: c['gm'].call_method('BeginTutorial')),
        (2.0, None, lambda c: c['p'].call_method('TutorialEnd')),
        (5.6, 'clear', lambda c: None),
        (0.5, 'clear2', lambda c: None),
    ]
PLAN = plan_hud() if GHT == 'hud' else plan_clear()
def _tick(dt):
    try:
        if S['i'] >= len(PLAN):
            if S['i'] < 999:
                stop('done')
            return
        now = time.time()
        if now < S['next']:
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            stop('no game world'); return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'); gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        if p is None or gm is None:
            return
        sw = p.get_editor_property('SubtitleWidget')
        c = {'p': p, 'gm': gm, 'sw': sw, 'main': bool(gm.get_editor_property('IsMainStage')), 'wg': sw.get_editor_property('WindGauge') if sw else None}
        delay, tag, fn = PLAN[S['i']]
        if S['next'] == 0.0:
            S['next'] = now + delay; return
        fn(c)
        if tag:
            if tag == 'clear' or tag == 'clear2':
                st = {'tag': tag, 't': round(now - S['t0'], 2)}
                try:
                    tw = gm.get_editor_property('TutClearWidget'); st['tut_clear_widget'] = bool(tw)
                    pc = unreal.GameplayStatics.get_player_controller(w, 0); st['cursor'] = bool(pc.get_editor_property('bShowMouseCursor'))
                except Exception as e:
                    st['err'] = str(e)[:120]
                st['shot'] = _safe_shot(w); R['shots'].append(tag); R['log'].append(st); _L(tag, json.dumps(st, ensure_ascii=False))
            else:
                rec(tag, w, sw, p, shot=True)
        S['i'] += 1
        S['next'] = now + (PLAN[S['i']][0] if S['i'] < len(PLAN) else 0)
    except Exception as e:
        import traceback
        _L('ERR', traceback.format_exc().replace('\n', ' / ')); stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', GHT)
