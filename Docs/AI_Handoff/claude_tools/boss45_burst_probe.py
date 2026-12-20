# boss45_burst_probe.py - why is the punch hit burst not seen? (2026-11-22, HANDOFF.md 14-23). Not during Play.
# Puts 2 temporary planes with M_FX_HitBurst at the level drone (BP_Drone at its home spot):
#   A = where PunchHit puts it now (drone + (-95, -150, -45))  -> inside the drone body
#   B = in front of the drone face (drone + (-230, +150, -45)) -> outside the body
# and takes a SceneCapture picture from where Cam_Boss sees the stunned drone (drone + (-1250, 110, 60)), then deletes the planes.
# If A is missing and B is seen, the drone body hides the burst (the depth test is not really off) -> put the burst in front of the face.
# Also logs the shader statistics of M_FX_HitBurst and M_FX_DizzyStar (0 instructions = the material did not compile).
# Out: Saved/ClaudeSurvey/b45/probe/burst_probe_ldr.png + burst_probe.json. Log CLAUDE_B45BP. Nothing is saved (the level shows as modified).
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss45_burst_probe.py',encoding='utf-8').read())
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/b45/probe/'
os.makedirs(OUT, exist_ok=True)
R = {}
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MEL = unreal.MaterialEditingLibrary
tmp = []
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def stats(path):
    m = unreal.load_asset(path)
    s = MEL.get_statistics(m)
    out = {}
    for k in ('num_vertex_shader_instructions', 'num_pixel_shader_instructions', 'num_samplers'):
        try:
            out[k] = s.get_editor_property(k)
        except Exception as ex:
            out[k] = str(ex)[:60]
    for k in ('blend_mode', 'disable_depth_test', 'translucency_pass', 'two_sided'):
        try:
            out[k] = str(m.get_editor_property(k))
        except Exception as ex:
            out[k] = str(ex)[:60]
    return out
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    R['mat_hitburst'] = stats('/Game/_Jelly/FX/M_FX_HitBurst')
    R['mat_star'] = stats('/Game/_Jelly/FX/M_FX_DizzyStar')
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    cls = unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_Drone.BP_Drone_C')
    d0 = unreal.GameplayStatics.get_all_actors_of_class(w, cls)[0]
    dl = d0.get_actor_location()
    R['drone'] = v3(dl)
    mat = unreal.load_asset('/Game/_Jelly/FX/M_FX_HitBurst')
    plane = unreal.load_asset('/Engine/BasicShapes/Plane.Plane')
    spots = {'A_inside': unreal.Vector(-95.0, -150.0, -45.0), 'B_front': unreal.Vector(-230.0, 150.0, -45.0)}
    planes = []
    for nm, off in spots.items():
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, dl + off, unreal.Rotator(roll=0.0, pitch=90.0, yaw=0.0))
        tmp.append(a); planes.append(a)
        smc = a.static_mesh_component
        smc.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
        smc.set_static_mesh(plane)
        smc.set_material(0, mat)
        smc.set_editor_property('cast_shadow', False)
        a.set_actor_scale3d(unreal.Vector(1.2, 1.2, 1.2))
        R[nm] = v3(a.get_actor_location())
    cam = dl + unreal.Vector(-1250.0, 110.0, 60.0)
    look = dl + unreal.Vector(-160.0, 0.0, -40.0)
    for full in (False, True):
        c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=planes[0])
        c.set_editor_property('capture_every_frame', False)
        c.set_editor_property('always_persist_rendering_state', True)
        c.set_editor_property('fov_angle', 34.0)
        if not full:
            c.set_editor_property('primitive_render_mode', unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
            c.show_only_actor_components(d0, True)
            for p in planes:
                c.show_only_actor_components(p, False)
        c.set_world_location_and_rotation(cam, unreal.MathLibrary.find_look_at_rotation(cam, look), False, True)
        rt = unreal.RenderingLibrary.create_render_target2d(w, 768, 512, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0.05, 0.05, 0.08, 1), False)
        c.set_editor_property('texture_target', rt)
        c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        for k in range(3):
            c.capture_scene()
        nm = 'burst_probe_%s.png' % ('scene' if full else 'only')
        unreal.RenderingLibrary.export_render_target(w, rt, OUT, nm)
        R['pic_' + nm] = True
        c.destroy_component(c)
    R['ok'] = True
    unreal.log('CLAUDE_B45BP DONE ' + json.dumps(R))
except Exception:
    R['err'] = traceback.format_exc()
    unreal.log('CLAUDE_B45BP ERR ' + traceback.format_exc().replace('\n', ' / '))
finally:
    for a in tmp:
        try:
            EAS.destroy_actor(a)
        except Exception:
            pass
json.dump(R, open(OUT + 'burst_probe.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
