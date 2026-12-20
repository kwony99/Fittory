# build_train_record.py - 훈련 완료 · 훈련 기록 · 훈련 보상 (mockups n08 / n09 / n10, 2026-11-24, phase 6, HANDOFF 18-7)
#  Uses bp_build_helpers.py (the graph helpers of build_train_logic.py). Run AFTER build_train_logic.py: this script hooks into
#  graphs that script owns (StartTraining -> MarkStart first, FinishExit = RecordSession + ShowDone) - when build_train_logic.py
#  'mgr' runs again, run this one's 'mgr' again too.
#  steps (P['steps'], default all):
#   'sg'     SG_Training (SaveGame, slot 'Training'): Days (trained day numbers, each once), and one entry per finished training in
#            same-length arrays SessDay / SessStart / SessEnd (minute of the day, PC clock) / SessSec (training seconds, pauses
#            left out) / SessKcal / SessText ("스쿼트 15회 · 점프 스쿼트 10회 · ...")
#   'mgr'    BP_HomeManager:
#            - day number = days since 2000-01-01 (2001..2099): DayNumOf(Y, M, D) = (Y-2000)*365 + (Y-2001)/4 + day of year,
#              weekday (Sunday 0) = (num + 6) % 7; NowInfo() -> Day, Min (minute of the day), Y, M, D
#            - LoadTraining (BeginPlay) / SaveTraining, RoutineSum() -> Kcal (sum reps x ExKcal, floor), Text,
#              AddSession(Day, Start, End, Sec, Kcal, Text) (+ Days AddUnique), UpdateRewards (Days count >= RewardDays[k] ->
#              skin RewardOrder[k] unlocked like the locker's K key, NewSkin = it), RecordSession (finished training),
#              MarkStart (StartMin), AddTestDay (D: a test training on the nearest past day without one), ResetTraining (L too)
#            - FinishExit (3 s after 훈련 끝) = RecordSession ▷ ShowDone; ShowDone event: session off ▷ black fade ▷ HUD away ▷
#              HomeCamDone (DoneCam) ▷ bunny ShowAnim (cheer) + DoneYaw ▷ WBP_TrainComplete ▷ fade in ▷ after the cheer, DoneLoop
#              (only while the view is still DoneCam)
#            - SaveVer +1 on every change of the training save (the popups redraw when it changes)
#   'done'   WBP_TrainComplete graph (after build_home_ui.py with Docs/UI_Source/Training/spec/spec_WBP_TrainComplete.json):
#            Construct: Mgr ▷ widget arrays ▷ Refresh (KcalText = LastKcal, TimeText "06분 20초" from LastSec, NewSkinBand when NewSkin > 0
#            "새 의상 획득! ○○ 스킨", rows = the routine: name, "15회" or "좌 10회 · 우 10회" (oblique), square icon ExIconsSq,
#            scroll content height for max(N, 4) rows); 홈 화면으로 = StopTraining ▷ WBP_Home on the 훈련소 tab
#   'record' WBP_RecordPopup graph (after popup_prep.py + build_home_ui.py with spec_WBP_RecordPopup.json): Construct: Mgr, this
#            month + today picked (NowInfo), widget arrays ▷ Refresh; Tick: SaveVer changed -> Refresh; Refresh: month text, › dim at this
#            month, 42 cells (day, position for 4-5 weeks pitch 71 / 6 weeks 59, future 45 %, picked = orange circle + dark day, dot =
#            trained), week lines, the picked day's records latest first (time "18:40 – 18:48", minutes, text, kcal; 8 slots), sums,
#            "운동 내역 N건", empty text; PickCell(I) (not future), MonthShift(+-1) (not after this month); Btn_X closes
#   'reward' WBP_RewardPopup graph (after popup_prep.py + build_home_ui.py with spec_WBP_RewardPopup.json): Construct: Mgr, widget
#            arrays ▷ Refresh; Tick: SaveVer changed -> Refresh; Refresh: NDays = trained days, K0 = rewards reached (RewardDays ascending),
#            NextRwd = the first not reached; two cards = RewardDays[First], [First + 1] with First = K0 clamped to 0 .. len - 2 (the
#            next two; all reached -> the last two): "N일차 보상", picture PicsGot / PicsBlur [RewardOrder[i]] (clear when reached,
#            blurred when not), lock or "획득 완료"; the week of 7 days from Start = 7 * ((NDays - 1) / 7) + 1: label "N일", stamp
#            (trained), small ring (plain day), big ring + gift (reward day: orange = NextRwd, grey-blue = later), orange line between
#            two trained days; Btn_X closes
#   'setup'  WBP_TrainingSetup (after build_setup2_logic.py 'setup' + build_home_ui.py with spec_WBP_TrainingSetup.json): 선물 / 달력
#            buttons top right -> WBP_RewardPopup / WBP_RecordPopup on top (ZOrder 10), like the training HUD's
#   'level'  L_Home HomeManager instance values (DoneCam = HomeCamDone, DoneYaw, RewardDays, ExKcal, SkinNames, DoneLoop) -> Save Current Level
#   'check'  event graph: each phase 6 node once (ShowDone 1, MarkStart 1, LoadTraining 1, D key 1, ResetTraining on L 1)
#  Not in Play, L_Home open:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_train_record.py',encoding='utf-8').read())
#  Log 'CLAUDE| TRR'
import unreal, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
def L(*a):
    unreal.log('CLAUDE| TRR ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['sg', 'mgr', 'done', 'record', 'reward', 'setup', 'level', 'check'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
SLOT = 'Training'
SG_PATH = HB + '/SG_Training'
SG_CLS = SG_PATH + '.SG_Training_C'
INT_ARRS = ['Days', 'SessDay', 'SessStart', 'SessEnd', 'SessSec', 'SessKcal']
REWARD_DAYS = [3, 7, 14, 21, 28]                     # design 18-1: 요리사 3 · 세일러 7 · 탐험가 14 · 경찰 21 · 겨울 28 (= RewardOrder [1, 4, 2, 3, 5])
EX_KCAL = [0.6, 1.0, 0.5, 0.3, 0.6]                  # kcal a rep: 스쿼트 · 점프 스쿼트 · 런지 · 오블리크 · 와이드 스쿼트 (design 18-7, a game estimate)
SKIN_NAMES = ['기본', '요리사', '탐험가', '경찰', '세일러', '겨울']
DONE_YAW = 66.0                                      # bunny yaw on the 완료 screen (76.4 = facing HomeCamDone; 10° toward the panel)
DONE_LOOP = 'Idle_V3'                               # after the cheer (Boss_Victory_V3, 4.5 s) while the 완료 screen is up
                                                     # (11/24: Boss_FightIdle_V3 looked like a fight, no cheer anim in the set)
TEST_DAY = (1080, 1086, 380)                         # D key test training: 18:00 - 18:06, 6분 20초
DONE_WBP = 'WBP_TrainComplete'
LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

def title(n):
    return str(n.get_node_title()).replace('\n', ' ').replace(' ', '')
def ev_nodes(g, cls):
    return [n for n in BT.find_nodes(g, '') if isinstance(n, cls)]
def calls_named(g, name):
    return [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CallFunction) and title(n) == name]
def exec_in(n):
    return [p for p in pins(n, IN) if is_exec(p)]
def exec_out(n, name='then'):
    for p in pins(n, OUT):
        if is_exec(p) and str(p.get_pin_name()) == name:
            return p
    return None
def splice_out(n):
    # delete an exec node and join its predecessors to its successor
    preds = [q for p in exec_in(n) for q in p.list_connected_pins()]
    o = exec_out(n); succ = o.list_connected_pins()[0] if o is not None and o.list_connected_pins() else None
    BT.delete_node(n)
    if succ is not None:
        for q in preds:
            q.try_create_connection(succ)
def ext(g, obj_pin, var, x, y, tag):
    return pin(get_ext(g, var, obj_pin, x, y, tag), disp(var), True)
def int_param(g, name, out=False):
    fparam(g, name, 'int', out=out)
def str_param(g, name, out=False):
    try:
        fparam(g, name, 'string', out=out)
    except Exception as ex:
        L('string param retry', name, ex); fparam(g, name, 'String', out=out)

def step_sg():
    if EAL.does_asset_exist(SG_PATH):
        sg = unreal.load_asset(SG_PATH); made = False
    else:
        sg = BT.create(HB, 'SG_Training', unreal.SaveGame.static_class()); made = True
    for v in INT_ARRS:
        ensure_var(sg, v, 'int', array=True)
    try:
        ensure_var(sg, 'SessText', 'string', array=True)
    except Exception as ex:
        L('string var retry', ex); ensure_var(sg, 'SessText', 'String', array=True)
    compile_save(sg, SG_PATH)
    L('SG_Training', 'made' if made else 'kept', var_names(sg))

def done_widget_asset():
    path = UIP + '/' + DONE_WBP
    if not EAL.does_asset_exist(path):
        f = unreal.WidgetBlueprintFactory(); f.set_editor_property('parent_class', unreal.UserWidget)
        AT.create_asset(DONE_WBP, UIP, unreal.WidgetBlueprint, f)
        EAL.save_asset(path, only_if_is_dirty=False)
        L(DONE_WBP, 'empty asset made (build_home_ui.py fills it from spec_WBP_TrainComplete.json)')

