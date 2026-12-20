# pie_stage_clear_test.py - Play auto test of the new stage clear screen + the settings screen (2026-11-27, HANDOFF 20)
# L_MainStage open in the editor, editor window on screen (pictures: 'shot showui' only when it is not minimized).
#   1) py SCT='pre'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_stage_clear_test.py',encoding='utf-8').read())
#      -> save_guard backup (Saved/SaveGames) + CPU throttle off
#   2) StartPIE, then SCT='run' -> BeginMainStage -> 5 x hipcircle -> run -> camera reps by OSC (12 squatup, 10 stretch,
#      8 jumpsquat) -> DebugJumpToBoss -> intro -> Phase 1 -> drone on StunPos + DroneDefeated -> crash, victory, exit ->
#      ShowStageClear: records (reps, texts, kcal, BunnyLine, focus on 홈으로, mouse, GameOverShown, camera, bunny, drone, stars)
#      + 3 pictures. Play keeps running.
#   3) SCT='tweak'; TW={'ClearCamLoc': (x, y, z), ...} -> those arena values in Play + PlaceClearShot again -> 1 picture
#   4) SCT='home' -> ClearWidget.GoHome (= 홈으로 / Enter) -> L_Home -> picture -> ⚙ (Btn_Settings on_clicked) -> picture ->
#      sliders 0.3 / 0.45 + mouse release, switch off -> picture -> < (back) -> ⚙ again: the saved values come back -> picture ->
#      a WBP_Subtitle: ShowLineAs ("버니") stays empty while off, ("경비 드론") shows -> switch on -> ShowLineAs ("버니") shows
#   5) StopPIE, then SCT='post' -> save_guard restore (the test's Settings.sav goes) + CPU throttle on
#   🆕 (2026-12-09, HANDOFF 45 결과 화면) 6) SCT='cases' (L_MainStage Play, start screen is fine): arena.ShowStageClear, then for each
#      case of the plan (mock / none / good / formsq / obl / tie / nojump) the widget values + ApplyRecord -> texts, ring Percent /
#      FillColor (M_UI_Ring dynamic instance) and the 훈련소 추천 lines are checked; a picture of 'mock'. Result sct_cases.json
#   🆕 (2026-12-09) 7) SCT='report' (L_MainStage, stopped -> StartPIE first): the whole 동작 리포트 path with fake OSC. The webcam
#      Python is stopped and this test takes UDP 7001 itself (it records every '/jelly/model/reset' the game sends). Steps (plan
#      Task 6): 1 run start -> >= 2 resets in 2.5 s (no answer yet) / 2 a report before the answer is dropped / 3 resetok ->
#      ModelAcked, no reset for 1.5 s / 4 report squat 62.4 + crunch 88.0 + other model messages -> FormSquat / FormCrunch, rep
#      counts = what the card driver sent / 5 cards answered like pie_mainstage_driver.py, jump squat cards #3 and #6 left alone,
#      3 x squatfail between cards -> at the end JumpCards 8, JumpCardsOk 6, RepSquatFail 3, no game over / 6 Phase 1 ->
#      DroneDefeated -> clear screen 62% / 88% / 75%, 스쿼트 깊이 연습 / 얕게 앉은 스쿼트가 3회 있었어요, focus 훈련소 가기.
#      Stops at the first failed step unless KEEP=True. Result sct_report.json
#   🆕 (2026-12-09) 8) SCT='nav' (L_MainStage, StartPIE first): the 3 buttons' ways. ① clear screen GoTraining -> L_Home opens on the
#      훈련소 tab (WBP_Home.Tab 1, TrainContent shown) ② back to L_MainStage -> clear -> GoHome -> Tab 0 ③ back -> clear -> Retry ->
#      L_MainStage start screen; after the warm-up the run start sends /jelly/model/reset again (this test owns UDP 7001,
#      the webcam Python is stopped). Result sct_nav.json
# Result: Saved/ClaudeSurvey/p20/sct_<mode>.json, log 'CLAUDE| SCT'
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/p20'
os.makedirs(OUTD, exist_ok=True)
def _L(*a):
    unreal.log('CLAUDE| SCT ' + ' '.join(str(x) for x in a))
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
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def osc_msg(addr, *args):
    tags, body = ',', b''
    for a in args:
        if isinstance(a, bool) or isinstance(a, int):
            tags += 'i'; body += struct.pack('>i', int(a))
        elif isinstance(a, float):
            tags += 'f'; body += struct.pack('>f', a)
        else:
            tags += 's'; body += _pad(str(a).encode() + b'\x00')
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(tags.encode() + b'\x00') + body, ('127.0.0.1', 7000))
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def r3(r):
    return [round(r.roll, 1), round(r.pitch, 1), round(r.yaw, 1)]
def txt(wd, name):
    try:
        return str(wd.get_editor_property(name).get_text())
    except Exception as ex:
        return 'ERR ' + str(ex)[:40]
def gw():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
def one(w, path):
    a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
    return a[0] if a else None
def widgets_of(w, path):
    # live widgets of a class: <game instance>.<Class>_C_<i> in the viewport (like pie_home_test.py find_widget)
    gi = unreal.GameplayStatics.get_game_instance(w).get_path_name()
    cn = path.split('.')[-1]
    out = []
    for i in range(40):
        o = unreal.find_object(None, '%s.%s_%d' % (gi, cn, i))
        if o is not None and o.is_in_viewport():
            out.append(o)
    return out
PERF = '/Script/UnrealEd.Default__EditorPerformanceSettings'
try:
    SCT
except NameError:
    SCT = 'run'
