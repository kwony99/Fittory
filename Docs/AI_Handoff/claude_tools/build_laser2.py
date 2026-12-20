# build_laser2.py - boss drone laser from the two eyes (2026-11-22 night, HANDOFF 14-26)
# Before: one beam (LaserBeam) from "drone location + forward x 90" = inside the body, so it came out under the face (mouth).
# Now: two beams, one from each red eye lens, both ending on the same point (V shape). Same timing, floor warning, hits.
# Editor Python, NOT during Play. Steps P['steps'] (each can run again):
#   'comp'  : BP_BossArena component LaserBeam2 = copy of LaserBeam's settings (Cylinder + M_Boss_LaserBeam, 0.12 x 0.12 x 5,
#             hidden, NoCollision, no overlap, no shadow, Movable)
#   'vars'  : EyeL / EyeR (Vector) = the red eye lenses in the units of the drone body mesh (SM_Drone_Body = BP_Drone component Body),
#             found with laser2_probe.py (texture red mask + mesh): EyeL = the drone's own LEFT eye (27.8, 70.8, 1.8),
#             EyeR = its RIGHT eye (-27.8, 70.8, 1.8) (mesh +Y = face, +X = the drone's left; 2 units in front of the lens)
#             + LaserWidth (float 0.12 = the old beam width) + BeamsOn (bool, the beams are shown now) + BeamAim (Vector, where they end).
#             Class Defaults only, not Instance Editable -> the level does not change
#   'funcs' : 4 functions
#             PlaceLaserBeams(AimPoint): for each eye  S = Transform Location(Body world transform, EyeL / EyeR),
#               beam = Make Transform(Lerp(S, AimPoint, 0.5), Make Rot from Z(AimPoint - S), (LaserWidth, LaserWidth, |AimPoint - S| x 0.01))
#               -> Set World Transform (LaserBeam = left eye, LaserBeam2 = right eye)
#             AimLaserBeams(AimPoint): Set BeamAim <- AimPoint -> Set BeamsOn true -> PlaceLaserBeams(AimPoint) -> both visible
#             HideLaserBeams: Set BeamsOn false -> both hidden
#             FollowLaserBeams: Branch(BeamsOn) True -> PlaceLaserBeams(BeamAim)  (every frame from Event Tick: the drone bobs
#               about 40 units/s, so a beam placed once is ~20 units off the eye after 0.45 s - first Play test 11/22)
#   'patch' : LaserFire     : SetVisibility(LaserWarn off) -> AimLaserBeams(AimPoint <- Get LaserTarget) -> camera shake ...
#                             Delay 0.45 -> HideLaserBeams -> SetHoldBar
#             StartBoxBurst : Delay 0.6 -> AimLaserBeams(AimPoint <- box location + (0, 0, 110)) -> camera shake ...
#                             Delay 0.35 -> HideLaserBeams -> Set RotorBoost
#             the old LaserBeam Set World Transform / SetVisibility nodes and the data nodes only they used are deleted.
#             Every old node is checked by name, title and wires first; nothing changes if one does not match.
#   'tick'  : Event Tick (inside IntroStarted): ... HitUpdate -> ExitUpdate -> FollowLaserBeams -> (old) Branch WindOn (IfThenElse_11)
#   'save'  : compile + ErrorMsg of every node + counts (Get LaserBeam 0, AimLaserBeams 2, HideLaserBeams 2, FollowLaserBeams 1)
#             -> save BP_BossArena only
#   'check' : read only: components, variables, Class Default values, function node counts, the new calls and their wires
# Run (all, about 10 s): py P={'steps':['comp','vars','funcs','patch','tick','save']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_laser2.py',encoding='utf-8').read())
# Log 'CLAUDE| LZ2'. Nothing is saved before 'save'. If a step fails, the nodes it made are deleted again.
import unreal, json, traceback
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['check'])
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, _BlueprintCache

