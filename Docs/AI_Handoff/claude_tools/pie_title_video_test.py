# pie_title_video_test.py - Play test of the video title (2026-12-10 night, HANDOFF 51, build_title_video.py)
# 1) not in Play: py SNT='pre'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_sound_test.py',encoding='utf-8').read())
# 2) StartPIE (PlayMode_InEditorFloating = the pictures show only the Play window), any map, then:
#    py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_title_video_test.py',encoding='utf-8').read(), {})
#    V  open L_JellyRoom -> 1 s: title on screen, the title video plays (MP_TitleLoop playing, its clock runs)
#       -> 1.2 .. 19 s: the video clock every frame (no pictures meanwhile - a picture stops the game ~0.4 s): it must
#          run at about real speed and pass the joins inside the file (TitleLoop.mp4 = the team's 8 s loop 4 times = 32 s)
#          without standing still (> 0.08 s)
#       -> seek to 29.5 s and sample on: the player must loop back to 0 by itself and keep playing. Windows Media
#          Foundation holds the last picture ~0.1 s there (12/10: 0.09 / 0.14 s with the 8 s file) - allowed up to 0.25 s
#       -> picture V_title_2 (the title over the video) -> 시작하기 On Clicked -> title gone, title video closed, opening plays
#       -> OpeningEnd -> tutorial start screen
#    E  open L_JellyRoom -> 종료하기 On Clicked -> the Play session ends
#    Results: log 'CLAUDE| TTVT', Saved/ClaudeSurvey/title/ttvt.json (with the clock samples). Do not read the log while it runs.
# 3) after it: SNT='post' with pie_sound_test.py.
import unreal, time, json, os
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/title/'
os.makedirs(OUTD, exist_ok=True)
GM_CLS = '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'
MPO = unreal.load_asset('/Game/_Jelly/Opening/MP_Opening')
MPT = unreal.load_asset('/Game/_Jelly/Title/Video/MP_TitleLoop')
LOOP_LEN = 32.0         # TitleLoop.mp4 = 4 x the team's 8 s loop
SAMPLE_UNTIL = 19.0     # seconds after the map is ready
WRAP_FROM = 29.5        # seek here to see the real loop point


def _L(*a):
    unreal.log('CLAUDE| TTVT ' + ' '.join(str(x) for x in a))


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


R = {'log': [], 'shots': [], 'checks': {}, 'samples': [], 'wrap_samples': [], 'player': None}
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


def secs(t):
    return round(unreal.MathLibrary.get_total_seconds(t), 3)


def state(w, gm):
    st = {'level': unreal.GameplayStatics.get_current_level_name(w), 't_level': round(time.time() - (S['mark'] or S['t0']), 2)}
    st['TitleOn'] = gv(gm, 'TitleOn')
    st['title'] = inview(gv(gm, 'TitleWidget'))
    st['OpeningOn'] = gv(gm, 'OpeningOn')
    st['start_screen'] = inview(gv(gm, 'StartWidget'))
    st['WaitingStart'] = gv(gm, 'WaitingStart')
    st['tv_playing'] = MPT.is_playing()
    st['tv_open'] = not MPT.is_closed() if hasattr(MPT, 'is_closed') else None
    st['tv_time'] = secs(MPT.get_time())
    st['op_playing'] = MPO.is_playing()
    st['op_time'] = secs(MPO.get_time())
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


def open_map(name, opts=''):
    def f(w, gm):
        S['level'] = name
        if gm is not None:
            gm.set_editor_property('tags', list(gm.get_editor_property('tags')) + ['TTVT_OLD'])
        unreal.GameplayStatics.open_level(w, name, True, opts)
        _L('open', name, opts)
        return True
    return f


def wait_map(w, gm):
    if gm is None or unreal.GameplayStatics.get_current_level_name(w) != S['level']:
        return False
    if 'TTVT_OLD' in [str(t) for t in gm.get_editor_property('tags')]:
        return False
    S['mark'] = time.time()
    _L('map ready', S['level'])
    return True


def sample(w, gm):
    # the title video's clock every frame until SAMPLE_UNTIL
    t = time.time() - S['mark']
    R['samples'].append([round(t, 3), secs(MPT.get_time()), bool(MPT.is_playing())])
    if R['player'] is None:
        try:
            R['player'] = str(MPT.get_player_name())
        except Exception as ex:
            R['player'] = 'n/a %s' % ex
    return t >= SAMPLE_UNTIL


def still(sm):
    longest, start, at = 0.0, None, None
    for i in range(1, len(sm)):
        if sm[i][1] == sm[i - 1][1]:
            start = sm[i - 1][0] if start is None else start
            if sm[i][0] - start > longest:
                longest, at = sm[i][0] - start, sm[i][1]
        else:
            start = None
    return round(longest, 3), at


