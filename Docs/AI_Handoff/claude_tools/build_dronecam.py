# build_dronecam.py - boss intro: a camera shot of the drone bursting in through the window (12/03 evening, HANDOFF 28).
# Editor Python, not during Play, on a map WITHOUT a BP_BossArena (L_JellyRoom / L_Art) -> L_MainStage follows the class defaults.
# BP_BossArena:
#   function IntroCamUpdate(Dt), called from Event Tick (Branch IntroStarted -> IntroCamUpdate -> BunnyPush ...):
#     Branch (IntroCamOn) -> ExitCam Set World Location (VInterp To Constant (ExitCam location, IntroCamGoal, Dt, IntroCamMove))
#     -> Branch (Drone location Y >= IntroDroneInY = the drone is inside the room)
#     -> ExitCam Set World Rotation (RInterp To (ExitCam rotation, Find Look at Rotation (ExitCam location, Drone location + IntroLookOff),
#        Dt, IntroTurnSpeed))
#   event StartIntro, three inserts, each behind Branch (TalkCamOn AND DroneCamOn) (False = as before):
#     (1) after 'Delay 0.8' (right before the drone is put outside the window): a cut to the window - ExitCam on WinCamLoc / WinCamRot,
#         FOV WinCamFov, IntroCamGoal = WinCamLoc, IntroCamMove 0, IntroTurnSpeed = WinTurnSpeed, IntroCamOn true
#         -> the camera holds on the window until the drone is inside, then turns with it until it stops in front of the camera
#     (2) after 'Set IntroState 6' (the drone has stopped, before the shake): IntroCamGoal = FaceCamEnd,
#         IntroCamMove = Distance (ExitCam location, FaceCamEnd) / FaceCamTime -> a slow push toward its face (eyes red, its line)
#     (3) before 'Turn To Front' (the bunny turns around): IntroCamOn false, ExitCam back on TalkCamLoc / TalkCamRot / TalkCamFov (a cut)
#   The view is already this arena (ExitCam) since the talk cam (build_talkcam.py), so moving ExitCam is the cut.
# Values (pie_dronecam_preview.py, candidate F1): camera on the deck front right of the stairs, 1560 from the window, looking up at it
#   (window center + pitch -4, yaw +10: the window left of the middle, room on the right where the drone goes), FOV 60;
#   the drone stops 830 in front of it -> push 140 toward the face in FaceCamTime s.
# Steps (STEPS on the py line, default all): 'vars', 'func', 'tick', 'graph', 'save', 'check'
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_dronecam.py',encoding='utf-8').read(), {})
# Result: log 'CLAUDE| BDC', Saved/ClaudeSurvey/dronecam/build_dronecam.json
import unreal, json, os, traceback
ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BDC ' + s)
try:
    STEPS
except NameError:
    STEPS = ['vars', 'func', 'tick', 'graph', 'save', 'check']
ARENA = '/Game/_Jelly/Blueprints/BP_BossArena'
ACLS = ARENA + '.BP_BossArena_C'
OUTJ = ROOT + 'Saved/ClaudeSurvey/dronecam/build_dronecam.json'
VALS = {
    'DroneCamOn': ('bool', True), 'IntroCamOn': ('bool', False), 'IntroCamGoal': ('Vector', (0.0, 0.0, 0.0)), 'IntroCamMove': ('float', 0.0),
    'IntroTurnSpeed': ('float', 8.0), 'IntroLookOff': ('Vector', (0.0, 0.0, 15.0)), 'IntroDroneInY': ('float', -1300.0),
    'WinCamLoc': ('Vector', (51600.0, 180.0, 560.0)), 'WinCamRot': ('Rotator', (0.0, 16.24, -67.58)), 'WinCamFov': ('float', 60.0),
    'WinTurnSpeed': ('float', 8.0), 'FaceCamEnd': ('Vector', (51726.5, 149.6, 611.6)), 'FaceCamTime': ('float', 2.0)}
ORDER = ['DroneCamOn', 'IntroCamOn', 'IntroCamGoal', 'IntroCamMove', 'IntroTurnSpeed', 'IntroLookOff', 'IntroDroneInY', 'WinCamLoc',
         'WinCamRot', 'WinCamFov', 'WinTurnSpeed', 'FaceCamEnd', 'FaceCamTime']
