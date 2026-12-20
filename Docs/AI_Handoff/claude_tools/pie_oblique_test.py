# pie_oblique_test.py - Play test of the oblique left / right pictures and names (2026-12-06, HANDOFF 35, build_oblique_sides.py)
# Start Play first (StartPIE in L_JellyRoom or L_MainStage), then editor python:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_oblique_test.py',encoding='utf-8').read())
# Plan: start screen -> Begin (tutorial / main by level) -> (tutorial only) BP_Player.StartObliquePractice -> demo picture must be
#   T_GH_Demo_Oblique_R + right text -> OnStretch(+1) (right done) -> _L + left text -> OnStretch(-1) (left done)
#   -> BP_Player.StartChallenge stretch_right / stretch_left / squat with the level's old card name 'oblique (옆구리운동)'
#   -> card name '오른쪽 오블리크' + T_GH_Card_Oblique_R, '왼쪽 오블리크' + _L, squat keeps its own name and icon
#   -> WBP_Subtitle.ShowActionCard '오블리크로 피하기' (boss laser card) -> the plain oblique icon.
# Each step records card / panel state, PASS / FAIL against what it expects, and 'shot showui' only when the editor window is up.
# Result: Saved/ClaudeSurvey/oblique/pie_oblique_<level>.json, log 'CLAUDE| OBT'. StopPIE afterwards.
# 🆕 12/15 (HANDOFF 71): after both sides the demo picture must NOT change again (user: "두 번 하고 나면 예시 사진이 한 번 더 바뀌어"):
#   'after_both_1' / 'after_both_2' (0.3 s / 0.8 s after the second side, the panel is still up) = the picture of the side done last.
#   Options in the exec dict: ORDER 'rl' (default: right first, as the panel asks) or 'lr' (left first: the right picture stays
#   all the way), CARDS False = only the practice (no card steps). Result file gets '_lr' / '_nocards' in its name.
#   The tutorial plan now first leaves the title (TitleStart) and the opening video (OpeningEnd), so the pictures show the panel.
import unreal, time, json, os
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/oblique'
os.makedirs(OUTD, exist_ok=True)
def _L(*a):
    unreal.log('CLAUDE| OBT ' + ' '.join(str(x) for x in a))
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
GH = '/Game/_Jelly/UI/Textures/GameHUD/'
R = {'log': [], 'pass': 0, 'fail': 0}
S = {'h': None, 't0': time.time(), 'i': 0, 'next': 0.0, 'level': ''}
def _vis(wd):
    try:
        return str(wd.get_visibility()).split('.')[-1]
    except Exception:
        return 'err'
def state(sw):
    r = {}
    try:
        r['card'] = _vis(sw.get_editor_property('ActionCard'))
        r['name'] = str(sw.get_editor_property('CardName').get_text())
        ro = sw.get_editor_property('CardImage').get_editor_property('brush').get_editor_property('resource_object')
        r['icon'] = ro.get_name() if ro else None
    except Exception as e:
        r['card_err'] = str(e)[:120]
    try:
        ex = sw.get_editor_property('ExercisePanel')
        r['panel'] = _vis(ex)
        ro = ex.get_editor_property('DemoImage').get_editor_property('brush').get_editor_property('resource_object')
        r['demo'] = ro.get_name() if ro else None
        r['instruction'] = str(ex.get_editor_property('Instruction').get_text())
    except Exception as e:
        r['panel_err'] = str(e)[:120]
    return r
def check(tag, st, want):
    bad = {k: [v, st.get(k)] for k, v in want.items() if (v not in str(st.get(k)) if k == 'instruction' else st.get(k) != v)}
    if bad:
        R['fail'] += 1; st['FAIL'] = bad
    else:
        R['pass'] += 1; st['PASS'] = True
def save():
    open(OUTD + '/pie_oblique_%s%s.json' % (S['level'] or 'x', SUFFIX), 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1))
def stop(msg):
    S['i'] = 999; save()
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    _L('stop:', msg, 'pass', R['pass'], 'fail', R['fail'])
def challenge(action):
    def f(c):
        pic = unreal.load_asset('/Game/_Jelly/UI/Textures/Tutorial/T_UI_Oblique_Tile_Long')
        args = [action, 3.0, unreal.Text('오블리크 (옆구리운동)' if action.startswith('stretch') else '스쿼트'), pic]
        for line in ('test line', unreal.Text('test line')):
            try:
                c['p'].call_method('StartChallenge', tuple(args + [line])); return
            except Exception as e:
                last = e
        raise last
    return f
def wait_warmup(c):
    # 'wait' = try again next tick (max 15 s): the warm-up panel (hip circle demo) must be up before the practice opens
    try:
        ro = c['sw'].get_editor_property('ExercisePanel').get_editor_property('DemoImage').get_editor_property('brush').get_editor_property('resource_object')
        if ro and 'HipCircle' in ro.get_name():
            _L('warm-up panel up after', round(time.time() - S['t0'], 2)); return None
    except Exception:
        pass
    return 'wait' if time.time() - S['t0'] < 25 else None
def side(d):
    return lambda c: c['p'].call_method('OnStretch', (d,))
try:
    ORDER
