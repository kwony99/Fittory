# pie_follow_test.py - Play test: the training bunny follows the player (교수님 피드백 B, 2026-12-14, HANDOFF 65)
# L_Home, uses pie_train_test.py (same folder) for the running: fake OSC to 127.0.0.1:7000, probes, 'shot showui' pictures.
# Before (editor, not in Play, L_Home open, editor window on screen - not minimized):
#   py SAVE_GUARD='backup'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/save_guard.py',encoding='utf-8').read()); TRAIN_PRE=True; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_train_test.py',encoding='utf-8').read())
# StartPIE, then:
#   py FOLLOW_PLAN='sheet'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_follow_test.py',encoding='utf-8').read())
# FOLLOW_PLAN:
#   'sheet' - pictures of the cut frames for the user: every exercise anim frozen at the segment times in SHEET, HUD hidden,
#             plus the screen position of the knees / feet / elbows (log 'CLAUDE| FLT scr', T['log'] 'fl_scr') = which screen side moves
#   'follow' - the follow behaviour (routine set to [0, 1, 2, 3, 5, 6], ~67 s): demo at start and after calibration, squat down /
#             bottom hold / up, early squatup, squatup alone, 6 s idle -> demo, pause freezes, switch = no demo, jump squat x3 = 1 queued
#             + 1 dropped, lunge / oblique / side lunge / cross crunch left (A) and right (B) end positions, a wrong motion and a
#             fail signal do not move, a rep cut by SkipExercise ends at its own end, the segment table in the class defaults.
#             Probes 'CLAUDE| FLT p <tag>' (FollowMode, queue, pos = bunny GetPosition, playing, rate, anim, counts), expects as usual
#   'fit'    - (12/14 오후, HANDOFF 65-8) the training subtitle / orange notice keep long lines inside their box: every line the
#             manager can show (calibration, 7 cues, the longest switch lines, the done line) is put on SubText, then the drawn text
#             box is worked out from the layout (desired size + ScaleBox, design units of the 875-wide bar): right edge <= 845, same
#             middle line (38.7), lines that fit keep their height (60.2); ToastWarnText the same in its box (right <= 430); real
#             SkipExercise switch lines too; shots of 3 long lines (checked by pixels afterwards)
# After (log 'CLAUDE| PTT stop' or 'end'): StopPIE, then
#   py TRAIN_PRE=False; TRAIN_POST=True; exec(...pie_train_test.py...); SAVE_GUARD='restore'; exec(...save_guard.py...)
import unreal, json
if 'FOLLOW_PLAN' not in globals():
    FOLLOW_PLAN = 'sheet'
_EXA = '/Game/_SourceArt/bunny_v3/Anims/'
# (exercise number, anim, [seconds]) - the pictures of the photo sheet (segment ends / peaks, see specs/2026-12-14-training-follow-design.md)
SHEET = [(0, 'Ex_Squat_V3', [0.0, 0.8, 1.267]), (4, 'Ex_WideSquatLoop_V3', [0.0, 0.967]), (1, 'Ex_JumpSquat_V3', [0.7, 1.267]),
         (2, 'Ex_Lunge_V3', [3.0, 1.0]), (3, 'Ex_Oblique_V3', [0.5, 1.833]), (5, 'Ex_SideLunge_V3', [1.0, 3.0]),
         (6, 'Ex_CrossCrunch_V3', [0.5, 1.833])]
_BONES = ['Hips', 'LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot', 'LeftForeArm', 'RightForeArm']
_SCR = ("pc = unreal.GameplayStatics.get_player_controller(w, 0); c = bun.skeletal_mesh_component; r = {}\n"
        "for b in %r:\n"
        "    res = unreal.GameplayStatics.project_world_to_screen(pc, c.get_socket_location(b), False)\n"
        "    sp = res[-1] if isinstance(res, tuple) else res\n"
        "    r[b] = [round(sp.x), round(sp.y)] if sp is not None else None\n"
        "T['log'].append(['fl_scr', %r, r]); unreal.log('CLAUDE| FLT scr %s ' + json.dumps(r))")
