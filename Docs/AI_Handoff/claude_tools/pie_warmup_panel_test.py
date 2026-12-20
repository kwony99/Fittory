# pie_warmup_panel_test.py - Play test of the tutorial warm-up in the exercise panel (build_warmup_panel.py, 12/03 evening, HANDOFF 28).
#   VT='pre' (pie_victory_test.py: throttle off), L_JellyRoom open (or L_MainStage: MAIN check = the action card instead), StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_warmup_panel_test.py',encoding='utf-8').read(), {})
# Flow: BeginTutorial (BeginMainStage on L_MainStage) -> warm-up -> 5 x /jelly/hipcircle (OSC, 1.4 s apart) -> 2 s after the 5th.
#   Every 0.25 s and right before / after each circle: exercise panel visible?, its header / title / instruction / count text, demo picture,
#   icon, action card visible?, camera panel visible?, WindGauge, IsWarmingUp, RunStarted. Pictures ('shot showui', only when the editor
#   window is on screen) at 0 / 5 and 3 / 5 - the 'my pose' box and the camera panel show the webcam: mask them before sharing.
# Result: Saved/ClaudeSurvey/wp/warmup_panel_test.json (+ the screenshot file names), log 'CLAUDE| WPT'
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/wp'
SHOTS = ROOT + 'Saved/Screenshots/WindowsEditor'
os.makedirs(OUTD, exist_ok=True)
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| WPT ' + ' '.join(str(x) for x in a))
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
def shots_now():
    try:
        return set(f for f in os.listdir(SHOTS) if f.lower().endswith('.png'))
    except Exception:
        return set()
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'last_row': 0.0, 'end_t': None,
     'rows': [], 'events': [], 'done': False, 'err': None, 'shot_keys': set(), 'shots0': shots_now(), 'main': None}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    new = sorted(shots_now() - S['shots0'])
    with open(OUTD + '/warmup_panel_test.json', 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'err': S['err'], 'main': S['main'], 'events': S['events'], 'rows': S['rows'], 'screenshots': new},
                  f, ensure_ascii=False, indent=0)
    _L('stop', msg, 'rows', len(S['rows']), 'shots', new)
def vis(wd):
    try:
        return str(wd.get_visibility()).split('.')[-1].split(':')[0]
    except Exception as ex:
        return 'ERR %s' % ex
def txt(wd):
    try:
        return str(wd.get_text())
    except Exception:
        return None
def brush_res(img):
    try:
        r = img.get_editor_property('brush').get_editor_property('resource_object')
        return r.get_name() if r else None
    except Exception:
        return None
def state(p, gm):
    sw = p.get_editor_property('SubtitleWidget')
    ep = sw.get_editor_property('ExercisePanel')
    d = {'t': round(time.time() - S['t0'], 2), 'panel': vis(ep), 'header': txt(ep.get_editor_property('HeaderText')),
         'title': txt(ep.get_editor_property('TitleText')), 'instr': txt(ep.get_editor_property('Instruction')),
         'count': txt(ep.get_editor_property('CountText')), 'demo': brush_res(ep.get_editor_property('DemoImage')),
         'icon': brush_res(ep.get_editor_property('Icon')), 'card': vis(sw.get_editor_property('ActionCard')),
         'campanel': vis(sw.get_editor_property('CameraPanel')), 'wind': p.get_editor_property('WindGauge'),
         'warming': bool(p.get_editor_property('IsWarmingUp')), 'run': bool(gm.get_editor_property('RunStarted'))}
    return d
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('Play stopped'); return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        if p is None or gm is None:
            return
        if S['main'] is None:
            S['main'] = bool(gm.get_editor_property('IsMainStage'))
        if not S['begun'] and now - S['t0'] > 1.5:
            gm.call_method('BeginMainStage' if S['main'] else 'BeginTutorial'); S['begun'] = True
            S['events'].append(['begin', round(now - S['t0'], 2), 'main' if S['main'] else 'tutorial']); return
        if not S['begun']:
            return
        if S['warm_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                S['warm_t'] = now; S['next_hip'] = now + 3.0
                S['events'].append(['warming', round(now - S['t0'], 2)])
            elif now - S['t0'] > 40:
                _stop('warm-up never started')
            return
        if now - S['last_row'] >= 0.25:
            S['last_row'] = now; S['rows'].append(state(p, gm))
        if S['hips'] < 5 and now >= S['next_hip']:
            before = state(p, gm)
            if S['hips'] in (0, 3) and ('shot%d' % S['hips']) not in S['shot_keys']:
                S['shot_keys'].add('shot%d' % S['hips'])
                S['events'].append(['shot', S['hips'], _safe_shot(w)])
            osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 1.4
            S['events'].append(['hipcircle', S['hips'], round(now - S['t0'], 2), before['count'], before['panel']])
            return
        if S['hips'] >= 5:
            if S['end_t'] is None:
                S['end_t'] = now
            elif now - S['end_t'] > 2.0:
                S['events'].append(['after', state(p, gm)])
                _stop('done')
    except Exception:
        S['err'] = traceback.format_exc()
        _stop('error ' + S['err'].replace('\n', ' / '))
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started')
