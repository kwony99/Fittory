# build_shadow.py - boss fight with the Shadow (Notion "보스전 기획", 12/03 night, HANDOFF.md 29). Editor Python, not during Play.
# The part no longer comes out of a burst crate: Shadow (only a voice, a rattling wall vent and two eyes in the dark) throws it out of
# a vent on the far wall. Temporary vent model / eye pictures until the art team sends the real ones.
# Steps (P['steps'], default all; each re-runnable):
#   'tex'    Docs/UI_Source/Boss/textures/T_FX_ShadowEye.png, T_FX_DroneXEye.png (make_shadow_tex.py) -> /Game/_Jelly/FX
#            + M_FX_ShadowEye (Unlit, Additive, two sided: Emissive = tex.rgb x tex.a x EyeColor x EyeGlow)
#            + M_FX_DroneXEye (Unlit, Translucent, two sided: Emissive = tex.rgb x XGlow, Opacity = tex.a)
#   'mesh'   /Game/_Jelly/Props/Vent: M_Vent_Metal (dark rusty metal), M_Vent_Dark (Unlit black), SM_Vent_Frame (housing 220 x 150, 33 deep,
#            origin = center on the wall, front = -X; slot 0 VentMetal, slot 1 VentDark = the inside), SM_Vent_Grill (wire grill 176 x 108,
#            origin = its top hinge) - Geometry Script boxes (no import, UE axes)
#   'comps'  BP_BossArena components: VentRoot (2308, -860, 1120 = world 52958, -860, 1480 on the far wall above the left wall light)
#            > VentFrame, VentGrill (-24, 0, 54), ShadowEyeL / R (planes behind the grill, hidden), VentLight (dim cool point light,
#            only during the vent close-ups); XEyeL / R (planes, hidden, put on the drone body when it is knocked out)
#   'vars'   new variables + class defaults (none Instance Editable -> L_MainStage follows the class defaults)
#   'funcs'  VentUpdate(Dt) (grill rattle / open, eyes fade + blink), ShadowSay(Line, Duration) (subtitle, speaker "???"),
#            VentCamCut, BossCamBack, XEyeCut, Snd_VentRattle, Snd_PartLand
#   'events' VentRattle, ShadowIntro (first meeting, before the first laser), StartVentThrow (part out of the vent + round lines)
#   'patch'  Event Tick: IntroCamUpdate -> VentUpdate / NextAttack: laser branch -> Branch (ShadowOn and not ShadowMet) -> ShadowIntro /
#            LaserEnd: Branch (ShadowOn) -> StartVentThrow (else old StartBoxBurst) / PartLanded: Snd_PartLand first /
#            StartPickup: no pick-up animation, the part flies to the right hand in PickupFlyTime / PartHit: bunny line = StunLines[RoundKind] /
#            StartAttackTurn: reminder 1.2 -> 2.2 s / DroneDefeated: X eyes + close-up after the landing shake (Delay 1.4 -> XEyesTime),
#            vent cut + Shadow farewell + "고마워!" before ExitSequence
#   'save'   compile + ErrorMsg of every node -> save BP_BossArena only with 0 errors
#   'check'  values + node counts + dirty packages
# BP steps need a map WITHOUT a BP_BossArena (L_JellyRoom) - L_MainStage is never saved and follows the class defaults.
# Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_shadow.py',encoding='utf-8').read(), {'P': {'steps': ['tex', 'mesh']}})
# Log 'CLAUDE| BSH', Saved/ClaudeSurvey/shadow/build_shadow.json
import unreal, json, os, math, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
from editor_toolset.toolsets.blueprint import _BlueprintCache
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BSH ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['tex', 'mesh', 'comps', 'vars', 'funcs', 'events', 'patch', 'save', 'check'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
ARENA = '/Game/_Jelly/Blueprints/BP_BossArena'
ACLS = ARENA + '.BP_BossArena_C'
FX = '/Game/_Jelly/FX'
VENT = '/Game/_Jelly/Props/Vent'
SRC_TEX = ROOT + 'Docs/UI_Source/Boss/textures/'
OUTJ = ROOT + 'Saved/ClaudeSurvey/shadow/build_shadow.json'
METAL_HIT = '/Game/_Jelly/Sound/BOSS/BOSS_MetalHit.BOSS_MetalHit'
FUNCS = ['VentUpdate', 'ShadowSay', 'VentCamCut', 'BossCamBack', 'XEyeCut', 'Snd_VentRattle', 'Snd_PartLand']
EVS = ['VentRattle', 'ShadowIntro', 'StartVentThrow']
# name, kind, class default
VARS = [
    ('ShadowOn', 'bool', True), ('XEyesOn', 'bool', True), ('ShadowMet', 'bool', False), ('LastSaid', 'bool', False),
    ('RoundKind', 'int', 0), ('LastRoundHP', 'float', 4.0), ('PickupFlyTime', 'float', 0.18),
    ('VentShakeT', 'float', 9.0), ('VentShakeTime', 'float', 0.55), ('VentShakeAmp', 'float', 5.0), ('VentShakeFreq', 'float', 55.0),
    ('GrillOpen', 'float', 0.0), ('GrillOpenTarget', 'float', 0.0), ('GrillOpenAngle', 'float', -75.0), ('GrillSpeed', 'float', 12.0),
    ('EyesNow', 'float', 0.0), ('EyesTarget', 'float', 0.0), ('EyesSpeed', 'float', 6.0), ('BlinkT', 'float', 0.0),
    ('BlinkEvery', 'float', 2.6), ('BlinkLen', 'float', 0.13), ('EyeSize', 'float', 0.34), ('EyeWide', 'float', 1.35),
    ('ShadowName', 'text', '???'), ('ShadowColor', 'LinearColor', (0.68, 0.58, 1.0, 1.0)),
    ('StunLines', 'string[]', ['멈췄다! 지금이야!', '통했어!', '지금이야!']),
    ('PartVentOff', 'Vector', (-40.0, 0.0, -10.0)), ('PartVentArcH', 'float', 260.0), ('PartVentFlyTime', 'float', 1.5),
    ('VentCamLoc', 'Vector', (52350.0, -640.0, 1330.0)), ('VentCamFov', 'float', 45.0),
    ('XEyeOff', 'Vector', (0.0, 17.0, 0.0)), ('XEyeScale', 'float', 0.26), ('XCamDist', 'float', 650.0), ('XCamUp', 'float', 40.0),
    ('XCamFov', 'float', 45.0), ('XEyesTime', 'float', 2.0)]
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

# ---------------- materials ----------------
def material(path, unlit, blend, two_sided):
    pkg, name = path.rsplit('/', 1)
    mat = unreal.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(name, pkg, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('material not made ' + path)
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT if unlit else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property('blend_mode', blend)
    mat.set_editor_property('two_sided', two_sided)
    return mat
def mexp(mat, cls, x, y, **props):
    e = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e
def mul(mat, a, apin, b, bpin, x, y):
    m = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, x, y)
    MEL.connect_material_expressions(a, apin, m, 'A'); MEL.connect_material_expressions(b, bpin, m, 'B')
    return m
def finish_mat(mat, path):
    MEL.recompile_material(mat)
    L('material', path, EAL.save_asset(path, only_if_is_dirty=False))

def step_tex():
    for name in ('T_FX_ShadowEye', 'T_FX_DroneXEye'):
        if not os.path.exists(SRC_TEX + name + '.png'):
            raise RuntimeError('missing ' + SRC_TEX + name + '.png (run Docs/UI_Source/Boss/tools/make_shadow_tex.py)')
        t = unreal.AssetImportTask()
        t.filename = SRC_TEX + name + '.png'; t.destination_path = FX; t.destination_name = name
        t.automated = True; t.save = False; t.replace_existing = True
        AT.import_asset_tasks([t])
        tex = unreal.load_asset(FX + '/' + name)
        if tex is None:
            raise RuntimeError('import failed ' + name)
        tex.set_editor_property('srgb', True)
        L('tex', name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), EAL.save_asset(FX + '/' + name, only_if_is_dirty=False))
    p = FX + '/M_FX_ShadowEye'
    mat = material(p, True, unreal.BlendMode.BLEND_ADDITIVE, True)
    ts = mexp(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1000, 0, parameter_name='EyeTex', texture=unreal.load_asset(FX + '/T_FX_ShadowEye'))
    col = mexp(mat, unreal.MaterialExpressionVectorParameter, -1000, 320, parameter_name='EyeColor', default_value=unreal.LinearColor(1.0, 0.85, 0.45, 1.0))
    gl = mexp(mat, unreal.MaterialExpressionScalarParameter, -1000, 520, parameter_name='EyeGlow', default_value=4.0)
    m1 = mul(mat, ts, 'RGB', ts, 'A', -700, 0)
    m2 = mul(mat, m1, '', col, '', -500, 120)
    m3 = mul(mat, m2, '', gl, '', -300, 200)
    MEL.connect_material_property(m3, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish_mat(mat, p)
    p = FX + '/M_FX_DroneXEye'
    mat = material(p, True, unreal.BlendMode.BLEND_TRANSLUCENT, True)
    ts = mexp(mat, unreal.MaterialExpressionTextureSampleParameter2D, -900, 0, parameter_name='XTex', texture=unreal.load_asset(FX + '/T_FX_DroneXEye'))
    gl = mexp(mat, unreal.MaterialExpressionScalarParameter, -900, 300, parameter_name='XGlow', default_value=1.6)
    m1 = mul(mat, ts, 'RGB', gl, '', -500, 60)
    MEL.connect_material_property(m1, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(ts, 'A', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)

# ---------------- vent meshes (Geometry Script) ----------------
# (material id, center, size) in cm, UE axes, front of the vent = -X
FRAME_BOXES = [(0, (-15, 0, 65), (30, 220, 20)), (0, (-15, 0, -65), (30, 220, 20)),          # top / bottom bar
               (0, (-15, -100, 0), (30, 20, 110)), (0, (-15, 100, 0), (30, 20, 110))]        # left / right bar
FRAME_BOXES += [(0, (-31.5, y, z), (3, 6, 6)) for y in (-100, 100) for z in (-65, 65)]       # bolts
FRAME_BOXES += [(1, (-2.5, 0, 0), (3, 180, 110)),                                            # dark back plate
                (1, (-15, 0, 54), (22, 180, 2)), (1, (-15, 0, -54), (22, 180, 2)),           # dark lining top / bottom
                (1, (-15, -89, 0), (22, 2, 106)), (1, (-15, 89, 0), (22, 2, 106))]           # dark lining left / right
GRILL_BOXES = [(0, (-0.5, 0, -2), (3, 176, 4)), (0, (-0.5, 0, -106), (3, 176, 4)),            # border top / bottom (origin = top hinge)
               (0, (-0.5, -86, -54), (3, 4, 100)), (0, (-0.5, 86, -54), (3, 4, 100))]         # border left / right
GRILL_BOXES += [(0, (-0.5, -72 + 16 * i, -54), (1.4, 2.4, 100)) for i in range(10)]          # vertical wires
GRILL_BOXES += [(0, (-1.1, 0, -96 + 16 * j), (1.4, 168, 2.4)) for j in range(6)]             # horizontal wires
def build_dm(boxes):
    GSP = unreal.GeometryScript_Primitives
    dm = unreal.new_object(unreal.DynamicMesh)
    for mid, c, d in boxes:
        o = unreal.GeometryScriptPrimitiveOptions()
        o.set_editor_property('material_id', mid)
        xf = unreal.Transform(location=unreal.Vector(*[float(a) for a in c]))
        GSP.append_box(dm, o, xf, float(d[0]), float(d[1]), float(d[2]), 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.CENTER)
    return dm
def step_mesh():
    GSA = unreal.GeometryScript_AssetUtils
    GSN = unreal.GeometryScript_NewAssetUtils
    p = VENT + '/M_Vent_Metal'
    metal = material(p, False, unreal.BlendMode.BLEND_OPAQUE, False)
    c = mexp(metal, unreal.MaterialExpressionConstant3Vector, -500, 0, constant=unreal.LinearColor(0.16, 0.12, 0.09, 1.0))
    mt = mexp(metal, unreal.MaterialExpressionConstant, -500, 200, r=0.75)
    rg = mexp(metal, unreal.MaterialExpressionConstant, -500, 320, r=0.55)
    MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(mt, '', unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(rg, '', unreal.MaterialProperty.MP_ROUGHNESS)
    finish_mat(metal, p)
    p = VENT + '/M_Vent_Dark'
    dark = material(p, True, unreal.BlendMode.BLEND_OPAQUE, False)
    c = mexp(dark, unreal.MaterialExpressionConstant3Vector, -500, 0, constant=unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
    MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish_mat(dark, p)
    for path, boxes, mats, names in ((VENT + '/SM_Vent_Frame', FRAME_BOXES, [metal, dark], ['VentMetal', 'VentDark']),
                                     (VENT + '/SM_Vent_Grill', GRILL_BOXES, [metal], ['VentMetal'])):
        dm = build_dm(boxes)
        if EAL.does_asset_exist(path):
            sm = unreal.load_asset(path)
        else:
            o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
            o.set_editor_property('enable_recompute_normals', False)
            o.set_editor_property('enable_recompute_tangents', True)
            o.set_editor_property('enable_nanite', False)
            o.set_editor_property('enable_collision', False)
            r = GSN.create_new_static_mesh_asset_from_mesh(dm, path, o)
            sm = r[0] if isinstance(r, tuple) else r
            if sm is None:
                raise RuntimeError('could not make ' + path + ' ' + str(r))
        co = unreal.GeometryScriptCopyMeshToAssetOptions()
        co.set_editor_property('enable_recompute_normals', False)
        co.set_editor_property('enable_recompute_tangents', True)
        co.set_editor_property('replace_materials', True)
        co.set_editor_property('new_materials', mats)
        co.set_editor_property('new_material_slot_names', names)
        try:
            r = GSA.copy_mesh_to_static_mesh(dm, sm, co, unreal.GeometryScriptMeshWriteLOD())
        except TypeError:
            r = GSA.copy_mesh_to_static_mesh(dm, sm, co, unreal.GeometryScriptMeshWriteLOD(), True)
        EAL.save_asset(path, only_if_is_dirty=False)
        b = sm.get_bounds()
        slots = [(str(m.get_editor_property('material_slot_name')), m.get_editor_property('material_interface').get_name() if m.get_editor_property('material_interface') else None)
                 for m in sm.get_editor_property('static_materials')]
        R.setdefault('meshes', {})[path] = {'origin': v3(b.origin), 'extent': v3(b.box_extent), 'tris': sm.get_num_triangles(0), 'slots': slots}
        L('mesh', path, 'outcome', r, 'tris', sm.get_num_triangles(0), 'origin', v3(b.origin), 'extent', v3(b.box_extent), 'slots', slots)

# ---------------- BP_BossArena ----------------
def step_comps():
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    bp = unreal.load_asset(ARENA)
    have = {}
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        have[str(lib.get_variable_name(lib.get_data(h)))] = h
    def comp(name, cls, parent):
        h = have.get(name)
        if h is None:
            h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=have[parent], new_class=cls, blueprint_context=bp))
            sds.rename_subobject(h, unreal.Text(name))
            have[name] = h
            L('comp added', name, 'fail:', fail)
        return lib.get_object(lib.get_data(h))
    def basic(c, vis):
        c.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
        c.set_editor_property('visible', vis)
        if isinstance(c, unreal.PrimitiveComponent):
            c.set_collision_profile_name('NoCollision')
            c.set_editor_property('generate_overlap_events', False)
    plane = unreal.load_asset('/Engine/BasicShapes/Plane.Plane')
    vr = comp('VentRoot', unreal.SceneComponent, 'DefaultSceneRoot'); basic(vr, True)
    vr.set_editor_property('relative_location', unreal.Vector(2308.0, -860.0, 1120.0))
    vf = comp('VentFrame', unreal.StaticMeshComponent, 'VentRoot'); basic(vf, True)
    vf.set_editor_property('static_mesh', unreal.load_asset(VENT + '/SM_Vent_Frame'))
    vf.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 0.0))
    vg = comp('VentGrill', unreal.StaticMeshComponent, 'VentRoot'); basic(vg, True)
    vg.set_editor_property('static_mesh', unreal.load_asset(VENT + '/SM_Vent_Grill'))
    vg.set_editor_property('relative_location', unreal.Vector(-24.0, 0.0, 54.0))
    # dim cool light on the vent, only on during the vent close-ups (VentCamCut on, BossCamBack off)
    vl = comp('VentLight', unreal.PointLightComponent, 'VentRoot'); basic(vl, False)
    vl.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    vl.set_editor_property('intensity', 4.0)              # 60 cd at -150 lit the whole wall bright blue (Play test 2); 3 cd at (-70, 0, -30) left a hot spot on the bottom bar
    vl.set_editor_property('attenuation_radius', 240.0)
    vl.set_editor_property('light_color', unreal.Color(r=150, g=175, b=255, a=255))   # keywords: positional order is B, G, R, A
    vl.set_editor_property('cast_shadows', False)
    vl.set_editor_property('relative_location', unreal.Vector(-100.0, 0.0, 5.0))
    # plane normal (local Z) -> into the room (-X), local X -> up (the blink squashes local X)
    r_eye = unreal.MathLibrary.make_rot_from_zx(unreal.Vector(-1.0, 0.0, 0.0), unreal.Vector(0.0, 0.0, 1.0))
    for nm, y in (('ShadowEyeL', -20.0), ('ShadowEyeR', 20.0)):
        e = comp(nm, unreal.StaticMeshComponent, 'VentRoot'); basic(e, False)
        e.set_editor_property('static_mesh', plane)
        e.set_editor_property('override_materials', [unreal.load_asset(FX + '/M_FX_ShadowEye')])
        e.set_editor_property('cast_shadow', False)
        e.set_editor_property('relative_location', unreal.Vector(-12.0, y, 8.0))
        e.set_editor_property('relative_rotation', r_eye)
        e.set_editor_property('relative_scale3d', unreal.Vector(0.5, 0.5, 1.0))
    # X eyes: relative to the drone Body once attached (KeepRelative): normal -> body +Y (its face), local X -> body up
    r_x = unreal.MathLibrary.make_rot_from_zx(unreal.Vector(0.0, 1.0, 0.0), unreal.Vector(0.0, 0.0, 1.0))
    for nm, x in (('XEyeL', 27.8), ('XEyeR', -27.8)):
        e = comp(nm, unreal.StaticMeshComponent, 'DefaultSceneRoot'); basic(e, False)
        e.set_editor_property('static_mesh', plane)
        e.set_editor_property('override_materials', [unreal.load_asset(FX + '/M_FX_DroneXEye')])
        e.set_editor_property('cast_shadow', False)
        e.set_editor_property('relative_location', unreal.Vector(x, 73.3, 1.8))
        e.set_editor_property('relative_rotation', r_x)
        e.set_editor_property('relative_scale3d', unreal.Vector(0.26, 0.26, 0.26))
    R['r_eye'] = {'rot': str(r_eye), 'up(Z)': v3(r_eye.get_up_vector()), 'fwd(X)': v3(r_eye.get_forward_vector())}
    R['r_x'] = {'rot': str(r_x), 'up(Z)': v3(r_x.get_up_vector()), 'fwd(X)': v3(r_x.get_forward_vector())}
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    L('comps', sorted(k for k in have if k.startswith(('Vent', 'ShadowEye', 'XEye'))), 'r_eye', R['r_eye'], 'r_x', R['r_x'])

