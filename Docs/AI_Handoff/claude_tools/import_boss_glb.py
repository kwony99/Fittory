# import_boss_glb.py - import the 6 boss battle GLBs (made by Docs/UI_Source/Boss/tools/boss_glb_prep.py, 2026-12-06, HANDOFF 32)
# from Saved/BossAssets/glb_v1/ into /Game/_Jelly/Props/BossBattle/<name>/ (one folder each: glTF names every material /
# texture material_0 / texture_0). Not during Play. Log 'CLAUDE| BIMP' (+ the bounds of each new static mesh, to check the axes)
import unreal, time, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
SRC = ROOT + 'Saved/BossAssets/glb_v1/'
DST = '/Game/_Jelly/Props/BossBattle'
try:
    NAMES
except NameError:
    NAMES = ['BossWall', 'BossWall_Leaf', 'BossWall_Louver', 'BossDeck_1', 'BossDeck_2', 'BossGuardrail']
def L(*a):
    unreal.log('CLAUDE| BIMP ' + ' '.join(str(x) for x in a))
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running')
    t0 = time.time()
    tasks = []
    for n in NAMES:
        t = unreal.AssetImportTask()
        t.filename = SRC + n + '.glb'
        t.destination_path = DST + '/' + n
        if '//' in t.destination_path:
            raise RuntimeError('bad path')
        t.automated = True
        t.save = True
        t.replace_existing = True
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for n, t in zip(NAMES, tasks):
        L('task', n, [str(p) for p in t.imported_object_paths][:12])
    for n in NAMES:
        for p in unreal.EditorAssetLibrary.list_assets(DST + '/' + n, recursive=True, include_folder=False):
            a = unreal.EditorAssetLibrary.find_asset_data(p)
            cls = str(a.asset_class_path.asset_name)
            extra = ''
            if cls == 'StaticMesh':
                m = unreal.load_asset(p)
                b = m.get_bounding_box()
                extra = 'min %s max %s nanite %s' % (b.min, b.max, m.get_editor_property('nanite_settings').enabled)
            L('asset', n, str(p), cls, extra)
    L('DONE', round(time.time() - t0, 1), 's')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
