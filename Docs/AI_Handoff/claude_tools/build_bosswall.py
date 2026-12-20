# build_bosswall.py - the planning team's boss battle models in the boss room (2026-12-06, HANDOFF 32)
#  Models: Docs/UI_Source/Boss/tools/boss_glb_prep.py -> Saved/BossAssets/glb_v1/*.glb -> import_boss_glb.py
#  -> /Game/_Jelly/Props/BossBattle/<name>/<name>/StaticMeshes/<name>. L_MainStage is never saved, so everything is a component of
#  BP_BossArena and the old level pieces are hidden when the game starts (HideOldArena, BeginPlay).
#  steps (P['steps'], default ['fix', 'comps', 'vars', 'graph', 'save', 'check']):
#   'fix'    BossWall_Leaf / BossWall_Louver use BossWall's material (their own tiny material + textures deleted)
#   'comps'  BP_BossArena components: BossWall (end wall, door hole + vent), BossDeck_M0..3 (Deck_1, middle column) /
#            BossDeck_L0..2 + R0..2 (Deck_2, side columns), BossRail_L0/L1/R0/R1 (front rails); DoorHinge > ExitLeaf = the wall's door
#            leaf, DoorGlow / DoorLight in the new door hole; VentRoot = the wall's vent (right of the door), VentGrill = its louver,
#            VentFrame hidden, shadow eyes inside one louver channel, 10 cm behind the louver's front lip (EYE_W)
#   'vars'   WallDoor (bool, true): PrepareExitDoor uses the new door; HideMeshes / HideBoxCenter / HideBoxExtent; VentCamLoc
#   'graph'  function HideOldArena (StaticMeshActors in the box whose mesh name is in HideMeshes -> hidden in game) after BeginPlay;
#            PrepareExitDoor: Branch (WallDoor) -> DoorBaseYaw 0, ExitLeaf + DoorGlow visible (else: the old level door path)
#   'save'   compile, 0 errors -> save BP_BossArena
#   'check'  read only: components, variables, graph pieces
#  Not during Play, in a map WITHOUT BP_BossArena (L_Home). Log 'CLAUDE| BWL'
#   py P={'steps':['check']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_bosswall.py',encoding='utf-8').read())
import unreal, traceback, json
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
from editor_toolset.toolsets.blueprint import _BlueprintCache
def L(*a):
    unreal.log('CLAUDE| BWL ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['fix', 'comps', 'vars', 'graph', 'save', 'check'])
ARENA = '/Game/_Jelly/Blueprints/BP_BossArena'
BB = '/Game/_Jelly/Props/BossBattle'
def SM(n):
    return '%s/%s/%s/StaticMeshes/%s.%s' % (BB, n, n, n, n)
WALL_MI = '%s/BossWall/BossWall/Materials/M_BossWall.M_BossWall' % BB
V = lambda x, y, z: unreal.Vector(float(x), float(y), float(z))
R = lambda roll, pitch, yaw: unreal.Rotator(roll=float(roll), pitch=float(pitch), yaw=float(yaw))
# ---- numbers (world, see HANDOFF 32-4) ----
ACTOR = (50650.0, 0.0, 360.0)                       # BP_BossArena in L_MainStage
FLOOR_Z = 3.8                                       # floor in front of the end wall (Arena_Floor_A top)
WALL_BACK_X = 52936.0                               # back plane just in front of the old end wall panels (front 52941.6)
WALL_H = 1636.2                                     # floor .. 1640 (under the ceiling frame)
GLB = json.load(open(ROOT + 'Saved/BossAssets/glb_v1/boss_glb_prep.json', encoding='utf-8'))
SW = WALL_H / (GLB['wall']['size_xyz'][2] * 100.0)  # wall scale (mesh cm -> world)
def wpt(mx, my, mz):
    # wall mesh point (cm, UE layout) -> world
    return (WALL_BACK_X + mx * SW, my * SW, FLOOR_Z + mz * SW)
def rel(w):
    return V(w[0] - ACTOR[0], w[1] - ACTOR[1], w[2] - ACTOR[2])
h = GLB['hinge']; HINGE_W = wpt(h[0] * 100, h[2] * 100, h[1] * 100)       # json order: (UE X, UE Z, UE Y) in metres
vh = GLB['vent']['hinge']; VHINGE_W = wpt(vh[0] * 100, vh[2] * 100, vh[1] * 100)
VBOT_Z = FLOOR_Z + GLB['vent']['bottom_z'] * 100 * SW
VENT_W = (VHINGE_W[0], VHINGE_W[1], (VHINGE_W[2] + VBOT_Z) / 2)
VENT_SCALE = 1.3                                     # kept: the shadow eye sizes / offsets are in VentRoot units
# shadow eyes: the louver slats rise 45 deg into the wall and overlap, so from the vent camera (VENT_CAM, almost level)
# nothing behind the louver shows (eyes at the cavity back = invisible, Play test 12/05). Eyes sit in the channel between
# two slats, 10 cm behind the front lip: from VENT_CAM the channel is open from Z 856 to 904 there (2D ray test on the
# louver section, HANDOFF 32-6), so the eye core shows and the slat edges clip the glow
EYE_W = (VHINGE_W[0] + 3.3, None, 880.0)
HOLE = GLB['hole']; HOLE_Y0, HOLE_Y1 = HOLE['y0'] * 100 * SW, HOLE['y1'] * 100 * SW
HOLE_TOP = FLOOR_Z + HOLE['z1'] * 100 * SW
DECK_TOP = 357.5
ARENA_X0, ARENA_X1, ARENA_HALF_Y = 49767.0, 51534.0, 1077.0
D1, D2 = GLB['BossDeck_1'], GLB['BossDeck_2']
VENT_CAM = (51939.0, 600.0, 900.0)
HIDE_MESHES = ['stair_Platform', 'Hazard_Gate', 'Industrial_Door_Closed', 'Wall_Light_Caged']
HIDE_CENTER, HIDE_EXTENT = (51400.0, 0.0, 700.0), (1750.0, 1300.0, 1000.0)
RES = {}

# ---------------- fix ----------------
def step_fix():
    mi = unreal.load_asset(WALL_MI)
    if mi is None:
        raise RuntimeError('no ' + WALL_MI)
    for n in ('BossWall_Leaf', 'BossWall_Louver'):
        m = unreal.load_asset(SM(n).split('.')[0])
        try:
            m.set_material(0, mi)
        except Exception:
            sms = list(m.get_editor_property('static_materials'))
            sms[0].set_editor_property('material_interface', mi)
            m.set_editor_property('static_materials', sms)
        got = m.get_material(0)
        if got is None or got.get_path_name() != mi.get_path_name():
            raise RuntimeError('material not set on ' + n)
        EAL.save_asset(SM(n).split('.')[0], only_if_is_dirty=False)
        gone = []
        for sub in ('Materials', 'Textures'):
            for p in EAL.list_assets('%s/%s/%s/%s' % (BB, n, n, sub), recursive=True, include_folder=False):
                p = str(p).split('.')[0]
                if EAL.delete_asset(p):
                    gone.append(p.split('/')[-1])
        L('  fix', n, 'material', got.get_name(), 'deleted', gone)

# ---------------- comps ----------------
def step_comps():
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    bp = unreal.load_asset(ARENA)
    def handles():
        have = {}
        for hh in sds.k2_gather_subobject_data_for_blueprint(bp):
            have[str(lib.get_variable_name(lib.get_data(hh)))] = hh
        return have
    have = handles()
    def comp(name, cls, parent):
        hh = have.get(name)
        if hh is None:
            hh, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=have[parent], new_class=cls, blueprint_context=bp))
            sds.rename_subobject(hh, unreal.Text(name))
            have[name] = hh
            L('  comp added', name, 'fail:', fail)
        return lib.get_object(lib.get_data(hh))
    def mesh_comp(name, mesh, loc, rot, scale, parent='DefaultSceneRoot', shadow=True):
        c = comp(name, unreal.StaticMeshComponent, parent)
        c.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
        c.set_collision_profile_name('NoCollision')
        c.set_editor_property('generate_overlap_events', False)
        c.set_editor_property('static_mesh', unreal.load_asset(mesh.split('.')[0]))
        c.set_editor_property('override_materials', [])
        c.set_editor_property('cast_shadow', shadow)
        c.set_editor_property('relative_location', loc)
        c.set_editor_property('relative_rotation', rot)
        c.set_editor_property('relative_scale3d', scale)
        return c
    # end wall
    mesh_comp('BossWall', SM('BossWall'), rel((WALL_BACK_X, 0.0, FLOOR_Z)), R(0, 0, 0), V(SW, SW, SW))
    # deck: middle column Deck_1 (4 along X), side columns Deck_2 (3 along X), stripes along X, top DECK_TOP, 64 thick
    lx = (ARENA_X1 - ARENA_X0)
    w_mid = 718.0; w_side = ARENA_HALF_Y - w_mid / 2
    sx1, sy1, sz1 = lx / 4 / (D1['size_xyz'][0] * 100), w_mid / (D1['size_xyz'][1] * 100), 64.0 / (D1['below'] * 100)
    for i in range(4):
        x = ARENA_X0 + lx / 4 * (i + 0.5)
        mesh_comp('BossDeck_M%d' % i, SM('BossDeck_1'), rel((x, 0.0, DECK_TOP)), R(0, 0, 0), V(sx1, sy1, sz1))
    sx2, sy2, sz2 = lx / 3 / (D2['size_xyz'][0] * 100), w_side / (D2['size_xyz'][1] * 100), 64.0 / (D2['below'] * 100)
    yc = w_mid / 2 + w_side / 2
    for i in range(3):
        x = ARENA_X0 + lx / 3 * (i + 0.5)
        mesh_comp('BossDeck_L%d' % i, SM('BossDeck_2'), rel((x, -yc, DECK_TOP)), R(0, 0, 0), V(sx2, sy2, sz2))
        mesh_comp('BossDeck_R%d' % i, SM('BossDeck_2'), rel((x, yc, DECK_TOP)), R(0, 0, 0), V(sx2, sy2, sz2))
    # front rails where the old Hazard_Gate rails were (Y 225 .. 1061 each side, 2 rails of 418)
    sr = 418.0 / 100.0
    for side, sg in (('L', -1), ('R', 1)):
        for k, yy in enumerate((434.0, 852.0)):
            mesh_comp('BossRail_%s%d' % (side, k), SM('BossGuardrail'), rel((51500.0, sg * yy, DECK_TOP)), R(0, 0, 0), V(sr, sr, sr))
    # door: hinge at the leaf's right edge on the front face; the leaf mesh pivot is the hinge
    hg = comp('DoorHinge', unreal.SceneComponent, 'DefaultSceneRoot')
    hg.set_editor_property('relative_location', rel(HINGE_W)); hg.set_editor_property('relative_rotation', R(0, 0, 0))
    hg.set_editor_property('relative_scale3d', V(1, 1, 1))
    lf = mesh_comp('ExitLeaf', SM('BossWall_Leaf'), V(0, 0, 0), R(0, 0, 0), V(SW, SW, SW), parent='DoorHinge')
    lf.set_editor_property('visible', True)          # the wall's door: shown all the time (the hole is behind it)
    ef = comp('ExitFrame', unreal.StaticMeshComponent, 'DefaultSceneRoot'); ef.set_editor_property('visible', False)
    gw = comp('DoorGlow', unreal.StaticMeshComponent, 'DefaultSceneRoot')
    gw.set_editor_property('relative_location', rel((WALL_BACK_X - 6.0, (HOLE_Y0 + HOLE_Y1) / 2, (FLOOR_Z + HOLE_TOP) / 2)))
    gw.set_editor_property('relative_scale3d', V((HOLE_TOP - FLOOR_Z + 20) / 100, (HOLE_Y1 - HOLE_Y0 + 20) / 100, 1.0))
    lt = comp('DoorLight', unreal.SpotLightComponent, 'DefaultSceneRoot')
    lt.set_editor_property('relative_location', rel((WALL_BACK_X - 36.0, (HOLE_Y0 + HOLE_Y1) / 2, HOLE_TOP - 120)))
    # vent: VentRoot = middle of the wall's vent opening on the front face
    vr = comp('VentRoot', unreal.SceneComponent, 'DefaultSceneRoot')
    vr.set_editor_property('relative_location', rel(VENT_W)); vr.set_editor_property('relative_scale3d', V(VENT_SCALE, VENT_SCALE, VENT_SCALE))
    vr.set_editor_property('relative_rotation', R(0, 0, 0))
    gr = mesh_comp('VentGrill', SM('BossWall_Louver'), V(0, 0, (VHINGE_W[2] - VENT_W[2]) / VENT_SCALE), R(0, 0, 0),
                   V(SW / VENT_SCALE, SW / VENT_SCALE, SW / VENT_SCALE), parent='VentRoot')
    fr = comp('VentFrame', unreal.StaticMeshComponent, 'VentRoot'); fr.set_editor_property('visible', False)
    for nm, sg in (('ShadowEyeL', -1), ('ShadowEyeR', 1)):
        e = comp(nm, unreal.StaticMeshComponent, 'VentRoot')
        e.set_editor_property('relative_location', V((EYE_W[0] - VENT_W[0]) / VENT_SCALE, sg * 34.6, (EYE_W[2] - VENT_W[2]) / VENT_SCALE))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    RES['comps'] = {'SW': SW, 'hinge': HINGE_W, 'vent': VENT_W, 'vhinge': VHINGE_W, 'eye': [EYE_W[0], EYE_W[2]],
                    'hole': [HOLE_Y0, HOLE_Y1, HOLE_TOP], 'deck1': [sx1, sy1, sz1], 'deck2': [sx2, sy2, sz2]}
    L('  comps', json.dumps(RES['comps']))

