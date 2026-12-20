# build_stage_pause.py - stage pause (12/15 밤, HANDOFF 74). Design: Docs/AI_Handoff/specs/2026-12-15-stage-pause-design.md
# Editor Python, NOT during Play, with L_Home open (BP_GameManager is placed in L_JellyRoom / L_MainStage).
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_stage_pause.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# User 20:38 12/15: "스테이지 게임 중간에 게임 일시정지하는 버튼이 리모컨과 키보드에 없는것 같아. 에디터에서 esc는 게임을 끄는거여서 다른걸로
#   해줘도 좋아. 일시정지 시에 게임이 멈추고 계속 플레이하기랑 홈으로 돌아가기 기능도 넣자." 20:44 "이대로 좋다. 이렇게 진행하자"
# Steps (P['steps'], each re-runnable: what is already there is only reported):
#   'check'  read only: the state below
#   'ui'     WBP_StagePause (/Game/_Jelly/UI) from Docs/UI_Source/StagePause/spec/spec_WBP_StagePause.json with build_home_ui.py
#            (the training HUD's PausePopup: dim + "‖ 일시정지" + orange "▶ 계속 플레이하기" Btn_Resume + "🏠 홈으로 돌아가기" Btn_Home)
#   'gm'     BP_GameManager: variable PauseWidget (WBP_StagePause), events
#              ResumeGame: IsValid (PauseWidget) ▷ Remove from Parent ▷ Set PauseWidget (none) ▷ / Not Valid ▷ Set Game Paused (false)
#                          ▷ Set Input Mode Game Only ▷ Set Show Mouse Cursor (false) ▷ Print (log)
#              PauseKey:   Branch (Is Game Paused) True ▷ ResumeGame / False ▷ Branch (GameOverShown) False ▷ IsValid (PlayerRef) ▷
#                          Branch (RunStarted OR BossActive OR PlayerRef.IsWarmingUp) True ▷ Set Game Paused (true) ▷ Create Widget
#                          (WBP_StagePause, Get Player Controller 0) ▷ Set PauseWidget ▷ Add to Viewport (ZOrder 100) ▷ Set Input Mode
#                          Game And UI ▷ Set Show Mouse Cursor (true) ▷ Print (log)
#              GoHomeFromPause: Set Game Paused (false) ▷ Open Level (by Name) L_Home
#            keys Backspace and Escape (Pressed, Execute when Paused) ▷ PauseKey; Branch (Is Game Paused) False ▷ in front of the
#            OSC handler OnOscMessageReceived_Event and SkipKey (the camera moves and the skip do nothing while paused)
#   'widget' WBP_StagePause: Btn_Resume On Clicked ▷ Get Actor Of Class (BP_GameManager) ▷ ResumeGame, Btn_Home ▷ ... GoHomeFromPause
#   'save'   compile both, node errors 0, state complete -> save BP_GameManager and WBP_StagePause
# A step that fails half way leaves unsaved changes: reload_from_disk.py (BP_GameManager), then run again.
# Log 'CLAUDE| PAU', Saved/ClaudeSurvey/pause/build_<steps>.json
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| PAU ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['check'])
GM = '/Game/_Jelly/Blueprints/BP_GameManager'
GM_CLS = GM + '.BP_GameManager_C'
PW = '/Game/_Jelly/UI/WBP_StagePause'
PW_CLS = PW + '.WBP_StagePause_C'
OUTD = ROOT + 'Saved/ClaudeSurvey/pause/'
GATED = ['OnOscMessageReceived_Event', 'SkipKey']
KEYS = ['BackSpace', 'Escape']
KEY_TID = {'BackSpace': 'Input|KeyboardEvents|Backspace', 'Escape': 'Input|KeyboardEvents|Escape'}

def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '').lower()
def nexts(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]
def eg(path):
    return BT.get_graph(unreal.load_asset(path), 'EventGraph')
def events(g):
    out = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_CustomEvent):
            out.setdefault(str(n.get_node_title()).split('\n')[0].strip(), []).append(n)
    return out
