# pie_train_test.py - Play test of the training screen on L_Home (mockups n06 / n07, 2026-11-24, HANDOFF 18-6)
# Before Play (editor, not in Play):
#   py TRAIN_PRE=True; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_train_test.py',encoding='utf-8').read())
#   -> editor CPU throttling off (EditorPerformanceSettings), so the test runs at full speed with the editor in the background
# Then StartPIE (L_Home open) and:
#   py TRAIN_PRE=False; TRAIN_POST=False; PLAN_NAME='full'; PLAN_OVERRIDE=None; exec(open(r'...같은 경로...',encoding='utf-8').read())
#   PLAN_NAME: 'full' (whole routine by fake OSC + N key; 🆕 ends on the 훈련 완료 screen), 'pause' (pause / resume, gift popup blocks counting, camera fold),
#              'home' (홈 화면으로 then start again = from the first exercise), 'six' (6 exercises: 6 segments, 6 rows),
#              'port' (이어하기 -> L_MainStage: its OSC server gets /jelly/hipcircle = no port clash), 'preview' (backdrop + bunny only),
#              'shots' / 'shots6' (pictures for the mockup comparison: n06, n07, 알림, switch, lunge, oblique / 6 rows)
#   🆕 phase 6 (HANDOFF 18-7, 훈련 완료 · 기록 · 보상): 'rec' (whole routine by N key -> 훈련 완료 screen, 1 record, 1 day, 32 kcal,
#              then 홈 화면으로), 'twice' (two routines the same day: 2 records, still 1 day), 'quit' (홈 화면으로 in the middle: no record)
#              'recpop' (D x3 -> 훈련 기록 popup from the HUD: this month, today picked, dots, pick yesterday = its record, no future pick,
#              › stops at this month, ‹ last month, D while open redraws, X closes)
#              'reward' (D x3 -> 훈련 보상 from the HUD: cards 7일차 / 14일차 blurred + lock, days 1-3 stamped, day 7 orange gift,
#              clicks blocked; D x4 while open -> 7 days: cards 14 / 21, whole week stamped; D -> week 8-14; D x20 -> 28 days: the last
#              two cards got; X closes), 'setupbtn' (훈련소 설정: 선물 / 달력 buttons open 훈련 보상 (= the mockup n10: 2 days) and
#              훈련 기록 on top of the setup screen, clicks blocked, X closes, no training starts),
#              'fresh' (0 days: 보상 cards 3 / 7 locked, no stamp, day 3 next; 기록 no dot, empty day), 'band' (D x2 + routine today =
#              3rd day: 완료 shows "새 의상 획득! 요리사 스킨"), 'band_k' (요리사 opened before by K: no band), 'months' (기록: back to the
#              latest month with 6 week rows: pitch 59, cells / lines in place), 'done6' (6 exercises: 완료 rows 6, 51 kcal, record text)
#              - every phase 6 plan starts from nothing: ResetTraining + RelockSkins (= the L key) on the home screen
#   🆕 phase 7 (HANDOFF 18-8, 런지 카메라 인식): 'lunge' (fake /jelly/lunge -1 / +1 and /jelly/lungefail: not counted in the squat
#              exercise, lunge = kind 4, pill "왼발 n  ·  오른발 n", squatup / jumpsquat ignored, orange 알림 only in the lunge, 15 -> switch);
#              'full' now finishes the lunge with /jelly/lunge (was the N key)
#   🆕 (12/07, HANDOFF 40 boss moves): 'moves' (RoutineAdd 5, 6 = + 사이드 런지 / 크로스 크런치, the first 4 skipped: kinds 5 / 6,
#              banners BannerEx5 / 6, HUD row icons, pill "왼쪽 n · 오른쪽 n", other motions not counted, left stops at 10, 20 -> switch,
#              완료 rows "좌 10회 · 우 10회", 48 kcal, record text), 'oldsave' (no reset: the user's Training.sav as it is -> setup screen -> 훈련 기록 popup; the probes
#              are compared by hand with a run made before the change)
#   🆕 (12/15 오후 4, HANDOFF 70): 'skipkey' (default routine 스쿼트 · 점프 스쿼트 · 오블리크 · 크로스 크런치, SkipKey = fill + next exercise)
#   🆕 (12/14, HANDOFF 65): 'pause' resumed = bunny rate > 0 (a follow segment plays at 1.4); follow tests are in pie_follow_test.py
#   🆕 (12/08, HANDOFF 44): bunny anim expectations = the modeler's anims (full: Ex_Squat_V3 · Ex_JumpSquat_V3 · Ex_Lunge_V3,
#              moves: Ex_SideLunge_V3 · Ex_CrossCrunch_V3, full: switch line '해냈다! 스쿼트 끝! …')
#   or PLAN_OVERRIDE = [(seconds, kind, arg), ...]. Every plan first stops the webcam Python (FittoryRuntimeSubsystem.StopRuntime):
#   no real moves mix into the fake OSC and no webcam picture reaches the screenshots (the next Play starts it again).
#   steps: ('click', (widget class, button)) on_clicked / ('osc', (address, int)) one OSC message to 127.0.0.1:7000 /
#          ('oscn', (address, int, n, gap)) n messages gap s apart / ('oscm', (address, arg, ...)) one message with str / int / float
#          arguments (the model's /jelly/model/* messages, 12/09) / ('mcall', (function, args)) a BP_HomeManager function /
#          ('exec', 'python using w, mgr, bun, T') / ('probe', tag) / ('probe_port', tag) (L_MainStage: GameManager OSC server,
#          player warm-up gauge) / ('shot', name) 'shot showui' only when the editor window is on screen /
#          ('expect', (tag, python expression on p = last probe, P = probes by tag)) / ('end', None)
#   Result Saved/ClaudeSurvey/train/pie_train_test.json (log + expects), log 'CLAUDE| PTT', pictures Saved/Screenshots/WindowsEditor
#   ('shot showui' takes the whole editor window: the Play view is about (4, 136)-(1530, 996) of it)
# After: StopPIE, py TRAIN_PRE=False; TRAIN_POST=True; exec(...) -> throttling back on
import unreal, time, json, os, socket, struct, traceback
def _safe_shot(w, cmd='shot showui'):
    # UE 5.8 bug (HANDOFF 14-22): never shoot while the editor window is minimized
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
OUTD = ROOT + 'Saved/ClaudeSurvey/train/'
MGR = '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C'
GMC = '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'
PLC = '/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'
def _L(*a):
    unreal.log('CLAUDE| PTT ' + ' '.join(str(x) for x in a))
for _n, _v in (('TRAIN_PRE', False), ('TRAIN_POST', False), ('PLAN_NAME', 'full'), ('PLAN_OVERRIDE', None)):
    if _n not in globals():
        globals()[_n] = _v
def throttle(on):
    s = unreal.find_object(None, '/Script/UnrealEd.Default__EditorPerformanceSettings')
    ok = unreal.ToolsetLibrary.set_object_properties(s, json.dumps({'bThrottleCPUWhenNotForeground': bool(on)}))
    return ok, str(unreal.ToolsetLibrary.get_object_properties(s, ['bThrottleCPUWhenNotForeground']))[:120]
def osc_bytes(addr, val):
    pad = lambda b: b + b'\0' * (4 - len(b) % 4)
    return pad(addr.encode('ascii')) + pad(b',i') + struct.pack('>i', int(val))
def osc_mixed(addr, *args):
    # 12/09: str / int / float arguments like python-osc sends them (fittory_gate's /jelly/model/report [s i f f f])
    pad = lambda b: b + b'\0' * (4 - len(b) % 4)
    tags, body = ',', b''
    for a in args:
        if isinstance(a, bool) or isinstance(a, int):
            tags += 'i'; body += struct.pack('>i', int(a))
        elif isinstance(a, float):
            tags += 'f'; body += struct.pack('>f', a)
        else:
            tags += 's'; body += pad(str(a).encode('utf-8'))
    return pad(addr.encode('ascii')) + pad(tags.encode('ascii')) + body

H, S, U = 'WBP_Home', 'WBP_TrainingSetup', 'WBP_TrainingHUD'
STOP_RT = ("rt = [o for o in (unreal.find_object(None, T['gi'] + '.FittoryRuntimeSubsystem_%d' % i) for i in range(4)) if o]; "
           "rt and rt[0].stop_runtime(); unreal.log('CLAUDE| PTT runtime stop %s %s' % (bool(rt), rt[0].get_editor_property('state') if rt else ''))")
START = [(1.0, 'exec', STOP_RT), (3.0, 'click', (H, 'Btn_TabTraining')), (3.6, 'click', (H, 'Btn_TrainPlay')), (4.4, 'click', (S, 'Btn_StartTraining'))]
HIDE_HUD = "h = find_widget('WBP_TrainingHUD'); h and h.set_visibility(unreal.SlateVisibility.HIDDEN)"
SQ = '/Game/_SourceArt/bunny_v3/Anims/Air_Squat_V3'
import datetime as _dt
TODAY = (_dt.date.today() - _dt.date(2000, 1, 1)).days          # BP_HomeManager day number (DayNumOf) of today
NOWMIN = _dt.datetime.now().hour * 60 + _dt.datetime.now().minute
FRESH = [(2.4, 'mcall', ('ResetTraining', ())), (2.5, 'mcall', ('RelockSkins', ()))]
TEXT4 = '스쿼트 15회 · 점프 스쿼트 10회 · 런지 15회 · 오블리크 20회'
def SKIP4(t0):
    # the 4 exercises one after another by SkipExercise (the N key), 2.4 s apart (the switch line takes 2 s)
    return [(t0 + 2.4 * k, 'mcall', ('SkipExercise', ())) for k in range(4)]
def X(tag, expr):
    # an expectation checked right after the step before it (its time is filled in by _timed)
    return (None, 'expect', (tag, expr))
def _timed(pl):
    out, last = [], 0.0
    for st in pl:
        if st[0] is None:
            st = (last, st[1], st[2])
        last = st[0]; out.append(st)
    return out
