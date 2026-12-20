# build_ground.py - BP_Bunny keeps its feet on the floor (12/03, HANDOFF 27). Editor Python, not during Play, on a map WITHOUT a BP_Bunny
# (L_Art at editor start) -> L_JellyRoom / L_MainStage keep following the class defaults of the new variables.
# Why: every bunny anim has its own foot height (run ~0, idle +7.4, warmup +5.6, squat +4.3 .. +7.2, boss anims +9 .. +10.6 with the
#   mesh at Z 14), and the floors differ (main belts 8.2 above the bunny's ground Z, tutorial belts 7.6 .. 11.2, boss deck 7 .. 13).
# What: function UpdateGround(Dt), called at the end of Event Tick:
#   1) the anim playing now (Get Anim Instance -> Cast To AnimSingleNodeInstance -> Get Animation Asset) -> GroundAnim (None if the cast fails)
#   2) floor under the bunny: Sphere Trace By Channel (Visibility, mesh triangles, radius GroundRadius) from ground Z + GroundUp down to
#      ground Z - GroundDown (ground Z = actor Z - JumpZ, so jumps do not count); hit height - ground Z between FloorMin and FloorMax
#      -> FloorRel eases to it (FloorInterp), otherwise FloorRel stays (gaps, the hole between deck plates, the far side of a lane change)
#   3) GroundDrop eases (DropInterp) to the anim's entry in GroundDrops (GroundAnims has the same order), 0 for anims not in the list
#   4) mesh relative location = (0, 0, MeshBaseZ - GroundDrop + FloorRel - FloorRef)
# GroundDrops = how far the anim's lowest point (feet, or the body for anims that lie down) is above the floor with the mesh at Z 14 on
#   a main-stage belt (anim_ground_table.py: min(feet p05, body min)), plus RUN_SINK for the run anims (their feet go 2 into the belt
#   at contact, the user saw them float)
# Steps (STEPS on the py line, default all): 'vars', 'data', 'func', 'tick', 'save', 'check'
# 12/03 evening: build_scared.py adds 'Get Curve Value (GroundDrop)' to the drop target in UpdateGround -> after re-running 'func' here,
#   run build_scared.py STEPS=['ground', 'save'] again (and 'data' keeps the CURVED anims at 0)
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_ground.py',encoding='utf-8').read())
# Result: log 'CLAUDE| BGR', Saved/ClaudeSurvey/floor/build_ground.json
import unreal, json, os, traceback
ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BGR ' + s)
try:
    STEPS
except NameError:
    STEPS = ['vars', 'data', 'func', 'tick', 'save', 'check']
BUNNY = '/Game/_Jelly/Blueprints/BP_Bunny'
BCLS = BUNNY + '.BP_Bunny_C'
ANIMS = '/Game/_SourceArt/bunny_v3/Anims/'
RUN = ['A_Run_V3', 'Left_Strafe_V3', 'Right_Strafe_V3', 'Running_Slide_V3']
RUN_SINK = 2.0
CURVED = ['Stumble_Backwards_V3']   # 12/03 evening: these anims carry their per-time drop as the anim curve 'GroundDrop' (anim_ground_curve.py,
                                    # build_scared.py) -> their table entry stays 0 (UpdateGround adds the curve to the table value)
TABLE = ROOT + 'Saved/ClaudeSurvey/floor/anim_ground.json'
OUTJ = ROOT + 'Saved/ClaudeSurvey/floor/build_ground.json'
FLOATS = [('GroundDrop', 0.0), ('FloorRel', 8.2), ('FloorRef', 8.2), ('MeshBaseZ', 14.0), ('GroundRadius', 10.0), ('GroundUp', 45.0),
          ('GroundDown', 30.0), ('FloorMin', 1.0), ('FloorMax', 16.0), ('FloorInterp', 12.0), ('DropInterp', 12.0)]