def one_event(g, name):
    e = events(g).get(name, [])
    if len(e) != 1:
        raise RuntimeError('event %s found %d times' % (name, len(e)))
    return e[0]
def keys_of(g):
    out = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_InputKey):
            out.setdefault(str(n.get_editor_property('input_key').get_editor_property('key_name')), []).append(n)
    return out
def npos(n):
    v = BT.get_node_infos([n])[0].position
    return int(v.x), int(v.y)
def lowest_y(g):
    ys = [npos(n)[1] for n in BT.find_nodes(g, '')]
    return max(ys) if ys else 0
def call_tid(g, name):
    want = name.lower()
    ids = [str(t) for t in BT.find_node_types(g, name, [])]
    cand = sorted([t for t in ids if t.startswith('CallFunction|') and t.split('|')[-1].replace(' ', '').lower() == want], key=len)
    if not cand:
        raise RuntimeError('no call node for %s; got %s' % (name, ids[:10]))
    return cand[0]
def GV(g, var, x, y):
    n = get_self(g, var, x, y)
    for p in pins(n, OUT):
        if not is_exec(p):
            return p
    raise RuntimeError('no data out on Get ' + var)
def data_out(n):
    return [p for p in pins(n, OUT) if not is_exec(p)][0]
def chain(ev):
    return [title(m) for m in owned_nodes(ev) if has_exec(m)]
def EX(a, ap, b):
    link(pin(a, ap, True) if ap else exec_pin(a, True), None, exec_pin(b), None)
    return b
def pc_node(g, x, y):
    n = node(g, find_tid(g, 'GetPlayerController', 'Game|GetPlayerController'), x, y)
    return opin(n, 'ReturnValue')
def bool_in(n):
    # the one bool data input of a setter like Set Show Mouse Cursor (not the target)
    for p in pins(n, IN):
        if not is_exec(p) and str(p.get_pin_name()) != 'self':
            return p
    raise RuntimeError('no value pin on ' + str(n.get_node_title()))
def paused_node(g, x, y):
    return opin(node(g, find_tid(g, 'IsGamePaused', 'Game|IsGamePaused'), x, y), 'ReturnValue')
def set_paused(g, prev, prevpin, on, x, y):
    n = node(g, find_tid(g, 'SetGamePaused', 'Game|SetGamePaused'), x, y)
    if prev is not None:
        link(pin(prev, prevpin, True) if prevpin else exec_pin(prev, True), None, exec_pin(n), None)
    setv(n, 'bPaused', 'true' if on else 'false')
    return n
def cursor(g, prev, on, x, y):
    n = node(g, 'Class|PlayerController|SetShowMouseCursor', x, y)
    EX(prev, None, n)
    link(pc_node(g, x - 200, y + 220), None, n, 'self')
    bool_in(n).set_pin_value('true' if on else 'false')
    return n
def log(g, prev, text, x, y):
    ps = node(g, find_tid(g, 'PrintString', 'PrintString'), x, y)
    EX(prev, None, ps)
    setv(ps, 'InString', text); setv(ps, 'bPrintToScreen', 'false'); setv(ps, 'bPrintToLog', 'true')
    return ps

# ---------------- ui ----------------
def step_ui():
    cfg = {'P': {'only': ['WBP_StagePause'], 'fresh': False, 'save': True, 'ui_dir': '/Game/_Jelly/UI',
                 'spec_dir': ROOT + 'Docs/UI_Source/StagePause/spec/'}}
    exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_home_ui.py', encoding='utf-8').read(), cfg)
    if not EAL.does_asset_exist(PW):
        raise RuntimeError('WBP_StagePause not made (see the HUI log)')
    L('ui: WBP_StagePause made / updated')

# ---------------- gm ----------------
def ensure_event(bp, g, name, y):
    if name not in events(g):
        BT.add_event(bp, name, IP(0, y))
        L('gm: event', name, 'added')
    return one_event(g, name)