_HIDE = "h = find_widget('WBP_TrainingHUD'); h and h.set_visibility(unreal.SlateVisibility.HIDDEN)"
_START = [(1.0, 'exec', "rt = [o for o in (unreal.find_object(None, T['gi'] + '.FittoryRuntimeSubsystem_%d' % i) for i in range(4)) if o]; rt and rt[0].stop_runtime()"),
          (3.0, 'click', ('WBP_Home', 'Btn_TabTraining')), (3.6, 'click', ('WBP_Home', 'Btn_TrainPlay')),
          (4.4, 'click', ('WBP_TrainingSetup', 'Btn_StartTraining'))]
def _sheet():
    pl = _START + [(6.8, 'exec', _HIDE)]
    t = 7.0
    for ex, nm, times in SHEET:
        for j, tm in enumerate(times):
            tag = 'fl_ex%d_%s' % (ex, ('%.3f' % tm).replace('.', 'p'))
            pl.append((t, 'exec', "c = bun.skeletal_mesh_component; c.play_animation(unreal.load_asset('%s%s'), False); "
                                  "c.set_position(%.3f, False); c.set_play_rate(0.0)" % (_EXA, nm, tm)))
            pl.append((t + 0.35, 'exec', _HIDE))
            pl.append((t + 0.45, 'exec', _SCR % (_BONES, tag, tag)))
            pl.append((t + 0.6, 'shot', tag))
            t += 1.5
    pl.append((t, 'end', None))
    return pl
# ---- 'follow'
_FLV = ('FollowMode', 'FollowQueued', 'FollowPendUp', 'FollowSegDown', 'FollowIdle', 'CurEx', 'CurKind', 'TrainCount', 'TrainLeft',
        'TrainRight', 'TrainSwitching', 'TrainPaused', 'TrainDone', 'CalibWait')
_FLP = ("c = bun.skeletal_mesh_component; d = {}\n"
        "for n in %r:\n"
        "    try:\n"
        "        v = mgr.get_editor_property(n)\n"
        "        d[n] = round(v, 3) if isinstance(v, float) else v\n"
        "    except Exception:\n"
        "        d[n] = None\n"
        "d['pos'] = round(c.get_position(), 3); d['playing'] = bool(c.is_playing()); d['rate'] = round(c.get_play_rate(), 2)\n"
        "inst = c.get_anim_instance(); a = inst.get_animation_asset() if inst else None; d['anim'] = a.get_name() if a else None\n"
        "T['p'] = d; T['probes'][%r] = d; T['log'].append(['fl', %r, d]); unreal.log('CLAUDE| FLT p %s ' + json.dumps(d, default=str))")
# the segment table of the design (specs/2026-12-14-training-follow-design.md), exercise numbers 0 .. 6
FL_TABLE = {'FollowA0': [0.2, 0.1, 2.0, 0.0, 0.1, 0.0, 0.0], 'FollowA1': [1.267, 2.2, 4.0, 1.2, 0.967, 2.0, 1.2],
            'FollowB0': [1.433, 0.1, 0.0, 1.333, 1.067, 2.0, 1.333], 'FollowB1': [2.333, 2.2, 2.0, 2.5, 1.867, 4.0, 2.5],
            'FollowRate': [1.4, 1.4, 1.6, 1.2, 1.2, 1.6, 1.2]}
_CDO = ("cdo = unreal.get_default_object(unreal.load_object(None, '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C')); d = {}\n"
        "for n in ('FollowA0', 'FollowA1', 'FollowB0', 'FollowB1', 'FollowRate', 'FollowIdleDemo'):\n"
        "    try:\n"
        "        v = cdo.get_editor_property(n)\n"
        "        d[n] = [round(x, 3) for x in v] if hasattr(v, '__len__') else round(v, 3)\n"
        "    except Exception:\n"
        "        d[n] = None\n"
        "T['p'] = d; T['probes']['cdo'] = d; unreal.log('CLAUDE| FLT cdo ' + json.dumps(d))")
