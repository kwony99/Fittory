# pie_boss_polish_test.py - PIE auto test for the 4-1 polish (2026-11-18, HANDOFF.md 14-15)
#   1) intro with the new Cam_Boss: shots when the bunny arrives, when the drone arrives
#   2) PlayScared: fall -> sit -> reverse get-up (shots + anim log)
#   3) side hop: 4 hops with one shot each at a different moment, plus edge cases
#      (double stretch, edge lane, squat during hop, jump squat during hop, hop during jump squat)
# How: StartPIE on L_MainStage (throttle off: Default__EditorPerformanceSettings bThrottleCPUWhenNotForeground false), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss_polish_test.py',encoding='utf-8').read())
#   It stops by itself (~50 s after registering); then StopPIE and throttle back to true.
# The webcam picture (CameraPanel.CameraView) is made transparent every frame.
# Result: Saved/ClaudeSurvey/s4/boss_polish_test.json (shots, checks, events, per-frame log), log lines 'CLAUDE| BPT'
# Normal results (2026-11-18):
#   scared: Stumble_Backwards_V3 plays to ~2.1 s (sitting), then PlayRate -1.5 back to 0, then Idle_V3 (about 3.5 s in all)
#   hop:    Jumping_V3 from 0.45 at rate 1.8, Dodging 1 for 0.7 s, then Idle_V3.
#           Bunny Y moves at a constant 1300/s (LaneConstSpeed) -> 460 in ~0.35 s = lands on the new lane
#           (shots: 0.12 s ~ 1/3 of the way, 0.25 s ~ 3/4, 0.42 s and 0.62 s on the lane)
#   checks: after_hops lane 0 / double lane 1 (2nd stretch ignored) / edge lane 1, Dodging 0 /
#           sq_in_hop Air_Squat, Dodging 0 / sq_after_hop_end rate 0 at 0.82 / sq_up_idle Idle /
#           js_in_hop Jumping pos ~0.1 rate 1, Dodging 0 / js_after_hop_end Jumping pos ~0.9 / js_end_idle Idle /
#           hop_in_js Jumping rate 1.8, Dodging 1 / hop_in_js_end Idle, Dodging 0
# Anim name: SkeletalMesh.get_anim_instance() (AnimSingleNodeInstance).get_animation_asset()
#   (get_single_node_instance is not in Python)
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
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/boss_polish_test.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| BPT ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'arrive_t': None, 'drone_t': None, 'scared_t': None, 'boss_t': None, 'done': False, 'plan': [], 'shots': [],
     'checks': [], 'log': [], 'last_anim': '', 'events': [], 'last_run': False}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'shots': S['shots'], 'checks': S['checks'], 'events': S['events'], 'log': S['log']}, f, ensure_ascii=False)
    _L('stop:', msg, 'shots', len(S['shots']), 'checks', len(S['checks']))