def build_resume(g, ev):
    x, y = npos(ev)
    vb, vok, vno = valid_branch(g, ev, 'then', GV(g, 'PauseWidget', x + 60, y + 220), x + 300, y)
    rf = node(g, find_tid(g, 'RemovefromParent', 'Widget|RemovefromParent'), x + 700, y - 200)
    link(pin(vb, vok, True), None, exec_pin(rf), None)
    link(GV(g, 'PauseWidget', x + 500, y + 20), None, rf, 'self')
    sw = SET(g, rf, 'then', 'PauseWidget', x + 1000, y - 200)
    sp = set_paused(g, sw, 'then', False, x + 1300, y)
    link(pin(vb, vno, True), None, exec_pin(sp), None)
    gi = node(g, find_tid(g, 'SetInputModeGameOnly', 'Input|SetInputModeGameOnly'), x + 1600, y)
    EX(sp, None, gi)
    link(pc_node(g, x + 1400, y + 240), None, gi, 'PlayerController')
    cu = cursor(g, gi, False, x + 1950, y)
    log(g, cu, 'stage pause off (ResumeGame)', x + 2250, y)
def build_pausekey(g, ev):
    x, y = npos(ev)
    b0 = branch(g, ev, 'then', paused_node(g, x + 100, y + 200), x + 300, y)
    rs = node(g, call_tid(g, 'ResumeGame'), x + 650, y - 220)
    link(pin(b0, 'then', True), None, exec_pin(rs), None)
    b1 = branch(g, b0, 'else', GV(g, 'GameOverShown', x + 450, y + 200), x + 650, y)
    vb, vok, _ = valid_branch(g, b1, 'else', GV(g, 'PlayerRef', x + 800, y + 220), x + 1000, y)
    pr = GV(g, 'PlayerRef', x + 1100, y + 520)
    warm = data_out(ext(g, 'Class|BPPlayer|GetIsWarmingUp', pr, x + 1300, y + 520))
    cond = bool_or(g, bool_or(g, GV(g, 'RunStarted', x + 1300, y + 300), GV(g, 'BossActive', x + 1300, y + 400), x + 1500, y + 340),
                   warm, x + 1700, y + 400)
    b2 = branch(g, vb, vok, cond, x + 1900, y)
    sp = set_paused(g, b2, 'then', True, x + 2200, y)
    cw = node(g, find_tid(g, 'CreateWidget', 'UserInterface|CreateWidget'), x + 2500, y)
    EX(sp, None, cw)
    set_cls(cw, 'Class', PW_CLS)
    link(pc_node(g, x + 2300, y + 260), None, cw, 'OwningPlayer')
    sw = SET(g, cw, 'then', 'PauseWidget', x + 2850, y, val=opin(cw, 'ReturnValue'))
    av = node(g, find_tid(g, 'AddtoViewport', 'UserInterface|Viewport|AddtoViewport'), x + 3150, y)
    EX(sw, None, av)
    link(GV(g, 'PauseWidget', x + 2950, y + 240), None, av, 'self')
    setv(av, 'ZOrder', '100')
    gu = node(g, find_tid(g, 'SetInputModeGameAndUI', 'Input|SetInputModeGameAndUI'), x + 3450, y)
    EX(av, None, gu)
    link(pc_node(g, x + 3250, y + 260), None, gu, 'PlayerController')
    cu = cursor(g, gu, True, x + 3800, y)
    log(g, cu, 'stage pause on (PauseKey)', x + 4100, y)
def build_home(g, ev):
    x, y = npos(ev)
    sp = set_paused(g, ev, 'then', False, x + 300, y)
    ol = node(g, find_tid(g, 'OpenLevel(byName)', 'OpenLevel(byName)'), x + 600, y)
    EX(sp, None, ol)
    setv(ol, 'LevelName', 'L_Home')
def ext(g, tid, self_pin, x, y):
    n = node(g, tid, x, y)
    link(self_pin, None, n, 'self')
    return n
