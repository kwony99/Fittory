# build_stage_clear3.py - 스테이지 클리어 동작 리포트 (2026-12-09, HANDOFF 45, design Docs/AI_Handoff/specs/2026-12-09-result-report-design.md,
#   plan Docs/AI_Handoff/plans/2026-12-09-result-report-plan.md Task 4 ~ 7). Editor, NOT in Play, any level open (L_MainStage is
#   never saved by this tool). Uses bp_build_helpers.py. Log 'CLAUDE| SC3'.
#  steps (P['steps']):
#   'tex'   the report textures T_UI_Report_Title / Flame / BtnO / RingBase (Docs/UI_Source/StageClear/textures, made by
#           make_report_tex.py) -> /Game/_Jelly/Home/UI/Textures (import_home_ui_assets.py, only those 4)
#   'ring'  material /Game/_Jelly/UI/M_UI_Ring (User Interface, translucent): one Custom node draws the value ring of a card -
#           Percent 0..1 from 12 o'clock clockwise with round caps, FillColor on TrackColor, dark InnerColor disc, Thickness =
#           ring width / outer radius (18 / 71.5 from the mockup). Colours = the mockup's (linear).
#   'tree'  WBP_StageClear2 widget tree from the new spec (Docs/UI_Source/StageClear/spec/spec_WBP_StageClear2.json, spec_report.py):
#           first the old ApplyRecord nodes, the button events and every old widget are taken out (the asset itself stays, so
#           BP_BossArena / BP_GameManager references to it keep working), then build_home_ui.py adds the new widgets in spec order,
#           then Ring0..2 get M_UI_Ring as their brush
#   'widget' WBP_StageClear2 graph: SetRing(Img, Pct, Value) / PickAdvice() / ApplyRecord + events GoTraining (L_Home?Training) /
#           GoHome / Retry + the 3 buttons (design 4장 표, plan Task 5)
#   'check' read-only: widgets, variables, material parameters
#   'gm'    BP_GameManager (Task 6): vars ModelClient / ModelAcked / ResetTries / ResetTimer / FormSquat / FormCrunch (-1) /
#           RepSquatFail, events ResetModel (StartRun, main stage) + SendModelReset (/jelly/model/reset to 127.0.0.1:7001 every
#           second until /jelly/model/resetok, at most 30), OSC front: resetok -> answered / report (after the answer) ->
#           FormSquat / FormCrunch = argument 4, CountRep + squatfail, Enter on the clear screen -> GoTraining
#   'player' BP_Player: JumpCards + 1 when a jumpsquat card starts, JumpCardsOk + 1 when it ends in success
#   'arena' BP_BossArena ShowStageClear: + FormSquat / FormCrunch / SquatFails / JumpCards / JumpCardsOk, focus 훈련소 가기
#   'sync'  the open level's manager gets FormSquat / FormCrunch = -1 (sync_instance_defaults)
#   'home'  BP_HomeManager BeginPlay: L_Home opened with the option Training (훈련소 가기) -> WBP_Home.StartTab 1 before Add to Viewport
#  py P={'steps':['tex','ring','tree','check']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_stage_clear3.py',encoding='utf-8').read())
import unreal, traceback, json
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
from editor_toolset.toolsets.blueprint import _BlueprintCache
def L(*a):
    unreal.log('CLAUDE| SC3 ' + ' '.join(str(x) for x in a))
_L3 = L                     # other tools exec'd here (import_home_ui_assets, build_home_ui) define their own L
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['check'])
_steps = list(P['steps'])
SC2_PATH = '/Game/_Jelly/UI/WBP_StageClear2'
SC2_CLS = SC2_PATH + '.WBP_StageClear2_C'
RING_PATH = '/Game/_Jelly/UI/M_UI_Ring'
TEXS = ['T_UI_Report_Title', 'T_UI_Report_Flame', 'T_UI_Report_BtnO', 'T_UI_Report_RingBase']
SPEC_DIR = ROOT + 'Docs/UI_Source/StageClear/spec/'
META = json.load(open(ROOT + 'Docs/UI_Source/StageClear/textures/_meta_report.json', encoding='utf-8'))
COL = META['colors']
def lin(c):
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(r=f(c[0]), g=f(c[1]), b=f(c[2]), a=1.0)
RING_HLSL = r'''
float2 p = UV * 2.0 - 1.0;
float r = length(p);
float aa = max(fwidth(r), 0.0001);
float ri = 1.0 - Thickness;
float outer = 1.0 - smoothstep(1.0 - aa, 1.0, r);
float inner = smoothstep(ri - aa, ri, r);
float ang = atan2(p.x, -p.y) / 6.2831853;
if (ang < 0.0) ang += 1.0;
float pc = saturate(Percent);
float has = pc > 0.0005 ? 1.0 : 0.0;
float mr = (1.0 + ri) * 0.5;
float hw = Thickness * 0.5;
float a1 = pc * 6.2831853;
float2 c0 = float2(0.0, -mr);
float2 c1 = float2(sin(a1) * mr, -cos(a1) * mr);
float cap = has * max(1.0 - smoothstep(hw - aa, hw, length(p - c0)), 1.0 - smoothstep(hw - aa, hw, length(p - c1)));
float onArc = (ang <= pc) ? has : 0.0;
float band = outer * inner;
float arcm = max(onArc * band, cap);
float3 col = lerp(TrackColor.rgb, FillColor.rgb, arcm);
col = lerp(InnerColor.rgb, col, max(inner, cap));
return float4(col, max(outer, cap));
'''

def step_tex():
    global P
    keep = P
    P = {'tex_dir': '../StageClear/textures', 'do_font': False, 'only_tex': TEXS}
    try:
        exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/import_home_ui_assets.py', encoding='utf-8').read(), globals())
    finally:
        P = keep
        globals()['L'] = _L3
    for t in TEXS:
        L('tex', t, EAL.does_asset_exist('/Game/_Jelly/Home/UI/Textures/' + t))

