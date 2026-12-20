# build_success_fx.py - success effects + speed lines (12/06, HANDOFF.md 37, plan Docs/AI_Handoff/plans/2026-12-06-success-fx-plan.md).
# Editor Python, not during Play. BP steps with L_Home open (L_MainStage / L_JellyRoom are never saved).
# Steps (P['steps'], each re-runnable):
#   'check'  read only: assets (textures, materials, shake, Niagara), material parameters, BP parts -> json + log
#   'tex'    Docs/UI_Source/SuccessFX/textures/T_FX_AirRing.png, T_FX_SpeedLines.png (tools/make_success_tex.py) -> /Game/_Jelly/FX
#   'mats'   M_FX_Ghost (Unlit, Translucent, skeletal mesh: emissive = GhostColor x (0.35 + Fresnel), opacity = Opacity x (0.25 + 0.75 Fresnel))
#            M_UI_SpeedLines (User Interface: screen UV -> angle / distance from the centre, T_FX_SpeedLines scrolled outward by
#            Time x Speed, opacity = tex x Strength x edge mask (distance 0.55 -> 0.95))
#            M_FX_AirRing (Niagara sprite: T_FX_AirRing x Particle Color x Glow 1.2, opacity = tex.a x particle alpha)
#   'bunny'  BP_Bunny: FX_JumpBurst / FX_AirTrail / FX_LandDust / FX_SlideDust (Niagara on the root, Auto Activate off), BigLeap,
#            jump start (after Snd_Jump): Branch(BigLeap) -> JumpBurst, AirTrail on / landing (after Snd_Land): AirTrail off,
#            LandDust on, BigLeap false / DoDuck: SlideDust on after Snd_Slide, off after the Delay 0.8 / event StopFx
#   'player' BP_Player: GapLeap sets BunnyRef.BigLeap = ChallengeSuccess before the bunny's LeapTo, StartLeap sets it true,
#            own JumpTimeline Finished -> (main stage) Start Camera Shake CS_Land x LandShakeScale 0.6, MainStageEnd -> BunnyRef.StopFx
#   'ghost'  new BP_BunnyGhost (PoseableMesh 'Ghost', InitGhost(Source) = mesh + pose + M_FX_Ghost MID, Tick fades Opacity over Life 0.3)
#   'hooks'  BP_Bunny SpawnGhosts (GhostCount 3, GhostInterval 0.07) <- BP_Player ChallengeTimeout success StepLane, BP_BossArena StartDodge
#   'shake'  CS_Land (LegacyCameraShake: 0.25 s, Z 1.5 cm / 18, pitch 0.5 deg / 18), made as a copy of CS_ChallengeFail
#   'unhooks' (12/07, HANDOFF.md 39: the planning team dropped the afterimages) take the two Bunny.SpawnGhosts calls out again
#            (BP_Player ChallengeTimeout success lane move, BP_BossArena StartDodge): the node before is linked straight to the node
#            after, the call and its now unused BunnyRef / Bunny getter are deleted. SpawnGhosts / BP_BunnyGhost / M_FX_Ghost stay
#            unused (to bring the afterimages back run 'hooks' again)
#   'speedwbp' new /Game/_Jelly/UI/WBP_SpeedLines: Root canvas > Image 'Lines' (whole screen, M_UI_SpeedLines, not hit-testable),
#            function SetStrength(Value) = Lines.GetDynamicMaterial -> Set Scalar Parameter 'Strength'
#   'speedgm'  BP_GameManager: SpeedAlpha (UpdateStageSpeed keeps its 0..1 speed alpha), SpeedLinesWidget, SpeedLinesNow,
#            SpeedLineStartAlpha 0.1, SpeedLineMax 1.0, SpeedLineFadeTime 0.5, SpeedLinesZ -2 (HUD WBP_Subtitle is 0, red fail flash -1),
#            function UpdateSpeedLines(Dt) on Event Tick's Sequence (new last output): target = RunStarted AND IsMainStage AND NOT
#            GameOverShown ? MapRangeClamped(SpeedAlpha, StartAlpha, 1, 0, Max) : 0, SpeedLinesNow = FInterpToConstant(now, target,
#            Dt, 1 / FadeTime), IsValid(widget) -> SetStrength; StartRun end: Branch(IsMainStage) -> (no widget yet) Create Widget +
#            Add to Viewport (ZOrder SpeedLinesZ)
# Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_success_fx.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| SFX', Saved/ClaudeSurvey/successfx/build_success_fx.json
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| SFX ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['check'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
FX = '/Game/_Jelly/FX'
SRC_TEX = ROOT + 'Docs/UI_Source/SuccessFX/textures/'
OUTJ = ROOT + 'Saved/ClaudeSurvey/successfx/build_success_fx.json'
TEXES = ['T_FX_AirRing', 'T_FX_SpeedLines']
MAT_PARAMS = {'M_FX_Ghost': ['Opacity', 'GhostColor', 'FresnelPower'], 'M_UI_SpeedLines': ['Strength', 'Speed', 'Tint', 'Repeat'],
              'M_FX_AirRing': ['Glow']}
SYSTEMS = ['NS_Bunny_JumpBurst', 'NS_Bunny_AirTrail', 'NS_Bunny_LandDust', 'NS_Bunny_SlideDust']     # claude_tools/build_success_ns.py
SHAKE = FX + '/CS_Land'

# ---------------- materials ----------------
def material(path, blend, two_sided):
    pkg, name = path.rsplit('/', 1)
    mat = unreal.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(name, pkg, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('material not made ' + path)
    MEL.delete_all_material_expressions(mat)
    for e in list(MEL.get_material_expressions(mat)):      # parameter nodes can survive delete_all (34-7)
        MEL.delete_material_expression(mat, e)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('blend_mode', blend)
    mat.set_editor_property('two_sided', two_sided)
    return mat
def mexp(mat, cls, x, y, **props):
    e = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e
def mlink(a, apin, b, bpin):
    if not MEL.connect_material_expressions(a, apin, b, bpin):
        raise RuntimeError('material link failed %s.%s -> %s.%s' % (a.get_name(), apin, b.get_name(), bpin))
def mop(mat, cls, a, apin, b, bpin, x, y, **props):
    m = mexp(mat, cls, x, y, **props)
    mlink(a, apin, m, 'A')
    if b is not None:
        mlink(b, bpin, m, 'B')
    return m
def scal(mat, name, val, x, y):
    return mexp(mat, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=val)
def compile_errors(mat):
    try:
        return [str(x) for x in MEL.get_material_compile_errors(mat)] if hasattr(MEL, 'get_material_compile_errors') else 'n/a'
    except Exception as ex:
        return 'err ' + str(ex)[:80]
def finish_mat(mat, path):
    MEL.recompile_material(mat)
    L('material', path, 'saved', EAL.save_asset(path, only_if_is_dirty=False), 'errors', compile_errors(mat),
      'nodes', MEL.get_num_material_expressions(mat))
def cinputs(names):
    out = []
    for n in names:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); out.append(ci)
    return out
def mat_params(mat):
    names = []
    for e in MEL.get_material_expressions(mat) if hasattr(MEL, 'get_material_expressions') else []:
        try:
            names.append(str(e.get_editor_property('parameter_name')))
        except Exception:
            pass
    return sorted(set(names))

def step_tex():
    for name in TEXES:
        if not os.path.exists(SRC_TEX + name + '.png'):
            raise RuntimeError('missing ' + SRC_TEX + name + '.png (run Docs/UI_Source/SuccessFX/tools/make_success_tex.py)')
        t = unreal.AssetImportTask()
        t.filename = SRC_TEX + name + '.png'; t.destination_path = FX; t.destination_name = name
        t.automated = True; t.save = False; t.replace_existing = True
        AT.import_asset_tasks([t])
        tex = unreal.load_asset(FX + '/' + name)
        if tex is None:
            raise RuntimeError('import failed ' + name)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)   # keep the alpha
        tex.set_editor_property('srgb', True)
        tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI if name == 'T_FX_SpeedLines' else unreal.TextureGroup.TEXTUREGROUP_EFFECTS)
        wrap = unreal.TextureAddress.TA_WRAP if name == 'T_FX_SpeedLines' else unreal.TextureAddress.TA_CLAMP
        tex.set_editor_property('address_x', wrap); tex.set_editor_property('address_y', wrap)
        L('tex', name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), EAL.save_asset(FX + '/' + name, only_if_is_dirty=False))