MADE = []
_node0 = node
def node(graph, tid, x, y):
    n = _node0(graph, tid, x, y)
    MADE.append(n)
    return n
def dpin(n):
    for p in pins(n, OUT):
        if 'exec' not in str(p.get_pin_type_display_string()).lower():
            return p
    raise RuntimeError('no data out on ' + str(n.get_node_title()))
def has_exec(n):
    return any('exec' in str(p.get_pin_type_display_string()).lower() for p in n.list_all_pins())
def EX(a, b, apin=None, bpin=None):
    pa = pin(a, apin, True) if apin else exec_pin(a, True)
    pb = pin(b, bpin) if bpin else exec_pin(b)
    if not pa.try_create_connection(pb):
        raise RuntimeError('exec link failed %s.%s -> %s.%s' % (a.get_node_title(), pa.get_pin_name(), b.get_node_title(), pb.get_pin_name()))
    return b
def put(n, pname, v):
    if isinstance(v, unreal.BlueprintGraphPin):
        link(v, None, n, pname)
    elif v is not None:
        setv(n, pname, v)
def OPX(g, sym, a, b, x, y):
    n = node(g, find_tid(g, sym, 'Utilities|Operators|' + sym), x, y)
    put(n, 'A', a); put(n, 'B', b)
    return opin(n, 'ReturnValue')
def GV(g, var, x, y):
    return dpin(get_self(g, var, x, y))
def node_errors(bp, graphs):
    errs = []; total = 0
    for gn in graphs:
        g = BT.get_graph(bp, gn)
        for n in BT.find_nodes(g, ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append([gn, n.get_name(), str(n.get_node_title()), em[:160]])
    return total, errs

def step_vars():
    bp = unreal.load_asset(BUNNY)
    have = var_names(bp)
    for nm, _ in FLOATS:
        if nm not in have:
            BT.add_variable(bp, nm, 'float', None, None)
    if 'GroundOn' not in have:
        BT.add_variable(bp, 'GroundOn', 'bool', None, None)
    aa = unreal.AnimationAsset.static_class()
    if 'GroundAnim' not in have:
        BT.add_object_variable(bp, 'GroundAnim', aa, None, None)
    if 'GroundAnims' not in have:
        BT.add_object_variable(bp, 'GroundAnims', aa, None, ContainerType.ARRAY)
    if 'GroundDrops' not in have:
        BT.add_variable(bp, 'GroundDrops', 'float', None, ContainerType.ARRAY)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, BCLS))
    for nm, v in FLOATS:
        cdo.set_editor_property(nm, v)
    cdo.set_editor_property('GroundOn', True)
    L('vars', [v for v in var_names(bp) if v.startswith(('Ground', 'Floor', 'MeshBase'))])

def step_data():
    # fresh table from the anims (anim_ground_table.py writes TABLE)
    exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/anim_ground_table.py', encoding='utf-8').read(), {})
    T = json.load(open(TABLE, encoding='utf-8'))
    anims, drops, rows = [], [], []
    for nm in sorted(T):
        t = T[nm]
        low = min(t['p05'], t['body_min_gap'])
        d = round(low + (RUN_SINK if nm in RUN else 0.0), 2)
        if nm in CURVED:
            d = 0.0
        a = unreal.load_asset(ANIMS + nm)
        if a is None:
            continue
        anims.append(a); drops.append(d); rows.append([nm, t['p05'], t['body_min_gap'], d])
    cdo = unreal.get_default_object(unreal.load_class(None, BCLS))
    cdo.set_editor_property('GroundAnims', anims)
    cdo.set_editor_property('GroundDrops', drops)
    R['table'] = rows
    L('data', len(anims), json.dumps(rows, ensure_ascii=False))