# ---------------- vars ----------------
def step_vars():
    bp = unreal.load_asset(ARENA)
    if 'WallDoor' not in var_names(bp):
        BT.add_variable(bp, 'WallDoor', 'bool', None, None)
    if 'HideMeshes' not in var_names(bp):
        BT.add_variable(bp, 'HideMeshes', 'string', None, ContainerType.ARRAY)
    for nm in ('HideBoxCenter', 'HideBoxExtent'):
        if nm not in var_names(bp):
            BT.add_variable(bp, nm, 'Vector', None, None)
    BT.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA + '.BP_BossArena_C'))
    cdo.set_editor_property('WallDoor', True)
    cdo.set_editor_property('HideMeshes', HIDE_MESHES)
    cdo.set_editor_property('HideBoxCenter', V(*HIDE_CENTER)); cdo.set_editor_property('HideBoxExtent', V(*HIDE_EXTENT))
    cdo.set_editor_property('VentCamLoc', V(*VENT_CAM))
    BT.compile_blueprint(bp)
    L('  vars', cdo.get_editor_property('WallDoor'), list(cdo.get_editor_property('HideMeshes')), cdo.get_editor_property('VentCamLoc'))

# ---------------- graph ----------------
def T(g, tid, x, y):
    return node(g, tid, x, y)
