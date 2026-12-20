# build_boss45.py - boss step 4-5: bunny punches the stunned drone + drone HP bar (2026-11-22, HANDOFF.md 14-23)
# Editor Python, not during Play. Steps (P['steps']), each re-runnable:
#   'tex'   : Docs/UI_Source/Boss/textures/T_UI_BossHP_Fill.png + T_UI_Drone_Icon.png -> /Game/_Jelly/UI/Textures (UI), T_FX_HitBurst.png -> /Game/_Jelly/FX,
#             + /Game/_Jelly/FX/M_FX_HitBurst (Unlit, Translucent, two-sided, no depth test, Emissive = tex x HitGlow 1.5, Opacity = tex.a)
#   'fxglow': only sets the M_FX_HitBurst parameter HitGlow default (P['hit_glow'], 1.5) + recompile + save (11/22 v3: 3 burned the burst white)
#   'hp'    : /Game/_Jelly/UI/WBP_BossHP (drone HP bar top right, beside the wind-key gauge: navy panel + orange rim, 10-cell bar with a yellow
#             "lag" bar behind it, white hit flash, drone icon). Functions ShowBar(Max, Now) / SetHP(Now) / HideBar, Tick: slide in, shake, lag drain
#   'comps' : BP_BossArena components HitBurst (plane + M_FX_HitBurst) + HitLight (point light) - hidden
#   'vars'  : BP_BossArena variables for 4-5 + class defaults (DroneMaxHP 10, AttackMax 5, PunchAnim Boss_Punch_V3, PunchStart 0.15, PunchRate 1.3,
#             PunchHitDelay 0.2, VictoryAnim Boss_Victory_V3, PunchLines, HitBurstSize 2.2, HitBurstTime 0.22)
#   'graph' : BP_BossArena function HitUpdate(Dt) + events ShowBossHP, StartAttackTurn, DoPunch, PunchHit, EndAttackTurn, DroneDefeated
#             (EventGraph Y 37500.., re-run clears and rebuilds them)
#   'patch' : BossSquatDown -> Branch(AttackOn) -> DoPunch / old squat, BossSquatUp + BossJumpSquat + BossStretch do nothing while AttackOn,
#             PlayStand also skipped while Punching / DroneDown, PartHit end -> StartAttackTurn, StunEnd -> EndAttackTurn first,
#             Event Tick: StunUpdate -> HitUpdate, StartIntro: Set HomeX -> ShowBossHP (each patch is skipped when already done)
#   'save'  : compile + ErrorMsg check of every node (EventGraph + functions) -> save BP_BossArena only with 0 errors
#   'sync'  : log (and fix if different) the open level's BP_BossArena instance values of the new Instance Editable variables
#   Node type ids: claude_tools/boss45_types_probe.py (Saved/ClaudeSurvey/b45/types.json) + the 4-4 list in build_boss44.py.
#   Order used on 11/22: tex -> hp -> comps -> vars -> graph + patch + save -> sync.
#   11/22 v2 (after the Play test pictures): hit burst moved in front of the drone face (drone + (-215, +-40, -30), was -95 = inside the body),
#   bigger and a bit longer (HitBurstSize 1.5 x (0.4 -> 1 in 0.08 s), off after HitBurstTime 0.22 s, was 0.3 -> 1.25, 0.16 s), tilted +-16 deg per hit,
#   HitLight 1500 -> 200 cd, radius 700 -> 500, 100 in front of the burst (the floor went white). Re-run: comps -> vars -> graph + save -> sync.
#   11/22 v3: HitLight 200 -> 60 cd, radius 400 (the drone face still went pale grey), HitGlow 3 -> 1.5 (the burst read white, not yellow).
#   Re-run: fxglow -> comps -> save.
#   11/22 v4: HitBurstSize 1.5 -> 2.2 (the burst read small at game size). Re-run: vars -> save -> sync.
#   If a graph / patch step fails, every node it made is deleted again (P['rollback'] = False keeps them for looking).
# Run: py P={'steps':['tex']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_boss45.py',encoding='utf-8').read())
# Log 'CLAUDE| B45'
import unreal, json, math, traceback
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['tex'])
HB = '/Game/_Jelly/Blueprints'
UIP = '/Game/_Jelly/UI'
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType, _BlueprintCache
def L(*a):
    unreal.log('CLAUDE| B45 ' + ' '.join(str(x) for x in a))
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
ITEM = UIP + '/WBP_BossItem'
ROBOTO = '/Engine/EngineFonts/Roboto.Roboto'
HPW = UIP + '/WBP_BossHP'
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
SRC_TEX = ROOT + 'Docs/UI_Source/Boss/textures/'
ANIMS = '/Game/_SourceArt/bunny_v3/Anims/'
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    # ================= textures + hit burst material =================
    if 'tex' in P['steps']:
        MEL = unreal.MaterialEditingLibrary
        for name, dest, ui in [('T_UI_BossHP_Fill', UIP + '/Textures', True), ('T_UI_Drone_Icon', UIP + '/Textures', True), ('T_FX_HitBurst', '/Game/_Jelly/FX', False)]:
            t = unreal.AssetImportTask()
            t.filename = SRC_TEX + name + '.png'; t.destination_path = dest; t.destination_name = name
            t.automated = True; t.save = False; t.replace_existing = True
            AT.import_asset_tasks([t])
            tex = unreal.load_asset(dest + '/' + name)
            if ui:
                tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
                tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
                tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
                tex.set_editor_property('never_stream', True)
            tex.set_editor_property('srgb', True)
            L('tex', name, EAL.save_asset(dest + '/' + name, only_if_is_dirty=False))
        mp = '/Game/_Jelly/FX/M_FX_HitBurst'
        if not EAL.does_asset_exist(mp):
            mat = AT.create_asset('M_FX_HitBurst', '/Game/_Jelly/FX', unreal.Material, unreal.MaterialFactoryNew())
            mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
            mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
            mat.set_editor_property('two_sided', True)
            mat.set_editor_property('disable_depth_test', True)       # the burst is drawn over the bunny's head (camera is behind the bunny)
            ts = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
            ts.set_editor_property('parameter_name', 'HitTex')
            ts.set_editor_property('texture', unreal.load_asset('/Game/_Jelly/FX/T_FX_HitBurst'))
            gl = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 260)
            gl.set_editor_property('parameter_name', 'HitGlow'); gl.set_editor_property('default_value', 1.5)   # 3 (first build) burned it white
            m = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -380, 60)
            MEL.connect_material_expressions(ts, 'RGB', m, 'A'); MEL.connect_material_expressions(gl, '', m, 'B')
            MEL.connect_material_property(m, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            MEL.connect_material_property(ts, 'A', unreal.MaterialProperty.MP_OPACITY)
            MEL.recompile_material(mat)
            L('material saved', EAL.save_asset(mp, only_if_is_dirty=False))
        else:
            L('material exists', mp)
    # ================= hit burst glow only (existing material) =================
    if 'fxglow' in P['steps']:
        MEL = unreal.MaterialEditingLibrary
        mp = '/Game/_Jelly/FX/M_FX_HitBurst'
        mat = unreal.load_asset(mp)
        em = MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_EMISSIVE_COLOR)   # Multiply (tex.rgb x HitGlow)
        sp_ = [x for x in MEL.get_inputs_for_material_expression(mat, em) if isinstance(x, unreal.MaterialExpressionScalarParameter)]
        if len(sp_) != 1 or str(sp_[0].get_editor_property('parameter_name')) != 'HitGlow':
            raise RuntimeError('HitGlow parameter not found under Emissive: %s' % [type(x).__name__ for x in MEL.get_inputs_for_material_expression(mat, em)])
        old = sp_[0].get_editor_property('default_value')
        sp_[0].set_editor_property('default_value', float(P.get('hit_glow', 1.5)))
        MEL.recompile_material(mat)
        L('fxglow', old, '->', sp_[0].get_editor_property('default_value'), 'saved', EAL.save_asset(mp, only_if_is_dirty=False))
    # ================= WBP_BossHP (drone HP bar, top right) =================
    if 'hp' in P['steps']:
        if P.get('fresh_hp') and EAL.does_asset_exist(HPW):
            EAL.delete_asset(HPW); L('hp deleted old')
        if EAL.does_asset_exist(HPW):
            wbp = unreal.load_asset(HPW)
        else:
            f = unreal.WidgetBlueprintFactory(); f.set_editor_property('parent_class', unreal.UserWidget)
            wbp = AT.create_asset('WBP_BossHP', UIP, unreal.WidgetBlueprint, f)
        W = wbp_widgets(wbp)
        def add(cls, nm, parent):
            if nm in W:
                return W[nm]
            info = UMG.call_method('AddWidget', (wbp, cls, nm, parent, -1))
            w = as_obj(info.get_editor_property('widget'))
            if w is None:
                raise RuntimeError('AddWidget failed ' + nm)
            W[nm] = w
            return w
        def nodraw():
            b = unreal.SlateBrush(); b.set_editor_property('draw_as', unreal.SlateBrushDrawType.NO_DRAW_TYPE); return b
        def bar_style(pb, fill_brush):
            stl = unreal.ProgressBarStyle()
            stl.set_editor_property('background_image', nodraw())
            stl.set_editor_property('fill_image', fill_brush)
            stl.set_editor_property('marquee_image', nodraw())
            pb.set_editor_property('widget_style', stl)
            pb.set_editor_property('bar_fill_type', unreal.ProgressBarFillType.LEFT_TO_RIGHT)
            pb.set_editor_property('fill_color_and_opacity', unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
            pb.set_editor_property('percent', 1.0)
            try:
                pb.set_editor_property('border_padding', unreal.Vector2D(0.0, 0.0))
            except Exception:
                pass
            pb.set_editor_property('visibility', VIS_HTI)
        root = add(unreal.CanvasPanel, 'Root', None)
        hpr = add(unreal.CanvasPanel, 'HPRoot', root)
        slot_canvas(hpr, (-276, 100, 560, 66), (1, 0), (1, 0), (1, 0))     # right edge 1644 (left of the action card), same row as the wind-key gauge
        hpr.set_editor_property('visibility', VIS_COL)
        bg = add(unreal.Image, 'PanelBG', hpr)
        bg.set_editor_property('brush', rounded_brush((14, 22, 44, 0.92), (255, 160, 48, 1.0), 3.0, 18)); bg.set_editor_property('visibility', VIS_HTI)
        slot_canvas(bg, (0, 0, 0, 0), (0, 0), (1, 1))
        bb = add(unreal.Image, 'BarBG', hpr)
        bb.set_editor_property('brush', rounded_brush((5, 8, 18, 1.0), (120, 50, 12, 1.0), 2.0, 10)); bb.set_editor_property('visibility', VIS_HTI)
        slot_canvas(bb, (12, 14, 428, 38))
        lag = add(unreal.ProgressBar, 'LagBar', hpr); bar_style(lag, rounded_brush((255, 230, 140, 1.0), None, 0, 6)); slot_canvas(lag, (16, 18, 420, 30))
        mb = add(unreal.ProgressBar, 'MainBar', hpr)
        bar_style(mb, image_brush(unreal.load_asset(UIP + '/Textures/T_UI_BossHP_Fill'), (420, 30))); slot_canvas(mb, (16, 18, 420, 30))
        fl = add(unreal.Image, 'FlashImg', hpr)
        fl.set_editor_property('brush', rounded_brush((255, 255, 255, 1.0), None, 0, 6)); fl.set_editor_property('visibility', VIS_HTI)
        fl.set_editor_property('render_opacity', 0.0); slot_canvas(fl, (16, 18, 420, 30))
        for i in range(1, 10):
            tk = add(unreal.Image, 'Tick%d' % i, hpr)
            tk.set_editor_property('brush', rounded_brush((14, 22, 44, 0.9), None, 0, 1)); tk.set_editor_property('visibility', VIS_HTI)
            slot_canvas(tk, (16 + 42 * i - 1, 18, 3, 30))
        ib = add(unreal.Image, 'IconBox', hpr)
        ib.set_editor_property('brush', rounded_brush((24, 32, 64, 1.0), (255, 160, 48, 1.0), 2.0, 14)); ib.set_editor_property('visibility', VIS_HTI)
        slot_canvas(ib, (448, 5, 104, 56))
        ic = add(unreal.Image, 'Icon', hpr)
        ic.set_editor_property('brush', image_brush(unreal.load_asset(UIP + '/Textures/T_UI_Drone_Icon'), (100, 50))); ic.set_editor_property('visibility', VIS_HTI)
        slot_canvas(ic, (450, 8, 100, 50))
        for nm in ('HPRoot', 'LagBar', 'MainBar', 'FlashImg'):
            UMG.call_method('ToggleWidgetAsVariable', (wbp, W[nm], True))
        unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
        L('hp ui', sorted(W.keys()))
        # ---- graph ----
        for nm in ('MaxHP', 'HP', 'Lag', 'LagWait', 'T', 'ShakeT', 'FlashT', 'SlideX'):
            ensure_var(wbp, nm, 'float')
        ensure_var(wbp, 'Mode', 'int')
        BT.compile_blueprint(wbp)
        def wop(g, kind, a, b, x, y):
            n = node(g, find_tid(g, kind, 'Utilities|Operators|' + kind), x, y)
            link(a, None, n, 'A')
            if isinstance(b, unreal.BlueprintGraphPin):
                link(b, None, n, 'B')
            else:
                setv(n, 'B', b)
            return pin(n, 'ReturnValue', True)
        def wex(a, b, apin=None):
            pa = pin(a, apin, True) if apin else exec_pin(a, True)
            if not pa.try_create_connection(exec_pin(b)):
                raise RuntimeError('exec link failed %s -> %s' % (a.get_node_title(), b.get_node_title()))
            return b
        def wset(g, prev, var, val, x, y, apin=None):
            n = set_self(g, var, x, y)
            wex(prev, n, apin)
            if isinstance(val, unreal.BlueprintGraphPin):
                link(val, None, n, var)
            else:
                setv(n, var, val)
            return n
        def wget(g, var, x, y):
            return opin(get_self(g, var, x, y), var)
        def wcall(g, prev, tid_filter, must, target_var, x, y, apin=None):
            n = node(g, find_tid(g, tid_filter, must), x, y)
            wex(prev, n, apin)
            link(get_self(g, target_var, x - 200, y + 200), target_var, n, 'self')
            return n
        def wfn(g, kind, x, y, **pins_):
            n = node(g, find_tid(g, kind[0], kind[1]), x, y)
            for k, v in pins_.items():
                if isinstance(v, unreal.BlueprintGraphPin):
                    link(v, None, n, k)
                else:
                    setv(n, k, v)
            return pin(n, 'ReturnValue', True)
        CLAMP = ('Clamp(float)', 'Math|Float|Clamp'); FMAXT = ('Max(float)', 'Math|Float|Max'); SELF = ('SelectFloat', 'Math|Float|SelectFloat')
        SINT = ('Sin(Radians)', 'Math|Trig|Sin'); MV2 = ('MakeVector2D', 'Math|Vector2D|MakeVector2D')
        PCT = ('SetPercent', 'Class|ProgressBar|SetPercent'); TRANS = ('SetRenderTranslation', 'Widget|Transform|SetRenderTranslation')
        OPAC = ('SetRenderOpacity', 'Widget|SetRenderOpacity'); VISF = ('SetVisibility', 'Widget|SetVisibility')
        g = BT.get_graph(wbp, 'EventGraph')
        L('hp graph cleared', clear_graph(g))
        # Event Construct: HPRoot collapsed, Mode 0
        ec = node(g, find_tid(g, 'EventConstruct', 'AddEvent|UserInterface|EventConstruct'), 0, 0)
        v0 = wcall(g, ec, VISF[0], VISF[1], 'HPRoot', 300, 0); setv(v0, 'InVisibility', 'Collapsed')
        wset(g, v0, 'Mode', '0', 700, 0)
        # Event Tick
        y = 600
        tk = node(g, find_tid(g, 'EventTick', 'AddEvent|UserInterface|EventTick'), 0, y)
        dt = pin(tk, 'InDeltaTime', True)
        b0 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 300, y); wex(tk, b0)
        link(wop(g, 'Equal', wget(g, 'Mode', 0, y + 260), '0', 150, y + 260), None, b0, 'Condition')
        b1 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 600, y); wex(b0, b1, 'else')
        link(wop(g, 'Equal', wget(g, 'Mode', 400, y + 260), '1', 550, y + 260), None, b1, 'Condition')
        # -- Mode 1 slide in: T += dt, SlideX = 700 * (1-u)^2, u = clamp(T / 0.35)
        st = wset(g, b1, 'T', wop(g, 'Add', wget(g, 'T', 700, y + 300), dt, 900, y + 300), 900, y, 'then')
        tn = opin(st, 'Output_Get')
        u = wfn(g, CLAMP, 1300, y + 420, Value=wop(g, 'Multiply', tn, '2.857143', 1100, y + 420), Min='0.0', Max='1.0')
        w1 = wop(g, 'Add', wop(g, 'Multiply', u, '-1.0', 1500, y + 420), '1.0', 1700, y + 420)
        sx = wset(g, st, 'SlideX', wop(g, 'Multiply', wop(g, 'Multiply', w1, w1, 1900, y + 420), '700.0', 2100, y + 420), 1300, y)
        b2 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 1700, y); wex(sx, b2)
        link(wop(g, 'GreaterEqual', tn, '0.35', 1600, y + 260), None, b2, 'Condition')
        m2 = wset(g, b2, 'Mode', '2', 2000, y - 160, 'then')
        s0 = wset(g, m2, 'SlideX', '0.0', 2300, y - 160)
        # -- Mode 3 slide out: T += dt, SlideX = 700 * u^2, u = clamp(T / 0.3); done -> collapsed, Mode 0
        y3 = y + 900
        b3 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 900, y3); wex(b1, b3, 'else')
        link(wop(g, 'Equal', wget(g, 'Mode', 700, y3 + 260), '3', 850, y3 + 260), None, b3, 'Condition')
        st3 = wset(g, b3, 'T', wop(g, 'Add', wget(g, 'T', 1000, y3 + 300), dt, 1200, y3 + 300), 1200, y3, 'then')
        tn3 = opin(st3, 'Output_Get')
        u3 = wfn(g, CLAMP, 1600, y3 + 420, Value=wop(g, 'Multiply', tn3, '3.333333', 1400, y3 + 420), Min='0.0', Max='1.0')
        sx3 = wset(g, st3, 'SlideX', wop(g, 'Multiply', wop(g, 'Multiply', u3, u3, 1800, y3 + 420), '700.0', 2000, y3 + 420), 1600, y3)
        b4 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 2000, y3); wex(sx3, b4)
        link(wop(g, 'GreaterEqual', tn3, '0.3', 1900, y3 + 260), None, b4, 'Condition')
        vc = wcall(g, b4, VISF[0], VISF[1], 'HPRoot', 2300, y3 - 160, 'then'); setv(vc, 'InVisibility', 'Collapsed')
        wset(g, vc, 'Mode', '0', 2700, y3 - 160)
        # -- common (Mode 1 / 2 / 3 still showing): shake + slide translation, white flash, yellow lag bar drains after 0.35 s
        x = 2700; yc = y + 400
        sk = wset(g, s0, 'ShakeT', wop(g, 'Add', wget(g, 'ShakeT', x - 200, yc + 300), dt, x, yc + 300), x, yc)
        wex(b2, sk, 'else'); wex(b4, sk, 'else'); wex(b3, sk, 'else')
        skn = opin(sk, 'Output_Get')
        amp = wop(g, 'Multiply', wop(g, 'Add', wop(g, 'Multiply', skn, '-3.333333', x + 200, yc + 600), '1.0', x + 400, yc + 600), '9.0', x + 600, yc + 600)
        wav = wop(g, 'Multiply', wfn(g, SINT, x + 600, yc + 460, A=wop(g, 'Multiply', skn, '70.0', x + 400, yc + 460)), amp, x + 800, yc + 520)
        shk = wfn(g, SELF, x + 1000, yc + 460, A=wav, B='0.0', bPickA=wop(g, 'Less', skn, '0.3', x + 800, yc + 700))
        tr = wcall(g, sk, TRANS[0], TRANS[1], 'HPRoot', x + 1300, yc)
        link(wfn(g, MV2, x + 1300, yc + 460, X=wop(g, 'Add', wget(g, 'SlideX', x + 1000, yc + 300), shk, x + 1200, yc + 360), Y='0.0'), None, tr, 'Translation')
        sf = wset(g, tr, 'FlashT', wop(g, 'Add', wget(g, 'FlashT', x + 1500, yc + 300), dt, x + 1700, yc + 300), x + 1700, yc)
        op_ = wfn(g, FMAXT, x + 2100, yc + 460, A=wop(g, 'Add', wop(g, 'Multiply', opin(sf, 'Output_Get'), '-5.0', x + 1700, yc + 460), '0.85', x + 1900, yc + 460), B='0.0')
        so = wcall(g, sf, OPAC[0], OPAC[1], 'FlashImg', x + 2100, yc); link(op_, None, so, 'InOpacity')
        b5 = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x + 2500, yc); wex(so, b5)
        link(wop(g, 'Greater', wget(g, 'LagWait', x + 2300, yc + 300), '0.0', x + 2450, yc + 300), None, b5, 'Condition')
        wset(g, b5, 'LagWait', wop(g, 'Subtract', wget(g, 'LagWait', x + 2600, yc - 100), dt, x + 2800, yc - 100), x + 2800, yc - 220, 'then')
        lg = wfn(g, FMAXT, x + 3100, yc + 460, A=wget(g, 'HP', x + 2900, yc + 400), B=wop(g, 'Subtract', wget(g, 'Lag', x + 2700, yc + 560), wop(g, 'Multiply', dt, '4.0', x + 2700, yc + 700), x + 2900, yc + 560))
        sl = wset(g, b5, 'Lag', lg, x + 2800, yc + 160, 'else')
        lp = wcall(g, sl, PCT[0], PCT[1], 'LagBar', x + 3200, yc + 160)
        link(wop(g, 'Divide', opin(sl, 'Output_Get'), wget(g, 'MaxHP', x + 3000, yc + 900), x + 3200, yc + 900), None, lp, 'Percent')
        # ---- function ShowBar(Max, Now): bar full of Now / Max, slides in from the right
        g2 = fgraph(wbp, 'ShowBar', True); fparam(g2, 'Max', 'float'); fparam(g2, 'Now', 'float')
        BT.compile_blueprint(wbp)
        g2 = BT.get_graph(wbp, 'ShowBar')
        en = entry(g2); en.set_node_pos(IP(0, 0)); pmax = pin(en, 'Max', True); pnow = pin(en, 'Now', True)
        a = wset(g2, en, 'MaxHP', pmax, 250, 0); a = wset(g2, a, 'HP', pnow, 500, 0); a = wset(g2, a, 'Lag', pnow, 750, 0)
        a = wset(g2, a, 'LagWait', '0.0', 1000, 0); a = wset(g2, a, 'ShakeT', '9.0', 1250, 0); a = wset(g2, a, 'FlashT', '9.0', 1500, 0)
        a = wset(g2, a, 'Mode', '1', 1750, 0); a = wset(g2, a, 'T', '0.0', 2000, 0); a = wset(g2, a, 'SlideX', '700.0', 2250, 0)
        ratio = wop(g2, 'Divide', pnow, pmax, 2400, 400)
        p1 = wcall(g2, a, PCT[0], PCT[1], 'MainBar', 2600, 0); link(ratio, None, p1, 'Percent')
        p2 = wcall(g2, p1, PCT[0], PCT[1], 'LagBar', 3000, 0); link(ratio, None, p2, 'Percent')
        t2 = wcall(g2, p2, TRANS[0], TRANS[1], 'HPRoot', 3400, 0); link(wfn(g2, MV2, 3400, 400, X='700.0', Y='0.0'), None, t2, 'Translation')
        o2 = wcall(g2, t2, OPAC[0], OPAC[1], 'FlashImg', 3800, 0); setv(o2, 'InOpacity', '0.0')
        v2 = wcall(g2, o2, VISF[0], VISF[1], 'HPRoot', 4200, 0); setv(v2, 'InVisibility', 'SelfHitTestInvisible')
        # ---- function SetHP(Now): main bar jumps, lag bar waits 0.35 s, panel shakes, white flash
        g3 = fgraph(wbp, 'SetHP', True); fparam(g3, 'Now', 'float')
        BT.compile_blueprint(wbp)
        g3 = BT.get_graph(wbp, 'SetHP')
        en3 = entry(g3); en3.set_node_pos(IP(0, 0)); pn3 = pin(en3, 'Now', True)
        c1 = wset(g3, en3, 'HP', pn3, 250, 0)
        c2 = wcall(g3, c1, PCT[0], PCT[1], 'MainBar', 600, 0); link(wop(g3, 'Divide', pn3, wget(g3, 'MaxHP', 400, 400), 600, 400), None, c2, 'Percent')
        c3 = wset(g3, c2, 'LagWait', '0.35', 1000, 0); c4 = wset(g3, c3, 'ShakeT', '0.0', 1250, 0); wset(g3, c4, 'FlashT', '0.0', 1500, 0)
        # ---- function HideBar: slide out (Tick)
        g4 = fgraph(wbp, 'HideBar', True)
        en4 = entry(g4); en4.set_node_pos(IP(0, 0))
        h1 = wset(g4, en4, 'Mode', '3', 250, 0); wset(g4, h1, 'T', '0.0', 500, 0)
        BT.compile_blueprint(wbp)
        EAL.save_asset(HPW, only_if_is_dirty=False)
        L('WBP_BossHP done', var_names(wbp), 'nodes', len(list(BT.find_nodes(g, ''))))
    # ================= BP_BossArena components =================
    ARENA = HB + '/BP_BossArena'
    if 'comps' in P['steps']:
        sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        lib = unreal.SubobjectDataBlueprintFunctionLibrary
        bp = unreal.load_asset(ARENA)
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
        hb = comp('HitBurst', unreal.StaticMeshComponent, 'DefaultSceneRoot'); basic(hb)
        hb.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Plane.Plane'))
        hb.set_editor_property('override_materials', [unreal.load_asset('/Game/_Jelly/FX/M_FX_HitBurst')])
        hb.set_editor_property('cast_shadow', False)
        hb.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 300.0))
        hb.set_editor_property('relative_rotation', unreal.Rotator(roll=0.0, pitch=90.0, yaw=0.0))   # faces Cam_Boss like the dizzy stars
        hb.set_editor_property('relative_scale3d', unreal.Vector(0.3, 0.3, 0.3))
        hl = comp('HitLight', unreal.PointLightComponent, 'DefaultSceneRoot'); basic(hl)
        hl.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
        hl.set_editor_property('intensity', 60.0)               # 1500 (first build) made the floor white, 200 still made the drone face pale grey (11/22)
        hl.set_editor_property('attenuation_radius', 400.0)
        hl.set_editor_property('light_color', unreal.Color(r=255, g=235, b=190, a=255))   # keywords: positional order is B, G, R, A
        hl.set_editor_property('cast_shadows', False)
        hl.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 300.0))
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        L('comps', sorted(handles().keys()))
    # ================= BP_BossArena variables =================
    if 'vars' in P['steps']:
        bp = unreal.load_asset(ARENA)
        VARS = [('DroneHP', 'float'), ('DroneMaxHP', 'float'), ('AttackOn', 'bool'), ('AttackHits', 'int'), ('AttackMax', 'int'), ('TotalHits', 'int'),
                ('Punching', 'bool'), ('DroneDown', 'bool'), ('PunchStart', 'float'), ('PunchRate', 'float'), ('PunchHitDelay', 'float'),
                ('HitT', 'float'), ('HitPoint', 'vector'), ('HitBurstSize', 'float'), ('HitBurstTime', 'float')]
        for nm, kind in VARS:
            if nm not in var_names(bp):
                BT.add_variable(bp, nm, 'Vector' if kind == 'vector' else kind, None, None)
        for nm, cls in [('PunchAnim', unreal.AnimSequence), ('VictoryAnim', unreal.AnimSequence)]:
            if nm not in var_names(bp):
                BT.add_object_variable(bp, nm, cls.static_class(), None, None)
        if 'PunchLines' not in var_names(bp):
            BT.add_variable(bp, 'PunchLines', 'string', None, ContainerType.ARRAY)
        if 'HPWidget' not in var_names(bp):
            BT.add_object_variable(bp, 'HPWidget', unreal.load_class(None, HPW + '.WBP_BossHP_C'), None, None)
        for nm in ('DroneMaxHP', 'AttackMax', 'PunchAnim', 'PunchStart', 'PunchRate', 'PunchHitDelay', 'VictoryAnim', 'PunchLines', 'HitBurstSize', 'HitBurstTime'):
            BT.set_variable_instance_editable(bp, nm, True)
        BT.compile_blueprint(bp)
        cdo = unreal.get_default_object(unreal.load_class(None, ARENA + '.BP_BossArena_C'))
        cdo.set_editor_property('DroneHP', 10.0)
        cdo.set_editor_property('DroneMaxHP', 10.0)
        cdo.set_editor_property('AttackMax', 5)
        cdo.set_editor_property('PunchStart', 0.15)       # Boss_Punch_V3: right fist farthest forward at 0.40 s (boss45_punch_path.py)
        cdo.set_editor_property('PunchRate', 1.3)
        cdo.set_editor_property('PunchHitDelay', 0.2)     # (0.40 - 0.15) / 1.3 = 0.19 s after the squat
        cdo.set_editor_property('HitT', 9.0)
        cdo.set_editor_property('HitBurstSize', 2.2)      # hit burst plane: 220 units at full size (in front of the drone face; 1.5 read small)
        cdo.set_editor_property('HitBurstTime', 0.22)     # seconds the burst + light stay on
        cdo.set_editor_property('PunchAnim', unreal.load_asset(ANIMS + 'Boss_Punch_V3'))
        cdo.set_editor_property('VictoryAnim', unreal.load_asset(ANIMS + 'Boss_Victory_V3'))
        cdo.set_editor_property('PunchLines', ['얍!', '한 번 더!', '에잇!', '이얍!', '마지막 한 방!'])
        BT.compile_blueprint(bp)
        EAL.save_asset(ARENA, only_if_is_dirty=False)
        L('vars', [n for n in var_names(bp)][-20:])
        L('cdo', cdo.get_editor_property('DroneMaxHP'), cdo.get_editor_property('AttackMax'), cdo.get_editor_property('PunchAnim'), list(cdo.get_editor_property('PunchLines')))
    # ================= BP_BossArena graph helpers (from build_boss44.py) =================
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
    # ================= BP_BossArena graph (4-5): function + events =================
    if 'graph' in P['steps']:
        bp = unreal.load_asset(ARENA)
        g = BT.get_graph(bp, 'EventGraph')
        # 1) shells: function HitUpdate(Dt) + custom events, then compile so the call nodes get their pins
        ghu = fgraph(bp, 'HitUpdate', True); fparam(ghu, 'Dt', 'float')
        EV = {}; Y = {}
        for i, nm in enumerate(EVS):
            Y[nm] = EV_Y0 + i * EV_DY
            e = BT.add_event(bp, nm, IP(0, Y[nm]))
            e.set_node_pos(IP(0, Y[nm]))
            k = clear_event_tree(e)
            if k:
                L('cleared', nm, k)
            EV[nm] = e
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        _BlueprintCache.invalidate(bp)
        # ---------- function HitUpdate(Dt): punch hit = drone knocked back + nose up, hit burst pops (0.4 -> 1 x HitBurstSize in 0.08 s), off after HitBurstTime ----------
        g2 = ghu; en = entry(g2); en.set_node_pos(IP(0, 0)); dt = pin(en, 'Dt', True)
        b0 = T(g2, 'Branch', 300, 0); EX(en, b0); link(OP(g2, 'Lt', G(g2, 'HitT', 100, 300), '0.5', 300, 300), None, b0, 'Condition')
        st = S(g2, b0, 'HitT', OP(g2, 'Add', G(g2, 'HitT', 500, 300), dt, 700, 300), 600, 0, 'then')
        t = pin(st, 'Output_Get', True)
        kx = T(g2, 'FMax', 1300, 440); link(OP(g2, 'Add', OP(g2, 'Mul', t, '-3.333', 900, 440), '1.0', 1100, 440), None, kx, 'A'); setv(kx, 'B', '0.0')
        k = pin(kx, 'ReturnValue', True)                                   # 1 -> 0 in 0.3 s
        b1 = T(g2, 'Branch', 900, 0); EX(st, b1); link(OP(g2, 'Eq', G(g2, 'StunMode', 700, 600), '2', 900, 600), None, b1, 'Condition')
        off = MV(g2, 1500, 700, OP(g2, 'Mul', k, '34.0', 1300, 700), '0.0', OP(g2, 'Mul', k, '10.0', 1300, 820))
        nl = OP(g2, 'Add', aloc(g2, DRN(g2, 1300, 960), 1500, 960), off, 1700, 800)
        sa = EXT(g2, 'SetALoc', DRN(g2, 1500, 200), 1700, 0); EX(b1, sa, 'then'); link(nl, None, sa, 'NewLocation'); setv(sa, 'bTeleport', 'true')
        ar = EXT(g2, 'AddALRot', DRN(g2, 2000, 200), 2200, 0); EX(sa, ar)
        link(MR(g2, 2200, 420, pitch=OP(g2, 'Mul', k, '10.0', 2000, 420)), None, ar, 'DeltaRotation'); setv(ar, 'bTeleport', 'true')
        mn = T(g2, 'FMin', 2700, 600); link(OP(g2, 'Add', OP(g2, 'Mul', t, '7.5', 2300, 600), '0.4', 2500, 600), None, mn, 'A'); setv(mn, 'B', '1.0')
        sm_ = OP(g2, 'Mul', pin(mn, 'ReturnValue', True), G(g2, 'HitBurstSize', 2700, 760), 2900, 680)
        sc = EXT(g2, 'CSetScale', G(g2, 'HitBurst', 2500, 200), 2700, 0); EX(ar, sc); EX(b1, sc, 'else')
        link(MV(g2, 3100, 600, sm_, sm_, sm_), None, sc, 'NewScale')
        b2 = T(g2, 'Branch', 3000, 0); EX(sc, b2); link(OP(g2, 'Gt', t, G(g2, 'HitBurstTime', 2700, 360), 2900, 300), None, b2, 'Condition')
        v1 = vis(g2, b2, 'HitBurst', False, 3250, 0, apin='then')
        vis(g2, v1, 'HitLight', False, 3650, 0)
        L('HitUpdate built')
        # ---------- event ShowBossHP: HP bar made once, drone HP full, slides in (end of StartIntro) ----------
        y = Y['ShowBossHP']; e = EV['ShowBossHP']
        iv = T(g, 'IsValid', 300, y); EX(e, iv); link(G(g, 'HPWidget', 100, y + 200), None, iv, 'InputObject')
        pcn = T(g, 'PC', 550, y + 440)
        cw = T(g, 'CreateW', 750, y + 200); EX(iv, cw, 'Is Not Valid'); setv(cw, 'Class', HPW + '.WBP_BossHP_C'); link(pcn, 'ReturnValue', cw, 'OwningPlayer')
        shw = S(g, cw, 'HPWidget', pin(cw, 'ReturnValue', True), 1100, y + 200)
        av = EXT(g, 'AddVP', pin(cw, 'ReturnValue', True), 1400, y + 200); EX(shw, av); setv(av, 'ZOrder', '4')
        a = S(g, av, 'DroneHP', G(g, 'DroneMaxHP', 1500, y + 500), 1750, y); EX(iv, a, 'Is Valid')
        b = S(g, a, 'DroneDown', 'false', 2050, y)
        sb = EXT(g, 'ShowBar', G(g, 'HPWidget', 2150, y + 200), 2350, y); EX(b, sb)
        link(G(g, 'DroneMaxHP', 2150, y + 360), None, sb, 'Max'); link(pin(a, 'Output_Get', True), None, sb, 'Now')
        L('ShowBossHP built')
        # ---------- event StartAttackTurn (end of PartHit, drone dizzy): card + time bar = StunTime, bunny back to the middle lane ----------
        y = Y['StartAttackTurn']; e = EV['StartAttackTurn']
        b0 = T(g, 'Branch', 300, y); EX(e, b0); link(G(g, 'DroneDown', 100, y + 300), None, b0, 'Condition')
        a = S(g, b0, 'AttackOn', 'true', 600, y, 'else'); b = S(g, a, 'AttackHits', '0', 900, y); c = S(g, b, 'Punching', 'false', 1200, y)
        ln = dpin(EXT(g, 'Lane', BUN(g, 1300, y + 360), 1500, y + 360))
        bl = T(g, 'Branch', 1500, y); EX(c, bl); link(OP(g, 'Ne', ln, '0', 1700, y + 360), None, bl, 'Condition')
        sl = EXT(g, 'StepLane', BUN(g, 1750, y - 360), 1950, y - 320); EX(bl, sl, 'then'); link(OP(g, 'Mul', ln, '-1', 1900, y - 160), None, sl, 'Delta')
        sd = S(g, sl, 'Dodging', 'true', 2300, y - 320)
        dg = CALL(g, sd, 'StartDodge', 2600, y - 320)
        cd = sub_call(g, dg, 'Card', 2900, y); EX(bl, cd, 'else')
        setv(cd, 'Title', '버니 공격!'); setv(cd, 'ActionName', '스쿼트로 펀치'); setv(cd, 'Picture', TEX + 'T_UI_Squat_Tile_Long.T_UI_Squat_Tile_Long')
        tb = sub_call(g, cd, 'StartTB', 3600, y); link(G(g, 'StunTime', 3850, y + 440), None, tb, 'Duration')
        dl = delay(g, tb, '1.2', 4300, y)
        an_ = T(g, 'And', 4500, y + 360); link(G(g, 'AttackOn', 4300, y + 360), None, an_, 'A')
        link(OP(g, 'Eq', G(g, 'AttackHits', 4100, y + 500), '0', 4300, y + 500), None, an_, 'B')
        b2 = T(g, 'Branch', 4600, y); EX(dl, b2); link(an_, 'ReturnValue', b2, 'Condition')
        say(g, b2, '지금이야! 스쿼트로 때리자!', '2.0', 4900, y, 'then')
        L('StartAttackTurn built')
        # ---------- event DoPunch (BossSquatDown while AttackOn): 1 squat = 1 punch, at most AttackMax per turn ----------
        y = Y['DoPunch']; e = EV['DoPunch']
        c1 = T(g, 'And', 450, y + 360); link(F1(g, 'Not', G(g, 'Punching', 100, y + 360), 250, y + 360), None, c1, 'A')
        link(OP(g, 'Lt', G(g, 'AttackHits', 100, y + 500), G(g, 'AttackMax', 100, y + 620), 300, y + 500), None, c1, 'B')
        b0 = T(g, 'Branch', 300, y); EX(e, b0); link(c1, 'ReturnValue', b0, 'Condition')
        a = S(g, b0, 'Punching', 'true', 650, y, 'then')
        b = S(g, a, 'AttackHits', OP(g, 'Add', G(g, 'AttackHits', 800, y + 300), '1', 1000, y + 300), 950, y)
        c = S(g, b, 'TotalHits', OP(g, 'Add', G(g, 'TotalHits', 1100, y + 300), '1', 1300, y + 300), 1250, y)
        mesh = bmesh(g, 1400, y + 320)
        pa = EXT(g, 'PlayAnim', mesh, 1600, y); EX(c, pa); link(G(g, 'PunchAnim', 1400, y + 480), None, pa, 'NewAnimToPlay'); setv(pa, 'bLooping', 'false')
        sp = EXT(g, 'SetPos', mesh, 1900, y); EX(pa, sp); link(G(g, 'PunchStart', 1750, y + 480), None, sp, 'InPos'); setv(sp, 'bFireNotifies', 'false')
        rt = EXT(g, 'SetRate', mesh, 2200, y); EX(sp, rt); link(G(g, 'PunchRate', 2050, y + 480), None, rt, 'Rate')
        idx = OP(g, 'Sub', pin(b, 'Output_Get', True), '1', 2300, y + 640)
        line = arr_get(g, G(g, 'PunchLines', 2300, y + 800), idx, 2500, y + 680)
        sy = EXT(g, 'Say', BUN(g, 2500, y + 200), 2700, y); EX(rt, sy); link(line, None, sy, 'Line'); setv(sy, 'Duration', '1.0')
        d1 = T(g, 'Delay', 3000, y); EX(sy, d1); link(G(g, 'PunchHitDelay', 2850, y + 300), None, d1, 'Duration')
        ph = CALL(g, d1, 'PunchHit', 3300, y)
        d2 = delay(g, ph, '0.45', 3550, y)
        p0 = S(g, d2, 'Punching', 'false', 3800, y)
        CALL(g, p0, 'PlayStand', 4100, y)
        L('DoPunch built')
        # ---------- event PunchHit (0.2 s into the punch): HP -1, bar, burst in front of the drone face + light, knock back, 0 -> DroneDefeated ----------
        y = Y['PunchHit']; e = EV['PunchHit']
        hx = T(g, 'FMax', 500, y + 300); link(OP(g, 'Sub', G(g, 'DroneHP', 100, y + 300), '1.0', 300, y + 300), None, hx, 'A'); setv(hx, 'B', '0.0')
        a = S(g, e, 'DroneHP', pin(hx, 'ReturnValue', True), 700, y)
        hpv = pin(a, 'Output_Get', True)
        iv = T(g, 'IsValid', 1000, y); EX(a, iv); link(G(g, 'HPWidget', 800, y + 300), None, iv, 'InputObject')
        sh = EXT(g, 'SetHP', G(g, 'HPWidget', 1150, y - 300), 1350, y - 260); EX(iv, sh, 'Is Valid'); link(hpv, None, sh, 'Now')
        ht = S(g, sh, 'HitT', '0.0', 1700, y); EX(iv, ht, 'Is Not Valid')
        md = T(g, 'Mod', 1300, y + 760); link(G(g, 'AttackHits', 1100, y + 760), None, md, 'A'); setv(md, 'B', '2')
        side = T(g, 'SelF', 1700, y + 640); setv(side, 'A', '40.0'); setv(side, 'B', '-40.0')
        link(OP(g, 'Eq', pin(md, 'ReturnValue', True), '1', 1500, y + 760), None, side, 'bPickA')
        sdv = pin(side, 'ReturnValue', True)
        hp_pt = OP(g, 'Add', aloc(g, DRN(g, 1700, y + 400), 1900, y + 400), MV(g, 1900, y + 560, '-215.0', sdv, '-30.0'), 2100, y + 460)   # face front = drone - 175
        sp = S(g, ht, 'HitPoint', hp_pt, 2000, y)
        hpo = pin(sp, 'Output_Get', True)
        s0 = OP(g, 'Mul', G(g, 'HitBurstSize', 2300, y + 760), '0.4', 2500, y + 760)
        xf = T(g, 'MakeXf', 2700, y + 400); link(hpo, None, xf, 'Location'); link(MV(g, 2700, y + 760, s0, s0, s0), None, xf, 'Scale')
        link(MR(g, 2500, y + 560, roll='90.0', pitch=OP(g, 'Mul', sdv, '0.4', 2300, y + 600), yaw='90.0'), None, xf, 'Rotation')   # faces Cam_Boss, tilted +-16 deg
        s1 = EXT(g, 'CSetXf', G(g, 'HitBurst', 2700, y + 200), 2900, y); EX(sp, s1); link(xf, 'ReturnValue', s1, 'NewTransform'); setv(s1, 'bTeleport', 'true')
        v1 = vis(g, s1, 'HitBurst', True, 3200, y)
        l2 = cloc(g, v1, 'HitLight', OP(g, 'Add', hpo, MV(g, 3400, y + 560, '-100.0', '0.0', '20.0'), 3600, y + 460), 3600, y)
        v2 = vis(g, l2, 'HitLight', True, 4000, y)
        sk = shake(g, v2, hpo, '2600.0', 4400, y)
        bd = T(g, 'Branch', 4700, y); EX(sk, bd); link(OP(g, 'Le', hpv, '0.0', 4550, y + 300), None, bd, 'Condition')
        CALL(g, bd, 'DroneDefeated', 5000, y - 160, 'then')
        bm = T(g, 'Branch', 5000, y + 160); EX(bd, bm, 'else')
        link(OP(g, 'Ge', G(g, 'AttackHits', 4800, y + 460), G(g, 'AttackMax', 4800, y + 580), 5000, y + 460), None, bm, 'Condition')
        mx = T(g, 'FMax', 5400, y + 460); link(G(g, 'StunT', 5200, y + 460), None, mx, 'A')
        link(OP(g, 'Sub', G(g, 'StunTime', 5200, y + 600), '1.0', 5400, y + 600), None, mx, 'B')
        S(g, bm, 'StunT', pin(mx, 'ReturnValue', True), 5300, y + 160, 'then')      # all punches used -> the stun ends 1 s later
        L('PunchHit built')
        # ---------- event EndAttackTurn (start of StunEnd): card off, result picture (at least one punch = success) ----------
        y = Y['EndAttackTurn']; e = EV['EndAttackTurn']
        b0 = T(g, 'Branch', 300, y); EX(e, b0); link(G(g, 'AttackOn', 100, y + 300), None, b0, 'Condition')
        a = S(g, b0, 'AttackOn', 'false', 600, y, 'then')
        st_ = sub_call(g, a, 'StopTB', 900, y)
        rs = sub_call(g, st_, 'Result', 1600, y); link(OP(g, 'Gt', G(g, 'AttackHits', 1700, y + 440), '0', 1900, y + 440), None, rs, 'Success')
        L('EndAttackTurn built')
        # ---------- event DroneDefeated (HP 0): drone pops up, crashes to the floor, smoke + flash + big shake, bunny victory (4-6 continues) ----------
        y = Y['DroneDefeated']; e = EV['DroneDefeated']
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
        sm1 = smoke_at(g, ro, aloc(g, DRN(g, x, y + 560), x + 200, y + 560), x, y); x += 950
        upl = OP(g, 'Add', aloc(g, DRN(g, x, y + 700), x + 200, y + 700), MV(g, x + 200, y + 840, '40.0', '0.0', '70.0'), x + 400, y + 760)
        up = move_drone(g, sm1, upl, MR(g, x + 400, y + 600, roll='10.0', pitch='-8.0', yaw='190.0'), '0.3', x, y, ease_in=False, ease_out=True); x += 900
        bv = T(g, 'BreakVec', x + 200, y + 900); link(aloc(g, DRN(g, x, y + 900), x, y + 1000), None, bv, 'InVec')
        crash = MV(g, x + 500, y + 860, OP(g, 'Add', pin(bv, 'X', True), '120.0', x + 400, y + 760), pin(bv, 'Y', True),
                   OP(g, 'Add', G(g, 'LaserFloorZ', x + 200, y + 1100), '150.0', x + 400, y + 1100))
        dn = move_drone(g, up, crash, MR(g, x + 500, y + 600, roll='28.0', pitch='-16.0', yaw='200.0'), '0.45', x, y, ease_in=True, ease_out=False, apin='then'); x += 900
        cl = aloc(g, DRN(g, x, y + 600), x + 200, y + 600)
        sk = shake(g, dn, cl, '6000.0', x, y, apin='then'); x += 350
        fl = cloc(g, sk, 'BoxFlash', cl, x, y); x += 400
        fv = vis(g, fl, 'BoxFlash', True, x, y); x += 400
        sm2 = smoke_at(g, fv, cl, x, y); x += 950
        d1 = delay(g, sm2, '0.2', x, y); x += 250
        fo = vis(g, d1, 'BoxFlash', False, x, y); x += 400
        mesh = bmesh(g, x, y + 320)
        pv = EXT(g, 'PlayAnim', mesh, x + 200, y); EX(fo, pv); link(G(g, 'VictoryAnim', x, y + 480), None, pv, 'NewAnimToPlay'); setv(pv, 'bLooping', 'false'); x += 500
        rr = EXT(g, 'SetRate', mesh, x, y); EX(pv, rr); setv(rr, 'Rate', '1.0'); x += 300
        sy = say(g, rr, '해냈다! 드론을 쓰러뜨렸어!', '2.8', x, y); x += 450
        d2 = delay(g, sy, '1.2', x, y); x += 250
        de = deact(g, d2, 'BoxSmoke', x, y); x += 400
        d3 = delay(g, de, '3.3', x, y); x += 250
        mesh2 = bmesh(g, x, y + 320)
        pi_ = EXT(g, 'PlayAnim', mesh2, x + 200, y); EX(d3, pi_); setv(pi_, 'NewAnimToPlay', FIDLE); setv(pi_, 'bLooping', 'true')
        L('DroneDefeated built')
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        L('graph done, new nodes', len(MADE))
    # ================= patches on the existing BP_BossArena graphs =================
    if 'patch' in P['steps']:
        bp = unreal.load_asset(ARENA)
        g = BT.get_graph(bp, 'EventGraph'); gs = BT.get_graph(bp, 'BossStretch')
        _BlueprintCache.invalidate(bp)
        have = {n.get_name(): n for n in BT.find_nodes(g, '')}
        haves = {n.get_name(): n for n in BT.find_nodes(gs, '')}
        def norm(s):
            return str(s).replace(' ', '').lower()
        def need(nm, title, hv=None):
            n = (hv or have).get(nm)
            if n is None or norm(n.get_node_title()) != norm(title):
                raise RuntimeError('patch target %s is not "%s" (found %s)' % (nm, title, None if n is None else n.get_node_title()))
            return n
        def nxt(n, pname):
            return [c.get_owning_node() for c in pin(n, pname, True).list_connected_pins()]
        def nxt_names(n, pname):
            return [x.get_name() for x in nxt(n, pname)]
        def pos(n):
            p = n.get_node_pos()
            return p.x, p.y
        # check everything first, change nothing until all targets look right
        vs27 = need('K2Node_VariableSet_27', 'Set Dodging'); cf54 = need('K2Node_CallFunction_54', 'Play Animation')
        vs20 = need('K2Node_VariableSet_20', 'Set LastSquatHold'); cf58 = need('K2Node_CallFunction_58', 'Set Play Rate')
        b6 = need('K2Node_IfThenElse_6', 'Branch'); b35 = need('K2Node_IfThenElse_35', 'Branch')
        s0 = need('K2Node_IfThenElse_0', 'Branch', haves); s1 = need('K2Node_IfThenElse_1', 'Branch', haves)
        b36 = need('K2Node_IfThenElse_36', 'Branch')
        cf371 = need('K2Node_CallFunction_371', 'Set Visibility')
        ce27 = need('K2Node_CustomEvent_27', 'StunEnd'); cf372 = need('K2Node_CallFunction_372', 'Set Visibility')
        cf400 = need('K2Node_CallFunction_400', 'StunUpdate'); b11 = need('K2Node_IfThenElse_11', 'Branch'); ev2 = need('K2Node_Event_2', 'Event Tick')
        vs49 = need('K2Node_VariableSet_49', 'Set HomeX'); cf113 = need('K2Node_CallFunction_113', 'Delay')
        cond_src = [c.get_owning_node() for c in pin(b36, 'Condition').list_connected_pins()]
        if len(cond_src) != 1:
            raise RuntimeError('PlayStand branch condition has %d sources' % len(cond_src))
        old_or = cond_src[0]
        old_or_ins = [norm(c.get_owning_node().get_node_title()) for p in pins(old_or, IN) for c in p.list_connected_pins()]
        done = {'squat_down': nxt_names(vs27, 'then') != [cf54.get_name()], 'squat_up': nxt_names(vs20, 'then') != [cf58.get_name()],
                'jump': nxt_names(b6, 'then') != [b35.get_name()], 'stretch': nxt_names(s0, 'then') != [s1.get_name()],
                'stand': 'getpicking' not in old_or_ins, 'parthit': any(norm(n.get_node_title()) == 'startattackturn' for n in nxt(cf371, 'then')),
                'stunend': nxt_names(ce27, 'then') != [cf372.get_name()], 'tick': nxt_names(cf400, 'then') != [b11.get_name()],
                'intro': nxt_names(vs49, 'then') != [cf113.get_name()]}
        L('patch state', json.dumps(done))
        if not done['squat_down']:     # BossSquatDown: ... Set Dodging -> Branch(AttackOn) -> DoPunch / (old) squat anim
            x, y = pos(cf54)
            br = T(g, 'Branch', x - 60, y + 300); link(G(g, 'AttackOn', x - 280, y + 460), None, br, 'Condition')
            EX(vs27, br); CALL(g, br, 'DoPunch', x + 260, y + 300, 'then'); EX(br, cf54, 'else')
            L('patched BossSquatDown')
        if not done['squat_up']:       # BossSquatUp: ... Set LastSquatHold -> Branch(AttackOn) -> (old) play rate 1 + stand only when not attacking
            x, y = pos(cf58)
            br = T(g, 'Branch', x - 60, y + 300); link(G(g, 'AttackOn', x - 280, y + 460), None, br, 'Condition')
            EX(vs20, br); EX(br, cf58, 'else')
            L('patched BossSquatUp')
        if not done['jump']:           # BossJumpSquat: InputOn -> Branch(AttackOn) -> (old) Branch(ThrowReady) only when not attacking
            x, y = pos(b35)
            br = T(g, 'Branch', x - 60, y + 300); link(G(g, 'AttackOn', x - 280, y + 460), None, br, 'Condition')
            EX(b6, br, 'then'); EX(br, b35, 'else')
            L('patched BossJumpSquat')
        if not done['stretch']:        # BossStretch (function): InputOn -> Branch(AttackOn) -> (old) Squatting check only when not attacking
            x, y = pos(s1)
            br = T(gs, 'Branch', x - 60, y + 300); link(G(gs, 'AttackOn', x - 280, y + 460), None, br, 'Condition')
            EX(s0, br, 'then'); EX(br, s1, 'else')
            L('patched BossStretch')
        if not done['stand']:          # PlayStand: skip also while Punching or DroneDown
            x, y = pos(b36)
            o3 = T(g, 'Or', x - 260, y + 600); link(G(g, 'Punching', x - 500, y + 600), None, o3, 'A'); link(G(g, 'DroneDown', x - 500, y + 720), None, o3, 'B')
            o2 = T(g, 'Or', x - 60, y + 480); link(old_or, 'ReturnValue', o2, 'A'); link(o3, 'ReturnValue', o2, 'B')
            link(o2, 'ReturnValue', b36, 'Condition')
            L('patched PlayStand')
        if not done['parthit']:        # PartHit end (stars on) -> StartAttackTurn
            x, y = pos(cf371)
            CALL(g, cf371, 'StartAttackTurn', x + 400, y, 'then')
            L('patched PartHit')
        if not done['stunend']:        # StunEnd -> EndAttackTurn -> (old) stars off ...
            x, y = pos(ce27)
            ea = CALL(g, ce27, 'EndAttackTurn', x + 60, y + 300)
            EX(ea, cf372)
            L('patched StunEnd')
        if not done['tick']:           # Tick: ... StunUpdate -> HitUpdate(Dt) -> (old) Branch WindOn
            x, y = pos(cf400)
            hu = CALL(g, cf400, 'HitUpdate', x + 40, y + 300); link(pin(ev2, 'DeltaSeconds', True), None, hu, 'Dt')
            EX(hu, b11)
            L('patched Tick')
        if not done['intro']:          # StartIntro: Set HomeX -> ShowBossHP -> (old) Delay 2.0 -> StartWind
            x, y = pos(cf113)
            sbh = CALL(g, vs49, 'ShowBossHP', x - 40, y + 300)
            EX(sbh, cf113)
            L('patched StartIntro')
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
            for nm in ('DroneMaxHP', 'AttackMax', 'PunchAnim', 'PunchStart', 'PunchRate', 'PunchHitDelay', 'VictoryAnim', 'PunchLines', 'HitBurstSize', 'HitBurstTime'):
                v = cdo.get_editor_property(nm); old = a.get_editor_property(nm)
                same = (list(old) == list(v)) if nm == 'PunchLines' else (old == v)
                if not same:
                    a.set_editor_property(nm, v)
                L('sync', a.get_actor_label(), nm, 'same' if same else 'SET', a.get_editor_property(nm) if nm != 'PunchLines' else len(a.get_editor_property(nm)))
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
    if P.get('rollback', True) and any(s in P['steps'] for s in ('graph', 'patch')) and MADE:
        k = 0
        for n in reversed(MADE):
            try:
                BT.delete_node(n); k += 1
            except Exception:
                pass
        L('rollback: deleted', k, 'new nodes')
