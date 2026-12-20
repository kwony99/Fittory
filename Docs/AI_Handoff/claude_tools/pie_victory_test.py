# pie_victory_test.py - Play auto test of the new victory cheer + happy face (HANDOFF 26, 12/03). Editor window on screen for pictures
# (shots only when not minimized, _safe_shot).
#   1) py VT='pre'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_victory_test.py',encoding='utf-8').read())
#      -> save_guard backup (Saved/SaveGames) + CPU throttle off
#   2a) L_Home open, StartPIE, VT='home': ShowDone (training complete) -> every frame: anim, FaceBlend of the head / hair slots, 9 s
#       -> Play Animation Idle_V3 (another anim) 1.5 s -> ApplySkin(2) (Explorer): component materials = the skin mesh's own?
#       -> ShowDone again 3 s (face on the skin) -> ApplySkin(0). Pictures at +0.3 s (default face) and +2 s (happy).
#   2b) L_MainStage open, StartPIE, VT='main': pie_stage_clear_test.py 'run' (to DroneDefeated and the clear screen) + this sampler
#       (anim + FaceBlend every frame from DroneDefeated to 9 s after the clear screen)
#   3) StopPIE, VT='post' -> save_guard restore + CPU throttle on
# Result: Saved/ClaudeSurvey/vic/vt_<mode>.json, log 'CLAUDE| VT'
import unreal, time, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/vic'
os.makedirs(OUTD, exist_ok=True)
TOOLS = ROOT + 'Docs/AI_Handoff/claude_tools/'
def _L(*a):
    unreal.log('CLAUDE| VT ' + ' '.join(str(x) for x in a))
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
def gw():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
def one(w, path):
    a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
    return a[0] if a else None
def anim_of(comp):
    # the single node instance's asset (animation_data.anim_to_play stays empty in Play) + its play position
    try:
        i = comp.get_anim_instance()
        a = i.get_animation_asset() if hasattr(i, 'get_animation_asset') else None
        return [a.get_name() if a else None, round(comp.get_position(), 3)]
    except Exception:
        return [None, None]
def face(comp):
    out = {}
    try:
        names = [str(n) for n in comp.get_material_slot_names()]
    except Exception:
        names = []
    for i, sn in enumerate(names):
        if 'Head' not in sn and 'Hair' not in sn:
            continue
        m = comp.get_material(i)
        if isinstance(m, unreal.MaterialInstanceDynamic):
            try:
                v = m.k2_get_scalar_parameter_value('FaceBlend')
            except Exception:
                v = m.get_scalar_parameter_value('FaceBlend')
            out[sn] = round(float(v), 3)
        else:
            out[sn] = 'static'
    return out
def mats_match(comp):
    # every component material (or a dynamic material's parent) = the mesh asset's own material for that slot
    mesh = comp.get_skeletal_mesh_asset() if hasattr(comp, 'get_skeletal_mesh_asset') else comp.get_editor_property('skeletal_mesh_asset')
    own = [sm.get_editor_property('material_interface') for sm in mesh.get_editor_property('materials')]
    bad = []
    for i, o in enumerate(own):
        m = comp.get_material(i)
        base = m.get_editor_property('parent') if isinstance(m, unreal.MaterialInstanceDynamic) else m
        if base != o:
            bad.append([i, base.get_name() if base else None, o.get_name() if o else None])
    return mesh.get_name(), bad
PERF = '/Script/UnrealEd.Default__EditorPerformanceSettings'
try:
    VT
except NameError:
    VT = 'home'
R = {'mode': VT, 'tl': [], 'events': [], 'shots': []}
def save(msg):
    R['msg'] = msg
    with open(OUTD + '/vt_%s.json' % VT, 'w', encoding='utf-8') as f:
        json.dump(R, f, ensure_ascii=False, indent=0)
    _L(VT, 'saved:', msg, 'samples', len(R['tl']))

if VT in ('pre', 'post'):
    SAVE_GUARD = 'backup' if VT == 'pre' else 'restore'
    exec(open(TOOLS + 'save_guard.py', encoding='utf-8').read())
    unreal.ToolsetLibrary.set_object_properties(unreal.find_object(None, PERF), json.dumps({'bThrottleCPUWhenNotForeground': VT == 'post'}))
    _L(VT, 'save guard', SAVE_GUARD, 'throttle', VT == 'post')

