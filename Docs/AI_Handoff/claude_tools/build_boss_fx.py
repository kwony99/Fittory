# build_boss_fx.py - laser hit on the floor, X eyes on the drone's lenses, vent the player can see + a natural throw
# (12/04 night, HANDOFF.md 30). Editor Python, not during Play.
# Steps (P['steps']; each re-runnable):
#   'tex'   Docs/UI_Source/Boss/textures/T_FX_SmokePuff.png, T_FX_Scorch.png (tools/make_impact_tex.py) -> /Game/_Jelly/FX
#   'mats'  sprite materials for NS_LaserImpact (all Unlit, two sided, Used with Niagara Sprites):
#           M_FX_SparkAdd (Additive, round dot, falloff 1.6) / M_FX_GlowAdd (Additive, soft glow, falloff 2.6) /
#           M_FX_RingAdd (Additive, thin ring) / M_FX_ImpactHot (Additive, molten spot = soft disc x engine noise) /
#           M_FX_ImpactSmoke (Translucent, T_FX_SmokePuff, Depth Fade 60) / M_FX_ImpactScorch (Translucent, T_FX_Scorch)
#           every one: colour and strength come from Particle Color (rgb x alpha), so the Niagara system decides the look
#   'eyes'  M_Drone_EyeGlow (the drone body material, BP_Drone's EyeMID): adds the X eyes ON the round lens surface.
#           One Custom node (DroneXEye, code XCODE below) + 13 parameters (group XEyes). With XEyes = 0 the material is exactly
#           what it was. With XEyes = 1 (BP_BossArena XEyeCut sets XStart = game time, then XEyes = 1 on the drone Body):
#           0 - 0.35 s the red eye light dies with a stutter, 0.25 - 0.9 s an X stutters on, then it stays (slow, faint breathing).
#           The X is drawn in mesh space on the lens face only (XYMin < y < XYMax, the brow plates in front of it hide it
#           naturally) and the lens base colour goes dark (XLensDark). XDebug = 1 shows the lens (green), 5-unit rings (red)
#           and the eye axes (blue) - for measuring. Every node the step adds has Desc 'XEYE' and is removed again on a re-run.
# Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_boss_fx.py',encoding='utf-8').read(), {'P': {'steps': ['tex', 'mats']}})
#      (X eyes: {'P': {'steps': ['eyes']}})
# Log 'CLAUDE| BFX', Saved/ClaudeSurvey/bossfx/build_boss_fx.json
import unreal, json, os, math, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BFX ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', [])
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
FX = '/Game/_Jelly/FX'
SRC_TEX = ROOT + 'Docs/UI_Source/Boss/textures/'
OUTJ = ROOT + 'Saved/ClaudeSurvey/bossfx/build_boss_fx.json'
NOISE = '/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq'

