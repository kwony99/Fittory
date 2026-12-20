# boss46_survey.py - read-only survey for boss 4-6 (drone crash pose, door, stairs, ending cameras) (2026-11-22, HANDOFF.md 14-25). Not during Play.
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss46_survey.py',encoding='utf-8').read())
#   1 level viewport camera + selected actors   2 actors around the arena / stairs / door (bounds, mesh, mobility)
#   3 floor height traces (arena -> stairs -> floor -> door)   4 door mesh + other door meshes in its folder
#   5 BP_Drone components + mesh vertices (world space of the level drone) -> drone_verts.json (to compute a crash pose that does not cut the floor)
#   6 bunny anim list   7 SceneCapture pictures: door front / door side / back view to the stairs / the current viewport view
# Out: Saved/ClaudeSurvey/b46/survey.json, drone_verts.json, cap_<name>.png. Log CLAUDE_B46S. Changes nothing (capture components are not registered).
import unreal, json, os, math, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/b46/'
os.makedirs(OUT, exist_ok=True)
R = {}
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary
def L(*a):
    unreal.log('CLAUDE_B46S ' + ' '.join(str(x) for x in a))
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def r3(r):
    return [round(r.roll, 2), round(r.pitch, 2), round(r.yaw, 2)]
V = unreal.Vector
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    w = UES.get_editor_world()
    R['world'] = w.get_name()
    # 1 viewport camera + selection
    try:
        ci = UES.get_level_viewport_camera_info()
        R['viewport'] = {'loc': v3(ci[0]), 'rot_rpy': r3(ci[1])}
    except Exception as ex:
        R['viewport'] = str(ex)[:120]
    R['selected'] = []
    for a in EAS.get_selected_level_actors():
        R['selected'].append({'label': a.get_actor_label(), 'loc': v3(a.get_actor_location()), 'rot': r3(a.get_actor_rotation()), 'scale': v3(a.get_actor_scale3d())})
    # 2 actors around the end of the level
    acts = []
    drone = None; door = None; arena = None; bunny = None; camboss = None
    for a in EAS.get_all_level_actors():
        try:
            o, e = a.get_actor_bounds(False)
        except Exception:
            continue
        if o.x + e.x < 49000 or o.x - e.x > 56000 or abs(o.y) - e.y > 2200 or o.z - e.z > 3000:
            continue
        cls = a.get_class().get_name()
        d = {'label': a.get_actor_label(), 'class': cls, 'loc': v3(a.get_actor_location()), 'rot': r3(a.get_actor_rotation()),
             'scale': v3(a.get_actor_scale3d()), 'bmin': v3(o - e), 'bmax': v3(o + e)}
        try:
            d['folder'] = str(a.get_folder_path())
        except Exception:
            pass
        rc = a.get_editor_property('root_component')
        if rc:
            try:
                d['mob'] = str(rc.get_editor_property('mobility')).split('.')[-1].split(':')[0]
            except Exception:
                pass
        if isinstance(a, unreal.StaticMeshActor):
            sm = a.static_mesh_component.static_mesh
            d['mesh'] = sm.get_path_name().split('.')[0] if sm else None
        acts.append(d)
        lab = a.get_actor_label()
        if cls == 'BP_Drone_C':
            drone = a
        if lab == 'Industrial_Door_Closed':
            door = a
        if cls == 'BP_BossArena_C':
            arena = a
        if cls == 'BP_Bunny_C':
            bunny = a
        if lab == 'Cam_Boss':
            camboss = a
    R['actors'] = sorted(acts, key=lambda d: d['bmin'][0])
    L('actors', len(acts))
    # 3 floor traces
    def trace(x, y, z0=2600.0, z1=-800.0):
        res = unreal.SystemLibrary.line_trace_single(w, V(x, y, z0), V(x, y, z1), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        hit = res[1] if isinstance(res, tuple) else res
        if hit is None:
            return None
        t = hit.to_tuple()
        if not t[0]:
            return None
        act = t[9]
        return [round(t[4].z, 1), act.get_actor_label() if act else None]
    prof = {}
    for yy in (0.0, -300.0, 300.0, -600.0, 600.0):
        rows = []
        x = 50400.0
        while x <= 53600.0:
            rows.append([x] + (trace(x, yy) or [None, None]))
            x += 25.0
        prof[str(int(yy))] = rows
    R['floor'] = prof
    grid = []
    for xx in range(50900, 51501, 50):
        for yy in range(-1000, 1001, 100):
            h = trace(float(xx), float(yy))
            grid.append([xx, yy] + (h or [None, None]))
    R['arena_grid'] = grid
    # 4 door
    if door:
        sm = door.static_mesh_component.static_mesh
        b = sm.get_bounds()
        R['door'] = {'mesh': sm.get_path_name(), 'loc': v3(door.get_actor_location()), 'rot': r3(door.get_actor_rotation()), 'scale': v3(door.get_actor_scale3d()),
                     'mesh_origin': v3(b.origin), 'mesh_extent': v3(b.box_extent), 'num_mat': door.static_mesh_component.get_num_materials()}
        folder = sm.get_path_name().rsplit('/', 1)[0]
        R['door_folder'] = [p for p in EAL.list_assets(folder, recursive=True, include_folder=False) if 'oor' in p]
    # 5 drone vertices
    if drone:
        dv = {'actor_loc': v3(drone.get_actor_location()), 'actor_rot': r3(drone.get_actor_rotation()), 'actor_scale': v3(drone.get_actor_scale3d()), 'comps': []}
        for c in drone.get_components_by_class(unreal.PrimitiveComponent):
            cd = {'name': c.get_name(), 'class': c.get_class().get_name(), 'visible': c.is_visible()}
            xf = c.get_world_transform()
            cd['xf'] = {'loc': v3(xf.translation), 'rot': r3(xf.rotation.rotator()), 'scale': v3(xf.scale3d)}
            if isinstance(c, unreal.StaticMeshComponent) and c.static_mesh:
                sm = c.static_mesh
                cd['mesh'] = sm.get_path_name()
                verts = []
                try:
                    ns = sm.get_num_sections(0)
                    for si in range(ns):
                        sec = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 0, si)
                        for p in sec[0]:
                            wp = unreal.MathLibrary.transform_location(xf, p)
                            verts.append([round(wp.x, 1), round(wp.y, 1), round(wp.z, 1)])
                except Exception as ex:
                    cd['vert_err'] = str(ex)[:160]
                cd['n'] = len(verts)
                cd['verts'] = verts
            elif isinstance(c, unreal.SkeletalMeshComponent):
                cd['skel'] = True
            try:
                cb = unreal.SystemLibrary.get_component_bounds(c)
                cd['bmin'] = v3(cb[0] - cb[1]); cd['bmax'] = v3(cb[0] + cb[1])
            except Exception:
                pass
            dv['comps'].append(cd)
        json.dump(dv, open(OUT + 'drone_verts.json', 'w'), separators=(',', ':'))
        R['drone'] = {k: v for k, v in dv.items() if k != 'comps'}
        R['drone']['comps'] = [{k: v for k, v in c.items() if k != 'verts'} for c in dv['comps']]
    # 6 bunny anims
    R['anims'] = sorted(p.split('/')[-1].split('.')[0] for p in EAL.list_assets('/Game/_SourceArt/bunny_v3/Anims', recursive=False, include_folder=False))
    R['arena'] = {'loc': v3(arena.get_actor_location()), 'rot': r3(arena.get_actor_rotation())} if arena else None
    R['bunny'] = {'loc': v3(bunny.get_actor_location()), 'rot': r3(bunny.get_actor_rotation())} if bunny else None
    R['camboss'] = {'loc': v3(camboss.get_actor_location()), 'rot': r3(camboss.get_actor_rotation()), 'fov': camboss.camera_component.get_editor_property('field_of_view')} if camboss else None
    # 7 pictures (full scene, not registered capture components on an existing actor)
    outer = drone or arena
    def cap(name, loc, rot, fov=80.0, wpx=960, hpx=540):
        c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=outer)
        c.set_editor_property('capture_every_frame', False)
        c.set_editor_property('always_persist_rendering_state', True)
        c.set_editor_property('fov_angle', fov)
        c.set_world_location_and_rotation(loc, rot, False, True)
        rt = unreal.RenderingLibrary.create_render_target2d(w, wpx, hpx, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
        c.set_editor_property('texture_target', rt)
        c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        for k in range(3):
            c.capture_scene()
        unreal.RenderingLibrary.export_render_target(w, rt, OUT, 'cap_%s.png' % name)
        c.destroy_component(c)
    look = lambda a, b: unreal.MathLibrary.find_look_at_rotation(a, b)
    shots = {}
    if isinstance(R.get('viewport'), dict):
        ci = UES.get_level_viewport_camera_info()
        shots['viewport'] = (ci[0], ci[1], 90.0)
    shots['door_front'] = (V(52150, 0, 520), look(V(52150, 0, 520), V(52900, 0, 600)), 80.0)
    shots['door_side'] = (V(52300, -900, 700), look(V(52300, -900, 700), V(52900, 0, 600)), 80.0)
    shots['back_to_stairs'] = (V(52650, 500, 1050), look(V(52650, 500, 1050), V(51600, 0, 300)), 80.0)
    shots['arena_from_cam'] = (V(49850, 110, 620), unreal.Rotator(roll=0.0, pitch=-2.9, yaw=0.0), 80.0)
    for nm, (lc, rt_, fv) in shots.items():
        try:
            cap(nm, lc, rt_, fv)
            R.setdefault('caps', {})[nm] = {'loc': v3(lc), 'rot': r3(rt_), 'fov': fv}
        except Exception as ex:
            R.setdefault('cap_err', {})[nm] = str(ex)[:160]
    json.dump(R, open(OUT + 'survey.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L('DONE', 'door' if door else 'NO DOOR', 'drone' if drone else 'NO DRONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
    json.dump(R, open(OUT + 'survey.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
