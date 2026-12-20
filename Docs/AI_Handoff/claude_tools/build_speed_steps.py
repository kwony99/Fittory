# build_speed_steps.py - main run speed in 3 steps + speed lines only then + the bunny's run anim follows the speed
# (12/09, HANDOFF 48, plan Docs/AI_Handoff/plans/2026-12-09-speed-steps-plan.md). Editor, NOT in Play. L_MainStage may be open
# (never saved; 'sync' fixes its instances in memory). Uses bp_build_helpers.py. Log 'CLAUDE| SPS'.
#   py P={'steps':[...]}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_speed_steps.py',encoding='utf-8').read())
#  'bunny' BP_Bunny: var RunAnimRate (1.0, instance editable); PlayRun = StopWarmupAnim > Play Animation (A_Run_V3) > Set Play Rate (RunAnimRate)
#  'vars'  BP_GameManager: SpeedStepX / SpeedStepSpeed / SpeedStepFOV (float[]), SpeedStepLines (string[]), SpeedStep (int), StepT,
#          StepFromSpeed, StepFromFOV, StepRampTime, BurstTime, BurstFOV, RunAnimGain, SpeedBurst, StepLineTime (float), StepSound
#          (SoundBase) - all instance editable; function StartSpeedStep(NewStep int)
#  'stage' UpdateStageSpeed: Snd_BgmRunB > Branch(N > SpeedStep, N = how many SpeedStepX the player passed) -True> StartSpeedStep(N)
#          > Set StepT (+ world delta) > Set SpeedBurst (SpeedStep > 0 and StepT < BurstTime) > Set MainRunSpeed (Lerp(StepFromSpeed,
#          SpeedStepSpeed[SpeedStep], e)) > (LeapDistance, SpeedAlpha as before) > Set CamBaseFOV (Lerp(StepFromFOV, SpeedStepFOV[SpeedStep], e)
#          + BurstFOV x sin(pi x clamp(StepT / BurstTime)) x SpeedBurst) > player / bunny RunSpeed branches as before > (bunny true end)
#          Set RunAnimRate (bunny) > Branch(SpeedStep > 0 and StepT < StepRampTime + 0.2) > Set Play Rate (bunny mesh) > foot pitch
#          e = smoothstep(clamp(StepT / StepRampTime)) when SpeedStep > 0, else 1
#  'lines' UpdateSpeedLines: MapRangeClamped Value <- SpeedBurst (was SpeedAlpha)
#  'save'  compile both (0 errors) + save (P['save'] = [GM] for values only);  'sync' the open level's GameManager / Bunny = class defaults;  'check' read only
import unreal, traceback, json, math
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
from editor_toolset.toolsets.blueprint import _BlueprintCache
def L(*a):
    unreal.log('CLAUDE| SPS ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['bunny', 'vars', 'stage', 'lines', 'save', 'sync', 'check'])
GM = '/Game/_Jelly/Blueprints/BP_GameManager'
GM_CLS = GM + '.BP_GameManager_C'
BUN = '/Game/_Jelly/Blueprints/BP_Bunny'
BUN_CLS = BUN + '.BP_Bunny_C'
SOUND = '/Game/_Jelly/Sound/BOSS/BOSS_WindMode_loop'
VALS = {   # design 2026-12-09-speed-steps-design.md
    'SpeedStepX': [7080.0, 19930.0, 37890.0], 'SpeedStepSpeed': [300.0, 400.0, 500.0, 600.0], 'SpeedStepFOV': [70.0, 74.0, 78.0, 82.0],
    'SpeedStepLines': ['빨라진다! 속도 올린다!', '더 빨라진다! 호흡 유지하자!', '마지막 스퍼트! 최고 속도야!'],   # 12/09 17:00 '꽉 잡아' -> '호흡 유지하자' (user)
    'SpeedStep': 0, 'StepT': 0.0, 'StepFromSpeed': 300.0, 'StepFromFOV': 70.0, 'StepRampTime': 1.2, 'BurstTime': 1.6, 'BurstFOV': 5.0,
    'RunAnimGain': 0.3, 'SpeedBurst': 0.0, 'StepLineTime': 2.2}
VALS.update(P.get('vals', {}))
SND_VOL, SND_FADE, SND_STOP = 0.7, 1.8, 1.9
RES = {}
TID = {'Branch': 'Utilities|FlowControl|Branch', 'Add': 'Utilities|Operators|Add', 'Sub': 'Utilities|Operators|Subtract',
       'Mul': 'Utilities|Operators|Multiply', 'Div': 'Utilities|Operators|Divide', 'Gt': 'Utilities|Operators|Greater(>)',
       'Ge': 'Utilities|Operators|GreaterEqual(>=)', 'Lt': 'Utilities|Operators|Less(<)', 'And': 'Math|Boolean|ANDBoolean',
       'Sin': 'Math|Trig|Sin(Radians)', 'SelF': 'Math|Float|SelectFloat', 'Clamp': 'Math|Float|Clamp(Float)', 'ArrGet': 'Utilities|Array|Get(acopy)',
       'ALoc': 'Transformation|GetActorLocation', 'BreakVec': 'Math|Vector|BreakVector', 'SetRate': 'Components|Animation|SetPlayRate',
       'Say': 'Class|BPBunny|Say', 'BMesh': 'Class|BPBunny|GetSkeletalMesh', 'BFoot': 'Class|BPBunny|GetFootAudio',
       'BRate': 'Class|BPBunny|SetRunAnimRate', 'PMain': 'Class|BPPlayer|GetMainRunSpeed'}
def T(g, key, x, y):
    if key in TID:
        return node(g, TID[key], x, y)
    raise RuntimeError('no TID ' + key)
def TF(g, filt, must, x, y, ctx=None):
    return node(g, find_tid(g, filt, must, ctx=ctx), x, y)
def dpin(n):
    for p in pins(n, OUT):
        if not is_exec(p):
            return p
    raise RuntimeError('no data out on ' + str(n.get_node_title()))
def put(n, pname, v):
    if isinstance(v, unreal.BlueprintGraphPin):
        link(v, None, n, pname)
    elif v is not None:
        setv(n, pname, v)
def EX(a, b, apin=None, bpin=None):
    pa = pin(a, apin, True) if apin else exec_pin(a, True)
    pb = pin(b, bpin) if bpin else exec_pin(b)
    if not pa.try_create_connection(pb):
        raise RuntimeError('exec link failed %s.%s -> %s.%s' % (a.get_node_title(), pa.get_pin_name(), b.get_node_title(), pb.get_pin_name()))
    return b
def GV(g, var, x, y):
    return dpin(get_self(g, var, x, y))
def SETV(g, prev, var, val, x, y, apin=None):
    n = set_self(g, var, x, y)
    EX(prev, n, apin)
    put(n, var, val)
    return n
def OP(g, kind, a, b, x, y):
    # promotable operators: link the pin side first (it sets the type), then the literal side
    n = T(g, kind, x, y)
    order = [('A', a), ('B', b)]
    order.sort(key=lambda t: 0 if isinstance(t[1], unreal.BlueprintGraphPin) else 1)
    for nm, v in order:
        put(n, nm, v)
    return pin(n, 'ReturnValue', True)
def AG(g, arr, idx, x, y):
    n = T(g, 'ArrGet', x, y)
    link(GV(g, arr, x - 220, y), None, n, 'Array')
    put(n, 'Dimension 1', idx)
    return opin(n, 'Output')
def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '')
def vtitle(n):
    t = title(n) if n is not None else ''
    return t[3:] if t.startswith('Get') and len(t) > 3 and t[3].isupper() else t
