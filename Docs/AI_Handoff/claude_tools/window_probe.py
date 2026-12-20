# window_probe.py - read only: geometry of the boss room left-wall window (12/06, HANDOFF 33). Log 'CLAUDE| WIN'
#  writes Saved/ClaudeSurvey/window/geo.json: for each actor of interest = label, mesh, transform, bounds, world triangles
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/window/'
os.makedirs(OUTD, exist_ok=True)
def L(*a):
    unreal.log('CLAUDE| WIN ' + ' '.join(str(x) for x in a))
WANT = ['Arena_WallL_Window', 'Arena_WindowFrame', 'Boolean17', 'Wall_Recess_Frame5', 'Arena_WallL_B', 'Arena_SteelL_1', 'Arena_SteelL_2']
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running')
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    out = {'world': world.get_name(), 'actors': []}
    for a in acts:
        lab = a.get_actor_label()
        if lab not in WANT:
            continue
        t = a.get_actor_transform()
        o, e = a.get_actor_bounds(False)
        rec = {'label': lab, 'loc': [t.translation.x, t.translation.y, t.translation.z],
               'rot': [t.rotation.rotator().roll, t.rotation.rotator().pitch, t.rotation.rotator().yaw],
               'scale': [t.scale3d.x, t.scale3d.y, t.scale3d.z], 'bo': [o.x, o.y, o.z], 'be': [e.x, e.y, e.z], 'meshes': []}
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            sm = c.static_mesh
            if sm is None:
                continue
            ct = c.get_world_transform()
            m = {'comp': c.get_name(), 'mesh': sm.get_path_name(), 'nanite': False, 'tris': []}
            try:
                m['nanite'] = bool(sm.get_editor_property('nanite_settings').enabled)
            except Exception:
                pass
            ns = sm.get_num_sections(0)
            for s in range(ns):
                try:
                    r = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 0, s)
                    verts, tris = r[0], r[1]
                except Exception as ex:
                    m['err'] = str(ex)[:120]
                    continue
                W = [ct.transform_location(v) for v in verts]
                W = [[round(p.x, 1), round(p.y, 1), round(p.z, 1)] for p in W]
                for i in range(0, len(tris), 3):
                    m['tris'].append([W[tris[i]], W[tris[i + 1]], W[tris[i + 2]]])
            m['ntris'] = len(m['tris'])
            rec['meshes'].append(m)
            L(lab, sm.get_name(), 'sections', ns, 'tris', m['ntris'], m.get('err', ''))
        out['actors'].append(rec)
    json.dump(out, open(OUTD + 'geo.json', 'w'), separators=(',', ':'))
    L('done', len(out['actors']))
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
