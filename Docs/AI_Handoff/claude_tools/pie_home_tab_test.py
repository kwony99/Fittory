# pie_home_tab_test.py - Play test of the home tabs after 스토리 -> 게임 + order 훈련소 · 게임 (2026-12-10 night, HANDOFF 52)
#   + one picture of the title without its corner frames (51-6)
# 1) not in Play: py SNT='pre'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_sound_test.py',encoding='utf-8').read())
# 2) StartPIE playMode PlayMode_InEditorFloating (any map - the test opens the maps), then:
#    py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_home_tab_test.py',encoding='utf-8').read(), {})
#    open L_Home -> 1.5 s: WBP_Home on screen, Tab 0 (게임 look on, 훈련소 off, StoryContent shown) + picture H_game
#    -> On Clicked (Btn_TabTraining) -> Tab 1 (훈련소 on, TrainContent) + picture H_train -> On Clicked (Btn_TabStory) -> Tab 0 + H_game2
#    -> open L_JellyRoom -> 1.5 s: title, corners Collapsed + picture T_title. About 15 s. Do not read the log while it runs.
# 3) StopPIE, then SNT='post'. Result: Saved/ClaudeSurvey/home/htt.json, log 'CLAUDE| HTT'
import unreal, time, json, os
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/home/'
os.makedirs(OUTD, exist_ok=True)
HOME_CLS = unreal.load_class(None, '/Game/_Jelly/Home/UI/WBP_Home.WBP_Home_C')
TITLE_CLS = unreal.load_class(None, '/Game/_Jelly/Title/WBP_Title.WBP_Title_C')


def _L(*a):
    unreal.log('CLAUDE| HTT ' + ' '.join(str(x) for x in a))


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


R = {'log': [], 'shots': [], 'checks': {}}
S = {'h': None, 't0': time.time(), 'i': 0, 'mark': None, 'level': None, 'deadline': None}


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


MGR_CLS = unreal.load_class(None, '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C')
GM_CLS = unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')


def top(w, cls):
    # the home screen = BP_HomeManager.HomeWidget, the title = BP_GameManager.TitleWidget (no widget search in python)
    owner, prop = (MGR_CLS, 'HomeWidget') if cls is HOME_CLS else (GM_CLS, 'TitleWidget')
    a = unreal.GameplayStatics.get_all_actors_of_class(w, owner)
    if not a:
        return None
    try:
        o = a[0].get_editor_property(prop)
    except Exception:
        return None
    return o if o is not None and o.is_in_viewport() else None


def vis(o, name):
    try:
        return str(o.get_editor_property(name).get_visibility()).split('.')[-1].split(':')[0]
    except Exception as ex:
        return 'n/a %s' % ex


def check(tag, ok, info):
    R['checks'][tag] = 'PASS' if ok else 'FAIL'
    _L('check', tag, 'PASS' if ok else 'FAIL', json.dumps(info, ensure_ascii=False, default=str))


def rec_home(tag, tab, shot=True):
    def f(w):
        h = top(w, HOME_CLS)
        if h is None:
            check(tag, False, 'no WBP_Home on screen'); return True
        on = 'SELF_HIT_TEST_INVISIBLE'
        st = {'Tab': h.get_editor_property('Tab'),
              'game_on': vis(h, 'TabStoryOn'), 'game_off': vis(h, 'TabStoryOff'),
              'train_on': vis(h, 'TabTrainOn'), 'train_off': vis(h, 'TabTrainOff'),
              'game_content': vis(h, 'StoryContent'), 'train_content': vis(h, 'TrainContent'),
              'game_text': str(h.get_editor_property('TabStoryOn').get_child_at(2).get_editor_property('text')) if h.get_editor_property('TabStoryOn').get_children_count() > 2 else 'n/a'}
        want_game = tab == 0
        ok = st['Tab'] == tab and (st['game_on'] == on) == want_game and (st['game_off'] == on) != want_game \
            and (st['train_on'] == on) != want_game and (st['train_off'] == on) == want_game \
            and (st['game_content'] == on) == want_game and (st['train_content'] == on) != want_game
        if shot:
            st['shot'] = _safe_shot(w)
            if st['shot']:
                R['shots'].append(tag)
        st['tag'] = tag
        R['log'].append(st)
        check(tag, ok, st)
        return True
    return f


def click(btn):
    def f(w):
        h = top(w, HOME_CLS)
        if h is None:
            check('click_' + btn, False, 'no WBP_Home'); return True
        h.get_editor_property(btn).on_clicked.broadcast()
        _L('clicked', btn)
        return True
    return f


def rec_title(w):
    t = top(w, TITLE_CLS)
    if t is None:
        check('T_title', False, 'no title on screen'); return True
    st = {k: str(t.get_editor_property(k).get_visibility()).split('.')[-1].split(':')[0] for k in ('CornerTL', 'CornerTR', 'CornerBL', 'CornerBR')}
    st['shot'] = _safe_shot(w)
    if st['shot']:
        R['shots'].append('T_title')
    check('T_title', all(v == 'COLLAPSED' for k, v in st.items() if k.startswith('Corner')), st)
    return True


def open_map(name):
    def f(w):
        S['level'] = name
        if unreal.GameplayStatics.get_current_level_name(w) == name and S['i'] == 0:
            _L('already on', name)          # Play started on this map: no reload
            return True
        S['reload'] = True
        unreal.GameplayStatics.open_level(w, name, True, '')
        _L('open', name)
        return True
    return f


def wait_map(w):
    if S.pop('reload', False):
        return False                        # one tick for the travel to start
    if unreal.GameplayStatics.get_current_level_name(w) != S['level']:
        return False
    if S['level'] == 'L_Home' and top(w, HOME_CLS) is None:
        return False
    if S['level'] == 'L_JellyRoom' and top(w, TITLE_CLS) is None:
        return False
    S['mark'] = time.time()
    _L('map ready', S['level'])
    return True


PLAN = [
    (0.0, open_map('L_Home'), None),
    (0.0, wait_map, 30),
    (1.5, rec_home('H_game', 0), None),
    (2.5, click('Btn_TabTraining'), None),
    (3.3, rec_home('H_train', 1), None),
    (4.3, click('Btn_TabStory'), None),
    (5.1, rec_home('H_game2', 0), None),
    (6.0, open_map('L_JellyRoom'), None),
    (0.0, wait_map, 30),
    (1.5, rec_title, None),
]


def save():
    open(OUTD + 'htt.json', 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1, default=str))


def stop(msg):
    S['i'] = 999; save()
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    _L('stop:', msg, json.dumps(R['checks'], ensure_ascii=False), 'shots', R['shots'])


def _tick(dt):
    try:
        if S['i'] >= len(PLAN):
            if S['i'] < 999:
                stop('done')
            return
        w = world()
        if w is None:
            stop('no game world'); return
        at, fn, tmo = PLAN[S['i']]
        base = S['mark'] or S['t0']
        if time.time() - base < at:
            return
        if tmo and S['deadline'] is None:
            S['deadline'] = time.time() + tmo
        if not fn(w):
            if S['deadline'] and time.time() > S['deadline']:
                stop('timeout at step %d' % S['i'])
            return
        S['deadline'] = None
        S['i'] += 1
    except Exception as ex:
        import traceback
        _L('ERROR', ex, traceback.format_exc()); stop('error')


S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started')