def step_ring():
    MEL = unreal.MaterialEditingLibrary
    if EAL.does_asset_exist(RING_PATH):
        m = unreal.load_asset(RING_PATH)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_UI_Ring', '/Game/_Jelly/UI', unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_UI)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 0)
    cu.set_editor_property('code', RING_HLSL)
    cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cu.set_editor_property('description', 'Ring')
    names = ['UV', 'Percent', 'Thickness', 'FillColor', 'TrackColor', 'InnerColor']
    ins = []
    for n in names:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    cu.set_editor_property('inputs', ins)
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -800, -200)
    MEL.connect_material_expressions(uv, '', cu, 'UV')
    y = -60
    for n, v in (('Percent', 0.0), ('Thickness', META['ring']['thickness'])):
        s = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -800, y)
        s.set_editor_property('parameter_name', n); s.set_editor_property('default_value', float(v))
        MEL.connect_material_expressions(s, '', cu, n); y += 120
    for n, c in (('FillColor', COL['ring_green']), ('TrackColor', COL['ring_track']), ('InnerColor', COL['ring_inner'])):
        v = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -800, y)
        v.set_editor_property('parameter_name', n); v.set_editor_property('default_value', lin(c))
        MEL.connect_material_expressions(v, '', cu, n); y += 160
    rgb = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, -40)
    for k, on in (('r', True), ('g', True), ('b', True), ('a', False)):
        rgb.set_editor_property(k, on)
    al = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -150, 120)
    for k, on in (('r', False), ('g', False), ('b', False), ('a', True)):
        al.set_editor_property(k, on)
    MEL.connect_material_expressions(cu, '', rgb, ''); MEL.connect_material_expressions(cu, '', al, '')
    MEL.connect_material_property(rgb, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(al, '', unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(m)
    EAL.save_asset(RING_PATH, only_if_is_dirty=False)
    L('ring material', 'scalars', [str(x) for x in MEL.get_scalar_parameter_names(m)], 'vectors', [str(x) for x in MEL.get_vector_parameter_names(m)])

def widget_list(w):
    out = []
    res = UMG.call_method('GetWidgets', (w,))
    for info in res.get_editor_property('widgets'):
        x = info.get_editor_property('widget')
        if x is not None:
            out.append(x)
    return out

def step_tree():
    w = unreal.load_asset(SC2_PATH)
    ga = fgraph(w, 'ApplyRecord', True)              # old ApplyRecord nodes out (they use BunnyLine / old texts)
    g = BT.get_graph(w, 'EventGraph')
    n0 = 0
    for n in list(BT.find_nodes(g, '')):
        if isinstance(n, unreal.K2Node_ComponentBoundEvent):
            for c in chain_nodes(n):
                if c is not n:
                    BT.delete_node(c); n0 += 1
            BT.delete_node(n); n0 += 1
    BT.compile_blueprint(w); _BlueprintCache.invalidate(w)
    L('tree: old bound events + chains out', n0)
    ws = widget_list(w)
    top = [x for x in ws if x.get_name() != 'Root' and x.get_parent() is not None and x.get_parent().get_name() == 'Root']
    for x in top:
        UMG.call_method('RemoveWidget', (w, x))
    L('tree: removed top widgets', [x.get_name() for x in top], 'left', [x.get_name() for x in widget_list(w)])
    BT.compile_blueprint(w); _BlueprintCache.invalidate(w)
    global P
    keep = P
    P = {'only': ['WBP_StageClear2'], 'spec_dir': SPEC_DIR, 'ui_dir': '/Game/_Jelly/UI', 'fresh': False, 'save': True}
    try:
        exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_home_ui.py', encoding='utf-8').read(), globals())
    finally:
        P = keep
        globals()['L'] = _L3
    w = unreal.load_asset(SC2_PATH)
    mat = unreal.load_asset(RING_PATH)
    byname = {x.get_name(): x for x in widget_list(w)}
    for k in range(3):
        im = byname['Ring%d' % k]
        b = im.get_editor_property('brush')
        b.set_editor_property('resource_object', mat)
        im.set_editor_property('brush', b)
    BT.compile_blueprint(w); EAL.save_asset(SC2_PATH, only_if_is_dirty=False)
    L('tree: widgets', len(byname), 'rings ->', [str(byname['Ring%d' % k].get_editor_property('brush').get_editor_property('resource_object').get_name()) for k in range(3)])

# ---------------- 'widget': WBP_StageClear2 graph (Task 5) ----------------
WVARS = [('FormSquat', 'float', -1.0), ('FormCrunch', 'float', -1.0), ('JumpCards', 'int', 0), ('JumpCardsOk', 'int', 0),
         ('SquatFails', 'int', 0), ('JumpPct', 'float', -1.0), ('AdvIdx', 'int', -1), ('AdvVal', 'float', 1000.0)]
GOOD = ('고르게 잘했어요!', '훈련소에서 다른 운동도 해 봐요')
def lc_str(c):
    v = lin(c)
    return '(R=%.6f,G=%.6f,B=%.6f,A=1.0)' % (v.r, v.g, v.b)
def set_text_lit(g, prev, prevpin, wpin, text, x, y):
    st = node(g, find_tid(g, 'SetText(Text)', 'Widget|SetText(Text)'), x, y)
    link(prev, prevpin, st, 'execute'); link(wpin, None, st, 'self'); setv(st, 'InText', text)
    return st
def cmp_(g, sym, a, x, y, b=None, bval=None):
    return op(g, sym, a, b, x, y, bval)
def step_widget():
    w = unreal.load_asset(SC2_PATH)
    for nm, kind, _ in WVARS:
        ensure_var(w, nm, kind, editable=True)
    for nm in ('SquatReps', 'StretchReps', 'JumpReps'):
        ensure_var(w, nm, 'int', editable=True)
    for nm in ('GoHome', 'Retry', 'GoTraining'):
        BT.add_event(w, nm, IP(0, 0))
    refresh_types(w); _BlueprintCache.invalidate(w)
    BT.compile_blueprint(w)
    cdo = unreal.get_default_object(unreal.load_class(None, SC2_CLS))
    for nm, kind, v in WVARS:
        cdo.set_editor_property(nm, v)
    # ---- SetRing(Img, Pct, Value): -1 = no value ("—", grey, 0) / >= 70 green / else orange, Percent = Value / 100 ----
    gr = fgraph(w, 'SetRing', True)
    fparam(gr, 'Img', 'obj', cls=unreal.Image.static_class())
    fparam(gr, 'Pct', 'obj', cls=unreal.TextBlock.static_class())
    fparam(gr, 'Value', 'float')
    BT.compile_blueprint(w); _BlueprintCache.invalidate(w)
    e = entry(gr); e.set_node_pos(IP(0, 0))
    img, pct, val = pin(e, 'Img', True), pin(e, 'Pct', True), pin(e, 'Value', True)
    gd = BT.create_node(gr, find_tid(gr, 'GetDynamicMaterial', None, ctx=img), IP(250, 0), unreal.Image.static_class())
    if gd is None:
        raise RuntimeError('GetDynamicMaterial (Image) not made')
    link(img, None, gd, 'self')
    prev, pp = e, 'then'
    if has_exec(gd):
        link(e, 'then', gd, 'execute'); prev, pp = gd, 'then'
    mid_ = opin(gd, 'ReturnValue')
    MIDC = unreal.MaterialInstanceDynamic.static_class()
    def setvec(x, y, col):
        n = BT.create_node(gr, 'Rendering|Material|SetVectorParameterValue', IP(x, y), MIDC)
        if n is None:
            raise RuntimeError('SetVectorParameterValue not made')
        link(mid_, None, n, 'self'); setv(n, 'ParameterName', 'FillColor'); setv(n, 'Value', lc_str(col))
        return n
    def setsc(x, y, vpin=None, lit=None):
        n = BT.create_node(gr, 'Rendering|Material|SetScalarParameterValue', IP(x, y), MIDC)
        if n is None:
            raise RuntimeError('SetScalarParameterValue not made')
        link(mid_, None, n, 'self'); setv(n, 'ParameterName', 'Percent')
        if vpin is not None:
            link(vpin, None, n, 'Value')
        else:
            setv(n, 'Value', lit)
        return n
    b0 = branch(gr, prev, pp, cmp_(gr, 'GreaterEqual(>=)', val, 500, 300, bval='0.0'), 700, 0)
    b1 = branch(gr, b0, 'then', cmp_(gr, 'GreaterEqual(>=)', val, 900, 300, bval='70.0'), 1000, -200)
    vg = setvec(1300, -400, COL['ring_green']); link(b1, 'then', vg, 'execute')
    vo = setvec(1300, -100, COL['ring_orange']); link(b1, 'else', vo, 'execute')
    s1 = setsc(1700, -250, vpin=op(gr, 'Divide', val, None, 1500, 0, '100.0'))
    link(vg, 'then', s1, 'execute'); link(vo, 'then', s1, 'execute')
    rn = node(gr, find_any(gr, [('Round', 'Math|Float|Round'), ('Round', '|Round')]), 1900, 50); link(val, None, rn, 'A')
    ft = fmt_text(gr, '{0}%', [opin(rn, 'ReturnValue')], 2100, 50)
    set_text(gr, s1, 'then', pct, ft, 2300, -250)
    vn = setvec(1000, 400, COL['ring_grey']); link(b0, 'else', vn, 'execute')
    s0 = setsc(1400, 400, lit='0.0'); link(vn, 'then', s0, 'execute')
    set_text_lit(gr, s0, 'then', pct, '—', 1800, 400)
    # ---- PickAdvice(): lowest value ring (ties: squat, oblique, jump) -> RecTitle / RecLine ----
    gp = fgraph(w, 'PickAdvice', True)
    e = entry(gp); e.set_node_pos(IP(0, 0))
    prev = SET(gp, e, 'then', 'AdvIdx', 250, 0, lit='-1')
    prev = SET(gp, prev, 'then', 'AdvVal', 500, 0, lit='1000.0')
    BR = find_tid(gp, 'Branch', 'Utilities|FlowControl|Branch')
    x = 800
    joins = []
    for k, var in enumerate(('FormSquat', 'FormCrunch', 'JumpPct')):
        c = bool_and(gp, cmp_(gp, 'GreaterEqual(>=)', G(gp, var, x - 300, 300), x - 100, 300, bval='0.0'),
                     cmp_(gp, 'Less(<)', G(gp, var, x - 300, 420), x - 100, 420, b=G(gp, 'AdvVal', x - 300, 520)), x + 60, 360)
        b = node(gp, BR, x, 0); link(c, None, b, 'Condition')
        si = SET(gp, b, 'then', 'AdvIdx', x + 260, -200, lit=str(k))
        sv = SET(gp, si, 'then', 'AdvVal', x + 520, -200, val=G(gp, var, x + 300, -60))
        joins.append((b, sv))
        x += 900
    link(prev, 'then', joins[0][0], 'execute')
    good = bool_or(gp, cmp_(gp, 'Less(<)', G(gp, 'AdvIdx', x - 300, 300), x - 100, 300, bval='0'),
                   cmp_(gp, 'GreaterEqual(>=)', G(gp, 'AdvVal', x - 300, 420), x - 100, 420, bval='70.0'), x + 60, 360)
    bd = node(gp, BR, x, 0); link(good, None, bd, 'Condition')
    for k, (b, sv) in enumerate(joins):
        target = joins[k + 1][0] if k + 1 < len(joins) else bd
        link(b, 'else', target, 'execute'); link(sv, 'then', target, 'execute')
    tw, lw = None, None
    def title_line(prev, prevpin, title, line_pin=None, line_lit=None, x=0, y=0):
        t = set_text_lit(gp, prev, prevpin, WV(gp, 'RecTitle', x - 160, y + 160), title, x, y)
        if line_pin is not None:
            return set_text(gp, t, 'then', WV(gp, 'RecLine', x + 140, y + 160), line_pin, x + 320, y)
        return set_text_lit(gp, t, 'then', WV(gp, 'RecLine', x + 140, y + 160), line_lit, x + 320, y)
    title_line(bd, 'then', GOOD[0], line_lit=GOOD[1], x=x + 300, y=-300)
    b_sq = branch(gp, bd, 'else', op(gp, 'Equal(==)', G(gp, 'AdvIdx', x + 100, 300), None, x + 260, 300, '0'), x + 300, 100)
    b_fail = branch(gp, b_sq, 'then', op(gp, 'GreaterEqual(>=)', G(gp, 'SquatFails', x + 400, 300), None, x + 560, 300, '1'), x + 600, 100)
    title_line(b_fail, 'then', '스쿼트 깊이 연습', line_pin=fmt_text(gp, '얕게 앉은 스쿼트가 {0}회 있었어요', [G(gp, 'SquatFails', x + 700, 420)], x + 900, 420), x=x + 1000, y=0)
    title_line(b_fail, 'else', '스쿼트 자세 연습', line_lit='자세 점수가 가장 낮았어요', x=x + 1000, y=250)
    b_ob = branch(gp, b_sq, 'else', op(gp, 'Equal(==)', G(gp, 'AdvIdx', x + 400, 700), None, x + 560, 700, '1'), x + 600, 600)
    title_line(b_ob, 'then', '오블리크 자세 연습', line_lit='자세 점수가 가장 낮았어요', x=x + 1000, y=550)
    miss = op(gp, 'Subtract', G(gp, 'JumpCards', x + 600, 1000), G(gp, 'JumpCardsOk', x + 600, 1100), x + 800, 1000)
    title_line(b_ob, 'else', '점프 스쿼트 연습', line_pin=fmt_text(gp, '놓친 점프 스쿼트가 {0}번 있었어요', [miss], x + 900, 1000), x=x + 1000, y=850)
    # ---- ApplyRecord ----
    ga = fgraph(w, 'ApplyRecord', True)
    e = entry(ga); e.set_node_pos(IP(0, 0))
    prev, pp, x = e, 'then', 300
    for v, tw_ in (('SquatReps', 'SquatText'), ('StretchReps', 'StretchText'), ('JumpReps', 'JumpText')):
        t = fmt_text(ga, '{0}회', [G(ga, v, x - 260, 300)], x - 60, 300)
        st = set_text(ga, prev, pp, WV(ga, tw_, x, 160), t, x + 120, 0)
        prev, pp, x = st, 'then', x + 520
    bj = branch(ga, prev, pp, op(ga, 'Greater(>)', G(ga, 'JumpCards', x - 200, 300), None, x - 40, 300, '0'), x, 0)
    num = op(ga, 'Multiply', to_float(ga, G(ga, 'JumpCardsOk', x + 100, 300), x + 260, 300), None, x + 420, 300, '100.0')
    jp = op(ga, 'Divide', num, to_float(ga, G(ga, 'JumpCards', x + 260, 420), x + 420, 420), x + 600, 360)
    s_ok = SET(ga, bj, 'then', 'JumpPct', x + 300, -150, val=jp)
    s_no = SET(ga, bj, 'else', 'JumpPct', x + 300, 150, lit='-1.0')
    x += 900
    r0 = CALL(ga, s_ok, 'then', 'SetRing', x, 0, Img=WV(ga, 'Ring0', x - 200, 200), Pct=WV(ga, 'Ring0Pct', x - 200, 300), Value=G(ga, 'FormSquat', x - 200, 400))
    link(s_no, 'then', r0, 'execute')
    r1 = CALL(ga, r0, 'then', 'SetRing', x + 400, 0, Img=WV(ga, 'Ring1', x + 200, 200), Pct=WV(ga, 'Ring1Pct', x + 200, 300), Value=G(ga, 'FormCrunch', x + 200, 400))
    r2 = CALL(ga, r1, 'then', 'SetRing', x + 800, 0, Img=WV(ga, 'Ring2', x + 600, 200), Pct=WV(ga, 'Ring2Pct', x + 600, 300), Value=G(ga, 'JumpPct', x + 600, 400))
    pa = CALL(ga, r2, 'then', 'PickAdvice', x + 1200, 0)
    x += 1500
    parts = []
    for k, (v, kc) in enumerate((('SquatReps', 0.6), ('StretchReps', 0.3), ('JumpReps', 1.0))):
        f = to_float(ga, G(ga, v, x - 300, 420 + k * 160), x - 120, 420 + k * 160)
        parts.append(op(ga, 'Multiply', f, None, x + 80, 420 + k * 160, str(kc)))
    sm = op(ga, 'Add', parts[0], parts[1], x + 300, 480)
    sm = op(ga, 'Add', sm, parts[2], x + 480, 560)
    fl = node(ga, find_any(ga, [('Floor', 'Math|Float|Floor'), ('Floor', '|Floor')]), x + 660, 560)
    link(sm, None, fl, 'A')
    kt = fmt_text(ga, '{0} kcal', [opin(fl, 'ReturnValue')], x + 840, 560)
    set_text(ga, pa, 'then', WV(ga, 'KcalText', x + 900, 160), kt, x + 1020, 0)
    # ---- event graph: GoTraining / GoHome / Retry + buttons ----
    g = BT.get_graph(w, 'EventGraph')
    def ev_name(n):
        try:
            return str(n.get_editor_property('custom_function_name'))
        except Exception:
            return str(n.get_node_title()).split('\n')[0].replace(' ', '')
    def custom_events():
        return {ev_name(n): n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent)}
    evs = custom_events()
    for n in list(BT.find_nodes(g, '')):
        if n not in evs.values():
            BT.delete_node(n)
    for nm in ('GoTraining', 'GoHome', 'Retry'):
        if nm not in evs:
            BT.add_event(w, nm, IP(0, 0))
    evs = custom_events()
    L('widget events', sorted(evs.keys()))
    OL = find_tid(g, 'OpenLevel(byName)', 'OpenLevel(byName)')
    for k, (nm, lvl, opt) in enumerate((('GoTraining', 'L_Home', 'Training'), ('GoHome', 'L_Home', ''), ('Retry', 'L_MainStage', ''))):
        ev = evs[nm]; ev.set_node_pos(IP(0, k * 400))
        ol = node(g, OL, 300, k * 400); link(ev, 'then', ol, 'execute'); setv(ol, 'LevelName', lvl)
        if opt:
            setv(ol, 'Options', opt)
    BT.compile_blueprint(w); _BlueprintCache.invalidate(w)
    for k, (btn, nm) in enumerate((('Btn_Train', 'GoTraining'), ('Btn_Home', 'GoHome'), ('Btn_Retry', 'Retry'))):
        ev = on_click(w, g, btn, 0, 1400 + k * 300)
        c = node(g, 'CallFunction|' + nm, 300, 1400 + k * 300); link(ev, 'then', c, 'execute')
    compile_save(w, SC2_PATH)
    L('widget status', w.get_editor_property('status'), 'nodes: setring', len(list(BT.find_nodes(gr, ''))), 'advice', len(list(BT.find_nodes(gp, ''))),
      'apply', len(list(BT.find_nodes(ga, ''))), 'event', len(list(BT.find_nodes(g, ''))), 'vars', var_names(w))

# ---------------- 'gm' / 'player' / 'arena' / 'sync': receive the model's scores + count the cards (Task 6) ----------------
GM_PATH = '/Game/_Jelly/Blueprints/BP_GameManager'
GM_CLS = GM_PATH + '.BP_GameManager_C'
PL_PATH = '/Game/_Jelly/Blueprints/BP_Player'
AR_PATH = '/Game/_Jelly/Blueprints/BP_BossArena'
YG = 160000      # BP_GameManager: ResetModel / SendModelReset live at y 160000 .. 163000 of the event graph
def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '')
def custom_ev(nodes, name):
    evs = [n for n in nodes if isinstance(n, unreal.K2Node_CustomEvent) and title(n) == name]
    if len(evs) != 1:
        raise RuntimeError('custom event %s: %d' % (name, len(evs)))
    return evs[0]