def _preview():
    # backdrop + 3D bunny only (no HUD): the real start flow, then the HUD hidden. For each yaw in PREVIEW_YAWS the manager turns
    # the bunny there (TurnBunny), then the squat is frozen at each time in PREVIEW_POS (seconds) for a shot
    yaws = globals().get('PREVIEW_YAWS', [90.0, 60.0]); poss = globals().get('PREVIEW_POS', [0.0, 0.9])
    pl = START + [(6.8, 'exec', HIDE_HUD), (6.9, 'probe', 'preview')]
    t = 7.0
    for i, yv in enumerate(yaws):
        pl.append((t, 'exec', "mgr.call_method('TurnBunny', (%s - mgr.get_editor_property('TurnYaw'),))" % yv)); t += 1.2
        for j, ps in enumerate(poss):
            pl.append((t, 'exec', "c = bun.skeletal_mesh_component; c.play_animation(unreal.load_asset('%s'), True); "
                                  "c.set_position(%s, False); c.set_play_rate(0.0)" % (SQ, ps)))
            pl.append((t + 0.4, 'exec', "unreal.log('CLAUDE| PTT headz y%s p%s %%.1f' %% (bun.skeletal_mesh_component.get_socket_location('Head').z - bun.get_actor_location().z))" % (yv, ps)))
            pl.append((t + 0.45, 'shot', 'pv_y%d_p%d' % (i, j))); t += 0.8
    pl += [(t, 'exec', "c = bun.skeletal_mesh_component; c.set_play_rate(1.0); c.play_animation(mgr.get_editor_property('IdleAnim'), True)"),
           (t + 1.0, 'shot', 'pv_idle'), (t + 1.1, 'probe', 'idle'), (t + 1.3, 'end', None)]
    return pl
def _full():
    # the whole 4-exercise routine: 스쿼트 15 (squatup; squatfail = orange 알림, jumpsquat not counted) -> 2 s -> 점프 스쿼트 10
    # (jumpsquat only) -> 런지 (🆕 phase 7: /jelly/lunge -1 / +1 alternating x15, was N) -> 오블리크 (stretch +1 x12 -> right stops at 10, -1 x10)
    # -> 훈련 끝 -> 3 s -> 훈련 완료
    return START + [
        (6.0, 'probe', 'start'),
        X('start', "p['mgr']['TrainOn'] and p['mgr']['TrainIdx'] == 0 and p['mgr']['TrainCount'] == 0 and p['view'] == 'HomeCamTrain'"),
        X('start hud', "p['hud']['ProgressText'] == '1 / 4' and p['hud']['BannerCount'] == '0' and p['hud']['BannerTarget'] == '/ 15회' and p['hud']['banner'] == [0]"),
        X('start rows', "p['hud']['rows'][0].endswith('cur') and p['hud']['rows'][4] == '-' and p['hud']['segs'] == 'Oggg--'"),
        X('start anim', "p['bunny']['anim'] == 'Ex_Squat_V3' and abs(p['bunny']['yaw'] - 60.0) < 2"),
        X('start cam', "p['hud']['CamOpenV'][0] != 'COLLAPSED' and p['hud']['CamClosedV'][0] == 'COLLAPSED' and p['hud']['PausePopupV'][0] == 'COLLAPSED'"),
        (6.1, 'osc', ('/jelly/trackok', 1)),
        (6.15, 'osc', ('/jelly/squatfail', 1)),
        (6.3, 'probe', 'warn'),
        X('warn toast (squatfail: not counted)', "p['hud']['ToastWarnV'][0] != 'COLLAPSED' and p['hud']['ToastGoodV'][0] == 'COLLAPSED' and p['mgr']['TrainCount'] == 0"),
        (6.4, 'oscn', ('/jelly/squatup', 1, 14, 0.12)),
        (6.6, 'osc', ('/jelly/jumpsquat', 1)),
        (8.3, 'probe', 's14'),
        X('squat 14 (jumpsquat not counted)', "p['mgr']['TrainCount'] == 14 and p['hud']['BannerCount'] == '14' and not p['mgr']['TrainSwitching']"),
        X('session clock = real time (one TrainTick a frame)', "1.6 < p['mgr']['TrainTime'] - P['start']['mgr']['TrainTime'] < 3.0"),
        X('good toast', "p['hud']['ToastGoodV'][0] != 'COLLAPSED'"),
        (8.4, 'osc', ('/jelly/squatup', 1)),
        (8.6, 'probe', 'sw1'),
        X('squat done -> switching', "p['mgr']['TrainCount'] == 15 and p['mgr']['TrainSwitching'] and '다음은' in p['hud']['SubText']"),
        X('switch line names both (design: "해냈다! ○○ 끝! 다음은 △△야!")', "p['hud']['SubText'] == '해냈다! 스쿼트 끝! 다음은 점프 스쿼트야!'"),
        X('switch ends the camera wait', "not p['mgr']['CalibWait']"),
        (8.8, 'osc', ('/jelly/squatup', 1)),
        (10.9, 'probe', 'js0'),
        X('jump squat start', "p['mgr']['TrainIdx'] == 1 and p['mgr']['TrainCount'] == 0 and not p['mgr']['TrainSwitching'] and p['bunny']['anim'] == 'Ex_JumpSquat_V3'"),
        X('jump squat hud', "p['hud']['banner'] == [1] and p['hud']['ProgressText'] == '2 / 4' and p['hud']['rows'][0].endswith('done') and p['hud']['rows'][1].endswith('cur') and p['hud']['segs'] == 'OOgg--'"),
        (11.0, 'oscn', ('/jelly/squatup', 1, 3, 0.1)),
        (11.5, 'probe', 'js_sq'),
        X('squatup not counted for jump squat', "p['mgr']['TrainCount'] == 0"),
        (11.6, 'oscn', ('/jelly/jumpsquat', 1, 10, 0.12)),
        (12.9, 'probe', 'sw2'),
        X('jump squat done', "p['mgr']['TrainCount'] == 10 and p['mgr']['TrainSwitching']"),
        (15.0, 'probe', 'lunge'),
        X('lunge', "p['mgr']['TrainIdx'] == 2 and p['bunny']['anim'] == 'Ex_Lunge_V3' and p['hud']['banner'] == [2] and p['hud']['SidePillV'][0] != 'COLLAPSED'"),
        (15.1, 'oscn', ('/jelly/squatup', 1, 2, 0.1)),
        (15.3, 'oscn', ('/jelly/jumpsquat', 1, 2, 0.1)),
        (15.7, 'probe', 'lunge2'),
        X('nothing counts for lunge', "p['mgr']['TrainCount'] == 0"),
    ] + [(15.8 + 0.1 * k, 'osc', ('/jelly/lunge', -1 if k % 2 == 0 else 1)) for k in range(15)] + [
        (17.45, 'probe', 'lunge15'),
        X('lunge by camera (phase 7: was the N key)', "p['mgr']['TrainCount'] == 15 and p['mgr']['TrainSwitching'] and (p['mgr']['TrainLeft'], p['mgr']['TrainRight']) == (8, 7)"),
        (19.6, 'probe', 'obl'),
        X('oblique', "p['mgr']['TrainIdx'] == 3 and p['hud']['banner'] == [3] and p['hud']['SidePillV'][0] != 'COLLAPSED' and '왼쪽 0' in p['hud']['SideText']"),
        (19.7, 'oscn', ('/jelly/stretch', 1, 12, 0.1)),
        (21.2, 'probe', 'obl_r'),
        X('right stops at 10', "p['mgr']['TrainRight'] == 10 and p['mgr']['TrainLeft'] == 0 and p['mgr']['TrainCount'] == 10 and not p['mgr']['TrainSwitching']"),
        (21.3, 'oscn', ('/jelly/stretch', -1, 10, 0.1)),
        (22.6, 'probe', 'fin'),
        X('finished', "p['mgr']['TrainDone'] and p['mgr']['TrainLeft'] == 10 and '훈련 끝' in p['hud']['SubText'] and p['hud']['segs'] == 'OOOO--'"),
        (22.7, 'oscn', ('/jelly/stretch', -1, 2, 0.1)),
        (26.2, 'probe', 'after'),
        X('훈련 완료 screen (phase 6: was 훈련소 설정)', "p['done'] is not None and p['hud'] is None and not p['mgr']['TrainOn'] and p['view'] == 'HomeCamDone'"),
        (26.4, 'end', None)]
