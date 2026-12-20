# build_warmup_panel.py - tutorial warm-up (wind the key = hip circles x5) in the same exercise panel as the squat / oblique practice
# (12/03 evening, HANDOFF 28). Editor Python, not during Play (any map; BP_Player gets no new variables).
# Steps (STEPS on the py line, default all): 'tex', 'widget', 'player', 'save', 'check'
#   + 'text' (not in the default): put TXT['instr'] into the existing ShowWarmupPractice instruction, compile + save WBP_Subtitle only
#     (12/03: the first words '허리에 손을 올리고 골반을 크게 돌려 주세요' ran over the panel edge by a few px -> shorter)
#   'tex'    : Docs/UI_Source/GameHUD/textures/T_GH_Demo_HipCircle.png + T_GH_Icon_HipCircle.png (tools/make_warmup_panel_tex.py)
#              -> /Game/_Jelly/UI/Textures/GameHUD (UI settings like the other T_GH_*)
#   'widget' : WBP_Subtitle events
#              ShowWarmupPractice = Set ExPractice true > Set ExCurrent 0 > Set ExMax 5 > UpdateExercisePanel > panel Icon = T_GH_Icon_HipCircle
#                > DemoImage = T_GH_Demo_HipCircle (match size) > HeaderText "준비 운동" > TitleText "허리 돌리기"
#                > Instruction "손은 허리에, 골반을 크게 돌려 주세요" > Set PanelMoving false > Set PanelT 1 > ApplyPanelLayout
#                > Set PanelAtCenter false   (= ShowObliquePractice with the warm-up pictures and words)
#              UpdateWarmupCount = panel CountText = Format Text "{0} / {1}" (ExCurrent, ExMax)
#   'player' : BP_Player (tutorial only = ManagerRef.IsMainStage false; the main stage keeps the action card)
#              StartWarmup: PlayIdle (self) > [new] Branch (IsMainStage) > True: Show Action Card (as before) / False: ShowWarmupPractice
#              AddWarmup  : Update Cells > [new] Branch (NOT IsMainStage) > True: Set ExCurrent (= WindGauge) > UpdateWarmupCount > (as before)
#              AddWarmup  : (5 of 5) Hide Action Card > [new] Branch (NOT IsMainStage) > True: Hide Gauge (the panel) > (as before)
#   'save'   : compile + node errors of the changed graphs -> save WBP_Subtitle, BP_Player
# Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_warmup_panel.py',encoding='utf-8').read(), {})
# Log 'CLAUDE| BWP', Saved/ClaudeSurvey/wp/build_warmup_panel.json
import unreal, json, os, traceback
ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
from editor_toolset.toolsets.blueprint import _BlueprintCache
R = {'steps': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['steps'].append(s)
    unreal.log('CLAUDE| BWP ' + s)
try:
    STEPS
except NameError:
    STEPS = ['tex', 'widget', 'player', 'save', 'check']
SUB = '/Game/_Jelly/UI/WBP_Subtitle'
PLAYER = '/Game/_Jelly/Blueprints/BP_Player'
TEXP = '/Game/_Jelly/UI/Textures/GameHUD'
SRC = ROOT + 'Docs/UI_Source/GameHUD/textures/'
NEWTEX = ['T_GH_Demo_HipCircle', 'T_GH_Icon_HipCircle']
TXT = {'header': '준비 운동', 'title': '허리 돌리기', 'instr': '손은 허리에, 골반을 크게 돌려 주세요'}
OUTJ = ROOT + 'Saved/ClaudeSurvey/wp/build_warmup_panel.json'
AT = unreal.AssetToolsHelpers.get_asset_tools()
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
def ev_name(n):
    try:
        return str(n.get_editor_property('custom_function_name'))
    except Exception:
        return str(n.get_node_title())
def set_obj_pin(n, pname, path):
    unreal.load_object(None, path)
    p = pin(n, pname); p.set_pin_value(path)
    if path.split('.')[-1] not in str(p.get_pin_value()):
        raise RuntimeError('object pin %s empty (%s)' % (pname, p.get_pin_value()))
def tpath(name):
    return TEXP + '/' + name + '.' + name
def lit_text(g, s, x, y):
    n = node(g, find_tid(g, 'MakeLiteralText', 'MakeLiteralText'), x, y); setv(n, 'Value', s)
    return opin(n, 'ReturnValue')
def panel_part(g, getter, x, y):
    # ExercisePanel.<getter> (a widget of the panel)
    ep = GV(g, 'ExercisePanel', x, y)
    n = node(g, find_tid(g, getter, 'Class|WBPExercisePanel|' + getter), x + 200, y); link(ep, None, n, 'self')
    return dpin(n)
def node_errors(bp, graphs):
    errs = []; total = 0
    for gn in graphs:
        for n in BT.find_nodes(BT.get_graph(bp, gn), ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append([gn, n.get_name(), str(n.get_node_title()), em[:160]])
    return total, errs

def step_tex():
    tasks = []
    for nm in NEWTEX:
        t = unreal.AssetImportTask()
        t.filename = SRC + nm + '.png'; t.destination_path = TEXP; t.destination_name = nm
        t.automated = True; t.save = False; t.replace_existing = True
        tasks.append(t)
    AT.import_asset_tasks(tasks)
    for nm in NEWTEX:
        path = TEXP + '/' + nm
        tx = unreal.load_asset(path)
        if tx is None:
            raise RuntimeError('missing after import ' + path)
        tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tx.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
        tx.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tx.set_editor_property('never_stream', True); tx.set_editor_property('srgb', True)
        unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
        L('tex', nm, tx.blueprint_get_size_x(), tx.blueprint_get_size_y())

def step_widget():
    wbp = unreal.load_asset(SUB)
    g = BT.get_graph(wbp, 'EventGraph')
    have = {ev_name(n): n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent)}
    if 'ShowWarmupPractice' in have and exec_pin(have['ShowWarmupPractice'], True).list_connected_pins():
        L('widget: ShowWarmupPractice already built'); return
    so = have.get('ShowObliquePractice')
    x0, y0 = npos(so) if so else (0, 0)
    y0 += 2600
    for k, nm in enumerate(('ShowWarmupPractice', 'UpdateWarmupCount')):
        if nm not in have:
            BT.add_event(wbp, nm, IP(x0, y0 + k * 900))
    BT.compile_blueprint(wbp); _BlueprintCache.invalidate(wbp)
    g = BT.get_graph(wbp, 'EventGraph')
    evs = {ev_name(n): n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent)}
    e = evs['ShowWarmupPractice']; e.set_node_pos(IP(x0, y0)); x, y = x0 + 300, y0
    a = SET(g, e, 'then', 'ExPractice', x, y, lit='true'); MADE.append(a); x += 300
    b = SET(g, a, 'then', 'ExCurrent', x, y, lit='0'); MADE.append(b); x += 300
    c = SET(g, b, 'then', 'ExMax', x, y, lit='5'); MADE.append(c); x += 300
    u = node(g, 'CallFunction|UpdateExercisePanel', x, y); EX(c, u); x += 300
    prev = u
    for getter, tex, match in (('GetIcon', 'T_GH_Icon_HipCircle', False), ('GetDemoImage', 'T_GH_Demo_HipCircle', True)):
        img = panel_part(g, getter, x - 150, y + 260)
        sb = BT.create_node(g, find_tid(g, 'SetBrushfromTexture', 'Appearance|SetBrushfromTexture'), IP(x + 100, y), unreal.Image.static_class())
        if sb is None:
            raise RuntimeError('could not create Image.SetBrushFromTexture')
        MADE.append(sb)
        EX(prev, sb); link(img, None, sb, 'self'); set_obj_pin(sb, 'Texture', tpath(tex)); setv(sb, 'bMatchSize', 'true' if match else 'false')
        prev = sb; x += 450
    for getter, key in (('GetHeaderText', 'header'), ('GetTitleText', 'title'), ('GetInstruction', 'instr')):
        st = set_text(g, prev, 'then', panel_part(g, getter, x - 150, y + 260), lit_text(g, TXT[key], x, y + 420), x + 150, y); MADE.append(st)
        prev = st; x += 450
    d = SET(g, prev, 'then', 'PanelMoving', x, y, lit='false'); MADE.append(d); x += 300
    f = SET(g, d, 'then', 'PanelT', x, y, lit='1.0'); MADE.append(f); x += 300
    ap = node(g, 'CallFunction|ApplyPanelLayout', x, y); EX(f, ap); x += 300
    h = SET(g, ap, 'then', 'PanelAtCenter', x, y, lit='false'); MADE.append(h)
    # UpdateWarmupCount: CountText = "{0} / {1}" (ExCurrent, ExMax)
    e2 = evs['UpdateWarmupCount']; e2.set_node_pos(IP(x0, y0 + 900)); x, y = x0 + 300, y0 + 900
    ft = node(g, find_tid(g, 'FormatText', 'Utilities|Text|FormatText'), x, y + 300); setv(ft, 'Format', '{0} / {1}')
    link(GV(g, 'ExCurrent', x - 250, y + 300), None, ft, '0'); link(GV(g, 'ExMax', x - 250, y + 420), None, ft, '1')
    st2 = set_text(g, e2, 'then', panel_part(g, 'GetCountText', x, y + 160), opin(ft, 'Result'), x + 450, y); MADE.append(st2)
    BT.compile_blueprint(wbp)
    L('widget: ShowWarmupPractice + UpdateWarmupCount built, nodes', len(MADE))