def step_func():
    bp = unreal.load_asset(BUNNY)
    g = fgraph(bp, 'UpdateGround', True)
    fparam(g, 'Dt', 'float')
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    en = entry(g); en.set_node_pos(IP(0, 0)); dt = pin(en, 'Dt', True)
    # Branch (GroundOn)
    b0 = node(g, 'Utilities|FlowControl|Branch', 260, 0); EX(en, b0); put(b0, 'Condition', GV(g, 'GroundOn', 60, 200))
    # the anim playing now -> GroundAnim (None when the mesh does not play a single anim)
    mesh = GV(g, 'SkeletalMesh', 300, 360)
    gi = node(g, 'Components|SkeletalMesh|GetAnimInstance', 520, 360); link(mesh, None, gi, 'self')
    iv = node(g, 'Utilities|Casting|CastToAnimSingleNodeInstance', 560, 0); EX(b0, iv, 'then')
    link(opin(gi, 'ReturnValue'), None, iv, 'Object')
    sni = opin(iv, 'As')
    ga = node(g, 'Animation|GetAnimationAsset', 860, 300); link(sni, None, ga, 'self')
    s1 = set_self(g, 'GroundAnim', 1160, -120); MADE.append(s1)
    if has_exec(ga):
        EX(iv, ga, 'then'); EX(ga, s1)
    else:
        EX(iv, s1, 'then')
    link(pin(ga, 'ReturnValue', True), None, s1, 'GroundAnim')
    s2 = set_self(g, 'GroundAnim', 1160, 120); MADE.append(s2); EX(iv, s2, 'CastFailed')
    # floor under the bunny
    al = node(g, 'Transformation|GetActorLocation', 900, 560)
    bv = node(g, 'Math|Vector|BreakVector', 1120, 560); link(al, 'ReturnValue', bv, 'InVec')
    gz = OPX(g, 'Subtract', pin(bv, 'Z', True), GV(g, 'JumpZ', 1120, 760), 1340, 640)
    zs = OPX(g, 'Add', gz, GV(g, 'GroundUp', 1340, 820), 1560, 700)
    ze = OPX(g, 'Subtract', gz, GV(g, 'GroundDown', 1340, 920), 1560, 860)
    st = node(g, 'Math|Vector|MakeVector', 1780, 600); link(bv, 'X', st, 'X'); link(bv, 'Y', st, 'Y'); put(st, 'Z', zs)
    ed = node(g, 'Math|Vector|MakeVector', 1780, 820); link(bv, 'X', ed, 'X'); link(bv, 'Y', ed, 'Y'); put(ed, 'Z', ze)
    tr = node(g, find_tid(g, 'SphereTraceByChannel', 'SphereTraceByChannel'), 2060, 0)
    EX(s1, tr); EX(s2, tr)
    link(st, 'ReturnValue', tr, 'Start'); link(ed, 'ReturnValue', tr, 'End'); put(tr, 'Radius', GV(g, 'GroundRadius', 1860, 1020))
    setv(tr, 'bTraceComplex', 'true')
    hit = pin(tr, 'OutHit', True)
    bh = None
    tries = ['Collision|BreakHitResult'] + [str(t) for t in BT.find_node_types(g, 'BreakHitResult', [])] + \
            [str(t) for t in BT.find_node_types(g, 'BreakHitResult', [BT._pin_to_id(hit)])]
    for t in tries:
        n = BT.create_node(g, t, IP(2460, 420))
        if n is not None:
            MADE.append(n); bh = n; L('type BreakHitResult ->', t, 'of', tries); break
    if bh is None:
        raise RuntimeError('no Break Hit Result node; tried %s' % tries)
    link(hit, None, bh, 'Hit')
    ip = node(g, 'Math|Vector|BreakVector', 2760, 520); link(bh, 'ImpactPoint', ip, 'InVec')
    rel = OPX(g, 'Subtract', pin(ip, 'Z', True), gz, 2980, 560)
    ir = node(g, find_tid(g, 'InRange(Float)', 'InRange'), 3200, 560)
    put(ir, 'Value', rel); put(ir, 'Min', GV(g, 'FloorMin', 3000, 700)); put(ir, 'Max', GV(g, 'FloorMax', 3000, 800))
    ok = bool_and(g, pin(tr, 'ReturnValue', True), pin(ir, 'ReturnValue', True), 3440, 420)
    b1 = node(g, 'Utilities|FlowControl|Branch', 3600, 0); EX(tr, b1); put(b1, 'Condition', ok)
    fi = node(g, find_tid(g, 'FInterpTo', 'FInterpTo', ['Constant', 'Ease']), 3700, 380)
    put(fi, 'Current', GV(g, 'FloorRel', 3500, 260)); put(fi, 'Target', rel); put(fi, 'DeltaTime', dt); put(fi, 'InterpSpeed', GV(g, 'FloorInterp', 3500, 640))
    s3 = set_self(g, 'FloorRel', 3960, -120); MADE.append(s3); EX(b1, s3, 'then'); link(fi, 'ReturnValue', s3, 'FloorRel')
    # GroundDrop eases to the anim's entry
    arr = GV(g, 'GroundAnims', 3900, 560)
    fd = node(g, find_tid(g, 'Find', 'Utilities|Array|Find', ctx=arr), 4120, 560); link(arr, None, apin(fd, ['TargetArray', 'Array']), None)
    link(GV(g, 'GroundAnim', 3900, 700), None, apin(fd, ['ItemToFind', 'Item']), None)
    idx = opin(fd, 'ReturnValue')
    mx = node(g, find_tid(g, 'Max(Integer)', 'Math|Integer|Max'), 4380, 640); put(mx, 'A', idx); setv(mx, 'B', '0')
    gd = arr_item(g, get_self(g, 'GroundDrops', 4380, 760), 'GroundDrops', opin(mx, 'ReturnValue'), 4600, 700)
    ge = OPX(g, 'GreaterEqual(>=)', idx, '0', 4380, 520)
    sel = node(g, 'Math|Float|SelectFloat', 4840, 560); put(sel, 'A', gd); setv(sel, 'B', '0.0'); put(sel, 'bPickA', ge)
    fi2 = node(g, find_tid(g, 'FInterpTo', 'FInterpTo', ['Constant', 'Ease']), 5060, 380)
    put(fi2, 'Current', GV(g, 'GroundDrop', 4860, 260)); link(sel, 'ReturnValue', fi2, 'Target'); put(fi2, 'DeltaTime', dt)
    put(fi2, 'InterpSpeed', GV(g, 'DropInterp', 4860, 760))
    s4 = set_self(g, 'GroundDrop', 5320, 0); MADE.append(s4); EX(s3, s4); EX(b1, s4, 'else'); link(fi2, 'ReturnValue', s4, 'GroundDrop')
    # mesh height
    z1 = OPX(g, 'Subtract', GV(g, 'MeshBaseZ', 5320, 300), pin(s4, 'Output_Get', True), 5560, 320)
    z2 = OPX(g, 'Add', z1, GV(g, 'FloorRel', 5560, 460), 5780, 360)
    z3 = OPX(g, 'Subtract', z2, GV(g, 'FloorRef', 5780, 520), 6000, 400)
    mv = node(g, 'Math|Vector|MakeVector', 6220, 360); setv(mv, 'X', '0.0'); setv(mv, 'Y', '0.0'); put(mv, 'Z', z3)
    mesh2 = GV(g, 'SkeletalMesh', 6240, 200)
    sr = node(g, find_tid(g, 'SetRelativeLocation', 'Transformation|SetRelativeLocation', ['AndRotation'], ctx=mesh2), 6480, 0)
    EX(s4, sr); link(mesh2, None, sr, 'self'); link(mv, 'ReturnValue', sr, 'NewLocation'); setv(sr, 'bTeleport', 'true')
    L('func built', len(MADE), 'nodes')

