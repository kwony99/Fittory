# build_boss46.py - boss step 4-6: drone crash fix + ending (door opens, bunny runs out, black fade, stage clear) (2026-11-22, HANDOFF.md 14-25)
# Editor Python, not during Play. Steps (P['steps']), each re-runnable:
#   'mesh'  : split the exit door mesh Industrial_Door_Closed (one welded shell: frame + leaf) with Geometry Script into
#             SM_ExitDoor_Leaf (triangles with all corners inside the local box |X|<=47.65, |Y|<=12.5, Z -96..80.6 = door leaf + hinges + both
#             handles + straps) and SM_ExitDoor_Frame (the rest) in the same StaticMeshes folder, same material, Nanite on like the level door,
#             no collision. Copies the full source mesh (285k triangles; the LOD0 seen by Python is the 9.4k Nanite fallback).
#             P['rewrite_mesh'] = True writes new triangles into the existing two assets (references stay); P['fresh_mesh'] = True deletes and
#             remakes them (only before BP_BossArena uses them)
#   'nanite': turn Nanite on for SM_ExitDoor_Leaf / SM_ExitDoor_Frame (StaticMeshEditorSubsystem) - the create option alone did not
#   'tex'   : Docs/UI_Source/Boss/textures/T_UI_StageClear_Title.png -> /Game/_Jelly/UI/Textures/GameOver (UI), T_FX_ExitGlow.png -> /Game/_Jelly/FX,
#             + /Game/_Jelly/FX/M_FX_ExitGlow (Unlit, Emissive = tex x Glow 6)
#   'clear' : WBP_GameOver: LineText + WindText marked as variables (nothing else changes) + /Game/_Jelly/UI/WBP_StageClear = child of
#             WBP_GameOver (same screen, Retry / GoHome / Enter key work the same) with variables WindLeft, WindTotal and function ApplyClear
#             (title picture, line, wind cells, dark vignette)
#   'comps' : BP_BossArena components ExitCam (camera), DoorHinge (scene) > ExitLeaf, ExitFrame, DoorGlow (plane + M_FX_ExitGlow), DoorLight (spot),
#             all hidden; placed on the level door (the game moves them onto the door again at run time)
#   'vars'  : BP_BossArena variables for 4-6 + class defaults (crash poses, exit path, camera shots, door, fade) - see D below
#   'graph' : BP_BossArena functions FindExitDoor, PrepareExitDoor, ExitUpdate(Dt) + events DroneDefeated (rebuilt: new crash pose),
#             ExitSequence, ShowStageClear (EventGraph Y 48000 / 51500; DroneDefeated keeps its place)
#   'patch' : Event Tick: ... HitUpdate -> ExitUpdate -> (old) Branch WindOn (skipped when already done)
#   'save'  : compile + ErrorMsg check of every node -> save BP_BossArena only with 0 errors
#   'sync'  : log (and fix if different) the open level's BP_BossArena instance values of the new Instance Editable variables
#   Crash poses come from Saved/ClaudeSurvey/b46/drone_verts.json (hull of all drone meshes): resting faces of the hull + a search that keeps
#   the drone out of the middle lane (|Y| > 140), the parts boxes and rails, inside the boss camera, lowest point on the deck (Z 358) + 1.
#   Order used on 11/22: mesh -> tex -> clear -> comps -> vars -> graph + patch + save -> sync.
#   Polish run (same day, after the first Play test): clear + vars + graph + patch + save again with
#     - ending shots: boss camera ("지금이야 뛰어!!") -> door shot (user picture 3 = ShotB, the door opens, light, rumble; the bunny starts
#       running DoorLeadTime later) -> shot A (user picture 2, near the door looking back, follows the bunny) -> shot C (new: low behind the
#       bunny at the foot of the stairs, follows it into the light) -> black fade -> stage clear -> fade in
#     - door opens 110 deg (the leaf stays out of shot A), the path ends behind the light plane (the bunny runs into the light)
#     - door light 600 -> 350 cd; leaf box |Y| 9.6 -> 12.5 (mesh step with P['rewrite_mesh']: no floating back handle / straps in the doorway)
#     - no smoke puff in the air where the drone was hit (it stayed there while the drone fell away); smoke only from the wreck
#     - stage clear vignette black (the damage vignette texture is red, so a warm tint still looked red)
#   If a graph / patch step fails, every node it made is deleted again (P['rollback'] = False keeps them for looking).
# Run: py P={'steps':['mesh']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_boss46.py',encoding='utf-8').read())
# Log 'CLAUDE| B46'
import unreal, json, math, traceback
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['mesh'])
HB = '/Game/_Jelly/Blueprints'
UIP = '/Game/_Jelly/UI'
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType, _BlueprintCache
def L(*a):
    unreal.log('CLAUDE| B46 ' + ' '.join(str(x) for x in a))
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
UMG = unreal.get_default_object(unreal.UMGToolSet)
IN, OUT = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT
def IP(x, y):
    return unreal.IntPoint(int(x), int(y))
def pins(node, d):
    return [p for p in node.list_all_pins() if p.get_pin_direction() == d]
def pin(node, name, out=False):
    for p in pins(node, OUT if out else IN):
        if str(p.get_pin_name()) == name:
            return p
    raise RuntimeError('pin %s (%s) not on %s; have %s' % (name, 'out' if out else 'in', node.get_node_title(),
                       [str(p.get_pin_name()) for p in pins(node, OUT if out else IN)]))
def opin(node, prefix):
    for p in pins(node, OUT):
        if str(p.get_pin_name()).startswith(prefix):
            return p
    raise RuntimeError('no out pin %s* on %s; have %s' % (prefix, node.get_node_title(), [str(p.get_pin_name()) for p in pins(node, OUT)]))
def exec_pin(node, out=False):
    # macros like Increment Int name their exec pins ' ' -> find by pin category
    for p in pins(node, OUT if out else IN):
        nm = str(p.get_pin_name()).strip()
        if nm in ('', 'execute', 'exec', 'then'):
            return p
        try:
            if 'exec' in str(p.get_pin_type_display_string()).lower():
                return p
        except Exception:
            pass
    raise RuntimeError('no exec pin on ' + node.get_node_title())
def link(a, an, b, bn):
    pa = a if isinstance(a, unreal.BlueprintGraphPin) else pin(a, an, True)
    pb = b if isinstance(b, unreal.BlueprintGraphPin) else pin(b, bn)
    if not pa.try_create_connection(pb):
        raise RuntimeError('link failed %s.%s -> %s.%s' % (pa.get_owning_node().get_node_title(), pa.get_pin_name(),
                                                           pb.get_owning_node().get_node_title(), pb.get_pin_name()))
def setv(node, name, value):
    value = str(value)
    if value.startswith('/Script/') or value.endswith('_C'):
        unreal.load_class(None, value)          # class pins only take loaded classes
    elif value.startswith('/Game/'):
        unreal.load_object(None, value)         # object pins (textures, anims) only take loaded assets
    p = pin(node, name)
    if not p.set_pin_value(value):
        raise RuntimeError('set failed %s.%s = %s' % (node.get_node_title(), name, value))
    if value.startswith('/') and not str(p.get_pin_value()):
        raise RuntimeError('object pin kept empty %s.%s = %s' % (node.get_node_title(), name, value))
_tid = {}
def find_tid(graph, filt, must=None, avoid=None, ctx=None):
    key = (graph.get_path_name(), filt, must)   # per graph: self functions / variables differ between blueprints
    if key in _tid:
        return _tid[key]
    ctxp = [BT._pin_to_id(ctx)] if ctx is not None else []
    ids = [str(t) for t in BT.find_node_types(graph, filt, ctxp)]
    cand = [t for t in ids if (must is None or must in t) and not (avoid and any(a in t for a in avoid))]
    if not cand:
        raise RuntimeError('no node type for %s (%s); got %s' % (filt, must, ids[:15]))
    cand.sort(key=len)
    _tid[key] = cand[0]
    L('type', filt, '->', cand[0], '(of %d)' % len(cand))
    return cand[0]
MADE = []   # nodes made by this run (deleted again if a graph step fails)
def node(graph, tid, x, y):
    # BT.create_node does not raise when the type does not exist: it logs a warning and gives None
    n = BT.create_node(graph, tid, IP(x, y))
    if n is None:
        raise RuntimeError('could not create node ' + tid)
    MADE.append(n)
    return n
def compile_save(bp, path):
    BT.compile_blueprint(bp)
    EAL.save_asset(path, only_if_is_dirty=False)
def new_bp(name, parent_cls, factory=None):
    path = HB + '/' + name
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path), path, False
    if factory is not None:
        bp = AT.create_asset(name, HB, unreal.Blueprint, factory)
    else:
        bp = BT.create(HB, name, parent_cls.static_class())
    return bp, path, True
def clear_graph(graph, keep_entry=False):
    nodes = list(BT.find_nodes(graph, ''))
    n = 0
    for nd in nodes:
        if keep_entry and isinstance(nd, (unreal.K2Node_FunctionEntry, unreal.K2Node_FunctionResult)):
            continue
        try:
            BT.delete_node(nd); n += 1
        except Exception as ex:
            L('delete failed', nd.get_node_title(), ex)
    return n
def var_names(bp, graph=None):
    return [str(getattr(v, 'name', v)) for v in BT.list_variables(bp, graph)]
def ensure_var(bp, name, kind, cls=None, array=False, editable=False):
    if name not in var_names(bp):
        ct = ContainerType.ARRAY if array else None
        if kind == 'obj':
            BT.add_object_variable(bp, name, cls if isinstance(cls, unreal.Class) else cls.static_class(), None, ct)
        else:
            BT.add_variable(bp, name, kind, None, ct)
    if editable:
        BT.set_variable_instance_editable(bp, name, True)
def fgraph(bp, name, rebuild):
    # function graph (made if missing); rebuild clears its body but keeps entry/result nodes
    g = BT.add_function_graph(bp, name)
    if rebuild:
        clear_graph(g, keep_entry=True)
    return g
def fparam(g, name, kind, out=False, cls=None):
    # add a function param once
    try:
        if kind == 'obj':
            BT.add_object_function_param(g, name, cls, not out)
        else:
            BT.add_function_param(g, name, kind, not out)
    except RuntimeError as ex:
        if 'already exists' not in str(ex):
            raise
def entry(g):
    return [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_FunctionEntry)][0]
def result(g):
    r = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_FunctionResult)]
    return r[0] if r else None
def disp(var):
    # bool variables 'bName' show as 'Name' in node titles (pins keep 'bName')
    return var[1:] if len(var) > 1 and var[0] == 'b' and var[1].isupper() else var
def self_tid(g, kind, var):
    var = disp(var)
    try:
        return find_tid(g, kind + var, 'Variables|Default|' + kind + var)
    except RuntimeError:
        ids = [str(t) for t in BT.find_node_types(g, kind + var, [])]
        cand = sorted([t for t in ids if t.startswith('Variables|') and t.endswith('|' + kind + var)], key=len)
        if not cand:
            raise RuntimeError('no %s node for %s; got %s' % (kind, var, ids[:12]))
        _tid[(g.get_path_name(), kind + var, 'Variables|Default|' + kind + var)] = cand[0]
        L('type', kind + var, '->', cand[0])
        return cand[0]
def get_self(g, var, x, y):
    # own variable: 'Variables|Default|GetX' (widget variables of a WBP are 'Variables|<WBP name>|GetX' -> search)
    try:
        return node(g, 'Variables|Default|Get' + disp(var), x, y)
    except (AssertionError, RuntimeError):
        return node(g, self_tid(g, 'Get', var), x, y)
def set_self(g, var, x, y):
    try:
        return node(g, 'Variables|Default|Set' + disp(var), x, y)
    except (AssertionError, RuntimeError):
        return node(g, self_tid(g, 'Set', var), x, y)
