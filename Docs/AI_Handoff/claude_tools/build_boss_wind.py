# build_boss_wind.py - the drone's wind attack, made better looking (12/06, HANDOFF.md 34). Editor Python, not during Play.
# The game rules stay as they are (WindDuration 6, WindHoldNeed 3, success / fail, push, wind gauge): only what you see changes.
# Steps (P['steps']; each re-runnable):
#   'check' read only: are the textures / materials / Niagara systems / BP_Drone + BP_BossArena parts there (log + json)
#   'tex'   Docs/UI_Source/Boss/textures/T_FX_WindStreak.png, T_FX_RotorBlur.png (tools/make_wind_tex.py) -> /Game/_Jelly/FX
#   'mats'  M_FX_WindStreak (Unlit, Translucent, two sided, Niagara sprites: emissive = tex.rgb x ParticleColor.rgb x Glow 1.5,
#           opacity = tex.a x ParticleColor.a) / M_FX_RotorBlur (Unlit, Translucent, two sided: emissive = tex.rgb x Tint x Bright,
#           opacity = tex.a x Blur (0..1, default 0) x MaxAlpha 0.38; Bright 0.45)
#   (Niagara systems NS_BossWind_Rotor / NS_BossWind_Dust: claude_tools/build_wind_ns.py, a ProgrammaticToolset script)
#   'drone' BP_Drone (open L_Home first, not during Play): RotorBlur_FL/FR/BL/BR (Plane on each RotorPivot, M_FX_RotorBlur),
#           WindFx_FL/FR/BL/BR (NS_BossWind_Rotor on HoverRoot at each pivot, +Z = the drone's nose, Auto Activate off),
#           function WindFx(On), Event Tick end: Blur = MapRangeClamped(RotorBoost, 2.0, 2.5, 0, 1) -> the 4 discs
#   'arena' BP_BossArena (L_Home, not during Play): variables ARENA_VARS, component WindDust (NS_BossWind_Dust), function
#           CamFovUpdate(Dt) called in Event Tick after FollowLaserBeams, StartWind goes to (WindPosX, bunny Y, WindPosZ) at
#           Pitch WindTilt with the zoom on and turns the effects on when it arrives; WindSuccess / WindFail turn them off
# Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_boss_wind.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| BWD', Saved/ClaudeSurvey/wind/build_boss_wind.json
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| BWD ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['check'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
FX = '/Game/_Jelly/FX'
SRC_TEX = ROOT + 'Docs/UI_Source/Boss/textures/'
OUTJ = ROOT + 'Saved/ClaudeSurvey/wind/build_boss_wind.json'
BPD = '/Game/_Jelly/Blueprints/'
DRONE, DRONE_CLS = BPD + 'BP_Drone', BPD + 'BP_Drone.BP_Drone_C'
ARENA, ARENA_CLS = BPD + 'BP_BossArena', BPD + 'BP_BossArena.BP_BossArena_C'
TEXES = ['T_FX_WindStreak', 'T_FX_RotorBlur']
MATS = ['M_FX_WindStreak', 'M_FX_RotorBlur']
SYSTEMS = ['NS_BossWind_Rotor', 'NS_BossWind_Dust']
CORNERS = ['FL', 'FR', 'BL', 'BR']
DISC_UP, DISC_SCALE = 8.0, 0.66          # rotor blur disc: above the pivot (mesh units, the drone is scaled 2), Plane 100 x 0.66
BLUR_FROM, BLUR_FULL = '2.0', '2.5'         # RotorBoost where the discs start to show / are full (wind 2.5; intro 1.8, laser 1.5)
# BP_BossArena: wind spot (X, Z; Y = the bunny's), drone pitch while blowing, boss camera FOV while blowing / normally,
# CamFovSpeed = zoom blend per second (1.25 = in 0.8 s), WindFovOn = zoom wanted, FovBlend = 0 (normal) .. 1 (wind zoom)
ARENA_VARS = {'WindPosX': ('float', 51150.0), 'WindPosZ': ('float', 760.0), 'WindTilt': ('float', -45.0), 'WindCamFov': ('float', 70.0),
              'BossCamFov': ('float', 80.0), 'CamFovSpeed': ('float', 1.25), 'WindFovOn': ('bool', False), 'FovBlend': ('float', 0.0)}

# ---------------- materials (same helpers as build_boss_fx.py) ----------------
def material(path, blend, niagara):
    pkg, name = path.rsplit('/', 1)
    mat = unreal.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(name, pkg, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('material not made ' + path)
    MEL.delete_all_material_expressions(mat)
    for e in list(MEL.get_material_expressions(mat)):     # 12/06: parameter nodes survived delete_all on a re-run -> remove them too
        MEL.delete_material_expression(mat, e)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('blend_mode', blend)
    mat.set_editor_property('two_sided', True)
    if niagara:
        mat.set_editor_property('used_with_niagara_sprites', True)
    return mat
def mexp(mat, cls, x, y, **props):
    e = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e
def mmul(mat, a, apin, b, bpin, x, y):
    m = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, x, y)
    if not (MEL.connect_material_expressions(a, apin, m, 'A') and MEL.connect_material_expressions(b, bpin, m, 'B')):
        raise RuntimeError('multiply link failed at %d,%d' % (x, y))
    return m
def sampler_for(tex):
    cs = tex.get_editor_property('compression_settings'); srgb = tex.get_editor_property('srgb')
    TC = unreal.TextureCompressionSettings; ST = unreal.MaterialSamplerType
    if cs == TC.TC_GRAYSCALE:
        return ST.SAMPLERTYPE_GRAYSCALE if srgb else ST.SAMPLERTYPE_LINEAR_GRAYSCALE
    if cs == TC.TC_ALPHA:
        return ST.SAMPLERTYPE_ALPHA
    return ST.SAMPLERTYPE_COLOR if srgb else ST.SAMPLERTYPE_LINEAR_COLOR
def tex_sample(mat, path, x, y):
    t = unreal.load_asset(path)
    if t is None:
        raise RuntimeError('missing texture ' + path)
    e = mexp(mat, unreal.MaterialExpressionTextureSample, x, y, texture=t)
    e.set_editor_property('sampler_type', sampler_for(t))
    return e
def compile_errors(mat):
    try:
        return [str(x) for x in MEL.get_material_compile_errors(mat)] if hasattr(MEL, 'get_material_compile_errors') else 'n/a'
    except Exception as ex:
        return 'err ' + str(ex)[:80]
def finish_mat(mat, path):
    MEL.recompile_material(mat)
    L('material', path, 'saved', EAL.save_asset(path, only_if_is_dirty=False), 'errors', compile_errors(mat),
      'nodes', MEL.get_num_material_expressions(mat))

def step_tex():
    for name in TEXES:
        if not os.path.exists(SRC_TEX + name + '.png'):
            raise RuntimeError('missing ' + SRC_TEX + name + '.png (run Docs/UI_Source/Boss/tools/make_wind_tex.py)')
        t = unreal.AssetImportTask()
        t.filename = SRC_TEX + name + '.png'; t.destination_path = FX; t.destination_name = name
        t.automated = True; t.save = False; t.replace_existing = True
        AT.import_asset_tasks([t])
        tex = unreal.load_asset(FX + '/' + name)
        if tex is None:
            raise RuntimeError('import failed ' + name)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)   # keep the alpha
        tex.set_editor_property('srgb', True)
        tex.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
        L('tex', name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), EAL.save_asset(FX + '/' + name, only_if_is_dirty=False))

