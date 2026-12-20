# build_boss30.py - boss fight polish (12/04, HANDOFF.md 30): the laser marks the floor (NS_LaserImpact), X eyes ON the drone's
# lenses (M_Drone_EyeGlow XEyes - build_boss_fx.py 'eyes'), the vent moved where the player can see it + a throw that bounces.
# Editor Python, not during Play. Steps (P['steps'], default all, in this order):
#   'vars'   new class defaults: HopT1 0.58, HopT2 0.27 (time shares of the part's 3 hops), HopS1 0.8, HopS2 0.15 (distance shares),
#            HopH2 0.24, HopH3 0.07 (bounce heights x PartArcH) ; changed: GrillSpeed 12 -> 22 (the grill bangs open),
#            VentCamLoc -> (52350, -870, 720) (the vent close-up for the new spot), PartVentFlyTime 1.5 -> 1.9 (3 hops),
#            XCamDist 650 -> 560 (the X eyes close-up a little tighter)
#   'funcs'  XEyeCut rebuilt: Drone Body -> Set Scalar Parameter Value On Materials XStart = Get Game Time in Seconds, XEyes = 1
#            (the lens material stutters the red light out and an X in) -> the same face close-up (ExitCam at the lens middle +
#            face x XCamDist + up XCamUp, FOV XCamFov) -> view = this arena. Variables XEyeOff / XEyeScale removed (unused now).
#            New function PartBounce(Strength): metal clink (BOSS_MetalHit, volume 0.42 x Strength, pitch 1.75) + NS_PartDust on the floor
#   'comps'  VentRoot (2308, -860, 1120) -> (2308, -1090, 440) = world (52958, -1090, 800), scale 1 -> 1.3: left of the door under
#            the left wall light (before: top left, behind the wind gauge HUD) ; the X plane components XEyeL / XEyeR removed
#   'part'   PartUpdate: mode 1 (vent / box -> floor) flies in 3 hops - Select Vector (PartMode == 1 ? hop position : the old single arc,
#            so mode 5 = the throw at the drone is unchanged) ; after the spin: Branch (just passed the end of hop 1) -> PartBounce(1.0)
#            -> Branch (just passed the end of hop 2) -> PartBounce(0.55) -> (old Branch PartT >= 1)
#   'laser'  LaserFire: AimLaserBeams -> Spawn System at Location (NS_LaserImpact at LaserTarget, auto destroy) -> (old next)
#   'save'   compile + ErrorMsg of every node -> save BP_BossArena only with 0 errors ; 'check' values, node counts, dirty packages
# BP steps need a map WITHOUT a BP_BossArena (L_JellyRoom: Saved/ClaudeSurvey/shadow/load_map.py). L_MainStage is never saved.
# Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_boss30.py',encoding='utf-8').read(), {})
# Log 'CLAUDE| B30', Saved/ClaudeSurvey/bossfx/build_boss30.json
import unreal, json, os, math, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
from editor_toolset.toolsets.blueprint import _BlueprintCache
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| B30 ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['vars', 'funcs', 'comps', 'part', 'laser', 'save', 'check'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
ARENA = '/Game/_Jelly/Blueprints/BP_BossArena'
ACLS = ARENA + '.BP_BossArena_C'
FX = '/Game/_Jelly/FX'
OUTJ = ROOT + 'Saved/ClaudeSurvey/bossfx/build_boss30.json'
METAL_HIT = '/Game/_Jelly/Sound/BOSS/BOSS_MetalHit.BOSS_MetalHit'
IMPACT = FX + '/NS_LaserImpact.NS_LaserImpact'
DUST = FX + '/NS_PartDust.NS_PartDust'
FUNCS = ['XEyeCut', 'PartBounce', 'PartUpdate']
NEW_VARS = [('HopT1', 'float', 0.58), ('HopT2', 'float', 0.27), ('HopS1', 'float', 0.8), ('HopS2', 'float', 0.15),
            ('HopH2', 'float', 0.24), ('HopH3', 'float', 0.07)]
SET_VARS = [('GrillSpeed', 'float', 22.0), ('VentCamLoc', 'Vector', (52350.0, -870.0, 720.0)), ('PartVentFlyTime', 'float', 1.9),
            ('XCamDist', 'float', 560.0)]
DROP_VARS = ['XEyeOff', 'XEyeScale']
VENT_REL = (2308.0, -1090.0, 440.0)
VENT_SCALE = 1.3
TID = {'Branch': 'Utilities|FlowControl|Branch', 'Delay': 'Utilities|FlowControl|Delay',
       'Add': 'Utilities|Operators|Add', 'Sub': 'Utilities|Operators|Subtract', 'Mul': 'Utilities|Operators|Multiply',
       'Div': 'Utilities|Operators|Divide', 'Eq': 'Utilities|Operators|Equal(==)', 'Lt': 'Utilities|Operators|Less(<)',
       'Ge': 'Utilities|Operators|GreaterEqual(>=)', 'Gt': 'Utilities|Operators|Greater(>)',
       'And': 'Math|Boolean|ANDBoolean', 'Not': 'Math|Boolean|NOTBoolean', 'Sin': 'Math|Trig|Sin(Radians)', 'FMax': 'Math|Float|Max(Float)',
       'MakeVec': 'Math|Vector|MakeVector', 'MakeRot': 'Math|Rotator|MakeRotator', 'LookAt': 'Math|Rotator|FindLookatRotation',
       'AXf': 'Transformation|GetActorTransform', 'CLoc': 'Transformation|GetWorldLocation', 'CRot': 'Transformation|GetWorldRotation',
       'CSetLoc': 'Transformation|SetWorldLocation', 'CSetLR': 'Transformation|SetWorldLocationAndRotation',
       'CVis': 'Rendering|SetVisibility', 'Attach': 'Transformation|AttachComponentToComponent', 'MoveTo': 'Components|MoveComponentTo',
       'FOV': 'Camera|SetFieldOfView', 'PC': 'Game|GetPlayerController', 'Say': 'Class|BPBunny|Say', 'BMesh': 'Class|BPBunny|GetSkeletalMesh',
       'SubW': 'Class|BPPlayer|GetSubtitleWidget', 'Snd2D': 'Audio|PlaySound2D'}
FIND = {'LineAs': ('ShowLineAs', 'Class|WBPSubtitle|ShowLineAs'), 'Body': ('GetBody', 'Class|BPDrone|GetBody'),
        'RightV': ('GetRightVector', 'Transformation|GetRightVector'), 'CXf': ('GetWorldTransform', 'Transformation|GetWorldTransform'),
        'XfLoc': ('TransformLocation', 'Math|Transform|TransformLocation'),
        'InvXfLoc': ('InverseTransformLocation', 'Math|Transform|InverseTransformLocation'),
        'Sock': ('GetSocketLocation', 'GetSocketLocation'), 'ViewT': ('SetViewTargetwithBlend', 'SetViewTarget'),
        'ActorOf': ('GetActorOfClass', 'GetActorOfClass'), 'FInterp': ('FInterpTo', 'Math|Interpolation|FInterpTo'),
        'SelF': ('SelectFloat', 'SelectFloat'), 'RelRot': ('SetRelativeRotation', 'Transformation|SetRelativeRotation'),
        'RelScale': ('SetRelativeScale3D', 'Transformation|SetRelativeScale3D'),
        'RelLoc': ('SetRelativeLocation', 'Transformation|SetRelativeLocation'),
        'Le': ('LessEqual(<=)', 'Utilities|Operators|LessEqual(<=)')}
MADE = []
_node0 = node
def node(graph, tid, x, y):
    n = _node0(graph, tid, x, y)
    MADE.append(n)
    return n
def T(g, key, x, y):
    if key in FIND:
        return node(g, find_tid(g, FIND[key][0], FIND[key][1]), x, y)
    return node(g, TID.get(key, key), x, y)
def is_exec_pin(p):
    return 'exec' in str(p.get_pin_type_display_string()).lower()
def dpin(n):
    for p in pins(n, OUT):
        if not is_exec_pin(p):
            return p
    raise RuntimeError('no data out on ' + str(n.get_node_title()))
def put(n, pname, v):
    if isinstance(v, unreal.BlueprintGraphPin):
        link(v, None, n, pname)
    elif v is not None:
        setv(n, pname, v)
def EX(a, b, apin=None, bpin=None):
    pa = a if isinstance(a, unreal.BlueprintGraphPin) else (pin(a, apin, True) if apin else exec_pin(a, True))
    pb = pin(b, bpin) if bpin else exec_pin(b)
    if not pa.try_create_connection(pb):
        raise RuntimeError('exec link failed %s.%s -> %s.%s' % (pa.get_owning_node().get_node_title(), pa.get_pin_name(), b.get_node_title(), pb.get_pin_name()))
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
    # links first (wildcard operator pins get their type from the link), literals after
    n = T(g, kind, x, y)
    for nm, v in (('A', a), ('B', b)):
        if isinstance(v, unreal.BlueprintGraphPin):
            link(v, None, n, nm)
    for nm, v in (('A', a), ('B', b)):
        if v is not None and not isinstance(v, unreal.BlueprintGraphPin):
            setv(n, nm, v)
    return pin(n, 'ReturnValue', True)
def NOT1(g, a, x, y):
    n = T(g, 'Not', x, y); link(a, None, n, 'A')
    return pin(n, 'ReturnValue', True)
def MV(g, x, y, vx='0.0', vy='0.0', vz='0.0'):
    n = T(g, 'MakeVec', x, y)
    put(n, 'X', vx); put(n, 'Y', vy); put(n, 'Z', vz)
    return pin(n, 'ReturnValue', True)
def SELF_(g, a, b, pick_a, x, y):
    n = T(g, 'SelF', x, y)
    put(n, 'A', a); put(n, 'B', b); put(n, 'bPickA', pick_a)
    return pin(n, 'ReturnValue', True)
def title(n):
    return str(n.get_node_title()).lower().replace(' ', '').replace('\n', '')
def is_call(n, name):
    return isinstance(n, unreal.K2Node_CallFunction) and title(n).startswith(name.lower().replace('_', ''))
def npos(n):
    v = BT.get_node_infos([n])[0].position
    return int(v.x), int(v.y)
def exec_outs(n):
    return [p for p in pins(n, OUT) if is_exec_pin(p)]
def chain(ev):
    # nodes reached by white wires from ev, in walking order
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
def ev_name(n):
    # first title line of a custom event = its name (custom_function_name is not readable from Python)
    return str(n.get_node_title()).split('\n')[0].replace(' ', '').lower()
def find_event(g, name):
    ev = [n for n in BT.find_nodes(g, name) if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == name.lower()]
    if len(ev) != 1:
        raise RuntimeError('event %s found %d times' % (name, len(ev)))
    return ev[0]
def first(order, prefix, after=None, cls=None):
    lst = order[order.index(after) + 1:] if after is not None else order
    for n in lst:
        if title(n).startswith(prefix) and (cls is None or isinstance(n, cls)):
            return n
    raise RuntimeError('%s not found' % prefix)
def next_of(n):
    o = exec_outs(n)
    if len(o) != 1 or len(o[0].list_connected_pins()) != 1:
        raise RuntimeError('%s does not have exactly one next node' % n.get_name())
    return o[0].list_connected_pins()[0].get_owning_node()
def insert_between(src_pin, dst_pin, first_node, last_node, else_node=None):
    # src_pin -x- dst_pin  ->  src_pin -> first_node ... last_node -> dst_pin  (+ else_node.else -> dst_pin)
    src_pin.break_single_pin_link(dst_pin)
    link(src_pin, None, exec_pin(first_node), None)
    lp = last_node if isinstance(last_node, unreal.BlueprintGraphPin) else exec_pin(last_node, True)
    link(lp, None, dst_pin, None)
    if else_node is not None:
        link(pin(else_node, 'else', True), None, dst_pin, None)
def pv(n, p):
    return str(pin(n, p).get_pin_value())
def delay(g, prev, secs, x, y, apin=None):
    n = T(g, 'Delay', x, y)
    EX(prev, n, apin); put(n, 'Duration', secs)
    return n
def CALL(g, prev, name, x, y, apin=None):
    n = node(g, 'CallFunction|' + name.replace('_', ''), x, y)
    if prev is not None:
        EX(prev, n, apin)
    return n
def say(g, prev, line, secs, x, y, apin=None):
    n = EXT(g, 'Say', GV(g, 'Bunny', x, y + 200), x + 200, y)
    EX(prev, n, apin); setv(n, 'Line', line); setv(n, 'Duration', secs)
    return n
def shadow(g, prev, line, secs, x, y, apin=None):
    n = CALL(g, prev, 'ShadowSay', x, y, apin)
    setv(n, 'Line', line); setv(n, 'Duration', secs)
    return n
def V(kind, v):
    if kind == 'Vector':
        return unreal.Vector(*v)
    if kind == 'LinearColor':
        return unreal.LinearColor(*v)
    if kind == 'text':
        return unreal.Text(v)
    return v
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]