def material(path, blend):
    pkg, name = path.rsplit('/', 1)
    mat = unreal.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(name, pkg, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('material not made ' + path)
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('blend_mode', blend)
    mat.set_editor_property('two_sided', True)
    mat.set_editor_property('used_with_niagara_sprites', True)
    return mat
def mexp(mat, cls, x, y, **props):
    e = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e
def bin_(mat, cls, a, apin, b, bpin, x, y):
    m = MEL.create_material_expression(mat, cls, x, y)
    MEL.connect_material_expressions(a, apin, m, 'A'); MEL.connect_material_expressions(b, bpin, m, 'B')
    return m
def mul(mat, a, apin, b, bpin, x, y):
    return bin_(mat, unreal.MaterialExpressionMultiply, a, apin, b, bpin, x, y)
def const(mat, v, x, y):
    return mexp(mat, unreal.MaterialExpressionConstant, x, y, r=float(v))
def one_in(mat, cls, a, apin, x, y, inp=''):          # single-input nodes: input name '' (= the first input)
    m = MEL.create_material_expression(mat, cls, x, y)
    MEL.connect_material_expressions(a, apin, m, inp)
    return m
def finish_mat(mat, path):
    MEL.recompile_material(mat)
    L('material', path, EAL.save_asset(path, only_if_is_dirty=False), 'errors', compile_errors(mat))
def particle_rgb_a(mat, x, y):
    pc = mexp(mat, unreal.MaterialExpressionParticleColor, x, y)
    rgb = mexp(mat, unreal.MaterialExpressionComponentMask, x + 220, y, r=True, g=True, b=True, a=False)
    MEL.connect_material_expressions(pc, '', rgb, '')
    return pc, rgb
def radial(mat, x, y):
    """r2 = distance(uv, 0.5) x 2 (0 in the middle, 1 at the edge of the sprite)"""
    tc = mexp(mat, unreal.MaterialExpressionTextureCoordinate, x, y)
    c2 = mexp(mat, unreal.MaterialExpressionConstant2Vector, x, y + 120, r=0.5, g=0.5)
    d = bin_(mat, unreal.MaterialExpressionDistance, tc, '', c2, '', x + 220, y)
    return mul(mat, d, '', const(mat, 2.0, x + 220, y + 120), '', x + 420, y)
def soft_disc(mat, r2, falloff, x, y):
    om = one_in(mat, unreal.MaterialExpressionOneMinus, r2, '', x, y)
    sat = one_in(mat, unreal.MaterialExpressionSaturate, om, '', x + 180, y)
    pw = MEL.create_material_expression(mat, unreal.MaterialExpressionPower, x + 360, y)
    MEL.connect_material_expressions(sat, '', pw, 'Base')
    MEL.connect_material_expressions(const(mat, falloff, x + 180, y + 120), '', pw, 'Exponent')
    return pw

def sampler_for(tex):
    cs = tex.get_editor_property('compression_settings'); srgb = tex.get_editor_property('srgb')
    TC = unreal.TextureCompressionSettings; ST = unreal.MaterialSamplerType
    if cs == TC.TC_GRAYSCALE:
        return ST.SAMPLERTYPE_GRAYSCALE if srgb else ST.SAMPLERTYPE_LINEAR_GRAYSCALE
    if cs == TC.TC_ALPHA:
        return ST.SAMPLERTYPE_ALPHA
    if cs == TC.TC_MASKS:
        return ST.SAMPLERTYPE_MASKS
    if cs == TC.TC_NORMALMAP:
        return ST.SAMPLERTYPE_NORMAL
    return ST.SAMPLERTYPE_COLOR if srgb else ST.SAMPLERTYPE_LINEAR_COLOR
def tex_sample(mat, path, x, y):
    t = unreal.load_asset(path)
    e = mexp(mat, unreal.MaterialExpressionTextureSample, x, y, texture=t)
    e.set_editor_property('sampler_type', sampler_for(t))
    L('  sampler', path.split('/')[-1], str(t.get_editor_property('compression_settings')), t.get_editor_property('srgb'), str(sampler_for(t)))
    return e
def compile_errors(mat):
    try:
        return [str(x) for x in MEL.get_material_compile_errors(mat)] if hasattr(MEL, 'get_material_compile_errors') else 'n/a'
    except Exception as ex:
        return 'err ' + str(ex)[:80]

def step_tex():
    for name in ('T_FX_SmokePuff', 'T_FX_Scorch'):
        if not os.path.exists(SRC_TEX + name + '.png'):
            raise RuntimeError('missing ' + SRC_TEX + name + '.png (run Docs/UI_Source/Boss/tools/make_impact_tex.py)')
        t = unreal.AssetImportTask()
        t.filename = SRC_TEX + name + '.png'; t.destination_path = FX; t.destination_name = name
        t.automated = True; t.save = False; t.replace_existing = True
        AT.import_asset_tasks([t])
        tex = unreal.load_asset(FX + '/' + name)
        if tex is None:
            raise RuntimeError('import failed ' + name)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)   # keep the alpha (never Grayscale)
        tex.set_editor_property('srgb', True)
        L('tex', name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), str(tex.get_editor_property('compression_settings')),
          EAL.save_asset(FX + '/' + name, only_if_is_dirty=False))