def src(p):
    ps = list(p.list_connected_pins())
    return ps[0] if ps else None
def self_src(n):
    try:
        s = src(pin(n, 'self'))
    except RuntimeError:
        return ''
    return vtitle(s.get_owning_node()) if s is not None else ''
def acall(g, what, x, y):
    # AudioComponent function: its type id is shared with SynthComponent, so give the declaring class (build_sound.py 11/28)
    n = BT.create_node(g, 'Audio|Components|Audio|' + what, IP(x, y), unreal.AudioComponent.static_class())
    if n is None:
        raise RuntimeError('create_node failed AudioComponent.' + what)
    sp_ = [p for p in n.list_all_pins() if str(p.get_pin_name()) == 'self']
    if not sp_ or 'Audio Component' not in str(sp_[0].get_pin_type_display_string()):
        raise RuntimeError('%s target is %s' % (what, sp_[0].get_pin_type_display_string() if sp_ else None))
    return n
def drop_dead(g):
    # pure nodes (no exec pins) whose outputs feed nothing, repeated
    total = 0
    for _ in range(20):
        dead = [n for n in BT.find_nodes(g, '') if not has_exec(n) and not isinstance(n, (unreal.K2Node_FunctionEntry, unreal.K2Node_FunctionResult))
                and all(not p.list_connected_pins() for p in pins(n, OUT))]
        if not dead:
            break
        for n in dead:
            BT.delete_node(n); total += 1
    return total

