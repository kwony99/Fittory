# build_stage_clear2.py - 새 스테이지 클리어 화면 (사용자 시안, 2026-11-27, HANDOFF 20)
#  Run AFTER build_home_ui.py made WBP_StageClear2 from Docs/UI_Source/StageClear/spec/spec_WBP_StageClear2.json (ui_dir
#  /Game/_Jelly/UI) and build_settings_logic.py 'sg' (BFL_Settings). Uses bp_build_helpers.py. L_MainStage open, not in Play.
#  steps (P['steps'], default all):
#   'widget' WBP_StageClear2 graph: SquatReps / StretchReps / JumpReps (int) -> ApplyRecord: "12회" x 3,
#            kcal = Floor (squat x 0.6 + stretch x 0.3 + jump squat x 1.0) "24 kcal" (the training kcal a rep, HANDOFF 18-7),
#            BunnyLine hidden when 버니 자막 is off (BFL_Settings BunnySubtitleOn); events GoHome (Open Level L_Home) /
#            Retry (Open Level L_MainStage); Btn_Home -> GoHome, Btn_Retry -> Retry
#   'gm'     BP_GameManager: RepSquat / RepStretch / RepJump (camera reps of this stage), function CountRep(Method): when
#            BossActive or RunStarted: squatup -> RepSquat + 1, stretch -> RepStretch + 1, jumpsquat -> RepJump + 1 (OSC only:
#            test keys do not count); OnOscMessageReceived: Get OSC Address Method ▷ CountRep ▷ (the old Branch BossActive);
#            ClearWidget (WBP_StageClear2); Enter: Branch (GameOverShown) True ▷ Is Valid (ClearWidget) ? ClearWidget.GoHome :
#            GameOverWidget.Retry (the game over screen as before). Inserted once.
#   'arena'  BP_BossArena: ShowStageClear rebuilt = the user picture as a live 3D shot after the black fade:
#            bunny shown again at ClearBunnyLoc / ClearBunnyYaw playing ClearAnim, the drone moved beside it (ClearDroneLoc /
#            ClearDroneRot / ClearDroneScale) with the 3 stun stars (ClearStar0..2 = offsets from ClearDroneLoc, ClearStarScale), ExitCam on
#            ClearCamLoc / ClearCamRot / ClearCamFov (CamTrack off), then WBP_StageClear2 (reps from the game manager) ▷ ApplyRecord
#            ▷ Add to Viewport (50) ▷ manager ClearWidget + GameOverShown ▷ input Game and UI with the focus on 홈으로 (Enter
#            presses it) ▷ mouse cursor. The fade in after it stays in ExitSequence. Values: CDO + the L_MainStage instance.
#            The placement (bunny, drone, stars, camera) is its own event PlaceClearShot (tests can move things and call it again).
#            New nodes are put at y 93000 .. 99000 of the event graph; a rerun deletes that band first.
#  py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_stage_clear2.py',encoding='utf-8').read())
#  P['vals'] = {name: value} overrides the arena values (vectors as (x, y, z), rotators as (roll, pitch, yaw)).
#  Log 'CLAUDE| SC2'
import unreal, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
from editor_toolset.toolsets.blueprint import _BlueprintCache
def L(*a):
    unreal.log('CLAUDE| SC2 ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['widget', 'gm', 'arena'])
LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SC2_PATH = '/Game/_Jelly/UI/WBP_StageClear2'
SC2_CLS = SC2_PATH + '.WBP_StageClear2_C'
GM_PATH = '/Game/_Jelly/Blueprints/BP_GameManager'
AR_PATH = '/Game/_Jelly/Blueprints/BP_BossArena'
AR_CLS = AR_PATH + '.BP_BossArena_C'
ANIMS = '/Game/_SourceArt/bunny_v3/Anims/'
KCAL = (('SquatReps', 0.6), ('StretchReps', 0.3), ('JumpReps', 1.0))
# the shot (Play tweaks 11/27 night, pictures 2 - 3): camera low in front of the exit door, turned 22° left so the bright doorway
# is behind the panel and the dark door / wall behind the bunny; bunny on the left third facing the camera (a little to the
# panel); the drone (crash pose, 0.9 x its size) behind-left of the bunny with small stun stars
D = dict(ClearBunnyLoc=(52450.0, -365.0, -8.0), ClearBunnyYaw=37.0,
         ClearDroneLoc=(52580.0, -580.0, 68.0), ClearDroneRot=(19.83, 16.79, 150.0), ClearDroneScale=0.9,
         ClearStar0=(-35.0, 45.0, 110.0), ClearStar1=(30.0, -25.0, 122.0), ClearStar2=(0.0, 90.0, 100.0), ClearStarScale=0.32,
         ClearCamLoc=(52080.0, -100.0, 105.0), ClearCamRot=(0.0, 0.0, -22.0), ClearCamFov=52.0, ClearLoop=True)
D.update(P.get('vals', {}))
TID = {
    'Branch': 'Utilities|FlowControl|Branch', 'PC': 'Game|GetPlayerController', 'CreateW': 'UserInterface|CreateWidget',
    'AddVP': 'UserInterface|Viewport|AddtoViewport', 'AHide': 'Rendering|SetActorHiddenInGame',
    'ASetLR': 'Transformation|SetActorLocationAndRotation', 'CSetLoc': 'Transformation|SetWorldLocation', 'CVis': 'Rendering|SetVisibility',
    'PlayAnim': 'Components|Animation|PlayAnimation', 'SetRate': 'Components|Animation|SetPlayRate', 'BMesh': 'Class|BPBunny|GetSkeletalMesh',
    'MakeRot': 'Math|Rotator|MakeRotator', 'MakeVec': 'Math|Vector|MakeVector', 'CSetLR': 'Transformation|SetWorldLocationAndRotation',
    'FOV': 'Camera|SetFieldOfView', 'ViewBlend': 'Game|Player|SetViewTargetwithBlend', 'ActorOf': 'Actor|GetActorOfClass',
    'MgrRef': 'Class|BPPlayer|GetManagerRef', 'SetGOShown': 'Class|BPGameManager|SetGameOverShown',
    'InputGameUI': 'Input|SetInputModeGameAndUI', 'Cursor': 'Class|PlayerController|SetShowMouseCursor',
    'OpenLevel': 'OpenLevel(byName)'}
def T(g, key, x, y):
    t = TID.get(key, key)
    if t == 'OpenLevel(byName)':
        t = find_tid(g, 'OpenLevel(byName)', 'OpenLevel(byName)')
    return node(g, t, x, y)
def dpin(n):
    for p in pins(n, OUT):
        if not is_exec(p):
            return p
    raise RuntimeError('no data out on ' + str(n.get_node_title()))
def EX(a, b, apin=None, bpin=None):
    pa = pin(a, apin, True) if apin else exec_pin(a, True)
    pb = pin(b, bpin) if bpin else exec_pin(b)
    if not pa.try_create_connection(pb):
        raise RuntimeError('exec link failed %s.%s -> %s.%s' % (a.get_node_title(), pa.get_pin_name(), b.get_node_title(), pb.get_pin_name()))
    return b
def EXT(g, key, obj, x, y):
    n = T(g, key, x, y)
    link(obj, None, n, 'self')
    return n
def put(n, pname, v):
    if isinstance(v, unreal.BlueprintGraphPin):
        link(v, None, n, pname)
    elif v is not None:
        setv(n, pname, v)
def V(t):
    return unreal.Vector(float(t[0]), float(t[1]), float(t[2]))
def R(t):
    return unreal.Rotator(roll=float(t[0]), pitch=float(t[1]), yaw=float(t[2]))
def bfl_call(g, prev, prevpin, fname, x, y):
    n = node(g, find_tid(g, fname, 'BFLSettings|' + fname), x, y)
    if prev is not None:
        link(prev, prevpin, n, 'execute')
    return n
def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '')
def ev_name(n):
    # custom event name ('GoHome'), not its two-line title
    try:
        return str(n.get_editor_property('custom_function_name'))
    except Exception:
        return title(n)