def step_mgr():
    bp = unreal.load_asset(MGR_PATH)
    sgc = unreal.load_object(None, SG_CLS)
    ensure_var(bp, 'TrainSave', 'obj', sgc)
    for v in ('SaveVer', 'StartMin', 'LastKcal', 'LastSec', 'NewSkin'):
        ensure_var(bp, v, 'int')
    ensure_var(bp, 'RewardDays', 'int', array=True, editable=True)
    ensure_var(bp, 'ExKcal', 'float', array=True, editable=True)
    ensure_var(bp, 'SkinNames', 'text', array=True, editable=True)
    ensure_var(bp, 'DoneCam', 'obj', unreal.CameraActor, editable=True)
    ensure_var(bp, 'DoneYaw', 'float', editable=True)
    ensure_var(bp, 'DoneLoop', 'obj', unreal.AnimSequence, editable=True)
    ensure_var(bp, 'TmpKcal', 'float'); ensure_var(bp, 'TmpText', 'text'); ensure_var(bp, 'TmpChanged', 'bool')
    BT.compile_blueprint(bp)
    done_widget_asset()
    # ---- DayNumOf(Y, M, D) -> Num ----
    g = fgraph(bp, 'DayNumOf', True)
    for nm in ('Y', 'M', 'D'):
        int_param(g, nm)
    int_param(g, 'Num', True)
    en = entry(g); en.set_node_pos(IP(0, 0)); rs = result(g); rs.set_node_pos(IP(1300, 0))
    yp = pin(en, 'Y', True)
    mk = node(g, find_tid(g, 'MakeDateTime', 'Math|DateTime|MakeDateTime'), 300, 250)
    link(yp, None, mk, 'Year'); link(pin(en, 'M', True), None, mk, 'Month'); link(pin(en, 'D', True), None, mk, 'Day')
    doy = node(g, find_tid(g, 'GetDayOfYear', 'Math|DateTime|GetDayOfYear'), 600, 250); link(mk, 'ReturnValue', doy, 'A')
    a = op(g, 'Subtract', yp, None, 300, 500, '2000'); m = op(g, 'Multiply', a, None, 500, 500, '365')
    b = op(g, 'Subtract', yp, None, 300, 650, '2001'); q = op(g, 'Divide', b, None, 500, 650, '4')
    s1 = op(g, 'Add', m, q, 750, 550); s2 = op(g, 'Add', s1, opin(doy, 'ReturnValue'), 1000, 400)
    link(en, 'then', rs, 'execute'); link(s2, None, rs, 'Num')
    BT.compile_blueprint(bp)
    # ---- NowInfo() -> Day, Min, Y, M, D (PC clock) ----
    g = fgraph(bp, 'NowInfo', True)
    for nm in ('Day', 'Min', 'Y', 'M', 'D'):
        int_param(g, nm, True)
    en = entry(g); en.set_node_pos(IP(0, 0)); rs = result(g); rs.set_node_pos(IP(1200, 0))
    nw = node(g, find_tid(g, 'Now', 'Math|DateTime|Now'), 0, 300)
    bk = node(g, find_tid(g, 'BreakDateTime', 'Math|DateTime|BreakDateTime'), 250, 300); link(nw, 'ReturnValue', bk, 'InDateTime')
    dn = CALL(g, en, 'then', 'DayNumOf', 600, 0, Y=pin(bk, 'Year', True), M=pin(bk, 'Month', True), D=pin(bk, 'Day', True))
    mn = op(g, 'Add', op(g, 'Multiply', pin(bk, 'Hour', True), None, 600, 400, '60'), pin(bk, 'Minute', True), 800, 400)
    link(dn, 'then', rs, 'execute'); link(pin(dn, 'Num', True), None, rs, 'Day'); link(mn, None, rs, 'Min')
    link(pin(bk, 'Year', True), None, rs, 'Y'); link(pin(bk, 'Month', True), None, rs, 'M'); link(pin(bk, 'Day', True), None, rs, 'D')
    BT.compile_blueprint(bp)
    # ---- LoadTraining / SaveTraining (slot 'Training') ----
    g = fgraph(bp, 'LoadTraining', True)
    en = entry(g); en.set_node_pos(IP(0, 0))
    ex = node(g, find_tid(g, 'DoesSaveGameExist', 'SaveGame|DoesSaveGameExist'), 160, 200)
    setv(ex, 'SlotName', SLOT); setv(ex, 'UserIndex', '0')
    br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 420, 0)
    if [p for p in pins(ex, IN) if str(p.get_pin_name()) == 'execute']:
        link(en, 'then', ex, 'execute'); link(ex, 'then', br, 'execute')
    else:
        link(en, 'then', br, 'execute')
    link(ex, 'ReturnValue', br, 'Condition')
    lg = node(g, find_tid(g, 'LoadGamefromSlot', 'SaveGame|LoadGamefromSlot'), 680, -150)
    setv(lg, 'SlotName', SLOT); setv(lg, 'UserIndex', '0'); link(br, 'then', lg, 'execute')
    cs = node(g, find_tid(g, 'CastToSG_Training', 'Casting|CastToSG_Training', ['Class']), 1000, -150)
    link(lg, 'then', cs, 'execute'); link(lg, 'ReturnValue', cs, 'Object')
    s1 = SET(g, cs, 'then', 'TrainSave', 1350, -150, val=opin(cs, 'As'))
    cr = node(g, find_tid(g, 'CreateSaveGameObject', 'SaveGame|CreateSaveGameObject'), 1000, 250)
    set_cls(cr, 'SaveGameClass', SG_CLS)
    link(br, 'else', cr, 'execute'); link(cs, 'CastFailed', cr, 'execute')
    c2 = node(g, find_tid(g, 'CastToSG_Training', 'Casting|CastToSG_Training', ['Class']), 1300, 250)
    link(cr, 'then', c2, 'execute'); link(cr, 'ReturnValue', c2, 'Object')
    s2 = SET(g, c2, 'then', 'TrainSave', 1650, 250, val=opin(c2, 'As'))
    v1 = INC(g, s1, 'then', 'SaveVer', 1900, -150); link(s2, 'then', v1, 'execute')
    g = fgraph(bp, 'SaveTraining', True)
    en = entry(g); en.set_node_pos(IP(0, 0))
    sv = G(g, 'TrainSave', 100, 250)
    bv, okp, _ = valid_branch(g, en, 'then', sv, 300, 0)
    sg = node(g, find_tid(g, 'SaveGametoSlot', 'SaveGame|SaveGametoSlot'), 700, 0)
    setv(sg, 'SlotName', SLOT); setv(sg, 'UserIndex', '0')
    link(bv, okp, sg, 'execute'); link(sv, None, sg, 'SaveGameObject')
    BT.compile_blueprint(bp)
    # ---- RoutineSum() -> Kcal, Text ("스쿼트 15회 · 점프 스쿼트 10회 · ...") ----
    g = fgraph(bp, 'RoutineSum', True)
    int_param(g, 'Kcal', True); str_param(g, 'Text', True)
    en = entry(g); en.set_node_pos(IP(0, 0)); rs = result(g); rs.set_node_pos(IP(2600, 600))
    a = SET(g, en, 'then', 'TmpKcal', 250, 0, lit='0.0')
    b = SET(g, a, 'then', 'TmpText', 550, 0)                     # no value = empty text
    fe = node(g, find_tid(g, 'ForEachLoop', 'Utilities|Array|ForEachLoop', ['Break']), 900, 0)
    link(b, 'then', exec_pin(fe), None); link(G(g, 'Routine', 700, 300), None, fe, 'Array')
    exn = pin(fe, 'Array Element', True); ixn = pin(fe, 'Array Index', True)
    reps = AGET(g, 'ExReps', exn, 1200, 300)
    kc = AGET(g, 'ExKcal', exn, 1200, 450)
    mul = op(g, 'Multiply', to_float(g, reps, 1500, 300), kc, 1700, 350)
    s1 = SET(g, fe, 'LoopBody', 'TmpKcal', 1900, 0, val=op(g, 'Add', G(g, 'TmpKcal', 1700, 200), mul, 1850, 250))
    sel = node(g, find_tid(g, 'SelectText', 'Utilities|String|SelectText'), 1900, 600)
    setv(sel, 'A', ' · '); link(op(g, 'Greater(>)', ixn, None, 1700, 650, '0'), None, sel, 'bPickA')
    nm = AGET(g, 'ExNames', exn, 1700, 750)
    ft = fmt_text(g, '{0}{1}{2} {3}회', [G(g, 'TmpText', 1900, 450), opin(sel, 'ReturnValue'), nm, reps], 2150, 500)
    SET(g, s1, 'then', 'TmpText', 2250, 0, val=ft)
    fl = node(g, find_tid(g, 'Floor', 'Math|Float|Floor', ['64']), 2300, 750); link(G(g, 'TmpKcal', 2100, 800), None, fl, 'A')
    ts = node(g, find_tid(g, 'ToString(Text)', 'Utilities|String|ToString(Text)'), 2300, 900); link(G(g, 'TmpText', 2100, 950), None, ts, 'InText')
    link(fe, 'Completed', rs, 'execute'); link(fl, 'ReturnValue', rs, 'Kcal'); link(ts, 'ReturnValue', rs, 'Text')
    BT.compile_blueprint(bp)
    # ---- AddSession(Day, Start, End, Sec, Kcal, Text) ----
    g = fgraph(bp, 'AddSession', True)
    for nm in ('Day', 'Start', 'End', 'Sec', 'Kcal'):
        int_param(g, nm)
    str_param(g, 'Text')
    en = entry(g); en.set_node_pos(IP(0, 0))
    sv = G(g, 'TrainSave', 100, 300)
    bv, okp, _ = valid_branch(g, en, 'then', sv, 300, 0)
    prev, pp, x = bv, okp, 700
    for arr, src in (('SessDay', 'Day'), ('SessStart', 'Start'), ('SessEnd', 'End'), ('SessSec', 'Sec'), ('SessKcal', 'Kcal'), ('SessText', 'Text')):
        ad = arr_fn(g, 'Add', x, 0); link(prev, pp, ad, 'execute')
        link(ext(g, sv, arr, x - 100, 300, 'SGTraining'), None, ad, 'TargetArray'); link(pin(en, src, True), None, ad, 'NewItem')
        prev, pp, x = ad, 'then', x + 350
    au = arr_fn(g, 'AddUnique', x, 0); link(prev, pp, au, 'execute')
    link(ext(g, sv, 'Days', x - 100, 300, 'SGTraining'), None, au, 'TargetArray'); link(pin(en, 'Day', True), None, au, 'NewItem')
    BT.compile_blueprint(bp)
    # ---- UpdateRewards: Days count >= RewardDays[k] and skin RewardOrder[k] still locked -> unlock (like the K key), NewSkin ----
    g = fgraph(bp, 'UpdateRewards', True)
    en = entry(g); en.set_node_pos(IP(0, 0))
    a = SET(g, en, 'then', 'TmpChanged', 250, 0, lit='false')
    fl = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 550, 0)
    link(a, 'then', fl, 'execute'); setv(fl, 'FirstIndex', '0')
    link(op(g, 'Subtract', length(g, G(g, 'RewardDays', 300, 250), 400, 250), None, 450, 300, '1'), None, fl, 'LastIndex')
    k = pin(fl, 'Index', True)
    days = length(g, ext(g, G(g, 'TrainSave', 700, 350), 'Days', 850, 350, 'SGTraining'), 1050, 350)
    need = AGET(g, 'RewardDays', k, 900, 500)
    skin = AGET(g, 'RewardOrder', k, 900, 650)
    got = AGET(g, 'SkinUnlocked', skin, 1150, 650)
    cond = bool_and(g, op(g, 'GreaterEqual(>=)', days, need, 1250, 400), bool_not(g, got, 1400, 650), 1500, 450)
    br = branch(g, fl, 'LoopBody', cond, 1700, 0)
    e1 = arr_fn(g, 'SetArrayElem', 2000, 0); link(br, 'then', e1, 'execute')
    link(G(g, 'SkinUnlocked', 1850, 250), None, e1, 'TargetArray'); link(skin, None, e1, 'Index'); setv(e1, 'Item', 'true'); setv(e1, 'bSizeToFit', 'true')
    e2 = arr_fn(g, 'SetArrayElem', 2350, 0); link(e1, 'then', e2, 'execute')
    link(ext(g, G(g, 'Save', 2150, 300), 'Unlocked', 2250, 300, 'SGLocker'), None, e2, 'TargetArray')
    link(skin, None, e2, 'Index'); setv(e2, 'Item', 'true'); setv(e2, 'bSizeToFit', 'true')
    s3 = SET(g, e2, 'then', 'NewSkin', 2700, 0, val=skin)
    SET(g, s3, 'then', 'TmpChanged', 3000, 0, lit='true')
    b2 = branch(g, fl, 'Completed', G(g, 'TmpChanged', 700, 900), 1000, 900)
    sl = node(g, find_tid(g, 'SaveLocker', 'Class|BFLLocker|SaveLocker'), 1300, 900)
    link(b2, 'then', sl, 'execute'); link(G(g, 'Save', 1150, 1100), None, sl, 'Locker')
    INC(g, sl, 'then', 'SkinsVersion', 1600, 900)
    BT.compile_blueprint(bp)
    # ---- RecordSession: the training just finished -> one record (today, start / end minute, seconds, kcal, text), rewards, save ----
    g = fgraph(bp, 'RecordSession', True)
    en = entry(g); en.set_node_pos(IP(0, 0))
    ni = CALL(g, en, 'then', 'NowInfo', 250, 0)
    rsm = CALL(g, ni, 'then', 'RoutineSum', 550, 0)
    s1 = SET(g, rsm, 'then', 'LastKcal', 850, 0, val=pin(rsm, 'Kcal', True))
    tr = node(g, find_tid(g, 'Truncate', 'Math|Float|Truncate', ['Vector', '64']), 950, 300); link(G(g, 'TrainTime', 800, 350), None, tr, 'A')
    s2 = SET(g, s1, 'then', 'LastSec', 1150, 0, val=opin(tr, 'ReturnValue'))
    s3 = SET(g, s2, 'then', 'NewSkin', 1450, 0, lit='0')
    ad = CALL(g, s3, 'then', 'AddSession', 1750, 0, Day=pin(ni, 'Day', True), Start=G(g, 'StartMin', 1550, 350), End=pin(ni, 'Min', True),
              Sec=G(g, 'LastSec', 1550, 450), Kcal=G(g, 'LastKcal', 1550, 550), Text=pin(rsm, 'Text', True))
    ur = CALL(g, ad, 'then', 'UpdateRewards', 2100, 0)
    st = CALL(g, ur, 'then', 'SaveTraining', 2400, 0)
    INC(g, st, 'then', 'SaveVer', 2700, 0)
    # ---- MarkStart (StartTraining): the start minute ----
    g = fgraph(bp, 'MarkStart', True)
    en = entry(g); en.set_node_pos(IP(0, 0))
    ni = CALL(g, en, 'then', 'NowInfo', 250, 0)
    SET(g, ni, 'then', 'StartMin', 550, 0, val=pin(ni, 'Min', True))
    BT.compile_blueprint(bp)
    # ---- AddTestDay (D): a test training on the nearest past day without one -> +1 trained day ----
    g = fgraph(bp, 'AddTestDay', True)
    en = entry(g); en.set_node_pos(IP(0, 0))
    er = CALL(g, en, 'then', 'EnsureRoutine', 100, -200)          # on the home screen the routine can still be empty (11/24 test: 0 kcal, no text)
    ni = CALL(g, er, 'then', 'NowInfo', 250, 0)
    rsm = CALL(g, ni, 'then', 'RoutineSum', 550, 0)
    s0 = SET(g, rsm, 'then', 'NewSkin', 850, 0, lit='0')
    fl = node(g, find_tid(g, 'ForLoopwithBreak', 'Utilities|FlowControl|ForLoopwithBreak'), 1150, 0)
    link(s0, 'then', exec_pin(fl), None); setv(fl, 'FirstIndex', '1'); setv(fl, 'LastIndex', '3650')
    d = op(g, 'Subtract', pin(ni, 'Day', True), pin(fl, 'Index', True), 1300, 350)
    sv = G(g, 'TrainSave', 1200, 500)
    ci = arr_fn(g, 'ContainsItem', 1500, 400); link(ext(g, sv, 'Days', 1350, 500, 'SGTraining'), None, ci, 'TargetArray'); link(d, None, ci, 'ItemToFind')
    br = branch(g, fl, 'LoopBody', opin(ci, 'ReturnValue'), 1750, 0)
    ad = CALL(g, br, 'else', 'AddSession', 2050, 200, Day=d, Start=str(TEST_DAY[0]), End=str(TEST_DAY[1]), Sec=str(TEST_DAY[2]),
              Kcal=pin(rsm, 'Kcal', True), Text=pin(rsm, 'Text', True))
    link(ad, 'then', fl, 'Break')
    ur = CALL(g, fl, 'Completed', 'UpdateRewards', 1500, 900)
    st = CALL(g, ur, 'then', 'SaveTraining', 1800, 900)
    vi = INC(g, st, 'then', 'SaveVer', 2100, 900)
    print_text(g, vi, 'then', '테스트 (D): 훈련한 날 +1 (모두 {0}일)', length(g, ext(g, G(g, 'TrainSave', 2200, 1150), 'Days', 2350, 1150, 'SGTraining'), 2550, 1150), 2700, 900)
    # ---- ResetTraining (L, with RelockSkins): no records, 0 days ----
    g = fgraph(bp, 'ResetTraining', True)
    en = entry(g); en.set_node_pos(IP(0, 0))
    sv = G(g, 'TrainSave', 100, 300)
    bv, okp, _ = valid_branch(g, en, 'then', sv, 300, 0)
    prev, pp, x = bv, okp, 700
    for arr in INT_ARRS + ['SessText']:
        cl = arr_fn(g, 'Clear', x, 0); link(prev, pp, cl, 'execute'); link(ext(g, sv, arr, x - 100, 300, 'SGTraining'), None, cl, 'TargetArray')
        prev, pp, x = cl, 'then', x + 300
    st = CALL(g, prev, pp, 'SaveTraining', x, 0)
    s0 = SET(g, st, 'then', 'NewSkin', x + 300, 0, lit='0')
    vi = INC(g, s0, 'then', 'SaveVer', x + 600, 0)
    print_text(g, vi, 'then', '테스트 (L): 훈련 기록 · 훈련한 날 처음으로', None, x + 1000, 0)
    BT.compile_blueprint(bp)
    # ---- event graph: ShowDone, hooks (StartTraining -> MarkStart, BeginPlay -> LoadTraining, L -> ResetTraining), D key ----
    g = BT.get_graph(bp, 'EventGraph')
    BT.add_event(bp, 'ShowDone')
    sd = [n for n in ev_nodes(g, unreal.K2Node_CustomEvent) if title(n).startswith('ShowDone')]
    if len(sd) != 1:
        raise RuntimeError('ShowDone events: %d' % len(sd))
    ev = sd[0]
    for n in owned_nodes(ev):
        BT.delete_node(n)
    st_ev = [n for n in ev_nodes(g, unreal.K2Node_CustomEvent) if title(n).startswith('StartTraining')][0]
    sx, sy = node_xy(st_ev)
    ev.set_node_pos(IP(sx, sy + 1400)); ex_, ey = sx, sy + 1400
    prev, x = ev, ex_ + 300
    for v, lit in (('TrainOn', 'false'), ('TrainPaused', 'false'), ('CalibWait', 'false'), ('TrainSwitching', 'false')):
        prev = SET(g, prev, 'then', v, x, ey, lit=lit); x += 280
    d = dilation(g, prev, 'then', 1.0, x, ey); x += 500
    vi = INC(g, d, 'then', 'TrainVersion', x, ey); x += 600
    f1 = fade(g, vi, 'then', 0.0, 1.0, 0.18, True, x, ey); x += 600
    dl = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay', ['Until']), x, ey); link(f1, 'then', dl, 'execute'); setv(dl, 'Duration', '0.18'); x += 300
    th = G(g, 'TrainHud', x, ey + 300)
    bvv, okp, nop = valid_branch(g, dl, 'then', th, x, ey); x += 400
    rf = node(g, find_tid(g, 'RemovefromParent', 'Widget|RemovefromParent'), x, ey - 150); link(bvv, okp, rf, 'execute'); link(th, None, rf, 'self'); x += 300
    pc = node(g, find_tid(g, 'GetPlayerController', 'Game|GetPlayerController'), x, ey + 250)
    vt = node(g, find_tid(g, 'SetViewTargetwithBlend', 'SetViewTargetwithBlend'), x + 200, ey)
    link(rf, 'then', vt, 'execute'); link(bvv, nop, vt, 'execute')
    link(pc, 'ReturnValue', vt, 'self'); link(G(g, 'DoneCam', x, ey + 400), None, vt, 'NewViewTarget'); setv(vt, 'BlendTime', '0.0'); x += 600
    pa = play_anim(g, vt, 'then', G(g, 'ShowAnim', x, ey + 600), x, ey, loop=False); x += 900
    sty = SET(g, pa, 'then', 'TurnYaw', x, ey, val=G(g, 'DoneYaw', x - 100, ey + 220)); x += 300
    mr = node(g, find_tid(g, 'MakeRotator', 'Math|Rotator|MakeRotator'), x, ey + 320); link(sty, 'Output_Get', mr, 'Yaw')
    sr = node(g, find_tid(g, 'SetActorRotation', 'Transformation|SetActorRotation'), x + 200, ey)
    link(sty, 'then', sr, 'execute'); link(G(g, 'Bunny', x, ey + 220), None, sr, 'self'); link(mr, 'ReturnValue', sr, 'NewRotation'); x += 600
    cw = node(g, find_tid(g, 'CreateWidget', 'UserInterface|CreateWidget'), x, ey)
    set_cls(cw, 'Class', UIP + '/%s.%s_C' % (DONE_WBP, DONE_WBP))
    link(sr, 'then', cw, 'execute'); link(pc, 'ReturnValue', cw, 'OwningPlayer'); x += 400
    av = node(g, find_tid(g, 'AddtoViewport', 'UserInterface|Viewport|AddtoViewport'), x, ey); link(cw, 'then', av, 'execute'); link(cw, 'ReturnValue', av, 'self'); x += 300
    f2 = fade(g, av, 'then', 1.0, 0.0, 0.3, False, x, ey); x += 600
    gl = node(g, find_tid(g, 'GetPlayLength', 'GetPlayLength', ctx=G(g, 'ShowAnim', x, ey + 500)), x, ey + 400)
    link(G(g, 'ShowAnim', x - 200, ey + 450), None, gl, 'self')
    d2 = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay', ['Until']), x + 200, ey); link(f2, 'then', d2, 'execute'); link(gl, 'ReturnValue', d2, 'Duration'); x += 500
    gvt = node(g, find_tid(g, 'GetViewTarget', 'Pawn|GetViewTarget'), x, ey + 300)      # Controller GetViewTarget; link(pc, 'ReturnValue', gvt, 'self')
    still = op(g, 'Equal(==)', opin(gvt, 'ReturnValue'), G(g, 'DoneCam', x, ey + 450), x + 250, ey + 350)
    b3 = branch(g, d2, 'then', still, x + 400, ey); x += 700
    play_anim(g, b3, 'then', G(g, 'DoneLoop', x, ey + 600), x, ey, loop=True)
    BT.compile_blueprint(bp)
    gsp = pin(gvt, 'self')
    if not gsp.list_connected_pins():                  # 11/24: this link was gone after the build once (cause not found) -> relink
        L('GetViewTarget target was unlinked -> relinked', opin(pc, 'ReturnValue').try_create_connection(gsp))
        BT.compile_blueprint(bp)
    # FinishExit = RecordSession ▷ ShowDone (it was StopTraining + 훈련소 설정 in phase 5)
    fg = fgraph(bp, 'FinishExit', True)
    en = entry(fg); en.set_node_pos(IP(0, 0))
    rc = CALL(fg, en, 'then', 'RecordSession', 300, 0)
    CALL(fg, rc, 'then', 'ShowDone', 650, 0)
    # StartTraining ▷ MarkStart ▷ (the phase 5 chain)
    for n in calls_named(g, 'MarkStart'):
        splice_out(n)
    first = exec_out(st_ev).list_connected_pins()
    ms = node(g, find_tid(g, 'MarkStart', 'CallFunction|MarkStart'), sx + 150, sy - 220)
    link(st_ev, 'then', ms, 'execute')
    if first:
        link(ms, 'then', first[0], None)
    # BeginPlay tail ▷ LoadTraining
    for n in calls_named(g, 'LoadTraining'):
        splice_out(n)
    bpev = [n for n in BT.find_nodes(g, '') if str(n.get_node_title()).replace('\n', ' ').startswith('Event BeginPlay')][0]
    tail = exec_tail(bpev); tx, ty = node_xy(tail)
    CALL(g, tail, 'then', 'LoadTraining', tx + 400, ty)
    # L ▷ RelockSkins ▷ ResetTraining
    for n in calls_named(g, 'ResetTraining'):
        splice_out(n)
    lk = [n for n in ev_nodes(g, unreal.K2Node_InputKey) if str(n.get_node_title()).strip() == 'L']
    if len(lk) != 1:
        raise RuntimeError('L key nodes: %d' % len(lk))
    lp = exec_out(lk[0], 'Pressed').list_connected_pins()
    lt = exec_tail(lp[0].get_owning_node()) if lp else lk[0]
    lx, ly = node_xy(lt)
    CALL(g, lt, 'then' if lp else 'Pressed', 'ResetTraining', lx + 400, ly)
    # D ▷ AddTestDay
    for n in [n for n in ev_nodes(g, unreal.K2Node_InputKey) if str(n.get_node_title()).strip() == 'D']:
        for m in owned_nodes(n):
            BT.delete_node(m)
        BT.delete_node(n)
    kx, ky = node_xy(lk[0])
    dk = node(g, 'Input|KeyboardEvents|D', kx, ky + 260)
    CALL(g, dk, 'Pressed', 'AddTestDay', kx + 300, ky + 260)
    L('orphans removed', drop_orphans(g))
    BT.compile_blueprint(bp)
    # ---- defaults ----
    set_defaults()
    cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
    L('BP_HomeManager done', 'RewardDays', list(cdo.get_editor_property('RewardDays')), 'ExKcal', [round(v, 2) for v in cdo.get_editor_property('ExKcal')],
      'SkinNames', [str(t) for t in cdo.get_editor_property('SkinNames')], 'DoneYaw', cdo.get_editor_property('DoneYaw'),
      'DoneLoop', cdo.get_editor_property('DoneLoop').get_name() if cdo.get_editor_property('DoneLoop') else None,
      'graph nodes', len(list(BT.find_nodes(g, ''))))

