# apply_boss_arena.py - boss arena at the end of L_MainStage (2026-11-17, HANDOFF.md 14-10)
# ALREADY APPLIED on 11/17 (refuses to run again when Cam_Boss exists). Kept as the record of exactly what was placed.
# On 11/17 it ran as apply_arena.py + two small fixes (window recess depth, drone Z 1000 -> 850); both are folded in here.
# rail end (X 49767) -> raised arena deck at rail height (2 x 6 stair_Platform tiles, top Z 358)
# -> stairs moved to the arena front edge -> 5.6 m floor -> door (end wall group pushed +2000).
# Room (floor / ceiling / walls / steel posts) extended by copying the last module (+1794.4).
# One more window on the left wall ahead (copy of Boolean17 + Wall_Recess_Frame5).
# Arena dressing: 4 parts boxes at the corners, hazard rails + skirt panels at the front edge.
# Drone home moved over the stairs, Cam_Boss camera added. One editor transaction (Ctrl+Z undoes it).
import unreal, json, traceback, time
OUT = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/arena_result.json'
def L(*a):
    unreal.log('CLAUDE| AR ' + ' '.join(str(x) for x in a))
res = {'moved': [], 'made': [], 'errors': []}
t0 = time.time()
DECK_TOP = 358.0
X0 = 49767.0                     # rail end = arena start
TILE_X = 883.4
TILE_Y = 359.0
NX, NY = 2, 6
X1 = X0 + NX * TILE_X            # 51533.8 arena front edge (stairs start here)
Y0 = -NY * TILE_Y / 2.0          # -1077
P = 1794.4                       # room module period (floor / walls)
END_SHIFT = 2000.0               # end wall, door, door lamps, cobweb
DRONE_HOME = (52350.0, 0.0, 850.0)   # 1000 was hidden behind ceiling lamp Lamp21 from Cam_Boss
FOLDER = 'BossArena'
N = {'stairs': 'StaticMeshActor_573', 'door': 'StaticMeshActor_531', 'endR': 'StaticMeshActor_532', 'endL': 'StaticMeshActor_533',
     'lampL': 'StaticMeshActor_535', 'lampR': 'StaticMeshActor_536', 'web': 'StaticMeshActor_538', 'drone': 'BP_Drone_C_0',
     'floor': 'StaticMeshActor_1026', 'ceil': 'StaticMeshActor_555', 'cframe': 'StaticMeshActor_864',
     'wallLwin': 'StaticMeshActor_766', 'winframe': 'StaticMeshActor_764', 'wallL': 'StaticMeshActor_69', 'wallR': 'StaticMeshActor_92',
     'stR1': 'StaticMeshActor_781', 'stR2': 'StaticMeshActor_782', 'stL1': 'StaticMeshActor_783', 'stL2': 'StaticMeshActor_784',
     'tile': 'StaticMeshActor_752', 'box': 'StaticMeshActor_751'}
EXPECT = {'stairs': (50076.6, 2.8, 69.5), 'door': (50907.1, -13.4, 784.4), 'drone': (50455.0, 0.0, 820.0)}
def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def touch(a):
    a.modify()
    rc = a.get_editor_property('root_component')
    if rc:
        rc.modify()
def mv(a, dx, dy, dz):
    touch(a)
    l = a.get_actor_location()
    a.set_actor_location(V(l.x + dx, l.y + dy, l.z + dz), False, True)
def bnd(a):
    o, e = a.get_actor_bounds(False)
    return o, e
def center_to(a, cx, cy, cz):
    o, e = bnd(a)
    mv(a, cx - o.x, cy - o.y, cz - o.z)
def rec(a, why):
    o, e = bnd(a)
    res['made'].append({'label': a.get_actor_label(), 'name': a.get_name(), 'why': why, 'loc': v3(a.get_actor_location()),
                        'bmin': v3(o - e), 'bmax': v3(o + e)})
def dup(src, label, folder=None):
    new = EAS.duplicate_actor(src, world, V(0, 0, 0))
    new.set_actor_label(label)
    new.set_folder_path(folder if folder is not None else src.get_folder_path())
    return new
