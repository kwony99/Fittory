# pie_home_test.py - Play test of the home screens on L_Home (2026-11-20, HANDOFF 15)
# How: open L_Home, throttle off (Default__EditorPerformanceSettings bThrottleCPUWhenNotForeground false), StartPIE, then
#   py PLAN_OVERRIDE=None; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_home_test.py',encoding='utf-8').read())
#   (PLAN_OVERRIDE = list of (seconds, 'shot'|'click'|'end', arg) runs another plan; PIE stops by itself only if you call StopPIE)
# It clicks the buttons by broadcasting OnClicked (home -> 훈련소 -> 훈련 시작 -> 선물 -> 닫기 -> 달력 -> X -> 일시정지 -> 뒤로)
# and takes 'shot showui' pictures (Saved/Screenshots/WindowsEditor). Result: Saved/ClaudeSurvey/home/pie_home_test.json, log 'CLAUDE| PHT'.
import unreal, time, json, os, traceback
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
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')   # e.g. C:/UnrealProjects/Capstone1_Project/
SHOTD = ROOT + 'Saved/Screenshots/WindowsEditor'
OUTP = ROOT + 'Saved/ClaudeSurvey/home/pie_home_test.json'
def _L(*a):
    unreal.log('CLAUDE| PHT ' + ' '.join(str(x) for x in a))
def shots():
    try:
        return set(f for f in os.listdir(SHOTD) if f.lower().endswith('.png'))
    except Exception:
        return set()
try:
    PLAN_OVERRIDE
except NameError:
    PLAN_OVERRIDE = None
T = {'h': None, 't0': time.time(), 'done': False, 'step': 0, 'log': [], 'before': shots(), 'gi': None}
PLAN = [(2.5, 'shot', 'home'), (3.0, 'click', ('WBP_Home', 'Btn_TabTraining')), (4.5, 'shot', 'setup'),
        (5.0, 'click', ('WBP_TrainingSetup', 'Btn_StartTraining')), (7.5, 'shot', 'hud'),
        (8.0, 'click', ('WBP_TrainingHUD', 'Btn_Gift')), (9.5, 'shot', 'reward'), (10.0, 'click', ('WBP_RewardPopup', 'Btn_Close')),
        (10.5, 'click', ('WBP_TrainingHUD', 'Btn_Calendar')), (12.0, 'shot', 'record'), (12.5, 'click', ('WBP_RecordPopup', 'Btn_X')),
        (13.0, 'click', ('WBP_TrainingHUD', 'Btn_Pause')), (15.0, 'shot', 'setup_back'), (15.5, 'click', ('WBP_TrainingSetup', 'Btn_Back')),
        (17.0, 'shot', 'home_back'), (18.0, 'end', None)]
if PLAN_OVERRIDE:
    PLAN = PLAN_OVERRIDE
def find_widget(cls_name):
    # newest live instance of <cls_name>_C under the PIE game instance
    best = None
    for i in range(12):
        o = unreal.find_object(None, '%s.%s_C_%d' % (T['gi'], cls_name, i))
        if o is not None and o.is_in_viewport():
            best = o
    return best
def stop(msg):
    T['done'] = True
    unreal.unregister_slate_post_tick_callback(T['h'])
    new = sorted(shots() - T['before'])
    json.dump({'msg': msg, 'log': T['log'], 'new_shots': new}, open(OUTP, 'w', encoding='utf-8'), ensure_ascii=False)
    _L('stop', msg, 'new shots', new)
def tick(dt):
    try:
        if T['done']:
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            stop('no game world'); return
        if T['gi'] is None:
            mg = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C'))
            if not mg:
                return
            hw = mg[0].get_editor_property('HomeWidget')
            if hw is None:
                return
            T['gi'] = hw.get_path_name().rsplit('.', 1)[0]
            _L('game instance', T['gi'], 'home widget', hw.get_name())
        t = time.time() - T['t0']
        while T['step'] < len(PLAN) and t >= PLAN[T['step']][0]:
            at, kind, arg = PLAN[T['step']]; T['step'] += 1
            if kind == 'shot':
                _safe_shot(w)
                T['log'].append([round(t, 2), 'shot', arg]); _L('shot', arg)
            elif kind == 'click':
                wd = find_widget(arg[0])
                if wd is None:
                    T['log'].append([round(t, 2), 'missing', arg[0]]); _L('missing widget', arg[0]); continue
                b = wd.get_editor_property(arg[1])
                b.on_clicked.broadcast()
                T['log'].append([round(t, 2), 'click', arg[0], arg[1], wd.get_name()]); _L('click', wd.get_name(), arg[1])
            elif kind == 'end':
                pc = unreal.GameplayStatics.get_player_controller(w, 0)
                vt = pc.get_view_target()
                T['log'].append([round(t, 2), 'viewtarget', vt.get_actor_label() if vt else None])
                stop('done'); return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        stop('error')
T['h'] = unreal.register_slate_post_tick_callback(tick)
_L('registered')
