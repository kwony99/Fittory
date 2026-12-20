# build_title_live.py - the living title screen (2026-12-09 night, HANDOFF 49-8)
#   User 12/09 23:20: the title is only a still picture - "캐릭터나 드론이나 레일이나 기계의 연기들이 난다거나 하는 효과".
#   Chosen: effects on top of the picture (smoke · lights · dust, the drone, the bunny · key · logo; no rail flow).
#   Everything moves by material time (UI materials) - no Tick, BP_GameManager is not touched.
# Pictures + places: Docs/UI_Source/Title/live/ (title_live_prep.py -> textures/ + live_cut.json, live_fx.py -> live_layout.json,
#   preview_live.py renders the same maths outside the editor)
# Steps (P = {'steps': [...]}) - each can run again:
#   'tex'     textures/T_TitleLive_*.png -> /Game/_Jelly/Title/Live/Textures
#             pictures (BG, Drone, Bunny, KeyBow, CatLid): UserInterface2D, sRGB, clamp; effect greys (Glow, BeamMask: clamp,
#             Smoke, Dust: wrap): Grayscale, not sRGB. No mips, never stream.
#   'mat'     /Game/_Jelly/Title/Live/ UI materials (all maths in Custom nodes, Time node = seconds):
#             M_TitleLive_Glow   (Additive)    Color x Mask x pulse              - lamps, screen, door, key
#             M_TitleLive_Lid    (Translucent) Tex, opacity = Tex.a x pulse      - the cat's eyelids
#             M_TitleLive_Smoke  (Translucent) two rising noise layers in a soft oval
#             M_TitleLive_Dust   (Additive)    two drifting speck layers x Mask  - drone beam, door light
#             M_TitleLive_Sprite (Translucent) bob / sway / tilt / breathe / spin of a cut-out picture (+ drone beacon and lamp glow)
#             M_TitleLive_Shine  (Translucent) the logo with a light sweep every Period s
#             + one instance MI_TitleLive_<name> per layer of live_layout.json (+ MI_TitleLive_Shine)
#   'widget'  WBP_Title: BGFit (Scale To Fill) > Scene (Size Box 1920x1080) > SceneBoard (Canvas, picture px):
#             BG (now T_TitleLive_BG, the drone and the key bow taken out) + Live<name> images in live_layout.json order
#             Logo brush -> MI_TitleLive_Shine. Buttons, banner, corners stay as they are.
#   'values'  (12/10) instance values only (P['only'] = layer names), materials untouched - e.g. the key bow's Spin 0
#   'check'   read only
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_title_live.py',encoding='utf-8').read(), {'P': {'steps': ['tex','mat','widget','check']}})
# Log 'CLAUDE| TLV'.
import unreal, json, os, traceback

ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
SRC = ROOT + 'Docs/UI_Source/Title/live/'
DIR = '/Game/_Jelly/Title/Live'
TEXD = DIR + '/Textures'
WBP = '/Game/_Jelly/Title/WBP_Title'
LOGO_TEX = '/Game/_Jelly/Title/Textures/T_Title_Logo'
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps'])}
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
PICTURES = ('T_TitleLive_BG', 'T_TitleLive_Drone', 'T_TitleLive_Bunny', 'T_TitleLive_KeyBow', 'T_TitleLive_CatLid')
GREYS = {'T_TitleLive_Glow': False, 'T_TitleLive_BeamMask': False, 'T_TitleLive_Smoke': True, 'T_TitleLive_Dust': True}   # wrap?
COLOR_S = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
GREY_S = unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE


def L(*a):
    unreal.log('CLAUDE| TLV ' + ' '.join(str(x) for x in a))


def load(path):
    return unreal.load_asset(path) if EAL.does_asset_exist(path) else None


def layout():
    return json.load(open(SRC + 'live_layout.json', encoding='utf-8'))


