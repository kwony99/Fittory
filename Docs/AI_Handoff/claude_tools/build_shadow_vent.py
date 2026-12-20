# build_shadow_vent.py - the Shadow faintly inside the boss vent while its eyes are on (12/09, HANDOFF 46). Editor, NOT in Play.
#   L_MainStage may be open (it is never saved; its arena gets the new component when the BP compiles). Uses bp_build_helpers.py.
#  Why: the louver's slats rise 45 deg into the wall and overlap, so nothing behind the closed louver can be seen from the boss
#  camera or the vent cut (HANDOFF 32-6: the eyes had to sit in one slat channel). So while the eyes are on, the louver lifts a
#  little (PeekOpen x GrillOpenAngle, the slats tilt toward level and the channels open) and the Shadow model stands behind it:
#  a near-black body with a faint cool rim light, fading in and out with the eyes (EyesNow). The eyes move onto its face.
#  steps (P['steps'], default ['mat', 'comps', 'vars', 'graph', 'save', 'sync', 'check']):
#   'mat'   /Game/_Jelly/FX/M_FX_ShadowLurk (Unlit, Masked, skeletal): Emissive = (Fresnel^RimPower x RimColor x RimStrength
#           + BodyColor) x Fade, Opacity Mask = DitherTemporalAA(Fade); Fade = custom primitive data 0 (set by VentUpdate)
#   'comps' BP_BossArena ShadowBody (SkeletalMesh SK_Shadow, Idle_Shadow looping at IdleRate, all slots M_FX_ShadowLurk, hidden,
#           no shadow / collision) under VentRoot at BODY_REL x BODY_SCALE (facing the room), ShadowEyeL / R onto its face (EYE_REL)
#   'vars'  PeekOpen (0.4 = louver lifted 30 deg while the eyes are on), ShadowBodyMax (1 = body on, 0 = eyes only), both
#           instance editable; EyeSize 0.34 -> 0.22 (glow a bit bigger than the face's eyes); VentCamLoc Z 900 -> 830
#   'graph' VentUpdate: louver Pitch uses Max(GrillOpen, EyesNow x PeekOpen) instead of GrillOpen; at the end
#           Set Custom Primitive Data Float (ShadowBody, 0, EyesNow x ShadowBodyMax) -> Set Visibility (ShadowBody, EyesNow > 0.02)
#   (12/09 2nd: backlit silhouette, HANDOFF 47 - the boss room's exposure is high, so 'near black' 0.006 read as a lavender card)
#   'glowmat'  /Game/_Jelly/FX/M_FX_VentBackGlow (Unlit, Opaque, two-sided): Emissive = GlowColor x (saturate(1 - 2 x dist(uv,
#              centre))^2 x GlowStrength + GlowFloor) x Fade; Fade = custom primitive data 0
#   'glowcomp' BP_BossArena ShadowBackGlow (Plane, M_FX_VentBackGlow, hidden, no shadow / collision) under VentRoot at GLOW_REL
#              (behind the Shadow, in the wall's hole) x GLOW_SCALE; VentLight intensity -> VENT_LIGHT cd (was 4: the lifted
#              slats' undersides glared white)
#   'glowgraph' VentUpdate: after Set Visibility (ShadowBody): Set Custom Primitive Data Float (ShadowBackGlow, 0, the body's
#              value) -> Set Visibility (ShadowBackGlow, the body's condition) = the glow fades in and out with the eyes
#   'save'  compile (0 errors) + save BP_BossArena (+ the material)
#   'sync'  the open level's arena: EyeSize / PeekOpen / ShadowBodyMax = class defaults
#   'check' read only
#  py P={'steps':['check']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_shadow_vent.py',encoding='utf-8').read())
#  Log 'CLAUDE| SHV'
import unreal, traceback, json
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
from editor_toolset.toolsets.blueprint import _BlueprintCache
def L(*a):
    unreal.log('CLAUDE| SHV ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['mat', 'comps', 'vars', 'graph', 'save', 'sync', 'check'])
ARENA = '/Game/_Jelly/Blueprints/BP_BossArena'
ARENA_CLS = ARENA + '.BP_BossArena_C'
MAT = '/Game/_Jelly/FX/M_FX_ShadowLurk'
SK = '/Game/_Jelly/Characters/Shadow/SK_Shadow'
IDLE = '/Game/_Jelly/Characters/Shadow/Anims/Idle_Shadow'
V = lambda x, y, z: unreal.Vector(float(x), float(y), float(z))
# ---- numbers (VentRoot units: VentRoot = (52789.3, 841.8, 867.7) world, scale 1.3; HANDOFF 46) ----
# Shadow face measured in Play (pie_shadow_vent_shots.py SVS_MEASURE, Idle_Shadow frame 0, mesh cm): eyes at mesh Z 83, 21 in front of
# the origin, X -16.3 (amber) / +13.0 (black). Body yawed 90 (mesh forward +Y -> world -X = the room), origin world X 52892 (face
# front just behind the closed louver's back 52863; the tail goes into the wall).
# Size (Play pictures v5, 12/09): scale 1.15 with the feet on the vent bottom (world Z 723.4 = VentRoot Z -111.0). At scale 1 the
# feet floated 20 cm above the bottom (seen at the throw), and lowering it 20 cm hid the eyes behind a slat from the vent cut.
# 12/09 2nd (HANDOFF 47): the wall's hole has a black back face at world X ~52884 (render test: a plate at 52883 shows, at 52885 not).
# The glow plate sits just in front of it (GLOW_REL x 71 = 52881.6), so the body is flattened front-to-back (BODY_DEPTH x the mesh's
# forward axis = world X; from the camera the outline is the same) and moved forward: face front ~52853, back ~52881.
BODY_SCALE = P.get('body_scale', 1.15)
BODY_DEPTH = P.get('body_depth', 0.45)
BODY_REL = (P.get('body', (63.2, 1.6, -111.0)))
EYE_REL = P.get('eyes', tuple((BODY_REL[0] - 22.7 * BODY_SCALE * BODY_DEPTH, BODY_REL[1] + lat * BODY_SCALE, BODY_REL[2] + 83.0 * BODY_SCALE)
                              for lat in (-16.3, 13.0)))   # face eyes x scale (VentRoot units; = (56.3, -14.7 / 14.6, -12.9) at scale 1, depth 1)
EYE_SIZE = P.get('eye_size', 0.22)
PEEK = P.get('peek', 0.4)
VENT_CAM_Z = P.get('vent_cam_z', 830.0)            # was 900: a little below the eyes, so the lifted slats show them (Play pictures 12/09)
IDLE_RATE = P.get('idle_rate', 0.7)
# 12/09 2nd: the boss room's exposure lifts 0.006 to a lavender grey (real game pictures, HighResShot) -> body pure black, rim tiny
MAT_VALS = P.get('mat', {'RimStrength': 0.01, 'RimPower': 5.0, 'RimColor': (0.32, 0.42, 0.75), 'BodyColor': (0.0, 0.0, 0.0)})
GLOW_MAT = '/Game/_Jelly/FX/M_FX_VentBackGlow'
GLOW_REL = P.get('glow', (71.0, 0.0, 0.0))         # world X 52881.6, just in front of the hole's black back face (~52884)
GLOW_SCALE = P.get('glow_scale', (2.0, 3.2, 1.0))  # Plane 100 x 100, pitch 90: X -> height 196, Y -> width 312 (= louver 263 x 432 world / 1.3)
GLOW_VALS = P.get('glow_mat', {'GlowColor': (0.25, 0.4, 1.0), 'GlowStrength': 0.025, 'GlowFloor': 0.0})   # real game pictures: .015 faint, .05 clear
VENT_LIGHT = P.get('vent_light', 0.5)                 # real game pictures: 1.5 still glares on the middle slats, 0 hides the grille before the eyes
RES = {}

# ---------------- mat ----------------
def step_mat():
    MEL = unreal.MaterialEditingLibrary
    if EAL.does_asset_exist(MAT):
        m = unreal.load_asset(MAT)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_FX_ShadowLurk', '/Game/_Jelly/FX', unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property('used_with_skeletal_mesh', True)
    m.set_editor_property('two_sided', False)
    def ex(cls, x, y):
        return MEL.create_material_expression(m, cls, x, y)
    def sp(name, val, x, y, cpd=False):
        e = ex(unreal.MaterialExpressionScalarParameter, x, y)
        e.set_editor_property('parameter_name', name); e.set_editor_property('default_value', float(val))
        if cpd:
            e.set_editor_property('use_custom_primitive_data', True); e.set_editor_property('primitive_data_index', 0)
        return e
    def vp(name, c, x, y):
        e = ex(unreal.MaterialExpressionVectorParameter, x, y)
        e.set_editor_property('parameter_name', name); e.set_editor_property('default_value', unreal.LinearColor(c[0], c[1], c[2], 1.0))
        return e
    def con(a, b, bin_, aout=''):
        if not MEL.connect_material_expressions(a, aout, b, bin_):
            raise RuntimeError('material link %s -> %s.%s' % (a.get_name(), b.get_name(), bin_))
    fade = sp('Fade', 1.0, -900, 300, cpd=True)
    fr = ex(unreal.MaterialExpressionFresnel, -900, -200)
    pw = sp('RimPower', MAT_VALS['RimPower'], -1150, -150); con(pw, fr, 'ExponentIn')
    rc = vp('RimColor', MAT_VALS['RimColor'], -900, -40)
    rs = sp('RimStrength', MAT_VALS['RimStrength'], -900, 120)
    m1 = ex(unreal.MaterialExpressionMultiply, -650, -150); con(fr, m1, 'A'); con(rc, m1, 'B')
    m2 = ex(unreal.MaterialExpressionMultiply, -450, -100); con(m1, m2, 'A'); con(rs, m2, 'B')
    bc = vp('BodyColor', MAT_VALS['BodyColor'], -650, 80)
    ad = ex(unreal.MaterialExpressionAdd, -250, -50); con(m2, ad, 'A'); con(bc, ad, 'B')
    m3 = ex(unreal.MaterialExpressionMultiply, -80, 0); con(ad, m3, 'A'); con(fade, m3, 'B')
    MEL.connect_material_property(m3, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    dith = unreal.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/DitherTemporalAA')
    if dith is not None:
        fc = ex(unreal.MaterialExpressionMaterialFunctionCall, -400, 300)
        fc.set_editor_property('material_function', dith)
        ok = MEL.connect_material_expressions(fade, '', fc, 'Alpha Threshold')
        if not ok:
            raise RuntimeError('DitherTemporalAA input not linked')
        MEL.connect_material_property(fc, '', unreal.MaterialProperty.MP_OPACITY_MASK)
        RES['mask'] = 'DitherTemporalAA(Fade)'
    else:
        MEL.connect_material_property(fade, '', unreal.MaterialProperty.MP_OPACITY_MASK)
        RES['mask'] = 'Fade'
    MEL.recompile_material(m)
    EAL.save_asset(MAT, only_if_is_dirty=False)
    L('mat', MAT, RES['mask'], 'scalars', [str(x) for x in MEL.get_scalar_parameter_names(m)], 'vectors', [str(x) for x in MEL.get_vector_parameter_names(m)])

# ---------------- comps ----------------
def step_comps():
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    bp = unreal.load_asset(ARENA)
    have = {}
    for hh in sds.k2_gather_subobject_data_for_blueprint(bp):
        have[str(lib.get_variable_name(lib.get_data(hh)))] = hh
    if 'ShadowBody' not in have:
        hh, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=have['VentRoot'], new_class=unreal.SkeletalMeshComponent, blueprint_context=bp))
        sds.rename_subobject(hh, unreal.Text('ShadowBody'))
        have['ShadowBody'] = hh
        L('comp added ShadowBody fail:', fail)
    c = lib.get_object(lib.get_data(have['ShadowBody']))
    c.set_editor_property('skeletal_mesh_asset', unreal.load_asset(SK))
    mat = unreal.load_asset(MAT)
    c.set_editor_property('override_materials', [mat] * len(unreal.load_asset(SK).get_editor_property('materials')))
    c.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    ad = unreal.SingleAnimationPlayData()
    ad.set_editor_property('anim_to_play', unreal.load_asset(IDLE))
    ad.set_editor_property('saved_looping', True); ad.set_editor_property('saved_playing', True)
    ad.set_editor_property('saved_play_rate', float(IDLE_RATE))
    c.set_editor_property('animation_data', ad)
    c.set_editor_property('visible', False)
    c.set_editor_property('cast_shadow', False)
    c.set_collision_profile_name('NoCollision')
    c.set_editor_property('generate_overlap_events', False)
    c.set_editor_property('visibility_based_anim_tick_option', unreal.VisibilityBasedAnimTickOption.ONLY_TICK_POSE_WHEN_RENDERED)
    c.set_editor_property('relative_location', V(*BODY_REL))
    c.set_editor_property('relative_rotation', unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0))
    c.set_editor_property('relative_scale3d', V(BODY_SCALE, BODY_SCALE * BODY_DEPTH, BODY_SCALE))   # mesh Y = forward = world depth
    for nm, loc in (('ShadowEyeL', EYE_REL[0]), ('ShadowEyeR', EYE_REL[1])):
        e = lib.get_object(lib.get_data(have[nm]))
        RES.setdefault('eyes_before', {})[nm] = [round(x, 1) for x in (e.get_editor_property('relative_location').x, e.get_editor_property('relative_location').y, e.get_editor_property('relative_location').z)]
        e.set_editor_property('relative_location', V(*loc))
    L('comps ShadowBody', BODY_REL, 'scale', BODY_SCALE, 'depth', BODY_DEPTH, 'eyes', EYE_REL, 'eyes before', RES['eyes_before'])