def step_player():
    bp = unreal.load_asset(PLAYER)
    g = BT.get_graph(bp, 'EventGraph')
    if BT.find_nodes(g, 'ShowWarmupPractice'):
        L('player: already calls ShowWarmupPractice'); return
    allg = list(BT.find_nodes(g, ''))
    evs = {ev_name(n): n for n in allg if isinstance(n, unreal.K2Node_CustomEvent)}
    def walk(ev):
        order, seen, stack = [], set(), [ev]
        while stack:
            n = stack.pop(0)
            if n.get_path_name() in seen:
                continue
            seen.add(n.get_path_name()); order.append(n)
            nx = []
            for p in pins(n, OUT):
                if 'exec' in str(p.get_pin_type_display_string()).lower():
                    nx += [q.get_owning_node() for q in p.list_connected_pins()]
            stack = nx + stack
        return order
    def only_src(n):
        src = exec_pin(n).list_connected_pins()
        if len(src) != 1:
            raise RuntimeError('%s has %d exec inputs' % (n.get_name(), len(src)))
        return src[0]
    sw = walk(evs['StartWarmup'])
    card = [n for n in sw if title(n).startswith('showactioncard')]
    if len(card) != 1:
        raise RuntimeError('StartWarmup Show Action Card x%d' % len(card))
    card = card[0]; src_a = only_src(card)
    aw = walk(evs['AddWarmup'])
    cells = [n for n in aw if title(n).startswith('updatecells')]
    hide = [n for n in aw if title(n).startswith('hideactioncard')]
    if len(cells) != 1 or len(hide) != 1:
        raise RuntimeError('AddWarmup Update Cells x%d, Hide Action Card x%d' % (len(cells), len(hide)))
    cells, hide = cells[0], hide[0]
    def is_main(x, y):
        mr = GV(g, 'ManagerRef', x, y)
        n = node(g, find_tid(g, 'GetIsMainStage', 'Class|BPGameManager|GetIsMainStage'), x + 200, y); link(mr, None, n, 'self')
        return dpin(n)
    def not_main(x, y):
        n = node(g, find_tid(g, 'NOTBoolean', 'Math|Boolean|NOTBoolean'), x + 420, y); link(is_main(x, y), None, n, 'A')
        return opin(n, 'ReturnValue')
    def sub_call(prev, prevpin, fn, x, y):
        n = node(g, find_tid(g, fn, 'Class|WBPSubtitle|' + fn), x, y)
        EX(prev, n, prevpin); link(GV(g, 'SubtitleWidget', x - 200, y + 220), None, n, 'self')
        return n
    # (a) StartWarmup: Branch (IsMainStage) -> True: the card (as before) / False: the warm-up panel
    x, y = npos(card); y += 520
    ba = node(g, 'Utilities|FlowControl|Branch', x - 300, y); link(is_main(x - 760, y + 220), None, ba, 'Condition')
    wp = sub_call(ba, 'else', 'ShowWarmupPractice', x, y + 200)
    # (b) AddWarmup: after Update Cells, tutorial only: Set ExCurrent (WindGauge) -> UpdateWarmupCount
    x, y = npos(cells); y += 520
    bb = node(g, 'Utilities|FlowControl|Branch', x, y); link(not_main(x - 700, y + 220), None, bb, 'Condition')
    se = node(g, find_tid(g, 'SetExCurrent', 'Class|WBPSubtitle|SetExCurrent'), x + 300, y); EX(bb, se, 'then')
    link(GV(g, 'SubtitleWidget', x + 100, y + 220), None, se, 'self'); link(GV(g, 'WindGauge', x + 100, y + 340), None, se, 'ExCurrent')
    uc = sub_call(se, None, 'UpdateWarmupCount', x + 650, y)
    # (c) AddWarmup at 5 of 5: after Hide Action Card, tutorial only: Hide Gauge (= hide the panel)
    x, y = npos(hide); y += 520
    bc = node(g, 'Utilities|FlowControl|Branch', x, y); link(not_main(x - 700, y + 220), None, bc, 'Condition')
    hg = sub_call(bc, 'then', 'HideGauge', x + 350, y)
    # rewire: (a) src_a -> Branch; Branch True -> card   (b)(c) node -> Branch -> ... -> old next
    R['rewired'] = True
    src_a.break_pin_links()
    link(src_a, None, exec_pin(ba), None)
    link(pin(ba, 'then', True), None, exec_pin(card), None)
    for first, br, last in ((cells, bb, uc), (hide, bc, hg)):
        out = exec_pin(first, True)
        dst = out.list_connected_pins()
        if len(dst) != 1:
            raise RuntimeError('%s exec out has %d links' % (first.get_name(), len(dst)))
        dst = dst[0]
        out.break_pin_links()
        link(out, None, exec_pin(br), None)
        link(exec_pin(last, True), None, dst, None)
        link(pin(br, 'else', True), None, dst, None)
        L('player: inserted after', first.get_name(), 'before', dst.get_owning_node().get_name())
    L('player: StartWarmup card', card.get_name(), 'behind Branch IsMainStage; new nodes', len(MADE))

