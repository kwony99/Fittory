# build_scared.py - the bunny's scare in the boss intro: falls, stays down a moment, gets up slowly, and its body stays on the floor
# the whole time (12/03 evening, HANDOFF 28). Editor Python, not during Play, on a map WITHOUT a BP_Bunny (L_Art at editor start)
# -> L_JellyRoom / L_MainStage keep following the class defaults.
# BP_Bunny:
#   variables ScaredFallTime 2.1 (s of Stumble_Backwards_V3 played forward), ScaredHold 0.5 (s it stays down), ScaredRiseRate 0.6
#     (speed of the backwards play = getting up; it takes ScaredFallTime / ScaredRiseRate = 3.5 s, before 1.5 s at rate -1.5)
#   event PlayScared: Play Animation (Stumble_Backwards_V3) -> Delay (ScaredFallTime) -> [new] Set Play Rate 0 -> [new] Delay (ScaredHold)
#     -> Set Play Rate (ScaredRiseRate x -1) -> Delay (ScaredFallTime / ScaredRiseRate) -> Play Animation (Idle_V3, looping)
#   function UpdateGround: the drop target = GroundDrops entry + Get Curve Value (anim instance, 'GroundDrop')
#     (the anim curve written by anim_ground_curve.py AGC='curve'; 0 for anims without it)
#   class default GroundDrops: the Stumble_Backwards_V3 entry -> 0 (its curve has the whole value)
# Steps (STEPS on the py line, default all): 'vars', 'scared', 'ground', 'table', 'save', 'check'
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_scared.py',encoding='utf-8').read(), {})
# Result: log 'CLAUDE| BSC', Saved/ClaudeSurvey/floor/build_scared.json
import unreal, json, os, traceback
ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BSC ' + s)
try:
    STEPS
except NameError:
    STEPS = ['vars', 'scared', 'ground', 'table', 'save', 'check']
BUNNY = '/Game/_Jelly/Blueprints/BP_Bunny'
BCLS = BUNNY + '.BP_Bunny_C'
OUTJ = ROOT + 'Saved/ClaudeSurvey/floor/build_scared.json'
CURVED = ['Stumble_Backwards_V3']
FLOATS = [('ScaredFallTime', 2.1), ('ScaredHold', 0.5), ('ScaredRiseRate', 0.6)]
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
def EX(a, b, apin=None, bpin=None):
    pa = pin(a, apin, True) if apin else exec_pin(a, True)
    pb = pin(b, bpin) if bpin else exec_pin(b)
    if not pa.try_create_connection(pb):
        raise RuntimeError('exec link failed %s.%s -> %s.%s' % (a.get_node_title(), pa.get_pin_name(), b.get_node_title(), pb.get_pin_name()))
    return b
def GV(g, var, x, y):
    return dpin(get_self(g, var, x, y))
def OPX(g, sym, a, b, x, y):
    n = node(g, find_tid(g, sym, 'Utilities|Operators|' + sym), x, y)
    for nm, v in (('A', a), ('B', b)):
        if isinstance(v, unreal.BlueprintGraphPin):
            link(v, None, n, nm)
        else:
            setv(n, nm, v)
    return opin(n, 'ReturnValue')
def title(n):
    return str(n.get_node_title()).lower().replace(' ', '').replace('\n', '')
def npos(n):
    v = BT.get_node_infos([n])[0].position
    return int(v.x), int(v.y)
def nxt(n):
    q = exec_pin(n, True).list_connected_pins()
    if len(q) != 1:
        raise RuntimeError('%s exec out has %d links' % (n.get_name(), len(q)))
    return q[0].get_owning_node()
def src_of(p):
    q = p.list_connected_pins()
    return q[0] if len(q) == 1 else None

def step_vars():
    bp = unreal.load_asset(BUNNY)
    have = var_names(bp)
    for nm, _ in FLOATS:
        if nm not in have:
            BT.add_variable(bp, nm, 'float', None, None)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, BCLS))
    for nm, v in FLOATS:
        cdo.set_editor_property(nm, v)
    L('vars', [(nm, cdo.get_editor_property(nm)) for nm, _ in FLOATS])