def _follow():
    pl = []
    def FL(t, tag, *exprs):
        pl.append((t, 'exec', _FLP % (_FLV, tag, tag, tag)))
        for k, e in enumerate(exprs):
            pl.append((t + 0.001 * (k + 1), 'expect', (tag, e)))
    def OSC(t, addr, val=1):
        pl.append((t, 'osc', ('/jelly/' + addr, val)))
    def M(t, fn, *args):
        pl.append((t, 'mcall', (fn, args)))
    near = lambda v, eps=0.03: 'abs(p["pos"] - %s) < %s' % (v, eps)
    # routine [0, 1, 2, 3, 5, 6] the way the setup screen makes it (Routine is not editable on the instance from Python)
    pl += [(0.5, 'mcall', ('EnsureRoutine', ())), (0.55, 'mcall', ('ResetRoutine', ())), (0.6, 'mcall', ('RoutineAdd', (5,))),
           (0.65, 'mcall', ('RoutineAdd', (6,))), (0.7, 'exec', _CDO)]
    for k, (n, vals) in enumerate(FL_TABLE.items()):
        pl.append((0.71 + 0.001 * k, 'expect', ('cdo', 'p["%s"] == %r' % (n, vals))))
    pl.append((0.75, 'expect', ('cdo', 'p["FollowIdleDemo"] == 6.0')))
    pl += _START
    FL(5.0, 'start', 'p["FollowMode"] == 0', 'p["CurEx"] == 0', 'p["anim"] == "Ex_Squat_V3"')
    pl.append((5.01, 'expect', ('start', 'P["start"]["CalibWait"] == True')))
    FL(9.0, 'ready', 'p["FollowMode"] == 1', near(0.0, 0.01), 'p["playing"] == False')
    # squat: down -> hold at the bottom -> up
    OSC(9.2, 'squatdown')
    FL(9.3, 'sq_down', 'p["FollowMode"] == 2', 'p["FollowSegDown"] == True', '0.19 <= p["pos"] <= 0.5', 'p["rate"] == 1.4')
    FL(10.4, 'sq_bottom', 'p["FollowMode"] == 3', near(1.267), 'p["playing"] == False', 'p["TrainCount"] == 0')
    OSC(10.6, 'squatup')
    FL(11.6, 'sq_up', 'p["FollowMode"] == 1', near(2.333), 'p["TrainCount"] == 1')
    # squatup while still going down -> up as soon as the bottom is reached
    OSC(11.8, 'squatdown'); OSC(12.0, 'squatup')
    FL(12.1, 'early', 'p["FollowMode"] == 2', 'p["FollowPendUp"] == True')
    FL(13.6, 'early_end', 'p["FollowMode"] == 1', near(2.333), 'p["TrainCount"] == 2')
    # squatup alone (the down was missed) -> down and up
    OSC(13.8, 'squatup')
    FL(13.9, 'uponly', 'p["FollowMode"] == 2', 'p["FollowSegDown"] == True', 'p["FollowPendUp"] == True')
    FL(15.6, 'uponly_end', 'p["FollowMode"] == 1', near(2.333), 'p["TrainCount"] == 3')
    # 6 s without a signal -> the demo again
    FL(20.4, 'idle_wait', 'p["FollowMode"] == 1', 'p["FollowIdle"] >= 4.5')
    FL(21.8, 'idle_demo', 'p["FollowMode"] == 0', 'p["playing"] == True')
    # pause freezes the bunny, resume finishes the segment
    OSC(24.4, 'squatdown')
    M(24.7, 'PauseTrain')
    FL(24.8, 'pause_a', 'p["TrainPaused"] == True', 'p["FollowMode"] == 2')
    FL(25.8, 'pause_b', 'p["FollowMode"] == 2', 'abs(p["pos"] - P["pause_a"]["pos"]) < 0.005')
    M(25.9, 'ResumeTrain')
    FL(26.9, 'resume', 'p["FollowMode"] == 3', near(1.267))
    OSC(27.0, 'squatup')
    FL(27.9, 'resume_up', 'p["FollowMode"] == 1', 'p["TrainCount"] == 4')
    # SkipExercise -> 2 s switch (no demo, no idle) -> next exercise = its demo
    M(28.0, 'SkipExercise')
    FL(28.4, 'switching', 'p["TrainSwitching"] == True', 'p["FollowMode"] == 1')
    FL(30.4, 'js_demo', 'p["CurEx"] == 1', 'p["FollowMode"] == 0', 'p["anim"] == "Ex_JumpSquat_V3"')
    # jump squat x3 during the demo: 1 plays, 1 waits, 1 dropped; all 3 counted
    OSC(31.0, 'jumpsquat'); OSC(31.1, 'jumpsquat'); OSC(31.2, 'jumpsquat')
    FL(31.3, 'js_q', 'p["FollowMode"] == 2', 'p["FollowQueued"] == True', 'p["pos"] < 0.7', 'p["TrainCount"] == 3')
    FL(33.0, 'js_2nd', 'p["FollowMode"] == 2', 'p["FollowQueued"] == False', 'p["pos"] < 1.0')
    FL(34.6, 'js_end', 'p["FollowMode"] == 1', near(2.2))
    # lunge: -1 = A 2.0 -> 4.0, +1 = B 0.0 -> 2.0
    M(34.8, 'SkipExercise')
    FL(37.1, 'lunge_demo', 'p["CurEx"] == 2', 'p["FollowMode"] == 0')
    OSC(38.0, 'lunge', -1)
    FL(38.1, 'lunge_a', 'p["FollowMode"] == 2', '2.0 <= p["pos"] <= 2.4', 'p["rate"] == 1.6')
    FL(39.6, 'lunge_a_end', 'p["FollowMode"] == 1', near(4.0))
    OSC(39.8, 'lunge', 1)
    FL(41.4, 'lunge_b_end', 'p["FollowMode"] == 1', near(2.0), 'p["TrainCount"] == 2')
    # oblique: -1 = A 0.0 -> 1.2, +1 = B 1.333 -> 2.5; then a rep cut by SkipExercise ends at its own end during the switch
    M(41.6, 'SkipExercise')
    OSC(44.0, 'stretch', -1)
    FL(45.3, 'obl_a_end', 'p["CurEx"] == 3', 'p["FollowMode"] == 1', near(1.2))
    OSC(45.5, 'stretch', 1)
    FL(46.8, 'obl_b_end', 'p["FollowMode"] == 1', near(2.5), 'p["TrainLeft"] == 1', 'p["TrainRight"] == 1')
    OSC(47.0, 'stretch', -1); M(47.1, 'SkipExercise')
    FL(48.4, 'sw_seg', 'p["TrainSwitching"] == True', 'p["FollowMode"] == 1', near(1.2))
    # side lunge: a 'lunge' signal does not move it, +1 = B 2.0 -> 4.0
    OSC(49.5, 'lunge', 1)
    FL(49.6, 'sl_wrong', 'p["CurEx"] == 5', 'p["FollowMode"] == 0')
    OSC(50.0, 'sidelunge', 1)
    FL(51.6, 'sl_b_end', 'p["FollowMode"] == 1', near(4.0), 'p["TrainRight"] == 1', 'p["TrainLeft"] == 0')
    # cross crunch: squatfail does not move it, -1 = A 0.0 -> 1.2
    M(51.8, 'SkipExercise')
    FL(56.9, 'cx_ready', 'p["CurEx"] == 6', 'p["FollowMode"] == 1', near(0.0, 0.01))
    OSC(57.0, 'squatfail')
    FL(57.2, 'cx_fail', 'p["FollowMode"] == 1', near(0.0, 0.01))
    OSC(57.4, 'crosscrunch', -1)
    FL(58.8, 'cx_a_end', 'p["FollowMode"] == 1', near(1.2), 'p["TrainLeft"] == 1')
    # the last exercise done -> the done anim plays, the follow stays out of it
    M(59.0, 'SkipExercise')
    FL(60.0, 'done', 'p["TrainDone"] == True', 'p["anim"] not in ("Ex_CrossCrunch_V3", None)')
    pl.append((60.3, 'end', None))
    # the calibration cannot be cut short from Python (CalibLeft is not editable on the instance): it ends by itself 8 s after
    # the start (no camera here) -> everything from 9 s on moves 6.6 s later, and the demo at the calibration end is checked
    pl = [(t + 6.6 if t >= 9.0 else t, k, a) for t, k, a in pl]
    FL(7.6, 'ready0', 'p["FollowMode"] == 1', near(0.0, 0.01), 'p["CalibWait"] == True')
    FL(13.2, 'calib', 'p["FollowMode"] == 0', 'p["CalibWait"] == False', 'p["pos"] < 1.0', 'p["playing"] == True')
    return sorted(pl, key=lambda s: s[0])