def step_text():
    wbp = unreal.load_asset(SUB)
    g = BT.get_graph(wbp, 'EventGraph')
    evs = {ev_name(n): n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent)}
    cur, hit = evs['ShowWarmupPractice'], None
    for _ in range(60):
        nx = [q.get_owning_node() for q in exec_pin(cur, True).list_connected_pins()] if any('exec' in str(p.get_pin_type_display_string()).lower() for p in pins(cur, OUT)) else []
        if not nx:
            break
        cur = nx[0]
        if title(cur).startswith('settext'):
            tgt = [q.get_owning_node() for q in pin(cur, 'self').list_connected_pins()]
            if tgt and title(tgt[0]).startswith('getinstruction'):
                hit = cur; break
    if hit is None:
        raise RuntimeError('Set Text (Instruction) not found in ShowWarmupPractice')
    src = [q.get_owning_node() for q in pin(hit, 'InText').list_connected_pins()]
    if len(src) != 1 or not title(src[0]).startswith('makeliteraltext'):
        raise RuntimeError('the instruction is not a Make Literal Text')
    old = str(pin(src[0], 'Value').get_pin_value())
    setv(src[0], 'Value', TXT['instr'])
    ok = unreal.get_default_object(unreal.UMGToolSet).call_method('CompileWidgetBlueprint', (wbp,))
    total, errs = node_errors(wbp, ['EventGraph'])
    if errs or 'ERROR' in str(wbp.get_editor_property('status')).upper():
        raise RuntimeError('WBP_Subtitle compile errors - not saved %s' % errs[:3])
    unreal.EditorAssetLibrary.save_asset(SUB, only_if_is_dirty=False)
    L('text: instruction', old, '->', str(pin(src[0], 'Value').get_pin_value()), 'compiled', ok, 'saved')