def _lunge():
    # 🆕 phase 7 (HANDOFF 18-8): the lunge counted by the camera (/jelly/lunge -1 left foot back / +1 right, /jelly/lungefail = too shallow)
    #   lunge in the squat exercise: not counted -> skip squat + jump squat -> lunge exercise: kind 4, pill "왼발 0  ·  오른발 0", cue line;
    #   squatup / jumpsquat not counted; lungefail = orange 알림; -1 x8 +1 x6 -> 14 (pill 8 / 6); +1 -> 15 -> "런지 끝! 다음은 오블리크야!";
    #   oblique starts with L / R 0; lungefail outside the lunge: no orange
    return START + [
        (6.0, 'probe', 'start'),
        (6.1, 'osc', ('/jelly/trackok', 1)),
        (6.2, 'oscn', ('/jelly/lunge', -1, 2, 0.1)),
        (6.6, 'probe', 'sq_lunge'),
        X('lunge not counted for squat', "p['mgr']['TrainIdx'] == 0 and p['mgr']['TrainCount'] == 0"),
        (6.7, 'mcall', ('SkipExercise', ())),
        (9.0, 'mcall', ('SkipExercise', ())),
        (11.4, 'probe', 'lunge0'),
        X('lunge start', "p['mgr']['TrainIdx'] == 2 and p['mgr']['CurKind'] == 4 and p['hud']['SideText'] == '왼발 0  ·  오른발 0' and p['hud']['SidePillV'][0] != 'COLLAPSED' and p['hud']['SubText'] == '발을 번갈아 뒤로 빼며 앉아 보자!'"),
        (11.5, 'oscn', ('/jelly/squatup', 1, 2, 0.1)),
        (11.8, 'oscn', ('/jelly/jumpsquat', 1, 2, 0.1)),
        (12.2, 'probe', 'others'),
        X('other motions not counted', "p['mgr']['TrainCount'] == 0"),
        (12.3, 'osc', ('/jelly/lungefail', 1)),
        (12.45, 'probe', 'shallow'),
        X('shallow = orange', "p['hud']['ToastWarnV'][0] != 'COLLAPSED' and p['hud']['ToastWarnText'] == '조금 더 깊이 내려가 봐요' and p['mgr']['TrainCount'] == 0"),
        (12.6, 'oscn', ('/jelly/lunge', -1, 8, 0.12)),
        (13.7, 'probe', 'left8'),
        X('left 8', "p['mgr']['TrainLeft'] == 8 and p['mgr']['TrainCount'] == 8 and p['hud']['SideText'] == '왼발 8  ·  오른발 0'"),
        (13.75, 'shot', 'hud_lunge'),
        (13.8, 'oscn', ('/jelly/lunge', 1, 6, 0.12)),
        (14.7, 'probe', 'right6'),
        X('right 6', "p['mgr']['TrainCount'] == 14 and p['hud']['SideText'] == '왼발 8  ·  오른발 6' and not p['mgr']['TrainSwitching']"),
        (14.8, 'osc', ('/jelly/lunge', 1)),
        (15.0, 'probe', 'done'),
        X('lunge done', "p['mgr']['TrainCount'] == 15 and p['mgr']['TrainSwitching'] and p['hud']['SubText'] == '런지 끝! 다음은 오블리크야!'"),
        (17.2, 'probe', 'obl'),
        X('oblique resets sides', "p['mgr']['TrainIdx'] == 3 and p['mgr']['TrainLeft'] == 0 and p['mgr']['TrainRight'] == 0 and '왼쪽 0' in p['hud']['SideText']"),
        (17.3, 'osc', ('/jelly/lungefail', 1)),
        (17.5, 'probe', 'obl_fail'),
        X('no orange outside lunge', "p['hud']['ToastWarnV'][0] == 'COLLAPSED'"),
        (17.6, 'end', None)]
def _pause():
    return START + [
        (6.0, 'oscn', ('/jelly/squatup', 1, 3, 0.12)),
        (6.8, 'probe', 'three'),
        X('three', "p['mgr']['TrainCount'] == 3"),
        (7.0, 'click', (U, 'Btn_Pause')),
        (7.3, 'probe', 'paused'),
        X('paused', "p['mgr']['TrainPaused'] and p['hud']['PausePopupV'][0] != 'COLLAPSED' and p['bunny']['rate'] == 0.0"),
        (7.5, 'oscn', ('/jelly/squatup', 1, 2, 0.12)),
        (8.4, 'probe', 'paused2'),
        X('not counted, time stopped', "p['mgr']['TrainCount'] == 3 and abs(p['mgr']['TrainTime'] - P['paused']['mgr']['TrainTime']) < 0.05"),
        (8.6, 'click', (U, 'Btn_Resume')),
        (8.9, 'probe', 'resumed'),
        # 12/14 (HANDOFF 65, bunny follows): the bunny may be in a follow segment that plays at FollowRate (1.4) -> moving again = rate > 0
        X('resumed', "not p['mgr']['TrainPaused'] and p['hud']['PausePopupV'][0] == 'COLLAPSED' and p['bunny']['rate'] > 0.0"),
        (9.0, 'osc', ('/jelly/squatup', 1)),
        (9.4, 'probe', 'four'),
        X('four', "p['mgr']['TrainCount'] == 4 and p['mgr']['TrainTime'] > P['paused2']['mgr']['TrainTime']"),
        (9.6, 'click', (U, 'Btn_Gift')),
        (10.0, 'osc', ('/jelly/squatup', 1)),
        (10.4, 'probe', 'gift'),
        X('gift popup blocks', "p['mgr']['TrainBlocked'] and p['mgr']['TrainCount'] == 4"),
        (10.6, 'click', ('WBP_RewardPopup', 'Btn_X')),            # phase 6: the new 훈련 보상 popup (n10) has only X
        (11.0, 'probe', 'closed'),
        X('unblocked', "not p['mgr']['TrainBlocked']"),
        (11.2, 'osc', ('/jelly/squatup', 1)),
        (11.6, 'probe', 'five'),
        X('five', "p['mgr']['TrainCount'] == 5"),
        (11.7, 'click', (U, 'Btn_CamClose')),
        (12.2, 'probe', 'camfold'),
        X('camera folded', "p['hud']['CamClosedV'][0] != 'COLLAPSED' and p['hud']['CamOpenV'][0] == 'COLLAPSED'"),
        (12.3, 'osc', ('/jelly/squatup', 1)),
        (12.7, 'probe', 'six_folded'),
        X('counts while folded', "p['mgr']['TrainCount'] == 6"),
        (12.8, 'click', (U, 'Btn_CamOpen')),
        (13.3, 'probe', 'camopen'),
        X('camera open again', "p['hud']['CamOpenV'][0] != 'COLLAPSED' and p['hud']['CamClosedV'][0] == 'COLLAPSED'"),
        (13.5, 'end', None)]
def _home():
    return START + [
        (6.0, 'oscn', ('/jelly/squatup', 1, 5, 0.12)),
        (7.0, 'probe', 'five'),
        X('five', "p['mgr']['TrainCount'] == 5"),
        (7.2, 'click', (U, 'Btn_Pause')),
        (7.6, 'click', (U, 'Btn_Home')),
        (8.8, 'probe', 'home'),
        X('home', "p['home'] is not None and p['hud'] is None and not p['mgr']['TrainOn'] and not p['mgr']['TrainPaused'] and p['view'] == 'HomeCam' and p['bunny']['rate'] == 1.0"),
        (9.0, 'click', (H, 'Btn_TrainPlay')),
        (9.8, 'click', (S, 'Btn_StartTraining')),
        (11.2, 'probe', 'again'),
        X('from the start', "p['mgr']['TrainOn'] and p['mgr']['TrainIdx'] == 0 and p['mgr']['TrainCount'] == 0 and p['hud']['BannerCount'] == '0' and p['hud']['ProgressText'] == '1 / 4'"),
        (11.4, 'end', None)]
def _six():
    return [(0.5, 'mcall', ('EnsureRoutine', ())), (0.6, 'mcall', ('RoutineAdd', (4,))), (0.7, 'mcall', ('RoutineAdd', (1,)))] + START + [
        (6.0, 'probe', 'six'),
        X('six', "p['mgr']['Routine'] == [0, 1, 2, 3, 4, 1] and p['hud']['ProgressText'] == '1 / 6' and p['hud']['segs'] == 'Oggggg'"),
        X('six rows', "all(r != '-' for r in p['hud']['rows']) and p['hud']['rows'][4].startswith('와이드 스쿼트') and p['hud']['rows'][5].startswith('점프 스쿼트')"),
        X('panel height', "abs(p['hud']['order_h'] - (347 + 5 * 78.67 + 68 + 21.5 - 274.5) * 1920 / 1672) < 3"),
        (6.2, 'end', None)]
def _port():
    return [(1.0, 'exec', STOP_RT), (3.0, 'click', (H, 'Btn_Continue')),
            (11.0, 'exec', "gm = unreal.GameplayStatics.get_actor_of_class(w, unreal.load_class(None, GMC)); gm.call_method('BeginMainStage')"),
            (15.0, 'osc', ('/jelly/hipcircle', 1)), (15.9, 'osc', ('/jelly/hipcircle', 1)),
            (17.0, 'probe_port', 'port'),
            X('main stage OSC works', "p['port']['active'] and p['port']['portno'] == 7000 and p['port']['gauge'] >= 1"),
            (17.2, 'end', None)]
def _shots():
    # pictures to compare with the mockups: n06 (squat 3 / 15 + green 알림), n07 (paused, camera folded), orange 알림,
    # switching (row 1 checked), lunge (N 키 pill), oblique (left / right pill). The webcam is stopped in tests, so the bunny's
    # camera line stays until the 8 s camera wait ends -> the first moves come after it (then the line is the squat cue, as in n06)
    return START + [
        (12.8, 'oscn', ('/jelly/squatup', 1, 3, 0.15)),
        (13.5, 'shot', 'hud_n06'),
        (14.2, 'click', (U, 'Btn_CamClose')), (14.4, 'click', (U, 'Btn_Pause')), (15.0, 'shot', 'hud_n07'),
        (15.4, 'click', (U, 'Btn_Resume')), (15.6, 'click', (U, 'Btn_CamOpen')),
        (15.9, 'osc', ('/jelly/squatfail', 1)), (16.15, 'shot', 'hud_warn'),
        (16.5, 'mcall', ('SkipExercise', ())), (16.9, 'shot', 'hud_switch'),
        (18.9, 'mcall', ('SkipExercise', ())), (21.2, 'shot', 'hud_lunge'),
        (21.4, 'mcall', ('SkipExercise', ())), (23.6, 'oscn', ('/jelly/stretch', 1, 4, 0.1)), (24.0, 'oscn', ('/jelly/stretch', -1, 2, 0.1)),
        (24.6, 'shot', 'hud_obl'), (24.8, 'probe', 'obl'), (25.0, 'end', None)]
def _shots6():
    # 6 exercises: 6 segments, 6 rows, the first row done (after the 2 s switch)
    return [(0.5, 'mcall', ('EnsureRoutine', ())), (0.6, 'mcall', ('RoutineAdd', (4,))), (0.7, 'mcall', ('RoutineAdd', (1,)))] + START + [
        (6.0, 'oscn', ('/jelly/squatup', 1, 15, 0.08)), (9.8, 'shot', 'hud_six'), (10.0, 'probe', 'six'), (10.2, 'end', None)]
