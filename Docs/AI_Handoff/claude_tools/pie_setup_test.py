# pie_setup_test.py - Play test of the new training setup on L_Home (mockups n04 / n05, 2026-11-24, HANDOFF 18-5)
# Before Play (editor, not in Play):
#   py SETUP_PRE=True; SETUP_POST=False; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_setup_test.py',encoding='utf-8').read())
#   -> editor CPU throttling off (EditorPerformanceSettings), so the test runs at full speed with the editor in the background
# Then StartPIE (L_Home open) and:
#   py SETUP_PRE=False; SETUP_POST=False; SETUP_PLAN=None; PLAN_OVERRIDE=None; exec(open(r'...같은 경로...',encoding='utf-8').read())
#   (🆕 12/07: SETUP_PLAN='moves' = the boss-moves rows 5 / 6, see below; set SETUP_PLAN on every run, the console keeps it)
#   (🆕 12/15: SETUP_PLAN='nosidelunge' = 사이드 런지 taken out, 5 add rows. 'moves' is the 12/07 list and now fails on purpose)
#   (🆕 12/15 오후 4: SETUP_PLAN='order' = 추천 루틴 [0, 1, 3, 6] + 6 add rows with 오블리크 (HANDOFF 70); 'nosidelunge' now fails)
#   default PLAN: home -> 훈련소 tab -> 플레이하기 (setup, closed = n04) -> + 운동 추가 (open = n05) -> hover the first add row ->
#   add 와이드 스쿼트 (5 rows, list scrolls) -> add 점프 스쿼트 (6 = full note) -> add 스쿼트 (refused) -> − on a fixed row (nothing) ->
#   − on 와이드 스쿼트 -> ≡ on the last row (moves up) -> ≡ on row 0 (nothing) -> close the panel -> ← 훈련소 (home, 훈련소 tab) ->
#   플레이하기 again (the routine stays) -> ▶ 훈련 시작 (HUD) -> 일시정지 (back to the setup)
#   steps: ('shot', name) 'shot showui' (only when the editor window is on screen) / ('click', (widget class, button)) /
#          ('hover', (widget class, button, True|False)) on_hovered / on_unhovered / ('probe', None) / ('end', None)
#   Pictures: Saved/Screenshots/WindowsEditor, result Saved/ClaudeSurvey/setup/pie_setup_test.json, log 'CLAUDE| PST'
# After: StopPIE, py SETUP_PRE=False; SETUP_POST=True; exec(...) -> throttling back on
import unreal, time, json, os, traceback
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
OUTD = ROOT + 'Saved/ClaudeSurvey/setup/'
MGR = '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C'
def _L(*a):
    unreal.log('CLAUDE| PST ' + ' '.join(str(x) for x in a))
try:
    SETUP_PRE
except NameError:
    SETUP_PRE = False
try:
    SETUP_POST
except NameError:
    SETUP_POST = False
def throttle(on):
    s = unreal.find_object(None, '/Script/UnrealEd.Default__EditorPerformanceSettings')
    ok = unreal.ToolsetLibrary.set_object_properties(s, json.dumps({'bThrottleCPUWhenNotForeground': bool(on)}))
    return ok, str(unreal.ToolsetLibrary.get_object_properties(s, ['bThrottleCPUWhenNotForeground']))[:120]
if SETUP_PRE:
    _L('throttle', throttle(False))
elif SETUP_POST:
    _L('throttle', throttle(True))
