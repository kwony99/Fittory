# boss44_import_tex.py (was b44_import_tex.py) - import the 4-4 pictures + dizzy star material (2026-11-22, HANDOFF.md 14-21). Not during Play. Re-runnable.
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss44_import_tex.py',encoding='utf-8').read())
#   Docs/UI_Source/Boss/textures/T_UI_Item_Gear.png -> /Game/_Jelly/UI/Textures/T_UI_Item_Gear (UI: EditorIcon, UI group, no mips)
#   Docs/UI_Source/Boss/textures/T_FX_DizzyStar.png -> /Game/_Jelly/FX/T_FX_DizzyStar (normal texture with mips)
#   /Game/_Jelly/FX/M_FX_DizzyStar : Unlit, Translucent, two-sided. Emissive = StarTex.rgb * StarGlow (2.0), Opacity = StarTex.a
# Log CLAUDE_B44IT
import unreal, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
SRC = ROOT + 'Docs/UI_Source/Boss/textures/'
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
def L(*a):
    unreal.log('CLAUDE_B44IT ' + ' '.join(str(x) for x in a))
try:
    jobs = [('T_UI_Item_Gear', '/Game/_Jelly/UI/Textures', True), ('T_FX_DizzyStar', '/Game/_Jelly/FX', False)]
    for name, dest, ui in jobs:
        t = unreal.AssetImportTask()
        t.filename = SRC + name + '.png'; t.destination_path = dest; t.destination_name = name
        t.automated = True; t.save = False; t.replace_existing = True
        AT.import_asset_tasks([t])
        tex = unreal.load_asset(dest + '/' + name)
        if ui:
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property('never_stream', True)
        tex.set_editor_property('srgb', True)
        L('tex', name, EAL.save_asset(dest + '/' + name, only_if_is_dirty=False))
    mp = '/Game/_Jelly/FX/M_FX_DizzyStar'
    if not EAL.does_asset_exist(mp):
        mat = AT.create_asset('M_FX_DizzyStar', '/Game/_Jelly/FX', unreal.Material, unreal.MaterialFactoryNew())
        mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
        mat.set_editor_property('two_sided', True)
        ts = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
        ts.set_editor_property('parameter_name', 'StarTex')
        ts.set_editor_property('texture', unreal.load_asset('/Game/_Jelly/FX/T_FX_DizzyStar'))
        gl = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 260)
        gl.set_editor_property('parameter_name', 'StarGlow'); gl.set_editor_property('default_value', 2.0)
        m = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -380, 60)
        MEL.connect_material_expressions(ts, 'RGB', m, 'A'); MEL.connect_material_expressions(gl, '', m, 'B')
        MEL.connect_material_property(m, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.connect_material_property(ts, 'A', unreal.MaterialProperty.MP_OPACITY)
        MEL.recompile_material(mat)
        L('material saved', EAL.save_asset(mp, only_if_is_dirty=False))
    else:
        L('material exists', mp)
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
