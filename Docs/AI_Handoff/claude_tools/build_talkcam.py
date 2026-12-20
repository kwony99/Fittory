# build_talkcam.py - boss intro: a close camera at the bunny's eye level while the bunny and the drone talk (12/03, HANDOFF 27).
# Editor Python, not during Play, on a map WITHOUT a BP_BossArena (L_Art at editor start) -> L_MainStage follows the class defaults.
# BP_BossArena, event StartIntro:
#   after Turn To Player (the bunny turns to the camera, before Delay 0.7 and the first line):
#     Branch (TalkCamOn) -> True: ExitCam Set World Location And Rotation (TalkCamLoc, TalkCamRot, teleport) -> ExitCam Set Field Of View
#     (TalkCamFov) -> Get Actor Of Class (BP_BossArena) -> Set View Target with Blend (this arena = its camera ExitCam, TalkBlend s,
#     Ease In Out, exp 2) -> Delay 0.7 ... / False: -> Delay 0.7 (as before)
#   after Set Phase (1) (the fight starts):
#     Branch (TalkCamOn) -> True: Set View Target with Blend (BossCam = Cam_Boss, FightBlend s, Ease In Out, exp 2) -> Set Input On ...
#     / False: -> Set Input On (as before)
#   ExitCam is the arena's camera that the 4-6 exit already uses (it moves it again there).
# Values (pie_talkcam_preview.py, candidate E): camera 350 in front of the bunny's face (bunny at X 50650, Y 0, face Z 418.5 =
#   Head bone - 10 after build_ground.py), 80 to the side, at the face height, turned 3 up and a bit right so the drone shows up
#   upper right, FOV 45 (a long lens: the bunny as big as at 230 / FOV 60, the drone behind looks big, and the scared fall (about
#   100 back toward the camera) stays in the lower left instead of filling the picture as it did at 230).
# Steps (STEPS on the py line, default all): 'vars', 'graph', 'save', 'check'
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_talkcam.py',encoding='utf-8').read(), {})
# Result: log 'CLAUDE| BTC', Saved/ClaudeSurvey/talkcam/build_talkcam.json
import unreal, json, os, traceback
ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BTC ' + s)
try:
    STEPS
except NameError:
    STEPS = ['vars', 'graph', 'save', 'check']
ARENA = '/Game/_Jelly/Blueprints/BP_BossArena'
ACLS = ARENA + '.BP_BossArena_C'
OUTJ = ROOT + 'Saved/ClaudeSurvey/talkcam/build_talkcam.json'
TALK_LOC = (50300.0, 80.0, 418.5)
TALK_ROT = (0.0, 3.0, -6.9)          # roll, pitch, yaw
TALK_FOV = 45.0
TALK_BLEND = 1.0
FIGHT_BLEND = 1.5
MADE = []
_node0 = node
def node(graph, tid, x, y):
    n = _node0(graph, tid, x, y)
    MADE.append(n)
    return n
def dpin(n):
    for p in pins(n, OUT):
        if 'exec' not in str(p.get_pin_type_display_string()).lower():
            return p
    raise RuntimeError('no data out on ' + str(n.get_node_title()))
def EX(a, b, apin=None, bpin=None):
    pa = pin(a, apin, True) if apin else exec_pin(a, True)
    pb = pin(b, bpin) if bpin else exec_pin(b)
    if not pa.try_create_connection(pb):
        raise RuntimeError('exec link failed %s.%s -> %s.%s' % (a.get_node_title(), pa.get_pin_name(), b.get_node_title(), pb.get_pin_name()))
    return b
def GV(g, var, x, y):
    return dpin(get_self(g, var, x, y))
def title(n):
    return str(n.get_node_title()).lower().replace(' ', '').replace('\n', '')
def npos(n):
    v = BT.get_node_infos([n])[0].position
    return int(v.x), int(v.y)
def exec_outs(n):
    return [p for p in pins(n, OUT) if 'exec' in str(p.get_pin_type_display_string()).lower()]
def chain(ev):
    # every node reached from the event over white exec wires, in walking order
    order, seen, stack = [], set(), [ev]
    while stack:
        n = stack.pop(0)
        k = n.get_path_name()
        if k in seen:
            continue
        seen.add(k); order.append(n)
        nxt = []
        for p in exec_outs(n):
            for q in p.list_connected_pins():
                nxt.append(q.get_owning_node())
        stack = nxt + stack
    return order
