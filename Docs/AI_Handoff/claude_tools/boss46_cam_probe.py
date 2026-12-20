# boss46_cam_probe.py - 4-6 polish: what is around the exit path (stairs, walls, objects), line of sight from camera candidates,
# room for the door leaf at several opening angles. Editor world, not during Play. Read only (nothing is changed or saved).
# Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss46_cam_probe.py',encoding='utf-8').read())
# Result: Saved/ClaudeSurvey/b46/cam_probe.json, log 'CLAUDE| CAMP'
import unreal, json, math, os, traceback
def L(*a):
    unreal.log('CLAUDE| CAMP ' + ' '.join(str(x) for x in a))
V = unreal.Vector
try:
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    door = None
    for a in acts:
        if isinstance(a, unreal.StaticMeshActor):
            sm = a.static_mesh_component.get_editor_property('static_mesh')
            if sm and sm.get_name() == 'Industrial_Door_Closed':
                door = a
    ignore = [door] if door else []
    R = {'door': door.get_actor_label() if door else None}
    # 1 actors whose bounds touch the exit area
    lo = V(51450.0, -1400.0, -100.0); hi = V(53300.0, 1400.0, 1900.0)
    near = []
    for a in acts:
        try:
            o, e = a.get_actor_bounds(False)
        except Exception:
            continue
        if e.x <= 0 and e.y <= 0 and e.z <= 0:
            continue
        if o.x + e.x < lo.x or o.x - e.x > hi.x or o.y + e.y < lo.y or o.y - e.y > hi.y or o.z + e.z < lo.z or o.z - e.z > hi.z:
            continue
        if e.x > 20000 or e.y > 20000:
            continue
        mesh = None
        if isinstance(a, unreal.StaticMeshActor):
            sm = a.static_mesh_component.get_editor_property('static_mesh')
            mesh = sm.get_name() if sm else None
        near.append([a.get_actor_label(), a.get_class().get_name(), mesh, [round(o.x), round(o.y), round(o.z)], [round(e.x), round(e.y), round(e.z)]])
    near.sort(key=lambda r: (r[3][0], r[3][1]))
    R['near'] = near
    L('near', len(near))
    # 2 line of sight camera candidates -> targets (bunny path at knee / head height, door middle)
    def trace(a, b):
        res = unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignore, unreal.DrawDebugTrace.NONE, True)
        hit = res[1] if isinstance(res, tuple) else res
        if hit is None:
            return None
        t = hit.to_tuple()
        if not t[0]:
            return None
        act = t[9]
        return [round(t[2], 3), act.get_actor_label() if act else None, [round(t[4].x), round(t[4].y), round(t[4].z)]]
    cams = {
        'A0': (52700.0, -480.0, 760.0), 'A1': (52600.0, -560.0, 760.0), 'A2': (52520.0, -560.0, 720.0),
        'B0': (51616.4, -1099.5, 796.9),
        'C1': (51720.0, -320.0, 330.0), 'C2': (51800.0, -450.0, 420.0), 'C3': (51900.0, -520.0, 300.0), 'C4': (51700.0, -600.0, 500.0),
        'C5': (51820.0, -260.0, 260.0), 'C6': (51950.0, -380.0, 240.0), 'C7': (52000.0, -300.0, 200.0)}
    tg = {'p51100': (51100.0, 0.0, 400.0), 'p51530': (51530.0, 0.0, 420.0), 'stair_mid': (51830.0, 0.0, 240.0), 'p52030': (52030.0, 0.0, 70.0),
          'p52090': (52090.0, 0.0, 50.0), 'p52400': (52400.0, 0.0, 50.0), 'p52700': (52700.0, 0.0, 50.0), 'p52930': (52930.0, 0.0, 50.0),
          'p52700h': (52700.0, 0.0, 110.0), 'door_mid': (52880.0, -13.0, 700.0), 'door_low': (52880.0, -13.0, 300.0)}
    los = {}
    inside = {}
    for cn, c in cams.items():
        cv = V(*c)
        los[cn] = {k: trace(cv, V(*t)) for k, t in tg.items()}
        res = unreal.SystemLibrary.sphere_overlap_actors(w, cv, 25.0, [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2], None, [])
        ov = res[1] if isinstance(res, tuple) else res
        inside[cn] = [a.get_actor_label() for a in (ov or [])]
    R['los'] = los
    R['inside'] = inside
    # 3 door leaf room: hinge -> free end at several opening angles and heights (door actor ignored)
    leaf = {}
    if door:
        dxf = door.get_actor_transform()
        hinge = unreal.MathLibrary.transform_location(dxf, V(-47.6, -10.0, 0.0))
        free0 = unreal.MathLibrary.transform_location(dxf, V(47.6, -10.0, 0.0))
        dv = free0 - hinge
        base = math.degrees(math.atan2(dv.y, dv.x)); ln = math.hypot(dv.x, dv.y)
        R['hinge'] = [round(hinge.x, 1), round(hinge.y, 1), round(hinge.z, 1)]
        R['leaf_len'] = round(ln, 1); R['leaf_base_angle'] = round(base, 1)
        for yaw in (-15, -30, -45, -60, -75, -90, -95, -100, -105, -110, -115, -120, -130):
            ang = math.radians(base + yaw)
            row = []
            for z in (-90.0, 300.0, 700.0, 1100.0, 1500.0):
                a = V(hinge.x, hinge.y, hinge.z + z)
                b = V(hinge.x + ln * math.cos(ang), hinge.y + ln * math.sin(ang), hinge.z + z)
                row.append([z, trace(a, b)])
            leaf[str(yaw)] = {'end': [round(hinge.x + ln * math.cos(ang)), round(hinge.y + ln * math.sin(ang))], 'hits': row}
    R['leaf'] = leaf
    out = unreal.Paths.project_saved_dir() + 'ClaudeSurvey/b46/cam_probe.json'
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    L('done', out)
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
