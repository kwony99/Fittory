# pie_title_test.py - Play test of the title screen before the opening movie (2026-12-09 evening, HANDOFF 49, build_title.py)
# 1) not in Play: py SNT='pre'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_sound_test.py',encoding='utf-8').read())
# 2) StartPIE on any map (L_MainStage is fine - the test opens the maps itself), then:
#    py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_title_test.py',encoding='utf-8').read(), {})
#    A  open L_JellyRoom           -> 1 s: title on screen (TitleOn, mouse cursor, no movie, no start screen) + picture
#                                     -> StartButton On Clicked (= a mouse click on 시작하기) -> movie plays (its clock past 0.5 s), title gone, cursor off
#                                     -> OpeningEnd (= Enter / click during the movie) -> tutorial start screen
#    B  open L_JellyRoom again     -> title -> TitleStart (= what Enter calls on the title) -> movie
#    C  open L_JellyRoom?NoOpening (= the tutorial's 다시 하기) -> no title, no movie, start screen at once
#    D  open L_MainStage           -> no title, main start screen
#    F  open L_JellyRoom           -> 시작하기 -> the movie runs to its end by itself (On End Reached, ~21 s) -> tutorial start screen
#    E  open L_JellyRoom           -> title -> ExitButton On Clicked (= 종료하기) -> Quit Game ends the Play session
#    Each check PASS / FAIL in the log and Saved/ClaudeSurvey/title/ttt.json; 'shot showui' pictures when the editor window is on screen.
#    The picture A_title is how the title really looks on the Play viewport (compare with Docs/UI_Source/Title/source/title_mock.png;
#    the cached widget geometry is not readable from python, so there is no number check of the places).
#    Do not read the log while it runs (MCP calls stop the game for a moment).
# 3) after it: SNT='post' with pie_sound_test.py. Log 'CLAUDE| TTT'
import unreal, time, json, os
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/title/'
os.makedirs(OUTD, exist_ok=True)
GM_CLS = '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'
MP = unreal.load_asset('/Game/_Jelly/Opening/MP_Opening')


def _L(*a):
    unreal.log('CLAUDE| TTT ' + ' '.join(str(x) for x in a))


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


R = {'log': [], 'shots': [], 'times': {}, 'checks': {}}
S = {'h': None, 't0': time.time(), 'i': 0, 'mark': None, 'level': None, 'deadline': None}


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def gm_of(w):
    a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, GM_CLS))
    return a[0] if a else None


def gv(o, k):
    try:
        return o.get_editor_property(k)
    except Exception:
        return 'n/a'


def inview(o):
    return bool(o) and o != 'n/a' and o.is_in_viewport()


def state(w, gm):
    st = {'level': unreal.GameplayStatics.get_current_level_name(w), 't_level': round(time.time() - (S['mark'] or S['t0']), 2)}
    st['TitleOn'] = gv(gm, 'TitleOn')
    st['title'] = inview(gv(gm, 'TitleWidget'))
    st['OpeningOn'] = gv(gm, 'OpeningOn')
    st['opening_widget'] = inview(gv(gm, 'OpeningWidget'))
    st['start_screen'] = inview(gv(gm, 'StartWidget'))
    st['main_start'] = inview(gv(gm, 'MainStartWidget'))
    st['WaitingStart'] = gv(gm, 'WaitingStart')
    st['playing'] = MP.is_playing()
    st['mtime'] = round(unreal.MathLibrary.get_total_seconds(MP.get_time()), 2)      # the movie clock really runs (12/09 night)
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    st['cursor'] = gv(pc, 'show_mouse_cursor') if pc else None
    return st


def check(name, ok, info):
    R['checks'][name] = 'PASS' if ok else 'FAIL'
    _L('check', name, 'PASS' if ok else 'FAIL', json.dumps(info, ensure_ascii=False, default=str))


def rec(tag, want, shot=True):
    def f(w, gm):
        if gm is None:
            return False
        st = state(w, gm); st['tag'] = tag
        if shot:
            st['shot'] = _safe_shot(w)
            if st['shot']:
                R['shots'].append(tag)
        R['log'].append(st); _L(tag, json.dumps(st, ensure_ascii=False, default=str))
        bad = {k: [st.get(k), v] for k, v in want.items() if not k.endswith('_min') and st.get(k) != v}
        bad.update({k: [st.get(k[:-4]), '>= %s' % v] for k, v in want.items() if k.endswith('_min') and not (st.get(k[:-4]) or 0) >= v})
        check(tag, not bad, bad or st)
        return True
    return f


def click(btn):
    def f(w, gm):
        tw = gv(gm, 'TitleWidget') if gm else None
        if not inview(tw):
            check('click_' + btn, False, 'no title widget'); return True
        S['clicked'] = btn
        tw.get_editor_property(btn).on_clicked.broadcast()
        _L('clicked', btn)
        return True
    return f


def call(ev):
    def f(w, gm):
        if gm is None:
            return False
        gm.call_method(ev); _L('called', ev)
        return True
    return f