def step_mats():
    # wind streak (Niagara sprites): colour / strength from Particle Color
    p = FX + '/M_FX_WindStreak'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT, True)
    pc = mexp(mat, unreal.MaterialExpressionParticleColor, -1400, 0)
    rgb = mexp(mat, unreal.MaterialExpressionComponentMask, -1180, 0, r=True, g=True, b=True, a=False)
    MEL.connect_material_expressions(pc, '', rgb, '')
    ts = tex_sample(mat, FX + '/T_FX_WindStreak', -1400, 300)
    glow = mexp(mat, unreal.MaterialExpressionScalarParameter, -1000, 160, parameter_name='Glow', default_value=1.5)
    e1 = mmul(mat, ts, 'RGB', rgb, '', -900, 0)
    MEL.connect_material_property(mmul(mat, e1, '', glow, '', -600, 60), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(mmul(mat, ts, 'A', pc, 'A', -700, 300), '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)
    # rotor blur disc (static mesh plane on each rotor): Blur 0 = invisible, 1 = full
    p = FX + '/M_FX_RotorBlur'
    mat = material(p, unreal.BlendMode.BLEND_TRANSLUCENT, False)
    ts = tex_sample(mat, FX + '/T_FX_RotorBlur', -1400, 0)
    tint = mexp(mat, unreal.MaterialExpressionVectorParameter, -1400, 260, parameter_name='Tint',
                default_value=unreal.LinearColor(0.55, 0.55, 0.6, 1.0))
    bright = mexp(mat, unreal.MaterialExpressionScalarParameter, -1100, 360, parameter_name='Bright', default_value=0.45)
    blur = mexp(mat, unreal.MaterialExpressionScalarParameter, -1100, 500, parameter_name='Blur', default_value=0.0)
    alpha = mexp(mat, unreal.MaterialExpressionScalarParameter, -1100, 620, parameter_name='MaxAlpha', default_value=0.38)
    e1 = mmul(mat, ts, 'RGB', tint, 'RGB', -900, 0)
    MEL.connect_material_property(mmul(mat, e1, '', bright, '', -600, 60), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    o1 = mmul(mat, ts, 'A', blur, '', -800, 400)
    MEL.connect_material_property(mmul(mat, o1, '', alpha, '', -550, 450), '', unreal.MaterialProperty.MP_OPACITY)
    finish_mat(mat, p)


# ---------------- BP_Drone: rotor blur discs, wind streak effects, WindFx(On), disc strength on Tick ----------------
def _conn(n):
    return sum(len(p.list_connected_pins()) for p in n.list_all_pins())
def _title(n):
    return str(n.get_node_title()).replace(' ', '').replace('\n', '').lower()
def tagged(g):
    # the nodes an earlier 'drone' run added to the Event Tick (node comments cannot be set from Python, so find them by shape):
    # Set Scalar Parameter Value on Materials whose target is a RotorBlur getter + those getters + the Map Range Clamped
    # + its RotorBoost getter, and any unconnected RotorBlur / RotorBoost getter or Map Range Clamped left by a failed run
    out = {}
    for n in BT.find_nodes(g, ''):
        t = _title(n)
        if 'setscalarparametervalueonmaterials' in t:
            tg = [q.get_owning_node() for p in n.list_all_pins() if str(p.get_pin_name()) == 'self' for q in p.list_connected_pins()]
            if tg and 'rotorblur' in _title(tg[0]):
                out[n.get_path_name()] = n
                for p in n.list_all_pins():
                    for q in p.list_connected_pins():
                        m = q.get_owning_node()
                        if 'rotorblur' in _title(m) or 'maprangeclamped' in _title(m):
                            out[m.get_path_name()] = m
                            for p2 in m.list_all_pins():
                                for q2 in p2.list_connected_pins():
                                    if 'rotorboost' in _title(q2.get_owning_node()):
                                        out[q2.get_owning_node().get_path_name()] = q2.get_owning_node()
        elif _conn(n) == 0 and any(k in t for k in ('rotorblur', 'rotorboost', 'maprangeclamped')):
            out[n.get_path_name()] = n
    return list(out.values())
def tag(n):
    return n
def tnode(g, tid, x, y):
    return tag(node(g, tid, x, y))
def cget(g, name, x, y):
    # getter of a component / own variable made by its type id directly (find_node_types does not list just-added components)
    # (type ids drop the underscores: WindFx_FL -> Variables|Default|GetWindFxFL)
    n = BT.create_node(g, 'Variables|Default|Get' + name.replace('_', ''), IP(x, y))
    if n is None:
        raise RuntimeError('no getter for ' + name)
    return n
def gout(n):
    return pins(n, OUT)[0]
def node_errors(bp, graphs):
    errs, total = [], 0
    for gname in graphs:
        gg = graph_or_none(bp, gname)
        if gg is None:
            continue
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
def add_comp(bp, parent_handle, cls, name):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent_handle, new_class=cls, blueprint_context=bp))
    if not sds.rename_subobject(h, unreal.Text(name)):
        L('rename failed', name, fail)
    sub = subobjects(bp)
    if name not in sub:
        raise RuntimeError('component %s not made (%s); have %s' % (name, fail, sorted(sub.keys())))
    return sub
def step_drone():
    bp = unreal.load_asset(DRONE)
    sub = subobjects(bp)
    plane = unreal.load_asset('/Engine/BasicShapes/Plane')
    mat = unreal.load_asset(FX + '/M_FX_RotorBlur')
    ns = unreal.load_asset(FX + '/NS_BossWind_Rotor')
    if plane is None or mat is None or ns is None:
        raise RuntimeError('missing Plane / M_FX_RotorBlur / NS_BossWind_Rotor')
    for c in CORNERS:
        piv = sub.get('RotorPivot_' + c)
        if piv is None or 'HoverRoot' not in sub:
            raise RuntimeError('RotorPivot_%s or HoverRoot missing' % c)
        nm = 'RotorBlur_' + c
        if nm not in sub:
            sub = add_comp(bp, piv[0], unreal.StaticMeshComponent, nm)
        comp = sub[nm][1]
        comp.set_editor_property('static_mesh', plane)
        comp.set_editor_property('override_materials', [mat])
        comp.set_editor_property('relative_location', unreal.Vector(0.0, 0.0, DISC_UP))
        comp.set_editor_property('relative_rotation', unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        comp.set_editor_property('relative_scale3d', unreal.Vector(DISC_SCALE, DISC_SCALE, DISC_SCALE))
        comp.set_collision_profile_name('NoCollision')
        comp.set_editor_property('generate_overlap_events', False)
        comp.set_editor_property('cast_shadow', False)
        nm = 'WindFx_' + c
        if nm not in sub:
            sub = add_comp(bp, sub['HoverRoot'][0], unreal.NiagaraComponent, nm)
        comp = sub[nm][1]
        comp.set_editor_property('asset', ns)
        comp.set_editor_property('auto_activate', False)
        comp.set_editor_property('relative_location', piv[1].get_editor_property('relative_location'))
        # +Z of the effect = HoverRoot +Y = the drone's nose (HoverRoot is turned -90 in yaw), which points at the bunny at Pitch -45
        comp.set_editor_property('relative_rotation', unreal.Rotator(roll=90.0, pitch=0.0, yaw=0.0))
        comp.set_editor_property('relative_scale3d', unreal.Vector(1.0, 1.0, 1.0))
    BT.compile_blueprint(bp)
    L('components saved', EAL.save_asset(DRONE, only_if_is_dirty=False))   # node types of new components show up after a save
    refresh_types(bp)
    # function WindFx(On): On -> Activate (reset) the 4 effects, else Deactivate them (the streaks in the air finish their life)
    g = fgraph(bp, 'WindFx', True)
    fparam(g, 'On', 'bool')
    BT.compile_blueprint(bp)
    en = entry(g)
    br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 300, 0)
    link(en, 'then', br, 'execute'); link(en, 'On', br, 'Condition')
    pon, poff = (br, 'then'), (br, 'else')
    for i, c in enumerate(CORNERS):
        x = 650 + i * 520
        ga = cget(g, 'WindFx_' + c, x - 80, -260)
        act = node(g, find_tid(g, 'Activate', 'Activation|Activate'), x, -420)
        link(pon[0], pon[1], act, 'execute'); link(gout(ga), None, act, 'self'); setv(act, 'bReset', 'true')
        pon = (act, 'then')
        gd = cget(g, 'WindFx_' + c, x - 80, 420)
        de = node(g, find_tid(g, 'Deactivate', 'Activation|Deactivate'), x, 260)
        link(poff[0], poff[1], de, 'execute'); link(gout(gd), None, de, 'self')
        poff = (de, 'then')
    # Event Tick end: Blur = MapRangeClamped(RotorBoost, 2.0, 2.5, 0, 1) on the 4 discs (other attacks use RotorBoost <= 1.8 = no disc)
    eg = BT.get_graph(bp, 'EventGraph')
    gone = 0
    for n in tagged(eg):
        BT.delete_node(n); gone += 1
    tick = [n for n in BT.find_nodes(eg, '') if isinstance(n, unreal.K2Node_Event) and 'tick' in str(n.get_node_title()).lower()]
    if len(tick) != 1:
        raise RuntimeError('Event Tick not found once: %d' % len(tick))
    tail = exec_tail(tick[0])
    tx, ty = node_xy(tail)
    gb = tag(cget(eg, 'RotorBoost', tx + 300, ty + 260))
    mr = tnode(eg, find_tid(eg, 'MapRangeClamped', 'MapRangeClamped'), tx + 520, ty + 260)
    link(gout(gb), None, mr, 'Value'); setv(mr, 'InRangeA', BLUR_FROM); setv(mr, 'InRangeB', BLUR_FULL)
    setv(mr, 'OutRangeA', '0.0'); setv(mr, 'OutRangeB', '1.0')
    prev = tail
    for i, c in enumerate(CORNERS):
        x = tx + 420 + i * 420
        gc = tag(cget(eg, 'RotorBlur_' + c, x - 40, ty + 420))
        sp = tnode(eg, find_tid(eg, 'SetScalarParameterValueonMaterials', 'SetScalarParameterValueonMaterials'), x, ty)
        link(prev, 'then', sp, 'execute'); link(gout(gc), None, sp, 'self')
        setv(sp, 'ParameterName', 'Blur'); link(mr, 'ReturnValue', sp, 'ParameterValue')
        prev = sp
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, ['EventGraph', 'WindFx'])
    L('drone', 'removed old tick nodes', gone, 'nodes', total, 'errors', errs)
    if errs:
        raise RuntimeError('BP_Drone has node errors - not saved')
    L('drone saved', EAL.save_asset(DRONE, only_if_is_dirty=False))