else:
    os.makedirs(OUTD, exist_ok=True)
    def shots():
        try:
            return set(f for f in os.listdir(SHOTD) if f.lower().endswith('.png'))
        except Exception:
            return set()
    try:
        PLAN_OVERRIDE
    except NameError:
        PLAN_OVERRIDE = None
    T = {'h': None, 't0': time.time(), 'done': False, 'step': 0, 'log': [], 'before': shots(), 'gi': None, 'exp': [], 'p': {}}
    H, S = 'WBP_Home', 'WBP_TrainingSetup'
    PLAN = [(3.0, 'click', (H, 'Btn_TabTraining')), (3.6, 'click', (H, 'Btn_TrainPlay')), (5.0, 'shot', 'setup_closed'), (5.1, 'probe', None),
            (5.4, 'click', (S, 'Btn_AddExercise')), (5.55, 'probe', None), (6.6, 'shot', 'setup_open'), (6.7, 'probe', None),
            (6.9, 'hover', (S, 'Btn_Ex0', True)), (7.4, 'shot', 'hover_plus'), (7.5, 'hover', (S, 'Btn_Ex0', False)),
            (7.8, 'click', (S, 'Btn_Ex1')), (8.8, 'shot', 'added_5'), (8.9, 'probe', None),
            (9.2, 'click', (S, 'Btn_Ex3')), (10.2, 'shot', 'added_6_full'), (10.3, 'probe', None),
            (10.5, 'click', (S, 'Btn_Ex0')), (10.9, 'probe', None),
            (11.1, 'click', (S, 'Btn_Row0Remove')), (11.5, 'probe', None),
            (11.7, 'click', (S, 'Btn_Row4Remove')), (12.5, 'shot', 'removed_wide'), (12.6, 'probe', None),
            (12.8, 'click', (S, 'Btn_Row4Up')), (13.6, 'shot', 'moved_up'), (13.7, 'probe', None),
            (13.9, 'click', (S, 'Btn_Row0Up')), (14.3, 'probe', None),
            (14.5, 'click', (S, 'Btn_AddExercise')), (15.5, 'shot', 'closed_again'), (15.6, 'probe', None),
            (15.8, 'click', (S, 'Btn_Back')), (17.0, 'shot', 'home_training_tab'), (17.1, 'probe', None),
            (17.3, 'click', (H, 'Btn_TrainPlay')), (18.5, 'shot', 'setup_again'), (18.6, 'probe', None),
            (18.8, 'click', (S, 'Btn_StartTraining')), (20.5, 'shot', 'hud'), (20.6, 'probe', None),
            (20.8, 'click', ('WBP_TrainingHUD', 'Btn_Pause')), (22.3, 'shot', 'paused_back_to_setup'), (22.4, 'probe', None),
            (22.6, 'end', None)]
    # 🆕 (12/07, HANDOFF 40) SETUP_PLAN='moves': + 운동 추가 -> scroll to the end -> rows 5 / 6 (사이드 런지, 크로스 크런치, "10회 × 2",
    #   team pictures) -> add both (routine [0, 1, 2, 3, 5, 6] = full) -> 스쿼트 refused. ('exec', python using ws) / ('expect', (tag, expr on p))
    if globals().get('SETUP_PLAN') == 'moves':
        PLAN = [(3.0, 'click', (H, 'Btn_TabTraining')), (3.6, 'click', (H, 'Btn_TrainPlay')), (5.0, 'probe', None),
                (5.4, 'click', (S, 'Btn_AddExercise')), (6.6, 'exec', "sb = ws.get_editor_property('Btn_Ex0').get_parent()\nwhile not isinstance(sb, unreal.ScrollBox): sb = sb.get_parent()\nsb.scroll_to_end()"),
                (7.0, 'probe', None),
                (7.05, 'expect', ('rows 5 / 6 in the add list', "p['setup']['addrows'][4] == '사이드 런지|10회 × 2|T_UI_Ex_SideLunge' and p['setup']['addrows'][5] == '크로스 크런치|10회 × 2|T_UI_Ex_CrossCrunch'")),
                (7.1, 'expect', ('the list scrolls to the new rows', "p['setup']['exscroll'][1] > 150 and abs(p['setup']['exscroll'][0] - p['setup']['exscroll'][1]) < 2")),
                (7.2, 'shot', 'setup_moves_list'),
                (7.4, 'click', (S, 'Btn_Ex4')), (8.4, 'probe', None),
                (8.45, 'expect', ('사이드 런지 added', "p['mgr']['Routine'] == [0, 1, 2, 3, 5] and p['setup']['rows'][4].startswith('사이드 런지|10회 × 2')")),
                (8.6, 'click', (S, 'Btn_Ex5')), (9.6, 'probe', None),
                (9.65, 'expect', ('크로스 크런치 added, list full', "p['mgr']['Routine'] == [0, 1, 2, 3, 5, 6] and p['setup']['rows'][5].startswith('크로스 크런치|10회 × 2') and p['setup']['FullNote'] != 'COLLAPSED'")),
                (9.7, 'shot', 'setup_moves_added'),
                (9.9, 'click', (S, 'Btn_Ex0')), (10.3, 'probe', None),
                (10.35, 'expect', ('7th refused', "p['mgr']['Routine'] == [0, 1, 2, 3, 5, 6]")),
                (10.5, 'end', None)]
    # 🆕 (12/15 오후, HANDOFF 68) SETUP_PLAN='nosidelunge': 사이드 런지 is out of the add list -> 5 rows (스쿼트 · 와이드 스쿼트 ·
    #   런지 · 점프 스쿼트 · 크로스 크런치), row 4 = 크로스 크런치 (hover + orange, click adds exercise 6), 와이드 스쿼트 fills the
    #   routine, then row 4 is refused
    if globals().get('SETUP_PLAN') == 'nosidelunge':
        PLAN = [(3.0, 'click', (H, 'Btn_TabTraining')), (3.6, 'click', (H, 'Btn_TrainPlay')), (5.0, 'probe', None),
                (5.4, 'click', (S, 'Btn_AddExercise')), (6.6, 'exec', "sb = ws.get_editor_property('Btn_Ex0').get_parent()\nwhile not isinstance(sb, unreal.ScrollBox): sb = sb.get_parent()\nsb.scroll_to_end()"),
                (7.0, 'probe', None),
                (7.05, 'expect', ('add list = 5 rows without 사이드 런지', "[r.split('|')[0] for r in p['setup']['addrows']] == ['스쿼트', '와이드 스쿼트', '런지', '점프 스쿼트', '크로스 크런치', '-'] and not any('사이드' in r or 'SideLunge' in r for r in p['setup']['addrows'])")),
                (7.06, 'expect', ('row 4 = 크로스 크런치 with its picture', "p['setup']['addrows'][4] == '크로스 크런치|10회 × 2|T_UI_Ex_CrossCrunch'")),
                (7.1, 'expect', ('the list reaches its end', "abs(p['setup']['exscroll'][0] - p['setup']['exscroll'][1]) < 2")),
                (7.2, 'shot', 'setup_nosl_list'),
                (7.3, 'hover', (S, 'Btn_Ex4', True)), (7.5, 'probe', None),
                (7.55, 'expect', ('row 4 + turns orange on hover', "p['setup']['plus4'][0] > 0.8 and p['setup']['plus4'][2] < 0.1")),
                (7.6, 'hover', (S, 'Btn_Ex4', False)), (7.7, 'probe', None),
                (7.75, 'expect', ('row 4 + white again', "p['setup']['plus4'] == [1.0, 1.0, 1.0]")),
                (7.8, 'click', (S, 'Btn_Ex4')), (8.8, 'probe', None),
                (8.85, 'expect', ('크로스 크런치 added', "p['mgr']['Routine'] == [0, 1, 2, 3, 6] and p['setup']['rows'][4].startswith('크로스 크런치|10회 × 2')")),
                (9.0, 'shot', 'setup_nosl_added'),
                (9.2, 'click', (S, 'Btn_Ex1')), (10.2, 'probe', None),
                (10.25, 'expect', ('와이드 스쿼트 fills the list', "p['mgr']['Routine'] == [0, 1, 2, 3, 6, 4] and p['setup']['FullNote'] != 'COLLAPSED'")),
                (10.4, 'click', (S, 'Btn_Ex4')), (10.8, 'probe', None),
                (10.85, 'expect', ('7th refused', "p['mgr']['Routine'] == [0, 1, 2, 3, 6, 4]")),
                (11.0, 'end', None)]
    # 🆕 (12/15 오후 4, HANDOFF 70) SETUP_PLAN='order': 추천 루틴 = 스쿼트 · 점프 스쿼트 · 오블리크 · 크로스 크런치 (게임에 나오는 동작),
    #   운동 추가 6줄 = 스쿼트 · 점프 스쿼트 · 오블리크 · 크로스 크런치 · 와이드 스쿼트 · 런지 (오블리크 = 새 그림 T_UI_Ex_Oblique),
    #   row 5 (런지) hover + orange / white, row 2 adds 3 (오블리크), row 5 adds 2 (런지) = 6 rows, the 7th is refused
    #   ('nosidelunge' is the 12/15 오후 2 5-row list and now fails on purpose)
    if globals().get('SETUP_PLAN') == 'order':
        NAMES6 = ['스쿼트', '점프 스쿼트', '오블리크', '크로스 크런치', '와이드 스쿼트', '런지']
        PLAN = [(3.0, 'click', (H, 'Btn_TabTraining')), (3.6, 'click', (H, 'Btn_TrainPlay')), (5.0, 'probe', None),
                (5.05, 'expect', ('base routine = game moves', "p['mgr']['Routine'] == [0, 1, 3, 6] and p['mgr']['Fixed'] == [1, 1, 1, 1]")),
                (5.06, 'expect', ('routine rows', "[r.split('|')[0] for r in p['setup']['rows']] == ['스쿼트', '점프 스쿼트', '오블리크', '크로스 크런치', '-', '-'] and p['setup']['rows'][3].startswith('크로스 크런치|10회 × 2|off')")),
                (5.1, 'shot', 'setup_order_routine'),
                (5.4, 'click', (S, 'Btn_AddExercise')), (6.6, 'probe', None),
                (6.65, 'expect', ('add list = 6 rows, game moves first', "[r.split('|')[0] for r in p['setup']['addrows']] == %r" % NAMES6)),
                (6.66, 'expect', ('oblique row with its picture', "p['setup']['addrows'][2] == '오블리크|10회 × 2|T_UI_Ex_Oblique'")),
                (6.67, 'expect', ('pictures moved with their exercise', "[r.split('|')[2] for r in p['setup']['addrows']] == ['T_UI_Ex_Squat', 'T_UI_Ex_JumpSquat', 'T_UI_Ex_Oblique', 'T_UI_Ex_CrossCrunch', 'T_UI_Ex_WideSquat', 'T_UI_Ex_Lunge']")),
                (6.7, 'shot', 'setup_order_add_top'),
                (6.8, 'exec', "sb = ws.get_editor_property('Btn_Ex0').get_parent()\nwhile not isinstance(sb, unreal.ScrollBox): sb = sb.get_parent()\nsb.scroll_to_end()"),
                (7.2, 'probe', None),
                (7.25, 'expect', ('the list scrolls to row 6 (end > 5 rows 203.8)', "p['setup']['exscroll'][1] > 250 and abs(p['setup']['exscroll'][0] - p['setup']['exscroll'][1]) < 2")),
                (7.3, 'shot', 'setup_order_add_end'),
                (7.4, 'hover', (S, 'Btn_Ex5', True)), (7.6, 'probe', None),
                (7.65, 'expect', ('row 6 + turns orange on hover', "p['setup']['plus5'][0] > 0.8 and p['setup']['plus5'][2] < 0.1")),
                (7.7, 'hover', (S, 'Btn_Ex5', False)), (7.8, 'probe', None),
                (7.85, 'expect', ('row 6 + white again', "p['setup']['plus5'] == [1.0, 1.0, 1.0]")),
                (8.0, 'click', (S, 'Btn_Ex2')), (9.0, 'probe', None),
                (9.05, 'expect', ('오블리크 added', "p['mgr']['Routine'] == [0, 1, 3, 6, 3] and p['setup']['rows'][4].startswith('오블리크|10회 × 2|on')")),
                (9.2, 'click', (S, 'Btn_Ex5')), (10.2, 'probe', None),
                (10.25, 'expect', ('런지 fills the list', "p['mgr']['Routine'] == [0, 1, 3, 6, 3, 2] and p['setup']['FullNote'] != 'COLLAPSED'")),
                (10.3, 'shot', 'setup_order_full'),
                (10.4, 'click', (S, 'Btn_Ex0')), (10.8, 'probe', None),
                (10.85, 'expect', ('7th refused', "p['mgr']['Routine'] == [0, 1, 3, 6, 3, 2]")),
                (11.0, 'end', None)]
    if PLAN_OVERRIDE:
        PLAN = PLAN_OVERRIDE
    def find_widget(cls_name):
        best = None
        for i in range(24):
            o = unreal.find_object(None, '%s.%s_C_%d' % (T['gi'], cls_name, i))
            if o is not None and o.is_in_viewport():
                best = o
        return best
    def V(wd):
        return str(wd.get_visibility()).split('.')[-1][:-4]
    def probe(w):
        out = {}
        mg = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, MGR))
        if mg:
            m = mg[0]
            out['mgr'] = {'Routine': list(m.get_editor_property('Routine')), 'Fixed': [int(b) for b in m.get_editor_property('RoutineFixed')],
                          'Version': m.get_editor_property('RoutineVersion')}
            pc = unreal.GameplayStatics.get_player_controller(w, 0)
            vt = pc.get_view_target() if pc else None
            out['view'] = vt.get_actor_label() if vt else None
        ws = find_widget(S)
        if ws:
            d = {'AddOpen': ws.get_editor_property('AddOpen'), 'SlideT': round(ws.get_editor_property('SlideT'), 3),
                 'Seen': ws.get_editor_property('SeenVersion')}
            rows = []
            for k in range(6):
                g = ws.get_editor_property('Row%d' % k)
                if V(g).startswith('COLL'):
                    rows.append('-'); continue
                rb = ws.get_editor_property('Btn_Row%dRemove' % k)
                ri = ws.get_editor_property('Row%dRemoveIcon' % k)
                rows.append('%s|%s|%s|op%.1f' % (ws.get_editor_property('Row%dName' % k).get_text(), ws.get_editor_property('Row%dCount' % k).get_text(),
                                                  'on' if rb.get_is_enabled() else 'off', ri.get_render_opacity()))
            d['rows'] = rows
            d['FullNote'] = V(ws.get_editor_property('FullNote'))
            ar, es = [], None
            for k in range(6):
                try:
                    b = ws.get_editor_property('Btn_Ex%d' % k)
                except Exception:
                    b = None
                if b is None:
                    ar.append('-'); continue
                # Ex0Name / Ex0Icon ... are not all "Is Variable": read them from the button's content panel
                kids = {c.get_name(): c for c in b.get_child_at(0).get_all_children()}
                ro = kids['Ex%dIcon' % k].get_editor_property('brush').get_editor_property('resource_object')
                ar.append('%s|%s|%s' % (kids['Ex%dName' % k].get_text(), kids['Ex%dCount' % k].get_text(), ro.get_name() if ro else None))
                if es is None:
                    es = b.get_parent()
                    while es is not None and not isinstance(es, unreal.ScrollBox):
                        es = es.get_parent()
            d['addrows'] = ar
            d['exscroll'] = [round(es.get_scroll_offset(), 1), round(es.get_scroll_offset_of_end(), 1)] if es else [0, 0]
            d['AddPanel'] = [V(ws.get_editor_property('AddPanel')), round(ws.get_editor_property('AddPanel').get_render_opacity(), 2)]
            try:
                d['RoutinePanelX'] = round(ws.get_editor_property('RoutinePanel').get_editor_property('render_transform').get_editor_property('translation').x, 1)
            except Exception as ex:
                d['RoutinePanelX'] = 'n/a %s' % str(ex)[:60]
            try:
                d['scroll'] = [round(ws.get_editor_property('RoutineScroll').get_scroll_offset(), 1),
                               round(ws.get_editor_property('RoutineScroll').get_scroll_offset_of_end(), 1),
                               round(ws.get_editor_property('RoutineScroll_Size').get_editor_property('height_override'), 1)]
            except Exception as ex:
                d['scroll'] = 'n/a %s' % str(ex)[:60]
            try:
                d['plus0'] = str(ws.get_editor_property('Ex0Plus').get_editor_property('brush').get_editor_property('tint_color').get_editor_property('specified_color'))[:60]
            except Exception as ex:
                d['plus0'] = 'n/a %s' % str(ex)[:60]
            try:
                c5 = ws.get_editor_property('Ex5Plus').get_editor_property('brush').get_editor_property('tint_color').get_editor_property('specified_color')
                d['plus5'] = [round(c5.r, 3), round(c5.g, 3), round(c5.b, 3)]
            except Exception as ex:
                d['plus5'] = 'n/a %s' % str(ex)[:60]
            try:
                c4 = ws.get_editor_property('Ex4Plus').get_editor_property('brush').get_editor_property('tint_color').get_editor_property('specified_color')
                d['plus4'] = [round(c4.r, 3), round(c4.g, 3), round(c4.b, 3)]
            except Exception as ex:
                d['plus4'] = 'n/a %s' % str(ex)[:60]
            out['setup'] = d
        wh = find_widget(H)
        if wh:
            out['home'] = {'Tab': wh.get_editor_property('Tab'), 'StartTab': wh.get_editor_property('StartTab')}
        out['hud'] = bool(find_widget('WBP_TrainingHUD'))
        return out
    def stop(msg):
        T['done'] = True
        unreal.unregister_slate_post_tick_callback(T['h'])
        new = sorted(shots() - T['before'])
        json.dump({'msg': msg, 'log': T['log'], 'new_shots': new, 'expects': T['exp']}, open(OUTD + 'pie_setup_test.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
        _L('stop', msg, 'new shots', len(new), 'expects pass', sum(1 for e in T['exp'] if e[1] == 'PASS'), 'fail', sum(1 for e in T['exp'] if e[1] == 'FAIL'))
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
                    ok = _safe_shot(w)
                    T['log'].append([round(t, 2), 'shot', arg, ok]); _L('shot', arg, ok)
                elif kind in ('click', 'hover'):
                    wd = find_widget(arg[0])
                    if wd is None:
                        T['log'].append([round(t, 2), 'missing', arg[0]]); _L('missing widget', arg[0]); continue
                    b = wd.get_editor_property(arg[1])
                    if kind == 'click':
                        b.on_clicked.broadcast()
                    elif arg[2]:
                        b.on_hovered.broadcast()
                    else:
                        b.on_unhovered.broadcast()
                    T['log'].append([round(t, 2), kind, arg[0], arg[1], wd.get_name()] + list(arg[2:])); _L(kind, wd.get_name(), arg[1], *arg[2:])
                elif kind == 'probe':
                    p = probe(w)
                    T['p'] = p
                    T['log'].append([round(t, 2), 'probe', p]); _L('probe', json.dumps(p, ensure_ascii=False, default=str)[:1200])
                elif kind == 'exec':
                    ws = find_widget(S)
                    exec(arg, {'unreal': unreal, 'ws': ws, 'w': w, 'find_object': unreal.find_object})
                    T['log'].append([round(t, 2), 'exec', arg])
                elif kind == 'expect':
                    try:
                        ok = bool(eval(arg[1], {'p': T.get('p', {})}))
                    except Exception as ex:
                        ok = False; _L('expect error', arg[0], ex)
                    T['exp'].append([arg[0], 'PASS' if ok else 'FAIL'])
                    T['log'].append([round(t, 2), 'expect', arg[0], ok]); _L('expect', arg[0], 'PASS' if ok else 'FAIL')
                elif kind == 'end':
                    stop('done'); return
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            stop('error')
    T['h'] = unreal.register_slate_post_tick_callback(tick)
    _L('registered')