def _rec():
    pl = FRESH + START + [
        (5.9, 'probe', 'start'),
        X('nothing saved yet (L = ResetTraining)', "p['rec'] is not None and p['rec']['Days'] == [] and p['rec']['SessDay'] == []"),
        X('start minute kept (PC clock)', "abs(p['mgr6']['StartMin'] - %d) <= 2" % NOWMIN)] + SKIP4(6.0) + [
        (13.6, 'probe', 'fin'),
        X('routine done, not saved before the 3 s', "p['mgr']['TrainDone'] and p['rec']['SessDay'] == []"),
        (17.4, 'probe', 'done'),
        X('one record today', "p['rec']['SessDay'] == [%d] and p['rec']['Days'] == [%d]" % (TODAY, TODAY)),
        X('record values', "p['rec']['SessKcal'] == [32] and p['rec']['SessText'] == ['%s'] and p['rec']['SessSec'] == [p['mgr6']['LastSec']] and 6 <= p['mgr6']['LastSec'] <= 12" % TEXT4),
        X('record times', "p['rec']['SessStart'] == [p['mgr6']['StartMin']] and 0 <= (p['rec']['SessEnd'][0] - p['rec']['SessStart'][0]) % 1440 <= 2"),
        X('1 day: no reward yet', "p['mgr6']['NewSkin'] == 0 and p['mgr6']['SkinUnlocked'][1:] == [False] * 5"),
        X('completion camera + cheering bunny', "p['view'] == 'HomeCamDone' and p['bunny']['anim'] == 'Boss_Victory_V3' and p['hud'] is None and not p['mgr']['TrainOn']"),
        X('completion screen up', "p['done'] is not None"),
        X('completion values', "p['done']['KcalText'] == '32' and p['done']['TimeText'] == '%02d분 %02d초' % (p['mgr6']['LastSec'] // 60, p['mgr6']['LastSec'] % 60)"),
        X('completion rows = the routine', "p['done']['rows'] == ['스쿼트|15회', '점프 스쿼트|10회', '런지|15회', '오블리크|좌 10회 · 우 10회', '-', '-']"),
        X('no new skin band at 1 day', "p['done']['NewSkinBandV'] == 'COLLAPSED'"),
        (17.45, 'shot', 'done_n08'),
        (17.6, 'click', ('WBP_TrainComplete', 'Btn_Home')),
        (19.2, 'probe', 'home'),
        X('home 훈련소 tab', "p['home'] is not None and p['home']['StartTab'] == 1 and p['done'] is None and p['view'] == 'HomeCam'"),
        X('record kept after 홈', "p['rec']['SessDay'] == [%d]" % TODAY),
        (19.4, 'end', None)]
    return pl
def _twice():
    pl = _rec()[:-1]
    pl += [(19.6, 'click', (H, 'Btn_TrainPlay')), (20.3, 'click', (S, 'Btn_StartTraining'))] + SKIP4(22.0) + [
        (33.4, 'probe', 'done2'),
        X('two records, still one day', "p['rec']['SessDay'] == [%d, %d] and p['rec']['Days'] == [%d] and p['view'] == 'HomeCamDone'" % (TODAY, TODAY, TODAY)),
        (33.6, 'end', None)]
    return pl
def _quit():
    return FRESH + START + SKIP4(6.0)[:2] + [
        (9.0, 'click', (U, 'Btn_Pause')), (9.4, 'click', (U, 'Btn_Home')),
        (11.0, 'probe', 'quit'),
        X('left in the middle: nothing saved', "p['rec']['SessDay'] == [] and p['rec']['Days'] == [] and p['view'] == 'HomeCam' and p['done'] is None"),
        (11.2, 'end', None)]
def _recpop():
    # D x3 = yesterday .. 3 days ago trained (test sessions 18:00 - 18:06, 32 kcal); open 훈련 기록 from the training HUD
    import calendar as _cal
    t = _dt.date.today(); col0 = (t.replace(day=1).weekday() + 1) % 7; dim = _cal.monthrange(t.year, t.month)[1]
    def cell(day):
        return col0 + day - 1
    past = [t - _dt.timedelta(days=k) for k in (1, 2, 3)]
    dots = sorted(cell(d.day) for d in past if d.month == t.month)
    y1 = past[0]
    pick = cell(y1.day) if y1.month == t.month else None
    pl = FRESH + [(2.7, 'mcall', ('AddTestDay', ())), (2.8, 'mcall', ('AddTestDay', ())), (2.9, 'mcall', ('AddTestDay', ()))] + START + [
        (6.0, 'probe', 'days3'),
        X('3 trained days, cook unlocked', "p['rec']['Days'] == [%d, %d, %d] and p['mgr6']['SkinUnlocked'][1] and p['mgr6']['NewSkin'] == 1" % (TODAY - 1, TODAY - 2, TODAY - 3)),
        X('test sessions', "p['rec']['SessStart'] == [1080] * 3 and p['rec']['SessEnd'] == [1086] * 3 and p['rec']['SessKcal'] == [32] * 3 and p['rec']['SessText'] == ['%s'] * 3" % TEXT4),
        (6.2, 'click', (U, 'Btn_Calendar')),
        (7.0, 'probe', 'open'),
        X('this month, today picked', "p['recpop'] is not None and p['recpop']['MonthText'] == '%d년 %d월' and p['recpop']['sel'] == [%d] and p['recpop']['DayTitle'] == '%d월 %d일 하루 합계'" % (t.year, t.month, cell(t.day), t.month, t.day)),
        X('today: nothing yet', "p['recpop']['CountText'] == '운동 내역 0건' and p['recpop']['EmptyV'] != 'COLLAPSED' and p['recpop']['sess'] == [] and p['recpop']['SumTime'] == '0분' and p['recpop']['SumKcal'] == '0 kcal'"),
        X('dots on the trained days', "p['recpop']['dots'] == %s" % dots),
        X('days of the month in place', "p['recpop']['cells'][%d] == '1' and p['recpop']['cells'][%d] == '%d' and p['recpop']['cells'].count('') == %d" % (col0, col0 + dim - 1, dim, 42 - dim)),
        X('future days dim, › dim', "p['recpop']['dim'] == list(range(%d, %d)) and p['recpop']['next_op'] < 0.5" % (cell(t.day) + 1, col0 + dim)),
        X('counting blocked while open', "p['mgr']['TrainBlocked']"),
        (7.1, 'shot', 'rec_open')]
    if pick is not None:
        pl += [(7.4, 'exec', "find_widget('WBP_RecordPopup').call_method('PickCell', (%d,))" % pick),
               (7.7, 'probe', 'pick'),
               X('yesterday picked', "p['recpop']['sel'] == [%d] and p['recpop']['DayTitle'] == '%d월 %d일 하루 합계' and p['recpop']['CountText'] == '운동 내역 1건'" % (pick, y1.month, y1.day)),
               X('yesterday record', "p['recpop']['sess'] == ['18:00 – 18:06|6분|%s|32 kcal'] and p['recpop']['SumTime'] == '6분' and p['recpop']['SumKcal'] == '32 kcal' and p['recpop']['EmptyV'] == 'COLLAPSED'" % TEXT4),
               (7.8, 'shot', 'rec_pick')]
    if t.day < 28:
        pl += [(8.0, 'exec', "find_widget('WBP_RecordPopup').call_method('PickCell', (%d,))" % cell(t.day + 1)),
               (8.2, 'probe', 'future'),
               X('a future day cannot be picked', "p['recpop']['sel'] == [%d]" % (pick if pick is not None else cell(t.day)))]
    pl += [(8.4, 'click', ('WBP_RecordPopup', 'Btn_Next')),
           (8.6, 'probe', 'next'),
           X('› stops at this month', "p['recpop']['MonthText'] == '%d년 %d월'" % (t.year, t.month)),
           (8.8, 'click', ('WBP_RecordPopup', 'Btn_Prev')),
           (9.0, 'probe', 'prev'),
           X('‹ = last month', "p['recpop']['MonthText'] == '%d년 %d월' and p['recpop']['next_op'] > 0.9" % ((t.year, t.month - 1) if t.month > 1 else (t.year - 1, 12))),
           (9.1, 'shot', 'rec_prev'),
           (9.3, 'mcall', ('AddTestDay', ())),
           (9.6, 'probe', 'live'),
           X('D while open: the popup redraws (4 days)', "len(p['rec']['Days']) == 4 and p['recpop']['vars']['CalM'] == %d" % (t.month - 1 if t.month > 1 else 12)),
           (9.8, 'click', ('WBP_RecordPopup', 'Btn_X')),
           (10.2, 'probe', 'closed'),
           X('closed: counting again', "p['recpop'] is None and not p['mgr']['TrainBlocked']"),
           (10.4, 'end', None)]
    return pl
