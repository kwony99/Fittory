# pie_xeye_probe.py - Play only, nothing saved: the X eyes on the drone's lenses (M_Drone_EyeGlow 'XEyes'), real pictures (12/04, HANDOFF 30).
#   L_MainStage open, StartPIE, editor window on screen, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_xeye_probe.py',encoding='utf-8').read(), {})
#   optional globals: SET = {'XSize': 7.0, ...} material values to try (scalar parameters on the drone Body), DEBUG = True (first two
#   pictures with XDebug = 1: lens green, 5-unit rings red, eye axes blue)
# The drone is moved in front of the boss camera (its own Tick off), all widgets removed, the arena's ExitCam frames its face.
# Pictures (console 'shot', no UI) in this order -> Saved/Screenshots/WindowsEditor/ScreenShotNNNNN.png, list in
# Saved/ClaudeSurvey/bossfx/xeye/probe.json: [debug_measure, debug_cut,] normal_cut, x_<age> x 7 (the stutter), x_measure, x_far
# ('measure' = 15 m straight down the face normal, FOV 12: about 0.1 mesh unit a pixel, for sizes)
# Log 'CLAUDE| XEP'
import unreal, json, os, time, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/bossfx/xeye'
os.makedirs(OUTD, exist_ok=True)
try:
    SET
except NameError:
    SET = {}
try:
    DEBUG
except NameError:
    DEBUG = True
try:
    DRONE_AT
except NameError:
    DRONE_AT = (51500.0, 0.0, 760.0)
EYE_MID = unreal.Vector(0.0, 70.8, 1.8)       # between the two lenses, mesh units (BP_BossArena EyeL / EyeR)
CUT = (650.0, 40.0, 45.0)                      # XEyeCut camera: XCamDist, XCamUp, XCamFov
FRONT = (230.0, 0.0, 40.0)
MEASURE = (1500.0, 0.0, 12.0)                 # straight down the face normal, narrow lens: ~0.1 mesh unit a pixel
AGES = [0.05, 0.2, 0.32, 0.5, 0.7, 1.0, 2.0]
def _L(*a):
    unreal.log('CLAUDE| XEP ' + ' '.join(str(x) for x in a))
def _on_screen():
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
S = {'h': None, 't0': time.time(), 'stage': 'wait', 'q': [], 'out': {'shots': [], 'set': SET}, 'tq': None, 'xs': None}
def _stop(msg):
    if S['h'] is not None:
        unreal.unregister_slate_post_tick_callback(S['h'])
    S['out']['msg'] = msg
    with open(OUTD + '/probe.json', 'w', encoding='utf-8') as f:
        json.dump(S['out'], f, ensure_ascii=False, indent=1)
    _L('stop', msg)
def _cam(ar, body, mode):
    xf = body.get_world_transform()
    mid = unreal.MathLibrary.transform_location(xf, EYE_MID)
    face = body.get_right_vector()
    d, up, fov = {'front': FRONT, 'measure': MEASURE}.get(mode, CUT)
    loc = mid + face * d + unreal.Vector(0.0, 0.0, up)
    ec = ar.get_editor_property('ExitCam')
    ec.set_world_location_and_rotation(loc, unreal.MathLibrary.find_look_at_rotation(loc, mid), False, True)
    ec.set_editor_property('field_of_view', fov)
def _shot(w, name, age=None):
    if _on_screen():
        unreal.SystemLibrary.execute_console_command(w, 'shot')
        S['out']['shots'].append([name, None if age is None else round(age, 3)])
    else:
        S['out']['shots'].append([name, 'skipped - editor window not on screen'])