def dout(n):
    for p in pins(n, OUT):
        if not is_exec(p):
            return p
    raise RuntimeError('no data out on ' + str(n.get_node_title()))
def step_graph():
    bp = unreal.load_asset(ARENA)
    eg = BT.get_graph(bp, 'EventGraph')
    # --- function HideOldArena ---
    g = fgraph(bp, 'HideOldArena', True)
    en = entry(g); en.set_node_pos(IP(0, 0))
    ga = T(g, 'Actor|GetAllActorsOfClass', 250, 0); link(exec_pin(en, True), None, exec_pin(ga), None)
    set_cls(ga, 'ActorClass', '/Script/Engine.StaticMeshActor')
    fe = T(g, 'Utilities|Array|ForEachLoop', 650, 0); link(exec_pin(ga, True), None, exec_pin(fe), None)
    link(ga, 'OutActors', fe, 'Array')
    elem = pin(fe, 'Array Element', True)
    smc = T(g, 'Class|StaticMeshActor|GetStaticMeshComponent', 700, 420); link(elem, None, smc, 'self')
    smh = T(g, 'Class|StaticMeshComponent|GetStaticMesh', 950, 420); link(dout(smc), None, smh, 'self')
    on = T(g, 'Utilities|GetObjectName', 1200, 420); link(dout(smh), None, on, 'Object')
    ct = node(g, find_tid(g, 'Contains', 'Array', avoid=['String', 'Text', 'Name', 'Set', 'Map']), 1450, 420)
    link(G(g, 'HideMeshes', 1250, 600), None, ct, 'TargetArray'); link(dout(on), None, ct, 'ItemToFind')
    al = T(g, 'Transformation|GetActorLocation', 1200, 760); link(elem, None, al, 'self')
    ib = node(g, find_tid(g, 'IsPointInBox', 'IsPointInBox'), 1450, 760)
    link(dout(al), None, ib, 'Point'); link(G(g, 'HideBoxCenter', 1250, 900), None, ib, 'BoxOrigin')
    link(G(g, 'HideBoxExtent', 1250, 1000), None, ib, 'BoxExtent')
    cond = bool_and(g, opin(ct, 'ReturnValue'), opin(ib, 'ReturnValue'), 1700, 600)
    br = branch(g, fe, 'LoopBody', cond, 1100, 0)
    hd = T(g, 'Rendering|SetActorHiddenInGame', 1900, 0); link(br, 'then', hd, 'execute'); link(elem, None, hd, 'self')
    setv(hd, 'bNewHidden', 'true')
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); _BlueprintCache.invalidate(bp)
    L('  HideOldArena built')
    # --- after BeginPlay ---
    bpl = [n for n in BT.find_nodes(eg, '') if isinstance(n, unreal.K2Node_Event) and str(n.get_node_title()).replace('\n', ' ').startswith('Event BeginPlay')]
    if bpl:
        ev = bpl[0]
        if [q for q in pin(ev, 'then', True).list_connected_pins() if T_(q.get_owning_node()) == 'hideoldarena']:
            L('  BeginPlay -> HideOldArena there')
        else:
            x, y = node_xy(ev)
            c = node(eg, find_tid(eg, 'HideOldArena', 'CallFunction|HideOldArena'), x + 40, y - 260)
            p = pin(ev, 'then', True); nxt = list(p.list_connected_pins())
            for q in nxt:
                p.break_single_pin_link(q)
            link(p, None, c, 'execute')
            for q in nxt:
                link(c, 'then', q, None)
            L('  BeginPlay ▷ HideOldArena ▷', [T_(q.get_owning_node()) for q in nxt])
    else:
        ev = node(eg, 'AddEvent|EventBeginPlay', 0, 56000)
        c = node(eg, find_tid(eg, 'HideOldArena', 'CallFunction|HideOldArena'), 300, 56000)
        link(ev, 'then', c, 'execute')
        L('  new Event BeginPlay ▷ HideOldArena')
    # --- PrepareExitDoor: Branch (WallDoor) ---
    g2 = BT.get_graph(bp, 'PrepareExitDoor') if 'PrepareExitDoor' in [x.get_name() for x in BT.list_graphs(bp)] else None
    if g2 is None:
        raise RuntimeError('no PrepareExitDoor')
    en2 = entry(g2)
    first = [q.get_owning_node() for q in exec_pin(en2, True).list_connected_pins()]
    if first and T_(first[0]) == 'branch':
        L('  PrepareExitDoor WallDoor branch there')
    else:
        x, y = node_xy(en2)
        p = exec_pin(en2, True); nxt = list(p.list_connected_pins())
        for q in nxt:
            p.break_single_pin_link(q)
        br2 = branch(g2, p, None, G(g2, 'WallDoor', x + 100, y + 600), x + 200, y + 700)
        for q in nxt:
            link(br2, 'else', q, None)
        s0 = SET(g2, br2, 'then', 'DoorBaseYaw', x + 500, y + 700, lit='0.0')
        prev = s0
        for k, cn in enumerate(('ExitLeaf', 'DoorGlow')):
            sv = node(g2, find_tid(g2, 'SetVisibility', 'Rendering|SetVisibility'), x + 800 + 350 * k, y + 700)
            link(prev, 'then', sv, 'execute'); link(G(g2, cn, x + 700 + 350 * k, y + 900), None, sv, 'self')
            setv(sv, 'bNewVisibility', 'true')
            prev = sv
        L('  PrepareExitDoor: Branch (WallDoor) ▷ DoorBaseYaw 0 ▷ ExitLeaf + DoorGlow visible / else the old path')