ARENA = '/Game/_Jelly/Blueprints/BP_BossArena'
ARENA_CLS = ARENA + '.BP_BossArena_C'
EAL = unreal.EditorAssetLibrary
IN, OUT = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT
EYE_L, EYE_R, WIDTH = (27.8, 70.8, 1.8), (-27.8, 70.8, 1.8), 0.12
FN_AIM, FN_HIDE, FN_PLACE, FN_FOLLOW, AIM = 'AimLaserBeams', 'HideLaserBeams', 'PlaceLaserBeams', 'FollowLaserBeams', 'AimPoint'
TID = {'Sub': 'Utilities|Operators|Subtract', 'Mul': 'Utilities|Operators|Multiply', 'MakeVec': 'Math|Vector|MakeVector',
       'VLerp': 'Math|Vector|Lerp(Vector)', 'VLen': 'Math|Vector|VectorLength', 'RotZ': 'Math|Rotator|MakeRotfromZ',
       'MakeXf': 'Math|Transform|MakeTransform', 'XfLoc': 'Math|Transform|TransformLocation',
       'CSetXf': 'Transformation|SetWorldTransform', 'CVis': 'Rendering|SetVisibility', 'Branch': 'Utilities|FlowControl|Branch'}
FUNCS = ['FindPartBoxes', 'PartUpdate', 'StunUpdate', 'HitUpdate', 'BossStretch', 'BunnyPush', 'WindUpdate', 'FindExitDoor',
         'PrepareExitDoor', 'ExitUpdate', FN_PLACE, FN_AIM, FN_HIDE, FN_FOLLOW]
MADE = []
STAGE = {'rewired': False}
_tid = {}


def L(*a):
    unreal.log('CLAUDE| LZ2 ' + ' '.join(str(x) for x in a))


def IP(x, y):
    return unreal.IntPoint(int(x), int(y))


def norm(s):
    return str(s).replace(' ', '').lower()


def is_exec(p):
    return 'exec' in str(p.get_pin_type_display_string()).lower()


def pins(n, d):
    return [p for p in n.list_all_pins() if p.get_pin_direction() == d]


def pin(n, name, out=False):
    for p in pins(n, OUT if out else IN):
        if str(p.get_pin_name()) == name:
            return p
    raise RuntimeError('pin %s (%s) not on %s; have %s' % (name, 'out' if out else 'in', n.get_node_title(),
                       [str(p.get_pin_name()) for p in pins(n, OUT if out else IN)]))


def exec_pin(n, out=False):
    for p in pins(n, OUT if out else IN):
        if str(p.get_pin_name()).strip() in ('', 'execute', 'exec', 'then') or is_exec(p):
            return p
    raise RuntimeError('no exec pin on ' + str(n.get_node_title()))


def dpin(n):
    for p in pins(n, OUT):
        if not is_exec(p):
            return p
    raise RuntimeError('no data out on ' + str(n.get_node_title()))


def link(a, an, b, bn):
    pa = a if isinstance(a, unreal.BlueprintGraphPin) else pin(a, an, True)
    pb = b if isinstance(b, unreal.BlueprintGraphPin) else pin(b, bn)
    if not pa.try_create_connection(pb):
        raise RuntimeError('link failed %s.%s -> %s.%s' % (pa.get_owning_node().get_node_title(), pa.get_pin_name(),
                                                           pb.get_owning_node().get_node_title(), pb.get_pin_name()))


def EX(a, b):
    pa, pb = exec_pin(a, True), exec_pin(b)
    if not pa.try_create_connection(pb):
        raise RuntimeError('exec link failed %s -> %s' % (a.get_node_title(), b.get_node_title()))
    return b


def setv(n, name, value):
    if not pin(n, name).set_pin_value(str(value)):
        raise RuntimeError('set failed %s.%s = %s' % (n.get_node_title(), name, value))


