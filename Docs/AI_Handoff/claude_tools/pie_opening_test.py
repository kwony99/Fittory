# pie_opening_test.py - Play test of the opening movie before the tutorial (2026-12-08, HANDOFF 41)
# 1) not in Play: py SNT='pre'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_sound_test.py',encoding='utf-8').read())
#    (save_guard backup, CPU throttle off, background audio on - the recording is not silent while the editor is behind)
# 2) StartPIE on any map, then:
#    py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_opening_test.py',encoding='utf-8').read(), {})
#    A  open L_JellyRoom          -> 1.5 s / 5.5 s: the movie plays (OpeningOn, widget on screen, player playing, no start screen,
#                                    no music yet) -> 7 s: OpeningEnd (= what Enter / click call) -> start screen, music, player closed.
#                                    The game output is recorded from 0.3 s to 14.3 s (opening sound, then the start-screen music)
#    B  open L_JellyRoom again    -> waits for the movie to end by itself (On End Reached) -> start screen
#    C  open L_JellyRoom?NoOpening (= the tutorial's 다시 하기) -> start screen at once, no movie
#    D  open L_MainStage          -> main start screen, no movie
#    Each state goes to the log and Saved/ClaudeSurvey/opening/opt.json; 'shot showui' when the editor window is on screen.
# 3) StopPIE, then SNT='post' with pie_sound_test.py (throttle / background audio / save files back)
# Recording: Saved/ClaudeSurvey/opening/opt_rec.wav. Log 'CLAUDE| OPT'
import unreal, time, json, os
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/opening/'
os.makedirs(OUTD, exist_ok=True)
GM_CLS = '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'
MP = unreal.load_asset('/Game/_Jelly/Opening/MP_Opening')
REC_SEC = 14.0


def _L(*a):
    unreal.log('CLAUDE| OPT ' + ' '.join(str(x) for x in a))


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


R = {'log': [], 'shots': [], 'times': {}}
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


def state(w, gm):
    st = {'level': unreal.GameplayStatics.get_current_level_name(w), 't_level': round(time.time() - (S['mark'] or S['t0']), 2)}
    st['OpeningOn'] = gv(gm, 'OpeningOn')
    ow = gv(gm, 'OpeningWidget')
    st['opening_widget'] = bool(ow) and ow != 'n/a' and ow.is_in_viewport()
    sw = gv(gm, 'StartWidget')
    st['start_screen'] = bool(sw) and sw != 'n/a' and sw.is_in_viewport()
    mw = gv(gm, 'MainStartWidget')
    st['main_start'] = bool(mw) and mw != 'n/a' and mw.is_in_viewport()
    st['WaitingStart'] = gv(gm, 'WaitingStart')
    st['player'] = [MP.is_playing(), round(unreal.MathLibrary.get_total_seconds(MP.get_time()), 2), MP.is_closed()]
    mn = gv(gm, 'MusicNow')
    st['music'] = mn.get_name() if mn and mn != 'n/a' else None
    ma = gv(gm, 'MusicAudio')
    st['music_on'] = bool(ma) and ma != 'n/a' and ma.is_playing()
    am = gv(gm, 'AmbAudio')
    st['amb_on'] = bool(am) and am != 'n/a' and am.is_playing()
    try:
        sc = gm.get_components_by_class(unreal.MediaSoundComponent)
        st['sound_comp'] = [[c.get_name(), c.is_active(), c.is_playing()] for c in sc]
    except Exception as ex:
        st['sound_comp'] = 'err %s' % ex
    return st


def rec(tag, shot=True):
    def f(w, gm):
        if gm is None:
            return False
        st = state(w, gm); st['tag'] = tag
        if shot:
            st['shot'] = _safe_shot(w)
            if st['shot']:
                R['shots'].append(tag)
        R['log'].append(st); _L(tag, json.dumps(st, ensure_ascii=False, default=str))
        return True
    return f


def open_map(name, opts=''):
    def f(w, gm):
        S['level'] = name
        if gm is not None:          # mark the old manager so wait_map waits for the new one (B opens the same map again)
            gm.set_editor_property('tags', list(gm.get_editor_property('tags')) + ['OPT_OLD'])
        unreal.GameplayStatics.open_level(w, name, True, opts)
        _L('open', name, opts)
        return True
    return f


def wait_map(w, gm):
    # the new level is there and its manager has started
    if gm is None or unreal.GameplayStatics.get_current_level_name(w) != S['level']:
        return False
    if 'OPT_OLD' in [str(t) for t in gm.get_editor_property('tags')]:
        return False
    S['mark'] = time.time()
    _L('map ready', S['level'])
    return True


def rec_start(w, gm):
    unreal.AudioMixerLibrary.start_recording_output(w, REC_SEC + 1.0)
    R['times']['rec_start'] = round(time.time() - S['mark'], 2); _L('recording started')
    return True


def rec_stop(w, gm):
    sw = unreal.AudioMixerLibrary.stop_recording_output(w, unreal.AudioRecordingExportType.WAV_FILE, 'opt_rec', OUTD)
    R['times']['rec_stop'] = round(time.time() - S['mark'], 2); _L('recording stopped', sw)
    return True


def skip(w, gm):
    if gm is None:
        return False
    R['times']['skip'] = round(time.time() - S['mark'], 2)
    R['times']['skip_movie_time'] = round(unreal.MathLibrary.get_total_seconds(MP.get_time()), 2)
    gm.call_method('OpeningEnd')
    _L('skip (OpeningEnd)')
    return True


def wait_end(w, gm):
    if gm is None or gm.get_editor_property('OpeningOn'):
        return False
    R['times']['natural_end'] = round(time.time() - S['mark'], 2); _L('movie ended by itself after', R['times']['natural_end'])
    S['mark'] = time.time()          # the next steps count from the end of the movie
    return True


# (seconds after the last 'map ready', action, timeout seconds for actions that wait)
PLAN = [
    (0.0, open_map('L_JellyRoom'), None),
    (0.0, wait_map, 30),
    (0.3, rec_start, None),
    (1.5, rec('A_opening_1s'), None),
    (5.5, rec('A_opening_5s'), None),
    (7.0, skip, None),
    (8.2, rec('A_after_skip'), None),
    (12.0, rec('A_start_music', False), None),
    (14.3, rec_stop, None),
    (14.6, open_map('L_JellyRoom'), None),
    (0.0, wait_map, 30),
    (1.0, rec('B_playing', False), None),
    (1.0, wait_end, 45),
    (1.5, rec('B_after_end'), None),
    (2.0, open_map('L_JellyRoom', 'NoOpening'), None),
    (0.0, wait_map, 30),
    (2.0, rec('C_no_opening'), None),
    (2.3, open_map('L_MainStage'), None),
    (0.0, wait_map, 60),
    (3.0, rec('D_main'), None),
]


def save():
    open(OUTD + 'opt.json', 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1, default=str))


def stop(msg):
    S['i'] = 999; save()
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    _L('stop:', msg)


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