def step_vars():
    bp = unreal.load_asset(ARENA)
    have = var_names(bp)
    for nm, kind, _v in VARS:
        if nm in have:
            continue
        if kind == 'string[]':
            BT.add_variable(bp, nm, 'string', None, ContainerType.ARRAY)
        else:
            BT.add_variable(bp, nm, kind, None, None)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ACLS))
    for nm, kind, v in VARS:
        cdo.set_editor_property(nm, V(kind, v))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    L('vars', {nm: str(cdo.get_editor_property(nm)) for nm, _k, _v in VARS})

def clear_event_tree(ev):
    seen = set(); stack = [ev]; out = []
    while stack:
        n = stack.pop()
        if n.get_name() in seen:
            continue
        seen.add(n.get_name())
        if n.get_name() != ev.get_name():
            out.append(n)
        for p in n.list_all_pins():
            o = p.get_pin_direction() == OUT
            if (o and is_exec_pin(p)) or ((not o) and (not is_exec_pin(p))):
                for c in p.list_connected_pins():
                    stack.append(c.get_owning_node())
    for n in out:
        BT.delete_node(n)
    return len(out)

def step_funcs():
    bp = unreal.load_asset(ARENA)
    gs = {}
    for nm in FUNCS:
        gs[nm] = fgraph(bp, nm, True)
    fparam(gs['VentUpdate'], 'Dt', 'float')
    fparam(gs['ShadowSay'], 'Line', 'text'); fparam(gs['ShadowSay'], 'Duration', 'float')
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    _BlueprintCache.invalidate(bp)
    # ---- VentUpdate(Dt): grill rattle + open, eyes fade + blink ----
    g = BT.get_graph(bp, 'VentUpdate'); en = entry(g); en.set_node_pos(IP(0, 0)); dt = pin(en, 'Dt', True)
    s1 = SV(g, en, 'VentShakeT', OP(g, 'Add', GV(g, 'VentShakeT', 60, 260), dt, 300, 260), 300, 0)
    t = pin(s1, 'Output_Get', True)
    fi = T(g, 'FInterp', 820, 260)
    link(GV(g, 'GrillOpen', 600, 260), None, fi, 'Current'); link(GV(g, 'GrillOpenTarget', 600, 380), None, fi, 'Target')
    link(dt, None, fi, 'DeltaTime'); link(GV(g, 'GrillSpeed', 600, 500), None, fi, 'InterpSpeed')
    s2 = SV(g, s1, 'GrillOpen', pin(fi, 'ReturnValue', True), 1100, 0)
    go = pin(s2, 'Output_Get', True)
    open_p = OP(g, 'Mul', go, GV(g, 'GrillOpenAngle', 1300, 300), 1550, 300)
    sn = T(g, 'Sin', 1550, 460); link(OP(g, 'Mul', t, GV(g, 'VentShakeFreq', 1300, 480), 1400, 460), None, sn, 'A')
    fall = OP(g, 'Sub', '1.0', OP(g, 'Div', t, GV(g, 'VentShakeTime', 1300, 640), 1450, 620), 1650, 620)
    mx = T(g, 'FMax', 1850, 620); setv(mx, 'A', '0.0'); link(fall, None, mx, 'B')
    shake = OP(g, 'Mul', OP(g, 'Mul', pin(sn, 'ReturnValue', True), GV(g, 'VentShakeAmp', 1750, 520), 1950, 480), pin(mx, 'ReturnValue', True), 2150, 520)
    pitch = OP(g, 'Add', open_p, shake, 2350, 380)
    mr = T(g, 'MakeRot', 2550, 380); setv(mr, 'Roll', '0.0'); setv(mr, 'Yaw', '0.0'); link(pitch, None, mr, 'Pitch')
    rr = EXT(g, 'RelRot', GV(g, 'VentGrill', 2550, 220), 2800, 0); EX(s2, rr); link(mr, 'ReturnValue', rr, 'NewRotation')
    fe = T(g, 'FInterp', 3100, 260)
    link(GV(g, 'EyesNow', 2900, 260), None, fe, 'Current'); link(GV(g, 'EyesTarget', 2900, 380), None, fe, 'Target')
    link(dt, None, fe, 'DeltaTime'); link(GV(g, 'EyesSpeed', 2900, 500), None, fe, 'InterpSpeed')
    s3 = SV(g, rr, 'EyesNow', pin(fe, 'ReturnValue', True), 3350, 0)
    en_ = pin(s3, 'Output_Get', True)
    bt = OP(g, 'Add', GV(g, 'BlinkT', 3500, 300), dt, 3700, 300)
    wrap = OP(g, 'Ge', bt, GV(g, 'BlinkEvery', 3700, 440), 3900, 400)
    s4 = SV(g, s3, 'BlinkT', SELF_(g, '0.0', bt, wrap, 4100, 300), 4300, 0)
    blink = SELF_(g, '0.12', '1.0', OP(g, 'Lt', pin(s4, 'Output_Get', True), GV(g, 'BlinkLen', 4400, 460), 4600, 420), 4800, 400)
    w = OP(g, 'Mul', GV(g, 'EyeSize', 4700, 600), en_, 4900, 600)
    h = OP(g, 'Mul', w, blink, 5100, 520)
    ww = OP(g, 'Mul', w, GV(g, 'EyeWide', 4900, 760), 5100, 700)
    sc = MV(g, 5300, 520, h, ww, '1.0')
    prev = s4; x = 5500
    for comp in ('ShadowEyeL', 'ShadowEyeR'):
        n = EXT(g, 'RelScale', GV(g, comp, x, 220), x + 220, 0); EX(prev, n); link(sc, None, n, 'NewScale3D'); prev = n; x += 450
    vis = OP(g, 'Gt', en_, '0.02', x, 420)
    for comp in ('ShadowEyeL', 'ShadowEyeR'):
        n = EXT(g, 'CVis', GV(g, comp, x, 220), x + 220, 0); EX(prev, n); link(vis, None, n, 'bNewVisibility'); prev = n; x += 450
    L('VentUpdate built', len(BT.find_nodes(g, '')), 'nodes')
    # ---- ShadowSay(Line, Duration): subtitle with the Shadow's name / colour ----
    g = BT.get_graph(bp, 'ShadowSay'); en = entry(g); en.set_node_pos(IP(0, 0))
    sw = dpin(EXT(g, 'SubW', GV(g, 'PlayerRef', 60, 260), 260, 260))
    sl = EXT(g, 'LineAs', sw, 600, 0); EX(en, sl)
    link(GV(g, 'ShadowName', 380, 380), None, sl, 'Speaker'); link(GV(g, 'ShadowColor', 380, 480), None, sl, 'SpeakerColor')
    link(pin(en, 'Line', True), None, sl, 'Line'); link(pin(en, 'Duration', True), None, sl, 'Duration')
    # ---- VentCamCut: ExitCam on VentCamLoc looking at the vent, view = this arena ----
    g = BT.get_graph(bp, 'VentCamCut'); en = entry(g); en.set_node_pos(IP(0, 0))
    vloc = OP(g, 'Add', dpin(EXT(g, 'CLoc', GV(g, 'VentRoot', 0, 420), 200, 420)), MV(g, 200, 560, '-20.0', '0.0', '0.0'), 450, 440)
    la = T(g, 'LookAt', 650, 300); link(GV(g, 'VentCamLoc', 450, 300), None, la, 'Start'); link(vloc, None, la, 'Target')
    c1 = EXT(g, 'CSetLR', GV(g, 'ExitCam', 600, 160), 900, 0); EX(en, c1)
    link(GV(g, 'VentCamLoc', 700, 420), None, c1, 'NewLocation'); link(la, 'ReturnValue', c1, 'NewRotation'); setv(c1, 'bTeleport', 'true')
    c2 = EXT(g, 'FOV', GV(g, 'ExitCam', 1200, 160), 1400, 0); EX(c1, c2); link(GV(g, 'VentCamFov', 1200, 300), None, c2, 'InFieldOfView')
    ga = T(g, 'ActorOf', 1700, 0); EX(c2, ga); unreal.load_class(None, ACLS); setv(ga, 'ActorClass', ACLS)
    if 'BP_BossArena' not in pv(ga, 'ActorClass'):
        raise RuntimeError('ActorClass pin empty: ' + pv(ga, 'ActorClass'))
    vt = EXT(g, 'ViewT', dpin(T(g, 'PC', 1900, 260)), 2100, 0); EX(ga, vt)
    link(ga, 'ReturnValue', vt, 'NewViewTarget'); setv(vt, 'BlendTime', '0.0')
    lo = EXT(g, 'CVis', GV(g, 'VentLight', 2300, 200), 2500, 0); EX(vt, lo); setv(lo, 'bNewVisibility', 'true')
    # ---- BossCamBack: vent light off, view = BossCam (Cam_Boss) again ----
    g = BT.get_graph(bp, 'BossCamBack'); en = entry(g); en.set_node_pos(IP(0, 0))
    lf = EXT(g, 'CVis', GV(g, 'VentLight', 100, 200), 300, 0); EX(en, lf); setv(lf, 'bNewVisibility', 'false')
    vt = EXT(g, 'ViewT', dpin(T(g, 'PC', 400, 260)), 700, 0); EX(lf, vt)
    link(GV(g, 'BossCam', 500, 380), None, vt, 'NewViewTarget'); setv(vt, 'BlendTime', '0.0')
    # ---- XEyeCut: X eyes onto the knocked-out drone's lenses + close-up of its face ----
    g = BT.get_graph(bp, 'XEyeCut'); en = entry(g); en.set_node_pos(IP(0, 0))
    body = dpin(EXT(g, 'Body', GV(g, 'Drone', 0, 300), 200, 300))
    prev = en; x = 400
    for comp, eye in (('XEyeL', 'EyeL'), ('XEyeR', 'EyeR')):
        at = EXT(g, 'Attach', GV(g, comp, x, 200), x + 200, 0); EX(prev, at); link(body, None, at, 'Parent')
        for r_ in ('LocationRule', 'RotationRule', 'ScaleRule'):
            setv(at, r_, 'KeepRelative')
        rl = EXT(g, 'RelLoc', GV(g, comp, x + 450, 200), x + 650, 0); EX(at, rl)
        link(OP(g, 'Add', GV(g, eye, x + 450, 340), GV(g, 'XEyeOff', x + 450, 440), x + 600, 380), None, rl, 'NewLocation')
        xs = GV(g, 'XEyeScale', x + 900, 340)
        rs = EXT(g, 'RelScale', GV(g, comp, x + 900, 200), x + 1100, 0); EX(rl, rs); link(MV(g, x + 1050, 380, xs, xs, xs), None, rs, 'NewScale3D')
        vs = EXT(g, 'CVis', GV(g, comp, x + 1350, 200), x + 1550, 0); EX(rs, vs); setv(vs, 'bNewVisibility', 'true')
        prev = vs; x += 1900
    mid = OP(g, 'Add', OP(g, 'Mul', OP(g, 'Add', GV(g, 'EyeL', x, 500), GV(g, 'EyeR', x, 600), x + 200, 540), MV(g, x + 200, 700, '0.5', '0.5', '0.5'), x + 400, 560),
             GV(g, 'XEyeOff', x + 400, 720), x + 600, 600)
    xl = T(g, 'XfLoc', x + 800, 560); link(dpin(EXT(g, 'CXf', body, x + 600, 460)), None, xl, 'T'); link(mid, None, xl, 'Location')
    eyemid = pin(xl, 'ReturnValue', True)
    face = dpin(EXT(g, 'RightV', body, x + 800, 760))
    dist = GV(g, 'XCamDist', x + 800, 900)
    camloc = OP(g, 'Add', OP(g, 'Add', eyemid, OP(g, 'Mul', face, MV(g, x + 1000, 880, dist, dist, dist), x + 1200, 800), x + 1400, 640),
                MV(g, x + 1400, 900, '0.0', '0.0', GV(g, 'XCamUp', x + 1250, 1000)), x + 1600, 700)
    la = T(g, 'LookAt', x + 1800, 560); link(camloc, None, la, 'Start'); link(eyemid, None, la, 'Target')
    c1 = EXT(g, 'CSetLR', GV(g, 'ExitCam', x, 160), x + 2000, 0); EX(prev, c1)
    link(camloc, None, c1, 'NewLocation'); link(la, 'ReturnValue', c1, 'NewRotation'); setv(c1, 'bTeleport', 'true')
    c2 = EXT(g, 'FOV', GV(g, 'ExitCam', x + 2200, 160), x + 2400, 0); EX(c1, c2); link(GV(g, 'XCamFov', x + 2200, 300), None, c2, 'InFieldOfView')
    ga = T(g, 'ActorOf', x + 2700, 0); EX(c2, ga); setv(ga, 'ActorClass', ACLS)
    if 'BP_BossArena' not in pv(ga, 'ActorClass'):
        raise RuntimeError('ActorClass pin empty: ' + pv(ga, 'ActorClass'))
    vt = EXT(g, 'ViewT', dpin(T(g, 'PC', x + 2900, 260)), x + 3100, 0); EX(ga, vt)
    link(ga, 'ReturnValue', vt, 'NewViewTarget'); setv(vt, 'BlendTime', '0.0')
    # ---- temporary sounds (sound team: vent rattle + part landing) ----
    for fn, vol, pitch in (('Snd_VentRattle', '0.6', '0.6'), ('Snd_PartLand', '0.35', '1.7')):
        g = BT.get_graph(bp, fn); en = entry(g); en.set_node_pos(IP(0, 0))
        n = T(g, 'Snd2D', 300, 0); EX(en, n)
        unreal.load_object(None, METAL_HIT)
        pin(n, 'Sound').set_pin_value(METAL_HIT)
        if 'BOSS_MetalHit' not in pv(n, 'Sound'):
            raise RuntimeError('sound pin empty in ' + fn)
        setv(n, 'VolumeMultiplier', vol); setv(n, 'PitchMultiplier', pitch)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    _BlueprintCache.invalidate(bp)
    L('funcs built', {nm: len(BT.find_nodes(BT.get_graph(bp, nm), '')) for nm in FUNCS})