def _reward():
    # D x3 -> 훈련 보상 from the training HUD: the next two rewards (7일차 세일러 / 14일차 탐험가, blurred + lock), days 1-3 stamped,
    # day 7 = the next gift (orange); D x4 while open -> 7 days: 14 / 21, the whole week stamped; D -> 8 days: week 8-14, day 14 next;
    # D x20 -> 28 days: every reward, the last two (21 / 28) clear + 획득 완료; X closes
    pl = FRESH + [(2.7 + 0.05 * k, 'mcall', ('AddTestDay', ())) for k in range(3)] + START + [
        (6.0, 'probe', 'd3'),
        X('3 days: cook unlocked, sailor not yet', "len(p['rec']['Days']) == 3 and p['mgr6']['SkinUnlocked'][1] and not p['mgr6']['SkinUnlocked'][4]"),
        (6.2, 'click', (U, 'Btn_Gift')),
        (6.8, 'probe', 'open3'),
        X('cards: the next two rewards', "p['rwdpop'] is not None and p['rwdpop']['titles'] == ['7일차 보상', '14일차 보상']"),
        X('cards: blurred costumes, locked', "p['rwdpop']['pics'] == ['T_UI_RwdBlur_Sailor', 'T_UI_RwdBlur_Explorer'] and p['rwdpop']['locks'] == [0, 1] and p['rwdpop']['gots'] == []"),
        X('week 1-7, days 1-3 stamped', "p['rwdpop']['labels'] == ['%d일' % d for d in range(1, 8)] and p['rwdpop']['Stamp'] == [0, 1, 2] and p['rwdpop']['Small'] == [3, 4, 5]"),
        X('day 7 = the next reward (orange gift)', "p['rwdpop']['Big'] == [6] and p['rwdpop']['GiftO'] == [6] and p['rwdpop']['GiftG'] == []"),
        X('lines 1-2, 2-3 orange', "p['rwdpop']['LineOn'] == [0, 1] and p['rwdpop']['LineOff'] == [2, 3, 4, 5]"),
        X('the popup blocks clicks under it', "p['rwdpop']['DimV'] == 'VISIBLE'"),
        X('counting blocked while open', "p['mgr']['TrainBlocked']"),
        (6.9, 'shot', 'rwd_d3')] + [(7.2 + 0.1 * k, 'mcall', ('AddTestDay', ())) for k in range(4)] + [
        (7.9, 'probe', 'd7'),
        X('7 days: sailor unlocked, cards 14 / 21', "len(p['rec']['Days']) == 7 and p['mgr6']['SkinUnlocked'][4] and p['rwdpop']['titles'] == ['14일차 보상', '21일차 보상']"),
        X('the whole week stamped', "p['rwdpop']['Stamp'] == list(range(7)) and p['rwdpop']['LineOn'] == list(range(6)) and p['rwdpop']['Big'] == [] and p['rwdpop']['Small'] == []"),
        (8.0, 'mcall', ('AddTestDay', ())),
        (8.3, 'probe', 'd8'),
        X('8 days: week 8-14', "p['rwdpop']['labels'] == ['%d일' % d for d in range(8, 15)] and p['rwdpop']['Stamp'] == [0] and p['rwdpop']['Small'] == [1, 2, 3, 4, 5]"),
        X('day 14 = the next reward', "p['rwdpop']['Big'] == [6] and p['rwdpop']['GiftO'] == [6] and p['rwdpop']['LineOn'] == []"),
        (8.4, 'shot', 'rwd_d8')] + [(8.6 + 0.08 * k, 'mcall', ('AddTestDay', ())) for k in range(20)] + [
        (10.6, 'probe', 'd28'),
        X('28 days: every costume', "len(p['rec']['Days']) == 28 and all(p['mgr6']['SkinUnlocked'][1:])"),
        X('the last two cards got', "p['rwdpop']['titles'] == ['21일차 보상', '28일차 보상'] and p['rwdpop']['pics'] == ['T_UI_RwdCard_Police', 'T_UI_RwdCard_Winter'] and p['rwdpop']['locks'] == [] and p['rwdpop']['gots'] == [0, 1]"),
        X('week 22-28 stamped, no next gift', "p['rwdpop']['labels'][0] == '22일' and p['rwdpop']['Stamp'] == list(range(7)) and p['rwdpop']['GiftO'] == [] and p['rwdpop']['vars']['NextRwd'] == 0"),
        (10.7, 'shot', 'rwd_d28'),
        (10.9, 'click', ('WBP_RewardPopup', 'Btn_X')),
        (11.3, 'probe', 'closed'),
        X('closed: counting again', "p['rwdpop'] is None and not p['mgr']['TrainBlocked']"),
        (11.5, 'end', None)]
    return pl
def _setupbtn():
    # 훈련소 설정: the gift / calendar buttons top right open 훈련 보상 (2 days = the mockup n10) / 훈련 기록 on top of the setup screen
    t = _dt.date.today()
    return FRESH + [(2.7, 'mcall', ('AddTestDay', ())), (2.8, 'mcall', ('AddTestDay', ()))] + START[:3] + [
        (4.6, 'probe', 'setup'),
        X('setup screen with the two buttons', "p['setup'] and p['setupbtn'] == ['Btn_Gift', 'Btn_Calendar'] and not p['mgr']['TrainOn']"),
        (4.8, 'click', (S, 'Btn_Gift')),
        (5.4, 'probe', 'gift'),
        X('훈련 보상 over the setup screen', "p['rwdpop'] is not None and p['setup'] and p['rwdpop']['titles'] == ['3일차 보상', '7일차 보상']"),
        X('the mockup state (n10)', "p['rwdpop']['Stamp'] == [0, 1] and p['rwdpop']['GiftO'] == [2] and p['rwdpop']['GiftG'] == [6] and p['rwdpop']['Small'] == [3, 4, 5] and p['rwdpop']['LineOn'] == [0]"),
        X('cards: cook / sailor blurred, locked', "p['rwdpop']['pics'] == ['T_UI_RwdBlur_Cook', 'T_UI_RwdBlur_Sailor'] and p['rwdpop']['locks'] == [0, 1]"),
        X('the reward popup blocks clicks under it', "p['rwdpop']['DimV'] == 'VISIBLE'"),
        (5.5, 'shot', 'rwd_n10'),
        (5.8, 'click', ('WBP_RewardPopup', 'Btn_X')),
        (6.2, 'probe', 'gift_closed'),
        X('closed, setup still there', "p['rwdpop'] is None and p['setup'] and not p['mgr']['TrainOn']"),
        (6.4, 'click', (S, 'Btn_Calendar')),
        (7.0, 'probe', 'cal'),
        X('훈련 기록 over the setup screen', "p['recpop'] is not None and p['setup'] and p['recpop']['MonthText'] == '%d년 %d월'" % (t.year, t.month)),
        X('the record popup blocks clicks under it', "p['recpop']['DimV'] == 'VISIBLE'"),
        (7.1, 'shot', 'rec_setup'),
        (7.3, 'click', ('WBP_RecordPopup', 'Btn_X')),
        (7.7, 'probe', 'cal_closed'),
        X('closed, setup still there, no training', "p['recpop'] is None and p['setup'] and not p['mgr']['TrainOn']"),
        (7.9, 'end', None)]
def SKIPN(t0, n):
    return [(t0 + 2.4 * k, 'mcall', ('SkipExercise', ())) for k in range(n)]
def _fresh():
    # nothing trained yet (the L key state): 훈련 보상 = 3일차 / 7일차 locked, no stamp, day 3 = next gift; 훈련 기록 = no dot, empty day
    return FRESH + START[:3] + [
        (4.8, 'click', (S, 'Btn_Gift')),
        (5.4, 'probe', 'rw0'),
        X('0 days: cards 3 / 7 locked', "p['rwdpop']['titles'] == ['3일차 보상', '7일차 보상'] and p['rwdpop']['locks'] == [0, 1] and p['rwdpop']['vars']['NDays'] == 0"),
        X('0 days: no stamp, day 3 next', "p['rwdpop']['Stamp'] == [] and p['rwdpop']['Small'] == [0, 1, 3, 4, 5] and p['rwdpop']['GiftO'] == [2] and p['rwdpop']['GiftG'] == [6] and p['rwdpop']['LineOn'] == []"),
        (5.6, 'click', ('WBP_RewardPopup', 'Btn_X')),
        (6.0, 'click', (S, 'Btn_Calendar')),
        (6.6, 'probe', 'rc0'),
        X('0 days: no dot, empty day', "p['recpop']['dots'] == [] and p['recpop']['CountText'] == '운동 내역 0건' and p['recpop']['EmptyV'] != 'COLLAPSED'"),
        (6.8, 'end', None)]
def _band():
    # D x2, then the routine today = the 3rd trained day -> 요리사 opens: the band on the 완료 screen
    return FRESH + [(2.7, 'mcall', ('AddTestDay', ())), (2.8, 'mcall', ('AddTestDay', ()))] + START + SKIP4(6.0) + [
        (17.4, 'probe', 'done'),
        X('3rd day: cook unlocked by the routine', "len(p['rec']['Days']) == 3 and p['mgr6']['SkinUnlocked'][1] and p['mgr6']['NewSkin'] == 1"),
        X('band "새 의상 획득! 요리사 스킨"', "p['done'] is not None and p['done']['NewSkinBandV'] != 'COLLAPSED' and p['done']['NewSkinText'] == '새 의상 획득! 요리사 스킨'"),
        (17.5, 'shot', 'done_band'),
        (17.7, 'end', None)]
def _band_k():
    # the same, but 요리사 was opened before by the K key: nothing new, no band
    return FRESH + [(2.6, 'mcall', ('UnlockNextSkin', ())), (2.7, 'mcall', ('AddTestDay', ())), (2.8, 'mcall', ('AddTestDay', ()))] + START + SKIP4(6.0) + [
        (17.4, 'probe', 'done'),
        X('3rd day, cook opened before', "len(p['rec']['Days']) == 3 and p['mgr6']['SkinUnlocked'][1] and p['mgr6']['NewSkin'] == 0"),
        X('no band', "p['done'] is not None and p['done']['NewSkinBandV'] == 'COLLAPSED'"),
        (17.6, 'end', None)]
def _months():
    # 훈련 기록: ‹ back to the latest month (this one or earlier) that needs 6 week rows -> pitch 59, days 1 .. last in place, 5 lines
    import calendar as _cal
    y, m = _dt.date.today().year, _dt.date.today().month; k = 0
    while True:
        c0 = (_dt.date(y, m, 1).weekday() + 1) % 7; dm = _cal.monthrange(y, m)[1]
        if (c0 + dm + 6) // 7 == 6:
            break
        m -= 1; k += 1
        if m == 0:
            y, m = y - 1, 12
    pl = FRESH + START[:3] + [(4.8, 'click', (S, 'Btn_Calendar'))]
    pl += [(5.2 + 0.1 * i, 'exec', "find_widget('WBP_RecordPopup').call_method('MonthShift', (-1,))") for i in range(k)]
    pl += [(5.4 + 0.1 * k, 'probe', 'six'),
           X('%d년 %d월: 6 rows, pitch 59' % (y, m), "p['recpop']['MonthText'] == '%d년 %d월' and p['recpop']['vars']['Rows'] == 6 and abs(p['recpop']['vars']['Pitch'] - 59 * 1920 / 1672) < 0.01" % (y, m)),
           X('days 1 .. %d in place' % dm, "p['recpop']['cells'][%d] == '1' and p['recpop']['cells'][%d] == '%d' and p['recpop']['cells'].count('') == %d" % (c0, c0 + dm - 1, dm, 42 - dm)),
           X('5 week lines', "p['recpop']['lines'] == [1, 2, 3, 4, 5]"),
           X('a past month: no day dim', "p['recpop']['dim'] == []"),
           (5.5 + 0.1 * k, 'shot', 'rec_six'),
           (5.7 + 0.1 * k, 'end', None)]
    return pl
