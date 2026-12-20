# move_cam_boss.py - move the boss camera closer/lower in the editor level (2026-11-18, HANDOFF.md 14-15)
# Applied on 11/18 (running it again sets the same values). The level becomes dirty -> the user saves with Ctrl+S
# (Save Current Level only). Not while PIE runs. Editor python:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/move_cam_boss.py',encoding='utf-8').read())
# Old: (49250, 0, 900) pitch -11.  New: (49850, 110, 620) pitch -2.9, yaw 0  (PIE candidate "E2")
import unreal, json
OUT = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/move_cam_boss.json'
res = {}
try:
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    w = ues.get_editor_world()
    res['world'] = w.get_name()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cams = [a for a in eas.get_all_level_actors() if a.get_actor_label() == 'Cam_Boss']
    res['found'] = len(cams)
    if len(cams) == 1:
        c = cams[0]
        l, r = c.get_actor_location(), c.get_actor_rotation()
        res['before'] = [l.x, l.y, l.z, r.pitch, r.yaw, r.roll]
        res['name'] = c.get_name()
        res['folder'] = str(c.get_folder_path())
        with unreal.ScopedEditorTransaction('Move Cam_Boss closer'):
            c.modify()
            c.set_actor_location_and_rotation(unreal.Vector(49850.0, 110.0, 620.0), unreal.Rotator(roll=0.0, pitch=-2.9, yaw=0.0), False, True)
        l, r = c.get_actor_location(), c.get_actor_rotation()
        res['after'] = [l.x, l.y, l.z, r.pitch, r.yaw, r.roll]
        cc = c.get_editor_property('camera_component')
        res['fov'] = cc.get_editor_property('field_of_view')
        res['pkg'] = c.get_package().get_name()
except Exception as e:
    import traceback
    res['ERR'] = traceback.format_exc()
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
unreal.log('CLAUDE| MCB ' + json.dumps(res, ensure_ascii=False))
