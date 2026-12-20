# locker_cam_preview.py - preview candidate locker cameras in L_Home (SceneCapture, nothing is saved; 2026-11-20, HANDOFF 16)
# CANDS = [(tag, x, y, z, pitch, yaw, fov, bunny_yaw), ...] -> Saved/ClaudeSurvey/skins/lockercam/lc_<tag>.png (1672x941)
# Run: py CANDS=[('E',-312.0,163.0,197.9,0,-22.2,55,52)]; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/locker_cam_preview.py',encoding='utf-8').read())
# Candidates come from Docs/UI_Source/Locker/tools/locker_cam_solve.py. Home_Bunny's yaw is put back afterwards. Log 'CLAUDE| LCP'
import unreal, os, math, traceback
def L(*a):
    unreal.log('CLAUDE| LCP ' + ' '.join(str(x) for x in a))
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/skins/lockercam/'
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
try:
    CANDS
except NameError:
    CANDS = []
def find_actor(label):
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    raise RuntimeError('no actor ' + label)
try:
    os.makedirs(OUT, exist_ok=True)
    world = UES.get_editor_world()
    bun = find_actor('Home_Bunny')
    yaw0 = bun.get_actor_rotation().yaw
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1672, 941, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
    c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=bun)
    c.set_editor_property('texture_target', rt)
    c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    c.set_editor_property('capture_every_frame', False)
    c.set_editor_property('always_persist_rendering_state', True)
    for (tag, x, y, z, pitch, yaw, fov, byaw) in CANDS:
        bun.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(byaw)), False)
        c.set_world_location_and_rotation(unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=float(pitch), yaw=float(yaw)), False, True)
        c.set_editor_property('fov_angle', float(fov))
        for k in range(4):
            c.capture_scene()
        unreal.RenderingLibrary.export_render_target(world, rt, OUT, 'lc_%s.png' % tag)
        L('shot', tag)
    c.destroy_component(c)
    bun.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(yaw0)), False)
    L('DONE yaw back', yaw0)
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