def set_defaults():
    # BP defaults of the phase 6 values (also run by 'level', so a value change needs no 'mgr' rebuild)
    bp = unreal.load_asset(MGR_PATH)
    cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
    cdo.set_editor_property('RewardDays', REWARD_DAYS)
    cdo.set_editor_property('ExKcal', EX_KCAL)
    cdo.set_editor_property('SkinNames', [unreal.Text(t) for t in SKIN_NAMES])
    cdo.set_editor_property('DoneYaw', DONE_YAW)
    cdo.set_editor_property('DoneLoop', unreal.load_asset(ANIMP + DONE_LOOP))
    compile_save(bp, MGR_PATH)
def step_level():
    set_defaults()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_name() != 'L_Home':
        raise RuntimeError('open L_Home first (now %s)' % world.get_name())
    ms = [a for a in EAS.get_all_level_actors() if a.get_class().get_name() == 'BP_HomeManager_C']
    cams = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == 'HomeCamDone']
    if len(ms) != 1 or len(cams) != 1:
        raise RuntimeError('managers %d, HomeCamDone %d (run done_backdrop.py first)' % (len(ms), len(cams)))
    m = ms[0]
    m.set_editor_property('DoneCam', cams[0])
    m.set_editor_property('DoneYaw', DONE_YAW)
    m.set_editor_property('RewardDays', REWARD_DAYS)
    m.set_editor_property('ExKcal', EX_KCAL)
    m.set_editor_property('SkinNames', [unreal.Text(t) for t in SKIN_NAMES])
    m.set_editor_property('DoneLoop', unreal.load_asset(ANIMP + DONE_LOOP))
    L('instance', 'DoneCam', m.get_editor_property('DoneCam').get_actor_label(), 'DoneYaw', m.get_editor_property('DoneYaw'),
      'RewardDays', list(m.get_editor_property('RewardDays')), 'ExKcal', [round(v, 2) for v in m.get_editor_property('ExKcal')],
      'SkinNames', len(m.get_editor_property('SkinNames')))
    L('save level', LS.save_current_level())