# ---------------- bunny ----------------
def step_bunny():
    bp = unreal.load_asset(BUN)
    ensure_var(bp, 'RunAnimRate', 'float', editable=True)
    BT.compile_blueprint(bp); _BlueprintCache.invalidate(bp)
    unreal.get_default_object(unreal.load_class(None, BUN_CLS)).set_editor_property('RunAnimRate', 1.0)
    g = BT.get_graph(bp, 'EventGraph')
    ev = [n for n in BT.find_nodes(g, 'PlayRun') if isinstance(n, unreal.K2Node_CustomEvent)]
    if not ev:
        raise RuntimeError('PlayRun event not found')
    tail = exec_tail(ev[0])
    if title(tail).startswith('SetPlayRate'):
        L('bunny PlayRun already sets the rate'); return
    if not title(tail).startswith('PlayAnimation'):
        raise RuntimeError('PlayRun ends with ' + title(tail))
    mesh = src(pin(tail, 'self'))
    x0, y0 = node_xy(tail)
    sr = T(g, 'SetRate', x0 + 360, y0)
    EX(tail, sr)
    link(mesh, None, sr, 'self')
    link(GV(g, 'RunAnimRate', x0 + 140, y0 + 220), None, sr, 'Rate')
    L('bunny PlayRun > Set Play Rate (RunAnimRate)')