def T_(n):
    return re.sub(r'[\s_]', '', str(n.get_node_title()).split('\n')[0]).lower()
import re

# ---------------- save / check ----------------
def step_save():
    bp = unreal.load_asset(ARENA)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    st = str(bp.get_editor_property('status'))
    errs = []
    for gname in ['EventGraph', 'HideOldArena', 'PrepareExitDoor', 'ExitUpdate', 'VentUpdate', 'VentCamCut']:
        try:
            gg = BT.get_graph(bp, gname)
        except Exception:
            continue
        for n in BT.find_nodes(gg, ''):
            try:
                if n.get_editor_property('error_type') <= 1 and str(n.get_editor_property('error_msg')):
                    errs.append((gname, n.get_name(), str(n.get_editor_property('error_msg'))[:120]))
            except Exception:
                pass
    L('  compiled', st, 'errors', errs[:8])
    if 'ERROR' in st.upper() or errs:
        raise RuntimeError('BP_BossArena has errors - not saved')
    EAL.save_asset(ARENA, only_if_is_dirty=False)
    L('  saved BP_BossArena')
def step_check():
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    bp = unreal.load_asset(ARENA)
    for hh in sds.k2_gather_subobject_data_for_blueprint(bp):
        o = lib.get_object(lib.get_data(hh)); nm = str(lib.get_variable_name(lib.get_data(hh)))
        if nm.startswith(('Boss', 'Door', 'Exit', 'Vent', 'Shadow')) and isinstance(o, unreal.SceneComponent):
            m = o.static_mesh.get_name() if isinstance(o, unreal.StaticMeshComponent) and o.static_mesh else ''
            L('  check comp', nm, o.get_editor_property('relative_location'), o.get_editor_property('relative_scale3d'),
              'vis', o.get_editor_property('visible'), m)
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA + '.BP_BossArena_C'))
    for v in ('WallDoor', 'HideMeshes', 'HideBoxCenter', 'HideBoxExtent', 'VentCamLoc', 'VentCamFov', 'DoorOpenYaw'):
        try:
            L('  check var', v, cdo.get_editor_property(v))
        except Exception as ex:
            L('  check var', v, 'MISSING', str(ex)[:60])
    L('  check graphs', [x.get_name() for x in BT.list_graphs(bp) if x.get_name() in ('HideOldArena', 'PrepareExitDoor')])

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    L('map', w, 'steps', P['steps'], 'SW %.4f' % SW)
    for s in P['steps']:
        if s in ('comps', 'vars', 'graph', 'save') and w == 'L_MainStage':
            raise RuntimeError('open L_Home first (BP_BossArena is placed in L_MainStage)')
        L('step', s)
        {'fix': step_fix, 'comps': step_comps, 'vars': step_vars, 'graph': step_graph, 'save': step_save, 'check': step_check}[s]()
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