try:
    UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = UES.get_editor_world()
    if not world.get_path_name().endswith('L_MainStage.L_MainStage'):
        raise RuntimeError('wrong world ' + world.get_path_name())
    if UES.get_game_world():
        raise RuntimeError('PIE is running')
    acts = EAS.get_all_level_actors()
    BYN = {a.get_name(): a for a in acts}
    BYL = {a.get_actor_label(): a for a in acts}
    res['actors_before'] = len(acts)
    if 'Cam_Boss' in BYL:
        raise RuntimeError('Cam_Boss already exists - arena already applied?')
    miss = [k for k, n in N.items() if n not in BYN]
    if miss:
        raise RuntimeError('missing actors ' + str(miss))
    for k, t in EXPECT.items():
        l = BYN[N[k]].get_actor_location()
        if abs(l.x - t[0]) > 1 or abs(l.y - t[1]) > 1 or abs(l.z - t[2]) > 1:
            raise RuntimeError('%s not at expected spot: %s' % (k, v3(l)))
    GU = unreal.ActorGroupingUtils.get()
    was = GU.is_grouping_active()
    GU.set_grouping_active(False)
    try:
        with unreal.ScopedEditorTransaction('Claude: boss arena') as tr:
            # ---- 1. moves
            st = BYN[N['stairs']]
            o, e = bnd(st)
            mv(st, X1 - (o.x - e.x), 0, 0)
            res['moved'].append(['Stairs', v3(st.get_actor_location())])
            for k in ['door', 'endR', 'endL', 'lampL', 'lampR', 'web']:
                a = BYN[N[k]]
                mv(a, END_SHIFT, 0, 0)
                res['moved'].append([a.get_actor_label(), v3(a.get_actor_location())])
            dr = BYN[N['drone']]
            touch(dr)
            dr.set_actor_location(V(*DRONE_HOME), False, True)
            res['moved'].append([dr.get_actor_label(), v3(dr.get_actor_location())])
            L('moves done', round(time.time() - t0, 2))
            # ---- 2. room extension (copies of the last module)
            for k, dx, lab in [('floor', P, 'Arena_Floor_A'), ('floor', 2 * P, 'Arena_Floor_B'), ('ceil', P, 'Arena_Ceiling_A'),
                               ('cframe', 2399.5, 'Arena_CeilingFrame'), ('wallLwin', P, 'Arena_WallL_Window'),
                               ('winframe', P, 'Arena_WindowFrame'), ('wallR', P, 'Arena_WallR_A'), ('wallR', 2 * P, 'Arena_WallR_B'),
                               ('stR1', 2 * P, 'Arena_SteelR_1'), ('stR2', 2 * P, 'Arena_SteelR_2'),
                               ('stL1', 2 * P, 'Arena_SteelL_1'), ('stL2', 2 * P, 'Arena_SteelL_2')]:
                src = BYN[N[k]]
                new = dup(src, lab)
                mv(new, dx, 0, 0)
                rec(new, 'room ' + k)
            # plain left wall after the new window wall (copy of wall_panels122, lined up with Boolean17 + 2P)
            src = BYN[N['wallL']]
            new = dup(src, 'Arena_WallL_B')
            l = new.get_actor_location()
            wl = BYN[N['wallLwin']].get_actor_location()
            mv(new, (wl.x + 2 * P) - l.x, 0, 0)
            rec(new, 'room wallL')
            # shallower window recess (original depth hides the outside from Cam_Boss)
            wf = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == 'Arena_WindowFrame'][0]
            touch(wf)
            sc = wf.get_actor_scale3d()
            wf.set_actor_scale3d(V(sc.x, 3.0, sc.z))
            o, e = bnd(wf)
            mv(wf, 0, -1265.8 - (o.y + e.y), 0)
            L('room done', round(time.time() - t0, 2))
            # ---- 3. arena deck tiles (stair_Platform, same scale as the walkways)
            src = BYN[N['tile']]
            for i in range(NX):
                for j in range(NY):
                    new = dup(src, 'Arena_Deck_%d%d' % (i, j), FOLDER)
                    o, e = bnd(new)
                    center_to(new, X0 + (i + 0.5) * TILE_X, Y0 + (j + 0.5) * TILE_Y, DECK_TOP - e.z)
                    rec(new, 'deck')
            # ---- 4. parts boxes at the 4 corners (Windup_Parts_Box_Set, smaller than the side props)
            src = BYN[N['box']]
            for lab, cx, cy, yaw in [('Arena_PartsBox_BL', X0 + 280, -820, 8), ('Arena_PartsBox_BR', X0 + 280, 820, -12),
                                     ('Arena_PartsBox_FL', X1 - 280, -820, 190), ('Arena_PartsBox_FR', X1 - 280, 820, 172)]:
                new = dup(src, lab, FOLDER)
                touch(new)
                new.set_actor_scale3d(V(2.2, 2.2, 2.2))
                new.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(yaw)), True)
                o, e = bnd(new)
                center_to(new, cx, cy, DECK_TOP + e.z)
                rec(new, 'box')
            # ---- 5. front edge: hazard rails beside the stairs + skirt panels under the deck edge
            gate = unreal.load_asset('/Game/_Jelly/Props/Hazard_Gate/StaticMeshes/Hazard_Gate')
            for side, lab in [(-1, 'Arena_Rail_L'), (1, 'Arena_Rail_R')]:
                new = EAS.spawn_actor_from_object(gate, V(X1 - 40, side * 643, DECK_TOP + 60), unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0))
                new.set_actor_label(lab)
                new.set_folder_path(FOLDER)
                new.set_actor_scale3d(V(4.4, 1.5, 0.9))
                o, e = bnd(new)
                center_to(new, X1 - 40, side * 643, DECK_TOP + e.z)
                rec(new, 'rail')
            src = BYN[N['wallL']]
            for side, lab in [(-1, 'Arena_Skirt_L'), (1, 'Arena_Skirt_R')]:
                new = dup(src, lab, FOLDER)
                touch(new)
                new.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0), True)
                new.set_actor_scale3d(V(4.48, 1.0, 1.87))
                center_to(new, X1 - 12, side * 643, (4.0 + (DECK_TOP - 64.3)) / 2.0)
                rec(new, 'skirt')
            # ---- 6. boss camera
            cam = EAS.spawn_actor_from_class(unreal.CameraActor, V(49250, 0, 900), unreal.Rotator(roll=0.0, pitch=-11.0, yaw=0.0))
            cam.set_actor_label('Cam_Boss')
            cam.set_folder_path(FOLDER)
            cc = cam.get_component_by_class(unreal.CameraComponent)
            if cc:
                cc.set_editor_property('field_of_view', 80.0)
            rec(cam, 'camera')
            L('arena done', round(time.time() - t0, 2))
    finally:
        GU.set_grouping_active(was)
    res['actors_after'] = len(EAS.get_all_level_actors())
    res['ok'] = True
except Exception:
    res['err'] = traceback.format_exc()
res['secs'] = round(time.time() - t0, 2)
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
L('done ok=%s moved=%d made=%d before=%s after=%s secs=%s err=%s' % (res.get('ok'), len(res['moved']), len(res['made']), res.get('actors_before'),
                                                                     res.get('actors_after'), res['secs'], (res.get('err') or '').splitlines()[-1:]))
