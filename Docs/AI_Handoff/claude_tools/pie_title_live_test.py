# pie_title_live_test.py - Play check of the living title (2026-12-09 night, HANDOFF 49-8, build_title_live.py)
# 1) not in Play: SNT='pre' with pie_sound_test.py, editor window on screen (editor_window_check.py)
# 2) StartPIE (any map), then:
#    py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_title_live_test.py',encoding='utf-8').read(), {})
#    opens L_JellyRoom -> title on screen (best with Play in a new window: playMode PlayMode_InEditorFloating, the picture is
#    then only the game window)
#    -> 'shot showui' at 1.5 / 2.0 / 2.8 / 4.1 / 6.3 s, copied to Saved/ClaudeSurvey/title/live_<n>.png (compare them: the drone,
#    the key, the lamps and the smoke must differ between pictures, the rest must match the modeler's picture)
#    Do not read the log while it runs. Log 'CLAUDE| TLT'. Stop Play after 'stop'.
# 3) SNT='post' with pie_sound_test.py
import unreal, time, json, os, shutil
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/title/'
SHOTD = r'C:/UnrealProjects/Capstone1_Project/Saved/Screenshots/WindowsEditor/'
os.makedirs(OUTD, exist_ok=True)
GM_CLS = '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'


def _L(*a):
    unreal.log('CLAUDE| TLT ' + ' '.join(str(x) for x in a))


def _visible():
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
        return bool(_hs) and not any(_u.IsIconic(h) for h in _hs)
    except Exception:
        return False


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def gm_of(w):
    a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, GM_CLS))
    return a[0] if a else None


R = {'checks': {}, 'shots': {}}
S = {'h': None, 't0': time.time(), 'mark': None, 'state': 'open', 'plan': [1.5, 2.0, 2.8, 4.1, 6.3], 'k': 0, 'pending': [],
     'before': set(os.listdir(SHOTD)) if os.path.isdir(SHOTD) else set()}


def check(name, ok, info):
    R['checks'][name] = 'PASS' if ok else 'FAIL'
    _L('check', name, 'PASS' if ok else 'FAIL', json.dumps(info, ensure_ascii=False, default=str))


def widget_check(gm):
    # the widget tree of a running widget is not readable from python (49-7); the layers are checked in the editor by
    # build_title_live.py 'check'. Here: the title is on screen, its Logo is the shine instance (variable-free check by class).
    tw = gm.get_editor_property('TitleWidget')
    ok_view = bool(tw) and tw.is_in_viewport()
    info = {'in_view': ok_view, 'class': tw.get_class().get_name() if tw else None}
    check('title_on_screen', ok_view, info)


def stop(msg):
    S['state'] = 'done'
    open(OUTD + 'tlt.json', 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1))
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    _L('stop:', msg, json.dumps(R, ensure_ascii=False))


def _tick(dt):
    try:
        w = world()
        if w is None:
            stop('Play ended'); return
        gm = gm_of(w)
        if S['state'] == 'open':
            if gm is not None:
                gm.set_editor_property('tags', list(gm.get_editor_property('tags')) + ['TLT_OLD'])
            unreal.GameplayStatics.open_level(w, 'L_JellyRoom', True, '')
            S['state'] = 'wait'; _L('open L_JellyRoom'); return
        if S['state'] == 'wait':
            if gm is None or unreal.GameplayStatics.get_current_level_name(w) != 'L_JellyRoom' or 'TLT_OLD' in [str(t) for t in gm.get_editor_property('tags')]:
                return
            S['mark'] = time.time(); S['state'] = 'run'; _L('map ready'); return
        if S['state'] == 'run':
            el = time.time() - S['mark']
            if S['k'] < len(S['plan']) and el >= S['plan'][S['k']]:
                if S['k'] == 0:
                    widget_check(gm)
                tag = 'live_%d' % (S['k'] + 1)
                if _visible():
                    unreal.SystemLibrary.execute_console_command(w, 'shot showui')
                    S['pending'].append((tag, time.time()))
                    _L('shot', tag, round(el, 2))
                else:
                    _L('SHOT skipped (editor window minimized)', tag)
                S['k'] += 1
            # copy finished screenshots (they are written a frame or two later)
            if S['pending'] and os.path.isdir(SHOTD):
                now = set(os.listdir(SHOTD)); new = sorted(now - S['before'])
                while S['pending'] and new:
                    if time.time() - os.path.getmtime(SHOTD + new[0]) < 0.4:      # still being written
                        break
                    tag, _ = S['pending'].pop(0); f = new.pop(0)
                    S['before'].add(f)
                    try:
                        shutil.copyfile(SHOTD + f, OUTD + tag + '.png'); R['shots'][tag] = f
                    except Exception as ex:
                        R['shots'][tag] = 'copy failed %s' % ex
            if S['k'] >= len(S['plan']) and not S['pending']:
                stop('done')
            elif time.time() - S['mark'] > 20:
                stop('timeout')
    except Exception as ex:
        import traceback
        _L('ERROR', traceback.format_exc().replace('\n', ' / ')); stop('error')


S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started')