def nxt(n, pname='then'):
    ps = list(pin(n, pname, True).list_connected_pins())
    return ps[0].get_owning_node() if ps else None
def cond_src(br):
    ps = list(pin(br, 'Condition').list_connected_pins())
    return ps[0].get_owning_node() if ps else None
def vtitle(n):
    # a variable getter's title without a leading 'Get' ('Is Main Stage' / 'Get Is Main Stage' -> IsMainStage)
    t = title(n) if n is not None else ''
    return t[3:] if t.startswith('Get') and len(t) > 3 and t[3].isupper() else t
def pin_val(n, name):
    try:
        return str(pin(n, name).get_pin_value())
    except Exception:
        return ''
def chain_link(prev, prevpin, n):
    # n into an exec chain when it has exec pins (several OSC getters are callable, not pure) -> (node, out pin) to go on from
    if has_exec(n):
        link(prev, prevpin, n, 'execute')
        return n, 'then'
    return prev, prevpin
def status(bp):
    return str(bp.get_editor_property('status')).split('.')[-1].split(':')[0]
def step_gm():
    gm = unreal.load_asset(GM_PATH)
    ensure_var(gm, 'ModelClient', 'obj', unreal.load_class(None, '/Script/OSC.OSCClient'))
    for nm, kind in (('ModelAcked', 'bool'), ('ResetTries', 'int'), ('FormSquat', 'float'), ('FormCrunch', 'float'), ('RepSquatFail', 'int')):
        ensure_var(gm, nm, kind, editable=nm.startswith('Form'))
    if 'ResetTimer' not in var_names(gm):
        try:
            BT.add_struct_variable(gm, 'ResetTimer', unreal.TimerHandle.static_struct())
        except TypeError:
            L('add_struct_variable doc', (BT.add_struct_variable.__doc__ or '').replace('\n', ' / ')[:600])
            raise
    for nm in ('ResetModel', 'SendModelReset'):
        BT.add_event(gm, nm, IP(0, YG))
    BT.compile_blueprint(gm); _BlueprintCache.invalidate(gm)
    cdo = unreal.get_default_object(unreal.load_class(None, GM_CLS))
    cdo.set_editor_property('FormSquat', -1.0); cdo.set_editor_property('FormCrunch', -1.0)
    # ---- CountRep: + squatfail -> RepSquatFail (same BossActive / RunStarted gate) ----
    gc = fgraph(gm, 'CountRep', True)
    fparam(gc, 'Method', 'string')
    BT.compile_blueprint(gm); _BlueprintCache.invalidate(gm)
    en = entry(gc); en.set_node_pos(IP(0, 0))
    mth = pin(en, 'Method', True)
    b0 = branch(gc, en, 'then', bool_or(gc, G(gc, 'BossActive', 0, 300), G(gc, 'RunStarted', 0, 420), 200, 340), 400, 0)
    prev, pp, x = b0, 'then', 700
    for k, (m, var) in enumerate((('squatup', 'RepSquat'), ('stretch', 'RepStretch'), ('jumpsquat', 'RepJump'), ('squatfail', 'RepSquatFail'))):
        b = branch(gc, prev, pp, str_is(gc, mth, m, x - 200, 300 + k * 60), x, k * 500)
        INC(gc, b, 'then', var, x + 300, k * 500 - 200)
        prev, pp, x = b, 'else', x + 300
    g = BT.get_graph(gm, 'EventGraph')
    allg = list(BT.find_nodes(g, ''))
    BR = find_tid(g, 'Branch', 'Utilities|FlowControl|Branch')
    CLR = find_tid(g, 'ClearandInvalidateTimerbyHandle', 'Utilities|Time|ClearandInvalidateTimerbyHandle')
    # ---- ResetModel: scores -1, not answered, tries 0, send now + every second ----
    rm, sm = custom_ev(allg, 'ResetModel'), custom_ev(allg, 'SendModelReset')
    band = [n for n in allg if YG - 1000 <= node_xy(n)[1] < YG + 4000 and not isinstance(n, (unreal.K2Node_Event, unreal.K2Node_CustomEvent))]
    for ev in (rm, sm):
        band += [n for n in owned_nodes(ev) if n not in band]
    for n in band:
        BT.delete_node(n)
    L('ResetModel / SendModelReset: old nodes deleted', len(band))
    rm.set_node_pos(IP(0, YG)); sm.set_node_pos(IP(0, YG + 1500))
    y = YG
    prev = SET(g, rm, 'then', 'FormSquat', 300, y, lit='-1.0')
    prev = SET(g, prev, 'then', 'FormCrunch', 600, y, lit='-1.0')
    prev = SET(g, prev, 'then', 'ModelAcked', 900, y, lit='false')
    prev = SET(g, prev, 'then', 'ResetTries', 1200, y, lit='0')
    c0 = node(g, CLR, 1500, y); link(prev, 'then', c0, 'execute'); link(G(g, 'ResetTimer', 1300, y + 250), None, c0, 'Handle')
    cs = node(g, 'CallFunction|SendModelReset', 1850, y); link(c0, 'then', cs, 'execute')
    tm = node(g, find_tid(g, 'SetTimerbyEvent', 'Utilities|Time|SetTimerbyEvent'), 2150, y); link(cs, 'then', tm, 'execute')
    link(pin(sm, 'OutputDelegate', True), None, tm, 'Delegate'); setv(tm, 'Time', '1.0'); setv(tm, 'bLooping', 'true')
    SET(g, tm, 'then', 'ResetTimer', 2550, y, val=opin(tm, 'ReturnValue'))
    # ---- SendModelReset: answered or 30 tries -> stop the timer; else (client once) send /jelly/model/reset, tries + 1 ----
    y = YG + 1500
    done = bool_or(g, G(g, 'ModelAcked', 100, y + 250), op(g, 'GreaterEqual(>=)', G(g, 'ResetTries', 100, y + 370), None, 260, y + 370, '30'), 420, y + 300)
    bs = branch(g, sm, 'then', done, 600, y)
    c1 = node(g, CLR, 900, y - 250); link(bs, 'then', c1, 'execute'); link(G(g, 'ResetTimer', 700, y - 60), None, c1, 'Handle')
    iv, okp, nop = valid_branch(g, bs, 'else', G(g, 'ModelClient', 700, y + 250), 900, y + 100)
    cc = node(g, find_tid(g, 'CreateOSCClient', 'Audio|OSC|CreateOSCClient'), 1300, y + 300); link(iv, nop, cc, 'execute')
    L('CreateOSCClient pins', [str(q.get_pin_name()) for q in cc.list_all_pins()])
    setv(cc, 'SendIPAddress', '127.0.0.1'); setv(cc, 'Port', '7001'); setv(cc, 'ClientName', 'FittoryModelReset')
    scl = SET(g, cc, 'then', 'ModelClient', 1700, y + 300, val=opin(cc, 'ReturnValue'))
    mk = node(g, find_tid(g, 'MakeOSCMessage', 'Utilities|Struct|MakeOSCMessage'), 1800, y + 700)
    ca = node(g, find_tid(g, 'ConvertStringtoOSCAddress', 'Audio|OSC|ConvertStringtoOSCAddress'), 1800, y + 850)
    if not first_in(ca).set_pin_value('/jelly/model/reset'):
        raise RuntimeError('ConvertStringtoOSCAddress: address not set')
    sa = node(g, find_tid(g, 'SetOSCMessageAddress', 'Audio|OSC|SetOSCMessageAddress'), 2100, y + 100)
    L('SetOSCMessageAddress pins', [str(q.get_pin_name()) for q in sa.list_all_pins()], 'exec', has_exec(sa))
    link(opin(mk, 'OSCMessage') if any(str(q.get_pin_name()).startswith('OSCMessage') for q in pins(mk, OUT)) else pins(mk, OUT)[0], None, sa, 'Message')
    link(opin(ca, 'ReturnValue'), None, sa, 'Address')
    snd = node(g, find_tid(g, 'SendOSCMessage', 'Audio|OSC|SendOSCMessage'), 2500, y + 100)
    L('SendOSCMessage pins', [str(q.get_pin_name()) for q in snd.list_all_pins()])
    msg_out = [q for q in pins(sa, OUT) if not is_exec(q)][0]
    link(msg_out, None, snd, 'Message'); link(G(g, 'ModelClient', 2300, y + 400), None, snd, 'self')
    # Convert String to OSC Address and Set OSC Message Address are callable (an unrun callable node is pruned at compile)
    heads = [n for n in (ca, sa) if has_exec(n)] + [snd]
    link(iv, okp, heads[0], 'execute'); link(scl, 'then', heads[0], 'execute')
    for a_, b_ in zip(heads, heads[1:]):
        link(a_, 'then', b_, 'execute')
    L('send chain', [title(n) for n in heads])
    INC(g, snd, 'then', 'ResetTries', 2900, y + 100)
    # ---- StartRun: Branch (IsMainStage) then ▷ ResetModel ▷ what was there ----
    sr = custom_ev(allg, 'StartRun'); n = sr; br = None
    for _ in range(40):
        if isinstance(n, unreal.K2Node_IfThenElse):
            L('StartRun branch condition', title(cond_src(n)) if cond_src(n) is not None else None)
        if isinstance(n, unreal.K2Node_IfThenElse) and vtitle(cond_src(n)) == 'IsMainStage':
            br = n; break
        n = nxt(n) if 'then' in [str(q.get_pin_name()) for q in pins(n, OUT)] else None
        if n is None:
            break
    if br is None:
        raise RuntimeError('StartRun: no Branch (IsMainStage) on its chain')
    bthen = pin(br, 'then', True); tg = list(bthen.list_connected_pins())
    if tg and title(tg[0].get_owning_node()) == 'ResetModel':
        L('StartRun already calls ResetModel - skipped')
    else:
        x0, y0 = node_xy(br)
        rmc = node(g, 'CallFunction|ResetModel', x0 + 120, y0 - 260)
        if tg:
            bthen.break_single_pin_link(tg[0])
        link(bthen, None, rmc, 'execute')
        if tg:
            link(rmc, 'then', tg[0], None)
        L('StartRun: ResetModel inserted after Branch (IsMainStage), before', tg[0].get_owning_node().get_node_title() if tg else None)
    # ---- OSC: Get OSC Address Method ▷ resetok / report (model) ▷ else the old way (CountRep ...) ----
    gm_n = [n for n in allg if title(n).lower().startswith('getoscaddressmethod')]
    if len(gm_n) != 1:
        raise RuntimeError('Get OSC Address Method nodes: %d' % len(gm_n))
    gmn = gm_n[0]
    then = pin(gmn, 'then', True); first = list(then.list_connected_pins())
    fo = first[0].get_owning_node() if first else None
    if fo is not None and isinstance(fo, unreal.K2Node_IfThenElse) and cond_src(fo) is not None and pin_val(cond_src(fo), 'B') == 'resetok':
        L('OSC already takes the model messages - skipped')
    else:
        if len(first) != 1:
            raise RuntimeError('Get OSC Address Method then has %d links' % len(first))
        osc_ev = custom_ev(allg, 'OnOscMessageReceived_Event')
        msg = pin(osc_ev, 'Message', True); meth = opin(gmn, 'ReturnValue')
        x0, y0 = node_xy(gmn); X, Y = x0 + 250, y0 - 2200
        then.break_single_pin_link(first[0])
        b_ok = node(g, BR, X, Y); link(then, None, b_ok, 'execute'); link(str_is(g, meth, 'resetok', X - 250, Y + 220), None, b_ok, 'Condition')
        s_ack = SET(g, b_ok, 'then', 'ModelAcked', X + 300, Y - 300, lit='true')
        c2 = node(g, CLR, X + 650, Y - 300); link(s_ack, 'then', c2, 'execute'); link(G(g, 'ResetTimer', X + 450, Y - 100), None, c2, 'Handle')
        b_rep = branch(g, b_ok, 'else', str_is(g, meth, 'report', X + 50, Y + 450), X + 300, Y + 200)
        link(b_rep, 'else', first[0], None)
        b_ack = branch(g, b_rep, 'then', G(g, 'ModelAcked', X + 400, Y + 100), X + 650, Y)
        s0 = node(g, find_tid(g, 'GetOSCMessageStringatIndex', 'Audio|OSC|GetOSCMessageStringatIndex'), X + 950, Y + 300)
        link(msg, None, s0, 'Message'); setv(s0, 'Index', '0')
        f4 = node(g, find_tid(g, 'GetOSCMessageFloatAtIndex', 'Audio|OSC|GetOSCMessageFloatAtIndex'), X + 950, Y + 550)
        link(msg, None, f4, 'Message'); setv(f4, 'Index', '4')
        prev, pp = chain_link(b_ack, 'then', s0)
        prev, pp = chain_link(prev, pp, f4)
        act = opin(s0, 'Value'); val = opin(f4, 'Value')
        b_sq = branch(g, prev, pp, str_is(g, act, 'squat', X + 1250, Y + 300), X + 1400, Y)
        SET(g, b_sq, 'then', 'FormSquat', X + 1750, Y - 150, val=val)
        b_cr = branch(g, b_sq, 'else', str_is(g, act, 'crunch', X + 1550, Y + 450), X + 1750, Y + 200)
        SET(g, b_cr, 'then', 'FormCrunch', X + 2100, Y + 150, val=val)
        L('OSC: resetok / report branches inserted before', fo.get_node_title() if fo else None)
    # ---- Enter on the clear screen: ClearWidget.GoHome -> ClearWidget.GoTraining ----
    ik = []
    for n in allg:
        if isinstance(n, unreal.K2Node_InputKey):
            try:
                if str(n.get_editor_property('input_key').get_editor_property('key_name')) == 'Enter':
                    ik.append(n)
            except Exception:
                pass
    if len(ik) != 1:
        raise RuntimeError('Enter key nodes: %d' % len(ik))
    reach, todo, seen = [], [ik[0]], set()
    for _ in range(12):
        nxt_todo = []
        for n in todo:
            for q in pins(n, OUT):
                if is_exec(q):
                    for c in q.list_connected_pins():
                        m = c.get_owning_node()
                        if m.get_path_name() not in seen:
                            seen.add(m.get_path_name()); reach.append(m); nxt_todo.append(m)
        todo = nxt_todo
    allgh = [n for n in allg if title(n) == 'GoHome' and isinstance(n, unreal.K2Node_CallFunction)]
    L('GoHome calls', [(n.get_name(), [c.get_owning_node().get_node_title().split(chr(10))[0] for c in pin(n, 'execute').list_connected_pins()]) for n in allgh])
    def on_clear(n):
        # the call's target is the ClearWidget variable (the other GoHome after Enter is the game over screen's)
        return any(vtitle(c.get_owning_node()) == 'ClearWidget' for c in pin(n, 'self').list_connected_pins())
    gh = [n for n in reach if title(n) == 'GoHome' and isinstance(n, unreal.K2Node_CallFunction) and on_clear(n)]
    gt = [n for n in reach if title(n) == 'GoTraining' and isinstance(n, unreal.K2Node_CallFunction) and on_clear(n)]
    if gt and not gh:
        L('Enter already calls GoTraining - skipped')
    else:
        if len(gh) != 1:
            raise RuntimeError('ClearWidget.GoHome calls after Enter: %d' % len(gh))
        gh = gh[0]; x0, y0 = node_xy(gh)
        nt = node(g, 'Class|WBPStageClear2|GoTraining', x0, y0 + 160)
        for q in pin(gh, 'self').list_connected_pins():
            link(q, None, nt, 'self')
        for q in pin(gh, 'execute').list_connected_pins():
            link(q, None, nt, 'execute')
        for q in pin(gh, 'then', True).list_connected_pins():
            link(nt, 'then', q, None)
        BT.delete_node(gh)
        L('Enter: GoHome -> GoTraining')
    compile_save(gm, GM_PATH)
    L('BP_GameManager', status(gm), 'vars', [v for v in var_names(gm) if v in ('ModelClient', 'ModelAcked', 'ResetTries', 'ResetTimer', 'FormSquat', 'FormCrunch', 'RepSquatFail')])