def step_mats():
    # ---- ghost (poseable mesh copy of the bunny): rim light, see-through middle
    p = FX + '/M_FX_Ghost'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT, False)
    mat.set_editor_property('used_with_skeletal_mesh', True)
    col = mexp(mat, unreal.MaterialExpressionVectorParameter, -1300, 0, parameter_name='GhostColor', default_value=unreal.LinearColor(0.55, 0.85, 1.0, 1.0))
    powp = scal(mat, 'FresnelPower', 2.5, -1500, 300)
    fres = mexp(mat, unreal.MaterialExpressionFresnel, -1250, 300)
    mlink(powp, '', fres, 'ExponentIn')
    add1 = mop(mat, unreal.MaterialExpressionAdd, fres, '', None, None, -1000, 200, const_b=0.35)
    MEL.connect_material_property(mop(mat, unreal.MaterialExpressionMultiply, col, 'RGB', add1, '', -750, 100), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    m75 = mop(mat, unreal.MaterialExpressionMultiply, fres, '', None, None, -1000, 420, const_b=0.75)
    add2 = mop(mat, unreal.MaterialExpressionAdd, m75, '', None, None, -850, 420, const_b=0.25)
    op = scal(mat, 'Opacity', 0.45, -850, 560)
    MEL.connect_material_property(mop(mat, unreal.MaterialExpressionMultiply, add2, '', op, '', -600, 480), '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)
    # ---- air ring (Niagara sprite of the leap "whoosh"): T_FX_AirRing x Particle Color x Glow
    p = FX + '/M_FX_AirRing'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT, True)
    mat.set_editor_property('used_with_niagara_sprites', True)
    pc = mexp(mat, unreal.MaterialExpressionParticleColor, -1400, 0)
    rgb = mexp(mat, unreal.MaterialExpressionComponentMask, -1180, 0, r=True, g=True, b=True, a=False)
    mlink(pc, '', rgb, '')
    ts = mexp(mat, unreal.MaterialExpressionTextureSample, -1400, 300, texture=unreal.load_asset(FX + '/T_FX_AirRing'))
    ts.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    glow = scal(mat, 'Glow', 1.2, -1000, 160)
    e1 = mop(mat, unreal.MaterialExpressionMultiply, ts, 'RGB', rgb, '', -900, 0)
    MEL.connect_material_property(mop(mat, unreal.MaterialExpressionMultiply, e1, '', glow, '', -600, 60), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(mop(mat, unreal.MaterialExpressionMultiply, ts, 'A', pc, 'A', -700, 300), '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)
    # ---- speed lines (UMG Image over the whole screen)
    p = FX + '/M_UI_SpeedLines'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT, False)
    mat.set_editor_property('material_domain', unreal.MaterialDomain.MD_UI)
    uv = mexp(mat, unreal.MaterialExpressionTextureCoordinate, -2200, 0)
    tm = mexp(mat, unreal.MaterialExpressionTime, -2200, 200)
    spd = scal(mat, 'Speed', 1.2, -2200, 300)
    rep = scal(mat, 'Repeat', 2.0, -2200, 400)
    # polar UV: x = angle 0..1 (x Repeat), y = distance from the centre (0 centre .. ~1 at the edge middles) - Time x Speed
    # (minus: the pattern moves to bigger distances = outward, like things rushing past when running forward)
    cu = mexp(mat, unreal.MaterialExpressionCustom, -1900, 100, code=(
        'float2 c = UV - 0.5;\n'
        'float a = atan2(c.y, c.x) / 6.2831853 + 0.5;\n'
        'float d = length(c) * 2.0;\n'
        'return float2(a * Rep, d * 0.8 - T * Spd);'), output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT2, description='PolarUV')
    cu.set_editor_property('inputs', cinputs(['UV', 'T', 'Spd', 'Rep']))
    mlink(uv, '', cu, 'UV'); mlink(tm, '', cu, 'T'); mlink(spd, '', cu, 'Spd'); mlink(rep, '', cu, 'Rep')
    ts = mexp(mat, unreal.MaterialExpressionTextureSample, -1600, 100, texture=unreal.load_asset(FX + '/T_FX_SpeedLines'))
    ts.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    mlink(cu, '', ts, 'UVs')
    mk = mexp(mat, unreal.MaterialExpressionCustom, -1600, 400, code=(
        'float d = length(UV - 0.5) * 2.0;\n'
        'return saturate((d - 0.55) / 0.40);'), output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, description='EdgeMask')
    mk.set_editor_property('inputs', cinputs(['UV']))
    mlink(uv, '', mk, 'UV')
    st = scal(mat, 'Strength', 0.0, -1300, 500)
    tint = mexp(mat, unreal.MaterialExpressionVectorParameter, -1300, -100, parameter_name='Tint', default_value=unreal.LinearColor(0.9, 0.85, 1.0, 1.0))
    MEL.connect_material_property(mop(mat, unreal.MaterialExpressionMultiply, ts, 'RGB', tint, 'RGB', -1000, 0), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    a1 = mop(mat, unreal.MaterialExpressionMultiply, ts, 'A', mk, '', -1150, 350)
    MEL.connect_material_property(mop(mat, unreal.MaterialExpressionMultiply, a1, '', st, '', -950, 400), '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)

def step_shake():
    if not EAL.does_asset_exist(SHAKE):
        if not EAL.duplicate_asset(FX + '/CS_ChallengeFail', SHAKE):
            raise RuntimeError('could not copy CS_ChallengeFail')
    bp = unreal.load_asset(SHAKE)
    BT.compile_blueprint(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    def osc(a, f):
        o = unreal.FOscillator(); o.set_editor_property('amplitude', a); o.set_editor_property('frequency', f); return o
    cdo.set_editor_property('oscillation_duration', 0.25)
    cdo.set_editor_property('oscillation_blend_in_time', 0.02)
    cdo.set_editor_property('oscillation_blend_out_time', 0.15)
    ro = unreal.ROscillator(); ro.set_editor_property('pitch', osc(0.5, 18)); ro.set_editor_property('yaw', osc(0, 0)); ro.set_editor_property('roll', osc(0, 0))
    lo = unreal.VOscillator(); lo.set_editor_property('x', osc(0, 0)); lo.set_editor_property('y', osc(0, 0)); lo.set_editor_property('z', osc(1.5, 18))
    cdo.set_editor_property('rot_oscillation', ro); cdo.set_editor_property('loc_oscillation', lo)
    cdo.modify()
    L('shake saved', EAL.save_asset(SHAKE, only_if_is_dirty=False))

def shake_info():
    if not EAL.does_asset_exist(SHAKE):
        return 'missing'
    cdo = unreal.get_default_object(unreal.load_asset(SHAKE).generated_class())
    return {'duration': round(cdo.get_editor_property('oscillation_duration'), 3),
            'z': round(cdo.get_editor_property('loc_oscillation').get_editor_property('z').get_editor_property('amplitude'), 3)}

# ---------------- shared BP helpers (from build_boss_wind.py) ----------------
BPD = '/Game/_Jelly/Blueprints/'
BUNNY, PLAYER, GM, ARENA = BPD + 'BP_Bunny', BPD + 'BP_Player', BPD + 'BP_GameManager', BPD + 'BP_BossArena'
FXCOMP = {'FX_JumpBurst': 'NS_Bunny_JumpBurst', 'FX_AirTrail': 'NS_Bunny_AirTrail', 'FX_LandDust': 'NS_Bunny_LandDust', 'FX_SlideDust': 'NS_Bunny_SlideDust'}
def _title(n):
    return str(n.get_node_title()).replace(' ', '').replace('\n', '').lower()
def _first(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '').lower()
def subobjects(bp):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    out = {}
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        d = lib.get_data(h)
        out[str(lib.get_variable_name(d))] = (h, lib.get_object(d))
    return out
def add_comp(bp, parent_handle, cls, name):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent_handle, new_class=cls, blueprint_context=bp))
    if not sds.rename_subobject(h, unreal.Text(name)):
        L('rename failed', name, fail)
    sub = subobjects(bp)
    if name not in sub:
        raise RuntimeError('component %s not made (%s); have %s' % (name, fail, sorted(sub.keys())))
    return sub
def root_handle(bp):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    hs = sds.k2_gather_subobject_data_for_blueprint(bp)
    for h in hs:
        d = lib.get_data(h)
        try:
            if lib.is_root_component(d):
                L('root component', lib.get_variable_name(d)); return h
        except Exception:
            break
    L('root component: fallback to the 2nd handle')
    return hs[1]
def cget(g, name, x, y):
    n = BT.create_node(g, 'Variables|Default|Get' + name.replace('_', ''), IP(x, y))
    if n is None:
        raise RuntimeError('no getter for ' + name)
    return n
def cset(g, var, x, y):
    n = BT.create_node(g, 'Variables|Default|Set' + var.replace('_', ''), IP(x, y))
    if n is None:
        raise RuntimeError('no setter for ' + var)
    return n
def gout(n):
    return pins(n, OUT)[0]
def node_errors(bp, graphs):
    errs, total = [], 0
    for gname in graphs:
        try:
            gg = BT.get_graph(bp, gname)
        except Exception:
            continue
        for n in BT.find_nodes(gg, ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append([gname, n.get_name(), str(n.get_node_title()).split('\n')[0], em[:160]])
    return total, errs
def finish_bp(bp, path, graphs):
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, graphs)
    L(path.split('/')[-1], 'nodes', total, 'errors', errs)
    if errs:
        raise RuntimeError('%s has node errors - not saved' % path)
    L(path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False))
def insert_after(g, n, pname, build):
    p = pin(n, pname, True)
    nxt = list(p.list_connected_pins())
    for q in nxt:
        p.break_single_pin_link(q)
    for t in build(p):
        for q in nxt:
            link(t, None, q, None)
def custom_event(g, name):
    out = []
    for n in BT.find_nodes(g, ''):
        if not isinstance(n, unreal.K2Node_CustomEvent):
            continue
        try:
            nm = str(n.get_editor_property('custom_function_name'))
        except Exception:
            nm = str(n.get_node_title()).split('\n')[0].strip()
        if nm == name:
            out.append(n)
    if len(out) != 1:
        raise RuntimeError('custom event %s found %d times' % (name, len(out)))
    return out[0]
def by_title(nodes, first_title, test=None):
    out = [n for n in nodes if _first(n) == first_title.lower() and (test is None or test(n))]
    return out
def fx_call(g, comp, on, x, y):
    # Activate (reset) / Deactivate on one of the bunny's own Niagara components -> the call node
    n = node(g, find_tid(g, 'Activate' if on else 'Deactivate', 'Activation|' + ('Activate' if on else 'Deactivate')), x, y)
    link(gout(cget(g, comp, x - 40, y + 180)), None, n, 'self')
    if on:
        setv(n, 'bReset', 'true')
    return n
def has_fx_call(nodes, comp):
    for n in nodes:
        if _first(n) in ('activate', 'deactivate'):
            for q in pin(n, 'self').list_connected_pins():
                if comp.replace('_', '').lower() in _title(q.get_owning_node()):
                    return True
    return False

# ---------------- BP_Bunny: 4 effect components, BigLeap, jump start / landing / slide / StopFx ----------------
def step_bunny():
    bp = unreal.load_asset(BUNNY)
    sub = subobjects(bp)
    rh = root_handle(bp)
    for comp, ns in FXCOMP.items():
        if comp not in sub:
            sub = add_comp(bp, rh, unreal.NiagaraComponent, comp)
        c = sub[comp][1]
        c.set_editor_property('asset', unreal.load_asset(FX + '/' + ns))
        c.set_editor_property('auto_activate', False)
        c.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, 0.0))
        c.set_editor_property('relative_rotation', unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        c.set_editor_property('relative_scale3d', unreal.Vector(1.0, 1.0, 1.0))
    if 'BigLeap' not in var_names(bp):
        ensure_var(bp, 'BigLeap', 'bool')
    BT.compile_blueprint(bp)
    L('bunny components saved', EAL.save_asset(BUNNY, only_if_is_dirty=False))
    refresh_types(bp)
    g = BT.get_graph(bp, 'EventGraph')
    nodes = BT.find_nodes(g, '')
    # jump start: Snd_Jump ▷ Branch(BigLeap) ─T▷ FX_JumpBurst.Activate ─▷ FX_AirTrail.Activate ▷ JumpTimeline / ─F▷ FX_AirTrail.Activate
    sj = by_title(nodes, 'Snd_Jump')
    if len(sj) != 1:
        raise RuntimeError('Snd_Jump nodes %d' % len(sj))
    if has_fx_call(nodes, 'FX_AirTrail'):
        L('jump / land already hooked')
    else:
        x, y = node_xy(sj[0])
        def b_jump(src):
            br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x + 60, y + 320)
            link(src, None, br, 'execute'); link(gout(cget(g, 'BigLeap', x - 160, y + 460)), None, br, 'Condition')
            jb = fx_call(g, 'FX_JumpBurst', True, x + 340, y + 320)
            link(br, 'then', jb, 'execute')
            at = fx_call(g, 'FX_AirTrail', True, x + 640, y + 420)
            link(jb, 'then', at, 'execute'); link(br, 'else', at, 'execute')
            return [pin(at, 'then', True)]
        insert_after(g, sj[0], 'then', b_jump)
        # landing: Snd_Land ▷ FX_AirTrail.Deactivate ▷ FX_LandDust.Activate ▷ Set BigLeap false ▷ (as before)
        sl = by_title(BT.find_nodes(g, ''), 'Snd_Land')
        if len(sl) != 1:
            raise RuntimeError('Snd_Land nodes %d' % len(sl))
        x, y = node_xy(sl[0])
        def b_land(src):
            de = fx_call(g, 'FX_AirTrail', False, x + 40, y + 320)
            link(src, None, de, 'execute')
            ld = fx_call(g, 'FX_LandDust', True, x + 340, y + 320)
            link(de, 'then', ld, 'execute')
            sb = cset(g, 'BigLeap', x + 640, y + 320); setv(sb, 'BigLeap', 'false')
            link(ld, 'then', sb, 'execute')
            return [pin(sb, 'then', True)]
        insert_after(g, sl[0], 'then', b_land)
    # slide: Snd_Slide ▷ FX_SlideDust.Activate ▷ (as before) ... Delay 0.8 ▷ FX_SlideDust.Deactivate ▷ (as before)
    nodes = BT.find_nodes(g, '')
    if has_fx_call(nodes, 'FX_SlideDust'):
        L('slide already hooked')
    else:
        dd = custom_event(g, 'DoDuck')
        ch = owned_nodes(dd)
        ss = by_title(ch, 'Snd_Slide')
        dl = by_title(ch, 'Delay')
        if len(ss) != 1 or len(dl) != 1:
            raise RuntimeError('DoDuck: Snd_Slide %d, Delay %d' % (len(ss), len(dl)))
        x, y = node_xy(ss[0])
        def b_slide_on(src):
            a = fx_call(g, 'FX_SlideDust', True, x + 40, y + 320)
            link(src, None, a, 'execute'); return [pin(a, 'then', True)]
        insert_after(g, ss[0], 'then', b_slide_on)
        x, y = node_xy(dl[0])
        def b_slide_off(src):
            d = fx_call(g, 'FX_SlideDust', False, x + 40, y + 320)
            link(src, None, d, 'execute'); return [pin(d, 'then', True)]
        insert_after(g, dl[0], 'Completed', b_slide_off) if any(str(p.get_pin_name()) == 'Completed' for p in pins(dl[0], OUT)) else insert_after(g, dl[0], 'then', b_slide_off)
    # StopFx: the trail / slide dust off (end of the run, game over)
    names = [str(n.get_node_title()).split('\n')[0].strip() for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent)]
    if 'StopFx' not in names:
        x0, y0 = 0, 9000
        ev = BT.add_event(bp, 'StopFx', IP(x0, y0))
        if ev is None:
            ev = custom_event(g, 'StopFx')
        a = fx_call(g, 'FX_AirTrail', False, x0 + 300, y0)
        link(ev, 'then', a, 'execute')
        b = fx_call(g, 'FX_SlideDust', False, x0 + 600, y0)
        link(a, 'then', b, 'execute')
    finish_bp(bp, BUNNY, ['EventGraph'])