def step_check():
    bp = unreal.load_asset(MGR_PATH)
    g = BT.get_graph(bp, 'EventGraph')
    res = {'ShowDone': len([n for n in ev_nodes(g, unreal.K2Node_CustomEvent) if title(n).startswith('ShowDone')]),
           'MarkStart': len(calls_named(g, 'MarkStart')), 'LoadTraining': len(calls_named(g, 'LoadTraining')),
           'ResetTraining': len(calls_named(g, 'ResetTraining')), 'AddTestDay': len(calls_named(g, 'AddTestDay')),
           'D key': len([n for n in ev_nodes(g, unreal.K2Node_InputKey) if str(n.get_node_title()).strip() == 'D']),
           'L key': len([n for n in ev_nodes(g, unreal.K2Node_InputKey) if str(n.get_node_title()).strip() == 'L'])}
    fe = BT.get_graph(bp, 'FinishExit')
    res['FinishExit calls'] = sorted(title(n) for n in BT.find_nodes(fe, '') if isinstance(n, unreal.K2Node_CallFunction))
    BT.compile_blueprint(bp)
    res['status'] = str(bp.get_editor_property('status'))
    ok = all(v == 1 for k, v in res.items() if k not in ('FinishExit calls', 'status')) and res['FinishExit calls'] == ['RecordSession', 'ShowDone'] \
        and 'ERROR' not in res['status'].upper()
    L('CHECK', 'PASS' if ok else 'FAIL', res)

# ---------------- WBP_TrainComplete graph ('done') ----------------
DONE_PATH = UIP + '/' + DONE_WBP
DONE_ARRS = [('RowGroups', 'CanvasPanel', 'Row%d'), ('RowNames', 'TextBlock', 'Row%dName'), ('RowCounts', 'TextBlock', 'Row%dCount'),
             ('RowIcons', 'Image', 'Row%dIcon')]
EXSQ = ['T_UI_ExSq_Squat', 'T_UI_ExSq_JumpSquat', 'T_UI_ExSq_Lunge', 'T_UI_ExSq_Oblique', 'T_UI_ExSq_WideSquat']   # = exercise ids 0..4
SU = 1920.0 / 1672.0                                 # mockup px -> UMG units
ROW_P, ROW_H = 77.67, 71.0                           # spec_training_done.py rows
def text2(g, ipin, x, y):
    # an int as text with at least 2 digits ("06")
    n = node(g, find_tid(g, 'ToText(Integer)', 'Utilities|Text|ToText(Integer)'), x, y)
    link(ipin, None, n, 'Value'); setv(n, 'MinimumIntegralDigits', '2'); setv(n, 'bUseGrouping', 'false')
    return opin(n, 'ReturnValue')
def imod(g, a, b, x, y):
    n = node(g, find_tid(g, '%(Integer)', 'Math|Integer|%(Integer)'), x, y); link(a, None, n, 'A'); setv(n, 'B', str(b))
    return opin(n, 'ReturnValue')
def widget_arrays(w, g, prev, prevpin, arrs, count, x, y):
    # Make Array of the numbered widgets -> member arrays (one after another)
    for arr, _, f in arrs:
        mk = node(g, find_tid(g, 'MakeArray', 'Utilities|Array|MakeArray'), x, y + 300)
        for _ in range(count - 1):
            BT.add_node_pin(mk)
        for j in range(count):
            link(WV(g, f % j, x - 240, y + 300 + j * 90), None, mk, '[%d]' % j)
        prev = SET(g, prev, prevpin, arr, x + 220, y, val=opin(mk, 'Array')); prevpin = 'then'; x += 560
    return prev, x
def step_done():
    w = unreal.load_asset(DONE_PATH)
    mgrc = unreal.load_object(None, MGR_CLS)
    ensure_var(w, 'Mgr', 'obj', mgrc)
    ensure_var(w, 'ExIconsSq', 'obj', unreal.Texture2D, array=True, editable=True)
    for nm, cls, _ in DONE_ARRS:
        ensure_var(w, nm, 'obj', getattr(unreal, cls), array=True)
    clear_graph(BT.get_graph(w, 'EventGraph'))
    clear_graph(BT.add_function_graph(w, 'Refresh'), keep_entry=True)
    BT.compile_blueprint(w)
    refresh_types(w)
    # ---- Refresh: kcal, time, new skin band, rows of the routine, scroll height ----
    g = fgraph(w, 'Refresh', False); en = entry(g); en.set_node_pos(IP(0, 0))
    iv, okp, _ = valid_branch(g, en, 'then', WV(g, 'Mgr', 0, 300), 300, 0)
    def M(var, x, y):
        return MV(g, WV(g, 'Mgr', x - 200, y), var, x, y)
    t1 = set_text(g, iv, okp, WV(g, 'KcalText', 700, 250), int_text(g, M('LastKcal', 700, 400), 900, 400), 1000, 0)
    sec = M('LastSec', 1100, 400)
    tt = fmt_text(g, '{0}분 {1}초', [text2(g, op(g, 'Divide', sec, None, 1300, 400, '60'), 1500, 400), text2(g, imod(g, sec, 60, 1300, 550), 1500, 550)], 1700, 450)
    t2 = set_text(g, t1, 'then', WV(g, 'TimeText', 1700, 250), tt, 1900, 0)
    ns = M('NewSkin', 2000, 400)
    t3 = set_vis(g, t2, 'then', WV(g, 'NewSkinBand', 2100, 250), 2300, 0, cond=op(g, 'Greater(>)', ns, None, 2200, 450, '0'))
    sn = arr_item(g, get_ext(g, 'SkinNames', WV(g, 'Mgr', 2300, 600), 2500, 600, 'BPHomeManager'), 'SkinNames', ns, 2700, 600)
    t4 = set_text(g, t3, 'then', WV(g, 'NewSkinText', 2700, 250), fmt_text(g, '새 의상 획득! {0} 스킨', [sn], 2900, 450), 3000, 0)
    fl = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 3400, 0)
    link(t4, 'then', fl, 'execute'); setv(fl, 'FirstIndex', '0'); setv(fl, 'LastIndex', '5')
    k = opin(fl, 'Index'); X0 = 3800
    n_pin = length(g, M('Routine', X0 - 200, 900), X0, 900)
    inr = op(g, 'Less(<)', k, n_pin, X0 + 220, 860)
    def A(arr, x, y):
        return arr_item(g, get_self(g, arr, x, y), arr, k, x + 220, y)
    def EX(x, y):
        return arr_item(g, get_ext(g, 'Routine', WV(g, 'Mgr', x - 200, y), x, y, 'BPHomeManager'), 'Routine', k, x + 220, y)
    def MA(arr, ex_pin, x, y):
        return arr_item(g, get_ext(g, arr, WV(g, 'Mgr', x - 200, y), x, y, 'BPHomeManager'), arr, ex_pin, x + 220, y)
    a1 = set_vis(g, fl, 'LoopBody', A('RowGroups', X0, 260), X0 + 200, 0, cond=inr)
    b0 = branch(g, a1, 'then', inr, X0 + 600, 0)
    X1 = X0 + 1000
    c1 = set_text(g, b0, 'then', A('RowNames', X1, 260), MA('ExNames', EX(X1 - 100, 700), X1 + 200, 500), X1 + 400, 0)
    reps = MA('ExReps', EX(X1 + 300, 900), X1 + 600, 900)
    obl = fmt_text(g, '좌 {0}회 · 우 {0}회', [op(g, 'Divide', reps, None, X1 + 900, 1000, '2')], X1 + 1100, 1000)
    one = fmt_text(g, '{0}회', [reps], X1 + 1100, 1150)
    sel = node(g, find_tid(g, 'SelectText', 'Utilities|String|SelectText'), X1 + 1350, 900)
    link(obl, None, sel, 'A'); link(one, None, sel, 'B')
    link(op(g, 'Equal(==)', MA('ExKinds', EX(X1 + 900, 1300), X1 + 1150, 1300), None, X1 + 1350, 1300, '3'), None, sel, 'bPickA')
    c2 = set_text(g, c1, 'then', A('RowCounts', X1 + 1300, 260), opin(sel, 'ReturnValue'), X1 + 1600, 0)
    ri = A('RowIcons', X1 + 1700, 260)
    sq = arr_item(g, get_self(g, 'ExIconsSq', X1 + 1700, 500), 'ExIconsSq', EX(X1 + 1600, 700), X1 + 1920, 500)
    c3 = node(g, find_tid(g, 'SetBrushResourceObject', 'Appearance|SetBrushResourceObject', ctx=ri), X1 + 2100, 0)
    link(c2, 'then', c3, 'execute'); link(ri, None, c3, 'self'); link(sq, None, c3, 'ResourceObject')
    # scroll content height for max(N, 4) rows (the bar shows from 5 rows)
    nn = node(g, find_tid(g, 'Max(Integer)', 'Math|Integer|Max(Integer)'), 3600, 1500); link(length(g, M('Routine', 3300, 1500), 3450, 1500), None, nn, 'A'); setv(nn, 'B', '4')
    hval = op(g, 'Add', op(g, 'Multiply', to_float(g, opin(nn, 'ReturnValue'), 3800, 1500), None, 4000, 1500, '%.4f' % (ROW_P * SU)), None, 4200, 1500,
              '%.4f' % ((ROW_H - ROW_P + 1.0) * SU))      # 4 rows = 3 px shorter than the box: no bar (11/24: +4 showed it)
    szw = WV(g, 'RowScroll_Size', 4200, 1350)
    ho = node(g, find_tid(g, 'SetHeightOverride', 'SetHeightOverride', ctx=szw), 4500, 1300)
    link(fl, 'Completed', ho, 'execute'); link(szw, None, ho, 'self'); link(hval, None, apin(ho, ['InHeightOverride', 'HeightOverride']), None)
    BT.compile_blueprint(w)
    # ---- event graph: Construct (manager, widget arrays, Refresh), 홈 화면으로 ----
    g = BT.get_graph(w, 'EventGraph')
    cst = node(g, find_tid(g, 'EventConstruct', 'UserInterface|EventConstruct', ['Pre']), 0, 0)
    ga = node(g, find_tid(g, 'GetActorOfClass', 'GetActorOfClass'), 260, 0); set_cls(ga, 'ActorClass', MGR_CLS); link(cst, 'then', ga, 'execute')
    sm = SET(g, ga, 'then', 'Mgr', 600, 0, val=opin(ga, 'ReturnValue'))
    prev, x = widget_arrays(w, g, sm, 'then', DONE_ARRS, 6, 1100, 0)
    CALL(g, prev, 'then', 'Refresh', x + 200, 0)
    e = bind_event(w, g, 'Btn_Home', 'OnClicked', 0, 1200)
    c = call(g, 'StopTraining', 'BPHomeManager', 400, 1200); link(e, 'then', c, 'execute'); link(WV(g, 'Mgr', 200, 1400), None, c, 'self')
    hud_screen(g, c, 'then', 'WBP_Home', 800, 1200, start_tab=1, remove_self=True)
    BT.compile_blueprint(w)
    cdo = unreal.get_default_object(unreal.load_object(None, DONE_PATH + '.' + DONE_WBP + '_C'))
    cdo.set_editor_property('ExIconsSq', [unreal.load_asset(UIP + '/Textures/' + t) for t in EXSQ])
    compile_save(w, DONE_PATH)
    L('WBP_TrainComplete done', 'status', w.get_editor_property('status'), 'event graph', len(list(BT.find_nodes(g, ''))),
      'refresh', len(list(BT.find_nodes(BT.add_function_graph(w, 'Refresh'), ''))))