def step_tick():
    bp = unreal.load_asset(BUNNY)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    g = BT.get_graph(bp, 'EventGraph')
    if any('UpdateGround' in str(n.get_node_title()).replace(' ', '') for n in BT.find_nodes(g, 'UpdateGround')):
        L('tick skipped (UpdateGround already called)')
        return
    ev = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_Event) and 'Tick' in str(n.get_node_title())]
    if len(ev) != 1:
        raise RuntimeError('Event Tick not found once: %s' % [str(n.get_node_title()) for n in ev])
    ev = ev[0]
    cur = ev; seen = 0
    while True:
        nx = exec_pin(cur, True).list_connected_pins()
        if not nx:
            break
        cur = nx[0].get_owning_node(); seen += 1
        if seen > 50:
            raise RuntimeError('Tick chain too long')
    if 'setactorlocation' not in str(cur.get_node_title()).lower().replace(' ', ''):
        raise RuntimeError('last Tick node is %s, expected Set Actor Location' % cur.get_node_title())
    v = BT.get_node_infos([cur])[0].position
    cf = node(g, 'CallFunction|UpdateGround', int(v.x) + 520, int(v.y))
    EX(cur, cf)
    link(pin(ev, 'DeltaSeconds', True), None, cf, 'Dt')
    L('tick: UpdateGround after', cur.get_name(), 'chain', seen)

