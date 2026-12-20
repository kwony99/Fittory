# import_home_glb.py - import the 5 home GLBs (textures already shrunk, pivot at bottom centre, floor made flat)
# from Saved/HomeAssets/glb_v1 into /Game/_Jelly/Home/<name>/ (one folder each, so material/texture names do not clash)
# Log 'CLAUDE| HIMP'. Not during Play. The GLBs are not in git (47 MB): make them from the modeler's files with
# Docs/UI_Source/Home/tools/glb_shrink.py (wall/floor 4096 2048 2048, floor + 'flat'; others 2048 1024 1024), put them in
# Saved/HomeAssets/glb_v1/, then run this and home_nanite_off.py.
import unreal, time
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')   # e.g. C:/UnrealProjects/Capstone1_Project/
SRC = ROOT + 'Saved/HomeAssets/glb_v1/'
DST = '/Game/_Jelly/Home'
NAMES = ['Home_FactoryWall_L', 'Home_Floor', 'Home_Conveyor_Long', 'Home_ControlCabinet', 'Home_WallLamp']
def L(*a):
    unreal.log('CLAUDE| HIMP ' + ' '.join(str(x) for x in a))
t0 = time.time()
tasks = []
for n in NAMES:
    t = unreal.AssetImportTask()
    t.filename = SRC + n + '.glb'
    t.destination_path = DST + '/' + n
    t.automated = True
    t.save = True
    t.replace_existing = True
    tasks.append(t)
try:
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
except Exception as e:
    L('import error', e)
for n, t in zip(NAMES, tasks):
    L('task', n, [str(p) for p in t.imported_object_paths][:12])
for n in NAMES:
    for p in unreal.EditorAssetLibrary.list_assets(DST + '/' + n, recursive=True, include_folder=False):
        a = unreal.EditorAssetLibrary.find_asset_data(p)
        L('asset', n, str(p), str(a.asset_class_path.asset_name))
L('DONE', round(time.time() - t0, 1), 's')