# ---------------- WBP_StageClear2 ----------------
def step_widget():
    w = unreal.load_asset(SC2_PATH)
    if w is None:
        raise RuntimeError('WBP_StageClear2 missing - run build_home_ui.py first')
    for v, _ in KCAL:
        ensure_var(w, v, 'int', editable=True)
    for nm in ('GoHome', 'Retry'):
        BT.add_event(w, nm, IP(0, 0))
    refresh_types(w); _BlueprintCache.invalidate(w)
    # ApplyRecord
    ga = fgraph(w, 'ApplyRecord', True)
    en = entry(ga); en.set_node_pos(IP(0, 0))
    prev, pp, x = en, 'then', 300
    for (v, _), tw in zip(KCAL, ('SquatText', 'StretchText', 'JumpText')):
        t = fmt_text(ga, '{0}회', [G(ga, v, x - 260, 300)], x - 60, 300)
        st = set_text(ga, prev, pp, WV(ga, tw, x, 160), t, x + 120, 0)
        prev, pp, x = st, 'then', x + 520
    parts = []
    for k, (v, kc) in enumerate(KCAL):
        f = to_float(ga, G(ga, v, x - 300, 420 + k * 160), x - 120, 420 + k * 160)
        parts.append(op(ga, 'Multiply', f, None, x + 80, 420 + k * 160, str(kc)))
    sm = op(ga, 'Add', parts[0], parts[1], x + 300, 480)
    sm = op(ga, 'Add', sm, parts[2], x + 480, 560)
    fl = node(ga, find_any(ga, [('Floor', 'Math|Float|Floor'), ('Floor', '|Floor')]), x + 660, 560)
    link(sm, None, fl, 'A')
    kt = fmt_text(ga, '{0} kcal', [opin(fl, 'ReturnValue')], x + 840, 560)
    st = set_text(ga, prev, pp, WV(ga, 'KcalText', x + 900, 160), kt, x + 1020, 0); x += 1500
    on = bfl_call(ga, st, 'then', 'BunnySubtitleOn', x, 0)
    sv = set_vis(ga, on, 'then', WV(ga, 'BunnyLine', x + 240, 200), x + 360, 0, cond=opin(on, 'On'), onv='SelfHitTestInvisible')
    # event graph
    g = BT.get_graph(w, 'EventGraph')
    evs = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) in ('GoHome', 'Retry'):
            evs[ev_name(n)] = n
    for n in list(BT.find_nodes(g, '')):
        if n not in evs.values():
            BT.delete_node(n)
    for k, (nm, lvl) in enumerate((('GoHome', 'L_Home'), ('Retry', 'L_MainStage'))):
        e = evs[nm]; e.set_node_pos(IP(0, k * 400))
        ol = T(g, 'OpenLevel', 300, k * 400); link(e, 'then', ol, 'execute'); setv(ol, 'LevelName', lvl)
    BT.compile_blueprint(w); _BlueprintCache.invalidate(w)
    for k, (btn, nm) in enumerate((('Btn_Home', 'GoHome'), ('Btn_Retry', 'Retry'))):
        e = on_click(w, g, btn, 0, 1000 + k * 300)
        c = node(g, 'CallFunction|' + nm, 300, 1000 + k * 300); link(e, 'then', c, 'execute')
    compile_save(w, SC2_PATH)
    L('WBP_StageClear2', 'status', w.get_editor_property('status'), 'event graph', len(list(BT.find_nodes(g, ''))),
      'apply', len(list(BT.find_nodes(ga, ''))), 'vars', var_names(w))