TID = {'Branch': 'Utilities|FlowControl|Branch', 'And': 'Math|Boolean|ANDBoolean', 'Add': 'Utilities|Operators|Add',
       'Div': 'Utilities|Operators|Divide', 'Ge': 'Utilities|Operators|GreaterEqual(>=)', 'BreakVec': 'Math|Vector|BreakVector',
       'Dist': 'Math|Vector|Distance(Vector)', 'LookAt': 'Math|Rotator|FindLookatRotation', 'RInterp': 'Math|Interpolation|RInterpTo',
       'ALoc': 'Transformation|GetActorLocation', 'CLoc': 'Transformation|GetWorldLocation', 'CRot': 'Transformation|GetWorldRotation',
       'CSetLoc': 'Transformation|SetWorldLocation', 'CSetRot': 'Transformation|SetWorldRotation',
       'CSetLR': 'Transformation|SetWorldLocationAndRotation', 'FOV': 'Camera|SetFieldOfView'}
MADE = []
_node0 = node
def node(graph, tid, x, y):
    n = _node0(graph, tid, x, y)
    MADE.append(n)
    return n
def T(g, key, x, y):
    return node(g, TID.get(key, key), x, y)
def dpin(n):
    for p in pins(n, OUT):
        if 'exec' not in str(p.get_pin_type_display_string()).lower():
            return p
    raise RuntimeError('no data out on ' + str(n.get_node_title()))
def put(n, pname, v):
    if isinstance(v, unreal.BlueprintGraphPin):
        link(v, None, n, pname)
    elif v is not None:
        setv(n, pname, v)
def EX(a, b, apin=None, bpin=None):
    pa = pin(a, apin, True) if apin else exec_pin(a, True)
    pb = pin(b, bpin) if bpin else exec_pin(b)
    if not pa.try_create_connection(pb):
        raise RuntimeError('exec link failed %s.%s -> %s.%s' % (a.get_node_title(), pa.get_pin_name(), b.get_node_title(), pb.get_pin_name()))
    return b
def GV(g, var, x, y):
    return dpin(get_self(g, var, x, y))
def EXT(g, key, obj, x, y):
    n = T(g, key, x, y)
    link(obj, None, n, 'self')
    return n
def SV(g, prev, var, val, x, y, apin=None):
    n = set_self(g, var, x, y)
    EX(prev, n, apin)
    put(n, var, val)
    return n
def OP(g, kind, a, b, x, y):
    n = T(g, kind, x, y)
    put(n, 'A', a); put(n, 'B', b)
    return pin(n, 'ReturnValue', True)
def title(n):
    return str(n.get_node_title()).lower().replace(' ', '').replace('\n', '')
def npos(n):
    v = BT.get_node_infos([n])[0].position
    return int(v.x), int(v.y)
def exec_outs(n):
    return [p for p in pins(n, OUT) if 'exec' in str(p.get_pin_type_display_string()).lower()]
def chain(ev):
    order, seen, stack = [], set(), [ev]
    while stack:
        n = stack.pop(0)
        k = n.get_path_name()
        if k in seen:
            continue
        seen.add(k); order.append(n)
        nxt = []
        for p in exec_outs(n):
            for q in p.list_connected_pins():
                nxt.append(q.get_owning_node())
        stack = nxt + stack
    return order
def both_on(g, x, y):
    return OP(g, 'And', GV(g, 'TalkCamOn', x, y), GV(g, 'DroneCamOn', x, y + 110), x + 200, y + 40)
def cam_cut(g, prev, prevpin, loc_var, rot_var, fov_var, x, y):
    cam = GV(g, 'ExitCam', x, y + 220)
    c1 = EXT(g, 'CSetLR', cam, x + 200, y); EX(prev, c1, prevpin)
    link(GV(g, loc_var, x, y + 360), None, c1, 'NewLocation'); link(GV(g, rot_var, x, y + 480), None, c1, 'NewRotation')
    setv(c1, 'bTeleport', 'true')
    c2 = EXT(g, 'FOV', GV(g, 'ExitCam', x + 500, y + 220), x + 700, y); EX(c1, c2)
    link(GV(g, fov_var, x + 500, y + 360), None, c2, 'InFieldOfView')
    return c2
