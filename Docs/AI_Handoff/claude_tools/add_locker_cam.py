# add_locker_cam.py - puts the locker camera HomeCamLocker into L_Home (same values as build_home_level.py DEF) and
# gives BP_HomeManager (HomeManager actor) LockerCam + LockerYaw, then saves L_Home (Save Current Level). HANDOFF 16.
# Use this instead of re-running the whole build_home_level.py. Not during Play. Log 'CLAUDE| ALC'
# Run: py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/add_locker_cam.py',encoding='utf-8').read())
import unreal, traceback
def L(*a):
    unreal.log('CLAUDE| ALC ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
DEF = dict(locker_cam=(-312.0, 163.0, 197.9), locker_rot=(0.0, -22.2), locker_fov=55.0, locker_yaw=52.0, save=True)
for k, v in DEF.items():
    P.setdefault(k, v)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
def find(label):
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    return None
try:
    if LES.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    world = UES.get_editor_world()
    if not world.get_path_name().startswith('/Game/_Jelly/Maps/L_Home'):
        raise RuntimeError('open L_Home first: ' + world.get_path_name())
    loc = unreal.Vector(*[float(v) for v in P['locker_cam']])
    rot = unreal.Rotator(roll=0.0, pitch=float(P['locker_rot'][0]), yaw=float(P['locker_rot'][1]))
    lc = find('HomeCamLocker')
    if lc is None:
        lc = EAS.spawn_actor_from_class(unreal.CameraActor, loc, rot)
        lc.set_actor_label('HomeCamLocker'); lc.tags = [unreal.Name('HomeBuild')]; lc.set_folder_path(unreal.Name('Home'))
        L('camera made')
    lc.set_actor_location_and_rotation(loc, rot, False, True)
    cc = lc.get_editor_property('camera_component')
    cc.set_editor_property('field_of_view', float(P['locker_fov'])); cc.set_editor_property('constrain_aspect_ratio', False)
    mg = find('HomeManager')
    if mg is None:
        raise RuntimeError('no HomeManager actor')
    mg.set_editor_property('LockerCam', lc); mg.set_editor_property('LockerYaw', float(P['locker_yaw']))
    bun = find('Home_Bunny')
    mesh = bun.skeletal_mesh_component.get_editor_property('skeletal_mesh_asset')
    L('manager', mg.get_editor_property('LockerCam').get_actor_label(), mg.get_editor_property('LockerYaw'), 'bunny mesh', mesh.get_name() if mesh else None)
    if mesh is None or mesh.get_name() != 'SK_Bunny_V4':
        raise RuntimeError('Home_Bunny should wear SK_Bunny_V4 in the saved level (skin_thumbs.py restores it)')
    if P['save']:
        L('save level', LES.save_current_level())
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
