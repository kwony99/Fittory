# boss46_mesh_check.py - read-only: checks the split exit door meshes (build_boss46.py 'mesh'): vertex ranges, triangles, Nanite, materials.
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss46_mesh_check.py',encoding='utf-8').read())
# Log CLAUDE_B46M. Changes nothing.
import unreal
D = '/Game/_Jelly/Props/Industrial_Door_Closed/StaticMeshes/'
def L(*a):
    unreal.log('CLAUDE_B46M ' + ' '.join(str(x) for x in a))
for nm in ('Industrial_Door_Closed', 'SM_ExitDoor_Leaf', 'SM_ExitDoor_Frame'):
    sm = unreal.load_asset(D + nm)
    if sm is None:
        L(nm, 'missing'); continue
    try:
        nan = sm.get_editor_property('nanite_settings').get_editor_property('enabled')
    except Exception as ex:
        nan = 'ERR %s' % ex
    lo = [1e9] * 3; hi = [-1e9] * 3; nv = 0; out = 0
    for si in range(sm.get_num_sections(0)):
        sec = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 0, si)
        for p in sec[0]:
            nv += 1
            for i, c in enumerate((p.x, p.y, p.z)):
                lo[i] = min(lo[i], c); hi[i] = max(hi[i], c)
            if abs(p.x) > 47.7 or abs(p.y) > 9.65 or p.z < -96.1 or p.z > 80.7:
                out += 1
    L(nm, 'nanite', nan, 'lod0 tris', sm.get_num_triangles(0), 'verts', nv, 'min', [round(v, 2) for v in lo], 'max', [round(v, 2) for v in hi],
      'outside leaf box', out, 'lods', sm.get_num_lods(), 'sections', sm.get_num_sections(0))