def V(kind, v):
    if kind == 'Vector':
        return unreal.Vector(*v)
    if kind == 'Rotator':
        return unreal.Rotator(roll=v[0], pitch=v[1], yaw=v[2])
    return v

def step_vars():
    bp = unreal.load_asset(ARENA)
    have = var_names(bp)
    for nm in ORDER:
        if nm not in have:
            BT.add_variable(bp, nm, VALS[nm][0], None, None)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ACLS))
    for nm in ORDER:
        kind, v = VALS[nm]
        cdo.set_editor_property(nm, V(kind, v))
    L('vars', [v for v in var_names(bp) if v in VALS])

def step_func():
    bp = unreal.load_asset(ARENA)
    g = fgraph(bp, 'IntroCamUpdate', True)
    fparam(g, 'Dt', 'float')
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    g = BT.get_graph(bp, 'IntroCamUpdate')
    en = entry(g); en.set_node_pos(IP(0, 0)); dt = pin(en, 'Dt', True)
    b0 = T(g, 'Branch', 300, 0); EX(en, b0); link(GV(g, 'IntroCamOn', 100, 220), None, b0, 'Condition')
    # location: VInterp To Constant toward IntroCamGoal
    vi = node(g, find_any(g, [('VInterpToConstant', 'Math|Interpolation|VInterpToConstant'), ('VInterp To Constant', 'VInterpToConstant')]), 900, 300)
    link(dpin(EXT(g, 'CLoc', GV(g, 'ExitCam', 500, 300), 700, 300)), None, vi, 'Current')
    link(GV(g, 'IntroCamGoal', 700, 420), None, vi, 'Target'); link(dt, None, vi, 'DeltaTime')
    link(GV(g, 'IntroCamMove', 700, 540), None, vi, 'InterpSpeed')
    sl = EXT(g, 'CSetLoc', GV(g, 'ExitCam', 900, -200), 1200, 0); EX(b0, sl, 'then')
    link(pin(vi, 'ReturnValue', True), None, sl, 'NewLocation'); setv(sl, 'bTeleport', 'true')
    # turn only while the drone is inside the room
    dl = dpin(EXT(g, 'ALoc', GV(g, 'Drone', 1300, 400), 1500, 400))
    bv = T(g, 'BreakVec', 1750, 400); link(dl, None, bv, 'InVec')
    inside = OP(g, 'Ge', pin(bv, 'Y', True), GV(g, 'IntroDroneInY', 1750, 560), 2000, 420)
    b1 = T(g, 'Branch', 2200, 0); EX(sl, b1); link(inside, None, b1, 'Condition')
    tgt = OP(g, 'Add', dpin(EXT(g, 'ALoc', GV(g, 'Drone', 2200, 700), 2400, 700)), GV(g, 'IntroLookOff', 2400, 820), 2650, 720)
    la = T(g, 'LookAt', 2900, 560)
    link(dpin(EXT(g, 'CLoc', GV(g, 'ExitCam', 2500, 520), 2700, 520)), None, la, 'Start'); link(tgt, None, la, 'Target')
    ri = T(g, 'RInterp', 3200, 420)
    link(dpin(EXT(g, 'CRot', GV(g, 'ExitCam', 2800, 380), 3000, 380)), None, ri, 'Current')
    link(pin(la, 'ReturnValue', True), None, ri, 'Target'); link(dt, None, ri, 'DeltaTime')
    link(GV(g, 'IntroTurnSpeed', 3000, 700), None, ri, 'InterpSpeed')
    sr = EXT(g, 'CSetRot', GV(g, 'ExitCam', 3200, -200), 3500, 0); EX(b1, sr, 'then')
    link(pin(ri, 'ReturnValue', True), None, sr, 'NewRotation'); setv(sr, 'bTeleport', 'true')
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    L('IntroCamUpdate built', len(BT.find_nodes(g, '')), 'nodes')