R = {'mode': SCT, 'events': [], 'shots': []}
def save(msg):
    R['msg'] = msg
    with open(OUTD + '/sct_%s.json' % SCT, 'w', encoding='utf-8') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    _L(SCT, 'saved:', msg)
def shot(w, name):
    ok = _safe_shot(w)
    R['shots'].append([name, round(time.time(), 2), ok])
    _L('shot', name, ok)
def hid(a):
    for k in ('hidden', 'b_hidden'):
        try:
            return bool(a.get_editor_property(k))
        except Exception:
            pass
    return None
def arena_state(ar, gm, b, dr, w):
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
    scw = ar.get_editor_property('ClearWidget')
    st = {'cam': [v3(pcm.get_camera_location()), r3(pcm.get_camera_rotation()), round(pcm.get_fov_angle(), 1)],
          'view_target': pc.get_view_target().get_class().get_name() if pc and pc.get_view_target() else None,
          'bunny': [v3(b.get_actor_location()), r3(b.get_actor_rotation()), hid(b)],
          'drone': [v3(dr.get_actor_location()), r3(dr.get_actor_rotation()), v3(dr.get_actor_scale3d())],
          'stars': [[v3(ar.get_editor_property('Star%d' % k).get_world_location()), bool(ar.get_editor_property('Star%d' % k).is_visible())] for k in range(3)],
          'reps': [gm.get_editor_property('RepSquat'), gm.get_editor_property('RepStretch'), gm.get_editor_property('RepJump')],
          'gm_shown': bool(gm.get_editor_property('GameOverShown')), 'gm_clear_is_it': gm.get_editor_property('ClearWidget') == scw,
          'mouse': bool(pc.get_editor_property('show_mouse_cursor')) if pc else None}
    try:
        an = b.get_editor_property('SkeletalMesh').get_editor_property('animation_data').get_editor_property('anim_to_play')
        st['anim'] = an.get_name() if an else None
    except Exception:
        st['anim'] = None
    if scw is not None:
        st['widget'] = {'in_viewport': scw.is_in_viewport(), 'reps_vars': [scw.get_editor_property(v) for v in ('SquatReps', 'StretchReps', 'JumpReps')],
                        'texts': [txt(scw, n) for n in ('SquatText', 'StretchText', 'JumpText', 'KcalText', 'Ring0Pct', 'Ring1Pct', 'Ring2Pct', 'RecTitle', 'RecLine')],
                        'train_focus': bool(scw.get_editor_property('Btn_Train').has_keyboard_focus())}
    return st

# ---------------- pre / post ----------------
if SCT in ('pre', 'post'):
    SAVE_GUARD = 'backup' if SCT == 'pre' else 'restore'
    exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/save_guard.py', encoding='utf-8').read())
    unreal.ToolsetLibrary.set_object_properties(unreal.find_object(None, PERF), json.dumps({'bThrottleCPUWhenNotForeground': SCT == 'post'}))
    _L(SCT, 'save guard', SAVE_GUARD, 'throttle', SCT == 'post')

