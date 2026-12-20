# gauge_key_fix.py - the wind gauge key picture was cut too tight (top 9 px, right 7 px, bottom 3 px missing, 12/03, HANDOFF 27)
# The new cut (Docs/UI_Source/GameHUD/tools/make_gamehud_tex.py box (40, 14, 146, 110)) -> textures/T_GH_Gauge_Key.png 97 x 87.
# Editor Python, not in Play:
#   py GK='check'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/gauge_key_fix.py',encoding='utf-8').read())
#   GK='check' : read-only (texture size, KeyImage brush size + overlay padding)
#   GK='apply' : reimport the PNG into /Game/_Jelly/UI/Textures/GameHUD/T_GH_Gauge_Key (texture settings kept),
#                WBP_WindGauge KeyImage brush 97 x 87, padding (37, 16) (= the old picture's place - 8 / - 3 like before), compile + save
# Log 'CLAUDE| GK'
import unreal, json
ROOT = 'C:/UnrealProjects/Capstone1_Project/'
PNG = ROOT + 'Docs/UI_Source/GameHUD/textures/T_GH_Gauge_Key.png'
TEX = '/Game/_Jelly/UI/Textures/GameHUD/T_GH_Gauge_Key'
WBP = '/Game/_Jelly/UI/WBP_WindGauge'
SIZE = (97.0, 87.0)
PAD = (37.0, 16.0)
EAL = unreal.EditorAssetLibrary
UMG = unreal.get_default_object(unreal.UMGToolSet)
SET = ['srgb', 'compression_settings', 'lod_group', 'mip_gen_settings', 'filter', 'never_stream', 'address_x', 'address_y']
try:
    GK
except NameError:
    GK = 'check'
def L(*a):
    unreal.log('CLAUDE| GK ' + ' '.join(str(x) for x in a))
def key_widget(wbp):
    res = UMG.call_method('GetWidgets', (wbp,))
    for info in res.get_editor_property('widgets'):
        w = info.get_editor_property('widget')
        if isinstance(w, str):
            w = unreal.find_object(None, w.split("'")[1] if "'" in w else w)
        if w is not None and w.get_name() == 'KeyImage':
            return w
    return None
def state():
    t = unreal.load_asset(TEX)
    wbp = unreal.load_asset(WBP)
    k = key_widget(wbp)
    br = k.get_editor_property('brush')
    sz = br.get_editor_property('image_size')
    pad = k.get_editor_property('slot').get_editor_property('padding')
    src = t.get_editor_property('asset_import_data').extract_filenames() if t.get_editor_property('asset_import_data') else []
    return {'tex_size': [t.blueprint_get_size_x(), t.blueprint_get_size_y()], 'tex_src': [str(x) for x in src],
            'tex': {k2: str(t.get_editor_property(k2)) for k2 in ('srgb', 'compression_settings', 'lod_group', 'mip_gen_settings')},
            'brush_tex': br.get_editor_property('resource_object').get_name() if br.get_editor_property('resource_object') else None,
            'brush_size': sz.export_text(), 'pad': [pad.left, pad.top, pad.right, pad.bottom]}
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    L('Play is running - stop it first')
elif GK == 'check':
    L('check', json.dumps(state(), ensure_ascii=False))
elif GK == 'apply':
    L('before', json.dumps(state(), ensure_ascii=False))
    t = unreal.load_asset(TEX)
    keep = {}
    for k2 in SET:
        try:
            keep[k2] = t.get_editor_property(k2)
        except Exception:
            pass
    task = unreal.AssetImportTask()
    task.set_editor_property('filename', PNG)
    task.set_editor_property('destination_path', TEX.rsplit('/', 1)[0])
    task.set_editor_property('destination_name', 'T_GH_Gauge_Key')
    task.set_editor_property('automated', True)
    task.set_editor_property('replace_existing', True)
    task.set_editor_property('save', False)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    t = unreal.load_asset(TEX)
    for k2, v in keep.items():
        try:
            t.set_editor_property(k2, v)
        except Exception as e:
            L('keep', k2, 'failed', e)
    EAL.save_asset(TEX, only_if_is_dirty=False)
    wbp = unreal.load_asset(WBP)
    k = key_widget(wbp)
    br = k.get_editor_property('brush')
    br.set_editor_property('resource_object', t)
    v = unreal.DeprecateSlateVector2D()
    v.import_text('(X=%f,Y=%f)' % SIZE)
    br.set_editor_property('image_size', v)
    k.set_editor_property('brush', br)
    k.get_editor_property('slot').set_editor_property('padding', unreal.Margin(PAD[0], PAD[1], 0, 0))
    ok = UMG.call_method('CompileWidgetBlueprint', (wbp,))
    st = str(wbp.get_editor_property('status'))
    L('compile', ok, st)
    if 'ERROR' in st.upper():
        L('not saved - compile error')
    else:
        EAL.save_asset(WBP, only_if_is_dirty=False)
        L('after', json.dumps(state(), ensure_ascii=False))