def step_tick():
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'EventGraph')
    allg = list(BT.find_nodes(g, ''))
    if any(title(n).startswith('introcamupdate') for n in allg):
        L('tick: already calls IntroCamUpdate'); return
    ev = [n for n in allg if isinstance(n, unreal.K2Node_Event) and title(n) == 'eventtick']
    if len(ev) != 1:
        raise RuntimeError('Event Tick found %d times' % len(ev))
    ev = ev[0]
    br = [q.get_owning_node() for q in exec_pin(ev, True).list_connected_pins()]
    if len(br) != 1 or title(br[0]) != 'branch':
        raise RuntimeError('Event Tick is not followed by one Branch: %s' % [title(n) for n in br])
    br = br[0]
    cond = [q.get_owning_node() for q in pin(br, 'Condition').list_connected_pins()]
    if len(cond) != 1 or title(cond[0]) not in ('introstarted', 'getintrostarted'):
        raise RuntimeError('the Tick branch is not IntroStarted: %s' % [title(n) for n in cond])
    then = pin(br, 'then', True)
    nx = then.list_connected_pins()
    if len(nx) != 1 or not title(nx[0].get_owning_node()).startswith('bunnypush'):
        raise RuntimeError('Branch IntroStarted True is not BunnyPush: %s' % [title(q.get_owning_node()) for q in nx])
    nx = nx[0]
    x, y = npos(br)
    cu = node(g, 'CallFunction|IntroCamUpdate', x + 60, y + 330)
    link(pin(ev, 'DeltaSeconds', True), None, cu, 'Dt')
    R['rewired_tick'] = True
    then.break_pin_links()
    link(then, None, exec_pin(cu), None)
    link(exec_pin(cu, True), None, nx, None)
    L('tick: Branch IntroStarted -> IntroCamUpdate ->', nx.get_owning_node().get_name())

def step_graph():
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'EventGraph')
    if BT.find_nodes(g, 'WinCamLoc'):
        L('graph skipped (WinCamLoc already used)')
        return
    ev = [n for n in BT.find_nodes(g, 'StartIntro') if isinstance(n, unreal.K2Node_CustomEvent)]
    if len(ev) != 1:
        raise RuntimeError('StartIntro event not found once: %d' % len(ev))
    order = chain(ev[0])
    def first(prefix, after=None):
        lst = order[order.index(after) + 1:] if after is not None else order
        for n in lst:
            if title(n).startswith(prefix):
                return n
        raise RuntimeError('%s not in StartIntro' % prefix)
    def only_src(n):
        src = exec_pin(n).list_connected_pins()
        if len(src) != 1:
            raise RuntimeError('%s has %d exec inputs' % (n.get_name(), len(src)))
        return src[0]
    tp = first('turntoplayer')
    spawn = first('setactorlocationandrotation', tp)            # the drone is put outside the window
    src1 = only_src(spawn)
    if not title(src1.get_owning_node()).startswith('delay'):
        raise RuntimeError('before the drone spawn is %s, not a Delay' % src1.get_owning_node().get_node_title())
    shake = first('playworldcamerashake', spawn)
    src2 = only_src(shake)
    if not title(src2.get_owning_node()).startswith('setintrostate'):
        raise RuntimeError('before the shake is %s, not Set IntroState' % src2.get_owning_node().get_node_title())
    ttf = first('turntofront', shake)
    src3 = only_src(ttf)
    if not title(src3.get_owning_node()).startswith('delay'):
        raise RuntimeError('before Turn To Front is %s, not a Delay' % src3.get_owning_node().get_node_title())
    L('targets', spawn.get_name(), shake.get_name(), ttf.get_name())
    # (1) window cut
    x, y = npos(spawn); y += 700
    b1 = T(g, 'Branch', x, y); link(both_on(g, x - 400, y + 200), None, b1, 'Condition')
    c1 = cam_cut(g, b1, 'then', 'WinCamLoc', 'WinCamRot', 'WinCamFov', x + 250, y)
    s1 = SV(g, c1, 'IntroCamGoal', GV(g, 'WinCamLoc', x + 1150, y + 220), x + 1350, y)
    s2 = SV(g, s1, 'IntroCamMove', '0.0', x + 1650, y)
    s3 = SV(g, s2, 'IntroTurnSpeed', GV(g, 'WinTurnSpeed', x + 1950, y + 220), x + 2150, y)
    s4 = SV(g, s3, 'IntroCamOn', 'true', x + 2450, y)
    # (2) push toward the face
    x, y = npos(shake); y += 700
    b2 = T(g, 'Branch', x, y); link(both_on(g, x - 400, y + 200), None, b2, 'Condition')
    f1 = SV(g, b2, 'IntroCamGoal', GV(g, 'FaceCamEnd', x + 250, y + 220), x + 450, y, 'then')
    dn = T(g, 'Dist', x + 1050, y + 400)
    link(dpin(EXT(g, 'CLoc', GV(g, 'ExitCam', x + 600, y + 380), x + 800, y + 380)), None, dn, 'V1')
    link(GV(g, 'FaceCamEnd', x + 800, y + 500), None, dn, 'V2')
    dist = pin(dn, 'ReturnValue', True)
    spd = OP(g, 'Div', dist, GV(g, 'FaceCamTime', x + 1050, y + 560), x + 1300, y + 420)
    f2 = SV(g, f1, 'IntroCamMove', spd, x + 1500, y)
    # (3) back to the talk camera
    x, y = npos(ttf); y += 700
    b3 = T(g, 'Branch', x, y); link(both_on(g, x - 400, y + 200), None, b3, 'Condition')
    o1 = SV(g, b3, 'IntroCamOn', 'false', x + 250, y, 'then')
    c3 = cam_cut(g, o1, None, 'TalkCamLoc', 'TalkCamRot', 'TalkCamFov', x + 550, y)
    # every new node is made and wired inside -> cut the three old white wires and put the new pieces in between
    R['rewired'] = True
    for src, br, last in ((src1, b1, s4), (src2, b2, f2), (src3, b3, c3)):
        dst = [q for q in src.list_connected_pins()]
        if len(dst) != 1:
            raise RuntimeError('%s exec out has %d links' % (src.get_owning_node().get_name(), len(dst)))
        dst = dst[0]
        src.break_pin_links()
        link(src, None, exec_pin(br), None)
        link(exec_pin(last, True), None, dst, None)
        link(pin(br, 'else', True), None, dst, None)
        L('inserted after', src.get_owning_node().get_name(), 'before', dst.get_owning_node().get_name())
    L('graph done, new nodes', len(MADE))