def find_tid(g, filt, must=None):
    key = (g.get_path_name(), filt, must)
    if key in _tid:
        return _tid[key]
    ids = [str(t) for t in BT.find_node_types(g, filt, [])]
    cand = sorted([t for t in ids if must is None or must in t], key=len)
    if not cand:
        raise RuntimeError('no node type for %s (%s); got %s' % (filt, must, ids[:15]))
    _tid[key] = cand[0]
    L('type', filt, '->', cand[0], '(of %d)' % len(cand))
    return cand[0]


def node(g, tid, x, y):
    # BT.create_node does not raise for a missing type: it logs a warning and gives None
    n = BT.create_node(g, tid, IP(x, y))
    if n is None:
        raise RuntimeError('could not create node ' + tid)
    MADE.append(n)
    return n


def T(g, key, x, y):
    return node(g, TID.get(key, key), x, y)


def G(g, var, x, y):
    # own variable / component getter
    try:
        return dpin(node(g, 'Variables|Default|Get' + var, x, y))
    except (AssertionError, RuntimeError):
        ids = [str(t) for t in BT.find_node_types(g, 'Get' + var, [])]
        cand = sorted([t for t in ids if t.startswith('Variables|') and t.endswith('|Get' + var)], key=len)
        if not cand:
            raise RuntimeError('no getter for %s; got %s' % (var, ids[:12]))
        return dpin(node(g, cand[0], x, y))


def EXT(g, tid, obj, x, y):
    n = node(g, tid, x, y)
    link(obj, None, n, 'self')
    return n


def SETV(g, prev, var, val, x, y):
    # Set <own variable> node after prev (white wire), value = a pin or a literal
    n = node(g, 'Variables|Default|Set' + var, x, y)
    EX(prev, n)
    if isinstance(val, unreal.BlueprintGraphPin):
        link(val, None, n, var)
    else:
        setv(n, var, val)
    return n


def vis(g, prev, comp, on, x, y):
    n = EXT(g, TID['CVis'], G(g, comp, x, y + 200), x + 200, y)
    EX(prev, n)
    setv(n, 'bNewVisibility', 'true' if on else 'false')
    return n


def entry(g):
    return [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_FunctionEntry)][0]


def clear_graph(g):
    k = 0
    for n in list(BT.find_nodes(g, '')):
        if isinstance(n, (unreal.K2Node_FunctionEntry, unreal.K2Node_FunctionResult)):
            continue
        BT.delete_node(n)
        k += 1
    return k


def var_names(bp):
    return [str(getattr(v, 'name', v)) for v in BT.list_variables(bp, None)]


def graph_or_none(bp, name):
    try:
        return BT.get_graph(bp, name)
    except Exception:
        return None