TID.update({'FMin': 'Math|Float|Min(Float)', 'SelVec': 'Math|Vector|SelectVector', 'VLerp': 'Math|Vector|Lerp(Vector)',
            'BreakVec': 'Math|Vector|BreakVector', 'CRotL': 'Transformation|AddLocalRotation', 'Or': 'Math|Boolean|ORBoolean'})
FIND.update({'SPOM': ('SetScalarParameterValueonMaterials', 'onmaterials'), 'GameTime': ('GetGameTimeinSeconds', 'gametime'),
             'FLerp': ('Lerp', 'float|lerp')})
def spawn_node(g, x, y):
    for f in ('SpawnSystematLocation', 'Spawn System at Location', 'SpawnSystemAtLocation'):
        try:
            return node(g, find_tid(g, f, 'location', avoid=['params', 'attached']), x, y)
        except RuntimeError as ex:
            last = ex
    raise last

def step_vars():
    bp = unreal.load_asset(ARENA)
    have = var_names(bp)
    for nm, kind, _v in NEW_VARS:
        if nm not in have:
            BT.add_variable(bp, nm, kind, None, None)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ACLS))
    for nm, kind, v in NEW_VARS + SET_VARS:
        cdo.set_editor_property(nm, V(kind, v))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ACLS))
    L('vars', {nm: str(cdo.get_editor_property(nm)) for nm, _k, _v in NEW_VARS + SET_VARS})