# ---------------- glow (12/09 2nd) ----------------
def step_glowmat():
    MEL = unreal.MaterialEditingLibrary
    if EAL.does_asset_exist(GLOW_MAT):
        m = unreal.load_asset(GLOW_MAT)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_FX_VentBackGlow', '/Game/_Jelly/FX', unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property('two_sided', True)
    def ex(cls, x, y):
        return MEL.create_material_expression(m, cls, x, y)
    def con(a, b, bin_, aout=''):
        if not MEL.connect_material_expressions(a, aout, b, bin_):
            raise RuntimeError('material link %s -> %s.%s' % (a.get_name(), b.get_name(), bin_))
    def sp(name, val, x, y, cpd=False):
        e = ex(unreal.MaterialExpressionScalarParameter, x, y)
        e.set_editor_property('parameter_name', name); e.set_editor_property('default_value', float(val))
        if cpd:
            e.set_editor_property('use_custom_primitive_data', True); e.set_editor_property('primitive_data_index', 0)
        return e
    uv = ex(unreal.MaterialExpressionTextureCoordinate, -1300, 0)
    cen = ex(unreal.MaterialExpressionConstant2Vector, -1300, 120)
    cen.set_editor_property('r', 0.5); cen.set_editor_property('g', 0.5)
    di = ex(unreal.MaterialExpressionDistance, -1100, 40); con(uv, di, 'A'); con(cen, di, 'B')
    m2 = ex(unreal.MaterialExpressionMultiply, -950, 40); con(di, m2, 'A'); m2.set_editor_property('const_b', 2.0)
    om = ex(unreal.MaterialExpressionOneMinus, -800, 40); con(m2, om, '')
    sa = ex(unreal.MaterialExpressionSaturate, -650, 40); con(om, sa, '')
    sq = ex(unreal.MaterialExpressionMultiply, -500, 40); con(sa, sq, 'A'); con(sa, sq, 'B')
    gs = sp('GlowStrength', GLOW_VALS['GlowStrength'], -500, 180)
    ms = ex(unreal.MaterialExpressionMultiply, -350, 60); con(sq, ms, 'A'); con(gs, ms, 'B')
    gf = sp('GlowFloor', GLOW_VALS['GlowFloor'], -350, 200)
    ad = ex(unreal.MaterialExpressionAdd, -200, 80); con(ms, ad, 'A'); con(gf, ad, 'B')
    gc = ex(unreal.MaterialExpressionVectorParameter, -200, 220)
    gc.set_editor_property('parameter_name', 'GlowColor')
    c3 = GLOW_VALS['GlowColor']; gc.set_editor_property('default_value', unreal.LinearColor(c3[0], c3[1], c3[2], 1.0))
    mc = ex(unreal.MaterialExpressionMultiply, -50, 100); con(ad, mc, 'A'); con(gc, mc, 'B')
    fade = sp('Fade', 1.0, -50, 260, cpd=True)
    mf = ex(unreal.MaterialExpressionMultiply, 100, 120); con(mc, mf, 'A'); con(fade, mf, 'B')
    MEL.connect_material_property(mf, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_asset(GLOW_MAT, only_if_is_dirty=False)
    L('glowmat', GLOW_MAT, 'scalars', [str(x) for x in MEL.get_scalar_parameter_names(m)], 'vectors', [str(x) for x in MEL.get_vector_parameter_names(m)])

def step_glowcomp():
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    bp = unreal.load_asset(ARENA)
    have = {}
    for hh in sds.k2_gather_subobject_data_for_blueprint(bp):
        have[str(lib.get_variable_name(lib.get_data(hh)))] = hh
    if 'ShadowBackGlow' not in have:
        hh, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=have['VentRoot'], new_class=unreal.StaticMeshComponent, blueprint_context=bp))
        sds.rename_subobject(hh, unreal.Text('ShadowBackGlow'))
        have['ShadowBackGlow'] = hh
        L('comp added ShadowBackGlow fail:', fail)
    c = lib.get_object(lib.get_data(have['ShadowBackGlow']))
    c.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Plane'))
    c.set_editor_property('override_materials', [unreal.load_asset(GLOW_MAT)])
    c.set_editor_property('visible', False)
    c.set_editor_property('cast_shadow', False)
    c.set_collision_profile_name('NoCollision')
    c.set_editor_property('generate_overlap_events', False)
    c.set_editor_property('relative_location', V(*GLOW_REL))
    c.set_editor_property('relative_rotation', unreal.Rotator(roll=0.0, pitch=90.0, yaw=0.0))
    c.set_editor_property('relative_scale3d', V(*GLOW_SCALE))
    vl = lib.get_object(lib.get_data(have['VentLight']))
    RES['vent_light_before'] = vl.get_editor_property('intensity')
    vl.set_editor_property('intensity', float(VENT_LIGHT))
    BT.compile_blueprint(bp); _BlueprintCache.invalidate(bp)
    L('glowcomp ShadowBackGlow', GLOW_REL, 'scale', GLOW_SCALE, 'VentLight', RES['vent_light_before'], '->', VENT_LIGHT)