# ---------------- BP_BossArena: wind spot / tilt / FOV, floor dust, effects on and off ----------------
DUST_WORLD = (50900.0, 0.0, 370.0)   # WindDust (absolute): behind the bunny on the floor; Y goes to the bunny's Y when it starts
def chain_of(g, ev_title):
    def fname(n):
        try:
            return str(n.get_editor_property('custom_function_name'))
        except Exception:
            return str(n.get_node_title()).split('\n')[0].strip()
    evs = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent) and fname(n) == ev_title]
    if len(evs) != 1:
        raise RuntimeError('custom event %s found %d times' % (ev_title, len(evs)))
    return evs[0], owned_nodes(evs[0])
def find_in(nodes, title, pin_val=None):
    out = []
    for n in nodes:
        if _title(n) != title.lower():
            continue
        if pin_val is not None:
            try:
                if str(pin(n, pin_val[0]).get_pin_value()).lower() != pin_val[1]:
                    continue
            except RuntimeError:
                continue
        out.append(n)
    if len(out) != 1:
        raise RuntimeError('%s %s found %d times' % (title, pin_val, len(out)))
    return out[0]
def V(g, name, x, y):
    return gout(cget(g, name, x, y))
def cset(g, var, x, y):
    n = BT.create_node(g, 'Variables|Default|Set' + var.replace('_', ''), IP(x, y))
    if n is None:
        raise RuntimeError('no setter for ' + var)
    return n