# ---------------- vars ----------------
def step_vars():
    bp = unreal.load_asset(GM)
    for nm in ('SpeedStepX', 'SpeedStepSpeed', 'SpeedStepFOV'):
        ensure_var(bp, nm, 'float', array=True, editable=True)
    ensure_var(bp, 'SpeedStepLines', 'string', array=True, editable=True)
    ensure_var(bp, 'SpeedStep', 'int', editable=True)
    for nm in ('StepT', 'StepFromSpeed', 'StepFromFOV', 'StepRampTime', 'BurstTime', 'BurstFOV', 'RunAnimGain', 'SpeedBurst', 'StepLineTime'):
        ensure_var(bp, nm, 'float', editable=True)
    ensure_var(bp, 'StepSound', 'obj', cls=unreal.SoundBase, editable=True)
    BT.compile_blueprint(bp); _BlueprintCache.invalidate(bp)
    # function StartSpeedStep(NewStep)
    g = fgraph(bp, 'StartSpeedStep', True)
    fparam(g, 'NewStep', 'int')
    BT.compile_blueprint(bp); _BlueprintCache.invalidate(bp)
    g = BT.get_graph(bp, 'StartSpeedStep')
    en = entry(g); newstep = pin(en, 'NewStep', True)
    pr = get_self(g, 'PlayerRef', 0, 260)
    pm = T(g, 'PMain', 200, 260); link(dpin(pr), None, pm, 'self')
    n1 = SETV(g, en, 'StepFromSpeed', dpin(pm), 420, 0)
    n2 = SETV(g, n1, 'StepFromFOV', AG(g, 'SpeedStepFOV', GV(g, 'SpeedStep', 500, 420), 760, 300), 880, 0)
    n3 = SETV(g, n2, 'SpeedStep', newstep, 1300, 0)
    n4 = SETV(g, n3, 'StepT', '0.0', 1700, 0)
    jr = GV(g, 'JellyRef', 1900, 300)
    vb, von, voff = valid_branch(g, n4, 'then', jr, 2100, 0)
    sy = T(g, 'Say', 2500, 0); EX(vb, sy, von)
    link(GV(g, 'JellyRef', 2300, 260), None, sy, 'self')
    idx = OP(g, 'Sub', newstep, '1', 2200, 420)
    link(AG(g, 'SpeedStepLines', idx, 2380, 420), None, sy, 'Line')
    link(GV(g, 'StepLineTime', 2300, 560), None, sy, 'Duration')
    sp = TF(g, 'SpawnSound2D', 'SpawnSound2D', 2900, 0); EX(sy, sp); EX(vb, sp, voff)
    link(GV(g, 'StepSound', 2700, 260), None, sp, 'Sound'); setv(sp, 'VolumeMultiplier', str(SND_VOL))
    ac = pin(sp, 'ReturnValue', True)
    vb2, von2, voff2 = valid_branch(g, sp, 'then', ac, 3300, 0)
    adj = acall(g, 'AdjustVolume', 3700, 0); EX(vb2, adj, von2); link(ac, None, adj, 'self')
    setv(adj, 'AdjustVolumeDuration', str(SND_FADE)); setv(adj, 'AdjustVolumeLevel', '0.0')
    sd = acall(g, 'StopDelayed', 4100, 0); EX(adj, sd); link(ac, None, sd, 'self'); setv(sd, 'DelayTime', str(SND_STOP))
    BT.compile_blueprint(bp); _BlueprintCache.invalidate(bp)
    set_cdo()
    L('vars + StartSpeedStep', len(list(BT.find_nodes(g, ''))), 'nodes')
def set_cdo():
    cdo = unreal.get_default_object(unreal.load_class(None, GM_CLS))
    for k, v in VALS.items():
        cdo.set_editor_property(k, v)
    cdo.set_editor_property('StepSound', unreal.load_asset(SOUND))