def step_glowgraph():
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'VentUpdate')
    nodes = list(BT.find_nodes(g, ''))
    def self_is(n, nm):
        try:
            s_ = src(pin(n, 'self'))
        except RuntimeError:
            return False
        return s_ is not None and vtitle(s_.get_owning_node()) == nm
    if [n for n in nodes if title(n).startswith('SetCustomPrimitiveDataFloat') and self_is(n, 'ShadowBackGlow')]:
        L('glow fade already in - skipped'); RES['nodes'] = len(nodes); return
    bcp = [n for n in nodes if title(n).startswith('SetCustomPrimitiveDataFloat') and self_is(n, 'ShadowBody')]
    bsv = [n for n in nodes if title(n).startswith('SetVisibility') and self_is(n, 'ShadowBody')]
    if not bcp or not bsv:
        raise RuntimeError('VentUpdate: body fade / visibility not found (run graph first)')
    bcp, bsv = bcp[0], bsv[0]
    val = src(pin(bcp, 'Value')); vis = src(pin(bsv, 'bNewVisibility'))
    if val is None or vis is None:
        raise RuntimeError('VentUpdate: body value / condition not linked')
    x0, y0 = node_xy(bsv); x = x0 + 450
    gl = G(g, 'ShadowBackGlow', x, y0 + 220)
    cp = node(g, find_any(g, [('SetCustomPrimitiveDataFloat', 'SetCustomPrimitiveDataFloat')], ctx=gl), x + 220, y0)
    link(bsv, 'then', cp, 'execute'); link(gl, None, cp, 'self'); setv(cp, 'DataIndex', '0')
    link(val, None, cp, 'Value')
    x += 520
    sv_ = node(g, find_any(g, [('SetVisibility', 'Rendering|SetVisibility')], ctx=G(g, 'ShadowBackGlow', x, y0 + 220)), x + 220, y0)
    link(cp, 'then', sv_, 'execute'); link(G(g, 'ShadowBackGlow', x, y0 + 300), None, sv_, 'self')
    link(vis, None, sv_, 'bNewVisibility')
    RES['nodes'] = len(list(BT.find_nodes(g, '')))
    L('glow fade + visibility after', bsv.get_name(), 'VentUpdate nodes', RES['nodes'])