# ---------------- run: to the clear screen ----------------
elif SCT == 'run':
    S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'reps_t': None,
         'sent': 0, 'tp_t': None, 'setup': None, 'clear_t': None, 'plan': [], 'done': False, 'last_phase': None}
    REPS = [('squatup', 1)] * 12 + [('stretch', 1 if k % 2 == 0 else -1) for k in range(10)] + [('jumpsquat', 1)] * 8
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
            p = one(w, '/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
            b = one(w, '/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
            gm = one(w, '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
            ar = one(w, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
            if p is None or b is None or gm is None or ar is None:
                return
            sw = p.get_editor_property('SubtitleWidget')
            if sw is None:
                return
            try:
                sw.get_editor_property('CameraPanel').set_render_opacity(0.0)     # no webcam picture in the pictures
            except Exception:
                pass
            t = round(now - S['t0'], 2)
            if not S['begun'] and now - S['t0'] > 1.0:
                gm.call_method('BeginMainStage'); S['begun'] = True; return
            if S['run_t'] is None:
                if p.get_editor_property('IsWarmingUp'):
                    if S['warm_t'] is None:
                        S['warm_t'] = now; S['next_hip'] = now + 2.0
                    if S['hips'] < 5 and now >= S['next_hip']:
                        osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 1.2
                if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                    S['run_t'] = now; R['events'].append([t, 'run'])
                if now - S['t0'] > 45 and S['run_t'] is None:
                    _stop('run did not start')
                return
            if S['tp_t'] is None:
                if now - S['run_t'] > 1.0 and S['sent'] < len(REPS) and (S['reps_t'] is None or now - S['reps_t'] > 0.06):
                    m, v = REPS[S['sent']]; osc('/jelly/' + m, v); S['sent'] += 1; S['reps_t'] = now
                    if S['sent'] == len(REPS):
                        R['events'].append([t, 'reps sent', len(REPS)])
                if S['sent'] == len(REPS) and now - S['reps_t'] > 1.5:
                    R['events'].append([t, 'reps counted', gm.get_editor_property('RepSquat'), gm.get_editor_property('RepStretch'), gm.get_editor_property('RepJump')])
                    gm.call_method('DebugJumpToBoss'); S['tp_t'] = now
                return
            if now - S['tp_t'] > 110:
                _stop('timeout'); return
            dr = ar.get_editor_property('Drone')
            if dr is None:
                return
            ph = ar.get_editor_property('Phase')
            if ph == 1 and S['last_phase'] != 1 and S['setup'] is None:
                S['setup'] = now + 0.3
            S['last_phase'] = ph
            if S['setup'] is not None and S['setup'] > 0 and now >= S['setup']:
                S['setup'] = -1
                dr.set_actor_location_and_rotation(ar.get_editor_property('StunPos'), unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0), False, True)
                R['events'].append([t, 'defeat', 'reps', gm.get_editor_property('RepSquat'), gm.get_editor_property('RepStretch'), gm.get_editor_property('RepJump')])
                ar.call_method('DroneDefeated')
            scw = ar.get_editor_property('ClearWidget')
            if scw is not None and S['clear_t'] is None:
                S['clear_t'] = now
                R['clear_0'] = arena_state(ar, gm, b, dr, w); R['events'].append([t, 'clear shown'])
                S['plan'] = [(now + 0.4, 'shot', 'clear_fade'), (now + 1.6, 'shot', 'clear_1'), (now + 2.0, 'state', 'clear_1s'),
                             (now + 3.0, 'shot', 'clear_2'), (now + 3.4, 'end', '')]
            for item in list(S['plan']):
                if now < item[0]:
                    break
                S['plan'].remove(item)
                if item[1] == 'shot':
                    shot(w, item[2])
                elif item[1] == 'state':
                    R[item[2]] = arena_state(ar, gm, b, dr, w)
                elif item[1] == 'end':
                    _stop('done'); return
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            _stop('error')
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('run registered')

# ---------------- tweak: move things in Play, place again, 1 picture ----------------
elif SCT == 'tweak':
    w = gw()
    ar = one(w, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
    R['star_scale_before'] = [v3(ar.get_editor_property('Star%d' % k).get_world_scale()) for k in range(3)]
    for k, v in TW.items():
        if k == 'StarScale':
            continue
        if isinstance(v, (list, tuple)) and k.endswith('Rot'):
            v = unreal.Rotator(roll=float(v[0]), pitch=float(v[1]), yaw=float(v[2]))
        elif isinstance(v, (list, tuple)):
            v = unreal.Vector(float(v[0]), float(v[1]), float(v[2]))
        elif k == 'ClearAnim':
            v = unreal.load_asset('/Game/_SourceArt/bunny_v3/Anims/' + v)
        ar.set_editor_property(k, v)
    ar.call_method('PlaceClearShot')
    if 'StarScale' in TW:
        for k in range(3):
            ar.get_editor_property('Star%d' % k).set_world_scale3d(unreal.Vector(TW['StarScale'], TW['StarScale'], TW['StarScale']))
    S = {'t0': time.time(), 'h': None, 'n': 0}
    def _tick(dt):
        if time.time() - S['t0'] > float(globals().get('TW_WAIT', 0.8)) and S['n'] == 0:
            S['n'] = 1
            w2 = gw()
            shot(w2, 'tweak')
            b = one(w2, '/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C'); gm = one(w2, '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
            R['state'] = arena_state(ar, gm, b, ar.get_editor_property('Drone'), w2); R['tw'] = {k: str(v) for k, v in TW.items()}
            unreal.unregister_slate_post_tick_callback(S['h'])
            save('tweak done')
    S['h'] = unreal.register_slate_post_tick_callback(_tick)

# ---------------- home: 홈으로 -> L_Home -> settings ----------------
elif SCT == 'home':
    S = {'t0': time.time(), 'h': None, 'step': 0, 'next': time.time() + 0.2, 'done': False}
    def nxt(dt_):
        S['step'] += 1; S['next'] = time.time() + dt_
    def _stop(msg):
        S['done'] = True
        unreal.unregister_slate_post_tick_callback(S['h'])
        save(msg)
    def setw():
        ws = widgets_of(gw(), '/Game/_Jelly/Home/UI/WBP_Settings.WBP_Settings_C')
        return ws[0] if ws else None
    def set_state(sw_):
        return {'bgm': [round(sw_.get_editor_property('BgmSlider').get_value(), 3), round(sw_.get_editor_property('BgmSlider_Bar').get_editor_property('percent'), 3), txt(sw_, 'BgmText')],
                'sfx': [round(sw_.get_editor_property('SfxSlider').get_value(), 3), round(sw_.get_editor_property('SfxSlider_Bar').get_editor_property('percent'), 3), txt(sw_, 'SfxText')],
                'sub': [bool(sw_.get_editor_property('SubToggle').is_checked()), txt(sw_, 'SubOnText')],
                'save': [round(sw_.get_editor_property('Save').get_editor_property('BgmVolume'), 3), round(sw_.get_editor_property('Save').get_editor_property('SfxVolume'), 3),
                         bool(sw_.get_editor_property('Save').get_editor_property('BunnySubtitle'))] if sw_.get_editor_property('Save') else None}
    def _tick(dt):
        try:
            if S['done'] or time.time() < S['next']:
                return
            w = gw()
            if w is None:
                _stop('no game world'); return
            st = S['step']; t = round(time.time() - S['t0'], 2)
            if st == 0:
                # bunny subtitle setting: ShowLineAs on the game HUD with the setting on / off (written to the save like the switch does)
                p = one(w, '/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
                sub = p.get_editor_property('SubtitleWidget')
                def show(sp, line):
                    sub.call_method('ShowLineAs', args=(unreal.Text(sp), unreal.LinearColor(1, 0.6, 0.2, 1), unreal.Text(line), 3.0))
                    return txt(sub, 'SubtitleText')
                def put_sub(on):
                    sg = unreal.GameplayStatics.load_game_from_slot('Settings', 0) if unreal.GameplayStatics.does_save_game_exist('Settings', 0) else \
                        unreal.GameplayStatics.create_save_game_object(unreal.load_class(None, '/Game/_Jelly/Home/Blueprints/SG_Settings.SG_Settings_C'))
                    sg.set_editor_property('BunnySubtitle', on)
                    unreal.GameplayStatics.save_game_to_slot(sg, 'Settings', 0)
                R['subtitle'] = {'on: bunny': show('버니', 'TEST bunny on')}
                put_sub(False)
                R['subtitle']['off: bunny (should stay)'] = show('버니', 'TEST bunny off')
                R['subtitle']['off: drone'] = show('경비 드론', 'TEST drone')
                put_sub(True)
                R['subtitle']['on again: bunny'] = show('버니', 'TEST bunny on 2')
                nxt(0.3)
            elif st == 1:
                ar = one(w, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
                scw = ar.get_editor_property('ClearWidget') if ar else None
                if scw is None:
                    _stop('no clear widget'); return
                R['events'].append([t, 'GoHome from', w.get_name()]); scw.call_method('GoHome'); nxt(1.0)
            elif st == 2:
                if 'Home' not in w.get_name():
                    if time.time() - S['t0'] > 20:
                        _stop('L_Home did not open: ' + w.get_name())
                    return
                R['events'].append([t, 'world', w.get_name(), 'homes', len(widgets_of(w, '/Game/_Jelly/Home/UI/WBP_Home.WBP_Home_C'))]); nxt(2.5)
            elif st == 3:
                shot(w, 'home'); nxt(0.5)
            elif st == 4:
                hw = widgets_of(w, '/Game/_Jelly/Home/UI/WBP_Home.WBP_Home_C')[0]
                hw.get_editor_property('Btn_Settings').on_clicked.broadcast(); nxt(1.0)
            elif st == 5:
                sw_ = setw(); R['settings_open'] = set_state(sw_) if sw_ else None
                R['events'].append([t, 'settings', sw_ is not None, 'home still there', len(widgets_of(w, '/Game/_Jelly/Home/UI/WBP_Home.WBP_Home_C'))])
                shot(w, 'settings_open'); nxt(0.5)
            elif st == 6:
                sw_ = setw()
                sw_.get_editor_property('BgmSlider').on_value_changed.broadcast(0.3)
                sw_.get_editor_property('BgmSlider').on_mouse_capture_end.broadcast()
                sw_.get_editor_property('SfxSlider').on_value_changed.broadcast(0.45)
                sw_.get_editor_property('SfxSlider').on_mouse_capture_end.broadcast()
                sw_.get_editor_property('SubToggle').set_is_checked(False)
                sw_.get_editor_property('SubToggle').on_check_state_changed.broadcast(False)
                nxt(0.6)
            elif st == 7:
                sw_ = setw()
                sw_.get_editor_property('BgmSlider').set_value(0.3); sw_.get_editor_property('SfxSlider').set_value(0.45)   # the knobs where a drag would leave them
                R['settings_changed'] = set_state(sw_); shot(w, 'settings_changed'); nxt(0.5)
            elif st == 8:
                setw().get_editor_property('Btn_Back').on_clicked.broadcast(); nxt(0.6)
            elif st == 9:
                R['events'].append([t, 'after back: settings', setw() is not None]); shot(w, 'home_after_back'); nxt(0.5)
            elif st == 10:
                widgets_of(w, '/Game/_Jelly/Home/UI/WBP_Home.WBP_Home_C')[0].get_editor_property('Btn_Settings').on_clicked.broadcast(); nxt(1.0)
            elif st == 11:
                R['settings_reopen'] = set_state(setw()); shot(w, 'settings_reopen'); nxt(0.3)
            elif st == 12:
                sw_ = setw()
                R['settings_final'] = set_state(sw_)
                _stop('done')
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            _stop('error')
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('home registered')

# ---------------- cases: the 동작 리포트 screen's values (2026-12-09, HANDOFF 45) ----------------
elif SCT == 'cases':
    def _lin(c):
        def f(v):
            v = v / 255.0
            return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        return [round(f(c[0]), 3), round(f(c[1]), 3), round(f(c[2]), 3)]
    _meta = json.load(open(ROOT + 'Docs/UI_Source/StageClear/textures/_meta_report.json', encoding='utf-8'))['colors']
    GREEN, ORANGE, GREY = _lin(_meta['ring_green']), _lin(_meta['ring_orange']), _lin(_meta['ring_grey'])
    COLN = {'G': GREEN, 'O': ORANGE, '-': GREY}
    # name: (SquatReps, StretchReps, JumpReps, FormSquat, FormCrunch, JumpCards, JumpCardsOk, SquatFails),
    #       expected (counts, pct texts, ring colours G/O/-, ring Percent, RecTitle, RecLine, kcal)
    CASES = [
        ('mock', (12, 10, 8, 62.4, 88.0, 8, 6, 3), (('12회', '10회', '8회'), ('62%', '88%', '75%'), 'OGG', (0.624, 0.88, 0.75),
                  '스쿼트 깊이 연습', '얕게 앉은 스쿼트가 3회 있었어요', '18 kcal')),
        ('none', (12, 10, 8, -1.0, -1.0, 8, 5, 0), (('12회', '10회', '8회'), ('—', '—', '63%'), '--O', (0.0, 0.0, 0.625),
                  '점프 스쿼트 연습', '놓친 점프 스쿼트가 3번 있었어요', '18 kcal')),
        ('good', (6, 6, 8, 91.0, 74.0, 8, 8, 0), (('6회', '6회', '8회'), ('91%', '74%', '100%'), 'GGG', (0.91, 0.74, 1.0),
                  '고르게 잘했어요!', '훈련소에서 다른 운동도 해 봐요', '13 kcal')),
        ('formsq', (6, 6, 8, 40.0, 80.0, 8, 8, 0), (None, ('40%', '80%', '100%'), 'OGG', None, '스쿼트 자세 연습', '자세 점수가 가장 낮았어요', None)),
        ('obl', (6, 6, 8, 80.0, 55.0, 8, 7, 2), (None, ('80%', '55%', '88%'), 'GOG', None, '오블리크 자세 연습', '자세 점수가 가장 낮았어요', None)),
        ('tie', (6, 6, 8, 60.0, 60.0, 8, 8, 1), (None, ('60%', '60%', '100%'), 'OOG', None, '스쿼트 깊이 연습', '얕게 앉은 스쿼트가 1회 있었어요', None)),
        ('nojump', (0, 0, 0, -1.0, -1.0, 0, 0, 0), (('0회', '0회', '0회'), ('—', '—', '—'), '---', (0.0, 0.0, 0.0),
                  '고르게 잘했어요!', '훈련소에서 다른 운동도 해 봐요', '0 kcal'))]
    NAMES = ('SquatReps', 'StretchReps', 'JumpReps', 'FormSquat', 'FormCrunch', 'JumpCards', 'JumpCardsOk', 'SquatFails')
    def ring(scw, k):
        img = scw.get_editor_property('Ring%d' % k)
        mid_ = img.get_editor_property('brush').get_editor_property('resource_object')
        if not isinstance(mid_, unreal.MaterialInstanceDynamic):
            return None, None, (mid_.get_name() if mid_ else None)
        gv = getattr(mid_, 'get_vector_parameter_value', None) or getattr(mid_, 'k2_get_vector_parameter_value')
        gs = getattr(mid_, 'get_scalar_parameter_value', None) or getattr(mid_, 'k2_get_scalar_parameter_value')
        c = gv('FillColor')
        return round(gs('Percent'), 3), [round(c.r, 3), round(c.g, 3), round(c.b, 3)], 'MID'
    try:
        w = gw()
        ar = one(w, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        ar.call_method('ShowStageClear')
        scw = ar.get_editor_property('ClearWidget')
        R['widget'] = scw.get_name() if scw else None
        fails = 0; R['cases'] = {}
        for name, vals, exp in CASES:
            got = {}
            try:
                for n, v in zip(NAMES, vals):
                    scw.set_editor_property(n, v)
                scw.call_method('ApplyRecord')
                got['counts'] = [txt(scw, n) for n in ('SquatText', 'StretchText', 'JumpText')]
                got['pcts'] = [txt(scw, 'Ring%dPct' % k) for k in range(3)]
                got['rings'] = [ring(scw, k) for k in range(3)]
                got['rec'] = [txt(scw, 'RecTitle'), txt(scw, 'RecLine')]
                got['kcal'] = txt(scw, 'KcalText')
                bad = []
                if exp[0] and got['counts'] != list(exp[0]): bad.append('counts')
                if got['pcts'] != list(exp[1]): bad.append('pcts')
                for k in range(3):
                    pc, col, kind = got['rings'][k]
                    if kind != 'MID' or col is None or max(abs(a - b) for a, b in zip(col, COLN[exp[2][k]])) > 0.01:
                        bad.append('ring%d colour' % k)
                    if exp[3] and (pc is None or abs(pc - exp[3][k]) > 0.002):
                        bad.append('ring%d percent' % k)
                if got['rec'] != [exp[4], exp[5]]: bad.append('rec')
                if exp[6] and got['kcal'] != exp[6]: bad.append('kcal')
            except Exception as ex:
                bad = ['ERR ' + str(ex)[:120]]
            got['bad'] = bad
            fails += 1 if bad else 0
            R['cases'][name] = got
            _L('case', name, 'OK' if not bad else 'FAIL %s' % bad, json.dumps(got, ensure_ascii=False)[:400])
        if 'mock' in R['cases']:
            for n, v in zip(NAMES, CASES[0][1]):
                scw.set_editor_property(n, v)
            scw.call_method('ApplyRecord')
            shot(w, 'report_mock')
        save('cases %d fails %d' % (len(CASES), fails))
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        save('error')

# ---------------- report: the whole 동작 리포트 path with fake OSC (2026-12-09, HANDOFF 45, plan Task 6) ----------------
elif SCT == 'report':
    try:
        KEEP
    except NameError:
        KEEP = False
    RX = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    RX.setblocking(False)
    S = {'h': None, 't0': time.time(), 'rt_stop': False, 'bound': False, 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0,
         'run_t': None, 'step': 1, 'step_t': None, 'ack_t': None, 'queue': [], 'was_active': False, 'cur': None, 'js_seen': 0,
         'sent': {'squatup': 0, 'stretch': 0, 'jumpsquat': 0}, 'last_send': 0.0, 'clear_t': None, 'setup': None, 'done': False}
    R['rx'] = []; R['steps'] = {}; R['cards'] = []
    BPP = '/Game/_Jelly/Blueprints/'
    MODEL_MSGS = [('/jelly/model/report', 'squat', 3, 80.0, 90.0, 62.4), ('/jelly/model/report', 'crunch', 2, -1.0, 95.0, 88.0),
                  ('/jelly/model/report', 'jump_squat', 4, -1.0, -1.0, -1.0), ('/jelly/model/signal', 'squat', 'squat', 0.9, 1),
                  ('/jelly/model/similarity', 'squat', 0.8, 70.0), ('/jelly/model/recommend', 'squat', 'form', 40)]
    def _stop(msg):
        S['done'] = True
        unreal.unregister_slate_post_tick_callback(S['h'])
        try:
            RX.close()
        except Exception:
            pass
        save(msg)
    def sv(o, n):
        try:
            v = o.get_editor_property(n)
            return round(v, 3) if isinstance(v, float) else v
        except Exception:
            return 'n/a'
    def near(v, x):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v - x) < 0.01
    def resets(t0, t1):
        return len([1 for tr, a in R['rx'] if a == '/jelly/model/reset' and t0 <= tr <= t1])
    def check(step, ok, info):
        R['steps'][str(step)] = {'ok': bool(ok), 'info': info}
        _L('step', step, 'OK' if ok else 'FAIL', json.dumps(info, ensure_ascii=False)[:400])
        if not ok and not KEEP:
            _stop('FAIL at step %s' % step)
            return False
        return True
    def _tick(dt):
        try:
            if S['done']:
                return
            now = time.time(); tt = now - S['t0']; t = round(tt, 2)
            w = gw()
            if w is None:
                _stop('no game world'); return
            # the webcam Python goes first (it owns 7001 and would answer resetok itself), then this test takes 7001
            if not S['rt_stop']:
                gi = unreal.GameplayStatics.get_game_instance(w)
                if gi is None:
                    return
                rt = [o for o in (unreal.find_object(None, gi.get_path_name() + '.FittoryRuntimeSubsystem_%d' % i) for i in range(4)) if o]
                if rt:
                    rt[0].stop_runtime()
                S['rt_stop'] = True; R['events'].append([t, 'runtime stop', bool(rt)])
                return
            if not S['bound']:
                try:
                    RX.bind(('127.0.0.1', 7001)); S['bound'] = True; R['events'].append([t, 'bound 7001'])
                except OSError:
                    if tt > 20:
                        _stop('could not bind 7001')
                    return
            while True:
                try:
                    d, _a = RX.recvfrom(4096)
                except OSError:
                    break
                R['rx'].append([t, d[:d.index(b'\x00')].decode('ascii', 'replace') if b'\x00' in d else '?'])
            p = one(w, BPP + 'BP_Player.BP_Player_C'); gm = one(w, BPP + 'BP_GameManager.BP_GameManager_C')
            ar = one(w, BPP + 'BP_BossArena.BP_BossArena_C'); b = one(w, BPP + 'BP_Bunny.BP_Bunny_C')
            if p is None or gm is None or ar is None or b is None or p.get_editor_property('SubtitleWidget') is None:
                return
            try:
                p.get_editor_property('SubtitleWidget').get_editor_property('CameraPanel').set_render_opacity(0.0)
            except Exception:
                pass
            if not S['begun'] and tt > 1.5:
                gm.call_method('BeginMainStage'); S['begun'] = True; return
            if S['run_t'] is None:
                if p.get_editor_property('IsWarmingUp'):
                    if S['warm_t'] is None:
                        S['warm_t'] = now; S['next_hip'] = now + 2.0
                    if S['hips'] < 5 and now >= S['next_hip']:
                        osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 1.2
                if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                    S['run_t'] = tt; S['step_t'] = tt; R['events'].append([t, 'run'])
                if tt > 60 and S['run_t'] is None:
                    _stop('run did not start')
                return
            if tt > 330:
                _stop('timeout at step %s' % S['step']); return
            # ---- card driver (like pie_mainstage_driver.py), jump squat cards #3 and #6 are left alone ----
            active = bool(p.get_editor_property('ChallengeActive'))
            act = str(p.get_editor_property('ChallengeAction'))
            if active and not S['was_active']:
                ev = {'action': act, 't': round(tt - S['run_t'], 2)}
                R['cards'].append(ev); S['cur'] = ev
                if act == 'squat':
                    S['queue'] += [(now + 1.0, 'squatdown', 1), (now + 1.3, 'squatup', 1)]
                elif act.startswith('stretch'):
                    S['queue'] += [(now + 1.0, 'stretch', 1 if act == 'stretch_right' else -1)]
                elif act.startswith('jumpsquat'):
                    S['js_seen'] += 1
                    if S['js_seen'] in (3, 6):
                        ev['left_alone'] = True
                    else:
                        S['queue'] += [(now + 1.0, 'squatdown', 1), (now + 1.3, 'squatup', 1), (now + 1.45, 'jumpsquat', 1)]
            if (not active) and S['was_active'] and S['cur'] is not None:
                S['cur']['success'] = bool(p.get_editor_property('ChallengeSuccess')); S['cur']['gauge'] = p.get_editor_property('WindGauge')
            S['was_active'] = active
            for item in list(S['queue']):
                if now >= item[0]:
                    S['queue'].remove(item); osc('/jelly/' + item[1], item[2]); S['last_send'] = now
                    if item[1] in S['sent']:
                        S['sent'][item[1]] += 1
            st = S['step']
            if st == 1 and tt - S['run_t'] >= 2.5:
                n = resets(S['run_t'] - 1.0, tt)
                if not check(1, n >= 2, {'resets': n, 'rx_tail': R['rx'][-5:], 'ModelAcked': sv(gm, 'ModelAcked'), 'ResetTries': sv(gm, 'ResetTries')}):
                    return
                osc_msg('/jelly/model/report', 'squat', 1, -1.0, -1.0, 50.0)
                S['step'], S['step_t'] = 2, tt
            elif st == 2 and tt - S['step_t'] >= 0.4:
                fs = sv(gm, 'FormSquat')
                if not check(2, near(fs, -1.0), {'FormSquat': fs, 'ModelAcked': sv(gm, 'ModelAcked')}):
                    return
                osc_msg('/jelly/model/resetok', 1)
                S['step'], S['step_t'], S['ack_t'] = 3, tt, tt
            elif st == 3 and tt - S['step_t'] >= 1.8:
                n = resets(S['ack_t'] + 0.3, tt)
                if not check(3, sv(gm, 'ModelAcked') is True and n == 0,
                             {'ModelAcked': sv(gm, 'ModelAcked'), 'resets_after_ack': n, 'ResetTries': sv(gm, 'ResetTries'), 'resets_total': resets(0, tt)}):
                    return
                for m in MODEL_MSGS:
                    osc_msg(*m)
                S['step'], S['step_t'] = 4, tt
            elif st == 4 and tt - S['step_t'] >= 0.5 and not active and not S['queue'] and now - S['last_send'] > 0.4:
                reps = [sv(gm, 'RepSquat'), sv(gm, 'RepStretch'), sv(gm, 'RepJump')]
                sent = [S['sent']['squatup'], S['sent']['stretch'], S['sent']['jumpsquat']]
                fs, fc = sv(gm, 'FormSquat'), sv(gm, 'FormCrunch')
                if not check(4, near(fs, 62.4) and near(fc, 88.0) and reps == sent, {'FormSquat': fs, 'FormCrunch': fc, 'reps': reps, 'sent': sent}):
                    return
                for k in range(3):
                    osc('/jelly/squatfail', 1)
                R['events'].append([t, 'squatfail x3 (no card)'])
                S['step'], S['step_t'] = 5, tt
            elif st == 5:
                if sv(gm, 'GameOverShown') is True and ar.get_editor_property('ClearWidget') is None:
                    check(5, False, {'game_over': True, 'gauge': p.get_editor_property('WindGauge')}); _stop('game over'); return
                if ar.get_editor_property('Phase') == 1:
                    info = {'JumpCards': sv(p, 'JumpCards'), 'JumpCardsOk': sv(p, 'JumpCardsOk'), 'RepSquatFail': sv(gm, 'RepSquatFail'),
                            'js_seen': S['js_seen'], 'cards': len(R['cards']), 'gauge': p.get_editor_property('WindGauge'),
                            'reps': [sv(gm, 'RepSquat'), sv(gm, 'RepStretch'), sv(gm, 'RepJump')]}
                    if not check(5, info['JumpCards'] == 8 and info['JumpCardsOk'] == 6 and info['RepSquatFail'] == 3 and info['gauge'] > 0, info):
                        return
                    S['step'], S['step_t'], S['setup'] = 6, tt, now + 0.3
            elif st == 6:
                dr = ar.get_editor_property('Drone')
                if S['setup'] is not None and S['setup'] > 0 and now >= S['setup'] and dr is not None:
                    S['setup'] = -1
                    dr.set_actor_location_and_rotation(ar.get_editor_property('StunPos'), unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0), False, True)
                    ar.call_method('DroneDefeated'); R['events'].append([t, 'defeat'])
                scw = ar.get_editor_property('ClearWidget')
                if scw is not None and S['clear_t'] is None:
                    S['clear_t'] = now; R['events'].append([t, 'clear shown'])
                if S['clear_t'] is not None and now - S['clear_t'] >= 1.2:
                    got = {'pcts': [txt(scw, 'Ring%dPct' % k) for k in range(3)], 'counts': [txt(scw, n) for n in ('SquatText', 'StretchText', 'JumpText')],
                           'rec': [txt(scw, 'RecTitle'), txt(scw, 'RecLine')], 'kcal': txt(scw, 'KcalText'),
                           'vars': [sv(scw, n) for n in ('FormSquat', 'FormCrunch', 'SquatFails', 'JumpCards', 'JumpCardsOk')],
                           'train_focus': bool(scw.get_editor_property('Btn_Train').has_keyboard_focus()),
                           'home_focus': bool(scw.get_editor_property('Btn_Home').has_keyboard_focus())}
                    ok = got['pcts'] == ['62%', '88%', '75%'] and got['rec'] == ['스쿼트 깊이 연습', '얕게 앉은 스쿼트가 3회 있었어요'] and got['train_focus']
                    if check(6, ok, got):
                        shot(w, 'report_real')
                        S['step'] = 7; S['step_t'] = tt
                elif tt - S['step_t'] > 60:
                    check(6, False, {'clear_widget': scw is not None}); return
            elif st == 7 and tt - S['step_t'] >= 0.6:
                R['final'] = {'resets_total': resets(0, tt), 'cards': R['cards']}
                _stop('report steps %d fails %d' % (len(R['steps']), len([1 for v in R['steps'].values() if not v['ok']])))
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            _stop('error')
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('report registered')


# ---------------- nav: 훈련소 가기 / 홈으로 / 다시 플레이 (2026-12-09, HANDOFF 45, plan Task 7) ----------------
elif SCT == 'nav':
    RX = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    RX.setblocking(False)
    S = {'h': None, 't0': time.time(), 'rt_stop': False, 'bound': False, 'step': 0, 'step_t': time.time(), 'seen': None,
         'hips': 0, 'next_hip': 0.0, 'run_t': None, 'begun': False, 'done': False}
    R['rx'] = []; R['steps'] = {}
    BPP = '/Game/_Jelly/Blueprints/'
    HOME_W = '/Game/_Jelly/Home/UI/WBP_Home.WBP_Home_C'
    START_W = '/Game/_Jelly/UI/WBP_MainStageStart.WBP_MainStageStart_C'
    def _stop(msg):
        S['done'] = True
        unreal.unregister_slate_post_tick_callback(S['h'])
        try:
            RX.close()
        except Exception:
            pass
        save(msg)
    def sv(o, n):
        try:
            return o.get_editor_property(n)
        except Exception:
            return 'n/a'
    def check(name, ok, info):
        R['steps'][name] = {'ok': bool(ok), 'info': info}
        _L('nav', name, 'OK' if ok else 'FAIL', json.dumps(info, ensure_ascii=False, default=str)[:300])
        if not ok:
            _stop('FAIL at %s' % name)
            return False
        return True
    def go(step):
        S['step'], S['step_t'], S['seen'] = step, time.time(), None
    def home_state(w):
        hs = widgets_of(w, HOME_W)
        if not hs:
            return None
        hw = hs[0]
        tc = sv(hw, 'TrainContent')
        return {'Tab': sv(hw, 'Tab'), 'StartTab': sv(hw, 'StartTab'),
                'TrainContent': str(tc.get_visibility()).split('.')[-1].split(':')[0] if hasattr(tc, 'get_visibility') else str(tc)}
    def clear_and(w, ev):
        ar = one(w, BPP + 'BP_BossArena.BP_BossArena_C')
        ar.call_method('ShowStageClear')
        scw = ar.get_editor_property('ClearWidget')
        R['events'].append([round(time.time() - S['t0'], 2), 'clear ->', ev, scw is not None])
        scw.call_method(ev)
    def _tick(dt):
        try:
            if S['done']:
                return
            now = time.time(); tt = now - S['t0']; t = round(tt, 2); st = S['step']; since = now - S['step_t']
            w = gw()
            if w is None:
                _stop('no game world'); return
            if not S['rt_stop']:
                gi = unreal.GameplayStatics.get_game_instance(w)
                if gi is None:
                    return
                rt = [o for o in (unreal.find_object(None, gi.get_path_name() + '.FittoryRuntimeSubsystem_%d' % i) for i in range(4)) if o]
                if rt:
                    rt[0].stop_runtime()
                S['rt_stop'] = True; R['events'].append([t, 'runtime stop', bool(rt)])
                return
            if not S['bound']:
                try:
                    RX.bind(('127.0.0.1', 7001)); S['bound'] = True; R['events'].append([t, 'bound 7001'])
                except OSError:
                    if tt > 20:
                        _stop('could not bind 7001')
                    return
            while True:
                try:
                    d, _a = RX.recvfrom(4096)
                except OSError:
                    break
                R['rx'].append([t, d[:d.index(b'\x00')].decode('ascii', 'replace') if b'\x00' in d else '?'])
            if tt > 150:
                _stop('timeout at step %s' % st); return
            wn = w.get_name()
            if st == 0:
                if 'MainStage' in wn and one(w, BPP + 'BP_BossArena.BP_BossArena_C') is not None and since > 1.5:
                    clear_and(w, 'GoTraining'); go(1)
            elif st in (1, 3):
                if 'Home' in wn and home_state(w) is not None:
                    if S['seen'] is None:
                        S['seen'] = now
                    elif now - S['seen'] > 1.0:
                        hs = home_state(w)
                        want = 1 if st == 1 else 0
                        ok = hs['Tab'] == want and (st == 3 or hs['TrainContent'] not in ('COLLAPSED', 'HIDDEN'))
                        if not check('training' if st == 1 else 'home', ok, hs):
                            return
                        shot(w, 'nav_' + ('training' if st == 1 else 'home'))
                        unreal.GameplayStatics.open_level(w, 'L_MainStage'); go(st + 1)
                elif since > 20:
                    check('training' if st == 1 else 'home', False, {'world': wn}); return
            elif st in (2, 4):
                ar = one(w, BPP + 'BP_BossArena.BP_BossArena_C') if 'MainStage' in wn else None
                if ar is not None:
                    if S['seen'] is None:
                        S['seen'] = now
                    elif now - S['seen'] > 1.5:
                        clear_and(w, 'GoHome' if st == 2 else 'Retry'); go(st + 1 if st == 2 else 5)
                elif since > 25:
                    check('back to main %d' % st, False, {'world': wn}); return
            elif st == 5:
                ar = one(w, BPP + 'BP_BossArena.BP_BossArena_C') if 'MainStage' in wn else None
                gm = one(w, BPP + 'BP_GameManager.BP_GameManager_C') if ar is not None else None
                p = one(w, BPP + 'BP_Player.BP_Player_C') if ar is not None else None
                if ar is None or gm is None or p is None or ar.get_editor_property('ClearWidget') is not None:
                    if since > 25:
                        check('retry', False, {'world': wn}); return
                    return
                if not S['begun']:
                    if S['seen'] is None:
                        S['seen'] = now; return
                    if now - S['seen'] < 1.5:
                        return
                    starts = widgets_of(w, START_W)
                    if not check('retry start screen', len(starts) >= 1 and not gm.get_editor_property('RunStarted'), {'start_widgets': len(starts), 'world': wn}):
                        return
                    gm.call_method('BeginMainStage'); S['begun'] = True; S['n_rx'] = len(R['rx']); return
                if S['run_t'] is None:
                    if p.get_editor_property('IsWarmingUp') and S['hips'] < 5 and now >= S['next_hip']:
                        osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 1.2
                    if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                        S['run_t'] = now
                    elif since > 60:
                        check('retry run', False, {'hips': S['hips']}); return
                    return
                if now - S['run_t'] >= 2.0:
                    new = [x for x in R['rx'][S['n_rx']:] if x[1] == '/jelly/model/reset']
                    if check('retry reset', len(new) >= 1, {'resets_after_retry': len(new), 'rx_total': len(R['rx'])}):
                        _stop('nav steps %d fails 0' % len(R['steps']))
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            _stop('error')
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('nav registered')