# ---------------- WBP_RecordPopup graph ('record') ----------------
REC_PATH = UIP + '/WBP_RecordPopup'
GX0, GY0, CW = 208.0, 391.0, (792.0 - 208.0) / 7.0       # spec_training_record.py grid (mockup px)
P5, P6 = 71.0, 59.0                                      # week row pitch: 4-5 weeks / 6 weeks
SP = 168.0; NSESS = 8                                    # session list pitch, slots
FUT_OPACITY = 0.45
def num_text(g, ipin, x, y, digits=1):
    n = node(g, find_tid(g, 'ToText(Integer)', 'Utilities|Text|ToText(Integer)'), x, y)
    link(ipin, None, n, 'Value'); setv(n, 'bUseGrouping', 'false')
    if digits > 1:
        setv(n, 'MinimumIntegralDigits', str(digits))
    return opin(n, 'ReturnValue')
def name_arrays(g, prev, prevpin, arrs, x, y):
    # arrs: [(member array, [widget names])] -> Make Array -> Set, one after another
    for arr, names in arrs:
        mk = node(g, find_tid(g, 'MakeArray', 'Utilities|Array|MakeArray'), x, y + 300)
        for _ in range(len(names) - 1):
            BT.add_node_pin(mk)
        for j, nm in enumerate(names):
            link(WV(g, nm, x - 240, y + 300 + j * 60), None, mk, '[%d]' % j)
        prev = SET(g, prev, prevpin, arr, x + 220, y, val=opin(mk, 'Array')); prevpin = 'then'; x += 560
    return prev, x
def mgr_call(g, prev, prevpin, fn, x, y, **args):
    c = call(g, fn, 'BPHomeManager', x, y); link(prev, prevpin, c, 'execute'); link(WV(g, 'Mgr', x - 200, y + 200), None, c, 'self')
    for k_, v in args.items():
        if isinstance(v, unreal.BlueprintGraphPin):
            link(v, None, c, k_)
        else:
            setv(c, k_, v)
    return c
REC_ARRS = [('Cells', 'Button', ['Day%d' % i for i in range(42)]), ('CellNums', 'TextBlock', ['Day%dNum' % i for i in range(42)]),
            ('CellNumSels', 'TextBlock', ['Day%dNumSel' % i for i in range(42)]), ('CellSels', 'Image', ['Day%dSel' % i for i in range(42)]),
            ('CellDots', 'Image', ['Day%dDot' % i for i in range(42)]), ('Lines', 'Image', ['Line%d' % r for r in range(1, 6)]),
            ('Sess', 'CanvasPanel', ['Sess%d' % j for j in range(NSESS)]), ('SessTimes', 'TextBlock', ['Sess%dTime' % j for j in range(NSESS)]),
            ('SessDurs', 'TextBlock', ['Sess%dDur' % j for j in range(NSESS)]), ('SessTexts', 'TextBlock', ['Sess%dText' % j for j in range(NSESS)]),
            ('SessKcals', 'TextBlock', ['Sess%dKcal' % j for j in range(NSESS)])]