def step_player():
    pl = unreal.load_asset(PL_PATH)
    for nm in ('JumpCards', 'JumpCardsOk'):
        ensure_var(pl, nm, 'int')
    BT.compile_blueprint(pl); _BlueprintCache.invalidate(pl)
    g = BT.get_graph(pl, 'EventGraph')
    allg = list(BT.find_nodes(g, ''))
    SW = find_tid(g, 'StartsWith', 'Utilities|String|StartsWith')
    def js(x, y):
        n = node(g, SW, x, y); link(G(g, 'ChallengeAction', x - 260, y), None, n, 'SourceString'); setv(n, 'InPrefix', 'jumpsquat')
        return opin(n, 'ReturnValue')
    # StartChallenge: ... Set ChallengeSuccess ▷ Branch (jumpsquat*) then ▷ JumpCards + 1 ▷ Set Timer by Event
    cur = custom_ev(allg, 'StartChallenge'); done = False
    for _ in range(20):
        nx = nxt(cur)
        if nx is None:
            raise RuntimeError('StartChallenge: Set Timer by Event not found')
        if title(cur) == 'SetJumpCards' or isinstance(cur, unreal.K2Node_IfThenElse):
            done = True; break
        if title(nx).startswith('SetTimerbyEvent'):
            break
        cur = nx
    if done:
        L('StartChallenge already counts JumpCards - skipped')
    else:
        x0, y0 = node_xy(nx)
        pin(cur, 'then', True).break_single_pin_link(pin(nx, 'execute'))
        br = branch(g, cur, 'then', js(x0 - 200, y0 + 600), x0, y0 + 420)
        inc = INC(g, br, 'then', 'JumpCards', x0 + 300, y0 + 420)
        link(inc, 'then', nx, 'execute'); link(br, 'else', nx, 'execute')
        L('StartChallenge: JumpCards + 1 before', nx.get_node_title())
    # ChallengeTimeout success: Branch (jumpsquat*) then ▷ JumpCardsOk + 1 ▷ GapLeap
    ct = custom_ev(allg, 'ChallengeTimeout')
    b20 = nxt(ct)
    if not isinstance(b20, unreal.K2Node_IfThenElse) or vtitle(cond_src(b20)) != 'ChallengeSuccess':
        raise RuntimeError('ChallengeTimeout does not start with Branch (ChallengeSuccess): %s' % (b20.get_node_title() if b20 else None))
    seen, todo, hit = set(), [nxt(b20, 'then')], None
    while todo and hit is None:
        n = todo.pop(0)
        if n is None or n.get_path_name() in seen:
            continue
        seen.add(n.get_path_name())
        cs = cond_src(n) if isinstance(n, unreal.K2Node_IfThenElse) else None
        if cs is not None and title(cs) == 'StartsWith' and pin_val(cs, 'InPrefix') == 'jumpsquat':
            hit = n; break
        for q in pins(n, OUT):
            if is_exec(q):
                todo += [c.get_owning_node() for c in q.list_connected_pins()]
    if hit is None:
        raise RuntimeError('ChallengeTimeout success: no Branch (jumpsquat*)')
    tg = nxt(hit, 'then')
    if tg is not None and title(tg) == 'SetJumpCardsOk':
        L('ChallengeTimeout already counts JumpCardsOk - skipped')
    else:
        x0, y0 = node_xy(hit)
        pin(hit, 'then', True).break_single_pin_link(pin(tg, 'execute'))
        inc = INC(g, hit, 'then', 'JumpCardsOk', x0 + 150, y0 - 420)
        link(inc, 'then', tg, 'execute')
        L('ChallengeTimeout: JumpCardsOk + 1 before', tg.get_node_title())
    compile_save(pl, PL_PATH)
    L('BP_Player', status(pl), 'vars', [v for v in var_names(pl) if v.startswith('JumpCards')])