def step_events():
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'EventGraph')
    ys = []
    for n in BT.find_nodes(g, ''):
        try:
            ys.append(int(n.get_editor_property('node_pos_y')))
        except Exception:
            pass
    y0 = (max(ys) if ys else 60000) + 4000
    EV = {}; Y = {}
    for i, nm in enumerate(EVS):
        old = [n for n in BT.find_nodes(g, nm) if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == nm.lower()]
        if old:
            e = old[0]; Y[nm] = npos(e)[1]
        else:
            Y[nm] = y0 + i * 1800
            e = BT.add_event(bp, nm, IP(0, Y[nm]))
            e.set_node_pos(IP(0, Y[nm]))
        k = clear_event_tree(e)
        if k:
            L('cleared', nm, k)
        EV[nm] = e
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    _BlueprintCache.invalidate(bp)
    g = BT.get_graph(bp, 'EventGraph')
    # ---- VentRattle: grill shake from now + rattle sound ----
    e = EV['VentRattle']; y = Y['VentRattle']
    s = SV(g, e, 'VentShakeT', '0.0', 300, y)
    CALL(g, s, 'Snd_VentRattle', 600, y)
    # ---- ShadowIntro: first meeting (after the first wind attack, before the first laser) ----
    e = EV['ShadowIntro']; y = Y['ShadowIntro']; x = 300
    p_ = SV(g, e, 'ShadowMet', 'true', x, y)
    p_ = SV(g, p_, 'EyesTarget', '1.0', x + 300, y)
    p_ = CALL(g, p_, 'VentRattle', x + 600, y)
    p_ = delay(g, p_, '0.6', x + 900, y)
    p_ = CALL(g, p_, 'VentCamCut', x + 1150, y)
    p_ = shadow(g, p_, '...야, 토끼.', '1.8', x + 1450, y)
    p_ = delay(g, p_, '1.9', x + 1800, y)
    p_ = say(g, p_, '누, 누구야?! 나 지금 바빠!', '2.1', x + 2050, y)
    p_ = delay(g, p_, '2.2', x + 2550, y)
    p_ = shadow(g, p_, '그 드론, 그냥 피하기만 해선 못 이겨.', '2.6', x + 2800, y)
    p_ = delay(g, p_, '2.7', x + 3150, y)
    p_ = CALL(g, p_, 'BossCamBack', x + 3400, y)
    p_ = say(g, p_, '그럼 어떡해?!', '1.5', x + 3650, y)
    p_ = delay(g, p_, '1.6', x + 4150, y)
    p_ = shadow(g, p_, '...기다려.', '1.6', x + 4400, y)
    p_ = delay(g, p_, '1.8', x + 4750, y)
    p_ = SV(g, p_, 'EyesTarget', '0.0', x + 5000, y)
    CALL(g, p_, 'StartLaser', x + 5300, y)
    # ---- StartVentThrow: round line(s), the grill flips open, the part flies out of the vent to the middle lane ----
    e = EV['StartVentThrow']; y = Y['StartVentThrow']; x = 300
    pc = SV(g, e, 'PartCount', OP(g, 'Add', GV(g, 'PartCount', x - 100, y + 260), '1', x + 100, y + 260), x, y)
    cnt = pin(pc, 'Output_Get', True)
    at = EXT(g, 'Attach', GV(g, 'PartMesh', x + 300, y + 200), x + 500, y); EX(pc, at)
    link(GV(g, 'DefaultSceneRoot', x + 300, y + 320), None, at, 'Parent')
    for r_ in ('LocationRule', 'RotationRule', 'ScaleRule'):
        setv(at, r_, 'KeepWorld')
    p_ = SV(g, at, 'EyesTarget', '1.0', x + 900, y)
    p_ = CALL(g, p_, 'VentRattle', x + 1200, y)
    b1 = T(g, 'Branch', x + 1500, y); EX(p_, b1); link(OP(g, 'Eq', cnt, '1', x + 1300, y + 300), None, b1, 'Condition')
    # [J]: the throw itself (4 ways come here)
    jx, jy = x + 4200, y
    j0 = T(g, 'Delay', jx, jy); setv(j0, 'Duration', '0.5')
    p_ = SV(g, j0, 'GrillOpenTarget', '1.0', jx + 250, jy)
    p_ = delay(g, p_, '0.15', jx + 550, jy)
    vfrom = OP(g, 'Add', dpin(EXT(g, 'CLoc', GV(g, 'VentRoot', jx + 600, jy + 300), jx + 800, jy + 300)), GV(g, 'PartVentOff', jx + 800, jy + 420), jx + 1000, jy + 330)
    sf = SV(g, p_, 'PartFrom', vfrom, jx + 800, jy)
    pto = MV(g, jx + 1100, jy + 300, OP(g, 'Add', GV(g, 'HomeX', jx + 900, jy + 500), '40.0', jx + 1050, jy + 500), '0.0',
             OP(g, 'Add', GV(g, 'LaserFloorZ', jx + 900, jy + 620), '14.0', jx + 1050, jy + 620))
    p_ = SV(g, sf, 'PartTo', pto, jx + 1200, jy)
    p_ = SV(g, p_, 'PartArcH', GV(g, 'PartVentArcH', jx + 1350, jy + 260), jx + 1500, jy)
    p_ = SV(g, p_, 'PartFlyTime', GV(g, 'PartVentFlyTime', jx + 1650, jy + 260), jx + 1800, jy)
    p_ = SV(g, p_, 'PartT', '0.0', jx + 2100, jy)
    cl = EXT(g, 'CSetLoc', GV(g, 'PartMesh', jx + 2300, jy + 220), jx + 2450, jy); EX(p_, cl)
    link(pin(sf, 'Output_Get', True), None, cl, 'NewLocation'); setv(cl, 'bTeleport', 'true')
    vv = EXT(g, 'CVis', GV(g, 'PartMesh', jx + 2700, jy + 220), jx + 2850, jy); EX(cl, vv)
    setv(vv, 'bNewVisibility', 'true'); setv(vv, 'bPropagateToChildren', 'true')
    p_ = SV(g, vv, 'PartMode', '1', jx + 3150, jy)
    p_ = delay(g, p_, '1.2', jx + 3450, jy)
    p_ = SV(g, p_, 'GrillOpenTarget', '0.0', jx + 3700, jy)
    p_ = CALL(g, p_, 'VentRattle', jx + 4000, jy)
    p_ = delay(g, p_, '0.8', jx + 4300, jy)
    SV(g, p_, 'EyesTarget', '0.0', jx + 4550, jy)
    # round 1: "지금! 받아! 저 녀석한테 던져!"
    r0 = SV(g, b1, 'RoundKind', '0', x + 1800, y - 400, 'then')
    EX(shadow(g, r0, '지금! 받아! 저 녀석한테 던져!', '2.4', x + 2100, y - 400), j0)
    # later rounds
    last = OP(g, 'And', OP(g, 'Le', GV(g, 'DroneHP', x + 1500, y + 500), GV(g, 'LastRoundHP', x + 1500, y + 600), x + 1700, y + 520),
              NOT1(g, GV(g, 'LastSaid', x + 1500, y + 720), x + 1700, y + 700), x + 1900, y + 560)
    b2 = T(g, 'Branch', x + 1800, y + 150); EX(b1, b2, 'else'); link(last, None, b2, 'Condition')
    l1 = SV(g, b2, 'LastSaid', 'true', x + 2100, y + 100, 'then')
    l2 = SV(g, l1, 'RoundKind', '2', x + 2400, y + 100)
    EX(shadow(g, l2, '마지막이야.', '1.8', x + 2700, y + 100), j0)
    k1 = SV(g, b2, 'RoundKind', '1', x + 2100, y + 400, 'else')
    b3 = T(g, 'Branch', x + 2400, y + 400); EX(k1, b3); link(OP(g, 'Eq', cnt, '2', x + 2200, y + 600), None, b3, 'Condition')
    a1 = say(g, b3, '아까 그거 너지?', '1.8', x + 2700, y + 300, 'then')
    a2 = delay(g, a1, '1.9', x + 3200, y + 300)
    EX(shadow(g, a2, '또 간다.', '1.5', x + 3450, y + 300), j0)
    EX(shadow(g, b3, '또 간다.', '1.5', x + 2700, y + 650, 'else'), j0)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    L('events built', {nm: len(chain(EV[nm])) for nm in EVS})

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

