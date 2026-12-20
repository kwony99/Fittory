# build_victory_bp.py - the new victory anims in the blueprints (HANDOFF 26, 12/03). Editor Python, not during Play, with a map open
# that has neither BP_BossArena nor BP_HomeManager (L_Art at editor start) -> the levels keep following the class defaults.
# Steps (STEPS on the py line, default all):
#   'vars'  BP_BossArena: new variable ClearLoopAnim (AnimSequence, Instance Editable); class defaults ClearAnim = VictoryAnim = Ex_Victory_V3,
#           ClearLoop = false, ClearLoopAnim = Ex_VictoryLoop_V3. BP_HomeManager: ShowAnim = Ex_Victory_V3, DoneLoop = Ex_VictoryLoop_V3
#           (ShowDone already plays ShowAnim once, waits Get Play Length, then DoneLoop looping - no node change there)
#   'graph' BP_BossArena event PlaceClearShot, after its last node (Set Field Of View, ExitCam):
#           Retriggerable Delay (Duration <- Get Play Length (ClearAnim)) -> Is Valid (ClearLoopAnim) -> Is Valid:
#           Play Animation (Target <- Get Skeletal Mesh (Bunny), New Anim To Play <- ClearLoopAnim, Looping = true)
#           = the cheer once, then the happy loop for as long as the clear screen stays
#   'tidy'  move those nodes right of Set Field Of View (12/03 first run put them near 0,0)
#   'skinfix' BP_HomeManager function ApplySkin: Set Skeletal Mesh Asset -> For Loop (0 .. Get Num Materials - 1) Set Material (Index, None)
#           -> Completed -> Play Animation
#           (the FaceBlend curve gives every slot a dynamic material; without this a skin changed after the cheer kept the old materials)
#   'save'  compile both + ErrorMsg check of every EventGraph node -> save only with 0 errors
#   'check' read-only: class defaults, the new nodes
# py STEPS=['vars','graph','save','check']; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_victory_bp.py',encoding='utf-8').read())
# Result: log 'CLAUDE| BVBP', Saved/ClaudeSurvey/vic/build_victory_bp.json
import unreal, json, os, traceback
try:
    STEPS
except NameError:
    STEPS = ['vars', 'graph', 'tidy', 'skinfix', 'save', 'check']
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/').rstrip('/')
ARENA = '/Game/_Jelly/Blueprints/BP_BossArena'
HOME = '/Game/_Jelly/Home/Blueprints/BP_HomeManager'
ANIMS = '/Game/_SourceArt/bunny_v3/Anims/'
FULL = ANIMS + 'Ex_Victory_V3'
LOOP = ANIMS + 'Ex_VictoryLoop_V3'
OUTJ = ROOT + '/Saved/ClaudeSurvey/vic/build_victory_bp.json'
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BVBP ' + s)
EAL = unreal.EditorAssetLibrary
IN, OUT = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT
def IP(x, y):
    return unreal.IntPoint(int(x), int(y))
def pins(n, d):
    return [p for p in n.list_all_pins() if p.get_pin_direction() == d]
def pin(n, name, out=False):
    for p in pins(n, OUT if out else IN):
        if str(p.get_pin_name()) == name:
            return p
    raise RuntimeError('pin %s not on %s; have %s' % (name, n.get_node_title(), [str(p.get_pin_name()) for p in pins(n, OUT if out else IN)]))
def is_exec(p):
    return 'exec' in str(p.get_pin_type_display_string()).lower()
def dpin(n):
    for p in pins(n, OUT):
        if not is_exec(p):
            return p
    raise RuntimeError('no data out on ' + n.get_node_title())
def link(pa, pb):
    if not pa.try_create_connection(pb):
        raise RuntimeError('link failed %s.%s -> %s.%s' % (pa.get_owning_node().get_node_title(), pa.get_pin_name(),
                                                           pb.get_owning_node().get_node_title(), pb.get_pin_name()))
MADE = []
def node(g, tid, x, y):
    n = BT.create_node(g, tid, IP(x, y))
    if n is None:
        raise RuntimeError('could not create node ' + tid)
    MADE.append(n)
    return n