def additive_disc(path, falloff):
    mat = material(path, unreal.BlendMode.BLEND_ADDITIVE)
    pc, rgb = particle_rgb_a(mat, -1400, 0)
    disc = soft_disc(mat, radial(mat, -1400, 300), falloff, -760, 300)
    m1 = mul(mat, rgb, '', pc, 'A', -900, 0)
    m2 = mul(mat, m1, '', disc, '', -300, 80)
    MEL.connect_material_property(m2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish_mat(mat, path)

def step_mats():
    additive_disc(FX + '/M_FX_SparkAdd', 1.6)
    additive_disc(FX + '/M_FX_GlowAdd', 2.6)
    # thin ring: saturate(1 - |r2 - 0.78| x 7) ^ 1.5
    p = FX + '/M_FX_RingAdd'
    mat = material(p, unreal.BlendMode.BLEND_ADDITIVE)
    pc, rgb = particle_rgb_a(mat, -1400, 0)
    r2 = radial(mat, -1400, 300)
    sub = bin_(mat, unreal.MaterialExpressionSubtract, r2, '', const(mat, 0.78, -900, 420), '', -760, 300)
    ab = one_in(mat, unreal.MaterialExpressionAbs, sub, '', -600, 300)
    ring = soft_disc(mat, mul(mat, ab, '', const(mat, 7.0, -600, 420), '', -450, 300), 1.5, -300, 300)
    m1 = mul(mat, rgb, '', pc, 'A', -900, 0)
    MEL.connect_material_property(mul(mat, m1, '', ring, '', 100, 80), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish_mat(mat, p)
    # molten hot spot: soft disc (falloff 2) x (0.45 + 1.1 x engine noise)
    p = FX + '/M_FX_ImpactHot'
    mat = material(p, unreal.BlendMode.BLEND_ADDITIVE)
    pc, rgb = particle_rgb_a(mat, -1400, 0)
    disc = soft_disc(mat, radial(mat, -1400, 300), 2.0, -760, 300)
    tc = mexp(mat, unreal.MaterialExpressionTextureCoordinate, -1400, 620, u_tiling=1.7, v_tiling=1.7)
    nz = tex_sample(mat, NOISE, -1150, 620)
    MEL.connect_material_expressions(tc, '', nz, 'UVs')
    n1 = mul(mat, nz, 'R', const(mat, 1.1, -900, 760), '', -760, 620)
    n2 = bin_(mat, unreal.MaterialExpressionAdd, n1, '', const(mat, 0.45, -760, 760), '', -600, 620)
    m1 = mul(mat, rgb, '', pc, 'A', -900, 0)
    m2 = mul(mat, m1, '', disc, '', -300, 80)
    MEL.connect_material_property(mul(mat, m2, '', n2, '', -100, 200), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish_mat(mat, p)
    # smoke: colour = particle rgb x texture rgb, opacity = particle alpha x texture alpha, soft where it meets the floor
    p = FX + '/M_FX_ImpactSmoke'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT)
    pc, rgb = particle_rgb_a(mat, -1400, 0)
    ts = tex_sample(mat, FX + '/T_FX_SmokePuff', -1400, 300)
    MEL.connect_material_property(mul(mat, rgb, '', ts, 'RGB', -700, 0), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    op = mul(mat, pc, 'A', ts, 'A', -900, 300)
    df = mexp(mat, unreal.MaterialExpressionDepthFade, -600, 300, fade_distance_default=60.0)
    MEL.connect_material_expressions(op, '', df, 'Opacity')
    MEL.connect_material_property(df, '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)
    # scorch mark lying on the floor
    p = FX + '/M_FX_ImpactScorch'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT)
    pc, rgb = particle_rgb_a(mat, -1400, 0)
    ts = tex_sample(mat, FX + '/T_FX_Scorch', -1400, 300)
    MEL.connect_material_property(mul(mat, rgb, '', ts, 'RGB', -700, 0), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(mul(mat, pc, 'A', ts, 'A', -700, 300), '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)

# ---------------- X eyes on the drone's lenses ----------------
EYE_MAT = FX + '/M_Drone_EyeGlow'
XTAG = 'XEYE'           # Desc of every node the 'eyes' step adds
# name, default, what it is (mesh units: the drone is scaled 2 in the game, so 1 unit = 2 cm)
XPARAMS = [
    ('XEyes', 0.0, '0 = normal eyes, 1 = X eyes (BP_BossArena XEyeCut)'),
    ('XStart', 0.0, 'game time (s) when XEyes was turned on - the stutter is timed from here'),
    ('XSize', 3.9, 'half length of each X stroke (the lit lens is about 4.6 round)'),
    ('XWidth', 0.65, 'half width of an X stroke'),
    ('XEyeX', 30.0, 'lens centre |x| (left eye +x, right eye -x; measured straight down the face, 12/04)'),
    ('XEyeZ', 2.2, 'lens centre z'),
    ('XLensR', 4.6, 'lens radius: only this disc goes dark'),
    ('XYMin', 60.0, 'the lens face lies between these y (face = +y); the brow plates in front start at 72'),
    ('XYMax', 71.6, ''),
    ('XIntensity', 3.6, 'X glow strength (the red eye glow is EyeIntensity 40; above ~6 the X blooms into a white blob)'),
    ('XLensDark', 0.04, 'lens base colour x this while the X is on (dead dark glass)'),
    ('XDebug', 0.0, '1 = show the lens (green), rings every 5 units (red), eye axes (blue)'),
]
XCOLOR = (1.0, 0.06, 0.025)
XINPUTS = ['P', 'Red', 'OldE', 'Tm', 'XEyes', 'XStart', 'XSize', 'XWidth', 'EyeX', 'EyeZ', 'LensR', 'YMin', 'YMax',
           'XCol', 'XInt', 'LensDark', 'Dbg']
XCODE = r"""
// X eyes on the drone lenses (build_boss_fx.py 'eyes', HANDOFF 30). P = mesh-space position, Red = lens redness 0..1
BaseMul = 1.0;
if (XEyes <= 0.0 && Dbg <= 0.0) { return OldE; }
float u = abs(P.x) - EyeX;
float v = P.z - EyeZ;
float front = saturate((P.y - YMin) * 2.0) * saturate((YMax - P.y) * 2.0);
if (Dbg > 0.0)
{
    float r = length(float2(u, v));
    float ring = step(abs(frac(r / 5.0 + 0.5) - 0.5) * 5.0, 0.18);
    float axis = step(min(abs(u), abs(v)), 0.12);
    return float3(ring, Red, axis) * front * 6.0;
}
float t = max(Tm - XStart, 0.0);
float n1 = frac(sin(floor(t * 26.0) * 12.9898 + 1.7) * 43758.5453);
float n2 = frac(sin(floor(t * 21.0) * 78.233 + 4.1) * 24634.6345);
float redOn = (t < 0.35) ? step(t / 0.35, n1) : 0.0;
float xOn = (t < 0.25) ? 0.0 : ((t < 0.9) ? step(0.55 - (t - 0.25) * 0.6, n2) : 1.0);
xOn *= 0.93 + 0.07 * sin(t * 6.0);
float s1 = (u + v) * 0.70710678;
float p1 = (u - v) * 0.70710678;
float d1 = length(float2(s1 - clamp(s1, -XSize, XSize), p1));
float d2 = length(float2(p1 - clamp(p1, -XSize, XSize), s1));
float d = min(d1, d2);
float core = saturate((XWidth - d) / 0.25 + 0.5);
float glow = exp(-max(d - XWidth, 0.0) / max(XWidth, 0.1)) * 0.12;
float xm = (core + glow * (1.0 - core)) * front;
float lens = saturate((LensR - length(float2(u, v))) * 2.0) * front;
float dark = lens * saturate(Red * 2.0) * XEyes * saturate(t / 0.35);
BaseMul = lerp(1.0, LensDark, saturate(dark * 1.5));
return OldE * (1.0 - XEyes * (1.0 - redOn)) + XCol * (XInt * xm * xOn * XEyes);
"""

def step_eyes():
    mat = unreal.load_asset(EYE_MAT)
    if mat is None:
        raise RuntimeError('missing ' + EYE_MAT)
    gone = 0
    for e in list(MEL.get_material_expressions(mat)):
        if str(e.get_editor_property('desc')) == XTAG:
            MEL.delete_material_expression(mat, e); gone += 1
    exprs = list(MEL.get_material_expressions(mat))
    def find(cls, pname=None):
        for e in exprs:
            if isinstance(e, cls) and (pname is None or str(e.get_editor_property('parameter_name')) == pname):
                return e
        raise RuntimeError('node not found %s %s' % (cls.__name__, pname))
    tex = find(unreal.MaterialExpressionTextureSampleParameter2D, 'BaseColorTex')
    red = find(unreal.MaterialExpressionSaturate)
    eyecol = find(unreal.MaterialExpressionVectorParameter, 'EyeColor')
    olde = None
    for e in exprs:
        if isinstance(e, unreal.MaterialExpressionMultiply):
            if any(i is not None and i.get_name() == eyecol.get_name() for i in MEL.get_inputs_for_material_expression(mat, e)):
                olde = e
    if olde is None:
        raise RuntimeError('old emissive (x EyeColor) not found')
    def xe(cls, x, y, **props):
        e = MEL.create_material_expression(mat, cls, x, y)
        e.set_editor_property('desc', XTAG)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e
    X0, Y0 = -1500, 700
    wp = xe(unreal.MaterialExpressionWorldPosition, X0, Y0)
    lp = xe(unreal.MaterialExpressionTransformPosition, X0 + 250, Y0,
            transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,
            transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    MEL.connect_material_expressions(wp, '', lp, '')
    tm = xe(unreal.MaterialExpressionTime, X0 + 250, Y0 + 120)
    cus = xe(unreal.MaterialExpressionCustom, X0 + 900, Y0)
    ins = []
    for n in XINPUTS:
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', n)
        ins.append(ci)
    co = unreal.CustomOutput()
    co.set_editor_property('output_name', 'BaseMul')
    co.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cus.set_editor_property('code', XCODE.strip())
    cus.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cus.set_editor_property('description', 'DroneXEye')
    cus.set_editor_property('inputs', ins)
    cus.set_editor_property('additional_outputs', [co])
    con = lambda a, apin, n: MEL.connect_material_expressions(a, apin, cus, n)
    ok = [con(lp, '', 'P'), con(red, '', 'Red'), con(olde, '', 'OldE'), con(tm, '', 'Tm')]
    pin_of = {'XEyes': 'XEyes', 'XStart': 'XStart', 'XSize': 'XSize', 'XWidth': 'XWidth', 'XEyeX': 'EyeX', 'XEyeZ': 'EyeZ', 'XLensR': 'LensR',
              'XYMin': 'YMin', 'XYMax': 'YMax', 'XIntensity': 'XInt', 'XLensDark': 'LensDark', 'XDebug': 'Dbg'}
    for i, (nm, dv, _why) in enumerate(XPARAMS):
        sp = xe(unreal.MaterialExpressionScalarParameter, X0 + 500, Y0 + 260 + i * 90,
                parameter_name=nm, default_value=float(dv), group='XEyes', sort_priority=i)
        ok.append(con(sp, '', pin_of[nm]))
    xc = xe(unreal.MaterialExpressionVectorParameter, X0 + 500, Y0 + 260 + len(XPARAMS) * 90,
            parameter_name='XColor', default_value=unreal.LinearColor(XCOLOR[0], XCOLOR[1], XCOLOR[2], 1.0),
            group='XEyes', sort_priority=len(XPARAMS))
    ok.append(con(xc, 'RGB', 'XCol'))
    bm = xe(unreal.MaterialExpressionMultiply, X0 + 1250, Y0 - 300)
    ok.append(MEL.connect_material_expressions(tex, 'RGB', bm, 'A'))
    ok.append(MEL.connect_material_expressions(cus, 'BaseMul', bm, 'B'))
    ok.append(MEL.connect_material_property(bm, '', unreal.MaterialProperty.MP_BASE_COLOR))
    ok.append(MEL.connect_material_property(cus, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR))
    if not all(ok):
        raise RuntimeError('a connection failed: %s' % ok)
    MEL.recompile_material(mat)
    L('eyes', 'removed old', gone, 'nodes now', MEL.get_num_material_expressions(mat), 'custom outputs',
      [str(n) for n in MEL.get_material_expression_output_names(cus)], 'inputs', len(MEL.get_material_expression_input_names(cus)),
      'saved', EAL.save_asset(EYE_MAT, only_if_is_dirty=False))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for st in STEPS:
        L('== step', st)
        globals()['step_' + st]()
    L('ok')
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / ')[-1500:])
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