def step_funcs():
    bp = unreal.load_asset(ARENA)
    # ---- XEyeCut: the X lives in the drone's lens material now ----
    g = fgraph(bp, 'XEyeCut', True); en = entry(g); en.set_node_pos(IP(0, 0))
    body = dpin(EXT(g, 'Body', GV(g, 'Drone', 0, 300), 200, 300))
    gt = T(g, 'GameTime', 300, 460)
    s1 = EXT(g, 'SPOM', body, 500, 0); EX(en, s1); setv(s1, 'ParameterName', 'XStart'); link(dpin(gt), None, s1, 'ParameterValue')
    s2 = EXT(g, 'SPOM', body, 900, 0); EX(s1, s2); setv(s2, 'ParameterName', 'XEyes'); setv(s2, 'ParameterValue', '1.0')
    if 'XStart' not in pv(s1, 'ParameterName') or 'XEyes' not in pv(s2, 'ParameterName'):
        raise RuntimeError('parameter name pins: %s / %s' % (pv(s1, 'ParameterName'), pv(s2, 'ParameterName')))
    x = 1300
    mid = OP(g, 'Mul', OP(g, 'Add', GV(g, 'EyeL', x, 500), GV(g, 'EyeR', x, 600), x + 200, 540), MV(g, x + 200, 700, '0.5', '0.5', '0.5'), x + 400, 560)
    xl = T(g, 'XfLoc', x + 800, 560); link(dpin(EXT(g, 'CXf', body, x + 600, 460)), None, xl, 'T'); link(mid, None, xl, 'Location')
    eyemid = pin(xl, 'ReturnValue', True)
    face = dpin(EXT(g, 'RightV', body, x + 800, 760))
    dist = GV(g, 'XCamDist', x + 800, 900)
    camloc = OP(g, 'Add', OP(g, 'Add', eyemid, OP(g, 'Mul', face, MV(g, x + 1000, 880, dist, dist, dist), x + 1200, 800), x + 1400, 640),
                MV(g, x + 1400, 900, '0.0', '0.0', GV(g, 'XCamUp', x + 1250, 1000)), x + 1600, 700)
    la = T(g, 'LookAt', x + 1800, 560); link(camloc, None, la, 'Start'); link(eyemid, None, la, 'Target')
    c1 = EXT(g, 'CSetLR', GV(g, 'ExitCam', x, 160), x + 2000, 0); EX(s2, c1)
    link(camloc, None, c1, 'NewLocation'); link(la, 'ReturnValue', c1, 'NewRotation'); setv(c1, 'bTeleport', 'true')
    c2 = EXT(g, 'FOV', GV(g, 'ExitCam', x + 2200, 160), x + 2400, 0); EX(c1, c2); link(GV(g, 'XCamFov', x + 2200, 300), None, c2, 'InFieldOfView')
    unreal.load_class(None, ACLS)
    ga = T(g, 'ActorOf', x + 2700, 0); EX(c2, ga); setv(ga, 'ActorClass', ACLS)
    if 'BP_BossArena' not in pv(ga, 'ActorClass'):
        raise RuntimeError('ActorClass pin empty: ' + pv(ga, 'ActorClass'))
    vt = EXT(g, 'ViewT', dpin(T(g, 'PC', x + 2900, 260)), x + 3100, 0); EX(ga, vt)
    link(ga, 'ReturnValue', vt, 'NewViewTarget'); setv(vt, 'BlendTime', '0.0')
    L('XEyeCut', len(BT.find_nodes(g, '')), 'nodes')
    # ---- PartBounce(Strength): clink + dust where the part touches the floor ----
    g = fgraph(bp, 'PartBounce', True); fparam(g, 'Strength', 'float')
    en = entry(g); en.set_node_pos(IP(0, 0)); stp = pin(en, 'Strength', True)
    sn = T(g, 'Snd2D', 400, 0); EX(en, sn)
    unreal.load_object(None, METAL_HIT)
    pin(sn, 'Sound').set_pin_value(METAL_HIT)
    if 'BOSS_MetalHit' not in pv(sn, 'Sound'):
        raise RuntimeError('sound pin empty')
    link(OP(g, 'Mul', stp, '0.42', 200, 280), None, sn, 'VolumeMultiplier'); setv(sn, 'PitchMultiplier', '1.75')
    ploc = dpin(EXT(g, 'CLoc', GV(g, 'PartMesh', 300, 460), 500, 460))
    bv = T(g, 'BreakVec', 700, 460); link(ploc, None, bv, 'InVec')
    loc = MV(g, 950, 460, pin(bv, 'X', True), pin(bv, 'Y', True), OP(g, 'Add', GV(g, 'LaserFloorZ', 700, 640), '2.0', 900, 640))
    sp = spawn_node(g, 1200, 0); EX(sn, sp)
    unreal.load_object(None, DUST)
    pin(sp, 'SystemTemplate').set_pin_value(DUST)
    if 'NS_PartDust' not in pv(sp, 'SystemTemplate'):
        raise RuntimeError('dust system pin empty')
    link(loc, None, sp, 'Location')
    L('PartBounce', len(BT.find_nodes(g, '')), 'nodes')
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    gone = []
    for nm in DROP_VARS:
        if nm in var_names(bp):
            BT.remove_variable(bp, nm); gone.append(nm)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    _BlueprintCache.invalidate(bp)
    L('vars removed', gone)