def own_set(g, var, x, y, lit):
    n = cset(g, var, x, y)
    setv(n, var, lit)
    return n
def fx_on_chain(g, src, x, y, on):
    # src ▷ Drone.WindFx(On) ▷ (on: WindDust to the bunny's Y, Activate reset | off: WindDust Deactivate) ▷ (off: Set WindFovOn false)
    wf = node(g, 'Class|BPDrone|WindFx', x, y)
    link(src, None, wf, 'execute'); link(V(g, 'Drone', x - 60, y + 220), None, wf, 'self'); setv(wf, 'On', 'true' if on else 'false')
    dust = V(g, 'WindDust', x + 300, y + 260)
    if on:
        bl = node(g, find_tid(g, 'GetActorLocation', 'GetActorLocation'), x + 320, y + 400)
        link(V(g, 'Bunny', x + 120, y + 420), None, bl, 'self')
        bb = node(g, find_tid(g, 'BreakVector', 'Math|Vector|BreakVector'), x + 560, y + 400)
        link(bl, 'ReturnValue', bb, 'InVec')
        mv = node(g, find_tid(g, 'MakeVector', 'Math|Vector|MakeVector'), x + 800, y + 360)
        setv(mv, 'X', DUST_WORLD[0]); link(bb, 'Y', mv, 'Y'); setv(mv, 'Z', DUST_WORLD[2])
        sw = node(g, find_tid(g, 'SetWorldLocation', 'Transformation|SetWorldLocation'), x + 320, y)
        link(wf, 'then', sw, 'execute'); link(dust, None, sw, 'self'); link(mv, 'ReturnValue', sw, 'NewLocation')
        ac = node(g, find_tid(g, 'Activate', 'Activation|Activate'), x + 640, y)
        link(sw, 'then', ac, 'execute'); link(dust, None, ac, 'self'); setv(ac, 'bReset', 'true')
        return [pin(ac, 'then', True)]
    de = node(g, find_tid(g, 'Deactivate', 'Activation|Deactivate'), x + 320, y)
    link(wf, 'then', de, 'execute'); link(dust, None, de, 'self')
    sf = own_set(g, 'WindFovOn', x + 600, y, 'false')
    link(de, 'then', sf, 'execute')
    return [pin(sf, 'then', True)]