def step_save():
    bp = unreal.load_asset(BUNNY)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    total, errs = node_errors(bp, ['EventGraph', 'UpdateGround'])
    L('compile status', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:6])
    if errs or 'ERROR' in str(bp.get_editor_property('status')).upper():
        raise RuntimeError('compile errors - not saved')
    unreal.EditorAssetLibrary.save_asset(BUNNY, only_if_is_dirty=False)
    L('saved', BUNNY)

def step_check():
    cdo = unreal.get_default_object(unreal.load_class(None, BCLS))
    C = {nm: cdo.get_editor_property(nm) for nm, _ in FLOATS}
    C['GroundOn'] = cdo.get_editor_property('GroundOn')
    C['anims'] = len(cdo.get_editor_property('GroundAnims')); C['drops'] = len(cdo.get_editor_property('GroundDrops'))
    C['pairs'] = [[a.get_name() if a else None, round(d, 2)] for a, d in zip(cdo.get_editor_property('GroundAnims'), cdo.get_editor_property('GroundDrops'))]
    bp = unreal.load_asset(BUNNY)
    C['func_nodes'] = len(list(BT.find_nodes(BT.get_graph(bp, 'UpdateGround'), '')))
    C['tick_call'] = len(BT.find_nodes(BT.get_graph(bp, 'EventGraph'), 'UpdateGround'))
    dirty = []
    for fn in ('get_dirty_content_packages', 'get_dirty_map_packages'):
        dirty += [p.get_name() for p in getattr(unreal.EditorLoadingAndSavingUtils, fn)()]
    C['dirty'] = dirty
    C['world'] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    R['check'] = C
    L('check', json.dumps(C, ensure_ascii=False, default=str))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    here = unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, BCLS))
    if here and any(s in STEPS for s in ('vars', 'data', 'func', 'tick', 'save')):
        raise RuntimeError('the open map %s has a BP_Bunny - open L_Art first (the level must keep following the defaults)' % W.get_name())
    L('steps', STEPS, 'world', W.get_name())
    for s, fn in [('vars', step_vars), ('data', step_data), ('func', step_func), ('tick', step_tick), ('save', step_save), ('check', step_check)]:
        if s in STEPS:
            fn()
    L('DONE errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
    if MADE and any(s in STEPS for s in ('func', 'tick')):
        k = 0
        for n in reversed(MADE):
            try:
                BT.delete_node(n); k += 1
            except Exception:
                pass
        L('rollback: deleted', k, 'new nodes')
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