def step_comps():
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    bp = unreal.load_asset(ARENA)
    hs = sds.k2_gather_subobject_data_for_blueprint(bp)
    have = {str(lib.get_variable_name(lib.get_data(h))): h for h in hs}
    vr = lib.get_object(lib.get_data(have['VentRoot']))
    vr.set_editor_property('relative_location', unreal.Vector(*VENT_REL))
    vr.set_editor_property('relative_scale3d', unreal.Vector(VENT_SCALE, VENT_SCALE, VENT_SCALE))
    gone = []
    for nm in ('XEyeL', 'XEyeR'):
        h = have.get(nm)
        if h is None:
            continue
        try:
            gone.append([nm, sds.delete_subobject(hs[0], h, bp)])
        except Exception as ex:
            gone.append([nm, 'ERR ' + str(ex)[:160]])
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    names = [str(lib.get_variable_name(lib.get_data(h))) for h in sds.k2_gather_subobject_data_for_blueprint(bp)]
    L('comps', 'VentRoot', str(vr.get_editor_property('relative_location')), 'scale', str(vr.get_editor_property('relative_scale3d')), 'removed', gone, 'XEye* left', [n for n in names if n.startswith('XEye')])

def step_part():
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'PartUpdate')
    if any(is_call(n, 'PartBounce') for n in BT.find_nodes(g, '')):
        L('part: already patched - skipped'); return
    sl = old = lp = None
    for n in BT.find_nodes(g, ''):
        if not title(n).startswith('setworldlocation'):
            continue
        src = pin(n, 'NewLocation').list_connected_pins()
        if not src:
            continue
        add = src[0].get_owning_node()
        ups = [q.get_owning_node() for p in pins(add, IN) for q in p.list_connected_pins()]
        lerps = [u for u in ups if title(u).startswith('lerp')]
        if lerps:
            sl, old, lp = n, src[0], lerps[0]
    if sl is None:
        raise RuntimeError('flight SetWorldLocation not found')
    alp = pin(lp, 'Alpha').list_connected_pins()[0]
    asrc = pin(lp, 'A').list_connected_pins()[0]
    bsrc = pin(lp, 'B').list_connected_pins()[0]
    stn = exec_pin(sl).list_connected_pins()[0].get_owning_node()        # Set PartT
    ar = next_of(sl)                                                      # Add Local Rotation (spin)
    bb = next_of(ar)                                                      # Branch PartT >= 1
    L('part: found', sl.get_name(), lp.get_name(), stn.get_name(), ar.get_name(), bb.get_name())
    x, y = 700, 4700
    def clamp01(v, x, y):
        a = T(g, 'FMin', x, y); link(v, None, a, 'A'); setv(a, 'B', '1.0')
        b = T(g, 'FMax', x + 220, y); link(pin(a, 'ReturnValue', True), None, b, 'A'); setv(b, 'B', '0.0')
        return pin(b, 'ReturnValue', True)
    def bump(t, x, y):
        return OP(g, 'Mul', t, OP(g, 'Sub', '1.0', t, x, y + 90), x + 220, y)
    t1 = clamp01(OP(g, 'Div', alp, GV(g, 'HopT1', x, y + 90), x + 220, y), x + 440, y)
    t2 = clamp01(OP(g, 'Div', OP(g, 'Sub', alp, GV(g, 'HopT1', x, y + 300), x + 220, y + 260), GV(g, 'HopT2', x + 220, y + 380), x + 440, y + 260), x + 660, y + 260)
    t12 = OP(g, 'Add', GV(g, 'HopT1', x, y + 560), GV(g, 'HopT2', x, y + 650), x + 220, y + 560)
    t3 = clamp01(OP(g, 'Div', OP(g, 'Sub', alp, t12, x + 440, y + 520), OP(g, 'Sub', '1.0', t12, x + 440, y + 640), x + 660, y + 560), x + 880, y + 560)
    s3 = OP(g, 'Sub', OP(g, 'Sub', '1.0', GV(g, 'HopS1', x + 1100, y + 900), x + 1320, y + 900), GV(g, 'HopS2', x + 1320, y + 1000), x + 1540, y + 900)
    s = OP(g, 'Add', OP(g, 'Add', OP(g, 'Mul', GV(g, 'HopS1', x + 1100, y), t1, x + 1320, y),
                         OP(g, 'Mul', GV(g, 'HopS2', x + 1100, y + 260), t2, x + 1320, y + 260), x + 1540, y + 120),
           OP(g, 'Mul', s3, t3, x + 1760, y + 700), x + 1980, y + 300)
    vl = T(g, 'VLerp', x + 2200, y); link(asrc, None, vl, 'A'); link(bsrc, None, vl, 'B'); link(s, None, vl, 'Alpha')
    ba = T(g, 'BreakVec', x + 2200, y + 300); link(asrc, None, ba, 'InVec')
    bz = T(g, 'BreakVec', x + 2200, y + 500); link(bsrc, None, bz, 'InVec')
    fl = T(g, 'FLerp', x + 2450, y + 400); link(pin(ba, 'Z', True), None, fl, 'A'); link(pin(bz, 'Z', True), None, fl, 'B'); link(t1, None, fl, 'Alpha')
    arc = OP(g, 'Add', OP(g, 'Add', bump(t1, x + 1100, y + 1200),
                           OP(g, 'Mul', GV(g, 'HopH2', x + 1320, y + 1400), bump(t2, x + 1100, y + 1500), x + 1540, y + 1450), x + 1760, y + 1300),
             OP(g, 'Mul', GV(g, 'HopH3', x + 1320, y + 1700), bump(t3, x + 1100, y + 1800), x + 1540, y + 1750), x + 1980, y + 1400)
    arc4 = OP(g, 'Mul', OP(g, 'Mul', arc, GV(g, 'PartArcH', x + 1980, y + 1550), x + 2200, y + 1400), '4.0', x + 2420, y + 1400)
    z = OP(g, 'Add', pin(fl, 'ReturnValue', True), arc4, x + 2650, y + 700)
    bxy = T(g, 'BreakVec', x + 2450, y); link(pin(vl, 'ReturnValue', True), None, bxy, 'InVec')
    hop = MV(g, x + 2850, y, pin(bxy, 'X', True), pin(bxy, 'Y', True), z)
    m1 = OP(g, 'Eq', GV(g, 'PartMode', x + 2850, y + 300), '1', x + 3050, y + 300)
    sel = T(g, 'SelVec', x + 3250, y); link(hop, None, sel, 'A'); link(old, None, sel, 'B'); link(m1, None, sel, 'bPickA')
    R['rewired'] = True
    old.break_single_pin_link(pin(sl, 'NewLocation'))
    link(pin(sel, 'ReturnValue', True), None, sl, 'NewLocation')
    # bounces: clink + dust when PartT passes the end of hop 1 / hop 2 this frame
    tnew = pin(stn, 'Output_Get', True)
    dt = pin(entry(g), 'Dt', True)
    bx, by = npos(ar)
    told = OP(g, 'Sub', tnew, OP(g, 'Div', dt, GV(g, 'PartFlyTime', bx, by + 1500), bx + 220, by + 1450), bx + 440, by + 1400)
    m1b = OP(g, 'Eq', GV(g, 'PartMode', bx, by + 1700), '1', bx + 220, by + 1700)
    def crossed(edge, x, y):
        a = T(g, 'And', x + 440, y); link(OP(g, 'Lt', told, edge, x + 220, y - 80), None, a, 'A'); link(OP(g, 'Ge', tnew, edge, x + 220, y + 80), None, a, 'B')
        b = T(g, 'And', x + 660, y); link(pin(a, 'ReturnValue', True), None, b, 'A'); link(m1b, None, b, 'B')
        return pin(b, 'ReturnValue', True)
    e1 = GV(g, 'HopT1', bx + 400, by + 900)
    e2 = OP(g, 'Add', GV(g, 'HopT1', bx + 1300, by + 900), GV(g, 'HopT2', bx + 1300, by + 1000), bx + 1500, by + 900)
    c1 = T(g, 'Branch', bx + 600, by + 600); link(crossed(e1, bx + 400, by + 1100), None, c1, 'Condition')
    pb1 = CALL(g, c1, 'PartBounce', bx + 900, by + 500, 'then'); setv(pb1, 'Strength', '1.0')
    c2 = T(g, 'Branch', bx + 1300, by + 600); EX(pb1, c2); link(pin(c1, 'else', True), None, exec_pin(c2), None)
    link(crossed(e2, bx + 1700, by + 1100), None, c2, 'Condition')
    pb2 = CALL(g, c2, 'PartBounce', bx + 1600, by + 500, 'then'); setv(pb2, 'Strength', '0.55')
    insert_between(exec_pin(ar, True), exec_pin(bb), c1, pb2, else_node=c2)
    L('part: hops + bounces in, PartUpdate nodes', len(BT.find_nodes(g, '')))