# ---------------- BP_Player: BigLeap from the challenge result, landing shake, effects off at the end ----------------
def step_player():
    bp = unreal.load_asset(PLAYER)
    if 'LandShakeScale' not in var_names(bp):
        BT.add_variable(bp, 'LandShakeScale', 'float', None, None)
    BT.compile_blueprint(bp)
    unreal.get_default_object(unreal.load_class(None, PLAYER + '.BP_Player_C')).set_editor_property('LandShakeScale', 0.6)
    g = BT.get_graph(bp, 'EventGraph')
    # GapLeap: Set CamYawTarget ▷ BunnyRef.BigLeap = ChallengeSuccess (true on the success branch, false on the auto leap) ▷ LeapTo(bunny)
    ch = owned_nodes(custom_event(g, 'GapLeap'))
    if by_title(ch, 'SetBigLeap'):
        L('GapLeap already sets BigLeap')
    else:
        lt = [n for n in by_title(ch, 'LeapTo') if any('bunnyref' in _title(q.get_owning_node()) for q in pin(n, 'self').list_connected_pins())]
        if len(lt) != 1:
            raise RuntimeError('GapLeap: bunny LeapTo %d' % len(lt))
        prev = [q.get_owning_node() for q in pin(lt[0], 'execute').list_connected_pins()]
        if len(prev) != 1:
            raise RuntimeError('GapLeap: LeapTo has %d exec inputs' % len(prev))
        x, y = node_xy(lt[0])
        def b_big(src):
            sb = node(g, 'Class|BPBunny|SetBigLeap', x - 40, y + 360)
            link(src, None, sb, 'execute'); link(G(g, 'BunnyRef', x - 300, y + 480), None, sb, 'self')
            link(G(g, 'ChallengeSuccess', x - 300, y + 560), None, sb, 'BigLeap')
            return [pin(sb, 'then', True)]
        insert_after(g, prev[0], 'then', b_big)
    # StartLeap (tutorial, after the squat zone is done = a success): BunnyRef.BigLeap = true first
    try:
        sl = custom_event(g, 'StartLeap')
    except RuntimeError as ex:
        sl = None; L('no StartLeap:', ex)
    if sl is not None:
        if by_title(owned_nodes(sl), 'SetBigLeap'):
            L('StartLeap already sets BigLeap')
        else:
            x, y = node_xy(sl)
            def b_tut(src):
                sb = node(g, 'Class|BPBunny|SetBigLeap', x + 260, y + 300)
                link(src, None, sb, 'execute'); link(G(g, 'BunnyRef', x, y + 440), None, sb, 'self'); setv(sb, 'BigLeap', 'true')
                return [pin(sb, 'then', True)]
            insert_after(g, sl, 'then', b_tut)
    # own LeapTo JumpTimeline Finished ▷ Branch(ManagerRef.IsMainStage) ─T▷ Start Camera Shake (CS_Land, LandShakeScale) ▷ (as before)
    tls = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_Timeline)]
    tl = [n for n in tls if 'jumptimeline' in _title(n)]
    if len(tl) != 1:
        raise RuntimeError('BP_Player JumpTimeline %d (timelines %s)' % (len(tl), [_first(n) for n in tls]))
    fin_next = [q.get_owning_node() for q in pin(tl[0], 'Finished', True).list_connected_pins()]
    if any(_first(n) == 'branch' for n in fin_next):
        L('landing shake already there')
    else:
        x, y = node_xy(tl[0])
        def b_shake(src):
            br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x + 300, y + 420)
            link(src, None, br, 'execute')
            im = get_ext(g, 'IsMainStage', G(g, 'ManagerRef', x + 40, y + 640), x + 180, y + 600, 'BPGameManager')
            link(gout(im) if str(pins(im, OUT)[0].get_pin_name()) else pin(im, 'IsMainStage', True), None, br, 'Condition')
            cm = node(g, find_tid(g, 'GetPlayerCameraManager', 'GetPlayerCameraManager'), x + 420, y + 640)
            sh = node(g, 'CameraShakes|StartCameraShake', x + 640, y + 420)
            link(br, 'then', sh, 'execute'); link(cm, 'ReturnValue', sh, 'self')
            unreal.load_class(None, SHAKE + '.CS_Land_C')
            setv(sh, 'ShakeClass', SHAKE + '.CS_Land_C')
            link(G(g, 'LandShakeScale', x + 420, y + 760), None, sh, 'Scale')
            return [pin(sh, 'then', True), pin(br, 'else', True)]
        insert_after(g, tl[0], 'Finished', b_shake)
    # MainStageEnd ▷ BunnyRef.StopFx ▷ (as before)
    ms = custom_event(g, 'MainStageEnd')
    if by_title(owned_nodes(ms), 'StopFx'):
        L('MainStageEnd already stops the effects')
    else:
        x, y = node_xy(ms)
        def b_stop(src):
            sf = node(g, 'Class|BPBunny|StopFx', x + 260, y + 300)
            link(src, None, sf, 'execute'); link(G(g, 'BunnyRef', x, y + 440), None, sf, 'self')
            return [pin(sf, 'then', True)]
        insert_after(g, ms, 'then', b_stop)
    finish_bp(bp, PLAYER, ['EventGraph'])