def view_blend(g, prev, prevpin, target_pin, blend_var, x, y):
    vt = node(g, 'Game|Player|SetViewTargetwithBlend', x, y)
    EX(prev, vt, prevpin)
    link(pin(node(g, 'Game|GetPlayerController', x - 220, y + 260), 'ReturnValue', True), None, vt, 'self')
    link(target_pin, None, vt, 'NewViewTarget')
    link(GV(g, blend_var, x - 220, y + 380), None, vt, 'BlendTime')
    setv(vt, 'BlendFunc', 'VTBlend_EaseInOut'); setv(vt, 'BlendExp', '2.0')
    return vt

def step_vars():
    bp = unreal.load_asset(ARENA)
    have = var_names(bp)
    for nm, kind in (('TalkCamOn', 'bool'), ('TalkCamLoc', 'Vector'), ('TalkCamRot', 'Rotator'), ('TalkCamFov', 'float'),
                     ('TalkBlend', 'float'), ('FightBlend', 'float')):
        if nm not in have:
            BT.add_variable(bp, nm, kind, None, None)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.load_class(None, ACLS))
    cdo.set_editor_property('TalkCamOn', True)
    cdo.set_editor_property('TalkCamLoc', unreal.Vector(*TALK_LOC))
    cdo.set_editor_property('TalkCamRot', unreal.Rotator(roll=TALK_ROT[0], pitch=TALK_ROT[1], yaw=TALK_ROT[2]))
    cdo.set_editor_property('TalkCamFov', TALK_FOV)
    cdo.set_editor_property('TalkBlend', TALK_BLEND)
    cdo.set_editor_property('FightBlend', FIGHT_BLEND)
    L('vars', [v for v in var_names(bp) if v.startswith(('TalkCam', 'TalkBlend', 'FightBlend'))])

def step_graph():
    bp = unreal.load_asset(ARENA)
    g = BT.get_graph(bp, 'EventGraph')
    if BT.find_nodes(g, 'TalkCamOn'):
        L('graph skipped (TalkCamOn already used)')
        return
    ev = [n for n in BT.find_nodes(g, 'StartIntro') if isinstance(n, unreal.K2Node_CustomEvent)]
    if len(ev) != 1:
        raise RuntimeError('StartIntro event not found once: %d' % len(ev))
    order = chain(ev[0])
    tp = [n for n in order if 'turntoplayer' in title(n)]
    if not tp:
        raise RuntimeError('Turn To Player not in StartIntro')
    tp = tp[0]
    after = order[order.index(tp):]
    sp = [n for n in after if title(n).startswith('setphase')]
    if not sp:
        raise RuntimeError('Set Phase not after Turn To Player')
    sp = sp[0]
    # (a) after Turn To Player
    out_a = exec_pin(tp, True)
    nx_a = out_a.list_connected_pins()
    if len(nx_a) != 1:
        raise RuntimeError('Turn To Player exec out has %d links' % len(nx_a))
    nx_a = nx_a[0]
    x, y = npos(tp); y += 520
    b1 = node(g, 'Utilities|FlowControl|Branch', x + 60, y)
    link(GV(g, 'TalkCamOn', x - 160, y + 200), None, b1, 'Condition')
    cam = GV(g, 'ExitCam', x + 260, y + 220)
    c1 = node(g, find_tid(g, 'SetWorldLocationAndRotation', 'Transformation|SetWorldLocationAndRotation', ctx=cam), x + 460, y)
    EX(b1, c1, 'then'); link(cam, None, c1, 'self')
    link(GV(g, 'TalkCamLoc', x + 260, y + 360), None, c1, 'NewLocation'); link(GV(g, 'TalkCamRot', x + 260, y + 480), None, c1, 'NewRotation')
    setv(c1, 'bTeleport', 'true')
    cam2 = GV(g, 'ExitCam', x + 760, y + 220)
    c2 = node(g, find_tid(g, 'SetFieldOfView', 'Camera|SetFieldOfView', ctx=cam2), x + 960, y)
    EX(c1, c2); link(cam2, None, c2, 'self'); link(GV(g, 'TalkCamFov', x + 760, y + 360), None, c2, 'InFieldOfView')
    ao = node(g, 'Actor|GetActorOfClass', x + 1260, y); EX(c2, ao); setv(ao, 'ActorClass', ACLS)   # = this arena (exec pins)
    vt = view_blend(g, ao, None, pin(ao, 'ReturnValue', True), 'TalkBlend', x + 1700, y)
    # (b) after Set Phase (1)
    out_b = exec_pin(sp, True)
    nx_b = out_b.list_connected_pins()
    if len(nx_b) != 1:
        raise RuntimeError('Set Phase exec out has %d links' % len(nx_b))
    nx_b = nx_b[0]
    x, y = npos(sp); y += 520
    b2 = node(g, 'Utilities|FlowControl|Branch', x + 60, y)
    link(GV(g, 'TalkCamOn', x - 160, y + 200), None, b2, 'Condition')
    vt2 = view_blend(g, b2, 'then', GV(g, 'BossCam', x + 280, y + 220), 'FightBlend', x + 520, y)
    # every new node is made and wired inside -> now cut the two old white wires and put the new pieces in between
    R['rewired'] = True
    out_a.break_pin_links()
    link(out_a, None, exec_pin(b1), None)
    link(exec_pin(vt, True), None, nx_a, None)
    link(pin(b1, 'else', True), None, nx_a, None)
    L('talk cam inserted after', tp.get_name(), 'before', nx_a.get_owning_node().get_name())
    out_b.break_pin_links()
    link(out_b, None, exec_pin(b2), None)
    link(exec_pin(vt2, True), None, nx_b, None)
    link(pin(b2, 'else', True), None, nx_b, None)
    L('fight cam inserted after', sp.get_name(), 'before', nx_b.get_owning_node().get_name(), 'nodes', len(MADE))

