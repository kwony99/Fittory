# boss46_gs_probe.py - read-only: lists the Geometry Script Python classes / functions this editor has (for splitting the exit door mesh, 4-6).
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss46_gs_probe.py',encoding='utf-8').read())
# Out: Saved/ClaudeSurvey/b46/gs_probe.json. Log CLAUDE_GSP. Changes nothing.
import unreal, json, os, inspect
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/b46/'
R = {}
want = ('copy_mesh_from_static_mesh', 'create_new_static_mesh_asset_from_mesh', 'select_mesh_elements_in_box', 'delete_selected_triangles_from_mesh',
        'get_section_material_list_from_static_mesh', 'copy_mesh_to_static_mesh', 'get_mesh_selection_info', 'invert_mesh_selection',
        'select_all', 'combine_mesh_selections', 'get_bounding_box', 'get_num_triangle_ids', 'translate_mesh', 'set_mesh_triangle_material_id')
try:
    names = [n for n in dir(unreal) if n.startswith('GeometryScript')]
    R['n'] = len(names)
    R['libs'] = {}
    for n in names:
        c = getattr(unreal, n)
        try:
            ms = [m for m in dir(c) if not m.startswith('_') and m.islower() and callable(getattr(c, m, None))]
        except Exception:
            continue
        hit = [m for m in ms if m in want]
        if hit:
            R['libs'][n] = {'hit': hit, 'doc': {m: (getattr(c, m).__doc__ or '')[:700] for m in hit}}
    R['dynamic_mesh'] = hasattr(unreal, 'DynamicMesh')
    for s in ('GeometryScriptCopyMeshFromAssetOptions', 'GeometryScriptMeshReadLOD', 'GeometryScriptCreateNewStaticMeshAssetOptions', 'GeometryScriptMeshSelection',
              'GeometryScriptMeshSelectionType', 'GeometryScriptOutcomePins'):
        o = getattr(unreal, s, None)
        R[s] = None if o is None else [m for m in dir(o) if not m.startswith('_')][:60]
    json.dump(R, open(OUT + 'gs_probe.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    unreal.log('CLAUDE_GSP DONE libs ' + ', '.join(sorted(R['libs'].keys())))
except Exception as ex:
    import traceback
    unreal.log('CLAUDE_GSP ERR ' + traceback.format_exc().replace('\n', ' / '))