def _done6():
    # 6 exercises (+ 와이드 스쿼트, + 점프 스쿼트): 완료 = 6 rows (scroll), 51 kcal (9 + 10 + 7.5 + 6 + 9 + 10, floor), the record text
    return [(0.5, 'mcall', ('EnsureRoutine', ())), (0.6, 'mcall', ('RoutineAdd', (4,))), (0.7, 'mcall', ('RoutineAdd', (1,)))] + FRESH + START + SKIPN(6.0, 6) + [
        (22.4, 'probe', 'done6'),
        X('6 rows', "p['done'] is not None and p['done']['rows'] == ['스쿼트|15회', '점프 스쿼트|10회', '런지|15회', '오블리크|좌 10회 · 우 10회', '와이드 스쿼트|15회', '점프 스쿼트|10회']"),
        X('51 kcal + record text', "p['done']['KcalText'] == '51' and p['rec']['SessKcal'] == [51] and p['rec']['SessText'] == ['%s · 와이드 스쿼트 15회 · 점프 스쿼트 10회']" % TEXT4),
        (22.5, 'shot', 'done_six'),
        (22.7, 'end', None)]
def _moves():
    # 12/07 (HANDOFF 40): routine 스쿼트 ~ 오블리크 + 사이드 런지 (exercise 5, kind 5) + 크로스 크런치 (6, kind 6) added the way the
    # setup screen does (RoutineAdd); the first 4 are skipped (N key), then each new one "10회 × 2" = left 10 + right 10 by fake OSC
    cue5, cue6 = '옆으로 크게 내딛고 그쪽 무릎을 굽혀 앉아 보자!', '무릎을 들면서 반대쪽 팔꿈치로 콩! 번갈아 해 보자!'
    t = 9.8                                              # the side lunge starts after 4 skips (6.0 .. 13.2) + the 2 s switch line
    return [(0.5, 'mcall', ('EnsureRoutine', ())), (0.6, 'mcall', ('RoutineAdd', (5,))), (0.7, 'mcall', ('RoutineAdd', (6,)))] + FRESH + START + SKIPN(6.0, 4) + [
        (t + 6.0, 'probe', 'sl0'),
        X('side lunge start', "p['mgr']['Routine'] == [0, 1, 2, 3, 5, 6] and p['mgr']['TrainIdx'] == 4 and p['mgr']['CurKind'] == 5 and p['hud']['banner'] == [5] and p['hud']['BannerTarget'] == '/ 20회' and p['hud']['SidePillV'][0] != 'COLLAPSED' and '왼쪽 0' in p['hud']['SideText'] and '오른쪽 0' in p['hud']['SideText']"),
        X('side lunge cue + bunny', "p['hud']['SubText'] == '%s' and p['bunny']['anim'] == 'Ex_SideLunge_V3'" % cue5),
        X('row names do not run into the counts', "all(v is None or (not isinstance(v, str) and v <= 0) for v in p['hud']['rowfit']) and p['hud']['rowfit'][4] is not None"),
        X('HUD rows + icons', "p['hud']['rows'][4].startswith('사이드 런지|10회 × 2|cur') and p['hud']['rows'][5].startswith('크로스 크런치|10회 × 2') and p['hud']['rowicons'][4:6] == ['T_UI_ExSq_SideLunge', 'T_UI_ExSq_CrossCrunch'] and p['hud']['segs'] == 'OOOOOg'"),
        (t + 6.1, 'osc', ('/jelly/trackok', 1)),
        (t + 6.2, 'oscn', ('/jelly/stretch', 1, 2, 0.1)),
        (t + 6.45, 'oscn', ('/jelly/lunge', -1, 2, 0.1)),
        (t + 6.7, 'oscn', ('/jelly/squatup', 1, 2, 0.1)),
        (t + 6.95, 'oscn', ('/jelly/crosscrunch', -1, 2, 0.1)),
        (t + 7.3, 'probe', 'sl_others'),
        X('other motions not counted', "p['mgr']['TrainCount'] == 0"),
        (t + 7.4, 'oscn', ('/jelly/sidelunge', -1, 11, 0.12)),
        (t + 7.9, 'oscm', ('/jelly/model/report', 'squat', 3, 80.0, 90.0, 62.0)),        # 12/09: the model's messages arrive mid-move
        (t + 7.95, 'oscm', ('/jelly/model/signal', 'squat', 'squat', 0.9, 1)),
        (t + 8.9, 'probe', 'sl_left'),
        X('left stops at 10', "p['mgr']['TrainLeft'] == 10 and p['mgr']['TrainRight'] == 0 and p['mgr']['TrainCount'] == 10 and '왼쪽 10' in p['hud']['SideText'] and not p['mgr']['TrainSwitching']"),
        X('model messages count nothing (12/09)', "p['mgr']['TrainCount'] == p['mgr']['TrainLeft'] + p['mgr']['TrainRight'] == 10 and p['mgr']['CurKind'] == 5"),
        (t + 8.95, 'shot', 'hud_sidelunge'),
        (t + 9.1, 'oscn', ('/jelly/sidelunge', 1, 10, 0.12)),
        (t + 10.6, 'probe', 'sl_done'),
        X('side lunge done', "p['mgr']['TrainCount'] == 20 and p['mgr']['TrainSwitching'] and p['hud']['SubText'] == '해냈다! 사이드 런지 끝! 다음은 크로스 크런치야!'"),
        (t + 13.1, 'probe', 'cx0'),
        X('cross crunch start', "p['mgr']['TrainIdx'] == 5 and p['mgr']['CurKind'] == 6 and p['hud']['banner'] == [6] and p['mgr']['TrainLeft'] == 0 and p['mgr']['TrainRight'] == 0 and '왼쪽 0' in p['hud']['SideText'] and p['hud']['SubText'] == '%s' and p['bunny']['anim'] == 'Ex_CrossCrunch_V3'" % cue6),
        (t + 13.2, 'oscn', ('/jelly/sidelunge', 1, 2, 0.1)),
        (t + 13.45, 'oscn', ('/jelly/stretch', -1, 2, 0.1)),
        (t + 13.8, 'probe', 'cx_others'),
        X('side lunge / oblique not counted here', "p['mgr']['TrainCount'] == 0"),
        (t + 13.9, 'oscn', ('/jelly/crosscrunch', -1, 10, 0.12)),
        (t + 15.2, 'shot', 'hud_cross'),
        (t + 15.3, 'oscn', ('/jelly/crosscrunch', 1, 10, 0.12)),
        (t + 16.7, 'probe', 'cx_done'),
        X('finished', "p['mgr']['TrainDone'] and p['mgr']['TrainLeft'] == 10 and p['mgr']['TrainRight'] == 10 and '훈련 끝' in p['hud']['SubText'] and p['hud']['segs'] == 'OOOOOO'"),
        (t + 20.6, 'probe', 'done'),
        X('완료 rows', "p['done'] is not None and p['done']['rows'] == ['스쿼트|15회', '점프 스쿼트|10회', '런지|15회', '오블리크|좌 10회 · 우 10회', '사이드 런지|좌 10회 · 우 10회', '크로스 크런치|좌 10회 · 우 10회']"),
        X('48 kcal + record text', "p['done']['KcalText'] == '48' and p['rec']['SessKcal'] == [48] and p['rec']['SessText'] == ['%s · 사이드 런지 20회 · 크로스 크런치 20회']" % TEXT4),
        (t + 20.7, 'shot', 'done_moves'),
        (t + 20.9, 'end', None)]
def _oldsave():
    # 12/07: the user's own Training.sav (no ResetTraining): it loads, the setup screen and its 훈련 기록 popup draw it
    return START[:3] + [
        (4.6, 'probe', 'old_rec'),
        X('save loaded', "p['rec'] is not None and len(p['rec']['SessDay']) == len(p['rec']['SessText']) == len(p['rec']['SessKcal'])"),
        (4.8, 'click', (S, 'Btn_Calendar')),
        (5.4, 'probe', 'old_cal'),
        X('record popup draws', "p['recpop'] is not None and p['recpop']['MonthText'] is not None"),
        (5.5, 'click', ('WBP_RecordPopup', 'Btn_X')),
        (5.9, 'end', None)]
# 🆕 (12/15 오후 4, HANDOFF 70) 'skipkey': the default routine is 스쿼트 · 점프 스쿼트 · 오블리크 · 크로스 크런치, and SkipKey (Ctrl+Space /
#   the remote's skip) fills the exercise and goes to the next one (it used to end the whole training); a second skip during the
#   2 s switch does nothing; the last skip -> 훈련 완료 3 s later with every exercise full
NAMES_GAME = ['스쿼트', '점프 스쿼트', '오블리크', '크로스 크런치']
def _skipkey():
    K = lambda t: (t, 'mcall', ('SkipKey', ()))
    pl = FRESH + START + [
        (5.9, 'probe', 'start'),
        X('default routine = game moves', "p['mgr']['Routine'] == [0, 1, 3, 6]"),
        X('HUD order rows', "[r.split('|')[0] for r in p['hud']['rows']] == %r + ['-', '-'] and p['hud']['rowicons'][2] == 'T_UI_ExSq_Oblique'" % NAMES_GAME),
        (6.0, 'shot', 'skipkey_start'),
        K(6.2), (6.5, 'probe', 'k1'),
        X('skip 1: 스쿼트 filled, switching, training goes on', "p['mgr']['TrainIdx'] == 0 and p['mgr']['TrainCount'] == 15 and p['mgr']['TrainSwitching'] and p['mgr']['TrainOn'] and p['done'] is None and not p['mgr']['TrainDone']"),
        K(6.8), (7.0, 'probe', 'k1b'),
        X('skip during the switch does nothing', "p['mgr']['TrainIdx'] == 0 and p['mgr']['TrainSwitching'] and p['mgr']['TrainCount'] == 15"),
        (8.9, 'probe', 'k1c'),
        X('now 점프 스쿼트 from 0', "p['mgr']['TrainIdx'] == 1 and p['mgr']['CurKind'] == 1 and p['mgr']['TrainCount'] == 0 and not p['mgr']['TrainSwitching']"),
        (9.0, 'shot', 'skipkey_jump'),
        K(9.2), (11.6, 'probe', 'k2'),
        X('now 오블리크', "p['mgr']['TrainIdx'] == 2 and p['mgr']['CurKind'] == 3 and p['mgr']['TrainCount'] == 0"),
        (11.7, 'shot', 'skipkey_oblique'),
        K(11.9), (12.2, 'probe', 'k3'),
        X('오블리크 filled both sides', "p['mgr']['TrainLeft'] == 10 and p['mgr']['TrainRight'] == 10 and p['mgr']['TrainCount'] == 20 and p['mgr']['TrainSwitching']"),
        (14.3, 'probe', 'k3b'),
        X('now 크로스 크런치', "p['mgr']['TrainIdx'] == 3 and p['mgr']['CurKind'] == 6 and p['mgr']['TrainCount'] == 0"),
        (14.4, 'shot', 'skipkey_cross'),
        K(14.6), (14.9, 'probe', 'k4'),
        X('last skip: routine done, 크로스 크런치 filled', "p['mgr']['TrainDone'] and p['mgr']['TrainLeft'] == 10 and p['mgr']['TrainRight'] == 10 and p['done'] is None"),
        (18.4, 'probe', 'done'),
        X('훈련 완료 with every exercise full', "p['done'] is not None and p['done']['rows'] == ['스쿼트|15회', '점프 스쿼트|10회', '오블리크|좌 10회 · 우 10회', '크로스 크런치|좌 10회 · 우 10회', '-', '-']"),
        X('one record', "len(p['rec']['SessDay']) == 1"),
        (18.5, 'shot', 'skipkey_done'),
        (18.7, 'end', None)]
    return pl