def step_arena():
    bp = unreal.load_asset(AR_PATH)
    g = BT.get_graph(bp, 'EventGraph')
    allg = list(BT.find_nodes(g, ''))
    sj = [n for n in allg if title(n) == 'SetJumpReps']
    if len(sj) != 1:
        raise RuntimeError('Set Jump Reps nodes: %d' % len(sj))
    sj = sj[0]; ap = nxt(sj)
    wref = list(pin(sj, 'self').list_connected_pins())[0]
    grj = list(pin(sj, 'JumpReps').list_connected_pins())[0].get_owning_node()
    mgr = list(pin(grj, 'self').list_connected_pins())[0]
    plr = list(pin(mgr.get_owning_node(), 'self').list_connected_pins())[0]
    if title(ap) == 'SetFormSquat':
        L('ShowStageClear already passes the report values - skipped')
    else:
        pin(sj, 'then', True).break_single_pin_link(pin(ap, 'execute'))
        x0, y0 = node_xy(sj); x, prev = x0 + 60, sj
        for wv, tag, var, src in (('FormSquat', 'BPGameManager', 'FormSquat', mgr), ('FormCrunch', 'BPGameManager', 'FormCrunch', mgr),
                                  ('SquatFails', 'BPGameManager', 'RepSquatFail', mgr), ('JumpCards', 'BPPlayer', 'JumpCards', plr),
                                  ('JumpCardsOk', 'BPPlayer', 'JumpCardsOk', plr)):
            sn = node(g, 'Class|WBPStageClear2|Set' + wv, x, y0 + 700); link(wref, None, sn, 'self'); link(prev, 'then', sn, 'execute')
            gn = node(g, 'Class|%s|Get%s' % (tag, var), x - 60, y0 + 1100); link(src, None, gn, 'self')
            link(pin(gn, var, True), None, sn, wv)
            prev, x = sn, x + 420
        link(prev, 'then', ap, 'execute')
        L('ShowStageClear: 5 report values before', ap.get_node_title())
    ims = [n for n in allg if title(n).startswith('SetInputModeGameAndUI')]
    ims = [n for n in ims if list(pin(n, 'InWidgetToFocus').list_connected_pins())
           and ('btn' in title(list(pin(n, 'InWidgetToFocus').list_connected_pins())[0].get_owning_node()).lower()
                or title(list(pin(n, 'InWidgetToFocus').list_connected_pins())[0].get_owning_node()) == 'GetWidgetFromName')]
    if len(ims) != 1:
        raise RuntimeError('Set Input Mode (clear screen focus) nodes: %d' % len(ims))
    iw = pin(ims[0], 'InWidgetToFocus'); src = list(iw.list_connected_pins())[0]; so = src.get_owning_node()
    if 'Train' in title(so) or pin_val(so, 'Name') == 'Btn_Train':
        L('focus already Btn_Train - skipped')
    else:
        x0, y0 = node_xy(so)
        # Btn_Train getter: the rebuilt tree's widget variables are not in other blueprints' type list (and the context-only
        # 'Variables|WBP_StageClear2|GetBtn_Train' cannot be made) -> try the class id, else Get Widget From Name ("Btn_Train")
        bt, out = None, None
        try:
            bt = BT.create_node(g, 'Class|WBPStageClear2|GetBtn_Train', IP(x0, y0 + 140))
        except Exception as ex:
            L('Class getter failed', str(ex)[:120])
        if bt is not None:
            link(wref, None, bt, 'self'); out = [q for q in pins(bt, OUT) if not is_exec(q)][0]
            L('focus getter: Class|WBPStageClear2|GetBtn_Train')
        else:
            bt = node(g, find_any(g, [('GetWidgetFromName', 'Widget|GetWidgetFromName'), ('GetWidgetFromName', 'GetWidgetFromName')]), x0, y0 + 140)
            link(wref, None, bt, 'self'); setv(bt, 'Name', 'Btn_Train'); out = opin(bt, 'ReturnValue')
            L('focus getter: Get Widget From Name (Btn_Train)')
        iw.break_single_pin_link(src)
        link(out, None, iw, None)
        if sum(len(q.list_connected_pins()) for q in pins(so, OUT)) == 0:
            BT.delete_node(so)
        L('focus: Btn_Home -> Btn_Train')
    compile_save(bp, AR_PATH)
    L('BP_BossArena', status(bp))

