# import_home_ui_assets.py - home UI textures (cut from the 5 mockups) + Noto Sans KR font (2026-11-20, HANDOFF 15)
# Textures: Docs/UI_Source/Home/textures/T_UI_*.png -> /Game/_Jelly/Home/UI/Textures (UI settings: UserInterface2D, NoMipmaps, UI group)
# Fonts:    Docs/UI_Source/Home/fonts/NotoSansKR-<Medium|Bold|Black>-Subset.otf -> FontFace FF_NotoSansKR_<w> + composite Font F_NotoSansKR
#           (typefaces "Medium", "Bold", "Black"; the composite font is written through ToolsetLibrary.set_object_properties because
#            FCompositeFont is not editable from Python)
# Run: py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/import_home_ui_assets.py',encoding='utf-8').read())
#   only one texture again: py P={'only_tex': ['T_UI_Stamp_On'], 'do_font': False}; exec(...)
# Log 'CLAUDE| HUA'. Re-runnable (re-imports textures over the old ones).
import unreal, os, json, traceback
def L(*a):
    unreal.log('CLAUDE| HUA ' + ' '.join(str(x) for x in a))
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')   # e.g. C:/UnrealProjects/Capstone1_Project/
SRC = ROOT + 'Docs/UI_Source/Home/'
UIP = '/Game/_Jelly/Home/UI'
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
try:
    P
except NameError:
    P = {}
P.setdefault('tex_dir', 'textures'); P.setdefault('font_dir', 'fonts'); P.setdefault('do_tex', True); P.setdefault('do_font', True); P.setdefault('only_tex', None)
try:
    if P['do_tex']:
        d = SRC + P['tex_dir'] + '/'
        files = sorted(f for f in os.listdir(d) if f.startswith('T_UI_') and f.lower().endswith('.png') and (not P['only_tex'] or f[:-4] in P['only_tex']))
        tasks = []
        for f in files:
            t = unreal.AssetImportTask()
            t.filename = d + f; t.destination_path = UIP + '/Textures'; t.destination_name = f[:-4]
            t.automated = True; t.save = False; t.replace_existing = True
            tasks.append(t)
        AT.import_asset_tasks(tasks)
        n = 0
        for f in files:
            path = UIP + '/Textures/' + f[:-4]
            tex = unreal.load_asset(path)
            if tex is None:
                L('missing after import', path); continue
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property('never_stream', True)
            tex.set_editor_property('srgb', True)
            EAL.save_asset(path, only_if_is_dirty=False); n += 1
        L('textures', n, '/', len(files))
    if P['do_font']:
        d = SRC + P['font_dir'] + '/'
        faces = {}
        for w in ['Medium', 'Bold', 'Black']:
            t = unreal.AssetImportTask()
            t.filename = d + 'NotoSansKR-%s-Subset.otf' % w; t.destination_path = UIP + '/Fonts'; t.destination_name = 'FF_NotoSansKR_' + w
            t.automated = True; t.save = True; t.replace_existing = True
            AT.import_asset_tasks([t])
            ff = unreal.load_asset(UIP + '/Fonts/FF_NotoSansKR_' + w)
            L('face', w, ff.get_class().get_name() if ff else None)
            faces[w] = ff
        fpath = UIP + '/Fonts/F_NotoSansKR'
        font = unreal.load_asset(fpath) if EAL.does_asset_exist(fpath) else AT.create_asset('F_NotoSansKR', UIP + '/Fonts', unreal.Font, unreal.FontFactory())
        L('font asset', font)
        def entry(w):
            return {'Name': w, 'Font': {'FontFilename': '', 'Hinting': 'Default', 'LoadingPolicy': 'LazyLoad', 'SubFaceIndex': 0,
                                        'FontFaceAsset': faces[w].get_path_name()}}
        cf = {'DefaultTypeface': {'Fonts': [entry('Bold'), entry('Medium'), entry('Black')]}, 'FallbackTypeface': {'Typeface': {'Fonts': []}, 'ScalingFactor': 1.0}, 'SubTypefaces': []}
        ok1 = unreal.ToolsetLibrary.set_object_properties(font, json.dumps({'FontCacheType': 'Runtime'}))
        ok2 = unreal.ToolsetLibrary.set_object_properties(font, json.dumps({'CompositeFont': cf}))
        L('set font props', ok1, ok2)
        L('read back', str(unreal.ToolsetLibrary.get_object_properties(font, ['FontCacheType', 'CompositeFont']))[:900])
        EAL.save_asset(fpath, only_if_is_dirty=False)
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
