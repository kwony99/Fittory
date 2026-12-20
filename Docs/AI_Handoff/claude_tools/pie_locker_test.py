# pie_locker_test.py - Play test of the locker on L_Home (2026-11-20, HANDOFF 16)
# Before Play (editor, not in Play): py LOCKER_PRE=True; LOCKER_POST=False; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_locker_test.py',encoding='utf-8').read())
#   -> deletes save slot 'Locker' (clean start) and turns editor CPU throttling off (EditorPerformanceSettings)
# Then StartPIE (L_Home open) and: py LOCKER_PRE=False; LOCKER_POST=False; PLAN_OVERRIDE=None; exec(open(r'...같은 경로...',encoding='utf-8').read())
#   main stage check (skin on BP_Bunny + run): PLAN_OVERRIDE with 'click' WBP_Home Btn_Continue, 'actor' (BP_GameManager, 'BeginMainStage'),
#   5 x 'osc' ('/jelly/hipcircle', 1) and shots (HANDOFF 16-8)
#   home -> 라커룸 -> cards -> 착용하기 -> turn -> lock look (bUnlockAll false for a moment) -> back -> 이어하기 (L_MainStage: BP_Bunny mesh)
#   'shot showui' pictures go to Saved/Screenshots/WindowsEditor. Result Saved/ClaudeSurvey/skins/pie_locker_test.json, log 'CLAUDE| PLT'
# After: StopPIE, py LOCKER_PRE=False; LOCKER_POST=True; exec(...) -> throttling back on (the save slot stays as the test left it;
#   LOCKER_PRE deletes it = clean start with the default bunny)
# 2026-11-24: PLAN step ('wprobe', (widget class, [property names])) logs widget variables (HANDOFF 18-3).
# 2026-11-24: run save_guard.py SAVE_GUARD='backup' before LOCKER_PRE and SAVE_GUARD='restore' after LOCKER_POST,
#   so the user's own Locker.sav comes back after the test. probe() also logs 'home_anim' (the anim the home bunny plays)
# 2026-11-24 (new locker, HANDOFF 18-4): default PLAN = home -> 라커룸 -> locked card -> K (manager UnlockNextSkin) -> try on ->
#   장착하기 -> K x5 -> scroll -> L (RelockSkins) -> 나가기. New steps ('mcall', 'UnlockNextSkin') = call a manager function,
#   ('scroll', (widget class, scroll box, offset px)) = SetScrollOffset. probe() reads the new card groups / label / button.
# 2026-12-08 (Shadow in the locker, HANDOFF 41): step ('aprobe', [actor labels]) logs those level actors in the Play world: hidden in
#   game, yaw, mesh, the anim they play (Home_Shadow / Home_Bunny swap when the Shadow card is clicked)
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
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
SHOTD = ROOT + 'Saved/Screenshots/WindowsEditor'
OUTP = ROOT + 'Saved/ClaudeSurvey/skins/pie_locker_test.json'
MGR = '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C'
def _L(*a):
    unreal.log('CLAUDE| PLT ' + ' '.join(str(x) for x in a))
try:
    LOCKER_PRE
except NameError:
    LOCKER_PRE = False
try:
    LOCKER_POST
except NameError:
    LOCKER_POST = False
def throttle(on):
    # EditorPerformanceSettings is not a Python class here -> set the CDO through ToolsetLibrary (raw property name)
    s = unreal.find_object(None, '/Script/UnrealEd.Default__EditorPerformanceSettings')
    ok = unreal.ToolsetLibrary.set_object_properties(s, json.dumps({'bThrottleCPUWhenNotForeground': bool(on)}))
    return ok, str(unreal.ToolsetLibrary.get_object_properties(s, ['bThrottleCPUWhenNotForeground']))[:120]
if LOCKER_PRE:
    _L('delete slot', unreal.GameplayStatics.delete_game_in_slot('Locker', 0), 'exists now', unreal.GameplayStatics.does_save_game_exist('Locker', 0))
    _L('throttle', throttle(False))
elif LOCKER_POST:
    _L('throttle', throttle(True), 'slot exists', unreal.GameplayStatics.does_save_game_exist('Locker', 0))