def step_scared():
    bp = unreal.load_asset(BUNNY)
    g = BT.get_graph(bp, 'EventGraph')
    ev = [n for n in BT.find_nodes(g, 'PlayScared') if isinstance(n, unreal.K2Node_CustomEvent)]
    if len(ev) != 1:
        raise RuntimeError('PlayScared event found %d times' % len(ev))
    pa = nxt(ev[0]); d1 = nxt(pa); r1 = nxt(d1); d2 = nxt(r1); pi = nxt(d2)
    want = [('playanimation', pa), ('delay', d1), ('setplayrate', r1), ('delay', d2), ('playanimation', pi)]
    bad = [(w, title(n)) for w, n in want if not title(n).startswith(w)]
    if bad:
        raise RuntimeError('PlayScared chain is not Play Animation > Delay > Set Play Rate > Delay > Play Animation: %s' % bad)
    if src_of(pin(d1, 'Duration')) is not None:
        L('scared: already uses variables'); return
    mesh_src = src_of(pin(r1, 'self'))
    if mesh_src is None:
        raise RuntimeError('Set Play Rate has no target mesh')
    x, y = npos(d1); y += 420
    # new: Set Play Rate 0 -> Delay (ScaredHold)
    r0 = node(g, find_tid(g, 'SetPlayRate', 'Components|Animation|SetPlayRate'), x + 150, y)
    link(GV(g, 'SkeletalMesh', x - 60, y + 200), None, r0, 'self'); setv(r0, 'Rate', '0.0')
    dh = node(g, 'Utilities|FlowControl|Delay', x + 450, y); EX(r0, dh)
    link(GV(g, 'ScaredHold', x + 300, y + 200), None, dh, 'Duration')
    # data: Delay 1 = ScaredFallTime, rate = -ScaredRiseRate, Delay 2 = ScaredFallTime / ScaredRiseRate
    neg = OPX(g, 'Multiply', GV(g, 'ScaredRiseRate', x + 600, y + 340), '-1.0', x + 800, y + 340)
    dur = OPX(g, 'Divide', GV(g, 'ScaredFallTime', x + 900, y + 480), GV(g, 'ScaredRiseRate', x + 900, y + 580), x + 1100, y + 500)
    ft = GV(g, 'ScaredFallTime', x - 200, y - 260)
    R['rewired'] = True
    link(ft, None, d1, 'Duration')
    link(neg, None, r1, 'Rate')
    link(dur, None, d2, 'Duration')
    out = exec_pin(d1, True)
    out.break_pin_links()
    link(out, None, exec_pin(r0), None)
    link(exec_pin(dh, True), None, exec_pin(r1), None)
    L('scared: Delay', d1.get_name(), '-> Set Play Rate 0 -> Delay ScaredHold ->', r1.get_name(), '(rate -ScaredRiseRate) ->', d2.get_name(), '(fall / rate)')