# ---------------- textures ----------------
def step_tex():
    names = list(PICTURES) + list(GREYS)
    for nm in names:
        f = SRC + 'textures/' + nm + '.png'
        if not os.path.exists(f):
            raise RuntimeError('missing ' + f + ' (run Docs/UI_Source/Title/live/title_live_prep.py)')
        t = unreal.AssetImportTask()
        t.filename = f; t.destination_path = TEXD; t.destination_name = nm
        t.automated = True; t.save = False; t.replace_existing = True
        AT.import_asset_tasks([t])
        tex = unreal.load_asset(TEXD + '/' + nm)
        if tex is None:
            raise RuntimeError('import failed ' + nm)
        if nm in PICTURES:
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            tex.set_editor_property('srgb', True)
            wrap = False
        else:
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_GRAYSCALE)
            tex.set_editor_property('srgb', False)
            wrap = GREYS[nm]
        tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property('never_stream', True)
        ad = unreal.TextureAddress.TA_WRAP if wrap else unreal.TextureAddress.TA_CLAMP
        tex.set_editor_property('address_x', ad); tex.set_editor_property('address_y', ad)
        L('tex', nm, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), EAL.save_asset(TEXD + '/' + nm, only_if_is_dirty=False))
    RES['tex'] = len(names)


# ---------------- materials ----------------
def material(path, blend):
    pkg, name = path.rsplit('/', 1)
    mat = load(path) or AT.create_asset(name, pkg, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('material not made ' + path)
    MEL.delete_all_material_expressions(mat)
    for e in list(MEL.get_material_expressions(mat)):      # parameter nodes can survive delete_all (34-7)
        MEL.delete_material_expression(mat, e)
    mat.set_editor_property('material_domain', unreal.MaterialDomain.MD_UI)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('blend_mode', blend)
    return mat


def mexp(mat, cls, x, y, **props):
    e = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def mlink(a, apin, b, bpin):
    if not MEL.connect_material_expressions(a, apin, b, bpin):
        raise RuntimeError('material link failed %s.%s -> %s.%s' % (a.get_name(), apin, b.get_name(), bpin))


def scal(mat, name, val, x, y):
    return mexp(mat, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=float(val))


def vec(mat, name, val, x, y):
    return mexp(mat, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=unreal.LinearColor(*val))


def texp(mat, name, tex_path, sampler, x, y):
    return mexp(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, y, parameter_name=name,
                texture=unreal.load_asset(tex_path), sampler_type=sampler)


def custom(mat, x, y, code, inputs, out, desc):
    c = mexp(mat, unreal.MaterialExpressionCustom, x, y, code=code, output_type=out, description=desc)
    ins = []
    for n in inputs:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    c.set_editor_property('inputs', ins)
    return c


def mask(mat, src, srcpin, x, y, r=False, g=False, b=False, a=False):
    m = mexp(mat, unreal.MaterialExpressionComponentMask, x, y, r=r, g=g, b=b, a=a)
    mlink(src, srcpin, m, '')
    return m


def compile_errors(mat):
    try:
        return [str(x) for x in MEL.get_material_compile_errors(mat)] if hasattr(MEL, 'get_material_compile_errors') else 'n/a'
    except Exception as ex:
        return 'err ' + str(ex)[:80]


def finish_mat(mat, path):
    MEL.recompile_material(mat)
    errs = compile_errors(mat)
    L('material', path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False), 'errors', errs,
      'nodes', MEL.get_num_material_expressions(mat))
    if errs and errs != 'n/a':
        raise RuntimeError('material errors %s %s' % (path, errs))


F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT4
PULSE_IN = ['T', 'Ph', 'Spd', 'FR', 'Flk', 'Base', 'Amp', 'BP', 'BL', 'BLow']
PULSE = ('float t = T + Ph;\n'
         'float s = 0.5 + 0.5 * sin(t * Spd);\n'
         'float ft = t * FR;\n'
         'float i0 = floor(ft);\n'
         'float f = ft - i0;\n'
         'float h0 = frac(sin(i0 * 12.9898 + Ph * 3.1) * 43758.5453);\n'
         'float h1 = frac(sin((i0 + 1.0) * 12.9898 + Ph * 3.1) * 43758.5453);\n'
         'float h = lerp(h0, h1, f * f * (3.0 - 2.0 * f));\n'
         'float v = Base + Amp * lerp(s, h, Flk);\n'
         'if (BP > 0.0) { float b = frac(t / BP); v *= (b < BL) ? 1.0 : BLow; }\n'
         'return max(v, 0.0);')
