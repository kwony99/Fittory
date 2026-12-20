# pie_subtitle_test.py - PIE check of the bottom movie-style subtitle (2026-11-18, HANDOFF.md 14-12)
# How: StartPIE on L_MainStage (throttle off), then editor python. Log 'CLAUDE| ST', result Saved/ClaudeSurvey/sub/sub_test.json,
#      7 x 'shot showui' -> Saved/Screenshots/WindowsEditor/. The camera preview panel is set to render opacity 0 every tick
#      so the captures never show the room (still check before sharing).
# Normal (11/18): bunny / drone WidgetComponents [0, 0] -> warm-up line ~2.5 s split in two at the middle space
#   ('출발 전에 태엽을 감자! 허리에 손을' / '올리고 골반을 크게 5바퀴 돌려줘!') -> '태엽 완충! 이제 출발하자!' ~9.4 s
#   -> first card '지금이야! 머리 조심해~' ~10.2 s -> fail '앗 뜨거워라..!' ~13.2 s (the test sends no squat)
#   -> boss intro '너무 고생했어! 덕분에 안전하게 도착했다!' ~21.6 s -> '이제 저 문으로 나가..' ~24.6 s
#   -> [경비 드론] '불량품 탈출 감지. 제거모드 시작' ~26.6 s -> '으아아아아악' ~29.2 s -> '드론을 피해 문으로 탈출하자!' ~31.0 s.
#   SubAlpha 0 -> 1 in ~0.1 s and 1 -> 0 in ~0.1 s, speaker '버니' / '경비 드론', no errors.
# BeginMainStage -> hipcircle x5 (warm-up line) -> first card (bunny cue line) -> teleport to X 47500 -> boss intro lines.
# Logs every subtitle change (speaker, text, time) and SubAlpha; 'shot showui' at key beats. Camera preview hidden (opacity 0).
import unreal, traceback, time, socket, struct, json, os
def _safe_shot(w, cmd='shot showui'):
    # UE 5.8 bug (HANDOFF 14-22): 'shot showui' while the editor window is minimized leaves a dead pointer in the Slate
    # renderer, and the editor crashes minutes or hours later when the window is drawn again. Only shoot when it is on screen.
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
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/sub'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/sub_test.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| ST ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'card_t': None,
     'tp_t': None, 'end_t': None, 'unhide_t': None, 'eye_q': False, 'phase_t': None, 'done': False, 'queue': [], 'shots': [],
     'changes': [], 'last': None, 'alpha': [], 'last_a': 0.0, 'wc': None}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({k: S[k] for k in ('shots', 'changes', 'alpha', 'wc')}, f, ensure_ascii=False, indent=1)
    _L('stop:', msg)
def _tick(dt):
    try:
        if S['done']:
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
        b = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        d = one('/Game/_Jelly/Blueprints/BP_Drone.BP_Drone_C')
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        if p is None or b is None or gm is None:
            return
        sw = p.get_editor_property('SubtitleWidget')
        if sw is None:
            return
        if S['wc'] is None:
            S['wc'] = [len(b.get_components_by_class(unreal.WidgetComponent)), len(d.get_components_by_class(unreal.WidgetComponent)) if d else None]
            _L('widget components bunny/drone', S['wc'])
        sw.get_editor_property('CameraPanel').set_render_opacity(0.0)
        t = round(now - S['t0'], 2)
        cur = (str(sw.get_editor_property('SpeakerText').get_text()), str(sw.get_editor_property('SubtitleText').get_text()))
        if cur != S['last']:
            S['last'] = cur
            S['changes'].append([t, cur[0], cur[1]])
            _L('sub t=%.2f [%s] %s' % (t, cur[0], cur[1]))
        a = round(sw.get_editor_property('SubAlpha'), 2)
        if abs(a - S['last_a']) >= 0.2 or (a in (0.0, 1.0) and a != S['last_a']):
            S['last_a'] = a
            S['alpha'].append([t, a])
        for item in list(S['queue']):
            if now >= item[0]:
                S['queue'].remove(item)
                _safe_shot(w)
                S['shots'].append([item[1], t, cur[0], cur[1]])
                _L('shot', item[1])
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage')
            S['begun'] = True
            return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now
                    S['next_hip'] = now + 2.0
                    S['queue'].append((now + 1.5, 'w_warm'))
                if S['hips'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle')
                    S['hips'] += 1
                    S['next_hip'] = now + 1.2
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now
                _L('run started')
            if now - S['t0'] > 45 and S['run_t'] is None:
                _stop('run did not start')
            return
        if S['card_t'] is None:
            card = sw.get_editor_property('ActionCard')
            vis = card.get_visibility()
            if vis != unreal.SlateVisibility.COLLAPSED and vis != unreal.SlateVisibility.HIDDEN:
                S['card_t'] = now
                S['queue'] += [(now + 0.7, 'c_card'), (now + 3.4, 'c_after')]
            elif now - S['run_t'] > 40:
                _stop('no card')
            return
        if S['tp_t'] is None:
            if now - S['card_t'] > 4.6:
                pl = p.get_actor_location()
                bl = b.get_actor_location()
                off = bl.x - pl.x
                p.set_actor_location(unreal.Vector(47500.0, 0.0, pl.z), False, True)
                b.set_actor_location(unreal.Vector(47500.0 + off, 0.0, bl.z), False, True)
                S['tp_t'] = now
                _L('teleported')
            return
        if S['end_t'] is None:
            if not gm.get_editor_property('RunStarted'):
                S['end_t'] = now
                S['queue'].append((now + 4.6, 'b_line1'))
                _L('stage end')
            elif now - S['tp_t'] > 20:
                _stop('no stage end')
            return
        if d and S['unhide_t'] is None and not d.get_editor_property('hidden'):
            S['unhide_t'] = now
            S['queue'] += [(now + 4.5, 'e_scream'), (now + 6.3, 'f_final')]
        if d and not S['eye_q'] and d.get_editor_property('EyeGlowNow') >= 0.97:
            S['eye_q'] = True
            S['queue'].append((now + 0.4, 'd_talk'))
        if ar and ar.get_editor_property('Phase') == 1 and S['phase_t'] is None:
            S['phase_t'] = now
        if S['phase_t'] is not None and now - S['phase_t'] > 2.0 and not S['queue']:
            _stop('done')
        elif now - S['end_t'] > 30:
            _stop('time limit')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
