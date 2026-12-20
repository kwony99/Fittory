# place_boss_arena.py - place BP_BossArena in L_MainStage, link Cam_Boss, turn off Cam_Boss aspect lock (2026-11-17, HANDOFF.md 14-11)
# Record: already applied. If BP_BossArena is already in the level it keeps its place and only sets BossCam / folder again.
# One editor transaction (Ctrl+Z undoes it). The user saves the level with Ctrl+S afterwards.
import unreal, traceback
def L(*a):
    unreal.log('CLAUDE| PA ' + ' '.join(str(x) for x in a))
try:
    UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = UES.get_editor_world()
    L('world', world.get_name())
    if world.get_name() != 'L_MainStage':
        raise RuntimeError('not L_MainStage: ' + world.get_name())
    cls = unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
    cam = None
    arena = None
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == 'Cam_Boss':
            cam = a
        if a.get_class() == cls:
            arena = a
    L('cam', cam, 'existing arena', arena)
    if cam is None:
        raise RuntimeError('Cam_Boss not found')
    GU = unreal.ActorGroupingUtils.get()
    was = GU.is_grouping_active()
    GU.set_grouping_active(False)
    try:
        with unreal.ScopedEditorTransaction('Claude: place BP_BossArena') as tr:
            if arena is None:
                arena = EAS.spawn_actor_from_class(cls, unreal.Vector(50650.0, 0.0, 360.0), unreal.Rotator(0.0, 0.0, 0.0))
                arena.set_actor_label('BP_BossArena')
            arena.modify()
            arena.set_folder_path('BossArena')
            arena.set_editor_property('BossCam', cam)
            cc = cam.get_component_by_class(unreal.CameraComponent)
            cc.modify()
            cc.set_editor_property('constrain_aspect_ratio', False)
    finally:
        GU.set_grouping_active(was)
    L('arena', arena.get_actor_label(), arena.get_name(), 'loc', arena.get_actor_location(), 'folder', arena.get_folder_path(),
      'BossCam', arena.get_editor_property('BossCam'), 'cam constrain', cam.get_component_by_class(unreal.CameraComponent).get_editor_property('constrain_aspect_ratio'))
    L('DONE')
except Exception:
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