def find_tid(g, filt, must, ctx=None):
    ids = [str(t) for t in BT.find_node_types(g, filt, [BT._pin_to_id(ctx)] if ctx is not None else [])]
    cand = sorted([t for t in ids if must in t], key=len)
    if not cand:
        raise RuntimeError('no node type for %s (%s); got %s' % (filt, must, ids[:15]))
    L('type', filt, '->', cand[0])
    return cand[0]
def var_names(bp):
    return [str(getattr(v, 'name', v)) for v in BT.list_variables(bp, None)]
def getter(g, var, x, y):
    return node(g, 'Variables|Default|Get' + var, x, y)
def npos(n):
    # node position from get_node_infos (NodeInfo.position)
    v = BT.get_node_infos([n])[0].position
    return int(v.x), int(v.y)
def linked(p):
    c = p.list_connected_pins()
    return c[0].get_owning_node() if c else None
def node_errors(bp):
    errs = []; total = 0
    g = BT.get_graph(bp, 'EventGraph')
    for n in BT.find_nodes(g, ''):
        total += 1
        try:
            js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
            em = json.loads(js).get('ErrorMsg', '') if js else ''
        except Exception as ex:
            em = 'probe failed %s' % ex
        if em:
            errs.append([n.get_name(), str(n.get_node_title()), em[:160]])
    return total, errs

def step_vars():
    full = unreal.load_asset(FULL); loop = unreal.load_asset(LOOP)
    if full is None or loop is None:
        raise RuntimeError('run build_victory.py first')
    bp = unreal.load_asset(ARENA)
    if 'ClearLoopAnim' not in var_names(bp):
        BT.add_object_variable(bp, 'ClearLoopAnim', unreal.AnimSequence.static_class(), None, None)
    BT.set_variable_instance_editable(bp, 'ClearLoopAnim', True)
    BT.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA + '.BP_BossArena_C'))
    old = {k: str(cdo.get_editor_property(k)) for k in ('ClearAnim', 'VictoryAnim', 'ClearLoop')}
    cdo.set_editor_property('ClearAnim', full)
    cdo.set_editor_property('VictoryAnim', full)
    cdo.set_editor_property('ClearLoop', False)
    cdo.set_editor_property('ClearLoopAnim', loop)
    L('arena cdo old', old)
    hb = unreal.load_asset(HOME)
    hcdo = unreal.get_default_object(unreal.load_class(None, HOME + '.BP_HomeManager_C'))
    L('home cdo old', {k: str(hcdo.get_editor_property(k)) for k in ('ShowAnim', 'DoneLoop')})
    hcdo.set_editor_property('ShowAnim', full)
    hcdo.set_editor_property('DoneLoop', loop)

def step_graph():
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'EventGraph')
    if any('ClearLoopAnim' in str(n.get_node_title()) for n in BT.find_nodes(g, 'ClearLoopAnim')):
        L('graph skipped (ClearLoopAnim already used)')
        return
    ev = [n for n in BT.find_nodes(g, 'PlaceClearShot') if isinstance(n, unreal.K2Node_CustomEvent)]
    if len(ev) != 1:
        raise RuntimeError('PlaceClearShot event not found once: %d' % len(ev))
    fov = [n for n in BT.find_nodes(g, '') if n.get_name() == 'K2Node_CallFunction_1102']
    if len(fov) != 1 or 'field' not in str(fov[0].get_node_title()).lower():
        raise RuntimeError('last node of PlaceClearShot (K2Node_CallFunction_1102 Set Field Of View) not found: %s' % [str(n.get_node_title()) for n in fov])
    fov = fov[0]
    x, y = npos(fov)
    L('tail after', fov.get_name(), fov.get_node_title(), 'at', x, y)
    then = [p for p in pins(fov, OUT) if is_exec(p)][0]
    ga = getter(g, 'ClearAnim', x + 350, y + 260)
    try:
        rd = node(g, 'Utilities|FlowControl|RetriggerableDelay', x + 600, y)
    except RuntimeError:
        rd = node(g, find_tid(g, 'RetriggerableDelay', 'Retriggerable'), x + 600, y)
    pl = node(g, find_tid(g, 'GetPlayLength', 'GetPlayLength', ctx=dpin(ga)), x + 400, y + 160)
    link(dpin(ga), pin(pl, 'self'))
    link(pin(pl, 'ReturnValue', True), pin(rd, 'Duration'))
    link(then, [p for p in pins(rd, IN) if is_exec(p)][0])
    gl = getter(g, 'ClearLoopAnim', x + 850, y + 200)
    iv = node(g, 'Utilities|IsValid', x + 1000, y)
    link([p for p in pins(rd, OUT) if is_exec(p)][0], [p for p in pins(iv, IN) if is_exec(p)][0])
    link(dpin(gl), pin(iv, 'InputObject'))
    gb = getter(g, 'Bunny', x + 1150, y + 320)
    sm = node(g, 'Class|BPBunny|GetSkeletalMesh', x + 1300, y + 220)
    link(dpin(gb), pin(sm, 'self'))
    pa = node(g, 'Components|Animation|PlayAnimation', x + 1550, y)
    link(pin(iv, 'Is Valid', True), [p for p in pins(pa, IN) if is_exec(p)][0])
    link(dpin(sm), pin(pa, 'self'))
    gl2 = getter(g, 'ClearLoopAnim', x + 1300, y + 420)
    link(dpin(gl2), pin(pa, 'NewAnimToPlay'))
    if not pin(pa, 'bLooping').set_pin_value('true'):
        raise RuntimeError('bLooping not set')
    L('graph nodes made', len(MADE))

