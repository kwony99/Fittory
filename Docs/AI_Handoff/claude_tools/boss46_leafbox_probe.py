# boss46_leafbox_probe.py - 4-6 polish: how deep (local Y) must the door leaf box be to take every triangle of the door opening?
# (the 4-6 leaf box |Y| <= 9.6 left the back handle and straps in SM_ExitDoor_Frame -> they float in the open doorway)
# Full source mesh of Industrial_Door_Closed (Geometry Script copy, 285k tris), triangles with all corners in
# |X| <= 47.65, Z -96 .. 80.6 and |Y| <= d for several d; also what SM_ExitDoor_Frame still has inside |X| <= 47.65, Z -96 .. 80.6.
# Read only. Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss46_leafbox_probe.py',encoding='utf-8').read())
# Log 'CLAUDE| LBOX'
import unreal, traceback
def L(*a):
    unreal.log('CLAUDE| LBOX ' + ' '.join(str(x) for x in a))
V = unreal.Vector
try:
    GSA = unreal.GeometryScript_AssetUtils
    GSS = unreal.GeometryScript_MeshSelection
    def full(path):
        sm = unreal.load_asset(path)
        dm = unreal.new_object(unreal.DynamicMesh)
        r = GSA.copy_mesh_from_static_mesh(sm, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
        return r[0] if isinstance(r, tuple) else r
    def count(dm, ymax, zmin=-96.0, zmax=80.6, xmax=47.65):
        bx = unreal.Box()
        bx.set_editor_property('min', V(-xmax, -ymax, zmin))
        bx.set_editor_property('max', V(xmax, ymax, zmax))
        try:
            bx.set_editor_property('is_valid', True)
        except Exception:
            bx.set_editor_property('is_valid', 1)
        r = GSS.select_mesh_elements_in_box(dm, bx, unreal.GeometryScriptMeshSelectionType.TRIANGLES, False, 3)
        sel = r[1] if isinstance(r, tuple) else r
        r = GSS.get_mesh_selection_info(sel)
        return r[1] if isinstance(r, tuple) and len(r) > 1 else r
    src = full('/Game/_Jelly/Props/Industrial_Door_Closed/StaticMeshes/Industrial_Door_Closed.Industrial_Door_Closed')
    L('source tris', src.get_triangle_count() if hasattr(src, 'get_triangle_count') else '?')
    for d in (9.6, 10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0, 13.5, 14.0, 15.0, 20.0):
        L('box |Y| <=', d, 'tris', count(src, d))
    fr = full('/Game/_Jelly/Props/Industrial_Door_Closed/StaticMeshes/SM_ExitDoor_Frame.SM_ExitDoor_Frame')
    for d in (9.6, 11.0, 12.0, 13.0, 14.0, 20.0):
        L('frame left inside opening, |Y| <=', d, 'tris', count(fr, d))
    lf = full('/Game/_Jelly/Props/Industrial_Door_Closed/StaticMeshes/SM_ExitDoor_Leaf.SM_ExitDoor_Leaf')
    L('leaf tris now', count(lf, 20.0))
    L('done')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