def node_errors(bp):
    errs = []; total = 0
    for gn in ('EventGraph', 'IntroCamUpdate'):
        for n in BT.find_nodes(BT.get_graph(bp, gn), ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append([gn, n.get_name(), str(n.get_node_title()), em[:160]])
    return total, errs

def step_save():
    bp = unreal.load_asset(ARENA)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    total, errs = node_errors(bp)
    L('compile status', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:6])
    if errs or 'ERROR' in str(bp.get_editor_property('status')).upper():
        raise RuntimeError('compile errors - not saved')
    unreal.EditorAssetLibrary.save_asset(ARENA, only_if_is_dirty=False)
    L('saved', ARENA)

def step_check():
    cdo = unreal.get_default_object(unreal.load_class(None, ACLS))
    C = {k: str(cdo.get_editor_property(k)) for k in ORDER}
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'EventGraph')
    C['wincam_nodes'] = len(BT.find_nodes(g, 'WinCamLoc'))
    C['introcamupdate_calls'] = len([n for n in BT.find_nodes(g, 'IntroCamUpdate')])
    dirty = []
    for fn in ('get_dirty_content_packages', 'get_dirty_map_packages'):
        dirty += [p.get_name() for p in getattr(unreal.EditorLoadingAndSavingUtils, fn)()]
    C['dirty'] = dirty
    C['world'] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    R['check'] = C
    L('check', json.dumps(C, ensure_ascii=False))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, ACLS)) and any(s in STEPS for s in ('vars', 'func', 'tick', 'graph', 'save')):
        raise RuntimeError('the open map %s has a BP_BossArena - open L_JellyRoom or L_Art first' % W.get_name())
    L('steps', STEPS, 'world', W.get_name())
    for s, fn in [('vars', step_vars), ('func', step_func), ('tick', step_tick), ('graph', step_graph), ('save', step_save), ('check', step_check)]:
        if s in STEPS:
            fn()
    L('DONE errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
    if MADE and any(s in STEPS for s in ('func', 'tick', 'graph')):
        if R.get('rewired') or R.get('rewired_tick'):
            L('failed while rewiring - BP_BossArena NOT saved; do not save it, close the editor without saving it or fix by hand')
        else:
            k = 0
            for n in reversed(MADE):
                try:
                    BT.delete_node(n); k += 1
                except Exception:
                    pass
            L('rollback: deleted', k, 'new nodes (old wires untouched)')
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