def step_tidy():
    # put the PlaceClearShot tail right of its last node (Set Field Of View) - found by following the wires
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'EventGraph')
    fov = [n for n in BT.find_nodes(g, '') if n.get_name() == 'K2Node_CallFunction_1102'][0]
    x, y = npos(fov)
    rd = linked([p for p in pins(fov, OUT) if is_exec(p)][0])
    pl = linked(pin(rd, 'Duration')); ga = linked(pin(pl, 'self'))
    iv = linked([p for p in pins(rd, OUT) if is_exec(p)][0]); gl = linked(pin(iv, 'InputObject'))
    pa = linked(pin(iv, 'Is Valid', True)); sm = linked(pin(pa, 'self')); gb = linked(pin(sm, 'self')); gl2 = linked(pin(pa, 'NewAnimToPlay'))
    plan = [(rd, 450, 0), (pl, 230, 200), (ga, 30, 220), (iv, 800, 0), (gl, 600, 200), (pa, 1450, 0), (sm, 1150, 200), (gb, 950, 240), (gl2, 1150, 330)]
    for n, dx, dy in plan:
        if n is None:
            raise RuntimeError('tail not wired as expected')
        BT.set_node_position(n, IP(x + dx, y + dy))
    L('tidy at', x, y, [str(n.get_node_title()) for n, _, _ in plan])