except NameError:
    ORDER = 'rl'
try:
    CARDS
except NameError:
    CARDS = True
SUFFIX = ('' if ORDER == 'rl' else '_' + ORDER) + ('' if CARDS else '_nocards')
DR, DL = 'T_GH_Demo_Oblique_R', 'T_GH_Demo_Oblique_L'
if ORDER == 'lr':
    # left first: the panel asks for the right side, so the right picture stays (left done -> right still to do -> right)
    SIDES = [(0.2, None, None, side(-1)),
             (1.2, 'practice_after_left', {'demo': DR, 'instruction': '오른쪽'}, lambda c: None),
             (0.2, None, None, side(1)),
             (0.3, 'after_both_1', {'demo': DR, 'instruction': '오른쪽'}, lambda c: None),
             (0.5, 'after_both_2', {'demo': DR, 'instruction': '오른쪽'}, lambda c: None)]
else:
    SIDES = [(0.2, None, None, side(1)),
             (1.2, 'practice_left', {'demo': DL, 'instruction': '왼쪽'}, lambda c: None),
             (0.2, None, None, side(-1)),
             (0.3, 'after_both_1', {'demo': DL, 'instruction': '왼쪽'}, lambda c: None),
             (0.5, 'after_both_2', {'demo': DL, 'instruction': '왼쪽'}, lambda c: None)]
def title_off(c):
    # 12/15: the tutorial map now starts on the title (49장) + opening video: get past both so the panel is not hidden behind them
    try:
        if c['gm'].get_editor_property('TitleOn'):
            c['gm'].call_method('TitleStart')
    except Exception as e:
        _L('title_off', e)
def opening_off(c):
    try:
        if c['gm'].get_editor_property('OpeningOn'):
            c['gm'].call_method('OpeningEnd')
    except Exception as e:
        _L('opening_off', e)
PLAN_TUT = [
    (2.8, None, None, title_off),
    (0.5, None, None, opening_off),
    (0.3, None, None, lambda c: c['gm'].call_method('BeginTutorial')),
    (0.5, None, None, wait_warmup),     # the warm-up panel comes 4 ~ 7 s after Begin; opening the practice before it lost the race
    (1.0, None, None, lambda c: c['p'].call_method('StartObliquePractice')),
    (1.5, 'practice_right', {'demo': 'T_GH_Demo_Oblique_R', 'instruction': '오른쪽'}, lambda c: None),
] + SIDES + [
    (2.0, 'practice_done', {}, lambda c: None),
]
PLAN_CARDS = [
    (0.3, None, None, challenge('stretch_right')),
    (0.8, 'card_right', {'name': '오른쪽 오블리크', 'icon': 'T_GH_Card_Oblique_R'}, lambda c: None),
    (4.5, None, None, challenge('stretch_left')),
    (0.8, 'card_left', {'name': '왼쪽 오블리크', 'icon': 'T_GH_Card_Oblique_L'}, lambda c: None),
    (4.5, None, None, challenge('squat')),
    (0.8, 'card_squat', {'name': '스쿼트'}, lambda c: None),
    (4.5, None, None, lambda c: c['sw'].call_method('ShowActionCard', (unreal.Text('3초 안에'), unreal.Text('오블리크로 피하기'),
                                                                       unreal.load_asset(GH + 'T_GH_Card_Oblique')))),
    (0.8, 'card_boss', {'name': '오블리크로 피하기', 'icon': 'T_GH_Card_Oblique'}, lambda c: None),
]
PLAN_MAIN = [
    (2.8, None, None, lambda c: None),
    (0.3, None, None, lambda c: c['gm'].call_method('BeginMainStage')),
    (3.0, None, None, lambda c: None),
]
PLAN = []
def _tick(dt):
    global PLAN
    try:
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            stop('no game world'); return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'); gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        if p is None or gm is None:
            return
        if not PLAN:
            main = bool(gm.get_editor_property('IsMainStage'))
            S['level'] = 'main' if main else 'tutorial'
            PLAN = (PLAN_MAIN if main else PLAN_TUT) + (PLAN_CARDS if CARDS else [])
            _L('level', S['level'], 'steps', len(PLAN))
        if S['i'] >= len(PLAN):
            if S['i'] < 999:
                stop('done')
            return
        if now < S['next']:
            return
        sw = p.get_editor_property('SubtitleWidget')
        c = {'p': p, 'gm': gm, 'sw': sw}
        delay, tag, want, fn = PLAN[S['i']]
        if S['next'] == 0.0:
            S['next'] = now + delay; return
        if fn(c) == 'wait':
            return
        if tag:
            st = state(sw); st['tag'] = tag; st['t'] = round(now - S['t0'], 2)
            if want is not None:
                check(tag, st, want)
            st['shot'] = _safe_shot(w)
            R['log'].append(st); _L(tag, json.dumps(st, ensure_ascii=False))
        S['i'] += 1
        S['next'] = now + (PLAN[S['i']][0] if S['i'] < len(PLAN) else 0)
    except Exception:
        import traceback
        _L('ERR', traceback.format_exc().replace('\n', ' / ')); R['fail'] += 1; stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', ORDER, 'cards' if CARDS else 'nocards')