# ---------------- BP_GameManager ----------------
def step_gm():
    gm = unreal.load_asset(GM_PATH)
    for v in ('RepSquat', 'RepStretch', 'RepJump'):
        ensure_var(gm, v, 'int')
    ensure_var(gm, 'ClearWidget', 'obj', unreal.load_object(None, SC2_CLS))
    gc = fgraph(gm, 'CountRep', True)
    fparam(gc, 'Method', 'string')
    BT.compile_blueprint(gm); _BlueprintCache.invalidate(gm)
    en = entry(gc); en.set_node_pos(IP(0, 0))
    mth = pin(en, 'Method', True)
    act = bool_or(gc, G(gc, 'BossActive', 0, 300), G(gc, 'RunStarted', 0, 420), 200, 340)
    b0 = branch(gc, en, 'then', act, 400, 0)
    prev, pp, x = b0, 'then', 700
    for k, (m, var) in enumerate((('squatup', 'RepSquat'), ('stretch', 'RepStretch'), ('jumpsquat', 'RepJump'))):
        b = branch(gc, prev, pp, str_is(gc, mth, m, x - 200, 300 + k * 60), x, k * 500)
        INC(gc, b, 'then', var, x + 300, k * 500 - 200)
        prev, pp, x = b, 'else', x + 300
    BT.compile_blueprint(gm); _BlueprintCache.invalidate(gm)
    g = BT.get_graph(gm, 'EventGraph')
    allg = list(BT.find_nodes(g, ''))
    # OSC: Get OSC Address Method ▷ CountRep ▷ Branch (BossActive)
    gm_n = [n for n in allg if title(n).lower().startswith('getoscaddressmethod')]
    if len(gm_n) != 1:
        raise RuntimeError('Get OSC Address Method nodes: %d' % len(gm_n))
    gmn = gm_n[0]
    then, nxt = pin(gmn, 'then', True), list(pin(gmn, 'then', True).list_connected_pins())
    if nxt and title(nxt[0].get_owning_node()).startswith('CountRep'):
        L('OSC already counts reps - skipped')
    else:
        if len(nxt) != 1:
            raise RuntimeError('Get OSC Address Method then has %d links' % len(nxt))
        x0, y0 = node_xy(gmn)
        cr = node(g, 'CallFunction|CountRep', x0 + 120, y0 - 260)
        link(gmn, 'ReturnValue', cr, 'Method')
        first = nxt[0]
        then.break_single_pin_link(first)
        link(then, None, cr, 'execute'); link(cr, 'then', first, None)
        L('OSC: CountRep inserted before', first.get_owning_node().get_node_title())
    # Enter: Branch (GameOverShown) True ▷ Is Valid (ClearWidget) ? GoHome : (old) Retry
    ik = []
    for n in allg:
        if isinstance(n, unreal.K2Node_InputKey):
            try:
                if str(n.get_editor_property('input_key').get_editor_property('key_name')) == 'Enter':
                    ik.append(n)
            except Exception:
                pass
    if len(ik) != 1:
        raise RuntimeError('Enter key nodes: %d' % len(ik))
    br = [p.get_owning_node() for p in pin(ik[0], 'Pressed', True).list_connected_pins()]
    if len(br) != 1 or not isinstance(br[0], unreal.K2Node_IfThenElse):
        raise RuntimeError('Enter Pressed does not go to one Branch: %s' % [str(n.get_node_title()) for n in br])
    br = br[0]
    bthen = pin(br, 'then', True); tg = list(bthen.list_connected_pins())
    if tg and ('isvalid' in title(tg[0].get_owning_node()).lower()):
        L('Enter already checks ClearWidget - skipped')
    elif len(tg) != 1:
        raise RuntimeError('Branch (GameOverShown) then has %d links' % len(tg))
    else:
        x0, y0 = node_xy(br)
        cw = G(g, 'ClearWidget', x0 + 160, y0 - 520)
        gh = node(g, 'Class|WBPStageClear2|GoHome', x0 + 760, y0 - 420); link(cw, None, gh, 'self')
        old = tg[0]
        bthen.break_single_pin_link(old)
        iv, okp, nop = valid_branch(g, br, 'then', G(g, 'ClearWidget', x0 + 160, y0 - 320), x0 + 380, y0 - 420)
        link(iv, okp, gh, 'execute'); link(iv, nop, old, None)
        L('Enter: ClearWidget check inserted before', old.get_owning_node().get_node_title())
    compile_save(gm, GM_PATH)
    L('BP_GameManager', 'status', gm.get_editor_property('status'), 'vars', [v for v in var_names(gm) if v.startswith('Rep') or v == 'ClearWidget'])