# ---- 'fit' (subtitle / notice boxes)
FIT_LINES = ['카메라 앞에서 3초만 가만히 있어!', '좋아! 천천히 앉았다가 일어나 보자!', '앉았다가 힘껏 뛰어올라 보자!',
             '발을 번갈아 뒤로 빼며 앉아 보자!', '무릎을 들어 팔꿈치에 붙여 보자!', '다리를 넓게 벌리고 깊이 앉아 보자!',
             '옆으로 크게 내딛고 그쪽 무릎을 굽혀 앉아 보자!', '무릎을 들면서 반대쪽 팔꿈치로 콩! 번갈아 해 보자!',
             '오늘 훈련 끝! 태엽이 빵빵하게 감겨서 힘이 넘쳐!', '해냈다! 크로스 크런치 끝! 다음은 와이드 스쿼트야!',
             '해냈다! 스쿼트 끝! 다음은 점프 스쿼트야!', '해냈다! 런지 끝! 다음은 오블리크야!']
FIT_SHORT = {0, 1, 2, 3, 4, 5}         # lines that fit at full size (desired width <= 596.6 = the text box)
FIT_EDGE = {11}                        # 593.6 ~ 603.9 wide (Slate measures it a little differently at each scale): 98 ~ 100 %
# Slate geometry reads back as zero from Python here (cached / paint space, see pie_train_test.py _fit) -> the drawn text box is
# worked out from the layout: the text's desired size (after a layout prepass) and its ScaleBox (Scale To Fit, Down Only) box,
# or its own canvas slot (auto size) when it has no ScaleBox. The pictures ('shot') are checked by pixels afterwards.
_GEO = ("h = find_widget('WBP_TrainingHUD'); t = h.get_editor_property(%r); t.force_layout_prepass(); ds = t.get_desired_size()\n"
        "par = t.get_parent()\n"
        "if isinstance(par, unreal.ScaleBox):\n"
        "    o = par.slot.get_editor_property('layout_data').get_editor_property('offsets'); left, top, bw, bh = o.left, o.top, o.right, o.bottom\n"
        "    sc = min(1.0, bw / ds.x if ds.x else 1.0, bh / ds.y if ds.y else 1.0); mid = top + bh / 2\n"
        "else:\n"
        "    o = t.slot.get_editor_property('layout_data').get_editor_property('offsets'); left, top = o.left, o.top; sc = 1.0; mid = top + ds.y / 2\n"
        "d = {'line': str(t.get_text()), 'x0': round(left, 1), 'x1': round(left + ds.x * sc, 1), 'h': round(ds.y * sc, 1), 'mid': round(mid, 1),\n"
        "     'scale': round(sc, 3), 'dw': round(ds.x, 1), 'fit': type(par).__name__}\n"
        "T['p'] = d; T['probes'][%r] = d; T['log'].append(['fit', %r, d]); unreal.log('CLAUDE| FLT fit %%s ' %% %r + json.dumps(d, ensure_ascii=False))")