def has_windfx(nodes):
    return any(_title(n) == 'windfx' for n in nodes)
def step_arena():
    bp = unreal.load_asset(ARENA)
    # variables + CDO defaults
    have = var_names(bp)
    for v, (kind, _d) in ARENA_VARS.items():
        if v not in have:
            BT.add_variable(bp, v, kind, None, None)
    BT.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA_CLS))
    for v, (_k, d) in ARENA_VARS.items():
        cdo.set_editor_property(v, d)
    # component WindDust (absolute location / rotation: blows toward world -X = toward the boss camera)
    sub = subobjects(bp)
    if 'WindDust' not in sub:
        sub = add_comp(bp, sub['DefaultSceneRoot'][0], unreal.NiagaraComponent, 'WindDust')
    comp = sub['WindDust'][1]
    comp.set_editor_property('asset', unreal.load_asset(FX + '/NS_BossWind_Dust'))
    comp.set_editor_property('auto_activate', False)
    try:
        comp.set_editor_property('absolute_location', True)
        comp.set_editor_property('absolute_rotation', True)
    except Exception:
        comp.set_absolute(True, True, False)
    comp.set_editor_property('relative_location', unreal.Vector(*DUST_WORLD))
    comp.set_editor_property('relative_rotation', unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    BT.compile_blueprint(bp)
    L('arena components saved', EAL.save_asset(ARENA, only_if_is_dirty=False))
    refresh_types(bp)
    # function CamFovUpdate(Dt): while the wind zooms (or is still zooming back) blend 0..1 at CamFovSpeed per second and set
    # BossCam's camera FOV = FInterpEaseInOut(BossCamFov, WindCamFov, blend, 2). Writes nothing when not needed (blend 0, no wind).
    g = fgraph(bp, 'CamFovUpdate', True)
    fparam(g, 'Dt', 'float')
    BT.compile_blueprint(bp)
    en = entry(g)
    pos = op(g, 'Greater(>)', V(g, 'FovBlend', 40, 300), None, 200, 260, '0.0')
    cond = bool_or(g, V(g, 'WindFovOn', 200, 160), pos, 420, 200)
    br = branch(g, en, 'then', cond, 600, 0)
    tf = node(g, find_any(g, [('ToFloat(Boolean)', 'ToFloat(Boolean)'), ('Conv_BoolToFloat', None)]), 700, 300)
    link(V(g, 'WindFovOn', 560, 320), None, tf, str(pins(tf, IN)[0].get_pin_name()))
    ic = node(g, find_tid(g, 'FInterpTo', 'Constant'), 950, 260)
    link(V(g, 'FovBlend', 760, 220), None, ic, 'Current'); link(tf, 'ReturnValue', ic, 'Target')
    link(pin(en, 'Dt', True), None, ic, 'DeltaTime'); link(V(g, 'CamFovSpeed', 760, 420), None, ic, 'InterpSpeed')
    sb = cset(g, 'FovBlend', 950, 0)
    link(br, 'then', sb, 'execute'); link(ic, 'ReturnValue', sb, 'FovBlend')
    cam = V(g, 'BossCam', 1150, 300)
    vb, ok, _no = valid_branch(g, sb, 'then', cam, 1250, 0)
    cc = node(g, find_tid(g, 'GetCameraComponent', 'GetCameraComponent'), 1450, 300)
    link(cam, None, cc, 'self')
    ez = node(g, find_tid(g, 'FInterpEase', 'FInterpEase'), 1700, 360)
    link(V(g, 'BossCamFov', 1500, 460), None, ez, 'A'); link(V(g, 'WindCamFov', 1500, 540), None, ez, 'B')
    link(V(g, 'FovBlend', 1500, 620), None, ez, 'Alpha'); setv(ez, 'Exponent', '2.0')
    sf = node(g, find_tid(g, 'SetFieldOfView', 'SetFieldOfView'), 1950, 0)
    link(vb, ok, sf, 'execute'); link(pins(cc, OUT)[0], None, sf, 'self'); link(ez, 'ReturnValue', sf, 'InFieldOfView')
    eg = BT.get_graph(bp, 'EventGraph')
    # Event Tick: FollowLaserBeams ▷ CamFovUpdate(Dt) ▷ Branch(WindOn)
    tick = [n for n in BT.find_nodes(eg, '') if isinstance(n, unreal.K2Node_Event) and 'tick' in _title(n)]
    if len(tick) != 1:
        raise RuntimeError('Event Tick found %d times' % len(tick))
    tchain = owned_nodes(tick[0])
    if any(_title(n) == 'camfovupdate' for n in tchain):
        L('tick already calls CamFovUpdate')
    else:
        fl = find_in(tchain, 'FollowLaserBeams')
        x, y = node_xy(fl)
        def b_tick(src):
            c = node(eg, 'CallFunction|CamFovUpdate', x + 150, y + 220)
            link(src, None, c, 'execute'); link(pin(tick[0], 'DeltaSeconds', True), None, c, 'Dt')
            return [pin(c, 'then', True)]
        insert_after(eg, fl, 'then', b_tick)
    # StartWind: ... ▷ Set WindFovOn true ▷ Move Component To (WindPosX, bunny Y, WindPosZ / Pitch WindTilt, Yaw 180) ▷ Set WindOn true
    #            ▷ Drone.WindFx(true) ▷ WindDust to the bunny's Y ▷ WindDust Activate ▷ (camera shake ... as before)
    ev, ch = chain_of(eg, 'StartWind')
    mv = find_in(ch, 'MoveComponentTo')
    loc = [q.get_owning_node() for q in pin(mv, 'TargetRelativeLocation').list_connected_pins()]
    rot = [q.get_owning_node() for q in pin(mv, 'TargetRelativeRotation').list_connected_pins()]
    if len(loc) != 1 or len(rot) != 1 or 'makevector' not in _title(loc[0]) or 'makerotator' not in _title(rot[0]):
        raise RuntimeError('StartWind Move Component To inputs not MakeVector / MakeRotator: %s %s' % ([_title(n) for n in loc], [_title(n) for n in rot]))
    for p_, other in ((pin(loc[0], 'ReturnValue', True), mv), (pin(rot[0], 'ReturnValue', True), mv)):
        if len(p_.list_connected_pins()) != 1:
            raise RuntimeError('MakeVector / MakeRotator of StartWind is shared - not changing it')
    mx, my = node_xy(mv)
    for pn, var, nd in (('X', 'WindPosX', loc[0]), ('Z', 'WindPosZ', loc[0]), ('Pitch', 'WindTilt', rot[0])):
        pp = pin(nd, pn)
        if not pp.list_connected_pins():
            link(V(eg, var, mx - 520, my + 300 + 80 * ['X', 'Z', 'Pitch'].index(pn)), None, pp, None)
    if has_windfx(ch):
        L('StartWind already has WindFx')
    else:
        def b_fov(prev):
            sf = own_set(eg, 'WindFovOn', mx - 280, my - 220, 'true')
            for q in prev:
                link(q, None, sf, 'execute')
            return [pin(sf, 'then', True)]
        mv_in = [p for p in pins(mv, IN) if is_exec(p) and p.list_connected_pins()]
        if len(mv_in) != 1:
            raise RuntimeError('Move Component To: %d connected exec inputs' % len(mv_in))
        insert_before(eg, mv, b_fov, str(mv_in[0].get_pin_name()))
        won = find_in(ch, 'SetWindOn', ('WindOn', 'true'))
        wx, wy = node_xy(won)
        insert_after(eg, won, 'then', lambda src: fx_on_chain(eg, src, wx + 100, wy + 300, True))
    # WindSuccess / WindFail: Set WindOn false ▷ Drone.WindFx(false) ▷ WindDust Deactivate ▷ Set WindFovOn false ▷ (as before:
    # WindFail's IsDead branch comes after, so a game over also turns the effects and the zoom off)
    for evn in ('WindSuccess', 'WindFail'):
        ev, ch = chain_of(eg, evn)
        if has_windfx(ch):
            L(evn, 'already has WindFx'); continue
        woff = find_in(ch, 'SetWindOn', ('WindOn', 'false'))
        wx, wy = node_xy(woff)
        insert_after(eg, woff, 'then', lambda src: fx_on_chain(eg, src, wx + 100, wy + 300, False))
    BT.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA_CLS))
    for v, (_k, d) in ARENA_VARS.items():
        cdo.set_editor_property(v, d)
    total, errs = node_errors(bp, ['EventGraph', 'CamFovUpdate'])
    L('arena nodes', total, 'errors', errs)
    if errs:
        raise RuntimeError('BP_BossArena has node errors - not saved')
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA_CLS))
    L('arena defaults', [(v, str(cdo.get_editor_property(v))) for v in ARENA_VARS])
    L('arena saved', EAL.save_asset(ARENA, only_if_is_dirty=False))
