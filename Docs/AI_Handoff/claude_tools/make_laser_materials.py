# make_laser_materials.py - two materials for the drone laser (2026-11-20, HANDOFF.md 14-20)
# Record + re-runnable: an existing material is left alone (delete it first to rebuild).
#   /Game/_Jelly/FX/M_Boss_LaserBeam : Unlit, Opaque. Emissive = BeamColor * BeamIntensity * flicker (0.85 ~ 1.0, 9 per second)
#   /Game/_Jelly/FX/M_Boss_LaserWarn : Unlit, Translucent. Emissive = WarnColor * WarnIntensity, Opacity = WarnOpacity * soft rectangle edge * blink (0.2 ~ 1.0, BlinkHz per second)
#   (2026-11-20) WarnIntensity default 8 -> 2: at 8 the floor warning looked orange from the boss camera, 2 stays red.
#   The saved asset was changed with Saved/ClaudeSurvey/s6/set_warn_intensity.py; this file now writes 2 as well.
# How: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/make_laser_materials.py',encoding='utf-8').read())   (not during Play)
# Result: log 'CLAUDE| LMAT'
import unreal, traceback
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
FOLDER = '/Game/_Jelly/FX'
def L(*a):
    unreal.log('CLAUDE| LMAT ' + ' '.join(str(x) for x in a))
def new_material(name):
    path = FOLDER + '/' + name
    if EAL.does_asset_exist(path):
        L('exists, skipped', path)
        return None, path
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    return mat, path
def ex(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)
def scalar(mat, name, val, x, y):
    e = ex(mat, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property('parameter_name', name)
    e.set_editor_property('default_value', val)
    return e
def vector(mat, name, col, x, y):
    e = ex(mat, unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property('parameter_name', name)
    e.set_editor_property('default_value', unreal.LinearColor(*col))
    return e
def mul(mat, a, b, x, y, pa='', pb=''):
    e = ex(mat, unreal.MaterialExpressionMultiply, x, y)
    MEL.connect_material_expressions(a, pa, e, 'A')
    MEL.connect_material_expressions(b, pb, e, 'B')
    return e
def wave(mat, hz_expr, low, x, y):
    # low + (1 - low) * (0.5 + 0.5 * sin(2 pi * time * hz))
    t = ex(mat, unreal.MaterialExpressionTime, x, y)
    m = mul(mat, t, hz_expr, x + 150, y)
    s = ex(mat, unreal.MaterialExpressionSine, x + 300, y)          # Sine node: sin(2 pi * input / Period), Period 1
    s.set_editor_property('period', 1.0)
    MEL.connect_material_expressions(m, '', s, '')
    a = ex(mat, unreal.MaterialExpressionMultiply, x + 450, y)
    a.set_editor_property('const_b', (1.0 - low) * 0.5)
    MEL.connect_material_expressions(s, '', a, 'A')
    b = ex(mat, unreal.MaterialExpressionAdd, x + 600, y)
    b.set_editor_property('const_b', low + (1.0 - low) * 0.5)
    MEL.connect_material_expressions(a, '', b, 'A')
    return b
try:
    # --- beam ---
    mat, path = new_material('M_Boss_LaserBeam')
    if mat is not None:
        mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
        col = vector(mat, 'BeamColor', (1.0, 0.04, 0.02, 1.0), -900, 0)
        inten = scalar(mat, 'BeamIntensity', 60.0, -900, 120)
        hz = scalar(mat, 'FlickerHz', 9.0, -1100, 260)
        fl = wave(mat, hz, 0.85, -950, 260)
        m1 = mul(mat, col, inten, -600, 40)
        m2 = mul(mat, m1, fl, -400, 80)
        L('beam emissive', MEL.connect_material_property(m2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR))
        MEL.recompile_material(mat)
        L('beam saved', EAL.save_asset(path, only_if_is_dirty=False), 'expressions', MEL.get_num_material_expressions(mat))
    # --- floor warning ---
    mat, path = new_material('M_Boss_LaserWarn')
    if mat is not None:
        mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
        col = vector(mat, 'WarnColor', (1.0, 0.02, 0.01, 1.0), -900, 0)
        inten = scalar(mat, 'WarnIntensity', 2.0, -900, 120)   # 11/20: 8 -> 2 (8 looked orange after tone mapping)
        L('warn emissive', MEL.connect_material_property(mul(mat, col, inten, -600, 40), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR))
        # soft rectangle edge: saturate(min(min(u, 1-u), min(v, 1-v)) * EdgeSharp)
        tc = ex(mat, unreal.MaterialExpressionTextureCoordinate, -1500, 400)
        mu = ex(mat, unreal.MaterialExpressionComponentMask, -1350, 360)
        mu.set_editor_property('r', True); mu.set_editor_property('g', False); mu.set_editor_property('b', False); mu.set_editor_property('a', False)
        MEL.connect_material_expressions(tc, '', mu, '')
        mv = ex(mat, unreal.MaterialExpressionComponentMask, -1350, 460)
        mv.set_editor_property('r', False); mv.set_editor_property('g', True); mv.set_editor_property('b', False); mv.set_editor_property('a', False)
        MEL.connect_material_expressions(tc, '', mv, '')
        ou = ex(mat, unreal.MaterialExpressionOneMinus, -1200, 360); MEL.connect_material_expressions(mu, '', ou, '')
        ov = ex(mat, unreal.MaterialExpressionOneMinus, -1200, 460); MEL.connect_material_expressions(mv, '', ov, '')
        n1 = ex(mat, unreal.MaterialExpressionMin, -1050, 360); MEL.connect_material_expressions(mu, '', n1, 'A'); MEL.connect_material_expressions(ou, '', n1, 'B')
        n2 = ex(mat, unreal.MaterialExpressionMin, -1050, 460); MEL.connect_material_expressions(mv, '', n2, 'A'); MEL.connect_material_expressions(ov, '', n2, 'B')
        n3 = ex(mat, unreal.MaterialExpressionMin, -900, 410); MEL.connect_material_expressions(n1, '', n3, 'A'); MEL.connect_material_expressions(n2, '', n3, 'B')
        sharp = scalar(mat, 'EdgeSharp', 12.0, -900, 520)
        e1 = mul(mat, n3, sharp, -750, 440)
        sat = ex(mat, unreal.MaterialExpressionSaturate, -600, 440); MEL.connect_material_expressions(e1, '', sat, '')
        hz = scalar(mat, 'BlinkHz', 3.0, -1100, 640)
        bl = wave(mat, hz, 0.2, -950, 640)
        op = scalar(mat, 'WarnOpacity', 0.65, -600, 560)
        o1 = mul(mat, sat, bl, -450, 500)
        o2 = mul(mat, o1, op, -300, 520)
        L('warn opacity', MEL.connect_material_property(o2, '', unreal.MaterialProperty.MP_OPACITY))
        MEL.recompile_material(mat)
        L('warn saved', EAL.save_asset(path, only_if_is_dirty=False), 'expressions', MEL.get_num_material_expressions(mat))
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