def pure_inputs(n):
    out = []; stack = [n]; seen = set()
    while stack:
        m = stack.pop()
        for p in pins(m, IN):
            if is_exec_pin(p):
                continue
            for q in p.list_connected_pins():
                src = q.get_owning_node()
                if src.get_name() in seen or any(is_exec_pin(pp) for pp in src.list_all_pins()):
                    continue
                seen.add(src.get_name()); out.append(src); stack.append(src)
    return out
def delete_with_inputs(nodes):
    doomed = {n.get_name(): n for n in nodes}
    cand = []
    for n in nodes:
        cand += pure_inputs(n)
    changed = True
    while changed:
        changed = False
        for c in cand:
            if c.get_name() in doomed:
                continue
            outs = [q.get_owning_node().get_name() for p in pins(c, OUT) for q in p.list_connected_pins()]
            if outs and all(o in doomed for o in outs):
                doomed[c.get_name()] = c; changed = True
    names = sorted(doomed)
    for n in doomed.values():
        BT.delete_node(n)
    return names

def step_patch():
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'EventGraph')
    allg = list(BT.find_nodes(g, ''))
    done = []
    # (1) Event Tick: IntroCamUpdate -> VentUpdate -> (old next)
    if any(is_call(n, 'ventupdate') for n in allg):
        done.append('tick: already')
    else:
        ic = [n for n in allg if is_call(n, 'introcamupdate')]
        ev = [n for n in allg if isinstance(n, unreal.K2Node_Event) and title(n) == 'eventtick']
        if len(ic) != 1 or len(ev) != 1:
            raise RuntimeError('tick: IntroCamUpdate %d, Event Tick %d' % (len(ic), len(ev)))
        o = exec_pin(ic[0], True); nx = o.list_connected_pins()
        if len(nx) != 1:
            raise RuntimeError('IntroCamUpdate has %d next' % len(nx))
        x, y = npos(ic[0])
        vu = node(g, 'CallFunction|VentUpdate', x + 60, y + 330)
        link(pin(ev[0], 'DeltaSeconds', True), None, vu, 'Dt')
        R['rewired'] = True
        insert_between(o, nx[0], vu, vu)
        done.append('tick: IntroCamUpdate -> VentUpdate -> ' + nx[0].get_owning_node().get_name())
    # (2) NextAttack: laser way -> Branch (ShadowOn AND NOT ShadowMet) -> ShadowIntro / else StartLaser
    na = find_event(g, 'NextAttack'); order = chain(na)
    if any(is_call(n, 'shadowintro') for n in order):
        done.append('nextattack: already')
    else:
        sl = first(order, 'startlaser', cls=unreal.K2Node_CallFunction)
        src = exec_pin(sl).list_connected_pins()
        if len(src) != 1 or not title(src[0].get_owning_node()).startswith('branch'):
            raise RuntimeError('StartLaser in NextAttack is not run by one Branch: %s' % [q.get_owning_node().get_name() for q in src])
        x, y = npos(sl); y += 500
        br = T(g, 'Branch', x, y)
        link(OP(g, 'And', GV(g, 'ShadowOn', x - 500, y + 200), NOT1(g, GV(g, 'ShadowMet', x - 500, y + 320), x - 300, y + 320), x - 150, y + 240), None, br, 'Condition')
        si = CALL(g, br, 'ShadowIntro', x + 300, y, 'then')
        R['rewired'] = True
        sp = src[0]; dp = exec_pin(sl)
        sp.break_single_pin_link(dp)
        link(sp, None, exec_pin(br), None)
        link(pin(br, 'else', True), None, dp, None)
        done.append('nextattack: %s.then -> Branch -> ShadowIntro / else %s' % (sp.get_owning_node().get_name(), sl.get_name()))
    # (3) LaserEnd: Delay -> Branch (ShadowOn) -> StartVentThrow / else StartBoxBurst
    le = find_event(g, 'LaserEnd'); order = chain(le)
    if any(is_call(n, 'startventthrow') for n in order):
        done.append('laserend: already')
    else:
        sb = first(order, 'startboxburst', cls=unreal.K2Node_CallFunction)
        src = exec_pin(sb).list_connected_pins()
        if len(src) != 1 or not title(src[0].get_owning_node()).startswith('delay'):
            raise RuntimeError('StartBoxBurst is not run by one Delay: %s' % [q.get_owning_node().get_name() for q in src])
        x, y = npos(sb); y += 500
        br = T(g, 'Branch', x, y); link(GV(g, 'ShadowOn', x - 250, y + 200), None, br, 'Condition')
        CALL(g, br, 'StartVentThrow', x + 300, y, 'then')
        R['rewired'] = True
        sp = src[0]; dp = exec_pin(sb)
        sp.break_single_pin_link(dp)
        link(sp, None, exec_pin(br), None)
        link(pin(br, 'else', True), None, dp, None)
        done.append('laserend: %s -> Branch -> StartVentThrow / else %s' % (sp.get_owning_node().get_name(), sb.get_name()))
    # (4) PartLanded: Snd_PartLand first
    pl = find_event(g, 'PartLanded'); order = chain(pl)
    if any(is_call(n, 'sndpartland') for n in order):
        done.append('partlanded: already')
    else:
        o = exec_pin(pl, True); nx = o.list_connected_pins()
        if len(nx) != 1:
            raise RuntimeError('PartLanded has %d next' % len(nx))
        x, y = npos(pl)
        c = node(g, 'CallFunction|SndPartLand', x + 120, y - 260)
        R['rewired'] = True
        insert_between(o, nx[0], c, c)
        done.append('partlanded: Snd_PartLand -> ' + nx[0].get_owning_node().get_name())
    # (5) StartPickup: no pick-up animation; the part flies to the right hand (PickupFlyTime), then the old Attach (snap to RightHand)
    sp_ = find_event(g, 'StartPickup'); order = chain(sp_)
    pas = [n for n in order if title(n).startswith('playanimation')]
    if not pas:
        done.append('pickup: already')
    else:
        pa = pas[0]
        si = first(order, 'setinputon')
        if next_of(si) is not pa:
            raise RuntimeError('StartPickup: after Set InputOn comes %s, not Play Animation' % next_of(si).get_name())
        spos = next_of(pa); srate = next_of(spos); dl = next_of(srate); att = next_of(dl)
        if not (title(spos).startswith('setposition') and title(srate).startswith('setplayrate') and title(dl).startswith('delay')
                and title(att).startswith('attachcomponenttocomponent')):
            raise RuntimeError('StartPickup order: %s' % [title(n) for n in (spos, srate, dl, att)])
        say_ = first(order, 'say', att); dl2 = next_of(say_)
        if not title(dl2).startswith('delay'):
            raise RuntimeError('after Say in StartPickup comes %s' % dl2.get_name())
        x, y = npos(pa)
        # new nodes first (old wires untouched until all are made)
        a0 = EXT(g, 'Attach', GV(g, 'PartMesh', x, y + 220), x + 200, y + 700)
        link(GV(g, 'DefaultSceneRoot', x, y + 340), None, a0, 'Parent')
        for r_ in ('LocationRule', 'RotationRule', 'ScaleRule'):
            setv(a0, r_, 'KeepWorld')
        bm = dpin(EXT(g, 'BMesh', GV(g, 'Bunny', x + 300, y + 1100), x + 500, y + 1100))
        sk = EXT(g, 'Sock', bm, x + 700, y + 1100); setv(sk, 'InSocketName', 'RightHand')
        inv = T(g, 'InvXfLoc', x + 950, y + 1000); link(dpin(T(g, 'AXf', x + 750, y + 950)), None, inv, 'T'); link(sk, 'ReturnValue', inv, 'Location')
        mv = T(g, 'MoveTo', x + 1200, y + 700); EX(a0, mv, None, 'Move')
        link(GV(g, 'PartMesh', x + 1000, y + 900), None, mv, 'Component')
        link(inv, 'ReturnValue', mv, 'TargetRelativeLocation')
        link(dpin(EXT(g, 'CRot', GV(g, 'PartMesh', x + 900, y + 1250), x + 1100, y + 1250)), None, mv, 'TargetRelativeRotation')
        setv(mv, 'bEaseOut', 'true'); setv(mv, 'bEaseIn', 'false'); setv(mv, 'bForceShortestRotationPath', 'true')
        link(GV(g, 'PickupFlyTime', x + 1000, y + 1350), None, mv, 'OverTime')
        R['rewired'] = True
        gone = delete_with_inputs([pa, spos, srate, dl])
        link(exec_pin(si, True), None, exec_pin(a0), None)
        cp = [p for p in exec_outs(mv) if str(p.get_pin_name()) in ('Completed', 'then')]
        link(cp[0] if cp else exec_outs(mv)[0], None, exec_pin(att), None)
        old_d = pv(dl2, 'Duration'); setv(dl2, 'Duration', '1.2')
        done.append('pickup: deleted %s, Set InputOn -> Attach(root) -> MoveComponentTo -> %s; delay after Say %s -> 1.2' % (gone, att.get_name(), old_d))
    # (6) PartHit: bunny line <- StunLines[RoundKind]
    ph = find_event(g, 'PartHit'); order = chain(ph)
    says = [n for n in order if title(n).startswith('say') and isinstance(n, unreal.K2Node_CallFunction)]
    if len(says) != 1:
        raise RuntimeError('PartHit has %d Say nodes' % len(says))
    if pin(says[0], 'Line').list_connected_pins():
        done.append('parthit: already')
    else:
        x, y = npos(says[0])
        old = pv(says[0], 'Line')
        link(AGET(g, 'StunLines', GV(g, 'RoundKind', x - 200, y + 450), x - 450, y + 300), None, says[0], 'Line')
        done.append('parthit: Line %s -> StunLines[RoundKind]' % old)
    # (7) StartAttackTurn: reminder after 2.2 s (the stun line is 2.2 s)
    sa = find_event(g, 'StartAttackTurn'); order = chain(sa)
    d1 = first(order, 'delay')
    old = pv(d1, 'Duration'); setv(d1, 'Duration', '2.2')
    done.append('attackturn: %s %s -> 2.2' % (d1.get_name(), old))
    # (8) DroneDefeated: X eyes close-up + vent farewell
    dd = find_event(g, 'DroneDefeated'); order = chain(dd)
    if any(is_call(n, 'xeyecut') for n in order):
        done.append('defeated: already')
    else:
        shakes = [n for n in order if title(n).startswith('playworldcamerashake')]
        sh2 = shakes[-1]
        d187 = next_of(sh2)
        pa2 = next_of(d187)
        if not (title(d187).startswith('delay') and title(pa2).startswith('playanimation')):
            raise RuntimeError('DroneDefeated: after the last shake %s / %s' % (d187.get_name(), pa2.get_name()))
        ex_ = [n for n in order if is_call(n, 'exitsequence')]
        if len(ex_) != 1:
            raise RuntimeError('DroneDefeated: ExitSequence calls %d' % len(ex_))
        ex_ = ex_[0]
        src = exec_pin(ex_).list_connected_pins()
        if len(src) != 1 or not title(src[0].get_owning_node()).startswith('delay'):
            raise RuntimeError('ExitSequence is not run by one Delay')
        x, y = npos(d187); y += 700
        b1 = T(g, 'Branch', x - 300, y); link(GV(g, 'XEyesOn', x - 550, y + 200), None, b1, 'Condition')
        xc = CALL(g, b1, 'XEyeCut', x, y, 'then')
        selp = SELF_(g, GV(g, 'XEyesTime', x - 300, y + 400), '1.4', GV(g, 'XEyesOn', x - 300, y + 520), x - 50, y + 420)
        b2 = T(g, 'Branch', x + 500, y + 300); link(GV(g, 'XEyesOn', x + 250, y + 500), None, b2, 'Condition')
        bc = CALL(g, b2, 'BossCamBack', x + 800, y + 300, 'then')
        x2, y2 = npos(ex_); y2 += 700
        b3 = T(g, 'Branch', x2 - 300, y2); link(GV(g, 'ShadowOn', x2 - 550, y2 + 200), None, b3, 'Condition')
        q = SV(g, b3, 'EyesTarget', '1.0', x2, y2, 'then')
        q = CALL(g, q, 'VentRattle', x2 + 300, y2)
        q = CALL(g, q, 'VentCamCut', x2 + 550, y2)
        q = delay(g, q, '0.7', x2 + 800, y2)
        q = shadow(g, q, '...불량품끼리는 도와야지. 다음에 또 보자.', '3.6', x2 + 1050, y2)
        q = delay(g, q, '3.8', x2 + 1400, y2)
        q = SV(g, q, 'EyesTarget', '0.0', x2 + 1650, y2)
        q = CALL(g, q, 'BossCamBack', x2 + 1950, y2)
        q = say(g, q, '고마워!', '1.3', x2 + 2200, y2)
        q = delay(g, q, '1.3', x2 + 2700, y2)
        R['rewired'] = True
        # shake -> Branch(XEyesOn) -> XEyeCut -> Delay ; else -> Delay. Delay time = XEyesOn ? XEyesTime : 1.4
        o = exec_pin(sh2, True); dp = exec_pin(d187)
        o.break_single_pin_link(dp)
        link(o, None, exec_pin(b1), None)
        link(exec_pin(xc, True), None, dp, None)
        link(pin(b1, 'else', True), None, dp, None)
        link(selp, None, d187, 'Duration')
        # Delay -> Branch(XEyesOn) -> BossCamBack -> Play Animation ; else -> Play Animation
        o = exec_pin(d187, True); dp = exec_pin(pa2)
        o.break_single_pin_link(dp)
        link(o, None, exec_pin(b2), None)
        link(exec_pin(bc, True), None, dp, None)
        link(pin(b2, 'else', True), None, dp, None)
        # Delay -> Branch(ShadowOn) -> vent farewell -> ExitSequence ; else -> ExitSequence
        sp = src[0]; dp = exec_pin(ex_)
        sp.break_single_pin_link(dp)
        link(sp, None, exec_pin(b3), None)
        link(exec_pin(q, True), None, dp, None)
        link(pin(b3, 'else', True), None, dp, None)
        done.append('defeated: %s -> XEyeCut -> %s(XEyesTime) -> BossCamBack -> %s ; %s -> vent farewell -> %s' %
                    (sh2.get_name(), d187.get_name(), pa2.get_name(), sp.get_owning_node().get_name(), ex_.get_name()))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    R['patch'] = done
    for d in done:
        L('patch', d)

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
    C = {nm: str(cdo.get_editor_property(nm)) for nm, _k, _v in VARS}
    bp = unreal.load_asset(ARENA)
    C['graphs'] = {nm: len(BT.find_nodes(BT.get_graph(bp, nm), '')) for nm in ['EventGraph'] + FUNCS}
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
    bp_steps = [s for s in STEPS if s in ('comps', 'vars', 'funcs', 'events', 'patch', 'save')]
    if bp_steps and unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, ACLS)):
        raise RuntimeError('the open map %s has a BP_BossArena - open L_JellyRoom first' % W.get_name())
    L('steps', STEPS, 'world', W.get_name())
    for s, fn in [('tex', step_tex), ('mesh', step_mesh), ('comps', step_comps), ('vars', step_vars), ('funcs', step_funcs),
                  ('events', step_events), ('patch', step_patch), ('save', step_save), ('check', step_check)]:
        if s in STEPS:
            fn()
    L('DONE errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
    if R.get('rewired'):
        L('failed while rewiring - BP_BossArena NOT saved; do not save it (close the editor without saving it, or run the steps again after a restart)')
    elif MADE and any(s in STEPS for s in ('funcs', 'events', 'patch')):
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