# ---------------- vars ----------------
def step_vars():
    bp = unreal.load_asset(ARENA)
    ensure_var(bp, 'PeekOpen', 'float', editable=True)          # instance editable = try other values in Play / Details
    ensure_var(bp, 'ShadowBodyMax', 'float', editable=True)
    BT.compile_blueprint(bp); _BlueprintCache.invalidate(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA_CLS))
    RES['eye_size_before'] = cdo.get_editor_property('EyeSize')
    cdo.set_editor_property('PeekOpen', float(PEEK))
    cdo.set_editor_property('ShadowBodyMax', 1.0)
    cdo.set_editor_property('EyeSize', float(EYE_SIZE))
    vc = cdo.get_editor_property('VentCamLoc'); RES['vent_cam_before'] = [vc.x, vc.y, vc.z]
    cdo.set_editor_property('VentCamLoc', V(vc.x, vc.y, VENT_CAM_Z))
    L('vars PeekOpen', PEEK, 'ShadowBodyMax 1.0', 'EyeSize', RES['eye_size_before'], '->', EYE_SIZE)

# ---------------- graph ----------------
def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '')
def vtitle(n):
    t = title(n) if n is not None else ''
    return t[3:] if t.startswith('Get') and len(t) > 3 and t[3].isupper() else t