def gated(g, name):
    ev = one_event(g, name)
    nx = nexts(exec_pin(ev, True))
    if len(nx) == 1 and isinstance(nx[0], unreal.K2Node_IfThenElse):
        src = nexts(pin(nx[0], 'Condition'))
        if src and title(src[0]) == 'isgamepaused':
            return True
    return False
def gate(g, name):
    if gated(g, name):
        L('gm: %s already behind Branch (Is Game Paused)' % name); return
    ev = one_event(g, name)
    out = exec_pin(ev, True)
    nx = nexts(out)
    if len(nx) != 1:
        raise RuntimeError('%s then goes to %s' % (name, [title(m) for m in nx]))
    first = nx[0]
    x, y = npos(ev)
    out.break_pin_links()
    br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x + 40, y - 260)
    link(paused_node(g, x - 180, y - 160), None, br, 'Condition')
    link(out, None, exec_pin(br), None)
    link(pin(br, 'else', True), None, exec_pin(first), None)
    L('gm: %s ▷ Branch (Is Game Paused) False ▷ %s' % (name, title(first)))
def step_gm():
    if not EAL.does_asset_exist(PW):
        raise RuntimeError('run step ui first')
    bp = unreal.load_asset(GM)
    g = BT.get_graph(bp, 'EventGraph')
    cls = unreal.load_class(None, PW_CLS)
    ensure_var(bp, 'PauseWidget', 'obj', cls=cls)
    y0 = lowest_y(g) + 2400
    evs = {}
    for k, name in enumerate(['ResumeGame', 'PauseKey', 'GoHomeFromPause']):
        evs[name] = ensure_event(bp, g, name, y0 + 900 * k)
    for name, fn in (('ResumeGame', build_resume), ('PauseKey', build_pausekey), ('GoHomeFromPause', build_home)):
        ev = evs[name]
        if exec_pin(ev, True).list_connected_pins():
            L('gm: %s already has a body %s' % (name, chain(ev))); continue
        fn(g, ev)
        L('gm: %s built %s' % (name, chain(ev)))
    ks = keys_of(g)
    x, y = npos(evs['PauseKey'])
    for i, k in enumerate(KEYS):
        if ks.get(k):
            n = ks[k][0]
            L('gm: key', k, 'already there ->', [title(m) for m in nexts(pin(n, 'Pressed', True))]); continue
        n = node(g, KEY_TID[k], x - 900, y + 400 + 260 * i)
        n.set_editor_property('execute_when_paused', True)
        c = node(g, call_tid(g, 'PauseKey'), x - 560, y + 400 + 260 * i)
        link(n, 'Pressed', c, 'execute')
        L('gm: key', k, 'Pressed (Execute when Paused) ▷ PauseKey')
    for name in GATED:
        gate(g, name)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    L('gm: compiled', bp.get_editor_property('status'))

# ---------------- widget ----------------
def step_widget():
    w = unreal.load_asset(PW)
    g = BT.get_graph(w, 'EventGraph')
    for btn, fn, y in (('Btn_Resume', 'ResumeGame', 0), ('Btn_Home', 'GoHomeFromPause', 500)):
        have = [n for n in BT.find_nodes(g, btn) if isinstance(n, unreal.K2Node_ComponentBoundEvent)]
        if have and exec_pin(have[0], True).list_connected_pins():
            L('widget: %s already ▷ %s' % (btn, chain(have[0]))); continue
        e = bind_event(w, g, btn, 'OnClicked', 0, y)
        ga = node(g, find_tid(g, 'GetActorOfClass', 'Actor|GetActorOfClass'), 350, y)
        set_cls(ga, 'ActorClass', GM_CLS)
        c = node(g, 'Class|BPGameManager|' + fn, 750, y)
        if has_exec(ga):
            EX(e, None, ga); EX(ga, None, c)
        else:
            EX(e, None, c)
        link(opin(ga, 'ReturnValue'), None, c, 'self')
        L('widget: %s On Clicked ▷ Get Actor Of Class (BP_GameManager) ▷ %s' % (btn, fn))
    unreal.BlueprintEditorLibrary.compile_blueprint(w)