def anim_state(b):
    m = b.get_editor_property('SkeletalMesh')
    an = ''
    try:
        sni = m.get_anim_instance()   # AnimSingleNodeInstance while PlayAnimation is used
        a = sni.get_animation_asset() if sni else None
        an = a.get_name() if a else ''
    except Exception as e:
        an = 'ERR ' + str(e)[:40]
    try:
        pos = m.get_position()
        rate = m.get_play_rate()
    except Exception:
        pos, rate = -1.0, -9.0
    hz = m.get_socket_location('hips').z
    return an, pos, rate, hz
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
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        dr = one('/Game/_Jelly/Blueprints/BP_Drone.BP_Drone_C')
        if p is None or b is None or gm is None or ar is None:
            return
        sw = p.get_editor_property('SubtitleWidget')
        if sw is None:
            return
        try:
            sw.get_editor_property('CameraPanel').get_editor_property('CameraView').set_render_opacity(0.0)
        except Exception:
            sw.get_editor_property('CameraPanel').set_render_opacity(0.0)
        t = round(now - S['t0'], 3)
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage')
            S['begun'] = True
            return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now
                    S['next_hip'] = now + 2.0
                if S['hips'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle')
                    S['hips'] += 1
                    S['next_hip'] = now + 1.2
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now
            if now - S['t0'] > 45 and S['run_t'] is None:
                _stop('run did not start')
            return
        if S['tp_t'] is None:
            if now - S['run_t'] > 1.0:
                gm.call_method('DebugJumpToBoss')
                S['tp_t'] = now
            return
        an, pos, rate, hz = anim_state(b)
        bl = b.get_actor_location()
        if an != S['last_anim']:
            S['events'].append([t, 'anim', an, round(pos, 2), round(rate, 2), round(bl.x), round(bl.y)])
            S['last_anim'] = an
        dod = ar.get_editor_property('Dodging')
        sq = ar.get_editor_property('Squatting')
        lane = b.get_editor_property('CurrentLane')
        # dense log while something interesting can happen
        if S['scared_t'] is not None or S['boss_t'] is not None:
            S['log'].append([t, an[:6], round(pos, 3), round(rate, 2), round(bl.x, 1), round(bl.y, 1), round(hz, 1), int(dod), int(sq), lane])
        # --- intro watch ---
        if S['arrive_t'] is None and an == 'Idle_V3' and abs(bl.x - 50650) < 5:
            S['arrive_t'] = now
            S['plan'].append((now + 1.6, 'shot', 'intro_arrive', None))
        if S['drone_t'] is None and dr is not None and dr.get_editor_property('IntroState') == 6:
            S['drone_t'] = now
            S['plan'].append((now + 0.6, 'shot', 'intro_drone', None))
        if S['scared_t'] is None and an == 'Stumble_Backwards_V3':
            S['scared_t'] = now
            for d in (0.3, 0.8, 1.4, 2.0, 2.5, 2.9, 3.3, 3.8):
                S['plan'].append((now + d, 'shot', 'scared_%.1f' % d, None))
            S['plan'].sort(key=lambda x: x[0])
        # --- boss tests ---
        if S['boss_t'] is None and gm.get_editor_property('BossActive'):
            S['boss_t'] = now
            S['events'].append([t, 'boss_active'])
            T = now + 0.5
            P = []
            # four hops, one shot each at a different moment of the hop
            P += [(T + 0.0, 'osc', 'stretch', 1), (T + 0.12, 'shot', 'hop1_0.12s', None)]
            P += [(T + 1.5, 'osc', 'stretch', -1), (T + 1.5 + 0.25, 'shot', 'hop2_0.25s', None)]
            P += [(T + 3.0, 'osc', 'stretch', -1), (T + 3.0 + 0.42, 'shot', 'hop3_0.42s', None)]
            P += [(T + 4.5, 'osc', 'stretch', 1), (T + 4.5 + 0.62, 'shot', 'hop4_0.62s', None)]
            P += [(T + 5.6, 'check', 'after_hops', None)]
            # second stretch while still hopping -> ignored (lane stays +1, not back to 0)
            P += [(T + 6.0, 'osc', 'stretch', 1), (T + 6.2, 'osc', 'stretch', -1), (T + 7.0, 'check', 'double', None)]
            # edge lane: already right, +1 again -> nothing
            P += [(T + 7.5, 'osc', 'stretch', 1), (T + 7.6, 'check', 'edge', None)]
            # squat during a hop -> squat wins, the hop end does not play idle
            P += [(T + 8.5, 'osc', 'stretch', -1), (T + 8.7, 'osc', 'squatdown', 1), (T + 8.8, 'check', 'sq_in_hop', None),
                  (T + 9.6, 'check', 'sq_after_hop_end', None), (T + 10.5, 'osc', 'squatup', 1), (T + 11.4, 'check', 'sq_up_idle', None)]
            # jump squat during a hop -> jump wins
            P += [(T + 12.0, 'osc', 'stretch', -1), (T + 12.2, 'osc', 'jumpsquat', 1), (T + 12.3, 'check', 'js_in_hop', None),
                  (T + 13.1, 'check', 'js_after_hop_end', None), (T + 14.1, 'check', 'js_end_idle', None)]
            # hop during a jump squat -> hop plays, jump-squat end does not cut it
            P += [(T + 15.0, 'osc', 'jumpsquat', 1), (T + 16.3, 'osc', 'stretch', 1), (T + 16.75, 'check', 'hop_in_js', None),
                  (T + 17.2, 'check', 'hop_in_js_end', None), (T + 17.6, 'check', 'hop_in_js_idle', None)]
            P += [(T + 18.2, 'end', '', None)]
            S['plan'] += P
            S['plan'].sort(key=lambda x: x[0])
        if S['boss_t'] is None and S['tp_t'] is not None and now - S['tp_t'] > 60:
            _stop('boss input never turned on')
            return
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name, val = item[1], item[2], item[3]
            if kind == 'shot':
                _safe_shot(w)
                S['shots'].append([name, t, an, round(pos, 3), round(rate, 2), round(bl.x), round(bl.y), round(hz, 1)])
                _L('shot', name, an, round(pos, 2))
            elif kind == 'osc':
                osc('/jelly/' + name, val)
                S['events'].append([t, 'osc', name, val])
            elif kind == 'check':
                S['checks'].append([name, t, an, round(pos, 3), round(rate, 2), round(bl.y), lane, int(dod), int(sq)])
                _L('check', name, an, round(pos, 2), round(rate, 2), lane, int(dod), int(sq))
            elif kind == 'end':
                _stop('done')
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