def step_laser():
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'EventGraph')
    ev = find_event(g, 'LaserFire')
    order = chain(ev)
    if any(title(n).startswith('spawnsystematlocation') for n in order):
        L('laser: already patched - skipped'); return
    aim = first(order, 'aimlaserbeams')
    nx = next_of(aim)
    x, y = npos(aim)
    sp = spawn_node(g, x + 150, y + 420)
    unreal.load_object(None, IMPACT)
    pin(sp, 'SystemTemplate').set_pin_value(IMPACT)
    if 'NS_LaserImpact' not in pv(sp, 'SystemTemplate'):
        raise RuntimeError('impact system pin empty')
    link(GV(g, 'LaserTarget', x - 100, y + 620), None, sp, 'Location')
    R['rewired'] = True
    insert_between(exec_pin(aim, True), exec_pin(nx), sp, sp)
    L('laser:', aim.get_name(), '->', sp.get_name(), '->', nx.get_name())

def node_errors(bp):
    errs = []; total = 0
    for gn in ['EventGraph'] + FUNCS:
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
    st = str(bp.get_editor_property('status'))
    L('compile status', st, 'nodes', total, 'errors', len(errs), errs[:8])
    R['node_total'] = total; R['node_errors'] = errs
    if errs or 'ERROR' in st.upper():
        raise RuntimeError('compile errors - not saved')
    L('saved', EAL.save_asset(ARENA, only_if_is_dirty=False))