elif VT == 'home':
    S = {'h': None, 't0': time.time(), 'phase': 'wait', 'pt': None, 'done': False, 'shot': set()}
    IDLE = unreal.load_asset('/Game/_SourceArt/bunny_v3/Anims/Idle_V3')
    def _stop(msg):
        S['done'] = True
        unreal.unregister_slate_post_tick_callback(S['h'])
        save(msg)
    def _tick(dt):
        try:
            if S['done']:
                return
            now = time.time()
            w = gw()
            if w is None:
                _stop('no game world'); return
            mgr = one(w, '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C')
            if mgr is None:
                return
            b = mgr.get_editor_property('Bunny')
            comp = b.get_editor_property('skeletal_mesh_component')
            ph = S['phase']
            if ph == 'wait':
                if now - S['t0'] > 1.5:
                    mgr.call_method('ApplySkin', (0,))
                    mgr.call_method('ShowDone')
                    S['phase'] = 'done1'; S['pt'] = now
                    R['events'].append([round(now - S['t0'], 2), 'ShowDone (default)'])
                return
            t = round(now - S['pt'], 3)
            R['tl'].append([ph, t, anim_of(comp), face(comp)])
            if ph in ('done1', 'done2'):
                for at, nm in ((0.3, 'face0'), (2.0, 'face1'), (7.0, 'loop')):
                    key = ph + nm
                    if t >= at and key not in S['shot'] and not (ph == 'done2' and nm == 'loop'):
                        S['shot'].add(key); R['shots'].append([key, _safe_shot(w), round(now, 2)])
            if ph == 'done1' and t >= 9.0:
                comp.play_animation(IDLE, True)
                S['phase'] = 'idle'; S['pt'] = now
                R['events'].append([round(now - S['t0'], 2), 'play Idle_V3'])
            elif ph == 'idle' and t >= 1.5:
                mgr.call_method('ApplySkin', (2,))
                S['phase'] = 'skin'; S['pt'] = now
                R['events'].append([round(now - S['t0'], 2), 'ApplySkin 2'])
            elif ph == 'skin' and t >= 0.4:
                R['skin_mats'] = mats_match(comp)
                mgr.call_method('ShowDone')
                S['phase'] = 'done2'; S['pt'] = now
                R['events'].append([round(now - S['t0'], 2), 'ShowDone (skin 2)', R['skin_mats']])
            elif ph == 'done2' and t >= 3.0:
                R['skin_parents'] = [[str(n), (comp.get_material(i).get_editor_property('parent').get_name() if isinstance(comp.get_material(i), unreal.MaterialInstanceDynamic) else comp.get_material(i).get_name())]
                                     for i, n in enumerate(comp.get_material_slot_names()) if 'Head' in str(n) or 'Hair' in str(n)]
                mgr.call_method('ApplySkin', (0,))
                R['back_mats'] = mats_match(comp)
                _stop('ok')
        except Exception:
            R['err'] = traceback.format_exc()
            _stop('error')
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('home test started')

elif VT == 'main':
    # the stage clear test runs in its own namespace (it has its own R / save)
    exec(open(TOOLS + 'pie_stage_clear_test.py', encoding='utf-8').read(), {'__name__': 'sct_run', 'SCT': 'run'})
    M = {'h': None, 't0': time.time(), 'clear': None, 'done': False, 'on': False, 'shot': set()}
    def _mstop(msg):
        M['done'] = True
        unreal.unregister_slate_post_tick_callback(M['h'])
        save(msg)
    def _mtick(dt):
        try:
            if M['done']:
                return
            now = time.time()
            if now - M['t0'] > 200:
                _mstop('timeout'); return
            w = gw()
            if w is None:
                return
            ar = one(w, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
            b = one(w, '/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
            if ar is None or b is None:
                return
            comp = b.get_editor_property('SkeletalMesh')
            an = anim_of(comp)
            if not M['on']:
                if an[0] == 'Ex_Victory_V3':
                    M['on'] = True; R['events'].append([round(now - M['t0'], 2), 'victory anim seen'])
                else:
                    return
            t = round(now - M['t0'], 3)
            R['tl'].append([t, an, face(comp)])
            if M['clear'] is None and ar.get_editor_property('ClearWidget') is not None:
                M['clear'] = now; R['events'].append([t, 'clear shown'])
            if M['clear'] is not None:
                ct = now - M['clear']
                for at, nm in ((0.3, 'clear_face0'), (2.0, 'clear_face1'), (7.5, 'clear_loop')):
                    if ct >= at and nm not in M['shot']:
                        M['shot'].add(nm); R['shots'].append([nm, _safe_shot(w), round(now, 2)])
                if ct >= 9.0:
                    _mstop('ok')
        except Exception:
            R['err'] = traceback.format_exc()
            _mstop('error')
    M['h'] = unreal.register_slate_post_tick_callback(_mtick)
    _L('main sampler started')