def node_errors(bp):
    errs, total = [], 0
    for gname in ['EventGraph'] + FUNCS:
        gg = graph_or_none(bp, gname)
        if gg is None:
            continue
        for n in BT.find_nodes(gg, ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append([gname, n.get_name(), str(n.get_node_title()), em[:160]])
    return total, errs


def nxt(n):
    return [c.get_owning_node().get_name() for c in exec_pin(n, True).list_connected_pins()]


def prv(n):
    return [c.get_owning_node().get_name() for c in exec_pin(n).list_connected_pins()]


def counts(bp):
    g = BT.get_graph(bp, 'EventGraph')
    titles = [norm(n.get_node_title()) for n in BT.find_nodes(g, '')]
    return {'Get LaserBeam': titles.count('getlaserbeam'), 'Get LaserBeam2': titles.count('getlaserbeam2'),
            FN_AIM: titles.count(norm(FN_AIM)), FN_HIDE: titles.count(norm(FN_HIDE)), FN_FOLLOW: titles.count(norm(FN_FOLLOW)),
            FN_PLACE: titles.count(norm(FN_PLACE))}


try:
    # ================= component LaserBeam2 =================
    if 'comp' in P['steps']:
        bp = unreal.load_asset(ARENA)
        sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        lib = unreal.SubobjectDataBlueprintFunctionLibrary
        root, have = None, {}
        for h in sds.k2_gather_subobject_data_for_blueprint(bp):
            nm = str(lib.get_variable_name(lib.get_data(h)))
            if nm == 'DefaultSceneRoot':
                root = h
            have[nm] = h
        if 'LaserBeam' not in have or root is None:
            raise RuntimeError('LaserBeam or DefaultSceneRoot missing: %s' % sorted(have.keys()))
        src = lib.get_object(lib.get_data(have['LaserBeam']))
        h = have.get('LaserBeam2')
        if h is None:
            h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.StaticMeshComponent,
                                                                          blueprint_context=bp))
            sds.rename_subobject(h, unreal.Text('LaserBeam2'))
            L('added LaserBeam2, fail reason:', fail)
        comp = lib.get_object(lib.get_data(h))
        comp.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
        comp.set_editor_property('static_mesh', src.get_editor_property('static_mesh'))
        comp.set_editor_property('override_materials', list(src.get_editor_property('override_materials')))
        comp.set_collision_profile_name('NoCollision')
        comp.set_editor_property('generate_overlap_events', False)
        comp.set_editor_property('cast_shadow', False)
        comp.set_editor_property('visible', False)
        comp.set_editor_property('relative_location', src.get_editor_property('relative_location'))
        comp.set_editor_property('relative_scale3d', src.get_editor_property('relative_scale3d'))
        BT.compile_blueprint(bp)
        L('comp', comp.get_name(), comp.get_editor_property('static_mesh').get_name(),
          [m.get_name() for m in comp.get_editor_property('override_materials')], 'visible', comp.get_editor_property('visible'),
          'scale', comp.get_editor_property('relative_scale3d'), 'collision', comp.get_collision_profile_name())
    # ================= variables =================
    if 'vars' in P['steps']:
        bp = unreal.load_asset(ARENA)
        have = var_names(bp)
        for nm, kind in (('EyeL', 'Vector'), ('EyeR', 'Vector'), ('LaserWidth', 'float'), ('BeamsOn', 'bool'), ('BeamAim', 'Vector')):
            if nm not in have:
                BT.add_variable(bp, nm, kind, None, None)
        BT.compile_blueprint(bp)
        cdo = unreal.get_default_object(unreal.load_class(None, ARENA_CLS))
        cdo.set_editor_property('EyeL', unreal.Vector(*EYE_L))
        cdo.set_editor_property('EyeR', unreal.Vector(*EYE_R))
        cdo.set_editor_property('LaserWidth', WIDTH)
        cdo.set_editor_property('BeamsOn', False)
        BT.compile_blueprint(bp)
        cdo = unreal.get_default_object(unreal.load_class(None, ARENA_CLS))
        L('vars', cdo.get_editor_property('EyeL'), cdo.get_editor_property('EyeR'), cdo.get_editor_property('LaserWidth'),
          cdo.get_editor_property('BeamsOn'), cdo.get_editor_property('BeamAim'))
    # ================= functions PlaceLaserBeams / AimLaserBeams / HideLaserBeams / FollowLaserBeams =================
    if 'funcs' in P['steps']:
        bp = unreal.load_asset(ARENA)
        gp = BT.add_function_graph(bp, FN_PLACE)
        gs = BT.add_function_graph(bp, FN_AIM)
        gh = BT.add_function_graph(bp, FN_HIDE)
        gf = BT.add_function_graph(bp, FN_FOLLOW)
        L('cleared', clear_graph(gp), clear_graph(gs), clear_graph(gh), clear_graph(gf))
        for gg in (gp, gs):
            try:
                BT.add_function_param(gg, AIM, 'Vector', True)
            except RuntimeError as ex:
                if 'already exists' not in str(ex):
                    raise
        BT.compile_blueprint(bp)
        _BlueprintCache.invalidate(bp)
        # ---- PlaceLaserBeams(AimPoint): the two Set World Transform only ----
        en = entry(gp)
        en.set_node_pos(IP(0, 0))
        tgt = pin(en, AIM, True)
        body_t = find_tid(gp, 'GetBody', 'BPDrone')
        wxf_t = find_tid(gp, 'GetWorldTransform', 'Transformation|GetWorldTransform')
        gs_body = gs
        gs = gp

        def beam(prev, comp, eye, x, y):
            body = dpin(EXT(gs, body_t, G(gs, 'Drone', x, y + 420), x + 200, y + 420))
            bxf = dpin(EXT(gs, wxf_t, body, x + 420, y + 420))
            tl = T(gs, 'XfLoc', x + 680, y + 420)
            link(bxf, None, tl, 'T')
            link(G(gs, eye, x + 420, y + 600), None, tl, 'Location')
            s = pin(tl, 'ReturnValue', True)
            sub = T(gs, 'Sub', x + 950, y + 700)
            link(tgt, None, sub, 'A')
            link(s, None, sub, 'B')
            d = pin(sub, 'ReturnValue', True)
            lp = T(gs, 'VLerp', x + 950, y + 380)
            link(s, None, lp, 'A')
            link(tgt, None, lp, 'B')
            setv(lp, 'Alpha', '0.5')
            rz = T(gs, 'RotZ', x + 1200, y + 560)
            link(d, None, rz, 'Z')
            vl = T(gs, 'VLen', x + 1200, y + 860)
            link(d, None, vl, 'A')
            mu = T(gs, 'Mul', x + 1420, y + 860)
            link(vl, 'ReturnValue', mu, 'A')
            setv(mu, 'B', '0.01')
            wd = G(gs, 'LaserWidth', x + 1420, y + 720)
            mv = T(gs, 'MakeVec', x + 1650, y + 760)
            link(wd, None, mv, 'X')
            link(wd, None, mv, 'Y')
            link(mu, 'ReturnValue', mv, 'Z')
            mx = T(gs, 'MakeXf', x + 1900, y + 420)
            link(lp, 'ReturnValue', mx, 'Location')
            link(rz, 'ReturnValue', mx, 'Rotation')
            link(mv, 'ReturnValue', mx, 'Scale')
            sw = EXT(gs, TID['CSetXf'], G(gs, comp, x + 1950, y + 200), x + 2150, y)
            EX(prev, sw)
            link(mx, 'ReturnValue', sw, 'NewTransform')
            setv(sw, 'bTeleport', 'true')
            return sw

        b1 = beam(en, 'LaserBeam', 'EyeL', 200, 0)
        beam(b1, 'LaserBeam2', 'EyeR', 2500, 0)
        BT.compile_blueprint(bp)
        _BlueprintCache.invalidate(bp)
        # ---- AimLaserBeams(AimPoint): remember -> place -> show ----
        gs = gs_body
        ea = entry(gs)
        ea.set_node_pos(IP(0, 0))
        aim_in = pin(ea, AIM, True)
        a1 = SETV(gs, ea, 'BeamAim', aim_in, 300, 0)
        a2 = SETV(gs, a1, 'BeamsOn', 'true', 650, 0)
        pc = node(gs, 'CallFunction|' + FN_PLACE, 1000, 0)
        EX(a2, pc)
        link(aim_in, None, pc, AIM)
        v1 = vis(gs, pc, 'LaserBeam', True, 1350, 0)
        vis(gs, v1, 'LaserBeam2', True, 1750, 0)
        # ---- HideLaserBeams: forget -> hide ----
        eh = entry(gh)
        eh.set_node_pos(IP(0, 0))
        h0 = SETV(gh, eh, 'BeamsOn', 'false', 300, 0)
        h1 = vis(gh, h0, 'LaserBeam', False, 650, 0)
        vis(gh, h1, 'LaserBeam2', False, 1050, 0)
        # ---- FollowLaserBeams: while shown, put the starts back on the eyes (Event Tick) ----
        ef = entry(gf)
        ef.set_node_pos(IP(0, 0))
        br = T(gf, 'Branch', 300, 0)
        EX(ef, br)
        link(G(gf, 'BeamsOn', 100, 200), None, br, 'Condition')
        pf = node(gf, 'CallFunction|' + FN_PLACE, 650, 0)
        link(pin(br, 'then', True), None, pf, 'execute')
        link(G(gf, 'BeamAim', 400, 200), None, pf, AIM)
        BT.compile_blueprint(bp)
        _BlueprintCache.invalidate(bp)
        L('funcs built, new nodes', len(MADE), 'types', body_t, wxf_t)
        MADE[:] = []
    # ================= patch LaserFire + StartBoxBurst =================
    if 'patch' in P['steps']:
        bp = unreal.load_asset(ARENA)
        g = BT.get_graph(bp, 'EventGraph')
        _BlueprintCache.invalidate(bp)
        N = {n.get_name(): n for n in BT.find_nodes(g, '')}
        done = [n for n in N.values() if norm(n.get_node_title()) == norm(FN_AIM)]
        if done and 'K2Node_CallFunction_193' not in N and 'K2Node_CallFunction_289' not in N:
            L('patch: already done (%s calls %d)' % (FN_AIM, len(done)))
        else:
            def need(name, title):
                n = N.get('K2Node_' + name)
                if n is None or norm(n.get_node_title()) != norm(title):
                    raise RuntimeError('patch check: %s is %s, expected %s' % (name, None if n is None else n.get_node_title(), title))
                return n

            def self_from(n):
                return [str(c.get_owning_node().get_node_title()) for c in pin(n, 'self').list_connected_pins()]

            w_off = need('CallFunction_185', 'SetVisibility')
            xf1 = need('CallFunction_193', 'Set World Transform')
            on1 = need('CallFunction_194', 'SetVisibility')
            sh1 = need('CallFunction_195', 'PlayWorldCameraShake')
            d45 = need('CallFunction_198', 'Delay')
            off1 = need('CallFunction_199', 'SetVisibility')
            hold = need('CallFunction_202', 'SetHoldBar')
            d06 = need('CallFunction_278', 'Delay')
            xf2 = need('CallFunction_289', 'Set World Transform')
            on2 = need('CallFunction_290', 'SetVisibility')
            sh2 = need('CallFunction_291', 'PlayWorldCameraShake')
            d35 = need('CallFunction_293', 'Delay')
            off2 = need('CallFunction_294', 'SetVisibility')
            rb = need('VariableSet_73', 'Set RotorBoost')
            box = need('PromotableOperator_41', 'vector + vector')
            wires = [(w_off, xf1), (xf1, on1), (on1, sh1), (d45, off1), (off1, hold),
                     (d06, xf2), (xf2, on2), (on2, sh2), (d35, off2), (off2, rb)]
            for a, b in wires:
                if nxt(a) != [b.get_name()]:
                    raise RuntimeError('patch check: %s goes to %s, expected %s' % (a.get_name(), nxt(a), b.get_name()))
            for n in (xf1, on1, off1, xf2, on2, off2):
                if self_from(n) != ['Get LaserBeam']:
                    raise RuntimeError('patch check: %s target is %s' % (n.get_name(), self_from(n)))
            if self_from(w_off) != ['Get LaserWarn']:
                raise RuntimeError('patch check: warn off target ' + str(self_from(w_off)))
            # new calls where the old Set World Transform / off nodes were (data wires first: the old graph is still whole)
            p = xf1.get_node_pos()
            s1 = node(g, 'CallFunction|' + FN_AIM, p.x, p.y)
            link(G(g, 'LaserTarget', p.x - 260, p.y + 220), None, s1, AIM)
            p = off1.get_node_pos()
            h1 = node(g, 'CallFunction|' + FN_HIDE, p.x, p.y)
            p = xf2.get_node_pos()
            s2 = node(g, 'CallFunction|' + FN_AIM, p.x, p.y)
            link(pin(box, 'ReturnValue', True), None, s2, AIM)
            p = off2.get_node_pos()
            h2 = node(g, 'CallFunction|' + FN_HIDE, p.x, p.y)
            # what goes away: the old nodes + data nodes that only they used
            dead = {n.get_name(): n for n in (xf1, on1, off1, xf2, on2, off2)}
            cand, stack = {}, list(dead.values())
            while stack:
                cur = stack.pop()
                for ip in pins(cur, IN):
                    if is_exec(ip):
                        continue
                    for c in ip.list_connected_pins():
                        f = c.get_owning_node()
                        if f.get_name() not in cand and f.get_name() not in dead:
                            cand[f.get_name()] = f
                            stack.append(f)
            changed = True
            while changed:
                changed = False
                for nm, f in list(cand.items()):
                    if nm in dead or any(is_exec(q) for q in f.list_all_pins()):
                        continue
                    outs = [c.get_owning_node().get_name() for q in pins(f, OUT) for c in q.list_connected_pins()]
                    if outs and all(o in dead for o in outs):
                        dead[nm] = f
                        changed = True
            kept = sorted(k for k in cand if k not in dead)
            # rewire the white wires (an exec output keeps one wire: connecting a new one drops the old one)
            STAGE['rewired'] = True
            EX(w_off, s1)
            EX(s1, sh1)
            EX(d45, h1)
            EX(h1, hold)
            EX(d06, s2)
            EX(s2, sh2)
            EX(d35, h2)
            EX(h2, rb)
            names = sorted(dead.keys())
            for n in dead.values():
                BT.delete_node(n)
            L('patch: deleted', len(names), names)
            L('patch: kept feeders (still used elsewhere)', kept)
            BT.compile_blueprint(bp)
            _BlueprintCache.invalidate(bp)
            N2 = {n.get_name(): n for n in BT.find_nodes(g, '')}
            L('patch: new', s1.get_name(), h1.get_name(), s2.get_name(), h2.get_name())
            L('patch: wires', [(a.get_name(), nxt(a)) for a in (w_off, s1, d45, h1, d06, s2, d35, h2)],
              'shake1 in', prv(sh1), 'shake2 in', prv(sh2), 'hold in', prv(hold), 'rotor in', prv(rb),
              'old gone', all(k not in N2 for k in names))
            MADE[:] = []
    # ================= Event Tick: ExitUpdate -> FollowLaserBeams -> (old) Branch WindOn =================
    if 'tick' in P['steps']:
        bp = unreal.load_asset(ARENA)
        g = BT.get_graph(bp, 'EventGraph')
        _BlueprintCache.invalidate(bp)
        allg = list(BT.find_nodes(g, ''))
        eu = [n for n in allg if norm(n.get_node_title()) == 'exitupdate']
        if len(eu) != 1:
            raise RuntimeError('tick: ExitUpdate calls %d (expected 1)' % len(eu))
        eu = eu[0]
        nx = [c.get_owning_node() for c in exec_pin(eu, True).list_connected_pins()]
        if any(norm(n.get_node_title()) == norm(FN_FOLLOW) for n in nx):
            L('tick: already done')
        else:
            if len(nx) != 1 or nx[0].get_name() != 'K2Node_IfThenElse_11' or norm(nx[0].get_node_title()) != 'branch':
                raise RuntimeError('tick: ExitUpdate is followed by %s' % [(n.get_name(), str(n.get_node_title())) for n in nx])
            wb = nx[0]
            cond = [str(c.get_owning_node().get_node_title()) for c in pin(wb, 'Condition').list_connected_pins()]
            if cond != ['Get WindOn']:
                raise RuntimeError('tick: IfThenElse_11 condition is %s' % cond)
            p = eu.get_node_pos()
            fo = node(g, 'CallFunction|' + FN_FOLLOW, p.x + 40, p.y + 300)
            STAGE['rewired'] = True
            EX(eu, fo)
            EX(fo, wb)
            BT.compile_blueprint(bp)
            L('tick: ExitUpdate', eu.get_name(), '->', fo.get_name(), '->', nxt(fo), 'exit next', nxt(eu), 'windon in', prv(wb))
            MADE[:] = []
    # ================= compile check + save =================
    if 'save' in P['steps']:
        bp = unreal.load_asset(ARENA)
        BT.compile_blueprint(bp)
        total, errs = node_errors(bp)
        c = counts(bp)
        st = str(bp.get_editor_property('status'))
        L('check status', st, 'nodes', total, 'errors', len(errs), errs[:6], 'counts', c)
        if errs or 'ERROR' in st.upper():
            raise RuntimeError('compile errors - not saved')
        if c['Get LaserBeam'] != 0 or c[FN_AIM] != 2 or c[FN_HIDE] != 2 or c[FN_FOLLOW] != 1:
            raise RuntimeError('counts not as planned - not saved')
        L('saved', EAL.save_asset(ARENA, only_if_is_dirty=False))
    # ================= read-only check =================
    if 'check' in P['steps']:
        bp = unreal.load_asset(ARENA)
        cdo = unreal.get_default_object(unreal.load_class(None, ARENA_CLS))
        out = {'vars': [v for v in ('EyeL', 'EyeR', 'LaserWidth', 'BeamsOn', 'BeamAim') if v in var_names(bp)]}
        for v in out['vars']:
            out[v] = str(cdo.get_editor_property(v))
        sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        lib = unreal.SubobjectDataBlueprintFunctionLibrary
        tmpl = {}
        for h in sds.k2_gather_subobject_data_for_blueprint(bp):
            tmpl[str(lib.get_variable_name(lib.get_data(h)))] = lib.get_object(lib.get_data(h))
        for comp_name in ('LaserBeam', 'LaserBeam2'):
            cc = tmpl.get(comp_name)
            if cc is None:
                out[comp_name] = 'missing'
                continue
            sm = cc.get_editor_property('static_mesh')
            out[comp_name] = [sm.get_name() if sm else None, [m.get_name() for m in cc.get_editor_property('override_materials') if m],
                              str(cc.get_editor_property('relative_scale3d')), 'visible', cc.get_editor_property('visible'),
                              str(cc.get_collision_profile_name()), 'shadow', cc.get_editor_property('cast_shadow')]
        for gname in (FN_PLACE, FN_AIM, FN_HIDE, FN_FOLLOW):
            gg = graph_or_none(bp, gname)
            out[gname] = None if gg is None else len(list(BT.find_nodes(gg, '')))
        out['counts'] = counts(bp)
        g = BT.get_graph(bp, 'EventGraph')
        calls = []
        for n in BT.find_nodes(g, ''):
            if norm(n.get_node_title()) in (norm(FN_AIM), norm(FN_HIDE), norm(FN_FOLLOW)):
                aim = ''
                if norm(n.get_node_title()) == norm(FN_AIM):
                    aim = [str(c.get_owning_node().get_node_title()) for c in pin(n, AIM).list_connected_pins()]
                calls.append([n.get_name(), str(n.get_node_title()), 'from', prv(n), 'to', nxt(n), aim])
        out['calls'] = calls
        L('check', json.dumps(out, ensure_ascii=False))
    L('DONE', P['steps'])
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
    if STAGE['rewired']:
        L('the EventGraph is half changed and NOT saved - do not save BP_BossArena; tell Claude')
    elif MADE and P.get('rollback', True):
        k = 0
        for n in reversed(MADE):
            try:
                BT.delete_node(n)
                k += 1
            except Exception:
                pass
        L('rollback: deleted', k, 'new nodes (nothing saved)')
