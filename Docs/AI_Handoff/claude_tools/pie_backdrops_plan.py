# pie_backdrops_plan.py - one Play through every home map backdrop (2026-11-25, HANDOFF 19-6). L_Home open, not in Play.
# Plan for pie_train_test.py (PLAN_OVERRIDE): home (story tab) -> home 훈련소 tab -> 훈련소 설정 -> training (HUD x2, then the HUD hidden
# x2 = the 3D bunny on the picture) -> 4 x SkipExercise (the N key) -> 훈련 완료 -> 홈 화면으로 -> 라커룸. The webcam Python is stopped
# first (STOP_RT), so no real moves and no webcam picture. The finished routine writes a record -> keep save_guard around it.
#  1. py SAVE_GUARD='backup'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/save_guard.py',encoding='utf-8').read()); TRAIN_PRE=True; TRAIN_POST=False; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_train_test.py',encoding='utf-8').read())
#  2. StartPIE (EditorAppToolset), then
#     py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_backdrops_plan.py',encoding='utf-8').read()); TRAIN_PRE=False; TRAIN_POST=False; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_train_test.py',encoding='utf-8').read())
#  3. about 35 s later the log says 'PTT stop done expects 0 fails 0 new shots 9' -> StopPIE, then
#     py TRAIN_PRE=False; TRAIN_POST=True; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_train_test.py',encoding='utf-8').read()); SAVE_GUARD='restore'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/save_guard.py',encoding='utf-8').read())
# Pictures: Saved/Screenshots/WindowsEditor, 9 in this order: bg_home, bg_home_tr, bg_setup, bg_train_1, bg_train_2, bg_bare_1,
# bg_bare_2, bg_done, bg_locker. The Play view is about (4, 136)-(1530, 996) of each (resize to 1672x941 = mockup pixels).
# The training HUD shots (bg_train_*) include the 내 자세 보기 panel: cover it, at (1260, 341)-(1624, 824) in 1672x941, before
# the pictures go to anyone. Needs the editor window on screen (shots are skipped while it is minimized).
_BH, _BS = 'WBP_Home', 'WBP_TrainingSetup'
PLAN_NAME = 'backdrops'
PLAN_OVERRIDE = [(1.0, 'exec', 'exec(STOP_RT)'), (2.2, 'shot', 'bg_home'), (3.0, 'click', (_BH, 'Btn_TabTraining')), (3.35, 'shot', 'bg_home_tr'),
                 (3.6, 'click', (_BH, 'Btn_TrainPlay')), (4.15, 'shot', 'bg_setup'), (4.4, 'click', (_BS, 'Btn_StartTraining')),
                 (12.6, 'shot', 'bg_train_1'), (13.1, 'shot', 'bg_train_2'), (13.9, 'exec', 'exec(HIDE_HUD)'),
                 (14.1, 'shot', 'bg_bare_1'), (14.5, 'shot', 'bg_bare_2'),
                 (15.6, 'mcall', ('SkipExercise', ())), (18.0, 'mcall', ('SkipExercise', ())), (20.4, 'mcall', ('SkipExercise', ())),
                 (22.8, 'mcall', ('SkipExercise', ())), (27.8, 'shot', 'bg_done'), (28.0, 'click', ('WBP_TrainComplete', 'Btn_Home')),
                 (29.8, 'click', (_BH, 'Btn_Locker')), (31.0, 'shot', 'bg_locker'), (31.3, 'end', None)]
unreal.log('CLAUDE| PTT backdrops plan %d steps' % len(PLAN_OVERRIDE))