PULSE_DEF = {'Ph': 0, 'Spd': 2, 'FR': 0, 'Flk': 0, 'Base': 0.3, 'Amp': 0.1, 'BlinkPeriod': 0, 'BlinkLen': 1, 'BlinkLow': 1}
PULSE_PARAM = {'Ph': 'Ph', 'Spd': 'Spd', 'FR': 'FR', 'Flk': 'Flk', 'Base': 'Base', 'Amp': 'Amp', 'BP': 'BlinkPeriod', 'BL': 'BlinkLen', 'BLow': 'BlinkLow'}


def pulse_node(mat, x, y):
    tm = mexp(mat, unreal.MaterialExpressionTime, x - 300, y - 200)
    cu = custom(mat, x, y, PULSE, PULSE_IN, F1, 'Pulse')
    mlink(tm, '', cu, 'T')
    for k, (inp, pn) in enumerate(PULSE_PARAM.items()):
        mlink(scal(mat, pn, PULSE_DEF[pn], x - 300, y + 70 * k), '', cu, inp)
    return cu


def mat_glow():
    p = DIR + '/M_TitleLive_Glow'
    mat = material(p, unreal.BlendMode.BLEND_ADDITIVE)
    pu = pulse_node(mat, -900, 0)
    tx = texp(mat, 'Mask', TEXD + '/T_TitleLive_Glow', GREY_S, -900, -400)
    col = vec(mat, 'Color', (1.0, 0.55, 0.2, 1.0), -900, -600)
    m1 = mexp(mat, unreal.MaterialExpressionMultiply, -600, -400); mlink(tx, 'R', m1, 'A'); mlink(pu, '', m1, 'B')
    m2 = mexp(mat, unreal.MaterialExpressionMultiply, -400, -500); mlink(col, '', m2, 'A'); mlink(m1, '', m2, 'B')
    MEL.connect_material_property(m2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish_mat(mat, p)


def mat_lid():
    p = DIR + '/M_TitleLive_Lid'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT)
    pu = pulse_node(mat, -900, 0)
    tx = texp(mat, 'Tex', TEXD + '/T_TitleLive_CatLid', COLOR_S, -900, -400)
    MEL.connect_material_property(tx, 'RGB', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    m1 = mexp(mat, unreal.MaterialExpressionMultiply, -500, -200); mlink(tx, 'A', m1, 'A'); mlink(pu, '', m1, 'B')
    MEL.connect_material_property(m1, '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)


def mat_smoke():
    p = DIR + '/M_TitleLive_Smoke'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT)
    uv = mexp(mat, unreal.MaterialExpressionTextureCoordinate, -1600, 0)
    tm = mexp(mat, unreal.MaterialExpressionTime, -1600, 100)
    cu = custom(mat, -1300, 0, (
        'float t = T + Ph;\n'
        'float2 a = float2(UV.x * TX + 0.06 * sin(UV.y * 4.0 + t * 0.5), UV.y * TY + t * Spd);\n'
        'float2 b = float2(UV.x * TX * 1.9 + 0.37 - t * 0.013, UV.y * TY * 1.9 + t * Spd * 1.45 + 0.21);\n'
        'return float4(a, b);'), ['UV', 'T', 'Ph', 'Spd', 'TX', 'TY'], F4, 'SmokeUV')
    mlink(uv, '', cu, 'UV'); mlink(tm, '', cu, 'T')
    for k, (inp, pn, dv) in enumerate((('Ph', 'Ph', 0), ('Spd', 'Spd', 0.045), ('TX', 'TileX', 1.6), ('TY', 'TileY', 1.3))):
        mlink(scal(mat, pn, dv, -1600, 250 + 70 * k), '', cu, inp)
    ua = mask(mat, cu, '', -1050, -100, r=True, g=True)
    ub = mask(mat, cu, '', -1050, 100, b=True, a=True)
    ta = texp(mat, 'Noise', TEXD + '/T_TitleLive_Smoke', GREY_S, -850, -150); mlink(ua, '', ta, 'UVs')
    tb = mexp(mat, unreal.MaterialExpressionTextureSample, -850, 150, texture=unreal.load_asset(TEXD + '/T_TitleLive_Smoke'), sampler_type=GREY_S)
    mlink(ub, '', tb, 'UVs')
    op = scal(mat, 'Opacity', 0.4, -850, 400)
    de = custom(mat, -550, 0, (
        'float n = N1 * 0.62 + N2 * 0.38;\n'
        'float d = saturate((n - 0.28) * 1.7);\n'
        'float e = length((UV - float2(0.5, 0.55)) * 2.0);\n'
        'float m = pow(saturate(1.0 - e), 1.4) * saturate(UV.y / 0.45);\n'
        'return d * m * Op;'), ['N1', 'N2', 'UV', 'Op'], F1, 'SmokeDensity')
    mlink(ta, 'R', de, 'N1'); mlink(tb, 'R', de, 'N2'); mlink(uv, '', de, 'UV'); mlink(op, '', de, 'Op')
    col = vec(mat, 'Color', (0.82, 0.78, 0.76, 1.0), -550, -300)
    MEL.connect_material_property(col, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(de, '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)


def mat_dust():
    p = DIR + '/M_TitleLive_Dust'
    mat = material(p, unreal.BlendMode.BLEND_ADDITIVE)
    uv = mexp(mat, unreal.MaterialExpressionTextureCoordinate, -1600, 0)
    tm = mexp(mat, unreal.MaterialExpressionTime, -1600, 100)
    cu = custom(mat, -1300, 0, (
        'float2 a = float2(UV.x * TX + 0.010 * sin(T * 0.4), UV.y * TY - T * 0.018 * Spd);\n'
        'float2 b = float2(UV.x * TX * 1.37 + 0.31 - T * 0.006 * Spd, UV.y * TY * 1.37 + 0.17 - T * 0.011 * Spd);\n'
        'return float4(a, b);'), ['UV', 'T', 'Spd', 'TX', 'TY'], F4, 'DustUV')
    mlink(uv, '', cu, 'UV'); mlink(tm, '', cu, 'T')
    for k, (inp, pn, dv) in enumerate((('Spd', 'Spd', 1.0), ('TX', 'TileX', 0.66), ('TY', 'TileY', 0.7))):
        mlink(scal(mat, pn, dv, -1600, 250 + 70 * k), '', cu, inp)
    ua = mask(mat, cu, '', -1050, -100, r=True, g=True)
    ub = mask(mat, cu, '', -1050, 100, b=True, a=True)
    ta = texp(mat, 'Specks', TEXD + '/T_TitleLive_Dust', GREY_S, -850, -150); mlink(ua, '', ta, 'UVs')
    tb = mexp(mat, unreal.MaterialExpressionTextureSample, -850, 150, texture=unreal.load_asset(TEXD + '/T_TitleLive_Dust'), sampler_type=GREY_S)
    mlink(ub, '', tb, 'UVs')
    mk = texp(mat, 'Mask', TEXD + '/T_TitleLive_BeamMask', GREY_S, -850, 450); mlink(uv, '', mk, 'UVs')
    it = scal(mat, 'Intensity', 1.0, -850, 700)
    de = custom(mat, -550, 0, 'return (A + 0.7 * B) * M * I;', ['A', 'B', 'M', 'I'], F1, 'Dust')
    mlink(ta, 'R', de, 'A'); mlink(tb, 'R', de, 'B'); mlink(mk, 'R', de, 'M'); mlink(it, '', de, 'I')
    col = vec(mat, 'Color', (1.0, 0.78, 0.45, 1.0), -550, -300)
    m2 = mexp(mat, unreal.MaterialExpressionMultiply, -300, -100); mlink(col, '', m2, 'A'); mlink(de, '', m2, 'B')
    MEL.connect_material_property(m2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish_mat(mat, p)


SPRITE_UV = ('float2 p = UV * Sz.xy;\n'
             'float t = T + Ph;\n'
             'float2 off = float2(Sway * sin(t * SwaySpd), Bob * sin(t * BobSpd));\n'
             'float br = 0.5 + 0.5 * sin(t * BreathSpd);\n'
             'off.y -= Follow * br;\n'
             'float ang = radians(Tilt) * sin(t * TiltSpd + 0.8);\n'
             'float2 sc = float2(1.0 + BreathX * br, 1.0 + Breath * br);\n'
             'float shade = 1.0;\n'
             'if (Spin > 0.5) { float c = abs(cos(t * SpinSpd)); sc.y *= max(c, MinScale); shade = lerp(ShadeMin, 1.0, c); }\n'
             'float2 q = p - Pv.xy - off;\n'
             'float cs = cos(-ang); float sn = sin(-ang);\n'
             'q = float2(q.x * cs - q.y * sn, q.x * sn + q.y * cs);\n'
             'q /= sc;\n'
             'float2 src = q + Pv.xy;\n'
             'return float4(src / Sz.xy, shade, 0.0);')
SPRITE_OUT = ('float a = C.a;\n'
              'float3 rgb = C.rgb * S.z;\n'
              'if (BR > 0.0) {\n'
              '  float2 sp = S.xy * Sz.xy;\n'
              '  float t = T + Ph;\n'
              '  float on = (frac(t / max(BPd, 0.01)) < BLn) ? 1.0 : 0.06;\n'
              '  float db = length(sp - Bc.xy) / BR;\n'
              '  float gb = exp(-db * db * 2.5) * on * (0.85 + 0.15 * sin(t * 23.0));\n'
              '  float dl = length(sp - Lp.xy) / max(LR, 0.001);\n'
              '  float gl = exp(-dl * dl * 2.5) * (0.75 + 0.1 * sin(t * 5.0) + 0.05 * sin(t * 13.7)) * (LR > 0.0 ? 1.0 : 0.0);\n'
              '  float3 gc = float3(1.0, 0.1, 0.06) * gb + float3(1.0, 0.75, 0.45) * gl;\n'
              '  float ga = saturate(gb * 0.75 + gl * 0.55);\n'
              '  float oa = saturate(a + ga * (1.0 - a));\n'
              '  rgb = (rgb * a + gc * ga * (1.0 - a)) / max(oa, 0.0001);\n'
              '  a = oa;\n'
              '}\n'
              'return float4(rgb, a);')
SPRITE_SCALARS = [('Ph', 0), ('Bob', 0), ('BobSpd', 0), ('Sway', 0), ('SwaySpd', 0), ('Tilt', 0), ('TiltSpd', 0), ('Breath', 0),
                  ('BreathX', 0), ('BreathSpd', 2.1), ('Follow', 0), ('Spin', 0), ('SpinSpd', 0), ('MinScale', 1), ('ShadeMin', 1)]


def mat_sprite():
    p = DIR + '/M_TitleLive_Sprite'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT)
    uv = mexp(mat, unreal.MaterialExpressionTextureCoordinate, -1800, -200)
    tm = mexp(mat, unreal.MaterialExpressionTime, -1800, -100)
    sz = vec(mat, 'Size', (100, 100, 0, 0), -1800, 0)
    pv = vec(mat, 'Pivot', (50, 50, 0, 0), -1800, 150)
    cu = custom(mat, -1400, 0, SPRITE_UV, ['UV', 'T', 'Sz', 'Pv'] + [n for n, _ in SPRITE_SCALARS], F4, 'SpriteUV')
    mlink(uv, '', cu, 'UV'); mlink(tm, '', cu, 'T'); mlink(sz, '', cu, 'Sz'); mlink(pv, '', cu, 'Pv')
    sc = {}
    for k, (n, dv) in enumerate(SPRITE_SCALARS):
        sc[n] = scal(mat, n, dv, -1800, 300 + 60 * k)
        mlink(sc[n], '', cu, n)
    uvm = mask(mat, cu, '', -1150, -100, r=True, g=True)
    tx = texp(mat, 'Tex', TEXD + '/T_TitleLive_Drone', COLOR_S, -950, -100); mlink(uvm, '', tx, 'UVs')
    bc = vec(mat, 'Beacon', (0, 0, 0, 0), -950, 200)
    lp = vec(mat, 'Lamp', (0, 0, 0, 0), -950, 350)
    br = scal(mat, 'BeaconR', 0, -950, 500); lr = scal(mat, 'LampR', 0, -950, 560)
    bpd = scal(mat, 'BlinkPeriod', 1.2, -950, 620); bln = scal(mat, 'BlinkLen', 0.5, -950, 680)
    so = custom(mat, -600, 0, SPRITE_OUT, ['C', 'S', 'Sz', 'T', 'Ph', 'Bc', 'Lp', 'BR', 'LR', 'BPd', 'BLn'], F4, 'SpriteOut')
    mlink(tx, 'RGBA', so, 'C'); mlink(cu, '', so, 'S'); mlink(sz, '', so, 'Sz'); mlink(tm, '', so, 'T'); mlink(sc['Ph'], '', so, 'Ph')
    mlink(bc, '', so, 'Bc'); mlink(lp, '', so, 'Lp'); mlink(br, '', so, 'BR'); mlink(lr, '', so, 'LR'); mlink(bpd, '', so, 'BPd'); mlink(bln, '', so, 'BLn')
    MEL.connect_material_property(mask(mat, so, '', -300, -100, r=True, g=True, b=True), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(mask(mat, so, '', -300, 100, a=True), '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)


def mat_shine():
    p = DIR + '/M_TitleLive_Shine'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT)
    uv = mexp(mat, unreal.MaterialExpressionTextureCoordinate, -1300, -200)
    tm = mexp(mat, unreal.MaterialExpressionTime, -1300, -100)
    tx = texp(mat, 'Tex', LOGO_TEX, COLOR_S, -1300, 0); mlink(uv, '', tx, 'UVs')
    cu = custom(mat, -800, 0, (
        'float t = T + Ph;\n'
        'float d = UV.x + UV.y * Sl;\n'
        'float k = saturate(frac(t / Per) * Per / Dur);\n'
        'float c = -0.25 + (1.5 + Sl) * k;\n'
        'float band = pow(saturate(1.0 - abs(d - c) / Wd), 2.0);\n'
        'float3 rgb = C.rgb + band * Str * C.a * float3(1.0, 0.93, 0.78);\n'
        'return float4(rgb, C.a);'), ['UV', 'T', 'C', 'Per', 'Dur', 'Wd', 'Str', 'Sl', 'Ph'], F4, 'Shine')
    mlink(uv, '', cu, 'UV'); mlink(tm, '', cu, 'T'); mlink(tx, 'RGBA', cu, 'C')
    for k, (inp, pn, dv) in enumerate((('Per', 'Period', 5.0), ('Dur', 'Dur', 0.9), ('Wd', 'Width', 0.11), ('Str', 'Strength', 0.85),
                                        ('Sl', 'Slant', 0.35), ('Ph', 'Ph', 1.5))):
        mlink(scal(mat, pn, dv, -1300, 300 + 60 * k), '', cu, inp)
    MEL.connect_material_property(mask(mat, cu, '', -500, -100, r=True, g=True, b=True), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(mask(mat, cu, '', -500, 100, a=True), '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)


PARENT = {'glow': 'M_TitleLive_Glow', 'lid': 'M_TitleLive_Lid', 'smoke': 'M_TitleLive_Smoke', 'dust': 'M_TitleLive_Dust', 'sprite': 'M_TitleLive_Sprite'}


def mic(name, parent, params, texes):
    path = DIR + '/' + name
    mi = load(path)
    if mi is None:
        mi = AT.create_asset(name, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(DIR + '/' + parent))
    for k, v in params.items():
        if isinstance(v, list):
            c = list(v) + [0.0] * (4 - len(v)) if len(v) < 3 else list(v) + [1.0] * (4 - len(v))
            MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*[float(x) for x in c]))
        else:
            MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, t in texes.items():
        MEL.set_material_instance_texture_parameter_value(mi, k, unreal.load_asset(t))
    MEL.update_material_instance(mi)
    EAL.save_asset(path, only_if_is_dirty=False)
    return mi


def step_values():
    # (12/10) only the instance values from live_layout.json, materials untouched, only the named layers saved
    #   P = {'steps': ['values'], 'only': ['KeyBow']}   (no 'only' = every layer)
    lay = layout(); only = P.get('only'); n = 0
    for it in lay['items']:
        if only and it['name'] not in only:
            continue
        texes = {}
        if it['kind'] == 'sprite':
            texes['Tex'] = TEXD + '/' + it['tex']
        elif it['kind'] == 'dust':
            texes['Mask'] = TEXD + '/' + it['mask']
        elif it['kind'] == 'lid':
            texes['Tex'] = TEXD + '/T_TitleLive_CatLid'
        mi = mic('MI_TitleLive_' + it['name'], PARENT[it['kind']], it['p'], texes); n += 1
        if it['kind'] == 'sprite':
            L('values', it['name'], 'Spin', MEL.get_material_instance_scalar_parameter_value(mi, 'Spin'))
    RES['values'] = n
    L('values saved', n)


def step_mat():
    for fn in (mat_glow, mat_lid, mat_smoke, mat_dust, mat_sprite, mat_shine):
        fn()
    lay = layout()
    n = 0
    for it in lay['items']:
        texes = {}
        if it['kind'] == 'sprite':
            texes['Tex'] = TEXD + '/' + it['tex']
        elif it['kind'] == 'dust':
            texes['Mask'] = TEXD + '/' + it['mask']
        elif it['kind'] == 'lid':
            texes['Tex'] = TEXD + '/T_TitleLive_CatLid'
        mic('MI_TitleLive_' + it['name'], PARENT[it['kind']], it['p'], texes); n += 1
    mic('MI_TitleLive_Shine', 'M_TitleLive_Shine', lay['shine'], {'Tex': LOGO_TEX}); n += 1
    RES['mic'] = n
    L('instances', n)


# ---------------- widget ----------------
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v


def V2S(x, y):
    v = unreal.DeprecateSlateVector2D()
    try:
        v.set_editor_property('x', float(x)); v.set_editor_property('y', float(y))
    except Exception:
        v.import_text('(X=%f,Y=%f)' % (float(x), float(y)))
    return v


def mbrush(res, size):
    b = unreal.SlateBrush()
    b.set_editor_property('resource_object', res)
    b.set_editor_property('image_size', V2S(size[0], size[1]))
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE)
    return b


def anchor_data(off):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(0, 0)); an.set_editor_property('maximum', unreal.Vector2D(0, 0))
    ad.set_editor_property('anchors', an)
    ad.set_editor_property('alignment', unreal.Vector2D(0, 0))
    return ad


def widgets(wbp):
    W = {}
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w
    return W


def step_widget():
    lay = layout()
    wbp = unreal.load_asset(WBP)
    W = widgets(wbp)
    hti = unreal.SlateVisibility.HIT_TEST_INVISIBLE

    def add(cls, nm, parent, idx=-1):
        if nm in W:
            return W[nm]
        info = UMG.call_method('AddWidget', (wbp, cls, nm, parent, idx))
        w = as_obj(info.get_editor_property('widget'))
        if w is None or w.get_name() != nm:
            raise RuntimeError('AddWidget %s gave %s' % (nm, w.get_name() if w else None))
        W[nm] = w
        return w
    fit, bg = W['BGFit'], W['BG']
    if 'SceneBoard' not in W:
        # BGFit (one child) > BG  ->  BGFit > Scene (1920x1080) > SceneBoard > BG
        UMG.call_method('MoveWidget', (wbp, bg, W['Root'], -1))
        scene = add(unreal.SizeBox, 'Scene', fit)
        scene.set_width_override(1920.0); scene.set_height_override(1080.0)
        scene.set_editor_property('visibility', hti)
        for k, v in (('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_CENTER), ('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)):
            scene.get_editor_property('slot').set_editor_property(k, v)
        board = add(unreal.CanvasPanel, 'SceneBoard', scene)
        board.set_editor_property('visibility', hti)
        UMG.call_method('MoveWidget', (wbp, bg, board, 0))
        L('scene board made, BG moved in')
    board = W['SceneBoard']
    bg.set_editor_property('brush', mbrush(unreal.load_asset(TEXD + '/T_TitleLive_BG'), (1920, 1080)))
    bg.get_editor_property('slot').set_editor_property('layout_data', anchor_data((0, 0, 1920, 1080)))
    bg.get_editor_property('slot').set_editor_property('z_order', 0)
    names = []
    for k, it in enumerate(lay['items']):
        nm = 'Live' + it['name']
        im = add(unreal.Image, nm, board)
        im.set_editor_property('brush', mbrush(unreal.load_asset(DIR + '/MI_TitleLive_' + it['name']), (it['w'], it['h'])))
        im.set_editor_property('visibility', hti)
        sl = im.get_editor_property('slot')
        sl.set_editor_property('layout_data', anchor_data((it['x'], it['y'], it['w'], it['h'])))
        sl.set_editor_property('z_order', k + 1)
        names.append(nm)
    logo = W['Logo']
    b = logo.get_editor_property('brush')
    try:
        sz = b.get_editor_property('image_size')
        size = (float(sz.get_editor_property('x')), float(sz.get_editor_property('y')))
    except Exception:
        size = (895.0, 309.0)              # the logo's size in title_layout.json
    logo.set_editor_property('brush', mbrush(unreal.load_asset(DIR + '/MI_TitleLive_Shine'), size))
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
    st = str(wbp.get_editor_property('status')).split('.')[-1]
    RES['widget'] = {'layers': len(names), 'status': st}
    L('widget', st, 'layers', len(names), 'saved', EAL.save_asset(WBP, only_if_is_dirty=False))


# ---------------- check ----------------
def step_check():
    out = {}
    out['tex'] = sorted(str(a.asset_name) for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(TEXD))
    out['assets'] = len(unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(DIR))
    wbp = unreal.load_asset(WBP)
    W = widgets(wbp)
    board = W.get('SceneBoard')
    out['board_children'] = [c.get_name() for c in board.get_all_children()] if board else None
    out['bg_parent'] = W['BG'].get_parent().get_name()
    lb = W['Logo'].get_editor_property('brush').get_editor_property('resource_object')
    out['logo_brush'] = lb.get_name() if lb else None
    out['status'] = str(wbp.get_editor_property('status'))
    for m in ('M_TitleLive_Glow', 'M_TitleLive_Lid', 'M_TitleLive_Smoke', 'M_TitleLive_Dust', 'M_TitleLive_Sprite', 'M_TitleLive_Shine'):
        mat = load(DIR + '/' + m)
        out[m] = None if mat is None else compile_errors(mat)
    RES['check'] = out
    L('check', json.dumps(out, ensure_ascii=False))


try:
    for s_ in P['steps']:
        globals()['step_' + s_]()
    L('DONE', json.dumps({k: v for k, v in RES.items() if k != 'check'}, ensure_ascii=False)[:400])
except Exception:
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