def get_ext(g, var, ctx_pin, x, y, cls_tag):
    # variable of another blueprint (target pin 'self' = the object)
    try:
        t = find_tid(g, 'Get' + disp(var), cls_tag)
    except RuntimeError:
        t = find_tid(g, 'Get' + disp(var), None, ['Variables|Default'], ctx=ctx_pin)
    n = node(g, t, x, y)
    link(ctx_pin, None, n, 'self')
    return n
def set_ext(g, var, ctx_pin, x, y, cls_tag):
    try:
        t = find_tid(g, 'Set' + disp(var), cls_tag)
    except RuntimeError:
        t = find_tid(g, 'Set' + disp(var), None, ['Variables|Default'], ctx=ctx_pin)
    n = node(g, t, x, y)
    link(ctx_pin, None, n, 'self')
    return n
def call(g, fname, must, x, y):
    return node(g, find_tid(g, fname, must), x, y)
# ---------------- UMG helpers (from build_home_ui.py, design px 1920x1080) ----------------
VIS_HTI = unreal.SlateVisibility.HIT_TEST_INVISIBLE
VIS_SHTI = unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE
VIS_COL = unreal.SlateVisibility.COLLAPSED
def V2S(x, y):
    v = unreal.DeprecateSlateVector2D()
    try:
        v.set_editor_property('x', float(x)); v.set_editor_property('y', float(y))
    except Exception:
        v.import_text('(X=%f,Y=%f)' % (float(x), float(y)))
    return v
def lin(c):
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    a = c[3] if len(c) > 3 else 1.0
    return unreal.LinearColor(f(c[0]), f(c[1]), f(c[2]), float(a))
def scol(c):
    sc = unreal.SlateColor(); sc.set_editor_property('specified_color', lin(c)); return sc
def rounded_brush(fill, outline=None, ow=1.5, r=12):
    b = unreal.SlateBrush()
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX)
    b.set_editor_property('tint_color', scol(fill))
    o = unreal.SlateBrushOutlineSettings()
    o.set_editor_property('corner_radii', unreal.Vector4(r, r, r, r))
    o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS)
    if outline:
        o.set_editor_property('color', scol(outline)); o.set_editor_property('width', float(ow))
    else:
        o.set_editor_property('color', scol((0, 0, 0, 0.0))); o.set_editor_property('width', 0.0)
    b.set_editor_property('outline_settings', o)
    return b
def image_brush(t, size):
    b = unreal.SlateBrush()
    b.set_editor_property('resource_object', t)
    b.set_editor_property('image_size', V2S(size[0], size[1]))
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE)
    b.set_editor_property('tint_color', scol((255, 255, 255, 1.0)))
    return b
def anchor_data(off, amin, amax, align):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(*amin)); an.set_editor_property('maximum', unreal.Vector2D(*amax))
    ad.set_editor_property('anchors', an)
    ad.set_editor_property('alignment', unreal.Vector2D(*align))
    return ad
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
def wbp_widgets(wbp):
    W = {}
    res = UMG.call_method('GetWidgets', (wbp,))
    for info in res.get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w
    return W
def slot_canvas(w, off, amin=(0, 0), amax=(0, 0), align=(0, 0), auto=False):
    sl = w.get_editor_property('slot')
    sl.set_editor_property('layout_data', anchor_data(off, amin, amax, align))
    sl.set_editor_property('auto_size', auto)
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
SRC_TEX = ROOT + 'Docs/UI_Source/Boss/textures/'
ANIMS = '/Game/_SourceArt/bunny_v3/Anims/'
ARENA = HB + '/BP_BossArena'
DOOR_DIR = '/Game/_Jelly/Props/Industrial_Door_Closed/StaticMeshes'
DOOR_MESH = DOOR_DIR + '/Industrial_Door_Closed'
DOOR_MAT = '/Game/_Jelly/Props/Industrial_Door_Closed/Materials/Industrial_Door_Closed_material_0'
LEAF = DOOR_DIR + '/SM_ExitDoor_Leaf'
FRAME = DOOR_DIR + '/SM_ExitDoor_Frame'
GLOWT = '/Game/_Jelly/FX/T_FX_ExitGlow'
GLOWM = '/Game/_Jelly/FX/M_FX_ExitGlow'
GO = UIP + '/WBP_GameOver'
SC = UIP + '/WBP_StageClear'
TITLE_TEX = UIP + '/Textures/GameOver/T_UI_StageClear_Title'
CELL_ON = UIP + '/Textures/Tutorial/T_UI_Gauge_Cell_Orange'
CELL_OFF = UIP + '/Textures/Tutorial/T_UI_Gauge_Cell_Gray'
# door mesh units (before the x9.3 actor scale). |Y| was 9.6 first: the back handle and the straps stick out to 11.3, stayed in the
# frame mesh and floated in the open doorway. boss46_leafbox_probe.py: the opening's triangle count stops growing at |Y| 11.5 (187,330)
LEAF_BOX = ((-47.65, -12.5, -96.0), (47.65, 12.5, 80.6))
# tunables = class defaults of BP_BossArena ('vars'); rotations are (roll, pitch, yaw)
D = dict(
    CrashPopUp=(-30.0, -60.0, 160.0), CrashPopRot=(14.0, -8.0, 140.0),
    CrashImpactLoc=(51050.0, -400.0, 562.3), CrashImpactRot=(34.0, 10.0, 128.0),
    CrashBounceLoc=(51062.5, -400.0, 568.9), CrashBounceRot=(26.92, 13.4, 125.48),
    CrashRestLoc=(51075.0, -400.0, 485.6), CrashRestRot=(19.83, 16.79, 122.96),
    ExitLine='지금이야 뛰어!!', ExitRunSpeed=520.0, RunAnimRate=1.2,
    # bunny path (world). Points 0 and 1 keep the bunny's own Z (arena deck); 2-4 = stairs (step noses), 5 = floor, 6 = behind the light plane
    # (X 52939, in front of the wall X 52942) so the bunny runs into the light and is hidden by it
    ExitPath=[(51100.0, 0.0, 0.0), (51530.0, 0.0, 0.0), (51630.0, 0.0, 334.0), (52030.0, 0.0, 10.0), (52090.0, 0.0, -8.0),
              (52700.0, 0.0, -8.0), (53150.0, 0.0, -8.0)],
    DoorOpenTime=1.6, DoorOpenYaw=-110.0, DoorLightMax=350.0,     # 600 washed the floor out in shot C (the level has fixed exposure)
    DoorHingeLocal=(-47.6, -10.0, 0.0), DoorGlowLocal=(0.0, 3.4, -7.0), DoorLightLocal=(0.0, 1.5, 25.0),
    ExitDoorMeshName='Industrial_Door_Closed',
    # ExitCutDelay: boss camera time after the line; DoorLeadTime: door shot time before the bunny starts running
    ExitCutDelay=0.7, DoorLeadTime=0.55,
    # shot B = door shot while the door opens (user picture 3), shot A = near the door looking back (user picture 2, follows the bunny),
    # shot C = low behind the bunny at the foot of the stairs (follows the bunny into the light)
    ShotALoc=(52700.0, -480.0, 760.0), ShotAFov=70.0, ShotBLoc=(51616.4, -1099.5, 796.9), ShotBRot=(0.0, -0.9, 40.0), ShotBFov=90.0,
    ShotCLoc=(51720.0, -320.0, 330.0), ShotCFov=60.0,
    CamTrackSpeed=5.0, CamLookZ=90.0, FadeTime=0.9)