def step_save():
    wbp = unreal.load_asset(SUB)
    ok = unreal.get_default_object(unreal.UMGToolSet).call_method('CompileWidgetBlueprint', (wbp,))
    total, errs = node_errors(wbp, ['EventGraph'])
    L('WBP_Subtitle compiled', ok, wbp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:5])
    if errs or 'ERROR' in str(wbp.get_editor_property('status')).upper():
        raise RuntimeError('WBP_Subtitle compile errors - not saved')
    unreal.EditorAssetLibrary.save_asset(SUB, only_if_is_dirty=False)
    bp = unreal.load_asset(PLAYER)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    total, errs = node_errors(bp, ['EventGraph'])
    L('BP_Player compiled', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:5])
    if errs or 'ERROR' in str(bp.get_editor_property('status')).upper():
        raise RuntimeError('BP_Player compile errors - not saved')
    unreal.EditorAssetLibrary.save_asset(PLAYER, only_if_is_dirty=False)
    L('saved WBP_Subtitle, BP_Player')

def step_check():
    C = {}
    for nm in NEWTEX:
        t = unreal.load_asset(TEXP + '/' + nm)
        C[nm] = [t.blueprint_get_size_x(), t.blueprint_get_size_y(), str(t.get_editor_property('compression_settings'))] if t else None
    g = BT.get_graph(unreal.load_asset(SUB), 'EventGraph')
    C['sub_events'] = [ev_name(n) for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent) and 'Warmup' in ev_name(n)]
    gp = BT.get_graph(unreal.load_asset(PLAYER), 'EventGraph')
    C['player_calls'] = [str(n.get_node_title()).split('\n')[0] for n in BT.find_nodes(gp, 'Warmup') if not isinstance(n, unreal.K2Node_CustomEvent)]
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
    L('steps', STEPS)
    for s, fn in [('tex', step_tex), ('widget', step_widget), ('player', step_player), ('text', step_text), ('save', step_save), ('check', step_check)]:
        if s in STEPS:
            fn()
    L('DONE errors', len(R['err']))
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
    if MADE:
        if R.get('rewired'):
            L('failed while rewiring - BP_Player NOT saved; do not save it, close the editor without saving it or fix by hand')
        else:
            k = 0
            for n in reversed(MADE):
                try:
                    BT.delete_node(n); k += 1
                except Exception:
                    pass
            L('rollback: deleted', k, 'new nodes (old wires untouched); WBP_Subtitle may still have the empty new events')
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