def _tick(dt):
    try:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('Play stopped'); return
        ars = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C'))
        drs = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_Drone.BP_Drone_C'))
        if not ars or not drs:
            return
        ar, dr = ars[0], drs[0]
        body = dr.get_editor_property('Body')
        now = unreal.GameplayStatics.get_time_seconds(w)
        if S['stage'] == 'wait':
            if time.time() - S['t0'] < 1.0:
                return
            dr.set_actor_tick_enabled(False)
            dr.set_actor_hidden_in_game(False)
            dr.set_actor_location(unreal.Vector(*DRONE_AT), False, True)
            if body.get_right_vector().x > 0.0:             # face (+y of the body) must look back at the boss camera (-x)
                r = dr.get_actor_rotation()
                dr.set_actor_rotation(unreal.Rotator(roll=r.roll, pitch=r.pitch, yaw=r.yaw + 180.0), True)
            unreal.WidgetLayoutLibrary.remove_all_widgets(w)
            pc = unreal.GameplayStatics.get_player_controller(w, 0)
            pc.set_view_target_with_blend(ar, 0.0)
            for k, v in SET.items():
                body.set_scalar_parameter_value_on_materials(k, float(v))
            mids = []
            for i in range(body.get_num_materials()):
                m = body.get_material(i)
                mids.append(str(m.get_name()) if m else None)
            S['out']['setup'] = {'face': str(body.get_right_vector()), 'mats': mids, 'drone': str(dr.get_actor_location())}
            plan = []
            if DEBUG:
                plan += [('dbg', 'measure', 'debug_measure'), ('wait', 0.3), ('dbg', 'cut', 'debug_cut'), ('wait', 0.3)]
            plan += [('normal', 'cut', 'normal_cut'), ('wait', 0.3), ('xon', None, None)]
            S['q'] = plan
            S['stage'] = 'plan'
            S['tq'] = now + 0.4
            _L('setup', S['out']['setup'])
            return
        if S['stage'] == 'plan':
            if now < S['tq']:
                return
            if not S['q']:
                S['stage'] = 'x'; return
            it = S['q'].pop(0)
            if it[0] == 'wait':
                S['tq'] = now + it[1]; return
            if it[0] == 'dbg':
                body.set_scalar_parameter_value_on_materials('XEyes', 0.0)
                body.set_scalar_parameter_value_on_materials('XDebug', 1.0)
                _cam(ar, body, it[1])
                S['pending'] = it[2]; S['stage'] = 'shoot'; S['tq'] = now + 0.35; return
            if it[0] == 'normal':
                body.set_scalar_parameter_value_on_materials('XDebug', 0.0)
                body.set_scalar_parameter_value_on_materials('XEyes', 0.0)
                body.set_scalar_parameter_value_on_materials('EyeGlow', 1.0)
                _cam(ar, body, it[1])
                S['pending'] = it[2]; S['stage'] = 'shoot'; S['tq'] = now + 0.35; return
            if it[0] == 'xon':
                _cam(ar, body, 'cut')
                body.set_scalar_parameter_value_on_materials('XStart', now)
                body.set_scalar_parameter_value_on_materials('XEyes', 1.0)
                S['xs'] = now; S['i'] = 0; S['stage'] = 'x'; return
        if S['stage'] == 'shoot':
            if now < S['tq']:
                return
            _shot(w, S['pending'])
            S['stage'] = 'plan'; S['tq'] = now + 0.35; return
        if S['stage'] == 'x':
            age = now - S['xs']
            i = S['i']
            if i < len(AGES):
                if age >= AGES[i]:
                    _shot(w, 'x_%.2f' % AGES[i], age); S['i'] += 1
                return
            if i == len(AGES):
                _cam(ar, body, 'measure'); S['i'] += 1; S['tq'] = now + 0.3; return
            if i == len(AGES) + 1 and now >= S['tq']:
                _shot(w, 'x_measure', age); S['i'] += 1; S['tq'] = now + 0.4; return     # the picture is taken a frame later
            if i == len(AGES) + 2 and now >= S['tq']:
                pc = unreal.GameplayStatics.get_player_controller(w, 0)
                pc.set_view_target_with_blend(ar.get_editor_property('BossCam'), 0.0)
                S['i'] += 1; S['tq'] = now + 0.4; return
            if i == len(AGES) + 3 and now >= S['tq']:
                _shot(w, 'x_far', age); S['i'] += 1; S['tq'] = now + 0.4; return
            if i == len(AGES) + 4 and now >= S['tq']:
                try:
                    m0 = body.get_material(0)
                    S['out']['params'] = {k: m0.get_scalar_parameter_value(k) for k in
                                          ('XEyes', 'XStart', 'XSize', 'XWidth', 'XEyeX', 'XIntensity', 'EyeGlow', 'XDebug')}
                except Exception as ex:
                    S['out']['params'] = 'n/a ' + str(ex)[:120]
                _stop('ok')
    except Exception:
        S['out']['err'] = traceback.format_exc()[-1500:]
        _L('ERR', S['out']['err'].replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered', 'on screen' if _on_screen() else 'EDITOR WINDOW NOT ON SCREEN - pictures will be skipped')