def insert_after(g, n, pname, build):
    # n.pname ▷ (build(pin) -> tail pins) ▷ what n.pname ran before (build_voice.py)
    p = pin(n, pname, True)
    nxt = list(p.list_connected_pins())
    for q in nxt:
        p.break_single_pin_link(q)
    tails = build(p)
    for t in tails:
        for q in nxt:
            link(t, None, q, None)
def insert_before(g, n, build, pname='execute'):
    pi = pin(n, pname)
    prev = list(pi.list_connected_pins())
    for q in prev:
        q.break_single_pin_link(pi)
    tails = build(prev)
    for t in tails:
        link(t, None, pi, None)

# ---------------- read-only check ----------------
def subobjects(bp):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    out = {}
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        d = lib.get_data(h)
        out[str(lib.get_variable_name(d))] = (h, lib.get_object(d))
    return out
def graph_or_none(bp, name):
    try:
        return BT.get_graph(bp, name)
    except Exception:
        return None
def step_check():
    out = {}
    for n in TEXES + MATS + SYSTEMS:
        out[n] = 'ok' if EAL.does_asset_exist(FX + '/' + n) else 'MISSING'
    for n in MATS:
        if out[n] == 'ok':
            out[n + ' errors'] = compile_errors(unreal.load_asset(FX + '/' + n))
    d = unreal.load_asset(DRONE)
    sub = subobjects(d)
    for c in CORNERS:
        for nm in ('RotorBlur_' + c, 'WindFx_' + c):
            if nm not in sub:
                out[nm] = 'MISSING'
                continue
            comp = sub[nm][1]
            parent = comp.get_attach_parent()
            info = [comp.get_class().get_name(), str(comp.get_editor_property('relative_location')),
                    str(comp.get_editor_property('relative_rotation')), str(comp.get_editor_property('relative_scale3d'))]
            if isinstance(comp, unreal.NiagaraComponent):
                a = comp.get_asset()
                info += ['asset', a.get_name() if a else None, 'auto', comp.get_editor_property('auto_activate')]
            else:
                sm = comp.get_editor_property('static_mesh')
                info += ['mesh', sm.get_name() if sm else None, 'mats', [m.get_name() for m in comp.get_editor_property('override_materials') if m],
                         str(comp.get_collision_profile_name())]
            out[nm] = info
    g = graph_or_none(d, 'WindFx')
    out['BP_Drone.WindFx'] = 'MISSING' if g is None else len(list(BT.find_nodes(g, '')))
    a = unreal.load_asset(ARENA)
    have = var_names(a)
    cdo = unreal.get_default_object(unreal.load_class(None, ARENA_CLS))
    for v in ARENA_VARS:
        out['arena.' + v] = str(cdo.get_editor_property(v)) if v in have else 'MISSING'
    sub = subobjects(a)
    if 'WindDust' in sub:
        comp = sub['WindDust'][1]
        asset = comp.get_asset()
        out['WindDust'] = [str(comp.get_editor_property('relative_location')), str(comp.get_editor_property('relative_rotation')),
                           'asset', asset.get_name() if asset else None, 'auto', comp.get_editor_property('auto_activate')]
    else:
        out['WindDust'] = 'MISSING'
    g = graph_or_none(a, 'CamFovUpdate')
    out['BP_BossArena.CamFovUpdate'] = 'MISSING' if g is None else len(list(BT.find_nodes(g, '')))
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
