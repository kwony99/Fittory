# make_drone_eye_material.py - drone body material with glowing red eyes (2026-11-17, HANDOFF.md 14-11)
# Record: already applied (stops if /Game/_Jelly/FX/M_Drone_EyeGlow exists). BP_Drone makes a MID of it on Body and drives EyeGlow.
# Copy of /Game/_SourceArt/Drone/Material + emissive = saturate((R - max(G,B) - 0.42) * 8) * EyeGlow * EyeIntensity * EyeColor
# EyeGlow default 0 -> looks exactly like before until BP_Drone raises it.
import unreal, traceback
SRC = '/Game/_SourceArt/Drone/Material'
DST = '/Game/_Jelly/FX/M_Drone_EyeGlow'
def L(*a):
    unreal.log('CLAUDE| EYE ' + ' '.join(str(x) for x in a))
try:
    EAL = unreal.EditorAssetLibrary
    MEL = unreal.MaterialEditingLibrary
    if EAL.does_asset_exist(DST):
        raise RuntimeError('already exists: ' + DST)
    mat = EAL.duplicate_asset(SRC, DST)
    L('dup', mat)
    tex = MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_BASE_COLOR)
    L('basecolor node', tex.get_name() if tex else None)
    def ex(cls, x, y):
        return MEL.create_material_expression(mat, cls, x, y)
    mx = ex(unreal.MaterialExpressionMax, -700, 500)
    MEL.connect_material_expressions(tex, 'G', mx, 'A')
    MEL.connect_material_expressions(tex, 'B', mx, 'B')
    redness = ex(unreal.MaterialExpressionSubtract, -520, 460)
    MEL.connect_material_expressions(tex, 'R', redness, 'A')
    MEL.connect_material_expressions(mx, '', redness, 'B')
    shift = ex(unreal.MaterialExpressionSubtract, -360, 460)
    shift.set_editor_property('const_b', 0.42)
    MEL.connect_material_expressions(redness, '', shift, 'A')
    gain = ex(unreal.MaterialExpressionMultiply, -220, 460)
    gain.set_editor_property('const_b', 8.0)
    MEL.connect_material_expressions(shift, '', gain, 'A')
    sat = ex(unreal.MaterialExpressionSaturate, -80, 460)
    MEL.connect_material_expressions(gain, '', sat, '')
    glow = ex(unreal.MaterialExpressionScalarParameter, -80, 560)
    glow.set_editor_property('parameter_name', 'EyeGlow')
    glow.set_editor_property('default_value', 0.0)
    inten = ex(unreal.MaterialExpressionScalarParameter, -80, 640)
    inten.set_editor_property('parameter_name', 'EyeIntensity')
    inten.set_editor_property('default_value', 40.0)
    col = ex(unreal.MaterialExpressionVectorParameter, -80, 720)
    col.set_editor_property('parameter_name', 'EyeColor')
    col.set_editor_property('default_value', unreal.LinearColor(1.0, 0.05, 0.02, 1.0))
    m1 = ex(unreal.MaterialExpressionMultiply, 100, 480)
    MEL.connect_material_expressions(sat, '', m1, 'A')
    MEL.connect_material_expressions(glow, '', m1, 'B')
    m2 = ex(unreal.MaterialExpressionMultiply, 240, 520)
    MEL.connect_material_expressions(m1, '', m2, 'A')
    MEL.connect_material_expressions(inten, '', m2, 'B')
    m3 = ex(unreal.MaterialExpressionMultiply, 380, 560)
    MEL.connect_material_expressions(m2, '', m3, 'A')
    MEL.connect_material_expressions(col, '', m3, 'B')
    ok = MEL.connect_material_property(m3, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    L('emissive connected', ok)
    MEL.recompile_material(mat)
    saved = EAL.save_asset(DST, only_if_is_dirty=False)
    L('DONE saved', saved, 'expressions', MEL.get_num_material_expressions(mat))
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
