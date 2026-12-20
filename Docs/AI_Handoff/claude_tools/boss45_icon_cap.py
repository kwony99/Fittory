# boss45_icon_cap.py - picture of the drone for the drone HP bar icon + drone size (2026-11-22, HANDOFF.md 14-23). Not during Play.
# Spawns a temporary BP_Drone in the open level (L_MainStage) far from the arena, takes LDR + HDR(alpha) SceneCapture pictures
# (3/4 front, slightly from above), logs its bounds, deletes it again. Nothing is saved.
# Out: Saved/ClaudeSurvey/b45/icon/drone_ldr.png / drone_hdr.png + icon_cap.json. Log CLAUDE_B45IC
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss45_icon_cap.py',encoding='utf-8').read())
import unreal, json, os, math, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/b45/icon/'
os.makedirs(OUT, exist_ok=True)
R = {}
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
tmp = []
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    # the level drone: home location + bounds (for the fall height of DroneDefeated)
    cls = unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_Drone.BP_Drone_C')
    lvl = unreal.GameplayStatics.get_all_actors_of_class(w, cls)
    if lvl:
        d0 = lvl[0]
        o, e = d0.get_actor_bounds(False)
        R['level_drone'] = {'loc': v3(d0.get_actor_location()), 'rot': [round(d0.get_actor_rotation().yaw, 1)], 'bounds_origin': v3(o), 'extent': v3(e),
                            'bottom_below_pivot': round(d0.get_actor_location().z - (o.z - e.z), 1), 'scale': v3(d0.get_actor_scale3d())}
    base = unreal.Vector(50650.0, -2600.0, 1600.0)      # out of sight of Cam_Boss, above the floor
    dr = EAS.spawn_actor_from_class(cls, base, unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0))
    tmp.append(dr)
    dr.set_actor_hidden_in_game(False)
    o, e = dr.get_actor_bounds(False)
    R['tmp_bounds'] = {'origin': v3(o), 'extent': v3(e)}
    ext = max(e.x, e.y, e.z)
    lt = EAS.spawn_actor_from_class(unreal.PointLight, o + unreal.Vector(-600.0, -400.0, 500.0), unreal.Rotator(0, 0, 0))
    tmp.append(lt)
    lc = lt.point_light_component
    lc.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    lc.set_editor_property('intensity', 6000.0)
    lc.set_editor_property('attenuation_radius', 4000.0)
    lc.set_editor_property('light_color', unreal.Color(r=255, g=244, b=228, a=255))
    lc.set_editor_property('cast_shadows', False)
    fov = 30.0
    dist = ext * 1.35 / math.tan(math.radians(fov / 2.0))
    views = {'front': (0.0, 8.0), 'tilt': (-28.0, 14.0)}     # (yaw offset of the camera around the drone, pitch down)
    comps = [c for c in dr.get_components_by_class(unreal.PrimitiveComponent)]
    R['comps'] = [c.get_name() for c in comps]
    for vn, (yo, pd) in views.items():
        # drone faces -X (yaw 180): camera on the -X side, turned yo degrees around it, pd degrees above
        cam = unreal.Vector(o.x - dist * math.cos(math.radians(pd)) * math.cos(math.radians(yo)), o.y + dist * math.sin(math.radians(yo)), o.z + dist * math.sin(math.radians(pd)))
        for src, tag in ((unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR, 'ldr'), (unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR, 'hdr')):
            c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=dr)
            c.set_editor_property('capture_every_frame', False)
            c.set_editor_property('always_persist_rendering_state', True)
            c.set_editor_property('fov_angle', fov)
            c.set_editor_property('primitive_render_mode', unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
            c.show_only_actor_components(dr, True)
            c.set_editor_property('show_flag_settings', [unreal.EngineShowFlagsSetting(show_flag_name=n, enabled=False) for n in ('Fog', 'Atmosphere', 'VolumetricFog', 'Bloom', 'Vignette', 'MotionBlur')])
            c.set_world_location_and_rotation(cam, unreal.MathLibrary.find_look_at_rotation(cam, o), False, True)
            rt = unreal.RenderingLibrary.create_render_target2d(w, 512, 512, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
            c.set_editor_property('texture_target', rt)
            c.set_editor_property('capture_source', src)
            for k in range(3):
                c.capture_scene()
            unreal.RenderingLibrary.export_render_target(w, rt, OUT, 'drone_%s_%s.png' % (vn, tag))
            c.destroy_component(c)
    R['dist'] = round(dist, 1); R['ok'] = True
    unreal.log('CLAUDE_B45IC DONE ' + json.dumps({k: R[k] for k in ('level_drone', 'tmp_bounds', 'dist') if k in R}))
except Exception:
    R['err'] = traceback.format_exc()
    unreal.log('CLAUDE_B45IC ERR ' + traceback.format_exc().replace('\n', ' / '))
finally:
    for a in tmp:
        try:
            EAS.destroy_actor(a)
        except Exception:
            pass
json.dump(R, open(OUT + 'icon_cap.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