def step_ground():
    bp = unreal.load_asset(BUNNY)
    g = BT.get_graph(bp, 'UpdateGround')
    if BT.find_nodes(g, 'GetCurveValue') or BT.find_nodes(g, 'Get Curve Value'):
        L('ground: already reads the curve'); return
    sets = [n for n in BT.find_nodes(g, 'GroundDrop') if title(n) in ('setgrounddrop', 'set grounddrop'.replace(' ', ''))]
    sets = [n for n in sets if isinstance(n, unreal.K2Node_VariableSet)]
    if len(sets) != 1:
        raise RuntimeError('Set GroundDrop found %d times' % len(sets))
    s4 = sets[0]
    fi = src_of(pin(s4, 'GroundDrop'))
    if fi is None or not title(fi.get_owning_node()).startswith('finterpto'):
        raise RuntimeError('Set GroundDrop is not fed by FInterp To')
    fi = fi.get_owning_node()
    tsrc = src_of(pin(fi, 'Target'))
    if tsrc is None or not title(tsrc.get_owning_node()).startswith('select'):
        raise RuntimeError('FInterp To Target is not the Select Float')
    x, y = npos(fi); y += 520
    mesh = GV(g, 'SkeletalMesh', x - 900, y + 120)
    gi = node(g, 'Components|SkeletalMesh|GetAnimInstance', x - 680, y + 120); link(mesh, None, gi, 'self')
    ai = opin(gi, 'ReturnValue')
    cv = node(g, find_any(g, [('GetCurveValue', 'Animation|GetCurveValue'), ('GetCurveValue', None)], ctx=ai), x - 420, y + 120)
    link(ai, None, cv, 'self'); setv(cv, 'CurveName', 'GroundDrop')
    add = OPX(g, 'Add', tsrc, opin(cv, 'ReturnValue'), x - 150, y)
    R['rewired'] = True
    pin(fi, 'Target').break_pin_links()
    link(add, None, fi, 'Target')
    L('ground: FInterp To Target = Select Float + Get Curve Value (GroundDrop)')

def step_table():
    cdo = unreal.get_default_object(unreal.load_class(None, BCLS))
    anims = list(cdo.get_editor_property('GroundAnims'))
    drops = list(cdo.get_editor_property('GroundDrops'))
    changed = []
    for i, a in enumerate(anims):
        if a is not None and a.get_name() in CURVED and i < len(drops):
            changed.append([a.get_name(), drops[i], 0.0]); drops[i] = 0.0
    if not changed:
        raise RuntimeError('no GroundDrops entry for %s' % CURVED)
    cdo.set_editor_property('GroundDrops', drops)
    L('table', changed)

def node_errors(bp):
    errs = []; total = 0
    for gn in ('EventGraph', 'UpdateGround'):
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
    bp = unreal.load_asset(BUNNY)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    total, errs = node_errors(bp)
    L('compile status', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:6])
    if errs or 'ERROR' in str(bp.get_editor_property('status')).upper():
        raise RuntimeError('compile errors - not saved')
    unreal.EditorAssetLibrary.save_asset(BUNNY, only_if_is_dirty=False)
    L('saved', BUNNY)

def step_check():
    cdo = unreal.get_default_object(unreal.load_class(None, BCLS))
    C = {nm: cdo.get_editor_property(nm) for nm, _ in FLOATS}
    anims = list(cdo.get_editor_property('GroundAnims')); drops = list(cdo.get_editor_property('GroundDrops'))
    C['table'] = {a.get_name(): drops[i] for i, a in enumerate(anims) if a is not None and a.get_name() in CURVED + ['Idle_V3']}
    callers = []
    for path in ('/Game/_Jelly/Blueprints/BP_BossArena', '/Game/_Jelly/Blueprints/BP_Player', '/Game/_Jelly/Blueprints/BP_GameManager', BUNNY):
        b = unreal.load_asset(path)
        for gr in BT.list_graphs(b):
            for n in BT.find_nodes(gr, 'PlayScared'):
                if not isinstance(n, unreal.K2Node_CustomEvent):
                    callers.append([path.split('/')[-1], gr.get_name(), n.get_name()])
    C['PlayScared_callers'] = callers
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
    if unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, BCLS)) and any(s in STEPS for s in ('vars', 'scared', 'ground', 'table', 'save')):
        raise RuntimeError('the open map %s has a BP_Bunny - open L_Art first' % W.get_name())
    L('steps', STEPS, 'world', W.get_name())
    for s, fn in [('vars', step_vars), ('scared', step_scared), ('ground', step_ground), ('table', step_table), ('save', step_save), ('check', step_check)]:
        if s in STEPS:
            fn()
    L('DONE errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
    if MADE:
        if R.get('rewired'):
            L('failed while rewiring - BP_Bunny NOT saved; do not save it, close the editor without saving it or fix by hand')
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