D.update(P.get('vals', {}))
V = unreal.Vector
def rot3(t):
    return unreal.Rotator(roll=float(t[0]), pitch=float(t[1]), yaw=float(t[2]))
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def level_actor(cls_path=None, mesh_name=None):
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if cls_path and a.get_class().get_path_name() == cls_path:
            return a
        if mesh_name and isinstance(a, unreal.StaticMeshActor):
            sm = a.static_mesh_component.static_mesh
            if sm and sm.get_name() == mesh_name:
                return a
    return None
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    def nanite_on(sm):
        # Nanite like the level door (the 'enable_nanite' create option alone left the first meshes without it)
        ns = sm.get_editor_property('nanite_settings')
        if not ns.get_editor_property('enabled'):
            ns.set_editor_property('enabled', True)
            unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(sm, ns, True)
        L('nanite', sm.get_name(), sm.get_editor_property('nanite_settings').get_editor_property('enabled'), 'LOD0 tris', sm.get_num_triangles(0))
    # ================= Nanite on for the two door meshes (existing assets) =================
    if 'nanite' in P['steps']:
        for path in (LEAF, FRAME):
            sm = unreal.load_asset(path)
            nanite_on(sm)
            EAL.save_asset(path, only_if_is_dirty=False)
    # ================= exit door split (Geometry Script) =================
    if 'mesh' in P['steps']:
        GSA = unreal.GeometryScript_AssetUtils
        GSS = unreal.GeometryScript_MeshSelection
        GSE = unreal.GeometryScript_MeshEdits
        GSN = unreal.GeometryScript_NewAssetUtils
        src = unreal.load_asset(DOOR_MESH)
        dmat = unreal.load_asset(DOOR_MAT)
        if src is None or dmat is None:
            raise RuntimeError('door mesh / material not found')
        bx = unreal.Box()
        bx.set_editor_property('min', V(*LEAF_BOX[0]))
        bx.set_editor_property('max', V(*LEAF_BOX[1]))
        try:
            bx.set_editor_property('is_valid', True)
        except Exception:
            bx.set_editor_property('is_valid', 1)
        for path, keep_leaf in ((LEAF, True), (FRAME, False)):
            nm = path.split('/')[-1]
            into = None
            if EAL.does_asset_exist(path):
                if P.get('rewrite_mesh'):
                    # write the new triangles into the existing asset (BP_BossArena ExitLeaf / ExitFrame keep pointing at it)
                    into = unreal.load_asset(path)
                elif not P.get('fresh_mesh'):
                    L('mesh exists', nm)
                    continue
                else:
                    EAL.delete_asset(path)
            dm = unreal.new_object(unreal.DynamicMesh)
            r = GSA.copy_mesh_from_static_mesh(src, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
            dm = r[0] if isinstance(r, tuple) else r
            # triangles with all 3 corners in the box = the leaf. Leaf mesh: delete the rest (inverted selection).
            # Frame mesh: delete the leaf triangles. (select_mesh_elements_in_box(invert=True) would keep the boundary triangles in both meshes)
            r = GSS.select_mesh_elements_in_box(dm, bx, unreal.GeometryScriptMeshSelectionType.TRIANGLES, False, 3)
            sel = r[1] if isinstance(r, tuple) else r
            if keep_leaf:
                r = GSS.invert_mesh_selection(dm, sel)
                sel = r[1] if isinstance(r, tuple) else r
            r = GSE.delete_selected_triangles_from_mesh(dm, sel)
            ndel = r[1] if isinstance(r, tuple) else r
            if into is not None:
                o = unreal.GeometryScriptCopyMeshToAssetOptions()
                o.set_editor_property('enable_recompute_normals', False)
                o.set_editor_property('enable_recompute_tangents', True)
                o.set_editor_property('replace_materials', False)
                try:
                    r = GSA.copy_mesh_to_static_mesh(dm, into, o, unreal.GeometryScriptMeshWriteLOD())
                except TypeError:
                    r = GSA.copy_mesh_to_static_mesh(dm, into, o, unreal.GeometryScriptMeshWriteLOD(), True)
                L('mesh rewrite', nm, 'outcome', r)
                if bool(P.get('nanite', True)):
                    nanite_on(into)
                EAL.save_asset(path, only_if_is_dirty=False)
                b = into.get_bounds()
                L('mesh', nm, 'deleted', ndel, 'tris', into.get_num_triangles(0), 'origin', v3(b.origin), 'extent', v3(b.box_extent),
                  'nanite', into.get_editor_property('nanite_settings').get_editor_property('enabled'))
                continue
            o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
            o.set_editor_property('enable_recompute_normals', False)
            o.set_editor_property('enable_recompute_tangents', True)
            o.set_editor_property('enable_nanite', bool(P.get('nanite', True)))   # the level door is Nanite too
            o.set_editor_property('enable_collision', False)
            r = GSN.create_new_static_mesh_asset_from_mesh(dm, path, o)
            sm = r[0] if isinstance(r, tuple) else r
            if sm is None:
                raise RuntimeError('could not make ' + nm + ' ' + str(r))
            try:
                sm.set_material(0, dmat)
            except Exception as ex:
                L('set_material', ex)
                sms = list(sm.get_editor_property('static_materials'))
                if sms:
                    sms[0].set_editor_property('material_interface', dmat)
                    sm.set_editor_property('static_materials', sms)
            if bool(P.get('nanite', True)):
                nanite_on(sm)
            EAL.save_asset(path, only_if_is_dirty=False)
            b = sm.get_bounds()
            L('mesh', nm, 'deleted', ndel, 'tris', sm.get_num_triangles(0), 'origin', v3(b.origin), 'extent', v3(b.box_extent),
              'mat', [m.get_editor_property('material_interface').get_name() if m.get_editor_property('material_interface') else None
                      for m in sm.get_editor_property('static_materials')])
    # ================= textures + exit glow material =================
    if 'tex' in P['steps']:
        MEL = unreal.MaterialEditingLibrary
        for name, dest, ui in [('T_UI_StageClear_Title', UIP + '/Textures/GameOver', True), ('T_FX_ExitGlow', '/Game/_Jelly/FX', False)]:
            t = unreal.AssetImportTask()
            t.filename = SRC_TEX + name + '.png'; t.destination_path = dest; t.destination_name = name
            t.automated = True; t.save = False; t.replace_existing = True
            AT.import_asset_tasks([t])
            tex = unreal.load_asset(dest + '/' + name)
            if tex is None:
                raise RuntimeError('import failed ' + name)
            if ui:
                tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
                tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
                tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
                tex.set_editor_property('never_stream', True)
            tex.set_editor_property('srgb', True)
            L('tex', name, EAL.save_asset(dest + '/' + name, only_if_is_dirty=False), tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
        if not EAL.does_asset_exist(GLOWM):
            mat = AT.create_asset('M_FX_ExitGlow', '/Game/_Jelly/FX', unreal.Material, unreal.MaterialFactoryNew())
            mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
            ts = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
            ts.set_editor_property('parameter_name', 'GlowTex')
            ts.set_editor_property('texture', unreal.load_asset(GLOWT))
            gl = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 260)
            gl.set_editor_property('parameter_name', 'Glow'); gl.set_editor_property('default_value', float(P.get('glow', 6.0)))
            m = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -380, 60)
            MEL.connect_material_expressions(ts, 'RGB', m, 'A'); MEL.connect_material_expressions(gl, '', m, 'B')
            MEL.connect_material_property(m, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            MEL.recompile_material(mat)
            L('glow material saved', EAL.save_asset(GLOWM, only_if_is_dirty=False))
        elif 'glow' in P:
            mat = unreal.load_asset(GLOWM)
            em = MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            sp_ = [x for x in MEL.get_inputs_for_material_expression(mat, em) if isinstance(x, unreal.MaterialExpressionScalarParameter)]
            sp_[0].set_editor_property('default_value', float(P['glow']))
            MEL.recompile_material(mat)
            L('glow', P['glow'], EAL.save_asset(GLOWM, only_if_is_dirty=False))
    # ================= stage clear screen (child of WBP_GameOver) =================
    if 'clear' in P['steps']:
        wgo = unreal.load_asset(GO)
        gog = BT.get_graph(wgo, 'EventGraph')
        Wgo = wbp_widgets(wgo)
        go_changed = False
        for nm in ('LineText', 'WindText'):
            have_var = [t for t in BT.find_node_types(gog, 'Get' + nm, []) if str(t).endswith('|Get' + nm)]
            if not have_var:
                UMG.call_method('ToggleWidgetAsVariable', (wgo, Wgo[nm], True))
                L('WBP_GameOver variable on', nm)
                go_changed = True
        if go_changed:
            unreal.BlueprintEditorLibrary.compile_blueprint(wgo)
            _BlueprintCache.invalidate(wgo)
        for nm in ('LineText', 'WindText', 'Title', 'Vignette', 'Cell1', 'Cell5'):
            if not [t for t in BT.find_node_types(gog, 'Get' + nm, []) if str(t).endswith('|Get' + nm)]:
                raise RuntimeError('WBP_GameOver widget is not a variable: ' + nm)
        if go_changed:
            EAL.save_asset(GO, only_if_is_dirty=False)
        else:
            L('WBP_GameOver already has the variables - not saved again')
        if EAL.does_asset_exist(SC):
            wsc = unreal.load_asset(SC)
        else:
            f = unreal.WidgetBlueprintFactory()
            f.set_editor_property('parent_class', unreal.load_class(None, GO + '.WBP_GameOver_C'))
            wsc = AT.create_asset('WBP_StageClear', UIP, unreal.WidgetBlueprint, f)
            L('WBP_StageClear made (parent WBP_GameOver)')
        ensure_var(wsc, 'WindLeft', 'int')
        ensure_var(wsc, 'WindTotal', 'int')
        unreal.BlueprintEditorLibrary.compile_blueprint(wsc)
        g = fgraph(wsc, 'ApplyClear', True)
        unreal.BlueprintEditorLibrary.compile_blueprint(wsc)
        _BlueprintCache.invalidate(wsc)
        g = BT.get_graph(wsc, 'ApplyClear')
        def wget(var, x, y):
            ids = [str(t) for t in BT.find_node_types(g, 'Get' + var, [])]
            cand = sorted([t for t in ids if t.endswith('|Get' + var) and (t.startswith('Variables|') or 'WBPStageClear' in t or 'WBPGameOver' in t)], key=len)
            if not cand:
                raise RuntimeError('no getter for ' + var + ' ' + str(ids[:10]))
            n = node(g, cand[0], x, y)
            for p in pins(n, OUT):
                if 'exec' not in str(p.get_pin_type_display_string()).lower():
                    return p
        IMG = unreal.Image.static_class()
        def wfn(prev, filt, must, tgt, x, y, cls=None, **pv):
            # cls: declaring class when several widget classes share the type id (Image / Border SetBrushFromTexture ...)
            tid = find_tid(g, filt, must, ctx=tgt)
            if cls is not None:
                n = BT.create_node(g, tid, IP(x, y), cls)
                if n is None:
                    raise RuntimeError('could not create node %s (%s)' % (tid, cls.get_name()))
                MADE.append(n)
            else:
                n = node(g, tid, x, y)
            if prev is not None:
                pa = exec_pin(prev, True)
                if not pa.try_create_connection(exec_pin(n)):
                    raise RuntimeError('exec link failed ' + str(prev.get_node_title()) + ' -> ' + str(n.get_node_title()))
            link(tgt, None, n, 'self')
            for k, v in pv.items():
                if isinstance(v, unreal.BlueprintGraphPin):
                    link(v, None, n, k)
                else:
                    setv(n, k, v)
            return n
        def pure(filt, must, x, y, **pv):
            n = node(g, find_tid(g, filt, must), x, y)
            for k, v in pv.items():
                if isinstance(v, unreal.BlueprintGraphPin):
                    link(v, None, n, k)
                else:
                    setv(n, k, v)
            return pin(n, 'ReturnValue', True)
        en = entry(g); en.set_node_pos(IP(0, 0))
        tt = wget('Title', 100, 300)
        a1 = wfn(en, 'SetBrushfromTexture', 'Appearance|SetBrushfromTexture', tt, 300, 0, cls=IMG, Texture=TITLE_TEX + '.T_UI_StageClear_Title', bMatchSize='false')
        cs = pure('SlotasCanvasSlot', 'Slot|SlotasCanvasSlot', 500, 300, Widget=wget('Title', 350, 450))
        a2 = wfn(a1, 'SetSize', 'Layout|CanvasSlot|SetSize', cs, 750, 0, InSize='(X=%f,Y=%f)' % tuple(P.get('title_size', (1200.0, 220.0))))
        a3 = wfn(a2, 'SetText(Text)', 'Widget|SetText(Text)', wget('LineText', 1000, 300), 1200, 0,
                 InText=P.get('clear_line', '드론을 쓰러뜨리고 공장을 탈출했어! 정말 멋졌어!'))
        wl = wget('WindLeft', 1300, 700)
        s1 = pure('ToString(Integer)', 'Utilities|String|ToString(Integer)', 1500, 700, InInt=wl)
        ap1 = pure('Append', 'Utilities|String|Append', 1700, 600, A='남은 태엽 ', B=s1)
        ap2 = pure('Append', 'Utilities|String|Append', 1900, 600, A=ap1, B=' / ')
        s2 = pure('ToString(Integer)', 'Utilities|String|ToString(Integer)', 1700, 800, InInt=wget('WindTotal', 1500, 850))
        ap3 = pure('Append', 'Utilities|String|Append', 2100, 650, A=ap2, B=s2)
        tx = pure('ToText(String)', 'Utilities|Text|ToText(String)', 2300, 650, InString=ap3)
        a4 = wfn(a3, 'SetText(Text)', 'Widget|SetText(Text)', wget('WindText', 1500, 300), 1700, 0, InText=tx)
        prev = a4; x = 2600
        for i in range(1, 6):
            ge = node(g, find_tid(g, 'GreaterEqual', 'Utilities|Operators|GreaterEqual(>=)'), x, 650)
            link(wget('WindLeft', x - 250, 650), None, ge, 'A'); setv(ge, 'B', str(i))
            so = pure('SelectObject', 'Utilities|SelectObject', x + 150, 450, A=CELL_ON + '.' + CELL_ON.split('/')[-1], B=CELL_OFF + '.' + CELL_OFF.split('/')[-1],
                      bSelectA=pin(ge, 'ReturnValue', True))
            prev = wfn(prev, 'SetBrushResourceObject', 'Appearance|SetBrushResourceObject', wget('Cell%d' % i, x, 300), x + 200, 0, cls=IMG, ResourceObject=so)
            x += 450
        # the vignette picture (T_UI_Damage_Vignette) is red, so only a dark tint keeps it from looking like the damage flash
        vg = P.get('clear_vignette', (0.0, 0.0, 0.0, 0.75))
        wfn(prev, 'SetColorandOpacity', 'Appearance|SetColorandOpacity', wget('Vignette', x, 300), x + 200, 0, cls=IMG,
            InColorAndOpacity='(R=%f,G=%f,B=%f,A=%f)' % tuple(vg))
        unreal.BlueprintEditorLibrary.compile_blueprint(wsc)
        errs = []
        for n in BT.find_nodes(g, ''):
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append([n.get_name(), str(n.get_node_title()), em[:160]])
        L('ApplyClear nodes', len(list(BT.find_nodes(g, ''))), 'errors', errs[:5])
        if errs:
            raise RuntimeError('WBP_StageClear compile errors - not saved')
        cdo = unreal.get_default_object(unreal.load_class(None, SC + '.WBP_StageClear_C'))
        cdo.set_editor_property('WindTotal', 5)
        unreal.BlueprintEditorLibrary.compile_blueprint(wsc)
        L('WBP_StageClear saved', EAL.save_asset(SC, only_if_is_dirty=False))
    # ================= BP_BossArena components =================
    if 'comps' in P['steps']:
        sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        lib = unreal.SubobjectDataBlueprintFunctionLibrary
        bp = unreal.load_asset(ARENA)
        door = level_actor(mesh_name='Industrial_Door_Closed')
        arena_a = level_actor(cls_path=ARENA + '.BP_BossArena_C')
        if door is None or arena_a is None:
            raise RuntimeError('level door / BP_BossArena not found in the open level')
        ML = unreal.MathLibrary
        dxf = door.get_actor_transform(); axf = arena_a.get_actor_transform()
        door_rel = ML.make_relative_transform(dxf, axf)
        hinge_w = ML.transform_location(dxf, V(*D['DoorHingeLocal']))
        hinge_rel = unreal.Transform(ML.inverse_transform_location(axf, hinge_w), door_rel.rotation.rotator(), V(1.0, 1.0, 1.0))
        leaf_rel = ML.make_relative_transform(door_rel, hinge_rel)
        glow_rel = ML.inverse_transform_location(axf, ML.transform_location(dxf, V(*D['DoorGlowLocal'])))
        light_rel = ML.inverse_transform_location(axf, ML.transform_location(dxf, V(*D['DoorLightLocal'])))
        def handles():
            have = {}
            for h in sds.k2_gather_subobject_data_for_blueprint(bp):
                have[str(lib.get_variable_name(lib.get_data(h)))] = h
            return have
        have = handles()
        def comp(name, cls, parent):
            h = have.get(name)
            if h is None:
                h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=have[parent], new_class=cls, blueprint_context=bp))
                sds.rename_subobject(h, unreal.Text(name))
                have[name] = h
                L('comp added', name, 'fail:', fail)
            return lib.get_object(lib.get_data(h))
        def basic(c, vis=False):
            c.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
            c.set_editor_property('visible', vis)
            if isinstance(c, unreal.PrimitiveComponent):
                c.set_collision_profile_name('NoCollision')
                c.set_editor_property('generate_overlap_events', False)
        def set_rel(c, xf):
            c.set_editor_property('relative_location', xf.translation)
            c.set_editor_property('relative_rotation', xf.rotation.rotator())
            c.set_editor_property('relative_scale3d', xf.scale3d)
        cam = comp('ExitCam', unreal.CameraComponent, 'DefaultSceneRoot')
        cam.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
        cam.set_editor_property('field_of_view', 70.0)
        cam.set_editor_property('relative_location', V(0.0, 0.0, 400.0))
        hg = comp('DoorHinge', unreal.SceneComponent, 'DefaultSceneRoot')
        hg.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
        set_rel(hg, hinge_rel)
        for nm, mesh, parent, xf in (('ExitLeaf', LEAF, 'DoorHinge', leaf_rel), ('ExitFrame', FRAME, 'DefaultSceneRoot', door_rel)):
            c = comp(nm, unreal.StaticMeshComponent, parent); basic(c)
            c.set_editor_property('static_mesh', unreal.load_asset(mesh))
            c.set_editor_property('override_materials', [unreal.load_asset(DOOR_MAT)])
            c.set_editor_property('cast_shadow', True)
            set_rel(c, xf)
        gw = comp('DoorGlow', unreal.StaticMeshComponent, 'DefaultSceneRoot'); basic(gw)
        gw.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Plane.Plane'))
        gw.set_editor_property('override_materials', [unreal.load_asset(GLOWM)])
        gw.set_editor_property('cast_shadow', False)
        gw.set_editor_property('relative_location', glow_rel)
        gw.set_editor_property('relative_rotation', unreal.Rotator(roll=0.0, pitch=90.0, yaw=0.0))   # plane faces -X (the arena), local X = up
        gw.set_editor_property('relative_scale3d', V(16.6, 9.1, 1.0))                               # 1660 high x 910 wide (door opening 1630 x 885)
        lt = comp('DoorLight', unreal.SpotLightComponent, 'DefaultSceneRoot'); basic(lt)
        lt.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
        lt.set_editor_property('intensity', 0.0)                 # ExitUpdate ramps it to DoorLightMax while the door opens
        lt.set_editor_property('attenuation_radius', 3500.0)
        lt.set_editor_property('inner_cone_angle', 22.0)
        lt.set_editor_property('outer_cone_angle', 52.0)
        lt.set_editor_property('light_color', unreal.Color(r=255, g=226, b=178, a=255))
        lt.set_editor_property('cast_shadows', True)
        lt.set_editor_property('relative_location', light_rel)
        lt.set_editor_property('relative_rotation', unreal.Rotator(roll=0.0, pitch=-32.0, yaw=180.0))   # out of the doorway, down to the stairs
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        L('comps', sorted(handles().keys()))
        L('door rel', v3(door_rel.translation), 'hinge rel', v3(hinge_rel.translation), 'leaf rel', v3(leaf_rel.translation),
          round(leaf_rel.rotation.rotator().yaw, 2), v3(leaf_rel.scale3d), 'glow rel', v3(glow_rel), 'light rel', v3(light_rel))
    # ================= BP_BossArena variables =================
    TUNE = ['CrashPopUp', 'CrashPopRot', 'CrashImpactLoc', 'CrashImpactRot', 'CrashBounceLoc', 'CrashBounceRot', 'CrashRestLoc', 'CrashRestRot',
            'ExitLine', 'ExitRunSpeed', 'RunAnim', 'RunAnimRate', 'ExitPath', 'DoorOpenTime', 'DoorOpenYaw', 'DoorLightMax', 'DoorHingeLocal',
            'DoorGlowLocal', 'DoorLightLocal', 'ExitDoorMeshName', 'ShotALoc', 'ShotAFov', 'ShotBLoc', 'ShotBRot', 'ShotBFov', 'CamTrackSpeed',
            'CamLookZ', 'FadeTime', 'ExitCutDelay', 'DoorLeadTime', 'ShotCLoc', 'ShotCFov']
    if 'vars' in P['steps']:
        bp = unreal.load_asset(ARENA)
        VARS = [('ExitOn', 'bool'), ('ExitT', 'float'), ('DoorOpening', 'bool'), ('DoorT', 'float'), ('DoorOpenTime', 'float'), ('DoorOpenYaw', 'float'),
                ('DoorBaseYaw', 'float'), ('DoorLightMax', 'float'), ('DoorHingeLocal', 'Vector'), ('DoorGlowLocal', 'Vector'), ('DoorLightLocal', 'Vector'),
                ('ExitDoorMeshName', 'string'), ('ExitRunSpeed', 'float'), ('RunAnimRate', 'float'), ('ExitStart', 'Vector'), ('ShotALoc', 'Vector'),
                ('ShotAFov', 'float'), ('ShotBLoc', 'Vector'), ('ShotBRot', 'Rotator'), ('ShotBFov', 'float'), ('CamTrack', 'bool'),
                ('CamTrackSpeed', 'float'), ('CamLookZ', 'float'), ('FadeTime', 'float'), ('ExitLine', 'string'),
                ('CrashPopUp', 'Vector'), ('CrashPopRot', 'Rotator'), ('CrashImpactLoc', 'Vector'), ('CrashImpactRot', 'Rotator'),
                ('CrashBounceLoc', 'Vector'), ('CrashBounceRot', 'Rotator'), ('CrashRestLoc', 'Vector'), ('CrashRestRot', 'Rotator'),
                ('ExitCutDelay', 'float'), ('DoorLeadTime', 'float'), ('ShotCLoc', 'Vector'), ('ShotCFov', 'float')]
        for nm, kind in VARS:
            if nm not in var_names(bp):
                BT.add_variable(bp, nm, kind, None, None)
        if 'ExitPath' not in var_names(bp):
            BT.add_variable(bp, 'ExitPath', 'Vector', None, ContainerType.ARRAY)
        for nm, cls in [('ExitDoorActor', unreal.Actor), ('RunAnim', unreal.AnimSequence)]:
            if nm not in var_names(bp):
                BT.add_object_variable(bp, nm, cls.static_class(), None, None)
        if 'StageClearWidget' not in var_names(bp):
            BT.add_object_variable(bp, 'StageClearWidget', unreal.load_class(None, SC + '.WBP_StageClear_C'), None, None)
        for nm in TUNE:
            BT.set_variable_instance_editable(bp, nm, True)
        BT.compile_blueprint(bp)
        cdo = unreal.get_default_object(unreal.load_class(None, ARENA + '.BP_BossArena_C'))
        for nm, val in D.items():
            if nm in ('CrashPopRot', 'CrashImpactRot', 'CrashBounceRot', 'CrashRestRot', 'ShotBRot'):
                cdo.set_editor_property(nm, rot3(val))
            elif nm == 'ExitPath':
                cdo.set_editor_property(nm, [V(*p) for p in val])
            elif isinstance(val, tuple):
                cdo.set_editor_property(nm, V(*val))
            else:
                cdo.set_editor_property(nm, val)
        cdo.set_editor_property('RunAnim', unreal.load_asset(ANIMS + 'A_Run_V3'))
        cdo.set_editor_property('ExitOn', False)
        cdo.set_editor_property('CamTrack', False)
        cdo.set_editor_property('DoorOpening', False)
        BT.compile_blueprint(bp)
        EAL.save_asset(ARENA, only_if_is_dirty=False)
        L('vars', [n for n in var_names(bp)][-40:])
        L('cdo', cdo.get_editor_property('CrashRestLoc'), cdo.get_editor_property('CrashRestRot'), len(cdo.get_editor_property('ExitPath')),
          cdo.get_editor_property('RunAnim'), cdo.get_editor_property('ExitLine'))
    ARENA_CLS = ARENA + '.BP_BossArena_C'
    TID = {
        'Branch': 'Utilities|FlowControl|Branch', 'IsValid': 'Utilities|IsValid', 'Delay': 'Utilities|FlowControl|Delay',
        'ForEach': 'Utilities|Array|ForEachLoop',
        'Add': 'Utilities|Operators|Add', 'Sub': 'Utilities|Operators|Subtract', 'Mul': 'Utilities|Operators|Multiply',
        'Div': 'Utilities|Operators|Divide', 'Eq': 'Utilities|Operators|Equal(==)', 'Lt': 'Utilities|Operators|Less(<)',
        'Ge': 'Utilities|Operators|GreaterEqual(>=)',
        'Or': 'Math|Boolean|ORBoolean', 'And': 'Math|Boolean|ANDBoolean', 'Not': 'Math|Boolean|NOTBoolean',
        'Sin': 'Math|Trig|Sin(Radians)', 'Cos': 'Math|Trig|Cos(Radians)', 'FMin': 'Math|Float|Min(Float)',
        'MakeVec': 'Math|Vector|MakeVector', 'SelVec': 'Math|Vector|SelectVector', 'VLerp': 'Math|Vector|Lerp(Vector)',
        'VLen': 'Math|Vector|VectorLength', 'Dist': 'Math|Vector|Distance(Vector)', 'RotZ': 'Math|Rotator|MakeRotfromZ',
        'MakeXf': 'Math|Transform|MakeTransform', 'MakeRot': 'Math|Rotator|MakeRotator', 'BreakRot': 'Math|Rotator|BreakRotator',
        'LookAt': 'Math|Rotator|FindLookatRotation',
        'ALoc': 'Transformation|GetActorLocation', 'AFwd': 'Transformation|GetActorForwardVector', 'AXf': 'Transformation|GetActorTransform',
        'AScale': 'Transformation|GetActorScale3D', 'AHide': 'Rendering|SetActorHiddenInGame', 'ACol': 'Collision|SetActorEnableCollision',
        'ASetLR': 'Transformation|SetActorLocationAndRotation', 'AllOf': 'Actor|GetAllActorsOfClass',
        'CSetXf': 'Transformation|SetWorldTransform', 'CSetLoc': 'Transformation|SetWorldLocation', 'CSetScale': 'Transformation|SetWorldScale3D',
        'CVis': 'Rendering|SetVisibility', 'Act': 'Components|Activation|Activate', 'Deact': 'Components|Activation|Deactivate',
        'CRotL': 'Transformation|AddLocalRotation', 'CLoc': 'Transformation|GetWorldLocation',
        'Attach': 'Transformation|AttachComponentToComponent', 'Detach': 'Transformation|DetachFromComponent', 'MoveTo': 'Components|MoveComponentTo',
        'PlayAnim': 'Components|Animation|PlayAnimation', 'SetPos': 'Components|Animation|SetPosition', 'SetRate': 'Components|Animation|SetPlayRate',
        'Shake': 'Camera|PlayWorldCameraShake', 'PC': 'Game|GetPlayerController', 'CreateW': 'UserInterface|CreateWidget',
        'AddVP': 'UserInterface|Viewport|AddtoViewport',
        'Say': 'Class|BPBunny|Say', 'Lane': 'Class|BPBunny|GetCurrentLane', 'BMesh': 'Class|BPBunny|GetSkeletalMesh',
        'Talk': 'Class|BPDrone|Talk', 'Eyes': 'Class|BPDrone|SetEyes', 'Rotor': 'Class|BPDrone|SetRotorBoost',
        'Glow': 'Class|BPDrone|SetEyeGlowNow', 'DRoot': 'Class|BPDrone|GetDefaultSceneRoot',
        'SubW': 'Class|BPPlayer|GetSubtitleWidget', 'Card': 'Class|WBPSubtitle|ShowActionCard', 'StopTB': 'Class|WBPSubtitle|StopTimeBar',
        'StartTB': 'Class|WBPSubtitle|StartTimeBar', 'Result': 'Class|WBPSubtitle|ShowResult',
        'ShowGot': 'Class|WBPBossItem|ShowGot', 'UseItem': 'Class|WBPBossItem|UseItem',
        # 4-5 (boss45_types_probe.py)
        'SetALoc': 'Transformation|SetActorLocation', 'AddALRot': 'Transformation|AddActorLocalRotation', 'ArrGet': 'Utilities|Array|Get(acopy)',
        'FMax': 'Math|Float|Max(Float)', 'SelF': 'Math|Float|SelectFloat', 'Mod': 'Math|Integer|%(Integer)', 'Le': 'Utilities|Operators|LessEqual(<=)',
        'Gt': 'Utilities|Operators|Greater(>)', 'Ne': 'Utilities|Operators|NotEqual(!=)', 'BreakVec': 'Math|Vector|BreakVector',
        'StepLane': 'Class|BPBunny|StepLane', 'ShowBar': 'Class|WBPBossHP|ShowBar', 'SetHP': 'Class|WBPBossHP|SetHP'}
    SHAKE = '/Game/_Jelly/FX/CS_DroneThreat.CS_DroneThreat_C'
    TEX = UIP + '/Textures/Tutorial/'   # card pictures T_UI_Oblique_Tile_Long / T_UI_Squat_Tile_Long
    FUNCS = ['FindPartBoxes', 'PartUpdate', 'StunUpdate', 'HitUpdate', 'BossStretch']   # graphs checked by 'save' (+ EventGraph)
    EVS = ['ShowBossHP', 'StartAttackTurn', 'DoPunch', 'PunchHit', 'EndAttackTurn', 'DroneDefeated']
    EV_Y0, EV_DY = 37500, 1500   # below the 4-4 events (21600 .. 35100)
    def T(g, key, x, y):
        return node(g, TID.get(key, key), x, y)
    def dpin(n):
        # the one data output of a getter / pure node
        for p in pins(n, OUT):
            if 'exec' not in str(p.get_pin_type_display_string()).lower():
                return p
        raise RuntimeError('no data out on ' + n.get_node_title())
    def put(n, pname, v):
        if isinstance(v, unreal.BlueprintGraphPin):
            link(v, None, n, pname)
        elif v is not None:
            setv(n, pname, v)
    def EX(a, b, apin=None, bpin=None):
        # white exec wire a.(apin or its exec out) -> b.(bpin or its exec in)
        pa = pin(a, apin, True) if apin else exec_pin(a, True)
        pb = pin(b, bpin) if bpin else exec_pin(b)
        if not pa.try_create_connection(pb):
            raise RuntimeError('exec link failed %s.%s -> %s.%s' % (a.get_node_title(), pa.get_pin_name(), b.get_node_title(), pb.get_pin_name()))
        return b
    def G(g, var, x, y):
        return dpin(get_self(g, var, x, y))
    def S(g, prev, var, val, x, y, apin=None):
        n = set_self(g, var, x, y)
        EX(prev, n, apin)
        put(n, var, val)
        return n
    def OP(g, kind, a, b, x, y):
        n = T(g, kind, x, y)
        link(a, None, n, 'A')
        put(n, 'B', b)
        return pin(n, 'ReturnValue', True)
    def F1(g, kind, a, x, y):
        n = T(g, kind, x, y)
        put(n, 'A', a)
        return pin(n, 'ReturnValue', True)
    def MV(g, x, y, vx='0.0', vy='0.0', vz='0.0'):
        n = T(g, 'MakeVec', x, y)
        put(n, 'X', vx); put(n, 'Y', vy); put(n, 'Z', vz)
        return pin(n, 'ReturnValue', True)
    def MR(g, x, y, roll=None, pitch=None, yaw=None):
        n = T(g, 'MakeRot', x, y)
        put(n, 'Roll', roll); put(n, 'Pitch', pitch); put(n, 'Yaw', yaw)
        return pin(n, 'ReturnValue', True)
    def EXT(g, key, obj, x, y):
        # function / variable node of another object: Target (self) <- obj
        n = T(g, key, x, y)
        link(obj, None, n, 'self')
        return n
    def BUN(g, x, y):
        return G(g, 'Bunny', x, y)
    def DRN(g, x, y):
        return G(g, 'Drone', x, y)
    def CALL(g, prev, name, x, y, apin=None):
        n = node(g, 'CallFunction|' + name, x, y)
        if prev is not None:
            EX(prev, n, apin)
        return n
    def say(g, prev, line, secs, x, y, apin=None):
        n = EXT(g, 'Say', BUN(g, x, y + 200), x + 200, y)
        EX(prev, n, apin); setv(n, 'Line', line); setv(n, 'Duration', secs)
        return n
    def talk(g, prev, line, secs, x, y, apin=None):
        n = EXT(g, 'Talk', DRN(g, x, y + 200), x + 200, y)
        EX(prev, n, apin); setv(n, 'Line', line); setv(n, 'Duration', secs)
        return n
    def rotor(g, prev, val, x, y, apin=None):
        n = EXT(g, 'Rotor', DRN(g, x, y + 200), x + 200, y)
        EX(prev, n, apin); put(n, 'RotorBoost', val)
        return n
    def sub_call(g, prev, key, x, y, apin=None):
        sw = dpin(EXT(g, 'SubW', G(g, 'PlayerRef', x, y + 200), x + 180, y + 200))
        n = EXT(g, key, sw, x + 420, y)
        EX(prev, n, apin)
        return n
    def bmesh(g, x, y):
        return dpin(EXT(g, 'BMesh', BUN(g, x, y), x + 180, y))
    def vis(g, prev, comp, on, x, y, prop=False, apin=None):
        n = EXT(g, 'CVis', G(g, comp, x, y + 200), x + 200, y)
        EX(prev, n, apin); setv(n, 'bNewVisibility', 'true' if on else 'false')
        if prop:
            setv(n, 'bPropagateToChildren', 'true')
        return n
    def cloc(g, prev, comp, loc, x, y, apin=None):
        n = EXT(g, 'CSetLoc', G(g, comp, x, y + 200), x + 200, y)
        EX(prev, n, apin); put(n, 'NewLocation', loc); setv(n, 'bTeleport', 'true')
        return n
    def move_drone(g, prev, loc, rot, secs, x, y, ease_in=True, ease_out=True, apin=None):
        root = dpin(EXT(g, 'DRoot', DRN(g, x, y + 240), x + 180, y + 240))
        n = T(g, 'MoveTo', x + 420, y)
        EX(prev, n, apin, 'Move')
        link(root, None, n, 'Component'); put(n, 'TargetRelativeLocation', loc); put(n, 'TargetRelativeRotation', rot)
        setv(n, 'bEaseOut', 'true' if ease_out else 'false'); setv(n, 'bEaseIn', 'true' if ease_in else 'false')
        setv(n, 'OverTime', secs); setv(n, 'bForceShortestRotationPath', 'true')
        return n
    def delay(g, prev, secs, x, y, apin=None):
        n = T(g, 'Delay', x, y)
        EX(prev, n, apin); put(n, 'Duration', secs)
        return n
    def shake(g, prev, epi, outer, x, y, apin=None):
        n = T(g, 'Shake', x, y)
        EX(prev, n, apin); setv(n, 'Shake', SHAKE); put(n, 'Epicenter', epi)
        setv(n, 'InnerRadius', '0.0'); setv(n, 'OuterRadius', outer)
        return n
    def smoke_at(g, prev, loc, x, y, apin=None):
        a = cloc(g, prev, 'BoxSmoke', loc, x, y, apin)
        n = EXT(g, 'Act', G(g, 'BoxSmoke', x + 450, y + 200), x + 650, y)
        EX(a, n); setv(n, 'bReset', 'true')
        return n
    def deact(g, prev, comp, x, y, apin=None):
        n = EXT(g, 'Deact', G(g, comp, x, y + 200), x + 200, y)
        EX(prev, n, apin)
        return n
    def aloc(g, obj, x, y):
        return pin(EXT(g, 'ALoc', obj, x, y), 'ReturnValue', True)
    def detach_keep(g, prev, x, y, apin=None):
        n = EXT(g, 'Detach', G(g, 'PartMesh', x, y + 200), x + 200, y)
        EX(prev, n, apin)
        for r in ('LocationRule', 'RotationRule', 'ScaleRule'):
            setv(n, r, 'KeepWorld')
        return n
    def clear_event_tree(ev):
        # everything hanging off an event: exec outputs downstream + data inputs upstream
        seen = set(); stack = [ev]; out = []
        while stack:
            n = stack.pop()
            if n.get_name() in seen:
                continue
            seen.add(n.get_name())
            if n.get_name() != ev.get_name():
                out.append(n)
            for p in n.list_all_pins():
                is_exec = 'exec' in str(p.get_pin_type_display_string()).lower()
                o = p.get_pin_direction() == OUT
                if (o and is_exec) or ((not o) and (not is_exec)):
                    for c in p.list_connected_pins():
                        stack.append(c.get_owning_node())
        for n in out:
            BT.delete_node(n)
        return len(out)
    def node_errors(bp):
        errs = []; total = 0
        for gname in ['EventGraph'] + FUNCS:
            gg = BT.get_graph(bp, gname)
            for n in BT.find_nodes(gg, ''):
                total += 1
                try:
                    js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                    em = json.loads(js).get('ErrorMsg', '') if js else ''
                except Exception as ex:
                    em = 'probe failed %s' % ex
                if em:
                    errs.append([gname, n.get_name(), str(n.get_node_title()), em[:160]])
        return total, errs
    def arr_get(g, arr, idx, x, y):
        # Get (a copy): the array input (wildcard array until linked) + the integer index input
        n = T(g, 'ArrGet', x, y)
        ins = [p for p in pins(n, IN) if 'exec' not in str(p.get_pin_type_display_string()).lower()]
        ta = [p for p in ins if 'array' in str(p.get_pin_type_display_string()).lower()] or ins[:1]
        ti = [p for p in ins if p not in ta and 'int' in str(p.get_pin_type_display_string()).lower()] or [p for p in ins if p not in ta][:1]
        if not arr.try_create_connection(ta[0]):
            raise RuntimeError('array link failed ' + str(ta[0].get_pin_name()) + ' ' + str([str(p.get_pin_name()) for p in ins]))
        if not idx.try_create_connection(ti[0]):
            raise RuntimeError('index link failed ' + str(ti[0].get_pin_name()) + ' ' + str([str(p.get_pin_name()) for p in ins]))
        return dpin(n)
    FIDLE = ANIMS + 'Boss_FightIdle_V3.Boss_FightIdle_V3'
    # ================= 4-6 node types (boss46_types_probe.py, Saved/ClaudeSurvey/b46/types.json) =================
    TID.update({
        'TickOn': 'Actor|Tick|SetActorTickEnabled', 'RelLR': 'Transformation|SetRelativeLocationAndRotation', 'HoverRoot': 'Class|BPDrone|GetHoverRoot',
        'CSetRot': 'Transformation|SetWorldRotation', 'CSetLR': 'Transformation|SetWorldLocationAndRotation', 'ARot': 'Transformation|GetActorRotation',
        'XfLoc': 'Math|Transform|TransformLocation', 'CRot': 'Transformation|GetWorldRotation', 'RInterp': 'Math|Interpolation|RInterpTo',
        'Intensity': 'Rendering|Components|Light|SetIntensity', 'FOV': 'Camera|SetFieldOfView', 'ViewBlend': 'Game|Player|SetViewTargetwithBlend',
        'PCM': 'Game|GetPlayerCameraManager', 'Fade': 'CameraFades|StartCameraFade', 'MgrRef': 'Class|BPPlayer|GetManagerRef',
        'SetGOShown': 'Class|BPGameManager|SetGameOverShown', 'SetGOWidget': 'Class|BPGameManager|SetGameOverWidget',
        'Success': 'Class|BPPlayer|GetSuccessCount', 'WindGauge': 'Class|BPPlayer|GetWindGauge', 'WindMax': 'Class|BPPlayer|GetWindMax',
        'InputGameUI': 'Input|SetInputModeGameAndUI', 'Cursor': 'Class|PlayerController|SetShowMouseCursor',
        'SMC': 'Class|StaticMeshActor|GetStaticMeshComponent', 'SMesh': 'Class|StaticMeshComponent|GetStaticMesh', 'ObjName': 'Utilities|GetObjectName',
        'StrEq': 'Utilities|String|EqualExactly(String)', 'HideBar': 'Class|WBPBossHP|HideBar', 'BRoot': 'Class|BPBunny|GetDefaultSceneRoot',
        'EaseIO': 'Math|Float|FInterpEaseinOut', 'Clamp': 'Math|Float|Clamp(Float)', 'Opacity': 'Widget|SetRenderOpacity',
        'ForEachB': 'Utilities|Array|ForEachLoopwithBreak', 'ActorOf': 'Actor|GetActorOfClass', 'GetSub': 'Class|BPPlayer|GetSubtitleWidget'})
    FUNCS = ['FindPartBoxes', 'PartUpdate', 'StunUpdate', 'HitUpdate', 'BossStretch', 'FindExitDoor', 'PrepareExitDoor', 'ExitUpdate']
    def path_pt(g, i, x, y):
        # ExitPath[i] (Get a copy with a fixed index)
        n = T(g, 'ArrGet', x, y)
        ins = [p for p in pins(n, IN) if 'exec' not in str(p.get_pin_type_display_string()).lower()]
        ta = [p for p in ins if 'array' in str(p.get_pin_type_display_string()).lower()] or ins[:1]
        ti = [p for p in ins if p not in ta]
        if not G(g, 'ExitPath', x - 220, y).try_create_connection(ta[0]):
            raise RuntimeError('ExitPath link failed')
        if not ti[0].set_pin_value(str(i)):
            raise RuntimeError('index set failed')
        return dpin(n)
    def ext_var(g, kind, var, obj, x, y):
        # Set/Get of a variable on the stage clear widget (own or inherited from WBP_GameOver)
        # without a context pin the list names the class ('Class|WBPGameOver|SetProgress'); with one it only says 'Variables|Default|...'
        ids = [str(t) for t in BT.find_node_types(g, kind + var, [])]
        cand = sorted([t for t in ids if t.endswith('|' + kind + var) and ('WBPStageClear' in t or 'WBPGameOver' in t)], key=len)
        if not cand:
            ids += [str(t) for t in BT.find_node_types(g, kind + var, [BT._pin_to_id(obj)])]
            cand = sorted([t for t in ids if t.endswith('|' + kind + var) and ('WBPStageClear' in t or 'WBPGameOver' in t)], key=len)
        if not cand:
            raise RuntimeError('no %s%s on the stage clear widget: %s' % (kind, var, ids[:12]))
        n = node(g, cand[0], x, y)
        link(obj, None, n, 'self')
        return n
    # ================= BP_BossArena graph (4-6): functions + events =================
    if 'graph' in P['steps']:
        bp = unreal.load_asset(ARENA)
        g = BT.get_graph(bp, 'EventGraph')
        gfd = fgraph(bp, 'FindExitDoor', True)
        gpd = fgraph(bp, 'PrepareExitDoor', True)
        geu = fgraph(bp, 'ExitUpdate', True); fparam(geu, 'Dt', 'float')
        EV = {}
        for nm, yy in (('DroneDefeated', None), ('ExitSequence', 48000), ('ShowStageClear', 51500)):
            e = BT.add_event(bp, nm, IP(0, yy if yy is not None else 45000))
            if yy is not None:
                e.set_node_pos(IP(0, yy))
            k = clear_event_tree(e)
            if k:
                L('cleared', nm, k)
            EV[nm] = e
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        _BlueprintCache.invalidate(bp)
        # ---------- function FindExitDoor: the level's StaticMeshActor whose mesh is named ExitDoorMeshName -> ExitDoorActor ----------
        g1 = gfd; en = entry(g1); en.set_node_pos(IP(0, 0))
        ga = T(g1, 'AllOf', 250, 0); EX(en, ga); setv(ga, 'ActorClass', '/Script/Engine.StaticMeshActor')
        fe = T(g1, 'ForEachB', 650, 0); EX(ga, fe); link(ga, 'OutActors', fe, 'Array')
        elem = pin(fe, 'Array Element', True)
        smc = dpin(EXT(g1, 'SMC', elem, 700, 420))
        smh = dpin(EXT(g1, 'SMesh', smc, 950, 420))
        on = T(g1, 'ObjName', 1200, 420); link(smh, None, on, 'Object')
        eq = T(g1, 'StrEq', 1450, 420); link(on, 'ReturnValue', eq, 'A'); link(G(g1, 'ExitDoorMeshName', 1250, 600), None, eq, 'B')
        br = T(g1, 'Branch', 1100, 0); EX(fe, br, 'LoopBody'); link(eq, 'ReturnValue', br, 'Condition')
        sv = S(g1, br, 'ExitDoorActor', elem, 1450, 0, 'then')
        EX(sv, fe, None, 'Break')
        L('FindExitDoor built')
        # ---------- function PrepareExitDoor: copies onto the level door, door hidden ----------
        g2 = gpd; en = entry(g2); en.set_node_pos(IP(0, 0))
        iv = T(g2, 'IsValid', 250, 0); EX(en, iv); link(G(g2, 'ExitDoorActor', 50, 220), None, iv, 'InputObject')
        def dxf(x, y):
            return pin(EXT(g2, 'AXf', G(g2, 'ExitDoorActor', x - 220, y), x, y), 'ReturnValue', True)
        def drot(x, y):
            return pin(EXT(g2, 'ARot', G(g2, 'ExitDoorActor', x - 220, y), x, y), 'ReturnValue', True)
        def xfloc(local_var, x, y):
            n = T(g2, 'XfLoc', x, y); link(dxf(x - 250, y), None, n, 'T'); link(G(g2, local_var, x - 250, y + 160), None, n, 'Location')
            return pin(n, 'ReturnValue', True)
        bry = T(g2, 'BreakRot', 500, 300); link(drot(300, 300), None, bry, 'InRot')
        s1 = S(g2, iv, 'DoorBaseYaw', pin(bry, 'Yaw', True), 700, 0, 'Is Valid')
        c1 = EXT(g2, 'CSetLR', G(g2, 'DoorHinge', 900, -220), 1100, 0); EX(s1, c1)
        link(xfloc('DoorHingeLocal', 1100, 300), None, c1, 'NewLocation'); link(drot(900, 520), None, c1, 'NewRotation'); setv(c1, 'bTeleport', 'true')
        c2 = EXT(g2, 'CSetXf', G(g2, 'ExitLeaf', 1350, -220), 1550, 0); EX(c1, c2); link(dxf(1350, 300), None, c2, 'NewTransform'); setv(c2, 'bTeleport', 'true')
        c3 = EXT(g2, 'CSetXf', G(g2, 'ExitFrame', 1750, -220), 1950, 0); EX(c2, c3); link(dxf(1750, 300), None, c3, 'NewTransform'); setv(c3, 'bTeleport', 'true')
        c4 = cloc(g2, c3, 'DoorGlow', xfloc('DoorGlowLocal', 2350, 450), 2200, 0)
        c5 = cloc(g2, c4, 'DoorLight', xfloc('DoorLightLocal', 2750, 450), 2600, 0)
        v1 = vis(g2, c5, 'ExitLeaf', True, 3000, 0)
        v2 = vis(g2, v1, 'ExitFrame', True, 3400, 0)
        v3_ = vis(g2, v2, 'DoorGlow', True, 3800, 0)
        hd = EXT(g2, 'AHide', G(g2, 'ExitDoorActor', 4200, 220), 4400, 0); EX(v3_, hd); setv(hd, 'bNewHidden', 'true')
        L('PrepareExitDoor built')
        # ---------- function ExitUpdate(Dt): door swing + light ramp, camera follows the bunny in shot A ----------
        g3 = geu; en = entry(g3); en.set_node_pos(IP(0, 0)); dt = pin(en, 'Dt', True)
        b0 = T(g3, 'Branch', 300, 0); EX(en, b0); link(G(g3, 'ExitOn', 100, 220), None, b0, 'Condition')
        b1 = T(g3, 'Branch', 600, 0); EX(b0, b1, 'then'); link(G(g3, 'DoorOpening', 400, 220), None, b1, 'Condition')
        sd = S(g3, b1, 'DoorT', OP(g3, 'Add', G(g3, 'DoorT', 700, 300), dt, 900, 300), 900, 0, 'then')
        al = T(g3, 'Clamp', 1300, 400); link(OP(g3, 'Div', pin(sd, 'Output_Get', True), G(g3, 'DoorOpenTime', 950, 560), 1150, 450), None, al, 'Value')
        setv(al, 'Min', '0.0'); setv(al, 'Max', '1.0')
        alpha = pin(al, 'ReturnValue', True)
        ez = T(g3, 'EaseIO', 1550, 400); setv(ez, 'A', '0.0'); link(G(g3, 'DoorOpenYaw', 1350, 620), None, ez, 'B'); link(alpha, None, ez, 'Alpha')
        setv(ez, 'Exponent', '2.2')
        yaw = OP(g3, 'Add', G(g3, 'DoorBaseYaw', 1550, 760), pin(ez, 'ReturnValue', True), 1800, 620)
        sr = EXT(g3, 'CSetRot', G(g3, 'DoorHinge', 1100, -220), 1300, 0); EX(sd, sr)
        link(MR(g3, 2000, 560, roll='0.0', pitch='0.0', yaw=yaw), None, sr, 'NewRotation'); setv(sr, 'bTeleport', 'true')
        li = T(g3, 'FMin', 2200, 400); link(OP(g3, 'Mul', alpha, '2.0', 2050, 400), None, li, 'A'); setv(li, 'B', '1.0')
        si = EXT(g3, 'Intensity', G(g3, 'DoorLight', 2100, -220), 2300, 0); EX(sr, si)
        link(OP(g3, 'Mul', pin(li, 'ReturnValue', True), G(g3, 'DoorLightMax', 2250, 600), 2450, 480), None, si, 'NewIntensity')
        b2 = T(g3, 'Branch', 2750, 0); EX(si, b2); EX(b1, b2, 'else'); link(G(g3, 'CamTrack', 2550, 220), None, b2, 'Condition')
        cl = pin(EXT(g3, 'CLoc', G(g3, 'ExitCam', 2700, 620), 2900, 620), 'ReturnValue', True)
        cr = pin(EXT(g3, 'CRot', G(g3, 'ExitCam', 2700, 780), 2900, 780), 'ReturnValue', True)
        tgt = OP(g3, 'Add', aloc(g3, BUN(g3, 2700, 940), 2900, 940), MV(g3, 2900, 1100, '0.0', '0.0', G(g3, 'CamLookZ', 2700, 1150)), 3100, 1000)
        la = T(g3, 'LookAt', 3300, 820); link(cl, None, la, 'Start'); link(tgt, None, la, 'Target')
        ri = T(g3, 'RInterp', 3550, 620); link(cr, None, ri, 'Current'); link(la, 'ReturnValue', ri, 'Target'); link(dt, None, ri, 'DeltaTime')
        link(G(g3, 'CamTrackSpeed', 3350, 1050), None, ri, 'InterpSpeed')
        sc_ = EXT(g3, 'CSetRot', G(g3, 'ExitCam', 3600, -220), 3800, 0); EX(b2, sc_, 'then'); link(ri, 'ReturnValue', sc_, 'NewRotation')
        setv(sc_, 'bTeleport', 'true')
        L('ExitUpdate built')
        # ---------- event DroneDefeated (HP 0): pop up, fall onto the right side out of the middle lane, bounce, settle, freeze; bunny victory -> ExitSequence ----------
        e = EV['DroneDefeated']; y = e.get_node_pos().y
        a = S(g, e, 'DroneDown', 'true', 300, y); b = S(g, a, 'AttackOn', 'false', 600, y); c = S(g, b, 'InputOn', 'false', 900, y)
        d = S(g, c, 'StunMode', '4', 1200, y); f = S(g, d, 'Stunned', 'false', 1500, y)
        prev = f; x = 1800
        for i in range(3):
            prev = vis(g, prev, 'Star%d' % i, False, x, y); x += 400
        st_ = sub_call(g, prev, 'StopTB', x, y); x += 700
        rs = sub_call(g, st_, 'Result', x, y); setv(rs, 'Success', 'true'); x += 700
        tk = talk(g, rs, '치지지직... 시스템... 정지...', '2.6', x, y); x += 450
        ey = EXT(g, 'Eyes', DRN(g, x, y + 200), x + 200, y); EX(tk, ey); setv(ey, 'Target', '0.0'); x += 450
        gl = EXT(g, 'Glow', DRN(g, x, y + 200), x + 200, y); EX(ey, gl); setv(gl, 'EyeGlowNow', '0.0'); x += 450
        ro = rotor(g, gl, '0.0', x, y); x += 450
        # (no smoke here: a puff where the drone was hit stayed in the air while the drone popped up and fell away -> smoke only at the impact)
        upl = OP(g, 'Add', aloc(g, DRN(g, x, y + 700), x + 200, y + 700), G(g, 'CrashPopUp', x + 200, y + 840), x + 400, y + 760)
        up = move_drone(g, ro, upl, G(g, 'CrashPopRot', x + 400, y + 600), '0.35', x, y, ease_in=False, ease_out=True); x += 900
        # freeze: the drone's Tick stops (no hover bob / wobble / rotor spin / eye update), its hover root back to the rest pose
        tf = EXT(g, 'TickOn', DRN(g, x, y + 200), x + 200, y); EX(up, tf, 'then'); setv(tf, 'bEnabled', 'false'); x += 450
        hr = dpin(EXT(g, 'HoverRoot', DRN(g, x, y + 380), x + 180, y + 380))
        rl = T(g, 'RelLR', x + 420, y); EX(tf, rl); link(hr, None, rl, 'self')
        link(MV(g, x + 200, y + 540), None, rl, 'NewLocation'); link(MR(g, x + 200, y + 700, roll='0.0', pitch='0.0', yaw='-90.0'), None, rl, 'NewRotation')
        setv(rl, 'bTeleport', 'true'); x += 900
        dn = move_drone(g, rl, G(g, 'CrashImpactLoc', x + 400, y + 760), G(g, 'CrashImpactRot', x + 400, y + 600), '0.38', x, y, ease_in=True, ease_out=False); x += 900
        sk = shake(g, dn, G(g, 'CrashImpactLoc', x, y + 400), '6000.0', x, y, apin='then'); x += 350
        fl = cloc(g, sk, 'BoxFlash', G(g, 'CrashImpactLoc', x, y + 400), x, y); x += 400
        fv = vis(g, fl, 'BoxFlash', True, x, y); x += 400
        sm2 = smoke_at(g, fv, G(g, 'CrashImpactLoc', x, y + 560), x, y); x += 950
        bn = move_drone(g, sm2, G(g, 'CrashBounceLoc', x + 400, y + 760), G(g, 'CrashBounceRot', x + 400, y + 600), '0.16', x, y, ease_in=False, ease_out=True); x += 900
        fo = vis(g, bn, 'BoxFlash', False, x, y, apin='then'); x += 400
        rt = move_drone(g, fo, G(g, 'CrashRestLoc', x + 400, y + 760), G(g, 'CrashRestRot', x + 400, y + 600), '0.22', x, y, ease_in=True, ease_out=False); x += 900
        sk2 = shake(g, rt, G(g, 'CrashRestLoc', x, y + 400), '3500.0', x, y, apin='then'); x += 350
        mesh = bmesh(g, x, y + 320)
        pv = EXT(g, 'PlayAnim', mesh, x + 200, y); EX(sk2, pv); link(G(g, 'VictoryAnim', x, y + 480), None, pv, 'NewAnimToPlay'); setv(pv, 'bLooping', 'false'); x += 500
        rr = EXT(g, 'SetRate', mesh, x, y); EX(pv, rr); setv(rr, 'Rate', '1.0'); x += 300
        sy = say(g, rr, '해냈다! 드론을 쓰러뜨렸어!', '2.8', x, y); x += 450
        d2 = delay(g, sy, '1.2', x, y); x += 250
        de = deact(g, d2, 'BoxSmoke', x, y); x += 400
        d3 = delay(g, de, '1.7', x, y); x += 250
        CALL(g, d3, 'ExitSequence', x, y)
        L('DroneDefeated built')
        # ---------- event ExitSequence: "지금이야 뛰어!!" (boss camera) -> door shot: the door opens -> the bunny runs (shot A, shot C)
        #            -> black fade -> stage clear -> fade in ----------
        e = EV['ExitSequence']; y = 48000; x = 300
        iv = T(g, 'IsValid', x, y); EX(e, iv); link(G(g, 'HPWidget', x - 200, y + 220), None, iv, 'InputObject'); x += 300
        hb = EXT(g, 'HideBar', G(g, 'HPWidget', x, y - 300), x + 200, y - 260); EX(iv, hb, 'Is Valid'); x += 500
        a = S(g, hb, 'ExitOn', 'true', x, y); EX(iv, a, 'Is Not Valid'); x += 300
        a = S(g, a, 'Returning', 'false', x, y); x += 300
        a = S(g, a, 'Squatting', 'false', x, y); x += 300
        a = S(g, a, 'Dodging', 'false', x, y); x += 300
        fd = CALL(g, a, 'FindExitDoor', x, y); x += 350
        pd = CALL(g, fd, 'PrepareExitDoor', x, y); x += 350
        sy = EXT(g, 'Say', BUN(g, x, y + 200), x + 200, y); EX(pd, sy); link(G(g, 'ExitLine', x, y + 360), None, sy, 'Line'); setv(sy, 'Duration', '1.8'); x += 450
        mesh = bmesh(g, x, y + 320)
        pp = EXT(g, 'PlayAnim', mesh, x + 200, y); EX(sy, pp); link(G(g, 'PunchAnim', x, y + 480), None, pp, 'NewAnimToPlay'); setv(pp, 'bLooping', 'false'); x += 500
        pr = EXT(g, 'SetRate', mesh, x, y); EX(pp, pr); setv(pr, 'Rate', '1.3'); x += 300
        d1 = T(g, 'Delay', x, y); EX(pr, d1); link(G(g, 'ExitCutDelay', x - 150, y + 300), None, d1, 'Duration'); x += 250
        # door shot (user picture 3): ExitCam on ShotBLoc / ShotBRot, FOV ShotBFov, then view target = this arena (a cut, no blend)
        cb = EXT(g, 'CSetLR', G(g, 'ExitCam', x, y + 220), x + 200, y); EX(d1, cb)
        link(G(g, 'ShotBLoc', x, y + 380), None, cb, 'NewLocation'); link(G(g, 'ShotBRot', x, y + 520), None, cb, 'NewRotation'); setv(cb, 'bTeleport', 'true'); x += 500
        fvb = EXT(g, 'FOV', G(g, 'ExitCam', x, y + 220), x + 200, y); EX(cb, fvb); link(G(g, 'ShotBFov', x, y + 380), None, fvb, 'InFieldOfView'); x += 450
        ao = T(g, 'ActorOf', x + 100, y); EX(fvb, ao); setv(ao, 'ActorClass', ARENA_CLS); x += 400     # Get Actor Of Class has exec pins (= self)
        vt = T(g, 'ViewBlend', x + 200, y); EX(ao, vt); link(pin(T(g, 'PC', x, y + 300), 'ReturnValue', True), None, vt, 'self')
        link(ao, 'ReturnValue', vt, 'NewViewTarget'); setv(vt, 'BlendTime', '0.0'); x += 500
        # the door opens (ExitUpdate swings DoorHinge and ramps DoorLight) + rumble
        o1 = S(g, vt, 'DoorT', '0.0', x, y); x += 300
        o2 = S(g, o1, 'DoorOpening', 'true', x, y); x += 300
        o3 = vis(g, o2, 'DoorLight', True, x, y); x += 400
        dl = pin(EXT(g, 'CLoc', G(g, 'DoorGlow', x, y + 420), x + 180, y + 420), 'ReturnValue', True)
        sk = shake(g, o3, dl, '9000.0', x, y); x += 350
        d2 = T(g, 'Delay', x, y); EX(sk, d2); link(G(g, 'DoorLeadTime', x - 150, y + 300), None, d2, 'Duration'); x += 250
        # the bunny runs (its own Tick off: no lane / wind / return logic while the path moves it)
        t1 = EXT(g, 'TickOn', BUN(g, x, y + 200), x + 200, y); EX(d2, t1); setv(t1, 'bEnabled', 'false'); x += 450
        es = S(g, t1, 'ExitStart', aloc(g, BUN(g, x, y + 300), x + 180, y + 300), x + 300, y); x += 600
        start = pin(es, 'Output_Get', True)
        bz = T(g, 'BreakVec', x, y + 1250); link(start, None, bz, 'InVec')
        mesh2 = bmesh(g, x, y + 320)
        ra = EXT(g, 'PlayAnim', mesh2, x + 200, y); EX(es, ra); link(G(g, 'RunAnim', x, y + 480), None, ra, 'NewAnimToPlay'); setv(ra, 'bLooping', 'true'); x += 500
        rr = EXT(g, 'SetRate', mesh2, x, y); EX(ra, rr); link(G(g, 'RunAnimRate', x - 150, y + 300), None, rr, 'Rate'); x += 300
        def pt(i, xx, yy):
            p_ = path_pt(g, i, xx, yy)
            if i >= 2:
                return p_
            bv = T(g, 'BreakVec', xx + 200, yy); link(p_, None, bv, 'InVec')
            return MV(g, xx + 400, yy, pin(bv, 'X', True), pin(bv, 'Y', True), pin(bz, 'Z', True))
        def seg(prev, frm, to, xx, apin=None):
            n = T(g, 'MoveTo', xx + 420, y)
            EX(prev, n, apin, 'Move')
            link(dpin(EXT(g, 'BRoot', BUN(g, xx, y + 240), xx + 180, y + 240)), None, n, 'Component')
            put(n, 'TargetRelativeLocation', to)
            link(pin(EXT(g, 'ARot', BUN(g, xx, y + 400), xx + 180, y + 400), 'ReturnValue', True), None, n, 'TargetRelativeRotation')
            setv(n, 'bEaseOut', 'false'); setv(n, 'bEaseIn', 'false'); setv(n, 'bForceShortestRotationPath', 'true')
            ds = T(g, 'Dist', xx + 200, y + 560); link(frm, None, ds, 'V1'); link(to, None, ds, 'V2')
            link(OP(g, 'Div', pin(ds, 'ReturnValue', True), G(g, 'ExitRunSpeed', xx + 200, y + 720), xx + 400, y + 640), None, n, 'OverTime')
            return n
        def look_shot(prev, loc_var, fov_var, xx, apin=None):
            # ExitCam to loc_var, turned to the bunny (+ CamLookZ), FOV fov_var -> returns the FOV node
            c_ = EXT(g, 'CSetLR', G(g, 'ExitCam', xx, y + 220), xx + 200, y); EX(prev, c_, apin)
            link(G(g, loc_var, xx, y + 380), None, c_, 'NewLocation')
            la_ = T(g, 'LookAt', xx + 200, y + 520); link(G(g, loc_var, xx, y + 520), None, la_, 'Start')
            link(OP(g, 'Add', aloc(g, BUN(g, xx - 200, y + 680), xx, y + 680), MV(g, xx, y + 840, '0.0', '0.0', G(g, 'CamLookZ', xx - 200, y + 900)), xx + 150, y + 760),
                 None, la_, 'Target')
            link(la_, 'ReturnValue', c_, 'NewRotation'); setv(c_, 'bTeleport', 'true')
            f_ = EXT(g, 'FOV', G(g, 'ExitCam', xx + 600, y + 220), xx + 800, y); EX(c_, f_); link(G(g, fov_var, xx + 600, y + 380), None, f_, 'InFieldOfView')
            return f_
        P1 = pt(0, x, y + 950); s1 = seg(rr, start, P1, x); x += 900
        # shot A (user picture 2): high, near the door, looking back at the stairs; follows the bunny (CamTrack -> ExitUpdate)
        fa = look_shot(s1, 'ShotALoc', 'ShotAFov', x, 'then'); x += 1050
        ct = S(g, fa, 'CamTrack', 'true', x, y); x += 300
        P2 = pt(1, x, y + 950); s2 = seg(ct, P1, P2, x); x += 900
        P3 = pt(2, x, y + 950); s3 = seg(s2, P2, P3, x, 'then'); x += 900
        P4 = pt(3, x, y + 950); s4 = seg(s3, P3, P4, x, 'then'); x += 900
        P5 = pt(4, x, y + 950); s5 = seg(s4, P4, P5, x, 'then'); x += 900
        # shot C: low behind the bunny at the foot of the stairs, the bright doorway ahead; keeps following (CamTrack stays on)
        fc = look_shot(s5, 'ShotCLoc', 'ShotCFov', x, 'then'); x += 1050
        P6 = pt(5, x, y + 950); s6 = seg(fc, P5, P6, x); x += 900
        # black fade out while the bunny runs into the light (the last point is behind the light plane)
        fo = T(g, 'Fade', x + 200, y); EX(s6, fo, 'then'); link(pin(T(g, 'PCM', x, y + 300), 'ReturnValue', True), None, fo, 'self')
        setv(fo, 'FromAlpha', '0.0'); setv(fo, 'ToAlpha', '1.0'); link(G(g, 'FadeTime', x, y + 450), None, fo, 'Duration')
        setv(fo, 'Color', '(R=0.000000,G=0.000000,B=0.000000,A=1.000000)'); setv(fo, 'bHoldWhenFinished', 'true'); x += 500
        P7 = pt(6, x, y + 950); s7 = seg(fo, P6, P7, x); x += 900
        dd = T(g, 'Delay', x, y); EX(s7, dd, 'then'); link(G(g, 'FadeTime', x - 150, y + 300), None, dd, 'Duration'); x += 250
        hb2 = EXT(g, 'AHide', BUN(g, x, y + 220), x + 200, y); EX(dd, hb2); setv(hb2, 'bNewHidden', 'true'); x += 450
        so = EXT(g, 'Opacity', dpin(EXT(g, 'SubW', G(g, 'PlayerRef', x, y + 220), x + 180, y + 220)), x + 420, y); EX(hb2, so); setv(so, 'InOpacity', '0.0'); x += 700
        d4 = delay(g, so, '0.4', x, y); x += 250
        scn = CALL(g, d4, 'ShowStageClear', x, y); x += 350
        fi = T(g, 'Fade', x + 200, y); EX(scn, fi); link(pin(T(g, 'PCM', x, y + 300), 'ReturnValue', True), None, fi, 'self')
        setv(fi, 'FromAlpha', '1.0'); setv(fi, 'ToAlpha', '0.0'); link(G(g, 'FadeTime', x, y + 450), None, fi, 'Duration')
        setv(fi, 'Color', '(R=0.000000,G=0.000000,B=0.000000,A=1.000000)'); setv(fi, 'bHoldWhenFinished', 'false')
        L('ExitSequence built')
        # ---------- event ShowStageClear: WBP_StageClear (child of WBP_GameOver) + Enter key / mouse like the game over screen ----------
        e = EV['ShowStageClear']; y = 51500; x = 300
        cw = T(g, 'CreateW', x + 200, y); EX(e, cw); setv(cw, 'Class', SC + '.WBP_StageClear_C'); link(pin(T(g, 'PC', x, y + 300), 'ReturnValue', True), None, cw, 'OwningPlayer'); x += 550
        s1 = S(g, cw, 'StageClearWidget', pin(cw, 'ReturnValue', True), x, y); x += 350
        wref = pin(s1, 'Output_Get', True)
        sp = ext_var(g, 'Set', 'Progress', wref, x, y); EX(s1, sp); setv(sp, 'Progress', '1.0'); x += 400
        ps = ext_var(g, 'Set', 'Passed', wref, x, y); EX(sp, ps)
        link(dpin(EXT(g, 'Success', G(g, 'PlayerRef', x, y + 320), x + 180, y + 320)), None, ps, 'Passed'); x += 500
        wl = ext_var(g, 'Set', 'WindLeft', wref, x, y); EX(ps, wl)
        link(dpin(EXT(g, 'WindGauge', G(g, 'PlayerRef', x, y + 320), x + 180, y + 320)), None, wl, 'WindLeft'); x += 500
        wt = ext_var(g, 'Set', 'WindTotal', wref, x, y); EX(wl, wt)
        link(dpin(EXT(g, 'WindMax', G(g, 'PlayerRef', x, y + 320), x + 180, y + 320)), None, wt, 'WindTotal'); x += 500
        ap = EXT(g, 'Class|WBPStageClear|ApplyClear', wref, x + 200, y); EX(wt, ap); x += 450
        av = EXT(g, 'AddVP', wref, x, y); EX(ap, av); setv(av, 'ZOrder', '50'); x += 400
        mgr = dpin(EXT(g, 'MgrRef', G(g, 'PlayerRef', x, y + 320), x + 180, y + 320))
        gw = EXT(g, 'SetGOWidget', mgr, x + 400, y); EX(av, gw); link(wref, None, gw, 'GameOverWidget'); x += 700
        mgr2 = dpin(EXT(g, 'MgrRef', G(g, 'PlayerRef', x, y + 320), x + 180, y + 320))
        gs = EXT(g, 'SetGOShown', mgr2, x + 400, y); EX(gw, gs); setv(gs, 'GameOverShown', 'true'); x += 700
        im = T(g, 'InputGameUI', x + 200, y); EX(gs, im); link(pin(T(g, 'PC', x, y + 300), 'ReturnValue', True), None, im, 'PlayerController')
        setv(im, 'bHideCursorDuringCapture', 'false'); x += 500
        mc = EXT(g, 'Cursor', pin(T(g, 'PC', x, y + 300), 'ReturnValue', True), x + 200, y); EX(im, mc); setv(mc, 'bShowMouseCursor', 'true')
        L('ShowStageClear built')
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        L('graph done, new nodes', len(MADE))
    # ================= patch: Event Tick -> HitUpdate -> ExitUpdate -> (old) Branch WindOn =================
    if 'patch' in P['steps']:
        bp = unreal.load_asset(ARENA)
        g = BT.get_graph(bp, 'EventGraph')
        _BlueprintCache.invalidate(bp)
        def norm(s):
            return str(s).replace(' ', '').lower()
        allg = list(BT.find_nodes(g, ''))
        hu = [n for n in allg if norm(n.get_node_title()) == 'hitupdate']
        ev2 = [n for n in allg if n.get_name() == 'K2Node_Event_2' and norm(n.get_node_title()) == 'eventtick']
        if len(hu) != 1 or len(ev2) != 1:
            raise RuntimeError('patch targets: HitUpdate %d, Event Tick %d' % (len(hu), len(ev2)))
        hu = hu[0]; ev2 = ev2[0]
        nx = [c.get_owning_node() for c in pin(hu, 'then', True).list_connected_pins()]
        if any(norm(n.get_node_title()) == 'exitupdate' for n in nx):
            L('patch tick: already done')
        else:
            if len(nx) == 1 and norm(nx[0].get_node_title()) == 'branch':
                tgt = nx[0]
            elif not nx:
                # a rolled-back run deleted the ExitUpdate call and left HitUpdate unconnected -> the old WindOn branch (K2Node_IfThenElse_11)
                cands = [n for n in allg if n.get_name() == 'K2Node_IfThenElse_11' and norm(n.get_node_title()) == 'branch']
                src_ = [c.get_owning_node() for c in pin(cands[0], 'Condition').list_connected_pins()] if len(cands) == 1 else []
                if len(src_) != 1 or norm(src_[0].get_node_title()) != 'getwindon':
                    raise RuntimeError('WindOn branch not found for the Tick patch')
                tgt = cands[0]
            else:
                raise RuntimeError('HitUpdate is followed by %s' % [str(n.get_node_title()) for n in nx])
            p_ = hu.get_node_pos()
            eu = CALL(g, hu, 'ExitUpdate', p_.x + 40, p_.y + 300)
            link(pin(ev2, 'DeltaSeconds', True), None, eu, 'Dt')
            EX(eu, tgt)
            L('patched Tick: HitUpdate -> ExitUpdate ->', tgt.get_name())
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    # ================= compile check + save =================
    if 'save' in P['steps']:
        bp = unreal.load_asset(ARENA)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        total, errs = node_errors(bp)
        L('check status', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:6])
        if errs:
            raise RuntimeError('compile errors - not saved')
        EAL.save_asset(ARENA, only_if_is_dirty=False)
        L('saved', ARENA)
    # ================= level instance: new Instance Editable values =================
    if 'sync' in P['steps']:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        cls = unreal.load_class(None, ARENA + '.BP_BossArena_C')
        cdo = unreal.get_default_object(cls)
        acts = unreal.GameplayStatics.get_all_actors_of_class(w, cls)
        L('sync world', w.get_name(), 'instances', len(acts))
        for a in acts:
            for nm in TUNE:
                v = cdo.get_editor_property(nm); old = a.get_editor_property(nm)
                same = (list(old) == list(v)) if nm == 'ExitPath' else (old == v)
                if not same:
                    a.set_editor_property(nm, v)
                    L('sync SET', a.get_actor_label(), nm)
            L('sync', a.get_actor_label(), 'checked', len(TUNE))
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
    if P.get('rollback', True) and any(s in P['steps'] for s in ('graph', 'patch', 'clear')) and MADE:
        k = 0
        for n in reversed(MADE):
            try:
                BT.delete_node(n); k += 1
            except Exception:
                pass
        L('rollback: deleted', k, 'new nodes')