# ---------------- afterimages: BP_BunnyGhost + BP_Bunny.SpawnGhosts ----------------
GHOSTBP = BPD + 'BP_BunnyGhost'
GHOST_VARS = {'Life': ('float', 0.3), 'StartOpacity': ('float', 0.45), 'Age': ('float', 0.0)}
BUNNY_GHOST_VARS = {'GhostCount': ('int', 3), 'GhostInterval': ('float', 0.07), 'GhostLeft': ('int', 0)}
def wfn(g, what, ctx_pin, x, y, must=None, cls=None):
    # a function found in the context of ctx_pin, its 'self' linked to ctx_pin. Several node ids can share a name
    # (Variables|Mesh|GetSkinnedAsset cannot be made): try them (functions before 'Variables|' ones) until one is made and links
    ids = [str(t) for t in BT.find_node_types(g, what, [BT._pin_to_id(ctx_pin)])]
    ids = [t for t in ids if t.split('|')[-1].lower() == what.lower() and (must is None or must.lower() in t.lower())]
    ids.sort(key=lambda t: (t.startswith('Variables|'), len(t)))
    tried = []
    for t in ids:
        n = BT.create_node(g, t, IP(x, y), cls) if cls is not None else BT.create_node(g, t, IP(x, y))   # shared ids: pass the class (35-5)
        if n is None:
            tried.append(t + ' (not made)'); continue
        try:
            link(ctx_pin, None, n, 'self')
            L('wfn', what, '->', t); return n
        except RuntimeError:
            BT.delete_node(n); tried.append(t + ' (no link)')
    raise RuntimeError('no %s for this pin; tried %s' % (what, tried))