PLANS = {'skipkey': _skipkey, 'moves': _moves, 'oldsave': _oldsave, 'lunge': _lunge, 'fresh': _fresh, 'band': _band, 'band_k': _band_k, 'months': _months, 'done6': _done6, 'reward': _reward, 'setupbtn': _setupbtn, 'recpop': _recpop, 'rec': _rec, 'twice': _twice, 'quit': _quit, 'preview': _preview, 'full': _full, 'pause': _pause, 'home': _home, 'six': _six, 'port': _port, 'shots': _shots, 'shots6': _shots6}
if TRAIN_PRE:
    _L('throttle', throttle(False))
elif TRAIN_POST:
    _L('throttle', throttle(True))
else:
    os.makedirs(OUTD, exist_ok=True)
    def shots():
        try:
            return set(f for f in os.listdir(SHOTD) if f.lower().endswith('.png'))
        except Exception:
            return set()
    PLAN = _timed(PLAN_OVERRIDE or PLANS[PLAN_NAME]())
    T = {'h': None, 't0': time.time(), 'done': False, 'step': 0, 'log': [], 'before': shots(), 'gi': None, 'p': {}, 'probes': {}, 'exp': [],
         'sock': socket.socket(socket.AF_INET, socket.SOCK_DGRAM), 'queue': []}
    def find_widget(cls_name):
        best = None
        for i in range(48):
            o = unreal.find_object(None, '%s.%s_C_%d' % (T['gi'], cls_name, i))
            if o is not None and o.is_in_viewport():
                best = o
        return best
    def V(wd):
        try:
            return wd.get_visibility().name
        except Exception:
            return str(wd.get_visibility())
    def gp(o, n, d=None):
        try:
            return o.get_editor_property(n)
        except Exception:
            return d
    def child_named(wd, var, name):
        # a widget that is not a variable: from one of the user widget's variables up to its root canvas, then down by name
        # (UserWidget.get_widget_from_name is not in Python)
        try:
            c = gp(wd, var)
            while c is not None and c.get_parent() is not None:
                c = c.get_parent()
            stack = [c]
            while stack:
                x = stack.pop()
                if x is None:
                    continue
                if x.get_name() == name:
                    return x
                if isinstance(x, unreal.PanelWidget):
                    stack.extend(x.get_all_children())
        except Exception:
            pass
        return None
    def tint_r(img):
        try:
            return img.get_editor_property('brush').get_editor_property('tint_color').get_editor_property('specified_color').r
        except Exception:
            return -1
    def probe(w, mgr, bun):
        out = {}
        if mgr is not None:
            out['mgr'] = {n: gp(mgr, n) for n in ('TrainOn', 'TrainPaused', 'TrainBlocked', 'TrainSwitching', 'TrainDone', 'TrainIdx',
                                                  'TrainCount', 'TrainLeft', 'TrainRight', 'TrainVersion', 'ToastSeq', 'CalibWait', 'CurKind')}
            tt = gp(mgr, 'TrainTime'); out['mgr']['TrainTime'] = round(tt, 3) if tt is not None else None
            r = gp(mgr, 'Routine'); out['mgr']['Routine'] = list(r) if r is not None else None
            tl = gp(mgr, 'TrainLine'); out['mgr']['TrainLine'] = str(tl) if tl is not None else None
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        vt = pc.get_view_target() if pc else None
        out['view'] = vt.get_actor_label() if vt else None
        if bun is not None:
            smc = bun.skeletal_mesh_component
            try:
                rate = round(smc.get_play_rate(), 2)
            except Exception:
                rate = -1
            out['bunny'] = {'yaw': round(bun.get_actor_rotation().yaw, 1), 'rate': rate}
            try:
                inst = smc.get_anim_instance()
                out['bunny']['anim'] = inst.get_animation_asset().get_name() if inst else 'no anim instance'
            except Exception as ex:
                out['bunny']['anim'] = 'n/a ' + str(ex)[:60]
        hud = find_widget(U)
        out['hud'] = None
        if hud:
            d = {}
            for n in ('ProgressText', 'BannerCount', 'BannerTarget', 'SideText', 'ToastGoodText', 'ToastWarnText', 'SubText'):
                wd = gp(hud, n)
                d[n] = str(wd.get_text()) if wd is not None and hasattr(wd, 'get_text') else None
            for n in ('SidePill', 'ToastGood', 'ToastWarn', 'PausePopup', 'CamOpen', 'CamClosed'):
                wd = gp(hud, n)
                d[n + 'V'] = (V(wd), round(wd.get_render_opacity(), 2)) if wd is not None else ('none', 0)
            d['banner'] = [k for k in range(7) if gp(hud, 'BannerEx%d' % k) is not None and V(gp(hud, 'BannerEx%d' % k)) != 'COLLAPSED']
            def _ico(k):
                try:
                    ro = gp(hud, 'Row%dIcon' % k).get_editor_property('brush').get_editor_property('resource_object')
                    return ro.get_name() if ro else None
                except Exception:
                    return None
            d['rowicons'] = [_ico(k) for k in range(6)]
            def _fit(k):
                # 12/07: how far the row name's right edge runs past the count's left edge (design units; > 0 = they overlap).
                # Slate geometry reads back as zero here (cached / paint / tick space all 0), so this uses the row layout:
                # name from x 130.3 (its desired width, or the width its ScaleBox leaves it), count right-aligned at x 390.6
                try:
                    nm, ct = gp(hud, 'Row%dName' % k), gp(hud, 'Row%dCount' % k)
                    if V(gp(hud, 'Row%d' % k)) == 'COLLAPSED':
                        return None
                    dn, dc = nm.get_desired_size().x, ct.get_desired_size().x
                    sb = nm.get_parent()
                    if isinstance(sb, unreal.ScaleBox) and isinstance(sb.get_parent(), unreal.HorizontalBox):
                        hb = sb.get_parent()
                        hw = hb.slot.get_editor_property('layout_data').get_editor_property('offsets').right
                        pad = ct.slot.get_editor_property('padding').left
                        dn = min(dn, hw - dc - pad)                 # ScaleBox (down only) in the Fill slot: what is left next to the count
                    return round(130.3 + dn - (390.6 - dc), 1)
                except Exception as ex:
                    return 'n/a %s' % str(ex)[:40]
            d['rowfit'] = [_fit(k) for k in range(6)]
            rows = []
            for k in range(6):
                g = gp(hud, 'Row%d' % k)
                if g is None or V(g) == 'COLLAPSED':
                    rows.append('-'); continue
                cur = gp(hud, 'Row%dCur' % k); done = gp(hud, 'Row%dDone' % k)
                rows.append('%s|%s|%s%s' % (gp(hud, 'Row%dName' % k).get_text(), gp(hud, 'Row%dCount' % k).get_text(),
                                            'cur' if cur is not None and V(cur) != 'COLLAPSED' else '',
                                            'done' if done is not None and V(done) != 'COLLAPSED' else ''))
            d['rows'] = rows
            segs = ''
            for k in range(6):
                s = gp(hud, 'Seg%d' % k)
                segs += '-' if s is None or V(s) == 'COLLAPSED' else ('O' if tint_r(s) > 0.5 else 'g')
            d['segs'] = segs
            try:
                d['order_h'] = round(gp(hud, 'OrderPanelBg').slot.get_size().y, 1)
            except Exception:
                d['order_h'] = None
            out['hud'] = d
        out['setup'] = bool(find_widget(S))
        sw_ = find_widget(S)
        out['setupbtn'] = [n for n in ('Btn_Gift', 'Btn_Calendar') if sw_ is not None and gp(sw_, n) is not None]
        sv = gp(mgr, 'TrainSave') if mgr is not None else None
        out['rec'] = None
        if sv is not None:
            out['rec'] = {n: [int(v) for v in (gp(sv, n) or [])] for n in ('Days', 'SessDay', 'SessStart', 'SessEnd', 'SessSec', 'SessKcal')}
            out['rec']['SessText'] = [str(v) for v in (gp(sv, 'SessText') or [])]
        out['mgr6'] = {n: gp(mgr, n) for n in ('SaveVer', 'NewSkin', 'LastKcal', 'LastSec', 'StartMin', 'SkinsVersion')} if mgr is not None else None
        if mgr is not None:
            su = gp(mgr, 'SkinUnlocked'); out['mgr6']['SkinUnlocked'] = [bool(v) for v in su] if su is not None else None
        rp = find_widget('WBP_RecordPopup')
        out['recpop'] = None
        if rp:
            rr = {}
            for n in ('MonthText', 'DayTitle', 'SumTime', 'SumKcal', 'CountText'):
                wd = gp(rp, n); rr[n] = str(wd.get_text()) if wd is not None else None
            ew = gp(rp, 'EmptyText'); rr['EmptyV'] = V(ew) if ew is not None else 'none'
            rr['sel'] = [i for i in range(42) if V(gp(rp, 'Day%dSel' % i)) != 'COLLAPSED']
            rr['dots'] = [i for i in range(42) if V(gp(rp, 'Day%dDot' % i)) != 'COLLAPSED']
            rr['cells'] = [str(gp(rp, 'Day%dNum' % i).get_text()) if V(gp(rp, 'Day%d' % i)) != 'COLLAPSED' else '' for i in range(42)]
            def seen_alpha(tb):
                # what the eye gets: render opacity x the text colour's alpha (11/24: the spec had baked the mockup's future-day alpha)
                try:
                    a = tb.get_editor_property('color_and_opacity').get_editor_property('specified_color').a
                except Exception:
                    a = 1.0
                return tb.get_render_opacity() * a
            rr['dim'] = [i for i in range(42) if V(gp(rp, 'Day%d' % i)) != 'COLLAPSED' and seen_alpha(gp(rp, 'Day%dNum' % i)) < 0.9]
            rr['sess'] = []
            for j in range(8):
                g_ = gp(rp, 'Sess%d' % j)
                if g_ is not None and V(g_) != 'COLLAPSED':
                    rr['sess'].append('|'.join(str(gp(rp, 'Sess%d%s' % (j, k)).get_text()) for k in ('Time', 'Dur', 'Text', 'Kcal')))
            rr['next_op'] = round(gp(rp, 'NextIcon').get_render_opacity(), 2) if gp(rp, 'NextIcon') is not None else None
            rr['vars'] = {n: gp(rp, n) for n in ('CalY', 'CalM', 'SelDay', 'SelM', 'SelD', 'Col0', 'Today', 'Rows', 'Pitch')}
            rr['lines'] = [k for k in range(1, 6) if gp(rp, 'Line%d' % k) is not None and V(gp(rp, 'Line%d' % k)) != 'COLLAPSED']
            dm = child_named(rp, 'MonthText', 'Dim'); rr['DimV'] = V(dm) if dm is not None else 'no Dim'
            out['recpop'] = rr
        wp = find_widget('WBP_RewardPopup')
        out['rwdpop'] = None
        if wp:
            def shown(names):
                return [k for k, nm in enumerate(names) if gp(wp, nm) is not None and V(gp(wp, nm)) != 'COLLAPSED']
            r = {'titles': [str(gp(wp, 'Card%dTitle' % j).get_text()) if gp(wp, 'Card%dTitle' % j) is not None else None for j in range(2)], 'pics': []}
            for j in range(2):
                try:
                    r['pics'].append(gp(wp, 'Card%dPic' % j).get_editor_property('brush').get_editor_property('resource_object').get_name())
                except Exception as ex:
                    r['pics'].append('n/a ' + str(ex)[:40])
            r['locks'] = shown(['Card%dLock' % j for j in range(2)]); r['gots'] = shown(['Card%dGot' % j for j in range(2)])
            r['labels'] = [str(gp(wp, 'Label%d' % k).get_text()) if gp(wp, 'Label%d' % k) is not None else None for k in range(7)]
            for nm in ('Stamp', 'Small', 'Big', 'GiftO', 'GiftG'):
                r[nm] = shown(['%s%d' % (nm, k) for k in range(7)])
            r['LineOn'] = shown(['Line%dOn' % k for k in range(6)]); r['LineOff'] = shown(['Line%dOff' % k for k in range(6)])
            dm = child_named(wp, 'Card0Pic', 'Dim'); r['DimV'] = V(dm) if dm is not None else 'no Dim'
            r['vars'] = {n: gp(wp, n) for n in ('NDays', 'K0', 'First', 'Start', 'NextRwd')}
            out['rwdpop'] = r
        dw = find_widget('WBP_TrainComplete')
        out['done'] = None
        if dw:
            dd = {}
            for n in ('KcalText', 'TimeText', 'NewSkinText'):
                wd = gp(dw, n); dd[n] = str(wd.get_text()) if wd is not None and hasattr(wd, 'get_text') else None
            band = gp(dw, 'NewSkinBand'); dd['NewSkinBandV'] = V(band) if band is not None else 'none'
            rr = []
            for k in range(6):
                g = gp(dw, 'Row%d' % k)
                if g is None or V(g) == 'COLLAPSED':
                    rr.append('-'); continue
                rr.append('%s|%s' % (gp(dw, 'Row%dName' % k).get_text(), gp(dw, 'Row%dCount' % k).get_text()))
            dd['rows'] = rr
            out['done'] = dd
        hw = find_widget(H)
        out['home'] = {'StartTab': gp(hw, 'StartTab')} if hw else None
        return out
    def probe_port(w):
        gm = unreal.GameplayStatics.get_actor_of_class(w, unreal.load_class(None, GMC))
        pl = unreal.GameplayStatics.get_actor_of_class(w, unreal.load_class(None, PLC))
        srv = None
        for nm in ('Osc Server', 'OscServer'):
            srv = gp(gm, nm) if gm else None
            if srv is not None:
                break
        d = {'gm': gm is not None, 'srv': srv is not None, 'active': None, 'portno': None, 'gauge': gp(pl, 'WindGauge') if pl else None,
             'warming': gp(pl, 'IsWarmingUp') if pl else None}
        try:
            d['active'] = bool(srv.is_active()); d['portno'] = int(srv.get_port())
        except Exception as ex:
            d['err'] = str(ex)[:80]
        return {'port': d}
    def stop(msg):
        T['done'] = True
        unreal.unregister_slate_post_tick_callback(T['h'])
        new = sorted(shots() - T['before'])
        nfail = sum(1 for e in T['exp'] if not e[2])
        json.dump({'msg': msg, 'plan': PLAN_NAME if not PLAN_OVERRIDE else 'override', 'expects': T['exp'], 'fails': nfail,
                   'log': T['log'], 'new_shots': new}, open(OUTD + 'pie_train_test.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
        _L('stop', msg, 'expects', len(T['exp']), 'fails', nfail, 'new shots', len(new))
    def tick(dt):
        try:
            if T['done']:
                return
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            if w is None:
                stop('no game world'); return
            mgs = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, MGR))
            mgr = mgs[0] if mgs else None
            bun = mgr.get_editor_property('Bunny') if mgr else None
            if T['gi'] is None:
                hw = mgr.get_editor_property('HomeWidget') if mgr else None
                if hw is None:
                    return
                T['gi'] = hw.get_path_name().rsplit('.', 1)[0]
                T['t0'] = time.time()
                _L('game instance', T['gi'])
            t = time.time() - T['t0']
            while T['queue'] and T['queue'][0][0] <= t:          # spaced OSC messages
                _, addr, val = T['queue'].pop(0)
                T['sock'].sendto(osc_bytes(addr, val), ('127.0.0.1', 7000))
            while T['step'] < len(PLAN) and t >= PLAN[T['step']][0]:
                at, kind, arg = PLAN[T['step']]; T['step'] += 1
                if kind == 'shot':
                    ok = _safe_shot(w)
                    T['log'].append([round(t, 2), 'shot', arg, ok]); _L('shot', arg, ok)
                elif kind == 'click':
                    wd = find_widget(arg[0])
                    if wd is None:
                        T['log'].append([round(t, 2), 'missing', arg[0]]); _L('missing widget', arg[0]); continue
                    wd.get_editor_property(arg[1]).on_clicked.broadcast()
                    T['log'].append([round(t, 2), 'click', arg[0], arg[1]]); _L('click', arg[0], arg[1])
                elif kind == 'osc':
                    T['sock'].sendto(osc_bytes(arg[0], arg[1]), ('127.0.0.1', 7000))
                    T['log'].append([round(t, 2), 'osc', arg[0], arg[1]])
                elif kind == 'oscm':
                    T['sock'].sendto(osc_mixed(*arg), ('127.0.0.1', 7000))
                    T['log'].append([round(t, 2), 'oscm'] + list(arg))
                elif kind == 'oscn':
                    addr, val, n, gap = arg
                    for i in range(n):
                        T['queue'].append((t + i * gap, addr, val))
                    T['queue'].sort(key=lambda q: q[0])
                    T['log'].append([round(t, 2), 'oscn', addr, val, n, gap])
                elif kind == 'mcall':
                    fn, args = arg
                    r = mgr.call_method(fn, tuple(args))
                    T['log'].append([round(t, 2), 'mcall', fn, list(args), str(r)]); _L('mcall', fn, args, r)
                elif kind == 'exec':
                    exec(arg, globals(), {'w': w, 'mgr': mgr, 'bun': bun, 'unreal': unreal, 'find_widget': find_widget, 'T': T, 'GMC': GMC})
                    T['log'].append([round(t, 2), 'exec', arg[:80]])
                elif kind in ('probe', 'probe_port'):
                    p = probe(w, mgr, bun) if kind == 'probe' else probe_port(w)
                    T['p'] = p; T['probes'][arg] = p
                    T['log'].append([round(t, 2), kind, arg, p]); _L(kind, arg, json.dumps(p, ensure_ascii=False, default=str)[:1500])
                elif kind == 'expect':
                    tag, expr = arg
                    try:
                        ok = bool(eval(expr, {}, {'p': T['p'], 'P': T['probes']}))
                    except Exception as ex:
                        ok = False; expr = expr + '  !! ' + str(ex)[:80]
                    T['exp'].append([round(t, 2), tag, ok, expr]); _L('expect', tag, 'OK' if ok else 'FAIL', expr[:160])
                elif kind == 'end':
                    stop('done'); return
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            stop('error')
    T['h'] = unreal.register_slate_post_tick_callback(tick)
    _L('registered', PLAN_NAME if not PLAN_OVERRIDE else 'override', len(PLAN), 'steps')