def src(p):
    ps = list(p.list_connected_pins())
    return ps[0] if ps else None
def step_graph():
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'VentUpdate')
    nodes = list(BT.find_nodes(g, ''))
    # (1) louver pitch: Multiply (A <- Set GrillOpen, B <- GrillOpenAngle) -> A <- Max (Float) (GrillOpen, EyesNow x PeekOpen)
    mul = None
    for n in nodes:
        try:
            a, b = pin(n, 'A'), pin(n, 'B')
        except RuntimeError:
            continue
        sa, sb = src(a), src(b)
        if sb is not None and vtitle(sb.get_owning_node()) == 'GrillOpenAngle':
            mul = n; break
    if mul is None:
        raise RuntimeError('VentUpdate: GrillOpen x GrillOpenAngle not found')
    sa = src(pin(mul, 'A'))
    if sa is not None and title(sa.get_owning_node()).startswith('Max'):
        L('louver peek already in - skipped')
    else:
        x0, y0 = node_xy(mul)
        mx = node(g, 'Math|Float|Max(Float)', x0 - 60, y0 + 260)
        link(sa, None, mx, 'A')
        pk = op(g, 'Multiply', G(g, 'EyesNow', x0 - 420, y0 + 380), G(g, 'PeekOpen', x0 - 420, y0 + 480), x0 - 220, y0 + 420)
        link(pk, None, mx, 'B')
        pin(mul, 'A').break_single_pin_link(sa)
        link(opin(mx, 'ReturnValue'), None, mul, 'A')
        L('louver pitch: Max(GrillOpen, EyesNow x PeekOpen)')
    # (2) the end of the chain: the last Set Visibility (ShadowEyeR) -> body fade -> body visibility
    last = None
    for n in nodes:
        if title(n).startswith('SetVisibility') and not list(pin(n, 'then', True).list_connected_pins()):
            s = src(pin(n, 'self'))
            if s is not None and vtitle(s.get_owning_node()) == 'ShadowEyeR':
                last = n
    done = [n for n in nodes if title(n).startswith('SetCustomPrimitiveDataFloat')]
    if done:
        L('body fade already in - skipped')
    else:
        if last is None:
            raise RuntimeError('VentUpdate: last Set Visibility (ShadowEyeR) not found')
        x0, y0 = node_xy(last); x = x0 + 450
        body = G(g, 'ShadowBody', x, y0 + 220)
        cp = node(g, find_any(g, [('SetCustomPrimitiveDataFloat', 'SetCustomPrimitiveDataFloat')], ctx=body), x + 220, y0)
        link(last, 'then', cp, 'execute'); link(body, None, cp, 'self'); setv(cp, 'DataIndex', '0')
        link(op(g, 'Multiply', G(g, 'EyesNow', x, y0 + 360), G(g, 'ShadowBodyMax', x, y0 + 460), x + 200, y0 + 400), None, cp, 'Value')
        x += 520
        sv_ = node(g, find_any(g, [('SetVisibility', 'Rendering|SetVisibility')], ctx=G(g, 'ShadowBody', x, y0 + 220)), x + 220, y0)
        link(cp, 'then', sv_, 'execute'); link(G(g, 'ShadowBody', x, y0 + 300), None, sv_, 'self')
        on = bool_and(g, op(g, 'Greater(>)', G(g, 'EyesNow', x, y0 + 420), None, x + 160, y0 + 420, '0.02'),
                      op(g, 'Greater(>)', G(g, 'ShadowBodyMax', x, y0 + 540), None, x + 160, y0 + 540, '0.0'), x + 320, y0 + 480)
        link(on, None, sv_, 'bNewVisibility')
        L('body fade + visibility after', last.get_name())
    RES['nodes'] = len(list(BT.find_nodes(g, '')))
    L('VentUpdate nodes', RES['nodes'])