def step_ghost():
    if EAL.does_asset_exist(GHOSTBP):
        bp = unreal.load_asset(GHOSTBP)
    else:
        bp = BT.create(BPD[:-1], 'BP_BunnyGhost', unreal.Actor.static_class())
    sub = subobjects(bp)
    if 'Ghost' not in sub:
        sub = add_comp(bp, root_handle(bp), unreal.PoseableMeshComponent, 'Ghost')
    c = sub['Ghost'][1]
    c.set_collision_profile_name('NoCollision')
    c.set_editor_property('cast_shadow', False)
    c.set_editor_property('generate_overlap_events', False)
    for v, (k, d) in GHOST_VARS.items():
        if v not in var_names(bp):
            BT.add_variable(bp, v, k, None, None)
    if 'GhostMID' not in var_names(bp):
        BT.add_object_variable(bp, 'GhostMID', unreal.MaterialInstanceDynamic.static_class(), None, None)
    BT.compile_blueprint(bp)
    L('ghost components saved', EAL.save_asset(GHOSTBP, only_if_is_dirty=False))
    refresh_types(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, GHOSTBP + '.BP_BunnyGhost_C'))
    for v, (_k, d) in GHOST_VARS.items():
        cdo.set_editor_property(v, d)
    # function InitGhost(Source): mesh = Source's, copy pose, one M_FX_Ghost MID on every slot (Opacity = StartOpacity)
    g = fgraph(bp, 'InitGhost', True)
    fparam(g, 'Source', 'obj', cls=unreal.SkeletalMeshComponent.static_class())
    BT.compile_blueprint(bp)
    en = entry(g)
    src = pin(en, 'Source', True)
    gh = gout(cget(g, 'Ghost', 200, 300))
    ga = wfn(g, 'GetSkinnedAsset', src, 200, 160)
    sa = wfn(g, 'SetSkinnedAssetAndUpdate', gh, 450, 0)
    link(en, 'then', sa, 'execute'); link(ga, 'ReturnValue', sa, pins(sa, IN)[2].get_pin_name() if False else 'NewMesh')
    cp = wfn(g, 'CopyPoseFromSkeletalComponent', gout(cget(g, 'Ghost', 650, 300)), 750, 0)
    link(sa, 'then', cp, 'execute'); link(src, None, cp, 'InComponentToCopy')
    # the Ghost component's own Create Dynamic Material Instance (slot 0, source M_FX_Ghost) -> the MID, then every slot gets it
    mk = wfn(g, 'CreateDynamicMaterialInstance', gout(cget(g, 'Ghost', 950, 300)), 1050, 0)
    link(cp, 'then', mk, 'execute')
    unreal.load_object(None, FX + '/M_FX_Ghost.M_FX_Ghost'); setv(mk, 'ElementIndex', '0'); setv(mk, 'SourceMaterial', FX + '/M_FX_Ghost.M_FX_Ghost')
    if 'M_FX_Ghost' not in str(pin(mk, 'SourceMaterial').get_pin_value()):
        raise RuntimeError('SourceMaterial did not take M_FX_Ghost: %s' % pin(mk, 'SourceMaterial').get_pin_value())
    sm = cset(g, 'GhostMID', 1350, 0)
    link(mk, 'then', sm, 'execute'); link(mk, 'ReturnValue', sm, 'GhostMID')
    MID = unreal.MaterialInstanceDynamic.static_class()
    sp = wfn(g, 'SetScalarParameterValue', gout(cget(g, 'GhostMID', 1500, 300)), 1650, 0, cls=MID)
    link(sm, 'then', sp, 'execute'); setv(sp, 'ParameterName', 'Opacity'); link(gout(cget(g, 'StartOpacity', 1500, 420)), None, sp, 'Value')
    fl = node(g, find_tid(g, 'ForLoop', 'ForLoop', avoid=['ForLoopWithBreak']), 1950, 0)
    link(sp, 'then', fl, 'execute'); setv(fl, 'FirstIndex', '0')
    nm = wfn(g, 'GetNumMaterials', gout(cget(g, 'Ghost', 1750, 360)), 1850, 300)
    link(op(g, 'Subtract', pin(nm, 'ReturnValue', True), None, 1900, 420, bval='1'), None, fl, 'LastIndex')
    smt = wfn(g, 'SetMaterial', gout(cget(g, 'Ghost', 2100, 360)), 2250, 0)
    link(fl, 'LoopBody', smt, 'execute'); link(fl, 'Index', smt, 'ElementIndex')
    link(gout(cget(g, 'GhostMID', 2100, 460)), None, smt, 'Material')
    # Event Tick: Age += Dt ▷ IsValid(GhostMID) ▷ Opacity = StartOpacity x (1 - Age / Life) ▷ Branch(Age >= Life) ▷ Destroy Actor
    eg = BT.get_graph(bp, 'EventGraph')
    ticks = [n for n in BT.find_nodes(eg, '') if isinstance(n, unreal.K2Node_Event) and 'tick' in _title(n)]
    if not ticks:
        raise RuntimeError('BP_BunnyGhost: no Event Tick')
    tk = ticks[0]
    if not list(pin(tk, 'then', True).list_connected_pins()):
        x, y = node_xy(tk)
        sa2 = cset(eg, 'Age', x + 300, y)
        link(tk, 'then', sa2, 'execute')
        link(op(eg, 'Add', gout(cget(eg, 'Age', x, y + 260)), pin(tk, 'DeltaSeconds', True), x + 150, y + 200), None, sa2, 'Age')
        vb, vok, _vno = valid_branch(eg, sa2, 'then', gout(cget(eg, 'GhostMID', x + 450, y + 260)), x + 600, y)
        dv = op(eg, 'Divide', gout(cget(eg, 'Age', x + 550, y + 360)), gout(cget(eg, 'Life', x + 550, y + 440)), x + 700, y + 360)
        cl = node(eg, find_tid(eg, 'Clamp(float)', 'Clamp(float)'), x + 1050, y + 360)
        om = node(eg, find_tid(eg, 'Subtract', 'Utilities|Operators|Subtract'), x + 900, y + 360)
        link(dv, None, om, 'B'); setv(om, 'A', '1.0')
        link(om, 'ReturnValue', cl, 'Value'); setv(cl, 'Min', '0.0'); setv(cl, 'Max', '1.0')
        mu = op(eg, 'Multiply', pin(cl, 'ReturnValue', True), gout(cget(eg, 'StartOpacity', x + 1050, y + 480)), x + 1200, y + 360)
        sp2 = wfn(eg, 'SetScalarParameterValue', gout(cget(eg, 'GhostMID', x + 1000, y + 200)), x + 1350, y, cls=unreal.MaterialInstanceDynamic.static_class())
        link(vb, vok, sp2, 'execute')
        setv(sp2, 'ParameterName', 'Opacity'); link(mu, None, sp2, 'Value')
        ge = op(eg, 'GreaterEqual', gout(cget(eg, 'Age', x + 1350, y + 300)), gout(cget(eg, 'Life', x + 1350, y + 380)), x + 1500, y + 300)
        br = branch(eg, sp2, 'then', ge, x + 1650, y)
        da = node(eg, find_tid(eg, 'DestroyActor', 'DestroyActor'), x + 1900, y)
        link(br, 'then', da, 'execute')
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, ['EventGraph', 'InitGhost'])
    L('BP_BunnyGhost nodes', total, 'errors', errs)
    if errs:
        raise RuntimeError('BP_BunnyGhost has node errors - not saved')
    L('BP_BunnyGhost saved', EAL.save_asset(GHOSTBP, only_if_is_dirty=False))

