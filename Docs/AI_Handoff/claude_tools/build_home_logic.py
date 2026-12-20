# build_home_logic.py - home screen + locker logic (2026-11-20, HANDOFF 15 + 16)
#  steps (P['steps'], default all but 'bunny'):
#   'gm'      GM_Home (GameModeBase, no pawn)
#   'save'    SG_Locker (SaveGame: EquippedSkin, EquippedMesh, Unlocked[]) + BFL_Locker (LoadLocker / SaveLocker / UnlockSkin)
#   'mgr'     BP_HomeManager: BeginPlay (WBP_Home, HomeCam, mouse, skin from the save), StartTraining / StopTraining,
#             locker: StartLocker / StopLocker / PlayShowAnim events, LoadSkins / ApplySkin / EquipSkin / TurnBunny functions,
#             (2026-11-24, HANDOFF 18-1: IdleAnim = Idle_V3, EquipSkin no longer calls PlayShowAnim = no victory pose on 착용하기)
#             Tick = bunny turns smoothly to TurnYaw
#   'widgets' OnClicked graphs of the 5 home widgets (+ 라커룸 buttons of WBP_Home / WBP_TrainingSetup -> WBP_Locker)
#   'locker'  WBP_Locker graph (Construct, Refresh, SelectCard, card / equip / turn / back buttons;
#             choosing a card or 착용하기 turns the bunny back to the front = LockerYaw)
#   'bunny'   BP_Bunny BeginPlay: wears the saved skin (LoadLocker -> EquippedMesh -> SetSkeletalMeshAsset) before the old chain
#  rebuild=True clears the event graphs (and the functions it owns) first. Uses editor_toolset BlueprintTools from editor Python.
# Run: py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_home_logic.py',encoding='utf-8').read())
#      py P={'steps':['bunny']}; exec(...)      (BP_Bunny only; not during Play)
# Log 'CLAUDE| HLG'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType
def L(*a):
    unreal.log('CLAUDE| HLG ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('rebuild', True); P.setdefault('steps', ['gm', 'save', 'mgr', 'widgets', 'locker'])
HB = '/Game/_Jelly/Home/Blueprints'
UIP = '/Game/_Jelly/Home/UI'
V3 = '/Game/_SourceArt/bunny_v3'
SKIN_MESHES = [V3 + '/SK_Bunny_V4', '/Game/_Jelly/Skins/Cook/SK_Bunny_Cook', '/Game/_Jelly/Skins/Explorer/SK_Bunny_Explorer',
               '/Game/_Jelly/Skins/Police/SK_Bunny_Police', '/Game/_Jelly/Skins/Sailor/SK_Bunny_Sailor', '/Game/_Jelly/Skins/Winter/SK_Bunny_Winter']
SLOT = 'Locker'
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
    if not pin(node, name).set_pin_value(str(value)):
        raise RuntimeError('set failed %s.%s = %s' % (node.get_node_title(), name, value))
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
def node(graph, tid, x, y):
    return BT.create_node(graph, tid, IP(x, y))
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
    return node(g, self_tid(g, 'Get', var), x, y)
def set_self(g, var, x, y):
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
def lit_class(cls_path):
    return cls_path
SG_PATH = HB + '/SG_Locker'
BFL_PATH = HB + '/BFL_Locker'
MGR_PATH = HB + '/BP_HomeManager'
MGR_CLS = MGR_PATH + '.BP_HomeManager_C'
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    # ---------------- GM_Home ----------------
    if 'gm' in P['steps']:
        gm, gpath, made = new_bp('GM_Home', unreal.GameModeBase)
        compile_save(gm, gpath)
        cdo = unreal.get_default_object(unreal.load_object(None, gpath + '.GM_Home_C'))
        cdo.set_editor_property('default_pawn_class', None)
        cdo.set_editor_property('hud_class', unreal.HUD.static_class())
        compile_save(gm, gpath)
        L('GM_Home', 'made' if made else 'kept')
    # ---------------- SG_Locker + BFL_Locker ----------------
    if 'save' in P['steps']:
        sg, spath, made = new_bp('SG_Locker', unreal.SaveGame)
        ensure_var(sg, 'EquippedSkin', 'int')
        ensure_var(sg, 'EquippedMesh', 'obj', unreal.SkeletalMesh)
        ensure_var(sg, 'Unlocked', 'bool', array=True)
        BT.compile_blueprint(sg)
        cdo = unreal.get_default_object(unreal.load_object(None, spath + '.SG_Locker_C'))
        cdo.set_editor_property('Unlocked', [True, False, False, False, False, False])
        compile_save(sg, spath)
        L('SG_Locker', 'made' if made else 'kept', var_names(sg))
        sgc = unreal.load_object(None, spath + '.SG_Locker_C')
        bfl, bpath, made = new_bp('BFL_Locker', None, unreal.BlueprintFunctionLibraryFactory())
        # LoadLocker() -> Locker : the save in slot 'Locker' (a new one with the defaults when there is no file yet)
        g = fgraph(bfl, 'LoadLocker', P['rebuild'])
        fparam(g, 'Locker', 'obj', out=True, cls=sgc)
        if 'SG' not in var_names(bfl, g):
            BT.add_object_variable(bfl, 'SG', sgc, g)
        en = entry(g); en.set_node_pos(IP(0, 0)); rs = result(g); rs.set_node_pos(IP(1900, 0))
        ex = node(g, find_tid(g, 'DoesSaveGameExist', 'SaveGame|DoesSaveGameExist'), 160, 160)
        setv(ex, 'SlotName', SLOT); setv(ex, 'UserIndex', '0')
        br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 420, 0)
        if [p for p in pins(ex, IN) if str(p.get_pin_name()) == 'execute']:
            # DoesSaveGameExist is not pure here (exec pins): Entry ▷ DoesSaveGameExist ▷ Branch
            link(en, 'then', ex, 'execute'); link(ex, 'then', br, 'execute')
        else:
            link(en, 'then', br, 'execute')
        link(ex, 'ReturnValue', br, 'Condition')
        lg = node(g, find_tid(g, 'LoadGamefromSlot', 'SaveGame|LoadGamefromSlot'), 680, -120)
        setv(lg, 'SlotName', SLOT); setv(lg, 'UserIndex', '0')
        link(br, 'then', lg, 'execute')
        cs = node(g, find_tid(g, 'CastToSG_Locker', 'Casting|CastToSG_Locker', ['Class']), 1000, -120)
        link(lg, 'then', cs, 'execute'); link(lg, 'ReturnValue', cs, 'Object')
        s1 = node(g, find_tid(g, 'SetSG', 'SetSG'), 1340, -120)
        link(cs, 'then', s1, 'execute'); link(opin(cs, 'As'), None, s1, 'SG')
        cr = node(g, find_tid(g, 'CreateSaveGameObject', 'SaveGame|CreateSaveGameObject'), 1000, 200)
        setv(cr, 'SaveGameClass', spath + '.SG_Locker_C')
        link(br, 'else', cr, 'execute'); link(cs, 'CastFailed', cr, 'execute')
        s2 = node(g, find_tid(g, 'SetSG', 'SetSG'), 1340, 200)
        try:
            link(cr, 'ReturnValue', s2, 'SG')
            link(cr, 'then', s2, 'execute')
        except RuntimeError:
            # the class pin did not retype the result -> cast it (impure cast in the exec chain)
            c2 = node(g, find_tid(g, 'CastToSG_Locker', 'Casting|CastToSG_Locker', ['Class']), 1180, 360)
            link(cr, 'then', c2, 'execute'); link(cr, 'ReturnValue', c2, 'Object')
            link(c2, 'then', s2, 'execute'); link(opin(c2, 'As'), None, s2, 'SG')
        gs = node(g, find_tid(g, 'GetSG', 'GetSG'), 1640, 160)
        link(s1, 'then', rs, 'execute'); link(s2, 'then', rs, 'execute'); link(gs, 'SG', rs, 'Locker')
        # SaveLocker(Locker)
        g = fgraph(bfl, 'SaveLocker', P['rebuild'])
        fparam(g, 'Locker', 'obj', cls=sgc)
        en = entry(g); en.set_node_pos(IP(0, 0))
        sv = node(g, find_tid(g, 'SaveGametoSlot', 'SaveGame|SaveGametoSlot'), 320, 0)
        setv(sv, 'SlotName', SLOT); setv(sv, 'UserIndex', '0')
        link(en, 'then', sv, 'execute'); link(en, 'Locker', sv, 'SaveGameObject')
        # UnlockSkin(Index): for quests / stage clears later -> Unlocked[Index] = true, saved
        g = fgraph(bfl, 'UnlockSkin', P['rebuild'])
        fparam(g, 'Index', 'int')
        en = entry(g); en.set_node_pos(IP(0, 0))
        BT.compile_blueprint(bfl)
        ll = call(g, 'LoadLocker', 'LoadLocker', 300, 0)
        link(en, 'then', ll, 'execute')
        gu = get_ext(g, 'Unlocked', opin(ll, 'Locker'), 560, 200, 'SG')
        sa = node(g, find_tid(g, 'SetArrayElem', 'Utilities|Array|SetArrayElem'), 820, 0)
        link(ll, 'then', sa, 'execute'); link(gu, 'Unlocked', sa, 'TargetArray'); link(en, 'Index', sa, 'Index')
        setv(sa, 'Item', 'true'); setv(sa, 'bSizeToFit', 'true')
        sl = call(g, 'SaveLocker', 'SaveLocker', 1140, 0)
        link(sa, 'then', sl, 'execute'); link(opin(ll, 'Locker'), None, sl, 'Locker')
        compile_save(bfl, bpath)
        L('BFL_Locker', 'made' if made else 'updated')
    # ---------------- BP_HomeManager ----------------
    if 'mgr' in P['steps']:
        bp, mpath, made = new_bp('BP_HomeManager', unreal.Actor)
        sgc = unreal.load_object(None, SG_PATH + '.SG_Locker_C')
        for nm, cls in [('HomeCam', unreal.CameraActor), ('TrainCam', unreal.CameraActor), ('LockerCam', unreal.CameraActor),
                        ('Bunny', unreal.SkeletalMeshActor), ('IdleAnim', unreal.AnimSequence), ('SquatAnim', unreal.AnimSequence),
                        ('ShowAnim', unreal.AnimSequence)]:
            ensure_var(bp, nm, 'obj', cls, editable=True)
        ensure_var(bp, 'HomeWidget', 'obj', unreal.UserWidget)
        ensure_var(bp, 'Save', 'obj', sgc)
        ensure_var(bp, 'SkinMeshes', 'obj', unreal.SkeletalMesh, array=True, editable=True)
        for nm in ('HomeYaw', 'TrainYaw', 'LockerYaw'):
            ensure_var(bp, nm, 'float', editable=True)
        ensure_var(bp, 'TurnYaw', 'float')
        ensure_var(bp, 'CurrentSkin', 'int')
        ensure_var(bp, 'SkinUnlocked', 'bool', array=True)
        ensure_var(bp, 'bUnlockAll', 'bool', editable=True)
        ensure_var(bp, 'bLockerOn', 'bool')
        BT.compile_blueprint(bp)
        # ----- functions -----
        # ApplySkin(Index): Bunny wears SkinMeshes[Index] + idle again (a new mesh restarts the anim)
        g = fgraph(bp, 'ApplySkin', P['rebuild']); fparam(g, 'Index', 'int')
        en = entry(g); en.set_node_pos(IP(0, 0))
        gb = get_self(g, 'Bunny', 0, 200)
        gc = node(g, find_tid(g, 'GetSkeletalMeshComponent', 'SkeletalMeshActor|GetSkeletalMeshComponent'), 220, 200); link(gb, 'Bunny', gc, 'self')
        gm_ = get_self(g, 'SkinMeshes', 0, 340)
        ga = node(g, find_tid(g, 'Get(acopy)', 'Utilities|Array|Get(acopy)'), 240, 340)
        link(gm_, 'SkinMeshes', ga, 'Array'); link(en, 'Index', ga, 'Dimension 1')
        sm = node(g, find_tid(g, 'SetSkeletalMeshAsset', 'Components|SkeletalMesh|SetSkeletalMeshAsset'), 520, 0)
        link(en, 'then', sm, 'execute'); link(gc, 'SkeletalMeshComponent', sm, 'self'); link(ga, 'Output', sm, 'NewMesh')
        gi = get_self(g, 'IdleAnim', 520, 300)
        pa = node(g, find_tid(g, 'PlayAnimation', 'Components|Animation|PlayAnimation'), 860, 0)
        link(sm, 'then', pa, 'execute'); link(gc, 'SkeletalMeshComponent', pa, 'self'); link(gi, 'IdleAnim', pa, 'NewAnimToPlay')
        setv(pa, 'bLooping', 'true')
        # TurnBunny(Delta): TurnYaw += Delta (Tick turns the bunny there)
        g = fgraph(bp, 'TurnBunny', P['rebuild']); fparam(g, 'Delta', 'float')
        en = entry(g); en.set_node_pos(IP(0, 0))
        gy = get_self(g, 'TurnYaw', 0, 200)
        ad = node(g, find_tid(g, 'Add', 'Utilities|Operators|Add'), 240, 160)
        link(gy, 'TurnYaw', ad, 'A'); link(en, 'Delta', ad, 'B')
        sy = set_self(g, 'TurnYaw', 480, 0)
        link(en, 'then', sy, 'execute'); link(ad, 'ReturnValue', sy, 'TurnYaw')
        BT.compile_blueprint(bp)
        # LoadSkins: save -> Save, SkinUnlocked (one per skin, [0] always true), CurrentSkin (clamped) -> ApplySkin
        g = fgraph(bp, 'LoadSkins', P['rebuild'])
        en = entry(g); en.set_node_pos(IP(0, 0))
        ll = call(g, 'LoadLocker', 'LoadLocker', 220, 0)
        link(en, 'then', ll, 'execute')
        ss = set_self(g, 'Save', 520, 0); link(ll, 'then', ss, 'execute'); link(opin(ll, 'Locker'), None, ss, 'Save')
        gsv = get_self(g, 'Save', 520, 220)
        gun = get_ext(g, 'Unlocked', opin(gsv, 'Save'), 760, 220, 'SG')
        gms = get_self(g, 'SkinMeshes', 760, 380)
        ln = node(g, find_tid(g, 'Length', 'Utilities|Array|Length'), 1000, 380); link(gms, 'SkinMeshes', ln, 'TargetArray')
        rz = node(g, find_tid(g, 'Resize', 'Utilities|Array|Resize'), 1000, 0)
        link(ss, 'then', rz, 'execute'); link(gun, 'Unlocked', rz, 'TargetArray'); link(ln, 'ReturnValue', rz, 'Size')
        sa = node(g, find_tid(g, 'SetArrayElem', 'Utilities|Array|SetArrayElem'), 1300, 0)
        link(rz, 'then', sa, 'execute'); link(gun, 'Unlocked', sa, 'TargetArray'); setv(sa, 'Index', '0'); setv(sa, 'Item', 'true')
        su = set_self(g, 'SkinUnlocked', 1600, 0); link(sa, 'then', su, 'execute'); link(gun, 'Unlocked', su, 'SkinUnlocked')
        geq = get_ext(g, 'EquippedSkin', opin(gsv, 'Save'), 1600, 220, 'SG')
        sub = node(g, find_tid(g, 'Subtract', 'Utilities|Operators|Subtract'), 1600, 380); link(ln, 'ReturnValue', sub, 'A'); setv(sub, 'B', '1')
        cl = node(g, find_tid(g, 'Clamp(Integer)', 'Math|Integer|Clamp(Integer)'), 1860, 220)
        link(geq, 'EquippedSkin', cl, 'Value'); setv(cl, 'Min', '0'); link(sub, 'ReturnValue', cl, 'Max')
        sc = set_self(g, 'CurrentSkin', 2100, 0); link(su, 'then', sc, 'execute'); link(cl, 'ReturnValue', sc, 'CurrentSkin')
        ap = call(g, 'ApplySkin', 'CallFunction|ApplySkin', 2400, 0); link(sc, 'then', ap, 'execute'); link(sc, 'Output_Get', ap, 'Index')
        BT.compile_blueprint(bp)
        # ----- event graph -----
        g = BT.get_graph(bp, 'EventGraph')
        if P['rebuild']:
            L('mgr cleared', clear_graph(g))
        # BeginPlay ▷ CreateWidget(WBP_Home) ▷ Set HomeWidget ▷ AddToViewport ▷ SetViewTargetWithBlend(HomeCam) ▷ mouse ▷ input mode
        #           ▷ Set TurnYaw(HomeYaw) ▷ LoadSkins
        bpl = node(g, 'AddEvent|EventBeginPlay', 0, 0)
        pc = node(g, find_tid(g, 'GetPlayerController', '|GetPlayerController'), 0, 260)
        cw = node(g, find_tid(g, 'CreateWidget', 'CreateWidget'), 300, 0)
        setv(cw, 'Class', UIP + '/WBP_Home.WBP_Home_C'); link(pc, 'ReturnValue', cw, 'OwningPlayer'); link(bpl, 'then', cw, 'execute')
        sw = set_self(g, 'HomeWidget', 640, 0); link(cw, 'then', sw, 'execute'); link(cw, 'ReturnValue', sw, 'HomeWidget')
        av = node(g, find_tid(g, 'AddtoViewport', 'AddtoViewport'), 900, 0); link(sw, 'then', av, 'execute'); link(cw, 'ReturnValue', av, 'self')
        gh = get_self(g, 'HomeCam', 900, 260)
        vt = node(g, find_tid(g, 'SetViewTargetwithBlend', 'SetViewTargetwithBlend'), 1180, 0)
        link(av, 'then', vt, 'execute'); link(pc, 'ReturnValue', vt, 'self'); link(gh, 'HomeCam', vt, 'NewViewTarget')
        mc = node(g, find_tid(g, 'SetShowMouseCursor', 'SetShowMouseCursor'), 1520, 0)
        link(vt, 'then', mc, 'execute'); link(pc, 'ReturnValue', mc, 'self')
        try:
            setv(mc, 'bShowMouseCursor', 'true')
        except RuntimeError:
            setv(mc, 'bShow', 'true')
        im = node(g, find_tid(g, 'SetInputModeGameAndUI', 'SetInputModeGameAndUI'), 1800, 0)
        link(mc, 'then', im, 'execute'); link(pc, 'ReturnValue', im, 'PlayerController'); link(cw, 'ReturnValue', im, 'InWidgetToFocus')
        setv(im, 'bHideCursorDuringCapture', 'false')
        ghy = get_self(g, 'HomeYaw', 2100, 200)
        sty = set_self(g, 'TurnYaw', 2100, 0); link(im, 'then', sty, 'execute'); link(ghy, 'HomeYaw', sty, 'TurnYaw')
        lsk = call(g, 'LoadSkins', 'CallFunction|LoadSkins', 2400, 0); link(sty, 'then', lsk, 'execute')
        # Start/StopTraining ▷ SetViewTargetWithBlend(cam, 0.8) ▷ PlayAnimation(anim, loop) ▷ Set TurnYaw(yaw)
        for i, (ev, cam, anim, yawv) in enumerate([('StartTraining', 'TrainCam', 'SquatAnim', 'TrainYaw'), ('StopTraining', 'HomeCam', 'IdleAnim', 'HomeYaw')]):
            y = 600 + i * 420
            e = BT.add_event(bp, ev, IP(0, y))
            pc2 = node(g, find_tid(g, 'GetPlayerController', '|GetPlayerController'), 0, y + 200)
            gc2 = get_self(g, cam, 260, y + 200)
            v2 = node(g, find_tid(g, 'SetViewTargetwithBlend', 'SetViewTargetwithBlend'), 420, y)
            link(e, 'then', v2, 'execute'); link(pc2, 'ReturnValue', v2, 'self'); link(gc2, cam, v2, 'NewViewTarget')
            setv(v2, 'BlendTime', '0.8'); setv(v2, 'BlendFunc', 'VTBlend_Cubic')
            gb = get_self(g, 'Bunny', 700, y + 200)
            gm2 = node(g, find_tid(g, 'GetSkeletalMeshComponent', 'SkeletalMeshActor|GetSkeletalMeshComponent'), 900, y + 200); link(gb, 'Bunny', gm2, 'self')
            ga2 = get_self(g, anim, 900, y + 300)
            pa = node(g, find_tid(g, 'PlayAnimation', 'Components|Animation|PlayAnimation'), 1160, y)
            link(v2, 'then', pa, 'execute'); link(gm2, 'SkeletalMeshComponent', pa, 'self'); link(ga2, anim, pa, 'NewAnimToPlay')
            setv(pa, 'bLooping', 'true')
            gy2 = get_self(g, yawv, 1160, y + 260)
            st2 = set_self(g, 'TurnYaw', 1500, y); link(pa, 'then', st2, 'execute'); link(gy2, yawv, st2, 'TurnYaw')
        # StartLocker ▷ Set bLockerOn(true) ▷ Set TurnYaw(LockerYaw) ▷ SetViewTargetWithBlend(LockerCam, 0.8)
        # StopLocker  ▷ Set bLockerOn(false) ▷ Set TurnYaw(HomeYaw) ▷ ApplySkin(CurrentSkin) ▷ SetViewTargetWithBlend(HomeCam, 0.8)
        for i, (ev, on, yawv, cam) in enumerate([('StartLocker', 'true', 'LockerYaw', 'LockerCam'), ('StopLocker', 'false', 'HomeYaw', 'HomeCam')]):
            y = 1500 + i * 420
            e = BT.add_event(bp, ev, IP(0, y))
            so = set_self(g, 'bLockerOn', 260, y); link(e, 'then', so, 'execute'); setv(so, 'bLockerOn', on)
            gy3 = get_self(g, yawv, 520, y + 200)
            st3 = set_self(g, 'TurnYaw', 560, y); link(so, 'then', st3, 'execute'); link(gy3, yawv, st3, 'TurnYaw')
            prev = st3; x = 860
            if ev == 'StopLocker':
                gcs = get_self(g, 'CurrentSkin', 860, y + 200)
                ap = call(g, 'ApplySkin', 'CallFunction|ApplySkin', 860, y); link(st3, 'then', ap, 'execute'); link(gcs, 'CurrentSkin', ap, 'Index')
                prev = ap; x = 1160
            pc3 = node(g, find_tid(g, 'GetPlayerController', '|GetPlayerController'), x, y + 200)
            gc3 = get_self(g, cam, x + 220, y + 280)
            v3 = node(g, find_tid(g, 'SetViewTargetwithBlend', 'SetViewTargetwithBlend'), x + 300, y)
            link(prev, 'then', v3, 'execute'); link(pc3, 'ReturnValue', v3, 'self'); link(gc3, cam, v3, 'NewViewTarget')
            setv(v3, 'BlendTime', '0.8'); setv(v3, 'BlendFunc', 'VTBlend_Cubic')
        # PlayShowAnim ▷ PlayAnimation(ShowAnim, once) ▷ Delay(play length) ▷ Branch(bLockerOn) ▷ PlayAnimation(IdleAnim, loop)
        y = 2400
        e = BT.add_event(bp, 'PlayShowAnim', IP(0, y))
        gb = get_self(g, 'Bunny', 0, y + 200)
        gm3 = node(g, find_tid(g, 'GetSkeletalMeshComponent', 'SkeletalMeshActor|GetSkeletalMeshComponent'), 200, y + 200); link(gb, 'Bunny', gm3, 'self')
        gsa = get_self(g, 'ShowAnim', 200, y + 300)
        p1 = node(g, find_tid(g, 'PlayAnimation', 'Components|Animation|PlayAnimation'), 460, y)
        link(e, 'then', p1, 'execute'); link(gm3, 'SkeletalMeshComponent', p1, 'self'); link(gsa, 'ShowAnim', p1, 'NewAnimToPlay'); setv(p1, 'bLooping', 'false')
        pl = node(g, find_tid(g, 'GetPlayLength', 'Animation|GetPlayLength'), 460, y + 300); link(gsa, 'ShowAnim', pl, 'self')
        dl = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay', ['Until']), 800, y)
        link(p1, 'then', dl, 'execute'); link(pl, 'ReturnValue', dl, 'Duration')
        glo = get_self(g, 'bLockerOn', 1040, y + 200)
        br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 1080, y)
        link(dl, 'then', br, 'execute'); link(glo, 'bLockerOn', br, 'Condition')
        gi2 = get_self(g, 'IdleAnim', 1300, y + 260)
        p2 = node(g, find_tid(g, 'PlayAnimation', 'Components|Animation|PlayAnimation'), 1340, y)
        link(br, 'then', p2, 'execute'); link(gm3, 'SkeletalMeshComponent', p2, 'self'); link(gi2, 'IdleAnim', p2, 'NewAnimToPlay'); setv(p2, 'bLooping', 'true')
        # Tick ▷ SetActorRotation(Bunny, RInterpTo(now, (0, TurnYaw, 0), DeltaSeconds, 6))
        y = 2900
        tk = node(g, 'AddEvent|EventTick', 0, y)
        gb2 = get_self(g, 'Bunny', 0, y + 200)
        gr = node(g, find_tid(g, 'GetActorRotation', 'Transformation|GetActorRotation'), 220, y + 200); link(gb2, 'Bunny', gr, 'self')
        gty = get_self(g, 'TurnYaw', 220, y + 320)
        mr = node(g, find_tid(g, 'MakeRotator', 'Math|Rotator|MakeRotator'), 440, y + 320); link(gty, 'TurnYaw', mr, 'Yaw')
        ri = node(g, find_tid(g, 'RInterpTo', 'Math|Interpolation|RInterpTo', ['Constant']), 700, y + 200)
        link(gr, 'ReturnValue', ri, 'Current'); link(mr, 'ReturnValue', ri, 'Target'); link(tk, 'DeltaSeconds', ri, 'DeltaTime'); setv(ri, 'InterpSpeed', '6.0')
        sr = node(g, find_tid(g, 'SetActorRotation', 'Transformation|SetActorRotation'), 980, y)
        link(tk, 'then', sr, 'execute'); link(gb2, 'Bunny', sr, 'self'); link(ri, 'ReturnValue', sr, 'NewRotation')
        BT.compile_blueprint(bp)
        # EquipSkin(Index): CurrentSkin + save (EquippedSkin, EquippedMesh) -> SaveLocker -> ApplySkin
        #   (2026-11-24: no PlayShowAnim at the end - the bunny keeps its idle after 착용하기, HANDOFF 18-1)
        g = fgraph(bp, 'EquipSkin', P['rebuild']); fparam(g, 'Index', 'int')
        en = entry(g); en.set_node_pos(IP(0, 0))
        sc = set_self(g, 'CurrentSkin', 240, 0); link(en, 'then', sc, 'execute'); link(en, 'Index', sc, 'CurrentSkin')
        gsv = get_self(g, 'Save', 240, 200)
        se = set_ext(g, 'EquippedSkin', opin(gsv, 'Save'), 520, 0, 'SG'); link(sc, 'then', se, 'execute'); link(en, 'Index', se, 'EquippedSkin')
        gms = get_self(g, 'SkinMeshes', 520, 300)
        ga = node(g, find_tid(g, 'Get(acopy)', 'Utilities|Array|Get(acopy)'), 760, 300); link(gms, 'SkinMeshes', ga, 'Array'); link(en, 'Index', ga, 'Dimension 1')
        sme = set_ext(g, 'EquippedMesh', opin(gsv, 'Save'), 800, 0, 'SG'); link(se, 'then', sme, 'execute'); link(ga, 'Output', sme, 'EquippedMesh')
        svl = call(g, 'SaveLocker', 'SaveLocker', 1100, 0); link(sme, 'then', svl, 'execute'); link(opin(gsv, 'Save'), None, svl, 'Locker')
        ap = call(g, 'ApplySkin', 'CallFunction|ApplySkin', 1400, 0); link(svl, 'then', ap, 'execute'); link(en, 'Index', ap, 'Index')
        BT.compile_blueprint(bp)
        cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
        cdo.set_editor_property('IdleAnim', unreal.load_asset(V3 + '/Anims/Idle_V3'))   # calm idle (was Boss_FightIdle_V3, HANDOFF 18-1)
        cdo.set_editor_property('SquatAnim', unreal.load_asset(V3 + '/Anims/Air_Squat_V3'))
        cdo.set_editor_property('HomeYaw', 42.1); cdo.set_editor_property('TrainYaw', 90.0)
        cdo.set_editor_property('SkinMeshes', [unreal.load_asset(p) for p in SKIN_MESHES])
        cdo.set_editor_property('ShowAnim', unreal.load_asset(V3 + '/Anims/Boss_Victory_V3'))
        cdo.set_editor_property('bUnlockAll', True)
        cdo.set_editor_property('LockerYaw', 52.0)
        compile_save(bp, mpath)
        L('BP_HomeManager done', 'made' if made else 'updated', var_names(bp))
    # ---------------- widget graphs ----------------
    def wbp_graph(name):
        w = unreal.load_asset(UIP + '/' + name)
        g = BT.get_graph(w, 'EventGraph')
        if P['rebuild']:
            clear_graph(g)
        return w, g
    def on_click(w, g, btn, x, y):
        UMG.call_method('BindToEventProperty', (w, 'OnClicked', btn, unreal.Button.static_class()))
        for n in BT.find_nodes(g, btn):
            if isinstance(n, unreal.K2Node_ComponentBoundEvent):
                n.set_node_pos(IP(x, y)); return n
        raise RuntimeError('bound event not found ' + btn)
    def go_screen(g, prev, cls_name, x, y, remove_self=True, zorder=0):
        cw = node(g, find_tid(g, 'CreateWidget', 'CreateWidget'), x, y)
        setv(cw, 'Class', UIP + '/%s.%s_C' % (cls_name, cls_name))
        op = node(g, find_tid(g, 'GetOwningPlayer', '|GetOwningPlayer', ['Pawn']), x - 60, y + 200)
        link(op, 'ReturnValue', cw, 'OwningPlayer')
        link(prev, 'then', cw, 'execute')
        av = node(g, find_tid(g, 'AddtoViewport', 'AddtoViewport'), x + 330, y)
        link(cw, 'then', av, 'execute'); link(cw, 'ReturnValue', av, 'self')
        if zorder:
            setv(av, 'ZOrder', str(zorder))
        if not remove_self:
            return av
        rf = node(g, find_tid(g, 'RemovefromParent', 'RemovefromParent'), x + 600, y)
        link(av, 'then', rf, 'execute')
        return rf
    def mgr_call(g, prev, ev, x, y):
        ga = node(g, find_tid(g, 'GetActorOfClass', 'GetActorOfClass'), x, y)
        setv(ga, 'ActorClass', MGR_CLS)
        link(prev, 'then', ga, 'execute')
        c = node(g, find_tid(g, ev, 'BPHomeManager|' + ev), x + 330, y)
        link(ga, 'then', c, 'execute'); link(ga, 'ReturnValue', c, 'self')
        return c
    if 'widgets' in P['steps']:
        # WBP_Home: 훈련소 tab -> TrainingSetup, 이어하기 -> L_MainStage, 라커룸 -> WBP_Locker
        w, g = wbp_graph('WBP_Home')
        e = on_click(w, g, 'Btn_TabTraining', 0, 0); go_screen(g, e, 'WBP_TrainingSetup', 360, 0)
        e = on_click(w, g, 'Btn_Continue', 0, 420)
        ol = node(g, find_tid(g, 'OpenLevel(byName)', 'OpenLevel(byName)'), 360, 420)
        link(e, 'then', ol, 'execute'); setv(ol, 'LevelName', 'L_MainStage')
        e = on_click(w, g, 'Btn_Locker', 0, 840); go_screen(g, e, 'WBP_Locker', 360, 840)
        compile_save(w, UIP + '/WBP_Home'); L('WBP_Home graph ok')
        # WBP_TrainingSetup: back -> Home, 훈련 시작 -> manager StartTraining + HUD, 플레이 -> Home, 라커룸 -> WBP_Locker
        w, g = wbp_graph('WBP_TrainingSetup')
        e = on_click(w, g, 'Btn_Back', 0, 0); go_screen(g, e, 'WBP_Home', 360, 0)
        e = on_click(w, g, 'Btn_StartTraining', 0, 420); c = mgr_call(g, e, 'StartTraining', 360, 420); go_screen(g, c, 'WBP_TrainingHUD', 1060, 420)
        e = on_click(w, g, 'Btn_TopPlay', 0, 840); go_screen(g, e, 'WBP_Home', 360, 840)
        e = on_click(w, g, 'Btn_Locker', 0, 1260); go_screen(g, e, 'WBP_Locker', 360, 1260)
        compile_save(w, UIP + '/WBP_TrainingSetup'); L('WBP_TrainingSetup graph ok')
        # WBP_TrainingHUD: 일시정지 -> manager StopTraining + setup, gift/calendar -> popups
        w, g = wbp_graph('WBP_TrainingHUD')
        e = on_click(w, g, 'Btn_Pause', 0, 0); c = mgr_call(g, e, 'StopTraining', 360, 0); go_screen(g, c, 'WBP_TrainingSetup', 1060, 0)
        e = on_click(w, g, 'Btn_Gift', 0, 420); go_screen(g, e, 'WBP_RewardPopup', 360, 420, remove_self=False, zorder=10)
        e = on_click(w, g, 'Btn_Calendar', 0, 840); go_screen(g, e, 'WBP_RecordPopup', 360, 840, remove_self=False, zorder=10)
        compile_save(w, UIP + '/WBP_TrainingHUD'); L('WBP_TrainingHUD graph ok')
        for nm in ['WBP_RewardPopup', 'WBP_RecordPopup']:
            w, g = wbp_graph(nm)
            for i, b in enumerate(['Btn_X', 'Btn_Close']):
                e = on_click(w, g, b, 0, i * 300)
                rf = node(g, find_tid(g, 'RemovefromParent', 'RemovefromParent'), 360, i * 300)
                link(e, 'then', rf, 'execute')
            compile_save(w, UIP + '/' + nm); L(nm, 'graph ok')
    # ---------------- WBP_Locker ----------------
    if 'locker' in P['steps']:
        w = unreal.load_asset(UIP + '/WBP_Locker')
        mgrc = unreal.load_object(None, MGR_CLS)
        ensure_var(w, 'Mgr', 'obj', mgrc)
        ensure_var(w, 'Selected', 'int'); ensure_var(w, 'Equipped', 'int')
        for nm in ('CardSels', 'CardBadges', 'CardLocks', 'Details'):
            ensure_var(w, nm, 'obj', unreal.CanvasPanel, array=True)
        if P['rebuild']:
            clear_graph(BT.get_graph(w, 'EventGraph'))   # first: old event nodes may call functions rebuilt below
        BT.compile_blueprint(w)
        VIS_ON = 'SelfHitTestInvisible'
        # Refresh: cards (frame / 착용 중 / 잠김), left info text, 보유 count, the equip area
        g = fgraph(w, 'Refresh', P['rebuild'])
        if 'Owned' not in var_names(w, g):
            BT.add_variable(w, 'Owned', 'int', g)
        en = entry(g); en.set_node_pos(IP(0, 0))
        so = node(g, find_tid(g, 'SetOwned', 'SetOwned'), 220, 0); link(en, 'then', so, 'execute'); setv(so, 'Owned', '0')
        fl = node(g, find_tid(g, 'ForLoop', 'Utilities|FlowControl|ForLoop', ['Break']), 480, 0)
        link(so, 'then', fl, 'execute'); setv(fl, 'FirstIndex', '0'); setv(fl, 'LastIndex', '5')
        gmg = get_self(g, 'Mgr', 480, 520)
        gall = get_ext(g, 'bUnlockAll', opin(gmg, 'Mgr'), 700, 520, 'BPHomeManager')
        gsu = get_ext(g, 'SkinUnlocked', opin(gmg, 'Mgr'), 700, 640, 'BPHomeManager')
        gsel = get_self(g, 'Selected', 700, 760); geq = get_self(g, 'Equipped', 700, 860)
        # per card i (= ForLoop Index)
        gi = node(g, find_tid(g, 'Get(acopy)', 'Utilities|Array|Get(acopy)'), 960, 640)
        link(gsu, 'SkinUnlocked', gi, 'Array'); link(fl, 'Index', gi, 'Dimension 1')
        uor = node(g, find_tid(g, 'ORBoolean', 'Math|Boolean|ORBoolean'), 1200, 560); link(gall, 'bUnlockAll', uor, 'A'); link(gi, 'Output', uor, 'B')
        unot = node(g, find_tid(g, 'NOTBoolean', 'Math|Boolean|NOTBoolean'), 1420, 600); link(uor, 'ReturnValue', unot, 'A')
        eqs = node(g, find_tid(g, 'Equal(==)', 'Utilities|Operators|Equal(==)'), 1200, 760); link(fl, 'Index', eqs, 'A'); link(gsel, 'Selected', eqs, 'B')
        eqe = node(g, find_tid(g, 'Equal(==)', 'Utilities|Operators|Equal(==)'), 1200, 880); link(fl, 'Index', eqe, 'A'); link(geq, 'Equipped', eqe, 'B')
        prev, prevpin = fl, 'LoopBody'; x = 800
        for arr, cond in [('CardSels', eqs), ('CardBadges', eqe), ('CardLocks', unot), ('Details', eqs)]:
            ga = get_self(g, arr, x, 220)
            gx = node(g, find_tid(g, 'Get(acopy)', 'Utilities|Array|Get(acopy)'), x + 200, 220)
            link(ga, arr, gx, 'Array'); link(fl, 'Index', gx, 'Dimension 1')
            tv = node(g, find_tid(g, 'ToVisibility(Boolean)', 'Widget|ToVisibility(Boolean)'), x + 200, 340)
            link(cond, 'ReturnValue', tv, 'bIsVisible'); setv(tv, 'TrueVisibility', VIS_ON); setv(tv, 'FalseVisibility', 'Collapsed')
            sv = node(g, find_tid(g, 'SetVisibility', 'Widget|SetVisibility'), x + 440, 0)
            link(prev, prevpin, sv, 'execute'); link(gx, 'Output', sv, 'self'); link(tv, 'ReturnValue', sv, 'InVisibility')
            prev, prevpin = sv, 'then'; x += 640
        br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x, 0); link(prev, prevpin, br, 'execute'); link(uor, 'ReturnValue', br, 'Condition')
        inc = node(g, find_tid(g, 'IncrementInt', 'Math|Integer|IncrementInt'), x + 260, 0)
        gow = node(g, find_tid(g, 'GetOwned', 'GetOwned'), x + 60, 200)
        link(br, 'then', exec_pin(inc), None); link(gow, 'Owned', inc, 'Value')
        # Completed ▷ SetText(OwnedText, "{0} / 6") ▷ equip area
        y = 1200
        gow2 = node(g, find_tid(g, 'GetOwned', 'GetOwned'), 700, y + 200)
        ft = node(g, find_tid(g, 'FormatText', 'Utilities|Text|FormatText'), 900, y + 160); setv(ft, 'Format', '{0} / 6')
        link(gow2, 'Owned', ft, '0')
        got = get_self(g, 'OwnedText', 900, y + 320)
        st = node(g, find_tid(g, 'SetText(Text)', 'Widget|SetText(Text)'), 1200, y)
        link(fl, 'Completed', st, 'execute'); link(got, 'OwnedText', st, 'self'); link(ft, 'Result', st, 'InText')
        gs2 = node(g, find_tid(g, 'Get(acopy)', 'Utilities|Array|Get(acopy)'), 1200, y + 480)
        link(gsu, 'SkinUnlocked', gs2, 'Array'); link(gsel, 'Selected', gs2, 'Dimension 1')
        uo2 = node(g, find_tid(g, 'ORBoolean', 'Math|Boolean|ORBoolean'), 1440, y + 440); link(gall, 'bUnlockAll', uo2, 'A'); link(gs2, 'Output', uo2, 'B')
        lk2 = node(g, find_tid(g, 'NOTBoolean', 'Math|Boolean|NOTBoolean'), 1680, y + 560); link(uo2, 'ReturnValue', lk2, 'A')
        on2 = node(g, find_tid(g, 'Equal(==)', 'Utilities|Operators|Equal(==)'), 1440, y + 640); link(gsel, 'Selected', on2, 'A'); link(geq, 'Equipped', on2, 'B')
        no2 = node(g, find_tid(g, 'NOTBoolean', 'Math|Boolean|NOTBoolean'), 1680, y + 680); link(on2, 'ReturnValue', no2, 'A')
        ce = node(g, find_tid(g, 'ANDBoolean', 'Math|Boolean|ANDBoolean'), 1900, y + 440); link(uo2, 'ReturnValue', ce, 'A'); link(no2, 'ReturnValue', ce, 'B')
        prev = st; x = 1500
        for wname, cond, onv in [('Btn_Equip', ce, 'Visible'), ('EquipOn', on2, VIS_ON), ('EquipLocked', lk2, VIS_ON)]:
            gw_ = get_self(g, wname, x + 260, y + 200)
            tv = node(g, find_tid(g, 'ToVisibility(Boolean)', 'Widget|ToVisibility(Boolean)'), x + 260, y + 300)
            link(cond, 'ReturnValue', tv, 'bIsVisible'); setv(tv, 'TrueVisibility', onv); setv(tv, 'FalseVisibility', 'Collapsed')
            sv = node(g, find_tid(g, 'SetVisibility', 'Widget|SetVisibility'), x + 520, y)
            link(prev, 'then', sv, 'execute'); link(gw_, wname, sv, 'self'); link(tv, 'ReturnValue', sv, 'InVisibility')
            prev = sv; x += 560
        BT.compile_blueprint(w)
        # SelectCard(Index) ▷ Set Selected ▷ Mgr.ApplySkin(Index) (try-on, locked ones too)
        #   ▷ Set TurnYaw (Target Mgr) = Mgr.LockerYaw (the new outfit turns to face the camera again) ▷ Refresh
        g = fgraph(w, 'SelectCard', P['rebuild']); fparam(g, 'Index', 'int')
        en = entry(g); en.set_node_pos(IP(0, 0))
        ss = set_self(g, 'Selected', 240, 0); link(en, 'then', ss, 'execute'); link(en, 'Index', ss, 'Selected')
        gmg = get_self(g, 'Mgr', 240, 220)
        ap = call(g, 'ApplySkin', 'BPHomeManager', 520, 0); link(ss, 'then', ap, 'execute'); link(gmg, 'Mgr', ap, 'self'); link(en, 'Index', ap, 'Index')
        gly = get_ext(g, 'LockerYaw', opin(gmg, 'Mgr'), 800, 220, 'BPHomeManager')
        sty = set_ext(g, 'TurnYaw', opin(gmg, 'Mgr'), 860, 0, 'BPHomeManager'); link(ap, 'then', sty, 'execute'); link(gly, 'LockerYaw', sty, 'TurnYaw')
        rf = call(g, 'Refresh', 'CallFunction|Refresh', 1180, 0); link(sty, 'then', rf, 'execute')
        BT.compile_blueprint(w)
        # event graph (cleared at the start of this step)
        g = BT.get_graph(w, 'EventGraph')
        # Construct ▷ GetActorOfClass(BP_HomeManager) ▷ Set Mgr ▷ Mgr.StartLocker ▷ Set Equipped(Mgr.CurrentSkin) ▷ Set Selected(Equipped)
        #           ▷ Set CardSels / CardBadges / CardLocks / Details (Make Array x6) ▷ Refresh
        cst = node(g, find_tid(g, 'EventConstruct', 'UserInterface|EventConstruct', ['Pre']), 0, 0)
        ga = node(g, find_tid(g, 'GetActorOfClass', 'GetActorOfClass'), 260, 0); setv(ga, 'ActorClass', MGR_CLS); link(cst, 'then', ga, 'execute')
        sm = set_self(g, 'Mgr', 560, 0); link(ga, 'then', sm, 'execute'); link(ga, 'ReturnValue', sm, 'Mgr')
        sl = node(g, find_tid(g, 'StartLocker', 'BPHomeManager|StartLocker'), 820, 0); link(sm, 'then', sl, 'execute'); link(sm, 'Output_Get', sl, 'self')
        gcs = get_ext(g, 'CurrentSkin', opin(sm, 'Output_Get'), 1080, 220, 'BPHomeManager')
        se = set_self(g, 'Equipped', 1120, 0); link(sl, 'then', se, 'execute'); link(gcs, 'CurrentSkin', se, 'Equipped')
        ss = set_self(g, 'Selected', 1380, 0); link(se, 'then', ss, 'execute'); link(se, 'Output_Get', ss, 'Selected')
        prev = ss; x = 1640
        for arr, fmt in [('CardSels', 'Card%dSel'), ('CardBadges', 'Card%dBadge'), ('CardLocks', 'Card%dLock'), ('Details', 'Detail%d')]:
            mk = node(g, find_tid(g, 'MakeArray', 'Utilities|Array|MakeArray'), x, 260)
            for k in range(5):
                BT.add_node_pin(mk)
            for k in range(6):
                gk = get_self(g, fmt % k, x - 220, 260 + k * 90)
                link(gk, fmt % k, mk, '[%d]' % k)
            sa = set_self(g, arr, x + 200, 0); link(prev, 'then', sa, 'execute'); link(mk, 'Array', sa, arr)
            prev = sa; x += 520
        rf = call(g, 'Refresh', 'CallFunction|Refresh', x, 0); link(prev, 'then', rf, 'execute')
        # cards ▷ SelectCard(i)
        for i in range(6):
            e = on_click(w, g, 'Btn_Card%d' % i, 0, 900 + i * 200)
            c = call(g, 'SelectCard', 'CallFunction|SelectCard', 360, 900 + i * 200); link(e, 'then', c, 'execute'); setv(c, 'Index', str(i))
        # 착용하기 ▷ Mgr.EquipSkin(Selected) ▷ Set TurnYaw (Target Mgr) = Mgr.LockerYaw (victory pose faces the camera) ▷ Set Equipped(Selected) ▷ Refresh
        y = 2200
        e = on_click(w, g, 'Btn_Equip', 0, y)
        gmg = get_self(g, 'Mgr', 200, y + 200); gsel = get_self(g, 'Selected', 200, y + 300)
        eqc = call(g, 'EquipSkin', 'BPHomeManager', 400, y); link(e, 'then', eqc, 'execute'); link(gmg, 'Mgr', eqc, 'self'); link(gsel, 'Selected', eqc, 'Index')
        gly = get_ext(g, 'LockerYaw', opin(gmg, 'Mgr'), 680, y + 220, 'BPHomeManager')
        sty = set_ext(g, 'TurnYaw', opin(gmg, 'Mgr'), 720, y, 'BPHomeManager'); link(eqc, 'then', sty, 'execute'); link(gly, 'LockerYaw', sty, 'TurnYaw')
        se2 = set_self(g, 'Equipped', 1040, y); link(sty, 'then', se2, 'execute'); link(gsel, 'Selected', se2, 'Equipped')
        rf = call(g, 'Refresh', 'CallFunction|Refresh', 1300, y); link(se2, 'then', rf, 'execute')
        # turn buttons ▷ Mgr.TurnBunny(-45 / +45)
        for i, (b, d) in enumerate([('Btn_TurnL', '-45.0'), ('Btn_TurnR', '45.0')]):
            y = 2500 + i * 240
            e = on_click(w, g, b, 0, y)
            gmg = get_self(g, 'Mgr', 200, y + 160)
            tb = call(g, 'TurnBunny', 'BPHomeManager', 400, y); link(e, 'then', tb, 'execute'); link(gmg, 'Mgr', tb, 'self'); setv(tb, 'Delta', d)
        # back / 플레이 ▷ Mgr.StopLocker ▷ WBP_Home ▷ remove this screen
        for i, b in enumerate(['Btn_Back', 'Btn_TopPlay']):
            y = 3100 + i * 300
            e = on_click(w, g, b, 0, y)
            gmg = get_self(g, 'Mgr', 200, y + 160)
            stp = node(g, find_tid(g, 'StopLocker', 'BPHomeManager|StopLocker'), 400, y); link(e, 'then', stp, 'execute'); link(gmg, 'Mgr', stp, 'self')
            go_screen(g, stp, 'WBP_Home', 760, y)
        compile_save(w, UIP + '/WBP_Locker'); L('WBP_Locker graph ok', var_names(w))
    # ---------------- BP_Bunny ----------------
    if 'bunny' in P['steps']:
        bb = unreal.load_asset('/Game/_Jelly/Blueprints/BP_Bunny')
        g = BT.get_graph(bb, 'EventGraph')
        bpl = [n for n in BT.find_nodes(g, 'BeginPlay') if isinstance(n, unreal.K2Node_Event)][0]
        then = pin(bpl, 'then', True)
        nxt = [p for p in then.list_connected_pins()]
        if any(p.get_owning_node().get_node_title().startswith('Load Locker') for p in nxt):
            L('BP_Bunny already wears the saved skin - skipped')
        else:
            if len(nxt) != 1:
                raise RuntimeError('BeginPlay then has %d links' % len(nxt))
            first = nxt[0]
            then.break_single_pin_link(first)
            try:
                bx, by = int(bpl.get_editor_property('node_pos_x')), int(bpl.get_editor_property('node_pos_y'))
            except Exception:
                bx, by = 0, 0
            ll = call(g, 'LoadLocker', 'LoadLocker', bx, by + 260)
            link(then, None, ll, 'execute')
            gme = get_ext(g, 'EquippedMesh', opin(ll, 'Locker'), bx + 300, by + 460, 'SG')
            iv = node(g, 'Utilities|IsValid', bx + 560, by + 260)
            link(ll, 'then', iv, 'exec'); link(gme, 'EquippedMesh', iv, 'InputObject')
            ids = [str(t) for t in BT.find_node_types(g, 'GetSkeletalMesh', [])]
            cand = sorted([t for t in ids if t.startswith('Variables|') and t.endswith('|GetSkeletalMesh')], key=len)
            if not cand:
                raise RuntimeError('no SkeletalMesh component getter; got %s' % ids[:12])
            gsk = node(g, cand[0], bx + 560, by + 460)
            sm = node(g, find_tid(g, 'SetSkeletalMeshAsset', 'Components|SkeletalMesh|SetSkeletalMeshAsset'), bx + 860, by + 260)
            link(iv, 'Is Valid', sm, 'execute'); link(opin(gsk, 'SkeletalMesh'), None, sm, 'self'); link(gme, 'EquippedMesh', sm, 'NewMesh')
            link(sm, 'then', first, None); link(iv, 'Is Not Valid', first, None)
            compile_save(bb, '/Game/_Jelly/Blueprints/BP_Bunny')
            L('BP_Bunny wears the saved skin at BeginPlay')
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
