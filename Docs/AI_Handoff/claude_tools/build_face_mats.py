# build_face_mats.py - happy face for the victory anim (HANDOFF 26, 12/03). The modeler's guide: material scalar FaceBlend
# (0 = Head_Color, 1 = Head_Color_Happy), driven by the anim curve FaceBlend (Material flag, build_victory.py).
# Steps (STEPS on the py line, default all):
#   'tex'   Saved/BunnyEx/Head_Color_Happy.png -> /Game/_SourceArt/bunny_v3/Head_Color_Happy (same settings as Head_Color)
#   'head'  Head_Mat, Hair_Mat (V3 / V4 bunny): BaseColor <- Lerp(A = their own head picture, B = FaceHappy, Alpha = FaceBlend 0)
#   'skin'  M_Skin_Tex (skins): static switch UseFace (default False = BaseTex as before; True = BaseTex + FaceBlend x (FaceHappy - FaceDefault))
#           + Used with Skeletal Mesh on, then UseFace = True on the 10 head / hair MIs (MI_<Skin>_Head / _Hair).
#           The skin head pictures are pixel-identical to Head_Color where the happy face differs (checked 12/03), so the
#           difference (FaceHappy - FaceDefault) is only the face and adds the same smile to every skin.
#   'check' read-only
# Run in the editor, not in Play:
#   py STEPS=['tex','head','skin','check']; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_face_mats.py',encoding='utf-8').read())
# Result: Saved/ClaudeSurvey/vic/build_face_mats.json, log 'CLAUDE| BFACE'
import unreal, os, json, traceback
try:
    STEPS
except NameError:
    STEPS = ['tex', 'head', 'skin', 'check']
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/').rstrip('/')
PNG = ROOT + '/Saved/BunnyEx/Head_Color_Happy.png'
D_V3 = '/Game/_SourceArt/bunny_v3'
HAPPY = D_V3 + '/Head_Color_Happy'
DEFAULT = D_V3 + '/Head_Color'
HEAD_MATS = [D_V3 + '/Head_Mat', D_V3 + '/Hair_Mat']
SKIN = '/Game/_Jelly/Skins/Materials/M_Skin_Tex'
SKINS = ['Cook', 'Explorer', 'Police', 'Sailor', 'Winter']
SKIN_MIS = ['/Game/_Jelly/Skins/%s/MI_%s_%s' % (s, s, p) for s in SKINS for p in ('Head', 'Hair')]
PARAM = 'FaceBlend'
OUTJ = ROOT + '/Saved/ClaudeSurvey/vic/build_face_mats.json'
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BFACE ' + s)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
TEXSET = ['srgb', 'compression_settings', 'lod_group', 'mip_gen_settings', 'filter', 'address_x', 'address_y', 'never_stream']

def dirty():
    out = []
    for fn in ('get_dirty_content_packages', 'get_dirty_map_packages'):
        out += [p.get_name() for p in getattr(unreal.EditorLoadingAndSavingUtils, fn)()]
    return out

def step_tex():
    if EAL.does_asset_exist(HAPPY):
        L('tex skipped (exists)')
    else:
        if not os.path.exists(PNG):
            raise RuntimeError('missing ' + PNG)
        t = unreal.AssetImportTask()
        t.set_editor_property('filename', PNG)
        t.set_editor_property('destination_path', D_V3)
        t.set_editor_property('destination_name', 'Head_Color_Happy')
        t.set_editor_property('automated', True)
        t.set_editor_property('replace_existing', False)
        t.set_editor_property('save', False)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        L('imported', [str(p) for p in t.get_editor_property('imported_object_paths')])
    tex = unreal.load_asset(HAPPY)
    ref = unreal.load_asset(DEFAULT)
    if tex is None or ref is None:
        raise RuntimeError('texture missing')
    for k in TEXSET:
        try:
            tex.set_editor_property(k, ref.get_editor_property(k))
        except Exception as e:
            L('tex prop', k, 'skip', str(e)[:60])
    EAL.save_asset(HAPPY, only_if_is_dirty=False)
    L('tex', {k: str(tex.get_editor_property(k)) for k in ('srgb', 'compression_settings', 'lod_group')})

def node(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)

