# home_nanite_off.py - the 5 home meshes: Nanite off (the editor here draws the coarse Nanite fallback mesh), then save. Log 'CLAUDE| HNO'
import unreal
H = '/Game/_Jelly/Home/'
for n in ['Home_FactoryWall_L', 'Home_Floor', 'Home_Conveyor_Long', 'Home_ControlCabinet', 'Home_WallLamp']:
    p = H + n + '/' + n + '/StaticMeshes/' + n
    sm = unreal.load_asset(p)
    ns = sm.get_editor_property('nanite_settings')
    ns.set_editor_property('enabled', False)
    sm.set_editor_property('nanite_settings', ns)
    ok = unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)
    unreal.log('CLAUDE| HNO %s nanite %s tris %d saved %s' % (n, sm.get_editor_property('nanite_settings').enabled, sm.get_num_triangles(0), ok))