def _fit():
    pl = [(0.5, 'mcall', ('EnsureRoutine', ())), (0.55, 'mcall', ('ResetRoutine', ())), (0.6, 'mcall', ('RoutineAdd', (5,))),
          (0.65, 'mcall', ('RoutineAdd', (6,)))] + _START
    t = 13.5                                   # after the calibration (8 s) so Refresh does not put its own line back
    def SET(t, wname, line):
        pl.append((t, 'exec', "h = find_widget('WBP_TrainingHUD'); h.get_editor_property(%r).set_text(unreal.Text(%r))" % (wname, line)))
    for i, line in enumerate(FIT_LINES):
        tag = 'sub%d' % i
        SET(t, 'SubText', line)
        pl.append((t + 0.25, 'exec', _GEO % ('SubText', tag, tag, tag)))
        pl.append((t + 0.251, 'expect', (tag, 'p["x1"] <= 845.0 and p["x0"] >= 236.0')))
        pl.append((t + 0.252, 'expect', (tag, 'abs(p["mid"] - 38.7) < 0.5')))
        if i in FIT_SHORT:
            pl.append((t + 0.253, 'expect', (tag, 'abs(p["h"] - 60.2) < 0.5 and p["scale"] == 1.0')))
        elif i in FIT_EDGE:
            pl.append((t + 0.253, 'expect', (tag, 'p["scale"] >= 0.98')))
        else:
            pl.append((t + 0.253, 'expect', (tag, 'p["scale"] < 1.0')))
        if i in (7, 8, 9):
            pl.append((t + 0.3, 'shot', 'fit_' + tag))
            t += 1.2
        t += 0.4
    # the orange notice (ToastWarn): squat and lunge texts
    for i, (line, short) in enumerate((('조금 더 깊이 앉아 봐요', True), ('조금 더 깊이 내려가 봐요', False))):
        tag = 'warn%d' % i
        pl.append((t, 'exec', "mgr.call_method('TrainToast', (unreal.Text(%r), True))" % line))      # the HUD shows it for 1.2 s
        pl.append((t + 0.25, 'exec', _GEO % ('ToastWarnText', tag, tag, tag)))
        pl.append((t + 0.251, 'expect', (tag, 'p["x1"] <= 430.0 and p["x0"] >= 86.0')))
        pl.append((t + 0.252, 'expect', (tag, ('abs(p["h"] - 51.4) < 0.5' if short else 'p["scale"] < 1.0'))))
        t += 1.6
    # the real switch lines: SkipExercise through the routine [0, 1, 2, 3, 5, 6]
    for k in range(5):
        pl.append((t, 'mcall', ('SkipExercise', ())))
        tag = 'switch%d' % k
        pl.append((t + 0.35, 'exec', _GEO % ('SubText', tag, tag, tag)))
        pl.append((t + 0.351, 'expect', (tag, 'p["line"].startswith("해냈다!") and p["x1"] <= 845.0')))
        t += 2.6
    pl.append((t, 'end', None))
    return sorted(pl, key=lambda s: s[0])
_PLANS = {'sheet': _sheet, 'follow': _follow, 'fit': _fit}
TRAIN_PRE = False; TRAIN_POST = False; PLAN_NAME = 'follow_' + FOLLOW_PLAN; PLAN_OVERRIDE = _PLANS[FOLLOW_PLAN]()
unreal.log('CLAUDE| FLT plan %s steps %d' % (FOLLOW_PLAN, len(PLAN_OVERRIDE)))
exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_train_test.py', encoding='utf-8').read())