def step_check():
    cdo = unreal.get_default_object(unreal.load_class(None, ACLS))
    C = {nm: str(cdo.get_editor_property(nm)) for nm, _k, _v in NEW_VARS + SET_VARS}
    bp = unreal.load_asset(ARENA)
    C['graphs'] = {nm: len(BT.find_nodes(BT.get_graph(bp, nm), '')) for nm in ['EventGraph'] + FUNCS}
    C['vars_left'] = [v for v in DROP_VARS if v in var_names(bp)]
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
    bp_steps = [s for s in STEPS if s in ('vars', 'funcs', 'comps', 'part', 'laser', 'save')]
    if bp_steps and unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, ACLS)):
        raise RuntimeError('the open map %s has a BP_BossArena - open L_JellyRoom first' % W.get_name())
    L('steps', STEPS, 'world', W.get_name())
    for s, fn in [('vars', step_vars), ('funcs', step_funcs), ('comps', step_comps), ('part', step_part), ('laser', step_laser),
                  ('save', step_save), ('check', step_check)]:
        if s in STEPS:
            fn()
    L('DONE errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
    if R.get('rewired'):
        L('failed while rewiring - BP_BossArena NOT saved; do not save it (close the editor without saving it, or run the steps again after a restart)')
    elif MADE and any(s in STEPS for s in ('funcs', 'part', 'laser')):
        k = 0
        for n in reversed(MADE):
            try:
                BT.delete_node(n); k += 1
            except Exception:
                pass
        L('rollback: deleted', k, 'new nodes (old wires untouched) - BP_BossArena not saved')
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