def step_hooks():
    # BP_Bunny: variables + event SpawnGhosts (GhostCount ghosts, GhostInterval apart, each at the mesh's world transform)
    bp = unreal.load_asset(BUNNY)
    for v, (k, d) in BUNNY_GHOST_VARS.items():
        if v not in var_names(bp):
            BT.add_variable(bp, v, k, None, None)
    BT.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, BUNNY + '.BP_Bunny_C'))
    for v, (_k, d) in BUNNY_GHOST_VARS.items():
        cdo.set_editor_property(v, d)
    refresh_types(bp)
    g = BT.get_graph(bp, 'EventGraph')
    names = [str(n.get_node_title()).split('\n')[0].strip() for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent)]
    if 'SpawnGhosts' in names:
        L('SpawnGhosts already there')
    else:
        x, y = 0, 9800
        ev = BT.add_event(bp, 'SpawnGhosts', IP(x, y))
        if ev is None:
            ev = custom_event(g, 'SpawnGhosts')
        s1 = cset(g, 'GhostLeft', x + 300, y)
        link(ev, 'then', s1, 'execute'); link(gout(cget(g, 'GhostCount', x + 100, y + 200)), None, s1, 'GhostLeft')
        gt = op(g, 'Greater', gout(cget(g, 'GhostLeft', x + 350, y + 220)), None, x + 500, y + 220, bval='0')
        br = branch(g, s1, 'then', gt, x + 650, y)
        sp = node(g, find_tid(g, 'SpawnActorfromClass', 'SpawnActorfromClass'), x + 950, y)
        unreal.load_class(None, GHOSTBP + '.BP_BunnyGhost_C')
        setv(sp, 'Class', GHOSTBP + '.BP_BunnyGhost_C')
        link(br, 'then', sp, 'execute')
        mesh = gout(cget(g, 'SkeletalMesh', x + 600, y + 400))
        wt = wfn(g, 'GetWorldTransform', mesh, x + 750, y + 400)
        link(wt, 'ReturnValue', sp, 'SpawnTransform')
        try:
            setv(sp, 'CollisionHandlingOverride', 'AlwaysSpawn')
        except Exception as ex:
            L('collision handling not set', ex)
        ig = node(g, 'Class|BPBunnyGhost|InitGhost', x + 1350, y)
        link(sp, 'then', ig, 'execute'); link(sp, 'ReturnValue', ig, 'self'); link(gout(cget(g, 'SkeletalMesh', x + 1200, y + 300)), None, ig, 'Source')
        s2 = cset(g, 'GhostLeft', x + 1650, y)
        sb = op(g, 'Subtract', gout(cget(g, 'GhostLeft', x + 1400, y + 220)), None, x + 1550, y + 220, bval='1')
        link(ig, 'then', s2, 'execute'); link(sb, None, s2, 'GhostLeft')
        dl = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay'), x + 1900, y)
        link(s2, 'then', dl, 'execute'); link(gout(cget(g, 'GhostInterval', x + 1750, y + 220)), None, dl, 'Duration')
        link(exec_pin(dl, True), None, br, 'execute')        # loop back to the Branch
    finish_bp(bp, BUNNY, ['EventGraph'])
    # BP_Player ChallengeTimeout: the SUCCESS lane move (StepLane(BunnyRef, Delta <- PendingDir)) ▷ BunnyRef.SpawnGhosts
    bp = unreal.load_asset(PLAYER)
    g = BT.get_graph(bp, 'EventGraph')
    ch = owned_nodes(custom_event(g, 'ChallengeTimeout'))
    if by_title(ch, 'SpawnGhosts'):
        L('ChallengeTimeout already spawns ghosts')
    else:
        st = [n for n in by_title(ch, 'StepLane')
              if any('bunnyref' in _title(q.get_owning_node()) for q in pin(n, 'self').list_connected_pins())
              and any('pendingdir' in _title(q.get_owning_node()) for q in pin(n, 'Delta').list_connected_pins())]
        if len(st) != 1:
            raise RuntimeError('ChallengeTimeout: success bunny StepLane %d' % len(st))
        x, y = node_xy(st[0])
        def b_gh(srcp):
            sg = node(g, 'Class|BPBunny|SpawnGhosts', x + 60, y + 300)
            link(srcp, None, sg, 'execute'); link(G(g, 'BunnyRef', x - 200, y + 440), None, sg, 'self')
            return [pin(sg, 'then', True)]
        insert_after(g, st[0], 'then', b_gh)
    finish_bp(bp, PLAYER, ['EventGraph'])
    # BP_BossArena StartDodge: ... Set Play Rate ▷ Bunny.SpawnGhosts ▷ (as before)
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'EventGraph')
    ch = owned_nodes(custom_event(g, 'StartDodge'))
    if by_title(ch, 'SpawnGhosts'):
        L('StartDodge already spawns ghosts')
    else:
        pr = by_title(ch, 'SetPlayRate')
        if len(pr) != 1:
            raise RuntimeError('StartDodge: SetPlayRate %d' % len(pr))
        x, y = node_xy(pr[0])
        def b_bg(srcp):
            sg = node(g, 'Class|BPBunny|SpawnGhosts', x + 60, y + 300)
            link(srcp, None, sg, 'execute'); link(G(g, 'Bunny', x - 200, y + 440), None, sg, 'self')
            return [pin(sg, 'then', True)]
        insert_after(g, pr[0], 'then', b_bg)
    finish_bp(bp, ARENA, ['EventGraph'])