def step_skinfix():
    # BP_HomeManager.ApplySkin: Set Skeletal Mesh Asset -> For Loop (0 .. Get Num Materials - 1) { Set Material (Index, None) }
    # -> Completed -> Play Animation. The FaceBlend curve gives every slot a dynamic material (component override); without
    # clearing them a skin changed after the cheer kept the old mesh's materials (12/03 test). There is no blueprint node
    # Empty Override Materials, and an empty override slot falls back to the mesh's own material.
    bp = unreal.load_asset(HOME)
    g = BT.get_graph(bp, 'ApplySkin')
    nodes = list(BT.find_nodes(g, ''))
    def tt(n):
        return str(n.get_node_title()).lower().replace(' ', '')
    if any(tt(n).startswith('setmaterial') for n in nodes):
        L('skinfix skipped (already there)')
        return
    ssm = [n for n in nodes if 'setskeletalmeshasset' in tt(n)]
    pa = [n for n in nodes if 'playanimation' in tt(n)]
    if len(ssm) != 1 or len(pa) != 1:
        raise RuntimeError('ApplySkin nodes not found once: %s' % [str(n.get_node_title()) for n in nodes])
    ssm, pa = ssm[0], pa[0]
    then = [p for p in pins(ssm, OUT) if is_exec(p)][0]
    pa_in = [p for p in pins(pa, IN) if is_exec(p)][0]
    if linked(then) != pa:
        raise RuntimeError('Set Skeletal Mesh Asset is not wired straight to Play Animation')
    comp_out = pin(ssm, 'self').list_connected_pins()[0]
    x, y = npos(ssm)
    px, py = npos(pa)
    fl = node(g, 'Utilities|FlowControl|ForLoop', x + 420, y)
    nm = node(g, find_tid(g, 'GetNumMaterials', 'GetNumMaterials', ctx=comp_out), x + 60, y + 260)
    sub = node(g, 'Utilities|Operators|Subtract', x + 300, y + 260)
    sm = node(g, find_tid(g, 'SetMaterial', '|SetMaterial', ctx=comp_out), x + 780, y + 200)
    link(comp_out, pin(nm, 'self'))
    link(pin(nm, 'ReturnValue', True), pin(sub, 'A'))
    if not pin(sub, 'B').set_pin_value('1'):
        raise RuntimeError('Subtract B not set')
    link(pin(sub, 'ReturnValue', True), pin(fl, 'LastIndex'))
    if not pin(fl, 'FirstIndex').set_pin_value('0'):
        raise RuntimeError('FirstIndex not set')
    then.break_pin_links()
    link(then, [p for p in pins(fl, IN) if is_exec(p)][0])
    link(pin(fl, 'LoopBody', True), [p for p in pins(sm, IN) if is_exec(p)][0])
    link(comp_out, pin(sm, 'self'))
    link(pin(fl, 'Index', True), pin(sm, 'ElementIndex'))
    link(pin(fl, 'Completed', True), pa_in)
    BT.set_node_position(pa, IP(x + 1150, py))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    errs = []
    for n in BT.find_nodes(g, ''):
        js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
        em = json.loads(js).get('ErrorMsg', '') if js else ''
        if em:
            errs.append([str(n.get_node_title()), em[:120]])
    L('skinfix', 'status', bp.get_editor_property('status'), 'errors', errs)
    if errs:
        raise RuntimeError('ApplySkin errors - not saved')
    EAL.save_asset(HOME, only_if_is_dirty=False)
    L('skinfix saved', [str(n.get_node_title()) for n in BT.find_nodes(g, '')])

def step_save():
    for path in (ARENA, HOME):
        bp = unreal.load_asset(path)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        total, errs = node_errors(bp)
        L('compile', path.split('/')[-1], 'status', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:5])
        if errs:
            raise RuntimeError('compile errors in %s - not saved' % path)
    for path in (ARENA, HOME):
        EAL.save_asset(path, only_if_is_dirty=False)
        L('saved', path)

def step_check():
    C = {}
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA + '.BP_BossArena_C'))
    C['arena'] = {k: (cdo.get_editor_property(k).get_name() if hasattr(cdo.get_editor_property(k), 'get_name') else cdo.get_editor_property(k))
                  for k in ('ClearAnim', 'VictoryAnim', 'ClearLoop', 'ClearLoopAnim')}
    hcdo = unreal.get_default_object(unreal.load_class(None, HOME + '.BP_HomeManager_C'))
    C['home'] = {k: hcdo.get_editor_property(k).get_name() for k in ('ShowAnim', 'DoneLoop')}
    g = BT.get_graph(unreal.load_asset(ARENA), 'EventGraph')
    C['clearloop_nodes'] = len(BT.find_nodes(g, 'ClearLoopAnim'))
    C['retrigger_nodes'] = len(BT.find_nodes(g, 'Retriggerable'))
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
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    if w in ('L_MainStage', 'L_Home') and any(s in STEPS for s in ('vars', 'graph', 'tidy', 'skinfix', 'save')):
        raise RuntimeError('open map is %s - open another map first (the level must keep following the defaults)' % w)
    L('steps', STEPS, 'world', w)
    for s, fn in [('vars', step_vars), ('graph', step_graph), ('tidy', step_tidy), ('skinfix', step_skinfix), ('save', step_save), ('check', step_check)]:
        if s in STEPS:
            fn()
    L('DONE', 'errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
    if any(s in STEPS for s in ('graph', 'skinfix')) and MADE:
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