def step_record():
    w = unreal.load_asset(REC_PATH)
    mgrc = unreal.load_object(None, MGR_CLS)
    ensure_var(w, 'Mgr', 'obj', mgrc)
    for old in ('SumKcal_0', 'SumMin'):                  # 11/24 first try: 'SumKcal' is also a text widget -> the int became SumKcal_0
        if old in var_names(w):
            BT.remove_variable(w, old)
    for v in ('CalY', 'CalM', 'SelDay', 'SelM', 'SelD', 'FirstNum', 'Col0', 'Today', 'NowYM', 'SeenVer', 'DimDays', 'Rows', 'TotMin', 'TotKcal', 'NShown', 'TCount'):
        ensure_var(w, v, 'int')
    ensure_var(w, 'Pitch', 'float')
    for nm, cls, _ in REC_ARRS:
        ensure_var(w, nm, 'obj', getattr(unreal, cls), array=True)
    clear_graph(BT.get_graph(w, 'EventGraph'))
    for fn in ('Refresh', 'PickCell', 'MonthShift'):
        clear_graph(BT.add_function_graph(w, fn), keep_entry=True)
    BT.compile_blueprint(w)
    refresh_types(w)
    def M(g, var, x, y):
        return MV(g, WV(g, 'Mgr', x - 200, y), var, x, y)
    def SV(g, prev, prevpin, var, x, y, val=None, lit=None):
        return SET(g, prev, prevpin, var, x, y, val=val, lit=lit)
    # ================= Refresh =================
    g = fgraph(w, 'Refresh', False); en = entry(g); en.set_node_pos(IP(0, 0))
    iv, okp, _ = valid_branch(g, en, 'then', WV(g, 'Mgr', 0, 300), 250, 0)
    ni = mgr_call(g, iv, okp, 'NowInfo', 600, 0)
    a = SV(g, ni, 'then', 'Today', 900, 0, val=pin(ni, 'Day', True))
    nym = op(g, 'Add', op(g, 'Multiply', pin(ni, 'Y', True), None, 900, 300, '12'), op(g, 'Subtract', pin(ni, 'M', True), None, 900, 420, '1'), 1100, 350)
    a = SV(g, a, 'then', 'NowYM', 1200, 0, val=nym)
    dn = mgr_call(g, a, 'then', 'DayNumOf', 1500, 0, Y=G(g, 'CalY', 1300, 250), M=G(g, 'CalM', 1300, 350), D='1')
    a = SV(g, dn, 'then', 'FirstNum', 1850, 0, val=pin(dn, 'Num', True))
    col0 = imod(g, op(g, 'Add', pin(dn, 'Num', True), None, 1850, 300, '6'), 7, 2050, 300)
    a = SV(g, a, 'then', 'Col0', 2150, 0, val=col0)
    dim = node(g, find_tid(g, 'DaysInMonth', 'Math|DateTime|DaysInMonth'), 2250, 300)
    link(G(g, 'CalY', 2100, 450), None, dim, 'Year'); link(G(g, 'CalM', 2100, 550), None, dim, 'Month')
    a = SV(g, a, 'then', 'DimDays', 2450, 0, val=opin(dim, 'ReturnValue'))
    rows = op(g, 'Divide', op(g, 'Add', op(g, 'Add', G(g, 'Col0', 2450, 300), G(g, 'DimDays', 2450, 400), 2600, 350), None, 2750, 350, '6'), None, 2900, 350, '7')
    a = SV(g, a, 'then', 'Rows', 2950, 0, val=rows)
    sf = node(g, find_tid(g, 'SelectFloat', 'Math|Float|SelectFloat'), 3100, 300)
    setv(sf, 'A', '%.4f' % (P6 * SU)); setv(sf, 'B', '%.4f' % (P5 * SU))
    link(op(g, 'GreaterEqual(>=)', G(g, 'Rows', 2950, 450), None, 3050, 450, '6'), None, sf, 'bPickA')
    a = SV(g, a, 'then', 'Pitch', 3300, 0, val=opin(sf, 'ReturnValue'))
    mt = fmt_text(g, '{0}년 {1}월', [num_text(g, G(g, 'CalY', 3300, 300), 3450, 300), num_text(g, G(g, 'CalM', 3300, 420), 3450, 420)], 3650, 350)
    a = set_text(g, a, 'then', WV(g, 'MonthText', 3650, 200), mt, 3800, 0)
    cur = op(g, 'Add', op(g, 'Multiply', G(g, 'CalY', 3800, 300), None, 3950, 300, '12'), op(g, 'Subtract', G(g, 'CalM', 3800, 420), None, 3950, 420, '1'), 4100, 350)
    sfo = node(g, find_tid(g, 'SelectFloat', 'Math|Float|SelectFloat'), 4250, 300); setv(sfo, 'A', '1.0'); setv(sfo, 'B', '0.3')
    link(op(g, 'Less(<)', cur, G(g, 'NowYM', 4100, 500), 4200, 450), None, sfo, 'bPickA')
    a = set_opacity(g, a, 'then', WV(g, 'NextIcon', 4250, 200), opin(sfo, 'ReturnValue'), 4450, 0)
    # ---- cells ----
    fl = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 4800, 0)
    link(a, 'then', fl, 'execute'); setv(fl, 'FirstIndex', '0'); setv(fl, 'LastIndex', '41')
    i = opin(fl, 'Index'); X0 = 5200
    def A(arr, x, y):
        return arr_item(g, get_self(g, arr, x, y), arr, i, x + 220, y)
    d = op(g, 'Add', op(g, 'Subtract', i, G(g, 'Col0', X0 - 300, 700), X0 - 150, 700), None, X0, 700, '1')
    valid = bool_and(g, op(g, 'GreaterEqual(>=)', d, None, X0 + 150, 650, '1'), op(g, 'LessEqual(<=)', d, G(g, 'DimDays', X0, 800), X0 + 150, 780), X0 + 300, 700)
    num = op(g, 'Subtract', op(g, 'Add', G(g, 'FirstNum', X0, 900), d, X0 + 150, 900), None, X0 + 300, 900, '1')
    c1 = set_vis(g, fl, 'LoopBody', A('Cells', X0, 260), X0 + 400, 0, cond=valid, onv='Visible')
    b1 = branch(g, c1, 'then', valid, X0 + 800, 0)
    X1 = X0 + 1100
    col = imod(g, i, 7, X1 - 200, 1100); row = op(g, 'Divide', i, None, X1 - 200, 1250, '7')
    px = op(g, 'Multiply', to_float(g, col, X1, 1100), None, X1 + 150, 1100, '%.4f' % (CW * SU))
    py = op(g, 'Multiply', to_float(g, row, X1, 1250), G(g, 'Pitch', X1, 1350), X1 + 150, 1250)
    c2 = slot_call(g, b1, 'then', 'SetPosition', canvas_slot(g, A('Cells', X1, 1450), X1 + 200, 1450), vec2(g, px, py, X1 + 350, 1150), X1 + 400, 0)
    dt = num_text(g, d, X1 + 500, 700)
    c3 = set_text(g, c2, 'then', A('CellNums', X1 + 600, 260), dt, X1 + 800, 0)
    c4 = set_text(g, c3, 'then', A('CellNumSels', X1 + 900, 260), dt, X1 + 1100, 0)
    sel = op(g, 'Equal(==)', num, G(g, 'SelDay', X1 + 1100, 900), X1 + 1300, 900)
    c5 = set_vis(g, c4, 'then', A('CellSels', X1 + 1200, 260), X1 + 1400, 0, cond=sel, onv='HitTestInvisible')
    c6 = set_vis(g, c5, 'then', A('CellNumSels', X1 + 1500, 260), X1 + 1700, 0, cond=sel, onv='HitTestInvisible')
    c7 = set_vis(g, c6, 'then', A('CellNums', X1 + 1800, 260), X1 + 2000, 0, cond=bool_not(g, sel, X1 + 1800, 700), onv='HitTestInvisible')
    sfu = node(g, find_tid(g, 'SelectFloat', 'Math|Float|SelectFloat'), X1 + 2100, 500); setv(sfu, 'A', str(FUT_OPACITY)); setv(sfu, 'B', '1.0')
    link(op(g, 'Greater(>)', num, G(g, 'Today', X1 + 1950, 650), X1 + 2100, 650), None, sfu, 'bPickA')
    c8 = set_opacity(g, c7, 'then', A('CellNums', X1 + 2100, 260), opin(sfu, 'ReturnValue'), X1 + 2400, 0)
    days = ext(g, M(g, 'TrainSave', X1 + 2300, 800), 'Days', X1 + 2450, 800, 'SGTraining')
    ci = arr_fn(g, 'ContainsItem', X1 + 2650, 800); link(days, None, ci, 'TargetArray'); link(num, None, ci, 'ItemToFind')
    set_vis(g, c8, 'then', A('CellDots', X1 + 2500, 260), X1 + 2800, 0, cond=bool_and(g, opin(ci, 'ReturnValue'), bool_not(g, sel, X1 + 2700, 950), X1 + 2850, 900), onv='HitTestInvisible')
    # ---- week lines (after the cells) ----
    fl2 = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 4800, 1800)
    link(fl, 'Completed', fl2, 'execute'); setv(fl2, 'FirstIndex', '0'); setv(fl2, 'LastIndex', '4')
    r = opin(fl2, 'Index'); X2 = 5200; Y2 = 1800
    ln = arr_item(g, get_self(g, 'Lines', X2, Y2 + 260), 'Lines', r, X2 + 220, Y2 + 260)
    r1 = op(g, 'Add', r, None, X2, Y2 + 450, '1')
    e1 = set_vis(g, fl2, 'LoopBody', ln, X2 + 400, Y2, cond=op(g, 'Less(<)', r1, G(g, 'Rows', X2 + 150, Y2 + 550), X2 + 300, Y2 + 500), onv='HitTestInvisible')
    ly = op(g, 'Subtract', op(g, 'Multiply', to_float(g, r1, X2 + 450, Y2 + 450), G(g, 'Pitch', X2 + 450, Y2 + 550), X2 + 600, Y2 + 450), None, X2 + 750, Y2 + 450, '%.4f' % SU)
    slot_call(g, e1, 'then', 'SetPosition', canvas_slot(g, ln, X2 + 800, Y2 + 260), vec2(g, None, ly, X2 + 900, Y2 + 450, xl=0.0), X2 + 1000, Y2)
    # ---- day summary + list (latest first) ----
    Y3 = 2600
    s0 = SV(g, fl2, 'Completed', 'TotMin', 4800, Y3, lit='0')
    s0 = SV(g, s0, 'then', 'TotKcal', 5050, Y3, lit='0'); s0 = SV(g, s0, 'then', 'NShown', 5300, Y3, lit='0'); s0 = SV(g, s0, 'then', 'TCount', 5550, Y3, lit='0')
    fh = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 5850, Y3)
    link(s0, 'then', fh, 'execute'); setv(fh, 'FirstIndex', '0'); setv(fh, 'LastIndex', str(NSESS - 1))
    jh = opin(fh, 'Index')
    set_vis(g, fh, 'LoopBody', arr_item(g, get_self(g, 'Sess', 6050, Y3 + 260), 'Sess', jh, 6270, Y3 + 260), 6400, Y3, lit='Collapsed')
    sv_ = M(g, 'TrainSave', 6300, Y3 + 700)
    def SA(arr, idx, x, y):
        return arr_item(g, ext(g, sv_, arr, x, y, 'SGTraining'), arr, idx, x + 220, y)
    nses = length(g, ext(g, sv_, 'SessDay', 6500, Y3 + 800, 'SGTraining'), 6700, Y3 + 800)
    fs = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 6800, Y3)
    link(fh, 'Completed', fs, 'execute'); setv(fs, 'FirstIndex', '0')
    link(op(g, 'Subtract', nses, None, 6800, Y3 + 800, '1'), None, fs, 'LastIndex')
    kk = op(g, 'Subtract', op(g, 'Subtract', nses, None, 7000, Y3 + 900, '1'), opin(fs, 'Index'), 7150, Y3 + 900)     # latest first
    X4 = 7300
    hit = op(g, 'Equal(==)', SA('SessDay', kk, X4, Y3 + 400), G(g, 'SelDay', X4 + 250, Y3 + 500), X4 + 450, Y3 + 450)
    bh = branch(g, fs, 'LoopBody', hit, X4 + 600, Y3)
    t1 = INC(g, bh, 'then', 'TCount', X4 + 900, Y3)
    secs = SA('SessSec', kk, X4 + 900, Y3 + 600)
    mins = node(g, find_tid(g, 'Max(Integer)', 'Math|Integer|Max(Integer)'), X4 + 1300, Y3 + 600)
    link(op(g, 'Divide', op(g, 'Add', secs, None, X4 + 1100, Y3 + 600, '30'), None, X4 + 1200, Y3 + 600, '60'), None, mins, 'A'); setv(mins, 'B', '1')
    mpin = opin(mins, 'ReturnValue'); kc = SA('SessKcal', kk, X4 + 900, Y3 + 750)
    t2 = SV(g, t1, 'then', 'TotMin', X4 + 1400, Y3, val=op(g, 'Add', G(g, 'TotMin', X4 + 1300, Y3 + 250), mpin, X4 + 1450, Y3 + 300))
    t3 = SV(g, t2, 'then', 'TotKcal', X4 + 1700, Y3, val=op(g, 'Add', G(g, 'TotKcal', X4 + 1600, Y3 + 250), kc, X4 + 1750, Y3 + 300))
    b2 = branch(g, t3, 'then', op(g, 'Less(<)', G(g, 'NShown', X4 + 1850, Y3 + 400), None, X4 + 2000, Y3 + 400, str(NSESS)), X4 + 2100, Y3)
    jn = G(g, 'NShown', X4 + 2200, Y3 + 300)
    def SL(arr, x, y):
        return arr_item(g, get_self(g, arr, x, y), arr, jn, x + 220, y)
    st_, en_ = SA('SessStart', kk, X4 + 2200, Y3 + 900), SA('SessEnd', kk, X4 + 2200, Y3 + 1050)
    tm = fmt_text(g, '{0}:{1} – {2}:{3}', [num_text(g, op(g, 'Divide', st_, None, X4 + 2500, Y3 + 900, '60'), X4 + 2650, Y3 + 900, 2),
                                           num_text(g, imod(g, st_, 60, X4 + 2500, Y3 + 1000), X4 + 2650, Y3 + 1000, 2),
                                           num_text(g, op(g, 'Divide', en_, None, X4 + 2500, Y3 + 1100, '60'), X4 + 2650, Y3 + 1100, 2),
                                           num_text(g, imod(g, en_, 60, X4 + 2500, Y3 + 1200), X4 + 2650, Y3 + 1200, 2)], X4 + 2900, Y3 + 1000)
    u1 = set_text(g, b2, 'then', SL('SessTimes', X4 + 2300, Y3 + 260), tm, X4 + 2500, Y3)
    u2 = set_text(g, u1, 'then', SL('SessDurs', X4 + 2700, Y3 + 260), fmt_text(g, '{0}분', [mpin], X4 + 2900, Y3 + 600), X4 + 3000, Y3)
    tx = node(g, find_tid(g, 'ToText(String)', 'Utilities|Text|ToText(String)'), X4 + 3100, Y3 + 700); link(SA('SessText', kk, X4 + 2900, Y3 + 750), None, tx, 'InString')
    u3 = set_text(g, u2, 'then', SL('SessTexts', X4 + 3100, Y3 + 260), opin(tx, 'ReturnValue'), X4 + 3300, Y3)
    u4 = set_text(g, u3, 'then', SL('SessKcals', X4 + 3400, Y3 + 260), fmt_text(g, '{0} kcal', [kc], X4 + 3500, Y3 + 600), X4 + 3600, Y3)
    u5 = set_vis(g, u4, 'then', SL('Sess', X4 + 3700, Y3 + 260), X4 + 3900, Y3, lit='SelfHitTestInvisible')
    INC(g, u5, 'then', 'NShown', X4 + 4200, Y3)
    # ---- texts after the list ----
    Y5 = 4200
    v1 = set_text(g, fs, 'Completed', WV(g, 'DayTitle', 6900, Y5 + 250),
                  fmt_text(g, '{0}월 {1}일 하루 합계', [G(g, 'SelM', 6900, Y5 + 400), G(g, 'SelD', 6900, Y5 + 500)], 7100, Y5 + 400), 7200, Y5)
    v2 = set_text(g, v1, 'then', WV(g, 'SumTime', 7300, Y5 + 250), fmt_text(g, '{0}분', [G(g, 'TotMin', 7300, Y5 + 400)], 7450, Y5 + 400), 7600, Y5)
    v3 = set_text(g, v2, 'then', WV(g, 'SumKcal', 7700, Y5 + 250), fmt_text(g, '{0} kcal', [G(g, 'TotKcal', 7700, Y5 + 400)], 7850, Y5 + 400), 8000, Y5)
    v4 = set_text(g, v3, 'then', WV(g, 'CountText', 8100, Y5 + 250), fmt_text(g, '운동 내역 {0}건', [G(g, 'TCount', 8100, Y5 + 400)], 8250, Y5 + 400), 8400, Y5)
    v5 = set_vis(g, v4, 'then', WV(g, 'EmptyText', 8500, Y5 + 250), 8700, Y5, cond=op(g, 'Equal(==)', G(g, 'TCount', 8500, Y5 + 400), None, 8650, Y5 + 400, '0'))
    nmx = node(g, find_tid(g, 'Max(Integer)', 'Math|Integer|Max(Integer)'), 8800, Y5 + 400); link(G(g, 'NShown', 8650, Y5 + 500), None, nmx, 'A'); setv(nmx, 'B', '1')
    hv = op(g, 'Add', op(g, 'Multiply', to_float(g, opin(nmx, 'ReturnValue'), 8950, Y5 + 400), None, 9100, Y5 + 400, '%.4f' % (SP * SU)), None, 9250, Y5 + 400,
            '%.4f' % ((150.0 - SP) * SU))
    szw = WV(g, 'SessScroll_Size', 9200, Y5 + 250)
    ho = node(g, find_tid(g, 'SetHeightOverride', 'SetHeightOverride', ctx=szw), 9400, Y5)
    link(v5, 'then', ho, 'execute'); link(szw, None, ho, 'self'); link(hv, None, apin(ho, ['InHeightOverride', 'HeightOverride']), None)
    sct = node(g, find_tid(g, 'ScrolltoStart', 'Widget|ScrolltoStart', ctx=WV(g, 'SessScroll', 9500, Y5 + 250)), 9700, Y5)
    link(ho, 'then', sct, 'execute'); link(WV(g, 'SessScroll', 9550, Y5 + 300), None, sct, 'self')
    BT.compile_blueprint(w)
    # ================= PickCell(I): a past or today cell -> selected day =================
    g = fgraph(w, 'PickCell', False); fparam(g, 'I', 'int'); en = entry(g); en.set_node_pos(IP(0, 0))
    d = op(g, 'Add', op(g, 'Subtract', pin(en, 'I', True), G(g, 'Col0', 100, 300), 250, 300), None, 400, 300, '1')
    num = op(g, 'Subtract', op(g, 'Add', G(g, 'FirstNum', 400, 450), d, 550, 400), None, 700, 400, '1')
    b = branch(g, en, 'then', op(g, 'LessEqual(<=)', num, G(g, 'Today', 700, 550), 850, 450), 900, 0)
    a = SV(g, b, 'then', 'SelDay', 1200, 0, val=num); a = SV(g, a, 'then', 'SelM', 1500, 0, val=G(g, 'CalM', 1400, 250))
    a = SV(g, a, 'then', 'SelD', 1800, 0, val=d)
    CALL(g, a, 'then', 'Refresh', 2100, 0)
    # ================= MonthShift(Delta): earlier / later month, not after this month =================
    g = fgraph(w, 'MonthShift', False); fparam(g, 'Delta', 'int'); en = entry(g); en.set_node_pos(IP(0, 0))
    ym = op(g, 'Add', op(g, 'Add', op(g, 'Multiply', G(g, 'CalY', 0, 300), None, 150, 300, '12'), op(g, 'Subtract', G(g, 'CalM', 0, 420), None, 150, 420, '1'), 300, 350),
            pin(en, 'Delta', True), 450, 350)
    ok = bool_and(g, op(g, 'LessEqual(<=)', ym, G(g, 'NowYM', 450, 500), 600, 450), op(g, 'GreaterEqual(>=)', ym, None, 600, 560, str(2001 * 12)), 750, 480)
    b = branch(g, en, 'then', ok, 900, 0)
    a = SV(g, b, 'then', 'CalY', 1200, 0, val=op(g, 'Divide', ym, None, 1100, 300, '12'))
    a = SV(g, a, 'then', 'CalM', 1500, 0, val=op(g, 'Add', imod(g, ym, 12, 1300, 400), None, 1450, 400, '1'))
    CALL(g, a, 'then', 'Refresh', 1800, 0)
    BT.compile_blueprint(w)
    # ================= event graph =================
    g = BT.get_graph(w, 'EventGraph')
    cst = node(g, find_tid(g, 'EventConstruct', 'UserInterface|EventConstruct', ['Pre']), 0, 0)
    ga = node(g, find_tid(g, 'GetActorOfClass', 'GetActorOfClass'), 260, 0); set_cls(ga, 'ActorClass', MGR_CLS); link(cst, 'then', ga, 'execute')
    sm = SET(g, ga, 'then', 'Mgr', 600, 0, val=opin(ga, 'ReturnValue'))
    vb, vok, _ = valid_branch(g, sm, 'then', opin(sm, 'Output_Get'), 850, 0)
    ni = mgr_call(g, vb, vok, 'NowInfo', 1200, 0)
    a = SET(g, ni, 'then', 'CalY', 1500, 0, val=pin(ni, 'Y', True)); a = SET(g, a, 'then', 'CalM', 1750, 0, val=pin(ni, 'M', True))
    a = SET(g, a, 'then', 'SelDay', 2000, 0, val=pin(ni, 'Day', True)); a = SET(g, a, 'then', 'SelM', 2250, 0, val=pin(ni, 'M', True))
    a = SET(g, a, 'then', 'SelD', 2500, 0, val=pin(ni, 'D', True))
    prev, x = name_arrays(g, a, 'then', [(arr, names) for arr, _, names in REC_ARRS], 2900, 0)
    rf = CALL(g, prev, 'then', 'Refresh', x + 200, 0)
    SET(g, rf, 'then', 'SeenVer', x + 500, 0, val=M(g, 'SaveVer', x + 400, 300))
    # Tick: the training save changed (D key, a finished training) -> Refresh
    tk = node(g, find_tid(g, 'EventTick', 'AddEvent|UserInterface|EventTick'), 0, 1500)
    ivt, okt, _ = valid_branch(g, tk, 'then', WV(g, 'Mgr', 0, 1700), 250, 1500)
    ch = op(g, 'NotEqual(!=)', M(g, 'SaveVer', 500, 1700), G(g, 'SeenVer', 500, 1800), 700, 1750)
    bt = branch(g, ivt, okt, ch, 900, 1500)
    s1 = SET(g, bt, 'then', 'SeenVer', 1200, 1500, val=M(g, 'SaveVer', 1100, 1750))
    CALL(g, s1, 'then', 'Refresh', 1500, 1500)
    # buttons
    e = bind_event(w, g, 'Btn_X', 'OnClicked', 0, 2200)
    rp = node(g, find_tid(g, 'RemovefromParent', 'Widget|RemovefromParent'), 400, 2200); link(e, 'then', rp, 'execute')
    e = bind_event(w, g, 'Btn_Prev', 'OnClicked', 0, 2500); CALL(g, e, 'then', 'MonthShift', 400, 2500, Delta='-1')
    e = bind_event(w, g, 'Btn_Next', 'OnClicked', 0, 2800); CALL(g, e, 'then', 'MonthShift', 400, 2800, Delta='1')
    for i in range(42):
        yy = 3200 + i * 220
        e = bind_event(w, g, 'Day%d' % i, 'OnClicked', 0, yy)
        CALL(g, e, 'then', 'PickCell', 400, yy, I=str(i))
    compile_save(w, REC_PATH)
    L('WBP_RecordPopup done', 'status', w.get_editor_property('status'), 'event graph', len(list(BT.find_nodes(g, ''))),
      'refresh', len(list(BT.find_nodes(BT.add_function_graph(w, 'Refresh'), ''))))