def step_unhooks():
    for path, ev_name in [(PLAYER, 'ChallengeTimeout'), (ARENA, 'StartDodge')]:
        bp = unreal.load_asset(path)
        g = BT.get_graph(bp, 'EventGraph')
        calls = [n for n in by_title(owned_nodes(custom_event(g, ev_name)), 'SpawnGhosts') if not isinstance(n, unreal.K2Node_CustomEvent)]
        if not calls:
            L(path.split('/')[-1], ev_name, 'no SpawnGhosts call (already taken out)')
            continue
        for n in calls:
            srcs = list(exec_pin(n).list_connected_pins())
            dsts = list(exec_pin(n, True).list_connected_pins())
            getters = [q.get_owning_node() for q in pin(n, 'self').list_connected_pins()]
            L(path.split('/')[-1], ev_name, 'take out', n.get_name(), 'before', [_first(q.get_owning_node()) for q in srcs],
              'after', [_first(q.get_owning_node()) for q in dsts])
            BT.delete_node(n)
            for a in srcs:
                for b in dsts:
                    if not a.try_create_connection(b):
                        raise RuntimeError('relink failed %s -> %s' % (a.get_owning_node().get_node_title(), b.get_owning_node().get_node_title()))
            for gn in getters:              # the BunnyRef / Bunny getter made for this call, if nothing else uses it now
                if not any(q.list_connected_pins() for q in gn.list_all_pins()):
                    BT.delete_node(gn)
        left = [n for gg in BT.list_graphs(bp) for n in BT.find_nodes(gg, '')
                if _first(n) == 'spawnghosts' and not isinstance(n, unreal.K2Node_CustomEvent)]
        if left:
            raise RuntimeError('%s still calls SpawnGhosts: %s' % (path, [n.get_name() for n in left]))
        finish_bp(bp, path, ['EventGraph'])

# ---------------- speed lines: WBP_SpeedLines + BP_GameManager ----------------
SPEEDW = '/Game/_Jelly/UI/WBP_SpeedLines'
SPEEDW_CLS = SPEEDW + '.WBP_SpeedLines_C'
GM_SPEED_VARS = {'SpeedAlpha': ('float', 0.0), 'SpeedLinesNow': ('float', 0.0), 'SpeedLineStartAlpha': ('float', 0.1),
                 'SpeedLineMax': ('float', 1.0), 'SpeedLineFadeTime': ('float', 0.5), 'SpeedLinesZ': ('int', -2)}
def _as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
def _wbp_widgets(wbp):
    W = {}
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = _as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w
    return W
def step_speedwbp():
    if EAL.does_asset_exist(SPEEDW):
        wbp = unreal.load_asset(SPEEDW)
    else:
        f = unreal.WidgetBlueprintFactory(); f.set_editor_property('parent_class', unreal.UserWidget)
        wbp = AT.create_asset('WBP_SpeedLines', SPEEDW.rsplit('/', 1)[0], unreal.WidgetBlueprint, f)
    W = _wbp_widgets(wbp)
    def add(cls, nm, parent):
        if nm in W:
            return W[nm]
        w = _as_obj(UMG.call_method('AddWidget', (wbp, cls, nm, parent, -1)).get_editor_property('widget'))
        if w is None:
            raise RuntimeError('AddWidget failed ' + nm)
        W[nm] = w
        return w
    root = add(unreal.CanvasPanel, 'Root', None)
    root.set_editor_property('visibility', unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    im = add(unreal.Image, 'Lines', root)
    im.set_editor_property('visibility', unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    b = unreal.SlateBrush()
    b.set_editor_property('resource_object', unreal.load_asset(FX + '/M_UI_SpeedLines'))
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE)
    try:
        v2 = unreal.DeprecateSlateVector2D(); v2.set_editor_property('x', 1920.0); v2.set_editor_property('y', 1080.0)
        b.set_editor_property('image_size', v2)
    except Exception as ex:
        L('image_size left as it is', ex)
    im.set_editor_property('brush', b)
    sl = im.get_editor_property('slot')
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(0.0, 0.0, 0.0, 0.0))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(0.0, 0.0)); an.set_editor_property('maximum', unreal.Vector2D(1.0, 1.0))
    ad.set_editor_property('anchors', an); ad.set_editor_property('alignment', unreal.Vector2D(0.0, 0.0))
    sl.set_editor_property('layout_data', ad)
    BT.compile_blueprint(wbp)
    # function SetStrength(Value): Lines.GetDynamicMaterial ▷ Set Scalar Parameter Value (Strength = Value)
    g = fgraph(wbp, 'SetStrength', True)
    fparam(g, 'Value', 'float')
    e = entry(g)
    lp = pin(get_self(g, 'Lines', 0, 220), 'Lines', True)
    gd = BT.create_node(g, find_tid(g, 'GetDynamicMaterial', None, ctx=lp), IP(260, 0), unreal.Image.static_class())   # shared id (Image / Border): pass the class (35-5)
    if gd is None:
        raise RuntimeError('GetDynamicMaterial (Image) not made')
    link(lp, None, gd, 'self')
    sp = BT.create_node(g, 'Rendering|Material|SetScalarParameterValue', IP(600, 0), unreal.MaterialInstanceDynamic.static_class())
    if sp is None:
        raise RuntimeError('SetScalarParameterValue (MID) not made')
    if has_exec(gd):
        link(e, 'then', gd, 'execute'); link(gd, 'then', sp, 'execute')
    else:
        link(e, 'then', sp, 'execute')
    link(gd, 'ReturnValue', sp, 'self'); setv(sp, 'ParameterName', 'Strength')
    link(pin(e, 'Value', True), None, sp, 'Value')
    finish_bp(wbp, SPEEDW, ['SetStrength'])
    L('speedwbp widgets', sorted(_wbp_widgets(wbp).keys()))

