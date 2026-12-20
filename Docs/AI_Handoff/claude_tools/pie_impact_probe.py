# pie_impact_probe.py - Play only, nothing saved: NS_LaserImpact on the boss arena floor, pictures over time (12/04 night, HANDOFF 30).
#   L_MainStage open, StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_impact_probe.py',encoding='utf-8').read(), {})
#   (optional globals: SPAWN_AT = (x, y, z), SYS_PATH = asset path, SHOTS = True for real 'shot' pictures - editor window on screen)
# 1 s after the call: view target -> Cam_Boss, all widgets removed (clean 3D view), the system is spawned at SPAWN_AT;
# SceneCapture pictures (3D only) from the boss camera and a close camera at TIMES after the spawn
#   -> Saved/ClaudeSurvey/bossfx/imp/<NN>_<cam>_<t>.png ; real 'shot' (no UI) at 0.15 s and 0.9 s if the editor window is on screen.
# Log 'CLAUDE| IMP', Saved/ClaudeSurvey/bossfx/imp/probe.json
import unreal, json, os, time, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/bossfx/imp'
os.makedirs(OUTD, exist_ok=True)
try:
    SPAWN_AT
except NameError:
    SPAWN_AT = (50650.0, 0.0, 359.0)
try:
    SYS_PATH
except NameError:
    SYS_PATH = '/Game/_Jelly/FX/NS_LaserImpact'
try:
    SHOTS
except NameError:
    SHOTS = True
try:
    REAL
except NameError:
    REAL = False        # True: no SceneCapture (it stalls the game ~0.3 s a picture), only real 'shot' pictures at SHOT_AT
try:
    VIEW
except NameError:
    VIEW = 'boss'       # 'boss' = Cam_Boss, 'near' = a camera 500 in front-left of the spawn point (spawned in the Play world only)
TIMES = [] if REAL else [0.02, 0.08, 0.18, 0.32, 0.46, 0.7, 1.0, 1.6, 2.4, 3.4]
SHOT_AT = [0.05, 0.2, 0.45, 0.8, 1.4, 2.4] if REAL else [0.15, 0.9]
def _L(*a):
    unreal.log('CLAUDE| IMP ' + ' '.join(str(x) for x in a))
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
S = {'h': None, 't0': time.time(), 'stage': 'wait', 'ts': None, 'i': 0, 'j': 0, 'cap': None, 'out': {'caps': [], 'shots': []}, 'comp': None}
def cap(w, owner, name, loc, rot, fov):
    if S['cap'] is None:
        rt = unreal.RenderingLibrary.create_render_target2d(w, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8,
                                                            unreal.LinearColor(0, 0, 0, 1), False)
        c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=owner)
        c.set_editor_property('texture_target', rt)
        c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        c.set_editor_property('capture_every_frame', False)
        c.set_editor_property('capture_on_movement', False)
        c.set_editor_property('always_persist_rendering_state', True)
        S['cap'] = (c, rt)
    c, rt = S['cap']
    c.set_world_location_and_rotation(loc, rot, False, True)
    c.set_editor_property('fov_angle', fov)
    c.capture_scene()
    unreal.RenderingLibrary.export_render_target(w, rt, OUTD, name + '.png')
    S['out']['caps'].append(name)
def _stop(msg):
    if S['h'] is not None:
        unreal.unregister_slate_post_tick_callback(S['h'])
    S['out']['msg'] = msg
    with open(OUTD + '/probe.json', 'w', encoding='utf-8') as f:
        json.dump(S['out'], f, ensure_ascii=False, indent=1)
    _L('stop', msg)
def _tick(dt):
    try:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('Play stopped'); return
        ars = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C'))
        if not ars:
            return
        ar = ars[0]
        cam = ar.get_editor_property('BossCam')
        cc = cam.get_editor_property('camera_component')
        if S['stage'] == 'wait':
            if time.time() - S['t0'] < 1.0:
                return
            pc = unreal.GameplayStatics.get_player_controller(w, 0)
            if VIEW == 'near':
                cl = unreal.Vector(SPAWN_AT[0] - 430, SPAWN_AT[1] + 260, SPAWN_AT[2] + 170)
                tgt = unreal.Vector(SPAWN_AT[0], SPAWN_AT[1], SPAWN_AT[2] + 30)
                ec = ar.get_editor_property('ExitCam')          # the arena's cut camera (VentCamCut / XEyeCut use it the same way)
                ec.set_world_location_and_rotation(cl, unreal.MathLibrary.find_look_at_rotation(cl, tgt), False, True)
                ec.set_editor_property('field_of_view', 55.0)
                pc.set_view_target_with_blend(ar, 0.0)
            else:
                pc.set_view_target_with_blend(cam, 0.0)
            unreal.WidgetLayoutLibrary.remove_all_widgets(w)
            ns = unreal.load_asset(SYS_PATH)
            comp = unreal.NiagaraFunctionLibrary.spawn_system_at_location(w, ns, unreal.Vector(*SPAWN_AT), unreal.Rotator(0, 0, 0),
                                                                           unreal.Vector(1, 1, 1), True, True,
                                                                           unreal.NCPoolMethod.NONE, False)
            S['comp'] = comp
            S['ts'] = unreal.GameplayStatics.get_time_seconds(w)
            S['out']['spawn'] = {'at': list(SPAWN_AT), 'comp': str(comp.get_name()) if comp else None, 't': S['ts']}
            S['stage'] = 'run'
            _L('spawned', SPAWN_AT, comp)
            return
        if S['stage'] == 'run':
            age = unreal.GameplayStatics.get_time_seconds(w) - S['ts']
            if S['j'] < len(SHOT_AT) and age >= SHOT_AT[S['j']]:
                if SHOTS and _on_screen():
                    unreal.SystemLibrary.execute_console_command(w, 'shot')
                    S['out']['shots'].append(round(age, 3))
                else:
                    S['out']['shots'].append('skipped')
                S['j'] += 1
            if S['i'] < len(TIMES) and age >= TIMES[S['i']]:
                t = TIMES[S['i']]
                tag = '%02d' % S['i']
                cap(w, ar, tag + '_boss_%.2f' % t, cc.get_world_location(), cc.get_world_rotation(), cc.get_editor_property('field_of_view'))
                tgt = unreal.Vector(SPAWN_AT[0], SPAWN_AT[1], SPAWN_AT[2] + 30)
                cl = unreal.Vector(SPAWN_AT[0] - 430, SPAWN_AT[1] + 260, SPAWN_AT[2] + 170)
                cap(w, ar, tag + '_near_%.2f' % t, cl, unreal.MathLibrary.find_look_at_rotation(cl, tgt), 55.0)
                act = None
                try:
                    act = S['comp'].is_active() if S['comp'] else None
                except Exception:
                    act = 'gone'
                S['out'].setdefault('active', []).append([round(age, 3), str(act)])
                S['i'] += 1
            if S['i'] >= len(TIMES) and S['j'] >= len(SHOT_AT) and age > (SHOT_AT[-1] + 0.3 if SHOT_AT else 0):
                _stop('ok')
    except Exception:
        S['out']['err'] = traceback.format_exc()[-1500:]
        _L('ERR', S['out']['err'].replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