# ---------------- WBP_RewardPopup graph ('reward') ----------------
RWD_PATH = UIP + '/WBP_RewardPopup'
RWD_SKINS = [None, 'Cook', 'Explorer', 'Police', 'Sailor', 'Winter']   # = skin ids 0..5 (0 = 기본: no reward picture)
RWD_ARRS = [('CardPics', 'Image', ['Card%dPic' % j for j in range(2)]), ('CardTitles', 'TextBlock', ['Card%dTitle' % j for j in range(2)]),
            ('CardLocks', 'Image', ['Card%dLock' % j for j in range(2)]), ('CardGots', 'TextBlock', ['Card%dGot' % j for j in range(2)]),
            ('Smalls', 'Image', ['Small%d' % k for k in range(7)]), ('Bigs', 'Image', ['Big%d' % k for k in range(7)]),
            ('GiftOs', 'Image', ['GiftO%d' % k for k in range(7)]), ('GiftGs', 'Image', ['GiftG%d' % k for k in range(7)]),
            ('Stamps', 'Image', ['Stamp%d' % k for k in range(7)]), ('Labels', 'TextBlock', ['Label%d' % k for k in range(7)]),
            ('LineOns', 'Image', ['Line%dOn' % k for k in range(6)]), ('LineOffs', 'Image', ['Line%dOff' % k for k in range(6)])]