else:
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
    PLAN = [(3.0, 'shot', 'home'), (3.5, 'click', ('WBP_Home', 'Btn_Locker')), (5.0, 'shot', 'locker_default'), (5.1, 'probe', None),
            (5.3, 'click', ('WBP_Locker', 'Btn_Card1')), (6.1, 'shot', 'cook_locked'), (6.2, 'probe', None),
            (6.4, 'mcall', 'UnlockNextSkin'), (7.2, 'shot', 'cook_unlocked'), (7.3, 'probe', None),
            (7.5, 'click', ('WBP_Locker', 'Btn_Card1')), (8.5, 'shot', 'cook_try'),
            (8.7, 'click', ('WBP_Locker', 'Btn_Equip')), (9.7, 'shot', 'cook_equipped'), (9.8, 'probe', None),
            (10.0, 'mcall', 'UnlockNextSkin'), (10.2, 'mcall', 'UnlockNextSkin'), (10.4, 'mcall', 'UnlockNextSkin'),
            (10.6, 'mcall', 'UnlockNextSkin'), (10.8, 'mcall', 'UnlockNextSkin'),
            (11.0, 'scroll', ('WBP_Locker', 'SkinScroll', 330.7)), (11.9, 'shot', 'scrolled_all_open'), (12.0, 'probe', None),
            (12.2, 'click', ('WBP_Locker', 'Btn_Card5')), (13.2, 'shot', 'winter_try'),
            (13.4, 'mcall', 'RelockSkins'), (14.3, 'shot', 'relocked'), (14.4, 'probe', None),
            (14.6, 'click', ('WBP_Locker', 'Btn_Exit')), (16.2, 'shot', 'home_back'), (16.3, 'probe', None), (16.6, 'end', None)]
    if PLAN_OVERRIDE:
        PLAN = PLAN_OVERRIDE
    def find_widget(cls_name):
        best = None
        for i in range(16):
            o = unreal.find_object(None, '%s.%s_C_%d' % (T['gi'], cls_name, i))
            if o is not None and o.is_in_viewport():
                best = o
        return best
    def probe(w):
        out = {}
        mg = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, MGR))
        if mg:
            m = mg[0]
            out['mgr'] = {'CurrentSkin': m.get_editor_property('CurrentSkin'), 'bLockerOn': m.get_editor_property('bLockerOn'),
                          'TurnYaw': round(m.get_editor_property('TurnYaw'), 1), 'SkinUnlocked': list(m.get_editor_property('SkinUnlocked')),
                          'bUnlockAll': m.get_editor_property('bUnlockAll')}
            b = m.get_editor_property('Bunny')
            if b:
                smc = b.skeletal_mesh_component
                out['home_bunny'] = [smc.get_editor_property('skeletal_mesh_asset').get_name(), round(b.get_actor_rotation().yaw, 1)]
                try:
                    # the anim the home bunny plays now (2026-11-24: Idle_V3, also right after 착용하기)
                    out['home_anim'] = smc.get_anim_instance().get_animation_asset().get_name()
                except Exception as ex:
                    out['home_anim'] = 'n/a %s' % ex
            sv = m.get_editor_property('Save')
            if sv:
                em = sv.get_editor_property('EquippedMesh')
                out['save'] = [sv.get_editor_property('EquippedSkin'), em.get_name() if em else None, list(sv.get_editor_property('Unlocked'))]
            pc = unreal.GameplayStatics.get_player_controller(w, 0)
            vt = pc.get_view_target() if pc else None
            out['view'] = vt.get_actor_label() if vt else None
        wl = find_widget('WBP_Locker')
        if wl:
            V = lambda wd: str(wd.get_visibility()).split('.')[-1][:-4]
            out['locker'] = {'Selected': wl.get_editor_property('Selected'), 'Equipped': wl.get_editor_property('Equipped'),
                             'SeenVersion': wl.get_editor_property('SeenVersion'),
                             'Btn_Equip': V(wl.get_editor_property('Btn_Equip')), 'EquipOn': V(wl.get_editor_property('EquipOn')),
                             'EquipLocked': V(wl.get_editor_property('EquipLocked')),
                             'SkinLabel': str(wl.get_editor_property('SkinLabel').get_text()), 'LockedText': str(wl.get_editor_property('LockedText').get_text())}
            # per card: chosen (brown back + frame), worn (check), picture shown, grey + lock shown
            out['locker']['cards'] = [''.join(['S' if V(wl.get_editor_property('Card%dSelBg' % i)).startswith('SELF') else '-',
                                               'W' if V(wl.get_editor_property('Card%dCheck' % i)).startswith('SELF') else '-',
                                               'P' if V(wl.get_editor_property('Card%dHead' % i)).startswith('SELF') else '-',
                                               'L' if V(wl.get_editor_property('Card%dLock' % i)).startswith('SELF') else '-']) for i in range(6)]
            try:
                out['locker']['scroll'] = round(wl.get_editor_property('SkinScroll').get_scroll_offset(), 1)
            except Exception as ex:
                out['locker']['scroll'] = 'n/a %s' % str(ex)[:60]
        if mg:
            out['mgr']['SkinsVersion'] = mg[0].get_editor_property('SkinsVersion')
        bc = unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        bb = unreal.GameplayStatics.get_all_actors_of_class(w, bc) if bc else []
        if bb:
            out['bp_bunny'] = []
            for a in bb:
                for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
                    ma = c.get_editor_property('skeletal_mesh_asset')
                    out['bp_bunny'].append([a.get_name(), c.get_name(), ma.get_name() if ma else None, c.is_visible()])
        out['world'] = w.get_path_name()
        out['slot'] = unreal.GameplayStatics.does_save_game_exist('Locker', 0)
        return out
    def stop(msg):
        T['done'] = True
        unreal.unregister_slate_post_tick_callback(T['h'])
        new = sorted(shots() - T['before'])
        json.dump({'msg': msg, 'log': T['log'], 'new_shots': new}, open(OUTP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
        _L('stop', msg, 'new shots', len(new))
    def tick(dt):
        try:
            if T['done']:
                return
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            if w is None:
                stop('no game world'); return
            if T['gi'] is None:
                mg = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, MGR))
                if not mg:
                    return
                hw = mg[0].get_editor_property('HomeWidget')
                if hw is None:
                    return
                T['gi'] = hw.get_path_name().rsplit('.', 1)[0]
                _L('game instance', T['gi'])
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
                    wd.get_editor_property(arg[1]).on_clicked.broadcast()
                    T['log'].append([round(t, 2), 'click', arg[0], arg[1], wd.get_name()]); _L('click', wd.get_name(), arg[1])
                elif kind == 'mgr':
                    mg = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, MGR))
                    mg[0].set_editor_property(arg[0], arg[1])
                    T['log'].append([round(t, 2), 'mgr', arg[0], arg[1]])
                elif kind == 'wcall':
                    wd = find_widget(arg[0])
                    wd.call_method(arg[1])
                    T['log'].append([round(t, 2), 'wcall', arg[0], arg[1]])
                elif kind == 'mcall':
                    # (2026-11-24) call a BP_HomeManager function by name (UnlockNextSkin = key K, RelockSkins = key L)
                    mg = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, MGR))
                    mg[0].call_method(arg)
                    T['log'].append([round(t, 2), 'mcall', arg]); _L('mcall', arg)
                elif kind == 'scroll':
                    wd = find_widget(arg[0])
                    sb = wd.get_editor_property(arg[1])
                    sb.set_scroll_offset(float(arg[2]))
                    T['log'].append([round(t, 2), 'scroll', arg[1], arg[2]]); _L('scroll', arg[1], arg[2])
                elif kind == 'actor':
                    # (class path, function) -> call a function / custom event on the first actor of that class
                    aa = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, arg[0]))
                    if aa:
                        aa[0].call_method(arg[1])
                    T['log'].append([round(t, 2), 'actor', arg[1], len(aa)]); _L('actor', arg[1], len(aa))
                elif kind == 'osc':
                    # fake motion input like pie_mainstage_driver.py (UDP 127.0.0.1:7000)
                    import socket, struct
                    def _pad(bb):
                        return bb + b'\x00' * ((4 - len(bb) % 4) % 4)
                    sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    sk.sendto(_pad(arg[0].encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(arg[1])), ('127.0.0.1', 7000))
                    sk.close()
                    T['log'].append([round(t, 2), 'osc', arg[0]])
                elif kind == 'wprobe':
                    # (2026-11-24) ('wprobe', (widget class, [property names])): ints / bools as they are, Image -> [visibility, picture],
                    # TextBlock -> [visibility, text], other widgets -> visibility
                    wd = find_widget(arg[0]); res = {}
                    if wd is None:
                        res = 'missing'
                    else:
                        for pn in arg[1]:
                            try:
                                v = wd.get_editor_property(pn)
                                if isinstance(v, unreal.Image):
                                    ro = v.get_editor_property('brush').get_editor_property('resource_object')
                                    res[pn] = [str(v.get_visibility()).split('.')[-1][:-4], ro.get_name() if ro else None]
                                elif isinstance(v, unreal.TextBlock):
                                    res[pn] = [str(v.get_visibility()).split('.')[-1][:-4], str(v.get_text())]
                                elif isinstance(v, unreal.Widget):
                                    res[pn] = str(v.get_visibility()).split('.')[-1][:-4]
                                else:
                                    res[pn] = v if isinstance(v, (int, float, bool, str)) else str(v)
                            except Exception as ex:
                                res[pn] = 'ERR %s' % str(ex)[:80]
                    T['log'].append([round(t, 2), 'wprobe', arg[0], res]); _L('wprobe', arg[0], json.dumps(res, ensure_ascii=False, default=str)[:900])
                elif kind == 'aprobe':
                    res = {}
                    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
                        lb = a.get_actor_label()
                        if lb not in arg:
                            continue
                        r = {'hidden': a.get_editor_property('hidden'), 'yaw': round(a.get_actor_rotation().yaw, 1)}
                        sc = a.get_component_by_class(unreal.SkeletalMeshComponent)
                        if sc:
                            ma = sc.get_editor_property('skeletal_mesh_asset')
                            r['mesh'] = ma.get_name() if ma else None
                            try:
                                r['anim'] = sc.get_anim_instance().get_animation_asset().get_name()
                            except Exception:
                                try:
                                    an = sc.get_editor_property('animation_data').get_editor_property('anim_to_play')
                                    r['anim'] = an.get_name() if an else None
                                except Exception as ex:
                                    r['anim'] = 'n/a'
                            r['playing'] = sc.is_playing()
                        res[lb] = r
                    T['log'].append([round(t, 2), 'aprobe', res]); _L('aprobe', json.dumps(res, default=str))
                elif kind == 'probe':
                    p = probe(w)
                    T['log'].append([round(t, 2), 'probe', p]); _L('probe', json.dumps(p, default=str)[:900])
                elif kind == 'end':
                    stop('done'); return
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            stop('error')
    T['h'] = unreal.register_slate_post_tick_callback(tick)
    _L('registered')
