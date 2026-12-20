# home_bounds_dump.py - read-only: writes the HomeBuild actors of L_Home (label, class, location, rotation, scale, bounds)
# to Saved/ClaudeSurvey/home/level_bounds.json. Log 'CLAUDE| HLB'.
import unreal, json, traceback
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')   # e.g. C:/UnrealProjects/Capstone1_Project/
OUT = ROOT + 'Saved/ClaudeSurvey/home/level_bounds.json'
try:
    rows = []
    for a in EAS.get_all_level_actors():
        if unreal.Name('HomeBuild') not in a.tags:
            continue
        l = a.get_actor_location(); r = a.get_actor_rotation(); s = a.get_actor_scale3d()
        o, e = a.get_actor_bounds(False)
        rows.append({'label': a.get_actor_label(), 'cls': a.get_class().get_name(),
                     'loc': [round(l.x, 1), round(l.y, 1), round(l.z, 1)], 'rot': [round(r.pitch, 2), round(r.yaw, 2), round(r.roll, 2)],
                     'scale': [round(s.x, 3), round(s.y, 3), round(s.z, 3)],
                     'bo': [round(o.x, 1), round(o.y, 1), round(o.z, 1)], 'be': [round(e.x, 1), round(e.y, 1), round(e.z, 1)]})
    json.dump(rows, open(OUT, 'w', encoding='utf-8'), indent=1)
    unreal.log('CLAUDE| HLB actors %d' % len(rows))
except Exception:
    unreal.log('CLAUDE| HLB ERR ' + traceback.format_exc().replace('\n', ' / '))