HTI = 'HitTestInvisible'
def step_reward():
    w = unreal.load_asset(RWD_PATH)
    mgrc = unreal.load_object(None, MGR_CLS)
    ensure_var(w, 'Mgr', 'obj', mgrc)
    for v in ('SeenVer', 'NDays', 'K0', 'First', 'Start', 'NextRwd', 'RI'):
        ensure_var(w, v, 'int')
    ensure_var(w, 'PicsGot', 'obj', unreal.Texture2D, array=True, editable=True)
    ensure_var(w, 'PicsBlur', 'obj', unreal.Texture2D, array=True, editable=True)
    for nm, cls, _ in RWD_ARRS:
        ensure_var(w, nm, 'obj', getattr(unreal, cls), array=True)
    clear_graph(BT.get_graph(w, 'EventGraph'))
    clear_graph(BT.add_function_graph(w, 'Refresh'), keep_entry=True)
    BT.compile_blueprint(w)
    refresh_types(w)
    def M(g, var, x, y):
        return MV(g, WV(g, 'Mgr', x - 200, y), var, x, y)
    def A(g, arr, idx, x, y):
        return arr_item(g, get_self(g, arr, x, y), arr, idx, x + 220, y)
    # ================= Refresh =================
    g = fgraph(w, 'Refresh', False); en = entry(g); en.set_node_pos(IP(0, 0))
    iv, okp, _ = valid_branch(g, en, 'then', WV(g, 'Mgr', 0, 300), 250, 0)
    days = ext(g, M(g, 'TrainSave', 500, 300), 'Days', 650, 300, 'SGTraining')
    a = SET(g, iv, okp, 'NDays', 900, 0, val=length(g, days, 850, 300))
    a = SET(g, a, 'then', 'K0', 1150, 0, lit='0'); a = SET(g, a, 'then', 'NextRwd', 1400, 0, lit='0')
    # K0 = rewards already reached (RewardDays is ascending), NextRwd = the first one not reached yet (0 when all are)
    fl = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 1700, 0)
    link(a, 'then', fl, 'execute'); setv(fl, 'FirstIndex', '0')
    nrw = length(g, M(g, 'RewardDays', 1300, 450), 1450, 450)
    link(op(g, 'Subtract', nrw, None, 1600, 450, '1'), None, fl, 'LastIndex')
    rdi = arr_item(g, M(g, 'RewardDays', 1900, 450), None, opin(fl, 'Index'), 2100, 450)
    b1 = branch(g, fl, 'LoopBody', op(g, 'LessEqual(<=)', rdi, G(g, 'NDays', 2100, 600), 2300, 500), 2400, 0)
    INC(g, b1, 'then', 'K0', 2700, 0)
    b2 = branch(g, b1, 'else', op(g, 'Equal(==)', G(g, 'NextRwd', 2500, 700), None, 2700, 700, '0'), 2900, 300)
    SET(g, b2, 'then', 'NextRwd', 3200, 300, val=rdi)
    # First = K0 clamped to 0 .. len - 2 (the next two rewards; all reached -> the last two), Start = first day of this week of 7
    mn = node(g, find_tid(g, 'Min(Integer)', 'Math|Integer|Min(Integer)'), 1900, 1000)
    link(G(g, 'K0', 1700, 1000), None, mn, 'A'); link(op(g, 'Subtract', nrw, None, 1750, 1100, '2'), None, mn, 'B')
    mx = node(g, find_tid(g, 'Max(Integer)', 'Math|Integer|Max(Integer)'), 2100, 1000); link(opin(mn, 'ReturnValue'), None, mx, 'A'); setv(mx, 'B', '0')
    a = SET(g, fl, 'Completed', 'First', 2300, 900, val=opin(mx, 'ReturnValue'))
    m1 = node(g, find_tid(g, 'Max(Integer)', 'Math|Integer|Max(Integer)'), 2400, 1200)
    link(op(g, 'Subtract', G(g, 'NDays', 2200, 1200), None, 2300, 1200, '1'), None, m1, 'A'); setv(m1, 'B', '0')
    wk = op(g, 'Multiply', op(g, 'Divide', opin(m1, 'ReturnValue'), None, 2550, 1200, '7'), None, 2700, 1200, '7')
    a = SET(g, a, 'then', 'Start', 2800, 900, val=op(g, 'Add', wk, None, 2850, 1200, '1'))
    # ---- two cards ----
    fc = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 3100, 900)
    link(a, 'then', fc, 'execute'); setv(fc, 'FirstIndex', '0'); setv(fc, 'LastIndex', '1')
    j = opin(fc, 'Index'); X = 3500; Y = 900
    c0 = SET(g, fc, 'LoopBody', 'RI', X, Y, val=op(g, 'Add', G(g, 'First', X - 150, Y + 250), j, X, Y + 250))
    ri = G(g, 'RI', X + 250, Y + 400)
    bc = branch(g, c0, 'then', op(g, 'Less(<)', ri, length(g, M(g, 'RewardDays', X + 150, Y + 500), X + 300, Y + 500), X + 450, Y + 450), X + 500, Y)
    rd = arr_item(g, M(g, 'RewardDays', X + 500, Y + 600), None, ri, X + 700, Y + 600)
    skin = arr_item(g, M(g, 'RewardOrder', X + 500, Y + 750), None, ri, X + 700, Y + 750)
    got = op(g, 'LessEqual(<=)', rd, G(g, 'NDays', X + 750, Y + 900), X + 950, Y + 850)
    c1 = set_text(g, bc, 'then', A(g, 'CardTitles', j, X + 800, Y + 260), fmt_text(g, '{0}일차 보상', [rd], X + 1000, Y + 450), X + 1100, Y)
    so = node(g, find_tid(g, 'SelectObject', 'SelectObject'), X + 1300, Y + 600)
    link(A(g, 'PicsGot', skin, X + 1000, Y + 1000), None, so, 'A'); link(A(g, 'PicsBlur', skin, X + 1000, Y + 1150), None, so, 'B')
    link(got, None, so, 'bSelectA')
    cp = A(g, 'CardPics', j, X + 1300, Y + 260)
    c2 = node(g, find_tid(g, 'SetBrushResourceObject', 'Appearance|SetBrushResourceObject', ctx=cp), X + 1600, Y)
    link(c1, 'then', c2, 'execute'); link(cp, None, c2, 'self'); link(opin(so, 'ReturnValue'), None, c2, 'ResourceObject')
    c3 = set_vis(g, c2, 'then', A(g, 'CardLocks', j, X + 1800, Y + 260), X + 2000, Y, cond=bool_not(g, got, X + 1900, Y + 600), onv=HTI)
    set_vis(g, c3, 'then', A(g, 'CardGots', j, X + 2100, Y + 260), X + 2300, Y, cond=got, onv=HTI)
    # ---- the week track: 7 days from Start ----
    Y = 2200
    ft = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 3100, Y)
    link(fc, 'Completed', ft, 'execute'); setv(ft, 'FirstIndex', '0'); setv(ft, 'LastIndex', '6')
    k = opin(ft, 'Index')
    day = op(g, 'Add', G(g, 'Start', 3300, Y + 400), k, 3450, Y + 400)
    stp = op(g, 'LessEqual(<=)', day, G(g, 'NDays', 3450, Y + 550), 3650, Y + 500)
    ci = arr_fn(g, 'ContainsItem', 3650, Y + 700); link(M(g, 'RewardDays', 3450, Y + 700), None, ci, 'TargetArray'); link(day, None, ci, 'ItemToFind')
    rw = opin(ci, 'ReturnValue'); nst = bool_not(g, stp, 3850, Y + 500)
    big = bool_and(g, nst, rw, 4000, Y + 600)
    isn = op(g, 'Equal(==)', day, G(g, 'NextRwd', 3850, Y + 850), 4000, Y + 800)
    t1 = set_text(g, ft, 'LoopBody', A(g, 'Labels', k, 3500, Y + 260), fmt_text(g, '{0}일', [day], 3700, Y + 300), 3800, Y)
    t2 = set_vis(g, t1, 'then', A(g, 'Stamps', k, 4000, Y + 260), 4200, Y, cond=stp, onv=HTI)
    t3 = set_vis(g, t2, 'then', A(g, 'Smalls', k, 4300, Y + 260), 4500, Y, cond=bool_and(g, nst, bool_not(g, rw, 4350, Y + 750), 4500, Y + 700), onv=HTI)
    t4 = set_vis(g, t3, 'then', A(g, 'Bigs', k, 4600, Y + 260), 4800, Y, cond=big, onv=HTI)
    t5 = set_vis(g, t4, 'then', A(g, 'GiftOs', k, 4900, Y + 260), 5100, Y, cond=bool_and(g, big, isn, 5000, Y + 800), onv=HTI)
    set_vis(g, t5, 'then', A(g, 'GiftGs', k, 5200, Y + 260), 5400, Y, cond=bool_and(g, big, bool_not(g, isn, 5150, Y + 950), 5300, Y + 900), onv=HTI)
    # ---- lines between two days: orange when both are trained ----
    Y = 3400
    fn = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 3100, Y)
    link(ft, 'Completed', fn, 'execute'); setv(fn, 'FirstIndex', '0'); setv(fn, 'LastIndex', '5')
    k2 = opin(fn, 'Index')
    on = op(g, 'LessEqual(<=)', op(g, 'Add', op(g, 'Add', G(g, 'Start', 3300, Y + 400), k2, 3450, Y + 400), None, 3600, Y + 400, '1'),
            G(g, 'NDays', 3600, Y + 550), 3750, Y + 450)
    u1 = set_vis(g, fn, 'LoopBody', A(g, 'LineOns', k2, 3500, Y + 260), 3900, Y, cond=on, onv=HTI)
    set_vis(g, u1, 'then', A(g, 'LineOffs', k2, 4000, Y + 260), 4200, Y, cond=bool_not(g, on, 4050, Y + 550), onv=HTI)
    BT.compile_blueprint(w)
    # ================= event graph =================
    g = BT.get_graph(w, 'EventGraph')
    cst = node(g, find_tid(g, 'EventConstruct', 'UserInterface|EventConstruct', ['Pre']), 0, 0)
    ga = node(g, find_tid(g, 'GetActorOfClass', 'GetActorOfClass'), 260, 0); set_cls(ga, 'ActorClass', MGR_CLS); link(cst, 'then', ga, 'execute')
    sm = SET(g, ga, 'then', 'Mgr', 600, 0, val=opin(ga, 'ReturnValue'))
    vb, vok, _ = valid_branch(g, sm, 'then', opin(sm, 'Output_Get'), 850, 0)
    prev, x = name_arrays(g, vb, vok, [(arr, names) for arr, _, names in RWD_ARRS], 1300, 0)
    rf = CALL(g, prev, 'then', 'Refresh', x + 200, 0)
    SET(g, rf, 'then', 'SeenVer', x + 500, 0, val=M(g, 'SaveVer', x + 400, 300))
    # Tick: the training save changed (D / L key, a finished training) -> Refresh
    tk = node(g, find_tid(g, 'EventTick', 'AddEvent|UserInterface|EventTick'), 0, 1500)
    ivt, okt, _ = valid_branch(g, tk, 'then', WV(g, 'Mgr', 0, 1700), 250, 1500)
    ch = op(g, 'NotEqual(!=)', M(g, 'SaveVer', 500, 1700), G(g, 'SeenVer', 500, 1800), 700, 1750)
    bt = branch(g, ivt, okt, ch, 900, 1500)
    s1 = SET(g, bt, 'then', 'SeenVer', 1200, 1500, val=M(g, 'SaveVer', 1100, 1750))
    CALL(g, s1, 'then', 'Refresh', 1500, 1500)
    e = bind_event(w, g, 'Btn_X', 'OnClicked', 0, 2200)
    rp = node(g, find_tid(g, 'RemovefromParent', 'Widget|RemovefromParent'), 400, 2200); link(e, 'then', rp, 'execute')
    BT.compile_blueprint(w)
    cdo = unreal.get_default_object(unreal.load_object(None, RWD_PATH + '.WBP_RewardPopup_C'))
    cdo.set_editor_property('PicsGot', [unreal.load_asset(UIP + '/Textures/T_UI_RwdCard_' + s_) if s_ else None for s_ in RWD_SKINS])
    cdo.set_editor_property('PicsBlur', [unreal.load_asset(UIP + '/Textures/T_UI_RwdBlur_' + s_) if s_ else None for s_ in RWD_SKINS])
    compile_save(w, RWD_PATH)
    L('WBP_RewardPopup done', 'status', w.get_editor_property('status'), 'event graph', len(list(BT.find_nodes(g, ''))),
      'refresh', len(list(BT.find_nodes(BT.add_function_graph(w, 'Refresh'), ''))),
      'pics', [t.get_name() if t else None for t in cdo.get_editor_property('PicsGot')], [t.get_name() if t else None for t in cdo.get_editor_property('PicsBlur')])

# ---------------- WBP_TrainingSetup: gift / calendar buttons ('setup') ----------------
SETUP_PATH = UIP + '/WBP_TrainingSetup'
def popup_blocks(name):
    # the popup's full-screen BackgroundBlur 'Blur' must stay Visible (hit-testable) so clicks do not reach the screen under it
    wbp = unreal.load_asset(UIP + '/' + name)
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        wd = info.get_editor_property('widget')
        if isinstance(wd, str):
            wd = unreal.find_object(None, wd.split("'")[1] if "'" in wd else wd)
        if wd is not None and wd.get_name() == 'Blur':
            return str(wd.get_editor_property('visibility'))
    return 'no Blur'
def step_setup():
    # run after build_setup2_logic.py 'setup' (it rebuilds this event graph) and build_home_ui.py (Btn_Gift / Btn_Calendar from
    # spec_WBP_TrainingSetup.json): 선물 -> 훈련 보상, 달력 -> 훈련 기록, on top (ZOrder 10) of the setup screen
    w = unreal.load_asset(SETUP_PATH)
    refresh_types(w)
    g = BT.get_graph(w, 'EventGraph')
    res = {}
    for k_, (btn, pop) in enumerate([('Btn_Gift', 'WBP_RewardPopup'), ('Btn_Calendar', 'WBP_RecordPopup')]):
        yy = -3000 - k_ * 500
        e = bind_event(w, g, btn, 'OnClicked', -2000, yy)
        old = owned_nodes(e)
        for n in old:
            BT.delete_node(n)
        hud_screen(g, e, 'then', pop, -1600, yy, zorder=10)
        res[btn] = (pop, 'replaced %d' % len(old))
    compile_save(w, SETUP_PATH)
    L('WBP_TrainingSetup buttons', res, 'status', w.get_editor_property('status'),
      'blur', {p: popup_blocks(p) for p in ('WBP_RewardPopup', 'WBP_RecordPopup')})

try:
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for s in P['steps']:
        L('step', s)
        {'sg': step_sg, 'mgr': step_mgr, 'level': step_level, 'check': step_check, 'done': step_done, 'record': step_record,
         'reward': step_reward, 'setup': step_setup}[s]()
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
