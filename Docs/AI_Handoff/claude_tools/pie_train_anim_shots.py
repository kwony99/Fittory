# pie_train_anim_shots.py - Play test: pictures of the training bunny's exercise anims (2026-11-28, HANDOFF 21-6)
# The real training flow on L_Home (홈 -> 훈련소 탭 -> 훈련 플레이 -> 훈련 시작), the HUD hidden (camera panel too), then for every
# exercise of today's routine: the bunny's anim frozen at 1/4, 1/2, 3/4 of its length -> one 'shot showui' each -> N (SkipExercise).
# Ends before the last exercise is done = no training record is written. Uses pie_train_test.py (same folder) for the running.
# Before (editor, not in Play, L_Home open, editor window on screen - not minimized):
#   py SAVE_GUARD='backup'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/save_guard.py',encoding='utf-8').read()); TRAIN_PRE=True; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_train_test.py',encoding='utf-8').read())
# StartPIE, then:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_train_anim_shots.py',encoding='utf-8').read())
#   (ANIM_SHOT_EX = [exercise numbers in today's order], default [0, 1, 2, 3] = the base routine; ANIM_SHOT_FR = [0.25, 0.5, 0.75])
#   🆕 (12/08, HANDOFF 44) ANIM_SHOT_ADD = [exercise numbers] added to the routine first (EnsureRoutine + RoutineAdd, like the setup
#   screen), ANIM_SHOT_SKIP = how many exercises to skip (N) before the first shot. 와이드 스쿼트 · 사이드 런지 · 크로스 크런치:
#   ANIM_SHOT_ADD = [4, 5, 6]; ANIM_SHOT_SKIP = 4; ANIM_SHOT_EX = [4, 5, 6]  (the routine is put back by save_guard 'restore')
# After ~30 s ('CLAUDE| PTT stop' in the log): StopPIE, then
#   py TRAIN_PRE=False; TRAIN_POST=True; exec(...pie_train_test.py...); SAVE_GUARD='restore'; exec(...save_guard.py...)
# Pictures: Saved/Screenshots/WindowsEditor (list in Saved/ClaudeSurvey/train/pie_train_test.json 'new_shots'), the bunny is about
#   x 490-1090, y 150-956 of the 1920x1032 editor picture. Shots are 1.5 s apart (closer shots once caught the level viewport).
import unreal
for _n, _v in (('ANIM_SHOT_EX', [0, 1, 2, 3]), ('ANIM_SHOT_FR', [0.25, 0.5, 0.75]), ('ANIM_SHOT_ADD', []), ('ANIM_SHOT_SKIP', 0)):
    if _n not in globals():
        globals()[_n] = _v
H, S = 'WBP_Home', 'WBP_TrainingSetup'
STOP_RT = ("rt = [o for o in (unreal.find_object(None, T['gi'] + '.FittoryRuntimeSubsystem_%d' % i) for i in range(4)) if o]; "
           "rt and rt[0].stop_runtime(); unreal.log('CLAUDE| PTT runtime stop %s %s' % (bool(rt), rt[0].get_editor_property('state') if rt else ''))")
HIDE_HUD = "h = find_widget('WBP_TrainingHUD'); h and h.set_visibility(unreal.SlateVisibility.HIDDEN)"
_cdo = unreal.get_default_object(unreal.load_object(None, '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C'))
_anims = _cdo.get_editor_property('ExAnims')
LENS = [('ex%d_%s' % (e, _anims[e].get_name()), unreal.AnimationLibrary.get_sequence_length(_anims[e])) for e in ANIM_SHOT_EX]
LOGEX = ("i = mgr.get_editor_property('CurEx'); a = mgr.get_editor_property('ExAnims'); r = list(mgr.get_editor_property('Routine')); "
         "unreal.log('CLAUDE| PTT ex CurEx %s routine %s ExAnims[CurEx] %s' % (i, r, a[i].get_name() if 0 <= i < len(a) else '?'))")
_pl = [(1.0, 'exec', STOP_RT), (3.0, 'click', (H, 'Btn_TabTraining')), (3.6, 'click', (H, 'Btn_TrainPlay')), (4.4, 'click', (S, 'Btn_StartTraining'))]
if ANIM_SHOT_ADD:
    _pl = [(0.5, 'mcall', ('EnsureRoutine', ()))] + [(0.6 + 0.1 * _k, 'mcall', ('RoutineAdd', (_e,))) for _k, _e in enumerate(ANIM_SHOT_ADD)] + _pl
_pl += [(6.0 + 2.4 * _k, 'mcall', ('SkipExercise', ())) for _k in range(ANIM_SHOT_SKIP)]
_t = 7.0 if not ANIM_SHOT_SKIP else 6.0 + 2.4 * (ANIM_SHOT_SKIP - 1) + 2.8
for _k, (_tag, _ln) in enumerate(LENS):
    _pl.append((_t, 'exec', HIDE_HUD))
    _pl.append((_t + 0.05, 'exec', LOGEX))
    _tt = _t + 0.2
    for _j, _f in enumerate(ANIM_SHOT_FR):
        _pl.append((_tt, 'exec', "c = bun.skeletal_mesh_component; c.set_position(%.3f, False); c.set_play_rate(0.0)" % (_ln * _f)))
        _pl.append((_tt + 0.35, 'exec', HIDE_HUD))
        _pl.append((_tt + 0.6, 'shot', '%s_%d' % (_tag, _j)))
        _tt += 1.5
    _pl.append((_tt, 'exec', "bun.skeletal_mesh_component.set_play_rate(1.0)"))
    if _k < len(LENS) - 1:
        _pl.append((_tt + 0.1, 'mcall', ('SkipExercise', ())))
        _t = _tt + 2.8
    else:
        _pl.append((_tt + 0.3, 'end', None))
unreal.log('CLAUDE| PTT anim shots %s' % [(t, round(l, 2)) for t, l in LENS])
TRAIN_PRE = False; TRAIN_POST = False; PLAN_NAME = 'full'; PLAN_OVERRIDE = _pl
exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_train_test.py', encoding='utf-8').read())
