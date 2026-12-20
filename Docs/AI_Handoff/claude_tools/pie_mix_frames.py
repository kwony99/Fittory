# pie_mix_frames.py - PIE frame strip: hold a retargeted animation on the game bunny at chosen times and screenshot each (2026-11-18, HANDOFF.md 14-17)
# Use to look at a few frames closely (e.g. a leg pop between frames 9 and 13). Runtime only (camera moved during Play, level NOT changed).
# How: StartPIE on L_MainStage (throttle off), then
#   py ANIM='Boss_WindBack_V3'; TIMES=[0.267,0.3,0.333,0.367,0.4,0.433]; TAG='before'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_mix_frames.py',encoding='utf-8').read())
# Flow: BeginMainStage -> fake hipcircle x5 -> run -> DebugJumpToBoss -> boss intro -> boss input on -> play ANIM, play rate 0 ->
#   camera behind-right of the bunny, low -> for each time: Set Position -> shot -> stop (all before the first wind, 3.2 s after input on).
# Result: Saved/ClaudeSurvey/s4/mix_frames_<TAG>.json (shot order + times), log 'CLAUDE| MXF'. The webcam picture is made transparent.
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
try:
    ANIM
except NameError:
    ANIM = 'Boss_WindBack_V3'
try:
    TIMES
except NameError:
    TIMES = [0.267, 0.3, 0.333, 0.367, 0.4, 0.433]
try:
    TAG
except NameError:
    TAG = 'x'
try:
    CAM_OFS
except NameError:
    CAM_OFS = (-150.0, 150.0, 55.0)   # from the bunny: x (towards the boss camera), y, z
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/mix_frames_' + TAG + '.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| MXF ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'boss_t': None, 'done': False, 'plan': [], 'shots': [], 'info': {'anim': ANIM, 'times': TIMES, 'tag': TAG}}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'shots': S['shots'], 'info': S['info'], 'msg': msg}, f, ensure_ascii=False, indent=1)
    _L('stop:', msg, 'shots', len(S['shots']))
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
        if p is None or b is None or gm is None or ar is None:
            return
        sw = p.get_editor_property('SubtitleWidget')
        if sw is None:
            return
        try:
            sw.get_editor_property('CameraPanel').get_editor_property('CameraView').set_render_opacity(0.0)
        except Exception:
            sw.get_editor_property('CameraPanel').set_render_opacity(0.0)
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
        m = b.get_editor_property('SkeletalMesh')
        if S['boss_t'] is None:
            if ar.get_editor_property('InputOn'):
                S['boss_t'] = now
                bl = b.get_actor_location()
                S['info']['bunny'] = [round(bl.x), round(bl.y), round(bl.z)]
                pos = unreal.Vector(bl.x + CAM_OFS[0], bl.y + CAM_OFS[1], bl.z + CAM_OFS[2])
                look = unreal.Vector(bl.x, bl.y, bl.z + 25.0)
                S['plan'].append((now + 0.15, 'play', None, pos, look))
                S['plan'].append((now + 0.3, 'cam', None, pos, look))
                tt = now + 0.45
                for t in TIMES:
                    S['plan'].append((tt, 'pos', t, None, None))
                    S['plan'].append((tt + 0.2, 'shot', t, None, None))
                    tt += 0.35
                S['plan'].append((tt + 0.1, 'end', None, None, None))
            elif now - S['tp_t'] > 60:
                _stop('boss input never turned on')
            return
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, val, pos, tgt = item[1], item[2], item[3], item[4]
            if kind == 'play':
                anim = unreal.load_asset('/Game/_SourceArt/bunny_v3/Anims/' + ANIM)
                m.play_animation(anim, True)
                m.set_play_rate(0.0)
                _L('play', ANIM, anim is not None)
            elif kind == 'cam':
                cam = ar.get_editor_property('BossCam')
                rot = unreal.MathLibrary.find_look_at_rotation(pos, tgt)
                cam.set_actor_location_and_rotation(pos, rot, False, True)
                _L('cam')
            elif kind == 'pos':
                m.set_play_rate(0.0)
                m.set_position(val, False)
            elif kind == 'shot':
                _safe_shot(w)
                an = ''
                try:
                    a = m.get_anim_instance().get_animation_asset()
                    an = a.get_name() if a else ''
                except Exception:
                    pass
                S['shots'].append([val, round(now - S['t0'], 2), an, round(m.get_position(), 3)])
                _L('shot', val, an, round(m.get_position(), 3))
            elif kind == 'end':
                _stop('done')
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered', ANIM, TAG, TIMES)