# ---------------- check / save ----------------
def state():
    st = {}
    g = eg(GM)
    ev = events(g)
    for name in ('PauseKey', 'ResumeGame', 'GoHomeFromPause'):
        st[name] = chain(ev[name][0]) if name in ev else None
    ks = keys_of(g)
    st['keys'] = {k: [[title(m) for m in nexts(pin(n, 'Pressed', True))] + ['paused_ok' if n.get_editor_property('execute_when_paused') else 'NOT_paused']
                      for n in ks.get(k, [])] for k in KEYS}
    st['gates'] = {}
    for name in GATED:
        try:
            st['gates'][name] = gated(g, name)
        except Exception as ex:
            st['gates'][name] = 'ERR %s' % ex
    try:
        cdo = unreal.get_default_object(unreal.load_class(None, GM_CLS))
        cdo.get_editor_property('PauseWidget'); st['PauseWidget'] = True
    except Exception:
        st['PauseWidget'] = False
    if EAL.does_asset_exist(PW):
        wg = eg(PW)
        st['widget'] = {}
        for btn in ('Btn_Resume', 'Btn_Home'):
            have = [n for n in BT.find_nodes(wg, btn) if isinstance(n, unreal.K2Node_ComponentBoundEvent)]
            st['widget'][btn] = chain(have[0]) if have else None
    else:
        st['widget'] = None
    return st
def complete(st):
    return (st['PauseKey'] and 'setgamepaused' in st['PauseKey'] and 'createwidget' in st['PauseKey'] and 'resumegame' in st['PauseKey']
            and st['ResumeGame'] and any('gameonly' in t.replace('_', '') for t in st['ResumeGame'])   # title SetInputMode_GameOnly
            and st['GoHomeFromPause'] and 'openlevel(byname)' in st['GoHomeFromPause']
            and all(st['keys'][k] == [['pausekey', 'paused_ok']] for k in KEYS)
            and all(v is True for v in st['gates'].values()) and st['PauseWidget']
            and st['widget'] and st['widget']['Btn_Resume'] and st['widget']['Btn_Resume'][-1] == 'resumegame'
            and st['widget']['Btn_Home'] and st['widget']['Btn_Home'][-1] == 'gohomefrompause')
def node_errors(bp):
    errs, total = [], 0
    for gname in ('EventGraph',):
        for n in BT.find_nodes(BT.get_graph(bp, gname), ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append([n.get_name(), str(n.get_node_title()).split('\n')[0], em[:160]])
    return total, errs
def step_check():
    st = state(); R['state'] = st
    L('state', json.dumps(st, ensure_ascii=False), 'complete', bool(complete(st)))
def step_save():
    for path in (GM, PW):
        bp = unreal.load_asset(path)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        total, errs = node_errors(bp)
        L(path.split('/')[-1], 'compile', bp.get_editor_property('status'), 'nodes', total, 'errors', len(errs), errs[:6])
        if errs or 'ERROR' in str(bp.get_editor_property('status')).upper():
            raise RuntimeError('%s not saved: %s' % (path, errs[:3]))
    st = state(); R['state'] = st
    L('state', json.dumps(st, ensure_ascii=False))
    if not complete(st):
        raise RuntimeError('state not complete - not saved')
    for path in (GM, PW):
        L('saved', path.split('/')[-1], EAL.save_asset(path, only_if_is_dirty=False))

STEP_FN = {'check': step_check, 'ui': step_ui, 'gm': step_gm, 'widget': step_widget, 'save': step_save}
for s_name in STEPS:
    try:
        L('step', s_name)
        STEP_FN[s_name]()
    except Exception as ex:
        R['err'].append('%s: %s\n%s' % (s_name, ex, traceback.format_exc()))
        L('ERROR in', s_name, ex, traceback.format_exc().replace('\n', ' / ')[-700:])
        break
os.makedirs(OUTD, exist_ok=True)
with open(OUTD + 'build_' + '_'.join(STEPS) + '.json', 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(R['err']))
