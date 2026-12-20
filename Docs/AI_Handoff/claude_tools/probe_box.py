# probe_box.py - list actors whose bounds overlap a box (read only). Set BOX = [x0,y0,z0,x1,y1,z1] before exec. (2026-11-17)
import unreal, json, traceback
OUT = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/probe_box.json'
R = {'box': None, 'actors': []}
try:
    B = globals().get('BOX', [51400, -4000, 600, 52500, -1300, 1600])
    R['box'] = B
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        try:
            o, e = a.get_actor_bounds(False)
        except Exception:
            continue
        mn = [o.x - e.x, o.y - e.y, o.z - e.z]
        mx = [o.x + e.x, o.y + e.y, o.z + e.z]
        if mx[0] < B[0] or mn[0] > B[3] or mx[1] < B[1] or mn[1] > B[4] or mx[2] < B[2] or mn[2] > B[5]:
            continue
        meshes = []
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            sm = c.get_editor_property('static_mesh')
            if sm:
                meshes.append(sm.get_name())
        l = a.get_actor_location()
        r = a.get_actor_rotation()
        s = a.get_actor_scale3d()
        R['actors'].append({'label': a.get_actor_label(), 'name': a.get_name(), 'class': a.get_class().get_name(),
                            'loc': [round(l.x, 1), round(l.y, 1), round(l.z, 1)], 'rot': [round(r.yaw, 1), round(r.pitch, 1), round(r.roll, 1)],
                            'scale': [round(s.x, 2), round(s.y, 2), round(s.z, 2)], 'bmin': [round(v, 1) for v in mn], 'bmax': [round(v, 1) for v in mx],
                            'meshes': meshes[:4], 'folder': str(a.get_folder_path())})
except Exception:
    R['err'] = traceback.format_exc()
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
unreal.log('CLAUDE| PB done n=%d %s' % (len(R['actors']), 'ERR' if 'err' in R else 'ok'))