def judge_run(w, gm):
    sm = [s for s in R['samples'] if s[0] >= 1.5]
    longest, at = still(sm)
    rate = (sm[-1][1] - sm[0][1]) / (sm[-1][0] - sm[0][0]) if len(sm) > 1 else 0
    info = {'samples': len(sm), 'clock': [sm[0][1], sm[-1][1]], 'longest_still_s': longest, 'at': at, 'rate': round(rate, 3),
            'all_playing': all(s[2] for s in sm), 'player': R['player']}
    check('V_run', longest <= 0.08 and 0.9 <= rate <= 1.1 and info['all_playing'] and sm[-1][1] > 16.2, info)
    return True


def seek_end(w, gm):
    MPT.seek(unreal.MathLibrary.from_seconds(WRAP_FROM))
    S['seek_t'] = time.time(); _L('seek', WRAP_FROM)
    return True


def sample_wrap(w, gm):
    t = time.time() - S['seek_t']
    R['wrap_samples'].append([round(t, 3), secs(MPT.get_time()), bool(MPT.is_playing())])
    return t >= (LOOP_LEN - WRAP_FROM) + 3.5


def judge_loop(w, gm):
    sm = [s for s in R['wrap_samples'] if s[0] >= 0.3]
    wraps = [i for i in range(1, len(sm)) if sm[i][1] < sm[i - 1][1] - LOOP_LEN / 2]
    # longest wall time in which the clock did not move (playing all the time)
    longest, start = 0.0, None
    for i in range(1, len(sm)):
        if sm[i][1] == sm[i - 1][1]:
            start = sm[i - 1][0] if start is None else start
            longest = max(longest, sm[i][0] - start)
        else:
            start = None
    # clock speed over the whole window (adding the loop length at each wrap)
    total = sm[-1][1] - sm[0][1] + LOOP_LEN * len(wraps)
    rate = total / (sm[-1][0] - sm[0][0]) if len(sm) > 1 else 0
    # around each wrap: the clock steps just before and after it
    joins = []
    for i in wraps:
        joins.append({'before': sm[i - 1], 'after': sm[i], 'gap_wall': round(sm[i][0] - sm[i - 1][0], 3)})
    info = {'samples': len(sm), 'wraps': len(wraps), 'longest_still_s': round(longest, 3), 'rate': round(rate, 3),
            'all_playing': all(s[2] for s in sm), 'joins': joins, 'player': R['player'],
            'frame_gap_max': round(max((sm[i][0] - sm[i - 1][0]) for i in range(1, len(sm))), 3) if len(sm) > 1 else None}
    after = [s for s in sm[wraps[0]:]] if wraps else []
    info['after_wrap'] = [after[0], after[-1]] if after else None
    ok = len(wraps) == 1 and longest <= 0.25 and bool(after) and after[-1][2] and after[-1][1] >= 2.0
    check('V_loop', ok, info)
    return True


def skip(w, gm):
    if gm is None:
        return False
    gm.call_method('OpeningEnd'); _L('skip (OpeningEnd)')
    return True


TITLE = {'TitleOn': True, 'title': True, 'cursor': True, 'tv_playing': True, 'tv_time_min': 0.4}   # OpeningOn is true here (title + movie = the opening part)
MOVIE = {'TitleOn': False, 'title': False, 'cursor': False, 'tv_playing': False, 'OpeningOn': True, 'op_playing': True, 'op_time_min': 0.5}
START = {'TitleOn': False, 'title': False, 'OpeningOn': False, 'start_screen': True, 'WaitingStart': True}
PLAN = [
    (0.0, open_map('L_JellyRoom'), None),
    (0.0, wait_map, 30),
    (1.0, rec('V_title', TITLE, False), None),
    (1.2, sample, SAMPLE_UNTIL + 5),
    (0.0, judge_run, None),
    (SAMPLE_UNTIL + 0.3, rec('V_title_2', TITLE), None),
    (SAMPLE_UNTIL + 1.2, seek_end, None),
    (0.0, sample_wrap, 15),
    (0.0, judge_loop, None),
    (SAMPLE_UNTIL + 8.0, click('StartButton'), None),
    (SAMPLE_UNTIL + 9.2, rec('V_movie', MOVIE), None),
    (SAMPLE_UNTIL + 9.5, skip, None),
    (SAMPLE_UNTIL + 10.7, rec('V_start_screen', START, False), None),
    (SAMPLE_UNTIL + 11.0, open_map('L_JellyRoom'), None),
    (0.0, wait_map, 30),
    (1.0, rec('E_title', {k: v for k, v in TITLE.items() if k != 'tv_time_min'}, False), None),
    (1.5, click('ExitButton'), None),
]


def save():
    open(OUTD + 'ttvt.json', 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1, default=str))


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
    except Exception as ex:
        import traceback
        _L('ERROR', ex, traceback.format_exc()); stop('error')


S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started')