def step_save():
    bp = unreal.load_asset(ARENA)
    BT.compile_blueprint(bp)
    st = str(bp.get_editor_property('status')).split('.')[-1].split(':')[0]
    if st != 'BS_UP_TO_DATE':
        raise RuntimeError('BP_BossArena status ' + st + ' - not saved')
    EAL.save_asset(ARENA, only_if_is_dirty=False)
    L('saved BP_BossArena', st)

def step_sync():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA_CLS))
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, ARENA_CLS)):
        for nm in ('EyeSize', 'PeekOpen', 'ShadowBodyMax', 'VentCamLoc'):
            old = a.get_editor_property(nm)
            v = cdo.get_editor_property(nm)
            try:
                a.set_editor_property(nm, v)
            except Exception:
                jv = {'X': v.x, 'Y': v.y, 'Z': v.z} if isinstance(v, unreal.Vector) else v
                try:
                    unreal.ToolsetLibrary.set_object_properties(a, json.dumps({nm: jv}))
                except Exception as ex:
                    L('sync', nm, 'not set', str(ex)[:80])
            L('sync', a.get_actor_label(), nm, old, '->', a.get_editor_property(nm))
    L('sync world', w.get_name())

def step_check():
    bp = unreal.load_asset(ARENA)
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA_CLS))
    L('check vars', {k: str(cdo.get_editor_property(k)) for k in ('EyeSize', 'PeekOpen', 'ShadowBodyMax', 'GrillOpenAngle', 'VentCamLoc')})
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, ARENA_CLS)):
        for c in a.get_components_by_class(unreal.SceneComponent):
            if c.get_name() in ('ShadowBody', 'ShadowEyeL', 'ShadowEyeR', 'ShadowBackGlow', 'VentLight'):
                l = c.get_world_location()
                L('check', c.get_name(), [round(l.x, 1), round(l.y, 1), round(l.z, 1)], 'visible', c.is_visible())
    L('check status', str(bp.get_editor_property('status')))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    L('steps', P['steps'])
    for s in P['steps']:
        globals()['step_' + s]()
    L('DONE', json.dumps(RES, default=str)[:400])
except Exception:
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