def node_errors(bp):
    errs = []; total = 0
    for n in BT.find_nodes(BT.get_graph(bp, 'EventGraph'), ''):
        total += 1
        try:
            js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
            em = json.loads(js).get('ErrorMsg', '') if js else ''
        except Exception as ex:
            em = 'probe failed %s' % ex
        if em:
            errs.append([n.get_name(), str(n.get_node_title()), em[:160]])
    return total, errs

def step_save():
    bp = unreal.load_asset(ARENA)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    total, errs = node_errors(bp)
    L('compile status', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:6])
    if errs or 'ERROR' in str(bp.get_editor_property('status')).upper():
        raise RuntimeError('compile errors - not saved')
    unreal.EditorAssetLibrary.save_asset(ARENA, only_if_is_dirty=False)
    L('saved', ARENA)

def step_check():
    cdo = unreal.get_default_object(unreal.load_class(None, ACLS))
    C = {k: str(cdo.get_editor_property(k)) for k in ('TalkCamOn', 'TalkCamLoc', 'TalkCamRot', 'TalkCamFov', 'TalkBlend', 'FightBlend')}
    g = BT.get_graph(unreal.load_asset(ARENA), 'EventGraph')
    C['talkcamon_nodes'] = len(BT.find_nodes(g, 'TalkCamOn'))
    C['viewblend_nodes'] = len([n for n in BT.find_nodes(g, 'ViewTarget')])
    dirty = []
    for fn in ('get_dirty_content_packages', 'get_dirty_map_packages'):
        dirty += [p.get_name() for p in getattr(unreal.EditorLoadingAndSavingUtils, fn)()]
    C['dirty'] = dirty
    C['world'] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    R['check'] = C
    L('check', json.dumps(C, ensure_ascii=False))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, ACLS)) and any(s in STEPS for s in ('vars', 'graph', 'save')):
        raise RuntimeError('the open map %s has a BP_BossArena - open L_Art first' % W.get_name())
    L('steps', STEPS, 'world', W.get_name())
    for s, fn in [('vars', step_vars), ('graph', step_graph), ('save', step_save), ('check', step_check)]:
        if s in STEPS:
            fn()
    L('DONE errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
    if MADE and 'graph' in STEPS:
        if R.get('rewired'):
            L('failed while rewiring - BP_BossArena NOT saved; do not save it, close the editor without saving it or fix by hand')
        else:
            k = 0
            for n in reversed(MADE):
                try:
                    BT.delete_node(n); k += 1
                except Exception:
                    pass
            L('rollback: deleted', k, 'new nodes (old wires untouched)')
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