# ---------------- BP_BossArena ShowStageClear ----------------
Y0 = 93000     # this script's ShowStageClear nodes live at y 93000 .. 99000 of the arena event graph (nothing else there)
AR_VARS = [('ClearBunnyLoc', 'Vector'), ('ClearBunnyYaw', 'float'), ('ClearDroneLoc', 'Vector'), ('ClearDroneRot', 'Rotator'),
           ('ClearDroneScale', 'float'), ('ClearStar0', 'Vector'), ('ClearStar1', 'Vector'), ('ClearStar2', 'Vector'), ('ClearStarScale', 'float'),
           ('ClearCamLoc', 'Vector'), ('ClearCamRot', 'Rotator'), ('ClearCamFov', 'float'), ('ClearLoop', 'bool')]
def put_vals(obj):
    for nm, kind in AR_VARS:
        v = D[nm]
        obj.set_editor_property(nm, V(v) if kind == 'Vector' else R(v) if kind == 'Rotator' else bool(v) if kind == 'bool' else float(v))
def step_arena():
    bp = unreal.load_asset(AR_PATH)
    for nm, kind in AR_VARS:
        ensure_var(bp, nm, kind, editable=True)
    ensure_var(bp, 'ClearAnim', 'obj', unreal.AnimSequence, editable=True)
    ensure_var(bp, 'ClearWidget', 'obj', unreal.load_object(None, SC2_CLS))
    pce = BT.add_event(bp, 'PlaceClearShot', IP(0, Y0 + 200))
    BT.compile_blueprint(bp); _BlueprintCache.invalidate(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, AR_CLS))
    put_vals(cdo)
    cdo.set_editor_property('ClearAnim', unreal.load_asset(ANIMS + P.get('anim', 'Boss_Victory_V3')))
    g = BT.get_graph(bp, 'EventGraph')
    allg = list(BT.find_nodes(g, ''))
    band = [n for n in allg if Y0 <= node_xy(n)[1] < Y0 + 6000 and not isinstance(n, (unreal.K2Node_Event, unreal.K2Node_CustomEvent))]
    L('rerun: nodes deleted from the band y %d..%d' % (Y0, Y0 + 6000), len(band))
    for n in band:
        BT.delete_node(n)
    ev = [n for n in allg if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == 'ShowStageClear']
    pc_ev = [n for n in allg if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == 'PlaceClearShot']
    if len(ev) != 1 or len(pc_ev) != 1:
        raise RuntimeError('ShowStageClear events: %d, PlaceClearShot events: %d' % (len(ev), len(pc_ev)))
    ev, pce = ev[0], pc_ev[0]
    pce.set_node_pos(IP(0, Y0 + 200))
    for n in owned_nodes(pce):
        BT.delete_node(n)
    y = Y0 + 200; x = 300
    def GV(var, xx, yy):
        return G(g, var, xx, yy)
    def PCp(xx, yy):
        return pin(T(g, 'PC', xx, yy), 'ReturnValue', True)
    # bunny: shown, placed, animation
    h = EXT(g, 'AHide', GV('Bunny', x, y + 200), x + 200, y); setv(h, 'bNewHidden', 'false'); EX(pce, h); x += 450
    mr = node(g, TID['MakeRot'], x, y + 360); link(GV('ClearBunnyYaw', x - 200, y + 400), None, mr, 'Yaw')
    a = EXT(g, 'ASetLR', GV('Bunny', x, y + 200), x + 200, y); EX(h, a)
    link(GV('ClearBunnyLoc', x, y + 520), None, a, 'NewLocation'); link(opin(mr, 'ReturnValue'), None, a, 'NewRotation'); setv(a, 'bTeleport', 'true'); x += 500
    mesh = dpin(EXT(g, 'BMesh', GV('Bunny', x, y + 300), x + 180, y + 300))
    pa = T(g, 'PlayAnim', x + 400, y); EX(a, pa); link(mesh, None, pa, 'self')
    link(GV('ClearAnim', x + 200, y + 460), None, pa, 'NewAnimToPlay'); link(GV('ClearLoop', x + 200, y + 560), None, pa, 'bLooping'); x += 700
    pr = T(g, 'SetRate', x, y); EX(pa, pr); link(dpin(EXT(g, 'BMesh', GV('Bunny', x - 200, y + 300), x - 20, y + 300)), None, pr, 'self'); setv(pr, 'Rate', '1.0'); x += 400
    # drone beside it, smaller, + the stun stars
    d = EXT(g, 'ASetLR', GV('Drone', x, y + 200), x + 200, y); EX(pr, d)
    link(GV('ClearDroneLoc', x, y + 360), None, d, 'NewLocation'); link(GV('ClearDroneRot', x, y + 460), None, d, 'NewRotation'); setv(d, 'bTeleport', 'true'); x += 500
    mv = node(g, TID['MakeVec'], x, y + 360)
    for c in ('X', 'Y', 'Z'):
        link(GV('ClearDroneScale', x - 200, y + 400), None, mv, c)
    ds = node(g, find_tid(g, 'SetActorScale3D', 'Transformation|SetActorScale3D'), x + 200, y); EX(d, ds)
    link(GV('Drone', x, y + 220), None, ds, 'self'); link(opin(mv, 'ReturnValue'), None, ds, 'NewScale3D'); x += 450
    prev = ds
    for k in range(3):
        loc = op(g, 'Add', GV('ClearDroneLoc', x - 200, y + 360), GV('ClearStar%d' % k, x - 200, y + 460), x, y + 400)
        sl = EXT(g, 'CSetLoc', GV('Star%d' % k, x, y + 220), x + 200, y); EX(prev, sl); link(loc, None, sl, 'NewLocation'); x += 420
        mvs = node(g, TID['MakeVec'], x, y + 360)
        for c in ('X', 'Y', 'Z'):
            link(GV('ClearStarScale', x - 200, y + 400), None, mvs, c)
        ss = node(g, find_tid(g, 'SetWorldScale3D', 'Transformation|SetWorldScale3D'), x + 200, y); EX(sl, ss)
        link(GV('Star%d' % k, x, y + 220), None, ss, 'self'); link(opin(mvs, 'ReturnValue'), None, ss, 'NewScale'); x += 420
        sv = EXT(g, 'CVis', GV('Star%d' % k, x, y + 220), x + 200, y); EX(ss, sv); setv(sv, 'bNewVisibility', 'true'); x += 420
        prev = sv
    # camera: ExitCam on the clear shot, no tracking, view target = this arena (a cut)
    ct = SET(g, prev, 'then', 'CamTrack', x, y, lit='false'); x += 300
    cl = EXT(g, 'CSetLR', GV('ExitCam', x, y + 220), x + 200, y); EX(ct, cl)
    link(GV('ClearCamLoc', x, y + 360), None, cl, 'NewLocation'); link(GV('ClearCamRot', x, y + 460), None, cl, 'NewRotation'); x += 500
    fv = EXT(g, 'FOV', GV('ExitCam', x, y + 220), x + 200, y); EX(cl, fv); link(GV('ClearCamFov', x, y + 380), None, fv, 'InFieldOfView'); x += 450
    # ShowStageClear: PlaceClearShot ▷ view target ▷ widget (second row)
    y = Y0 + 1400; x = 300
    head = node(g, 'CallFunction|PlaceClearShot', x, y); x += 350
    ao = T(g, 'ActorOf', x + 100, y); EX(head, ao); setv(ao, 'ActorClass', AR_CLS); x += 400
    vt = T(g, 'ViewBlend', x + 200, y); EX(ao, vt); link(PCp(x, y + 300), None, vt, 'self'); link(opin(ao, 'ReturnValue'), None, vt, 'NewViewTarget'); x += 500
    # widget
    cw = T(g, 'CreateW', x + 200, y); EX(vt, cw); set_cls(cw, 'Class', SC2_CLS); link(PCp(x, y + 300), None, cw, 'OwningPlayer'); x += 550
    s1 = SET(g, cw, 'then', 'ClearWidget', x, y, val=opin(cw, 'ReturnValue')); x += 350
    wref = pin(s1, 'Output_Get', True) if any(str(p.get_pin_name()) == 'Output_Get' for p in pins(s1, OUT)) else opin(cw, 'ReturnValue')
    def mgr(xx, yy):
        return dpin(EXT(g, 'MgrRef', GV('PlayerRef', xx, yy), xx + 180, yy))
    prev = s1
    for wv, gv in (('SquatReps', 'RepSquat'), ('StretchReps', 'RepStretch'), ('JumpReps', 'RepJump')):
        sn = node(g, 'Class|WBPStageClear2|Set' + wv, x, y); link(wref, None, sn, 'self'); EX(prev, sn)
        gn = node(g, 'Class|BPGameManager|Get' + gv, x - 60, y + 420); link(mgr(x - 460, y + 420), None, gn, 'self')
        link(dpin(gn), None, sn, wv); prev, x = sn, x + 500
    ap = node(g, 'Class|WBPStageClear2|ApplyRecord', x, y); link(wref, None, ap, 'self'); EX(prev, ap); x += 400
    av = EXT(g, 'AddVP', wref, x, y); EX(ap, av); setv(av, 'ZOrder', '50'); x += 400
    sc = node(g, 'Class|BPGameManager|SetClearWidget', x + 400, y); link(mgr(x, y + 320), None, sc, 'self'); EX(av, sc); link(wref, None, sc, 'ClearWidget'); x += 700
    gs = EXT(g, 'SetGOShown', mgr(x, y + 320), x + 400, y); EX(sc, gs); setv(gs, 'GameOverShown', 'true'); x += 700
    bh = node(g, find_tid(g, 'GetBtn_Home', 'WBPStageClear2|GetBtn_Home'), x, y + 420); link(wref, None, bh, 'self')
    im = T(g, 'InputGameUI', x + 200, y); EX(gs, im); link(PCp(x, y + 300), None, im, 'PlayerController')
    link(dpin(bh), None, im, 'InWidgetToFocus'); setv(im, 'bHideCursorDuringCapture', 'false'); x += 500
    mc = EXT(g, 'Cursor', PCp(x, y + 300), x + 200, y); EX(im, mc); setv(mc, 'bShowMouseCursor', 'true')
    # swap: the old chain goes, the event runs the new one
    old = owned_nodes(ev)
    for n in old:
        BT.delete_node(n)
    EX(ev, head)
    L('ShowStageClear rebuilt, old nodes', len(old))
    compile_save(bp, AR_PATH)
    # the open level's arena gets the new values (a new variable is 0 there until the level is reloaded)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    inst = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.get_class().get_path_name() == AR_CLS]
    for a in inst:
        put_vals(a); a.set_editor_property('ClearAnim', cdo.get_editor_property('ClearAnim'))
    L('BP_BossArena', 'status', bp.get_editor_property('status'), 'world', world.get_name(), 'instances', len(inst),
      'cam', cdo.get_editor_property('ClearCamLoc'), 'anim', cdo.get_editor_property('ClearAnim'))

try:
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for s in P['steps']:
        L('step', s)
        {'widget': step_widget, 'gm': step_gm, 'arena': step_arena}[s]()
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