# ---------------- stage ----------------
def step_stage():
    bp = unreal.load_asset(GM)
    g = BT.get_graph(bp, 'UpdateStageSpeed')
    nodes = list(BT.find_nodes(g, ''))
    if [n for n in nodes if title(n).startswith('StartSpeedStep')]:
        L('stage already built - skipped'); return
    bg = [n for n in nodes if title(n).startswith('Snd_BgmRunB')][0]
    smr = [n for n in nodes if title(n) == 'SetMainRunSpeed'][0]
    sfov = [n for n in nodes if title(n) == 'SetCamBaseFOV'][0]
    sbr = [n for n in nodes if title(n) == 'SetRunSpeed' and self_src(n) == 'JellyRef'][0]
    x0, y0 = node_xy(bg)
    Y = y0 - 3000
    # (1) step check + StepT + SpeedBurst between Snd_BgmRunB and Set MainRunSpeed
    pin(bg, 'then', True).break_single_pin_link(pin(smr, 'execute'))
    pr = GV(g, 'PlayerRef', x0, Y + 400)
    al = T(g, 'ALoc', x0 + 200, Y + 400); link(pr, None, al, 'self')
    bv = T(g, 'BreakVec', x0 + 420, Y + 400); link(pin(al, 'ReturnValue', True), None, bv, 'InVec')
    px = pin(bv, 'X', True)
    cnt = None
    for k in range(3):
        ge = OP(g, 'Ge', px, AG(g, 'SpeedStepX', str(k), x0 + 640, Y + 600 + 160 * k), x0 + 900, Y + 600 + 160 * k)
        ci = node(g, find_any(g, [('ToInteger(Boolean)', 'ToInteger(Boolean)'), ('ToInteger', 'Boolean')]), x0 + 1080, Y + 600 + 160 * k)
        link(ge, None, ci, 'InBool')
        cnt = dpin(ci) if cnt is None else OP(g, 'Add', cnt, dpin(ci), x0 + 1260 + 60 * k, Y + 700 + 80 * k)
    br = T(g, 'Branch', x0 + 1500, Y); EX(bg, br)
    link(OP(g, 'Gt', cnt, GV(g, 'SpeedStep', x0 + 1300, Y + 1100), x0 + 1450, Y + 1000), None, br, 'Condition')
    call = node(g, 'CallFunction|StartSpeedStep', x0 + 1800, Y - 200)
    EX(br, call, 'then'); link(cnt, None, call, 'NewStep')
    wd = TF(g, 'GetWorldDeltaSeconds', 'GetWorldDeltaSeconds', x0 + 1900, Y + 300)
    st = SETV(g, call, 'StepT', OP(g, 'Add', GV(g, 'StepT', x0 + 1900, Y + 200), dpin(wd), x0 + 2100, Y + 250), x0 + 2300, Y)
    EX(br, st, 'else')
    stepped = OP(g, 'Gt', GV(g, 'SpeedStep', x0 + 2300, Y + 500), '0', x0 + 2500, Y + 500)
    inburst = OP(g, 'Lt', GV(g, 'StepT', x0 + 2300, Y + 620), GV(g, 'BurstTime', x0 + 2300, Y + 700), x0 + 2500, Y + 640)
    bon = OP(g, 'And', stepped, inburst, x0 + 2700, Y + 560)
    sel = T(g, 'SelF', x0 + 2900, Y + 400); setv(sel, 'A', '1.0'); setv(sel, 'B', '0.0'); link(bon, None, sel, 'bPickA')
    sb = SETV(g, st, 'SpeedBurst', pin(sel, 'ReturnValue', True), x0 + 3100, Y)
    EX(sb, smr)
    # (2) e = smoothstep(clamp(StepT / StepRampTime)) if SpeedStep > 0 else 1
    a = T(g, 'Clamp', x0 + 2700, Y + 900); link(OP(g, 'Div', GV(g, 'StepT', x0 + 2300, Y + 900), GV(g, 'StepRampTime', x0 + 2300, Y + 980), x0 + 2500, Y + 920), None, a, 'Value')
    setv(a, 'Min', '0.0'); setv(a, 'Max', '1.0'); av = pin(a, 'ReturnValue', True)
    three = OP(g, 'Sub', '3.0', OP(g, 'Mul', av, '2.0', x0 + 2900, Y + 1000), x0 + 3100, Y + 1000)
    e = OP(g, 'Mul', OP(g, 'Mul', av, av, x0 + 2900, Y + 880), three, x0 + 3300, Y + 920)
    ese = T(g, 'SelF', x0 + 3500, Y + 900); link(e, None, ese, 'A'); setv(ese, 'B', '1.0'); link(stepped, None, ese, 'bPickA')
    eef = pin(ese, 'ReturnValue', True)
    # (3) MainRunSpeed = Lerp(StepFromSpeed, SpeedStepSpeed[SpeedStep], e)
    old = src(pin(smr, 'MainRunSpeed'))
    if old is not None:
        pin(smr, 'MainRunSpeed').break_single_pin_link(old)
    lp = TF(g, 'Lerp', 'Math|Float|Lerp', x0 + 3700, Y + 1300)
    link(GV(g, 'StepFromSpeed', x0 + 3400, Y + 1250), None, lp, 'A')
    link(AG(g, 'SpeedStepSpeed', GV(g, 'SpeedStep', x0 + 3200, Y + 1420), x0 + 3500, Y + 1350), None, lp, 'B')
    link(eef, None, lp, 'Alpha')
    link(pin(lp, 'ReturnValue', True), None, smr, 'MainRunSpeed')
    # (4) CamBaseFOV = Lerp(StepFromFOV, SpeedStepFOV[SpeedStep], e) + BurstFOV x sin(pi x clamp(StepT / BurstTime)) x SpeedBurst
    old = src(pin(sfov, 'CamBaseFOV'))
    if old is not None:
        pin(sfov, 'CamBaseFOV').break_single_pin_link(old)
    xf, yf = node_xy(sfov)
    lf = TF(g, 'Lerp', 'Math|Float|Lerp', xf - 600, yf + 400)
    link(GV(g, 'StepFromFOV', xf - 900, yf + 350), None, lf, 'A')
    link(AG(g, 'SpeedStepFOV', GV(g, 'SpeedStep', xf - 1100, yf + 520), xf - 850, yf + 450), None, lf, 'B')
    link(eef, None, lf, 'Alpha')
    cb = T(g, 'Clamp', xf - 900, yf + 700); link(OP(g, 'Div', GV(g, 'StepT', xf - 1300, yf + 700), GV(g, 'BurstTime', xf - 1300, yf + 780), xf - 1100, yf + 720), None, cb, 'Value')
    setv(cb, 'Min', '0.0'); setv(cb, 'Max', '1.0')
    sn = T(g, 'Sin', xf - 500, yf + 700); link(OP(g, 'Mul', pin(cb, 'ReturnValue', True), str(math.pi), xf - 700, yf + 720), None, sn, 'A')
    kick = OP(g, 'Mul', OP(g, 'Mul', GV(g, 'BurstFOV', xf - 500, yf + 860), pin(sn, 'ReturnValue', True), xf - 300, yf + 780),
              GV(g, 'SpeedBurst', xf - 300, yf + 900), xf - 100, yf + 820)
    link(OP(g, 'Add', pin(lf, 'ReturnValue', True), kick, xf - 100, yf + 500), None, sfov, 'CamBaseFOV')
    # (5) after the bunny's Set RunSpeed: RunAnimRate + live play rate / foot pitch while a step ramps
    xb, yb = node_xy(sbr)
    # rate = 1 + RunAnimGain x (MainRunSpeed - SpeedStepSpeed[0]) / SpeedStepSpeed[0]   (MainRunSpeed = the Set node's output)
    mrs = pin(smr, 'Output_Get', True) if any(str(p.get_pin_name()) == 'Output_Get' for p in pins(smr, OUT)) else pin(smr, 'MainRunSpeed', True)
    s0 = AG(g, 'SpeedStepSpeed', '0', xb + 100, yb + 760)
    frac = OP(g, 'Div', OP(g, 'Sub', mrs, s0, xb + 360, yb + 700), s0, xb + 560, yb + 720)
    rate = OP(g, 'Add', OP(g, 'Mul', GV(g, 'RunAnimGain', xb + 560, yb + 600), frac, xb + 760, yb + 640), '1.0', xb + 960, yb + 640)
    jr = GV(g, 'JellyRef', xb + 300, yb + 300)
    sr = T(g, 'BRate', xb + 420, yb); EX(sbr, sr); link(jr, None, sr, 'self'); link(rate, None, sr, 'RunAnimRate')
    live = OP(g, 'And', OP(g, 'Gt', GV(g, 'SpeedStep', xb + 700, yb + 420), '0', xb + 900, yb + 420),
              OP(g, 'Lt', GV(g, 'StepT', xb + 700, yb + 520), OP(g, 'Add', GV(g, 'StepRampTime', xb + 700, yb + 600), '0.2', xb + 860, yb + 600), xb + 1000, yb + 540),
              xb + 1150, yb + 460)
    b2 = T(g, 'Branch', xb + 800, yb); EX(sr, b2); link(live, None, b2, 'Condition')
    bm = T(g, 'BMesh', xb + 1000, yb + 260); link(GV(g, 'JellyRef', xb + 900, yb + 300), None, bm, 'self')
    spr = T(g, 'SetRate', xb + 1250, yb); EX(b2, spr, 'then'); link(dpin(bm), None, spr, 'self'); link(rate, None, spr, 'Rate')
    bf = T(g, 'BFoot', xb + 1400, yb + 260); link(GV(g, 'JellyRef', xb + 1300, yb + 300), None, bf, 'self')
    vb, von, voff = valid_branch(g, spr, 'then', dpin(bf), xb + 1600, yb)
    pm = acall(g, 'SetPitchMultiplier', xb + 2000, yb); EX(vb, pm, von); link(dpin(bf), None, pm, 'self')
    link(OP(g, 'Add', '1.0', OP(g, 'Mul', OP(g, 'Sub', rate, '1.0', xb + 1700, yb + 500), '0.5', xb + 1850, yb + 500), xb + 2000, yb + 500), None, pm, 'NewPitchMultiplier')
    RES['dropped'] = drop_dead(g)
    RES['stage_nodes'] = len(list(BT.find_nodes(g, '')))
    L('stage built, old nodes dropped', RES['dropped'], 'nodes', RES['stage_nodes'])