def tex_param(mat, name, tex_path, x, y):
    n = node(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    n.set_editor_property('parameter_name', name)
    n.set_editor_property('texture', unreal.load_asset(tex_path))
    n.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    return n

def face_param(mat, x, y):
    n = node(mat, unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property('parameter_name', PARAM)
    n.set_editor_property('default_value', 0.0)
    for k, v in (('slider_min', 0.0), ('slider_max', 1.0)):
        try:
            n.set_editor_property(k, v)
        except Exception:
            pass
    return n

def link(a, ao, b, bi):
    ok = MEL.connect_material_expressions(a, ao, b, bi)
    if not ok:
        raise RuntimeError('connect failed %s.%s -> %s.%s' % (a.get_name(), ao, b.get_name(), bi))

def step_head():
    for path in HEAD_MATS:
        mat = unreal.load_asset(path)
        if PARAM in [str(x) for x in MEL.get_scalar_parameter_names(mat)]:
            L('head skipped (FaceBlend exists)', path)
            continue
        base = MEL.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
        out = str(MEL.get_material_property_input_node_output_name(mat, MP.MP_BASE_COLOR))
        if not isinstance(base, unreal.MaterialExpressionTextureSample):
            raise RuntimeError('%s base color is not a texture sample: %s' % (path, base))
        base.set_editor_property('material_expression_editor_x', -700)
        base.set_editor_property('material_expression_editor_y', -200)
        happy = tex_param(mat, 'FaceHappy', HAPPY, -700, 80)
        fb = face_param(mat, -700, 360)
        lerp = node(mat, unreal.MaterialExpressionLinearInterpolate, -300, -60)
        link(base, out or 'RGB', lerp, 'A')
        link(happy, 'RGB', lerp, 'B')
        link(fb, '', lerp, 'Alpha')
        if not MEL.connect_material_property(lerp, '', MP.MP_BASE_COLOR):
            raise RuntimeError('base color connect failed ' + path)
        MEL.recompile_material(mat)
        EAL.save_asset(path, only_if_is_dirty=False)
        L('head done', path, 'base out', out)

def step_skin():
    mat = unreal.load_asset(SKIN)
    if 'UseFace' in [str(x) for x in MEL.get_static_switch_parameter_names(mat)]:
        L('skin material skipped (UseFace exists)')
    else:
        base = MEL.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
        out = str(MEL.get_material_property_input_node_output_name(mat, MP.MP_BASE_COLOR)) or 'RGB'
        fd = tex_param(mat, 'FaceDefault', DEFAULT, -1400, -700)
        fh = tex_param(mat, 'FaceHappy', HAPPY, -1400, -420)
        fb = face_param(mat, -1000, -760)
        sub = node(mat, unreal.MaterialExpressionSubtract, -1000, -560)
        mul = node(mat, unreal.MaterialExpressionMultiply, -800, -620)
        add = node(mat, unreal.MaterialExpressionAdd, -450, -420)
        sw = node(mat, unreal.MaterialExpressionStaticSwitchParameter, -250, -280)
        sw.set_editor_property('parameter_name', 'UseFace')
        sw.set_editor_property('default_value', False)
        link(fh, 'RGB', sub, 'A')
        link(fd, 'RGB', sub, 'B')
        link(sub, '', mul, 'A')
        link(fb, '', mul, 'B')
        link(base, out, add, 'A')
        link(mul, '', add, 'B')
        link(add, '', sw, 'True')
        link(base, out, sw, 'False')
        if not MEL.connect_material_property(sw, '', MP.MP_BASE_COLOR):
            raise RuntimeError('skin base color connect failed')
        mat.set_editor_property('used_with_skeletal_mesh', True)
        MEL.recompile_material(mat)
        EAL.save_asset(SKIN, only_if_is_dirty=False)
        L('skin material done', 'base out', out)
    for p in SKIN_MIS:
        mi = unreal.load_asset(p)
        if mi is None:
            raise RuntimeError('missing ' + p)
        MEL.set_material_instance_static_switch_parameter_value(mi, 'UseFace', True)
        MEL.update_material_instance(mi)
        EAL.save_asset(p, only_if_is_dirty=False)
    L('skin MIs UseFace on', len(SKIN_MIS))

def step_check():
    C = {}
    tex = unreal.load_asset(HAPPY)
    ref = unreal.load_asset(DEFAULT)
    C['tex'] = {'exists': tex is not None}
    if tex is not None:
        C['tex']['same_settings'] = {k: str(tex.get_editor_property(k)) == str(ref.get_editor_property(k)) for k in ('srgb', 'compression_settings', 'lod_group', 'mip_gen_settings')}
    for path in HEAD_MATS:
        mat = unreal.load_asset(path)
        b = MEL.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
        C[path.split('/')[-1]] = {'scalars': [str(x) for x in MEL.get_scalar_parameter_names(mat)],
                                  'base_node': b.get_class().get_name() if b else None,
                                  'textures': [t.get_name() for t in MEL.get_used_textures(mat)]}
    mat = unreal.load_asset(SKIN)
    b = MEL.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
    C['M_Skin_Tex'] = {'switches': [str(x) for x in MEL.get_static_switch_parameter_names(mat)],
                       'scalars': [str(x) for x in MEL.get_scalar_parameter_names(mat)],
                       'base_node': b.get_class().get_name() if b else None,
                       'skeletal': bool(mat.get_editor_property('used_with_skeletal_mesh'))}
    on, off = [], []
    for p in [str(x).split('.')[0] for x in EAL.find_package_referencers_for_asset(SKIN, False)]:
        mi = unreal.load_asset(p)
        if not isinstance(mi, unreal.MaterialInstanceConstant):
            continue
        try:
            v = MEL.get_material_instance_static_switch_parameter_value(mi, 'UseFace')
        except Exception:
            v = None
        (on if v else off).append(p.split('/')[-1])
    C['mi_on'] = sorted(on)
    C['mi_off'] = sorted(off)
    C['mi_on_ok'] = sorted(on) == sorted(p.split('/')[-1] for p in SKIN_MIS)
    C['dirty'] = dirty()
    R['check'] = C
    L('check', json.dumps(C, ensure_ascii=False))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    L('steps', STEPS)
    for s, fn in [('tex', step_tex), ('head', step_head), ('skin', step_skin), ('check', step_check)]:
        if s in STEPS:
            fn()
    L('DONE', 'errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