def open_map(name, opts=''):
    def f(w, gm):
        S['level'] = name
        if gm is not None:          # mark the old manager so wait_map waits for the new one (B opens the same map again)
            gm.set_editor_property('tags', list(gm.get_editor_property('tags')) + ['TTT_OLD'])
        unreal.GameplayStatics.open_level(w, name, True, opts)
        _L('open', name, opts)
        return True
    return f


def wait_map(w, gm):
    # the new level is there and its manager has started
    if gm is None or unreal.GameplayStatics.get_current_level_name(w) != S['level']:
        return False
    if 'TTT_OLD' in [str(t) for t in gm.get_editor_property('tags')]:
        return False
    S['mark'] = time.time()
    _L('map ready', S['level'])
    return True


def skip(w, gm):
    if gm is None:
        return False
    R['times']['skip'] = round(time.time() - S['mark'], 2)
    gm.call_method('OpeningEnd')
    _L('skip (OpeningEnd)')
    return True


def wait_end(w, gm):
    if gm is None or gm.get_editor_property('OpeningOn'):
        return False
    R['times']['natural_end'] = round(time.time() - S['mark'], 2); _L('movie ended by itself after', R['times']['natural_end'])
    S['mark'] = time.time()          # the next steps count from the end of the movie
    return True


TITLE = {'TitleOn': True, 'title': True, 'cursor': True, 'opening_widget': False, 'playing': False, 'start_screen': False}
MOVIE = {'TitleOn': False, 'title': False, 'cursor': False, 'OpeningOn': True, 'opening_widget': True, 'playing': True, 'start_screen': False,
         'mtime_min': 0.5}     # 1.2 s after the start the movie must be past 0.5 s (it stood at 0.0 = frozen picture, HANDOFF 49-7)
TITLE_E = {k: v for k, v in TITLE.items() if k != 'playing'}     # B left its movie playing (MP_Opening is one asset for all levels)
START = {'TitleOn': False, 'title': False, 'OpeningOn': False, 'opening_widget': False, 'start_screen': True, 'WaitingStart': True}
# (seconds after the last 'map ready', action, timeout seconds for actions that wait)
PLAN = [
    (0.0, open_map('L_JellyRoom'), None),
    (0.0, wait_map, 30),
    (1.0, rec('A_title', TITLE), None),
    (2.0, click('StartButton'), None),
    (3.2, rec('A_movie', MOVIE), None),
    (4.0, skip, None),
    (5.2, rec('A_start_screen', START), None),
    (5.5, open_map('L_JellyRoom'), None),
    (0.0, wait_map, 30),
    (1.0, rec('B_title', TITLE, False), None),
    (1.5, call('TitleStart'), None),
    (2.7, rec('B_movie', MOVIE, False), None),
    (3.0, open_map('L_JellyRoom', 'NoOpening'), None),
    (0.0, wait_map, 30),
    (2.0, rec('C_no_title', {'TitleOn': False, 'title': False, 'opening_widget': False, 'start_screen': True}), None),
    (2.3, open_map('L_MainStage'), None),
    (0.0, wait_map, 60),
    (3.0, rec('D_main', {'TitleOn': False, 'title': False, 'opening_widget': False, 'main_start': True}, False), None),
    (3.3, open_map('L_JellyRoom'), None),
    (0.0, wait_map, 30),
    (1.0, click('StartButton'), None),
    (1.0, wait_end, 40),
    (1.0, rec('F_movie_ended', START), None),
    (1.3, open_map('L_JellyRoom'), None),
    (0.0, wait_map, 30),
    (1.0, rec('E_title', TITLE_E, False), None),
    (1.5, click('ExitButton'), None),
]


def save():
    open(OUTD + 'ttt.json', 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1, default=str))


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
                if world() is None:
                    check('E_quit', True, 'Play session ended after 종료하기'); stop('done (quit)')
                elif 'quit_wait' not in S:
                    S['quit_wait'] = time.time()
                elif time.time() - S['quit_wait'] > 5:
                    check('E_quit', False, 'still in Play 5 s after 종료하기'); stop('done (no quit)')
            return
        w = world()
        if w is None:
            if S.get('clicked') == 'ExitButton':
                check('E_quit', True, 'Play session ended after 종료하기'); stop('done (quit)')
            else:
                stop('no game world')
            return
        at, fn, tmo = PLAN[S['i']]
        base = S['mark'] or S['t0']
        if time.time() - base < at:
            return
        if tmo and S['deadline'] is None:
            S['deadline'] = time.time() + tmo
        gm = gm_of(w)
        done = fn(w, gm)
        if not done:
            if S['deadline'] and time.time() > S['deadline']:
                R['log'].append({'tag': 'TIMEOUT', 'step': S['i']}); stop('timeout at step %d' % S['i'])
            return
        S['deadline'] = None
        S['i'] += 1
    except Exception:
        import traceback
        _L('ERR', traceback.format_exc().replace('\n', ' / ')); stop('error')


S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started')