# ---------------- lines ----------------
def step_lines():
    bp = unreal.load_asset(GM)
    g = BT.get_graph(bp, 'UpdateSpeedLines')
    mr = [n for n in BT.find_nodes(g, '') if title(n).startswith('MapRangeClamped')]
    if not mr:
        raise RuntimeError('MapRangeClamped not found')
    mr = mr[0]
    s = src(pin(mr, 'Value'))
    if s is not None and vtitle(s.get_owning_node()) == 'SpeedBurst':
        L('lines already SpeedBurst'); return
    if s is not None:
        pin(mr, 'Value').break_single_pin_link(s)
    x, y = node_xy(mr)
    link(GV(g, 'SpeedBurst', x - 260, y), None, mr, 'Value')
    RES['lines_dropped'] = drop_dead(g)
    L('lines Value <- SpeedBurst (was %s)' % (vtitle(s.get_owning_node()) if s is not None else None))

def node_errors(bp, gnames):
    errs = []; total = 0
    for gname in gnames:
        gg = BT.get_graph(bp, gname)
        for n in BT.find_nodes(gg, ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em and 'was pruned' not in em:     # old unconnected OSC nodes in the EventGraph warn 'was pruned' (before this tool too)
                errs.append([gname, n.get_name(), str(n.get_node_title()), em[:160]])
    return total, errs
GRAPHS = {BUN: ['EventGraph'], GM: ['EventGraph', 'UpdateStageSpeed', 'UpdateSpeedLines', 'StartSpeedStep']}
def step_save():
    # P['save'] = which BPs (default both). Only GM when just the values change, so BP_Bunny is not re-saved for nothing
    for path in P.get('save', [BUN, GM]):
        bp = unreal.load_asset(path)
        BT.compile_blueprint(bp)
        if path == GM:
            set_cdo()
        total, errs = node_errors(bp, GRAPHS[path])
        st = str(bp.get_editor_property('status')).split('.')[-1].split(':')[0]
        L('status', path.split('/')[-1], st, 'nodes', total, 'errors', len(errs), errs[:6])
        if errs or st != 'BS_UP_TO_DATE':
            raise RuntimeError(path + ' has errors - not saved')
        EAL.save_asset(path, only_if_is_dirty=False)
        L('saved', path)

def step_sync():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for cls_path, names in ((GM_CLS, list(VALS.keys()) + ['StepSound']), (BUN_CLS, ['RunAnimRate'])):
        cls = unreal.load_class(None, cls_path); cdo = unreal.get_default_object(cls)
        for a in unreal.GameplayStatics.get_all_actors_of_class(w, cls):
            for nm in names:
                try:
                    a.set_editor_property(nm, cdo.get_editor_property(nm))
                except Exception as ex:
                    L('sync', a.get_actor_label(), nm, 'ERR', str(ex)[:80])
            L('sync', a.get_actor_label(), {nm: str(a.get_editor_property(nm))[:40] for nm in names[:4]})
    L('sync world', w.get_name())

def step_check():
    cdo = unreal.get_default_object(unreal.load_class(None, GM_CLS))
    L('check gm', {k: str(cdo.get_editor_property(k))[:60] for k in list(VALS.keys()) + ['StepSound']})
    L('check bunny', unreal.get_default_object(unreal.load_class(None, BUN_CLS)).get_editor_property('RunAnimRate'))
    for path in (BUN, GM):
        L('check status', path.split('/')[-1], str(unreal.load_asset(path).get_editor_property('status')))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    L('steps', P['steps'])
    for s_ in P['steps']:
        globals()['step_' + s_]()
    L('DONE', json.dumps(RES, default=str)[:400])
except Exception:
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