def step_speedgm():
    bp = unreal.load_asset(GM)
    wcls = unreal.load_class(None, SPEEDW_CLS)
    if wcls is None:
        raise RuntimeError('run speedwbp first')
    have = var_names(bp)
    for nm, (kind, _) in GM_SPEED_VARS.items():
        if nm not in have:
            BT.add_variable(bp, nm, kind, None, None)
    if 'SpeedLinesWidget' not in have:
        BT.add_object_variable(bp, 'SpeedLinesWidget', wcls, None, None)
    BT.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, GM + '.BP_GameManager_C'))
    for nm, (kind, val) in GM_SPEED_VARS.items():
        cdo.set_editor_property(nm, val)
    # UpdateStageSpeed: Set MainRunSpeed ▷ Set SpeedAlpha (= the Clamp that feeds MainRunSpeed's Lerp Alpha) ▷ (as before)
    gu = BT.get_graph(bp, 'UpdateStageSpeed')
    nodes = BT.find_nodes(gu, '')
    if by_title(nodes, 'SetSpeedAlpha'):
        L('UpdateStageSpeed already keeps SpeedAlpha')
    else:
        sm = by_title(nodes, 'SetMainRunSpeed')
        if len(sm) != 1:
            raise RuntimeError('Set MainRunSpeed %d' % len(sm))
        lerp = [q.get_owning_node() for q in pin(sm[0], 'MainRunSpeed').list_connected_pins()]
        if len(lerp) != 1:
            raise RuntimeError('MainRunSpeed input %d' % len(lerp))
        cl = [q for q in pin(lerp[0], 'Alpha').list_connected_pins()]
        if len(cl) != 1:
            raise RuntimeError('Lerp Alpha input %d' % len(cl))
        x, y = node_xy(sm[0])
        def b_alpha(src):
            sa = set_self(gu, 'SpeedAlpha', x + 40, y + 420)
            link(src, None, sa, 'execute'); link(cl[0], None, sa, 'SpeedAlpha')
            return [pin(sa, 'then', True)]
        insert_after(gu, sm[0], 'then', b_alpha)
    # function UpdateSpeedLines(Dt)
    g = fgraph(bp, 'UpdateSpeedLines', True)
    fparam(g, 'Dt', 'float')
    e = entry(g)
    cond = AND(g, [G(g, 'RunStarted', 0, 400), G(g, 'IsMainStage', 0, 480), bool_not(g, G(g, 'GameOverShown', 0, 560), 180, 560)], 380, 480)
    mr = node(g, find_tid(g, 'MapRangeClamped', 'Math|Float|MapRangeClamped'), 380, 160)
    link(G(g, 'SpeedAlpha', 160, 160), None, mr, 'Value'); link(G(g, 'SpeedLineStartAlpha', 160, 240), None, mr, 'InRangeA')
    setv(mr, 'InRangeB', '1.0'); setv(mr, 'OutRangeA', '0.0'); link(G(g, 'SpeedLineMax', 160, 320), None, mr, 'OutRangeB')
    sel = node(g, find_tid(g, 'SelectFloat', 'Math|Float|SelectFloat'), 700, 240)
    link(mr, 'ReturnValue', sel, 'A'); setv(sel, 'B', '0.0'); link(cond, None, sel, 'bPickA')
    dv = node(g, find_any(g, [('Divide', 'Utilities|Operators|Divide')]), 700, 520)
    link(G(g, 'SpeedLineFadeTime', 520, 600), None, dv, 'B'); setv(dv, 'A', '1.0')
    fi = node(g, find_tid(g, 'FInterpToConstant', 'FInterpToConstant'), 980, 240)
    link(G(g, 'SpeedLinesNow', 760, 120), None, fi, 'Current'); link(sel, 'ReturnValue', fi, 'Target')
    link(pin(e, 'Dt', True), None, fi, 'DeltaTime'); link(opin(dv, 'ReturnValue'), None, fi, 'InterpSpeed')
    s1 = SET(g, e, 'then', 'SpeedLinesNow', 1300, 0, val=opin(fi, 'ReturnValue'))
    vb, vok, _vno = valid_branch(g, s1, 'then', G(g, 'SpeedLinesWidget', 1400, 260), 1600, 0)
    ss = node(g, 'Class|WBPSpeedLines|SetStrength', 2000, 0)
    link(vb, vok, ss, 'execute'); link(G(g, 'SpeedLinesWidget', 1800, 200), None, ss, 'self')
    link(pin(s1, 'Output_Get', True) if 'Output_Get' in [str(q.get_pin_name()) for q in pins(s1, OUT)] else G(g, 'SpeedLinesNow', 1800, 300), None, ss, 'Value')
    BT.compile_blueprint(bp)                 # the call node of the new function is found only after a compile
    # Event Tick: Sequence gets one more output -> UpdateSpeedLines(DeltaSeconds)
    ge = BT.get_graph(bp, 'EventGraph')
    ticks = [n for n in BT.find_nodes(ge, '') if isinstance(n, unreal.K2Node_Event) and 'tick' in _title(n)]
    if len(ticks) != 1:
        raise RuntimeError('Event Tick %d' % len(ticks))
    sq = [q.get_owning_node() for q in pin(ticks[0], 'then', True).list_connected_pins()]
    if len(sq) != 1 or _first(sq[0]) != 'sequence':
        raise RuntimeError('Event Tick is not followed by one Sequence: %s' % [_first(n) for n in sq])
    sq = sq[0]
    used = [p for p in pins(sq, OUT) if p.list_connected_pins()]
    if any(_first(q.get_owning_node()) == 'updatespeedlines' for p in used for q in p.list_connected_pins()):
        L('Event Tick already calls UpdateSpeedLines')
    else:
        free = [p for p in pins(sq, OUT) if not p.list_connected_pins()]
        if not free:
            BT.add_node_pin(sq)
            free = [p for p in pins(sq, OUT) if not p.list_connected_pins()]
        x, y = node_xy(sq)
        cu = call(ge, 'UpdateSpeedLines', 'CallFunction|UpdateSpeedLines', x + 300, y + 700)
        link(free[-1], None, cu, 'execute'); link(pin(ticks[0], 'DeltaSeconds', True), None, cu, 'Dt')
    # StartRun end: Branch(IsMainStage) ─T▷ IsValid(SpeedLinesWidget) ─not▷ Create Widget ▷ Set SpeedLinesWidget ▷ Add to Viewport
    ev = custom_event(ge, 'StartRun')
    if any(_first(n) == 'createwidget' for n in owned_nodes(ev)):
        L('StartRun already makes the speed lines')
    else:
        tail = exec_tail(ev)
        x, y = node_xy(tail)
        br = branch(ge, tail, 'then', G(ge, 'IsMainStage', x + 200, y + 200), x + 320, y)
        vb2, _ok2, vno2 = valid_branch(ge, br, 'then', G(ge, 'SpeedLinesWidget', x + 400, y + 260), x + 600, y)
        cw = node(ge, 'UserInterface|CreateWidget', x + 1000, y)
        link(vb2, vno2, cw, 'execute')
        set_cls(cw, 'Class', SPEEDW_CLS)
        pc = node(ge, find_tid(ge, 'GetPlayerController', 'Game|GetPlayerController'), x + 800, y + 300)
        link(pc, 'ReturnValue', cw, 'OwningPlayer')
        sw = SET(ge, cw, 'then', 'SpeedLinesWidget', x + 1400, y, val=pin(cw, 'ReturnValue', True))
        av = node(ge, 'UserInterface|Viewport|AddtoViewport', x + 1700, y)
        link(sw, 'then', av, 'execute'); link(pin(cw, 'ReturnValue', True), None, av, 'self')
        link(G(ge, 'SpeedLinesZ', x + 1500, y + 260), None, av, 'ZOrder')
    finish_bp(bp, GM, ['EventGraph', 'UpdateStageSpeed', 'UpdateSpeedLines'])
    L('speedgm cdo', {nm: cdo.get_editor_property(nm) for nm in GM_SPEED_VARS})

def step_check():
    out = {}
    for n in TEXES:
        if not EAL.does_asset_exist(FX + '/' + n):
            out[n] = 'missing'; continue
        t = unreal.load_asset(FX + '/' + n)
        try:      # imported size from the asset registry ('Source' is protected; blueprint_get_size_x is 32 while compiling)
            ad = unreal.AssetRegistryHelpers.get_asset_registry().get_asset_by_object_path(FX + '/' + n + '.' + n)
            sz = str(ad.get_tag_value('Dimensions'))
        except Exception as ex:
            sz = 'err %s / runtime %dx%d' % (str(ex)[:60], t.blueprint_get_size_x(), t.blueprint_get_size_y())
        out[n] = {'size': sz, 'address': str(t.get_editor_property('address_x')).split('.')[-1]}
    for n, want in MAT_PARAMS.items():
        if not EAL.does_asset_exist(FX + '/' + n):
            out[n] = 'missing'; continue
        mat = unreal.load_asset(FX + '/' + n)
        have = mat_params(mat)
        out[n] = {'params_missing': [w for w in want if w not in have], 'errors': compile_errors(mat),
                  'domain': str(mat.get_editor_property('material_domain')).split('.')[-1]}
    out['CS_Land'] = shake_info()
    for n in SYSTEMS:
        out[n] = 'ok' if EAL.does_asset_exist(FX + '/' + n) else 'missing'
    R['check'] = out
    L('check', json.dumps(out, ensure_ascii=False))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for st in STEPS:
        L('== step', st)
        globals()['step_' + st]()
    L('DONE', STEPS)
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / ')[-1500:])
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