def step_sync():
    # the open level's manager: FormSquat / FormCrunch are new (0 there until the level is reloaded) -> the class default -1
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    cdo = unreal.get_default_object(unreal.load_class(None, GM_CLS))
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.load_class(None, GM_CLS)):
        for nm in ('FormSquat', 'FormCrunch'):
            old = a.get_editor_property(nm); a.set_editor_property(nm, cdo.get_editor_property(nm))
            L('sync', a.get_actor_label(), nm, old, '->', a.get_editor_property(nm))
    L('sync world', world.get_name())

# ---------------- 'home': L_Home?Training opens on the 훈련소 tab (Task 7) ----------------
HM_PATH = '/Game/_Jelly/Home/Blueprints/BP_HomeManager'
def step_home():
    bp = unreal.load_asset(HM_PATH)
    g = BT.get_graph(bp, 'EventGraph')
    allg = list(BT.find_nodes(g, ''))
    bps = [n for n in allg if isinstance(n, unreal.K2Node_Event) and title(n) == 'EventBeginPlay']
    if len(bps) != 1:
        raise RuntimeError('BeginPlay events: %d' % len(bps))
    sh = bps[0]
    for _ in range(20):
        if title(sh) == 'SetHomeWidget':
            break
        sh = nxt(sh)
        if sh is None:
            raise RuntimeError('BeginPlay: Set HomeWidget not found')
    # a stopped earlier run can leave HasOption <- Options String <- Get Game Mode unconnected: take them out
    for n in allg:
        if title(n) == 'HasOption' and not opin(n, 'ReturnValue').list_connected_pins():
            ups = [c.get_owning_node() for c in pin(n, 'Options').list_connected_pins()]
            ups += [c.get_owning_node() for u in ups for c in pin(u, 'self').list_connected_pins()]
            for m in [n] + ups:
                BT.delete_node(m)
            L('left-over HasOption chain deleted', len(ups) + 1)
    av = nxt(sh)
    if isinstance(av, unreal.K2Node_IfThenElse):
        L('BeginPlay already checks the Training option - skipped')
    else:
        if av is None or not title(av).lower().startswith('addtoviewport'):
            raise RuntimeError('after Set HomeWidget: %s' % (av.get_node_title() if av else None))
        wpin = list(pin(av, 'self').list_connected_pins())[0]          # Create Widget (WBP_Home) Return Value
        x0, y0 = node_xy(av)
        gmn = node(g, find_tid(g, 'GetGameMode', 'Game|GetGameMode'), x0 - 300, y0 + 500)
        try:
            ot = find_tid(g, 'GetOptionsString', 'GameModeBase|GetOptionsString')
        except RuntimeError:
            ot = find_tid(g, 'GetOptionsString', None, ctx=opin(gmn, 'ReturnValue'))
        opt = node(g, ot, x0 - 60, y0 + 500); link(gmn, 'ReturnValue', opt, 'self')
        ho = node(g, find_any(g, [('HasOption', 'Game|Options|HasOption'), ('HasOption', 'HasOption')]), x0 + 200, y0 + 450)
        link([q for q in pins(opt, OUT) if not is_exec(q)][0], None, ho, 'Options'); setv(ho, 'InKey', 'Training')
        pin(sh, 'then', True).break_single_pin_link(pin(av, 'execute'))
        br = branch(g, sh, 'then', opin(ho, 'ReturnValue'), x0, y0 + 300)
        stt = node(g, 'Class|WBPHome|SetStartTab', x0 + 300, y0 + 150)
        link(wpin, None, stt, 'self'); link(br, 'then', stt, 'execute'); setv(stt, 'StartTab', '1')
        link(stt, 'then', av, 'execute'); link(br, 'else', av, 'execute')
        L('BeginPlay: Training option -> StartTab 1 before Add to Viewport')
    compile_save(bp, HM_PATH)
    L('BP_HomeManager', status(bp))

def step_check():
    w = unreal.load_asset(SC2_PATH)
    L('check widgets', [x.get_name() for x in widget_list(w)])
    L('check vars', var_names(w))
    if EAL.does_asset_exist(RING_PATH):
        m = unreal.load_asset(RING_PATH); MEL = unreal.MaterialEditingLibrary
        L('check ring', [str(x) for x in MEL.get_scalar_parameter_names(m)], [str(x) for x in MEL.get_vector_parameter_names(m)])
    L('check status', w.get_editor_property('status'))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    L('steps', _steps)
    for s in _steps:
        globals()['step_' + s]()
    L('DONE')
except Exception:
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
