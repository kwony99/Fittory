# train_order_skip.py - 훈련소 polish (12/15 오후 4, HANDOFF 70). Editor Python, NOT during Play, with L_MainStage open (no
#   BP_HomeManager in it -> L_Home follows the class defaults when it opens again; L_Home.umap has no BaseRoutine saved).
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/train_order_skip.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# User 17:37 (4 photos): "기본 순서를 스쿼트, 점프 스쿼트, 오블리크, 크로스 크런치로 (런지는 실제 스테이지에 없음)" · "훈련소에서 리모컨 혹은
#   키보드로 스킵을 누르면 훈련소가 끝나 버려 -> 한 동작의 훈련이 다 채워지면서 다음 동작으로" · "오블리크 동작은 운동 추가란에 안 보여" ·
#   "훈련소의 오블리크 사진이 윗몸일으키기 같아 -> 오블리크 이미지로"
# Steps (P['steps']):
#   'check'   read only: BaseRoutine, the SkipKey chain, AddIds + the add rows, the oblique pictures (size, who uses them)
#   'icons'   T_UI_Ex_Oblique + T_UI_ExSq_Oblique imported over themselves from Docs/UI_Source/Training/textures (made by
#             Docs/UI_Source/GameHUD/tools/make_team_oblique_icon.py = the team's standing oblique pictogram), own settings kept;
#             WBP_TrainingHUD BannerEx3Icon (the big picture at the top while training) refitted into BannerEx6Icon's box
#   'routine' BP_HomeManager class default BaseRoutine [0, 1, 2, 3] -> [0, 1, 3, 6] (스쿼트 · 점프 스쿼트 · 오블리크 · 크로스 크런치)
#   'skip'    BP_HomeManager event SkipKey (Ctrl+Space and the remote's skip call it): Branch (TrainOn) True -> FinishExit becomes
#             -> SkipExercise (the N key's function: the exercise's count filled (two-sided = both sides), BeginSwitch -> "해냈다!
#             … 다음은 …" 2 s -> next exercise; on the last one -> 훈련 완료 3 s later. It does nothing while switching, paused,
#             a popup is open or the routine is done)
#   'addlist' WBP_TrainingSetup 운동 추가: 6 rows in the order ORDER (game moves first), a 6th row Btn_Ex5 again (copy of Btn_Ex4 +
#             the click / hover handlers rows 0 .. 4 have), icons / names / counts moved with their exercise (oblique = fitted
#             T_UI_Ex_Oblique), AddIds = ORDER, ExScroll_Size 540.4 -> 646.7
#   'rowpics' the six add-row pictures set again from ROW_PIC (plain numbers) - the first 12/15 run copied brush structs that
#             stayed linked to their source rows and left rows 4 / 5 with the jump squat / oblique pictures
#   'save'    (part of each changing step) compile, node errors 0, save
# Log 'CLAUDE| TOS', result Saved/ClaudeSurvey/train/order_skip_<steps>.json
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
NS = {'P': {'steps': []}}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_boss_moves.py', encoding='utf-8').read(), NS)   # helpers only (no steps)
for _k in ('BT', 'UMG', 'EAL', 'AT', 'HT', 'SRC_TR', 'IN', 'OUT', 'pin', 'pins', 'opin', 'link', 'setv', 'node', 'find_tid', 'call',
           'branch', 'get_self', 'set_self', 'get_ext', 'node_try', 'apin', 'bind_event', 'node_xy', 'exec_pin', 'refresh_types',
           'wbp_widgets', 'cdo_of', 'clone', 'fit_icon', 'set_text', 'offsets', 'tex_settings', 'node_errors'):
    globals()[_k] = NS[_k]
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| TOS ' + s)
NS['L'] = L
def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '').lower()
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['check'])
OUTD = ROOT + 'Saved/ClaudeSurvey/train/'
MGR = '/Game/_Jelly/Home/Blueprints/BP_HomeManager'
SETUPW = '/Game/_Jelly/Home/UI/WBP_TrainingSetup'
HUDW = '/Game/_Jelly/Home/UI/WBP_TrainingHUD'
OLD_BASE, NEW_BASE = [0, 1, 2, 3], [0, 1, 3, 6]
OLD_ADD, ORDER = [0, 4, 2, 1, 6], [0, 1, 3, 6, 4, 2]     # add list: 스쿼트 · 점프 스쿼트 · 오블리크 · 크로스 크런치 · 와이드 스쿼트 · 런지
ROW_STEP = 106.3
SCROLL_H4 = 434.0669860839844                           # 4 rows (build_boss_moves.py) -> 6 rows = + 2 x 106.3
ICONS = ['T_UI_Ex_Oblique', 'T_UI_ExSq_Oblique']
# each exercise's add-row picture: texture + place in the row (offsets left, top, width, height), as the rows had them on 12/15
# (the oblique one = T_UI_Ex_Oblique fitted into the lunge picture's box: centre 83.8, 42.5, height 58.6)
ROW_PIC = {0: ('T_UI_Ex_Squat', (59.3, 13.2, 49.1, 58.6)), 4: ('T_UI_Ex_WideSquat', (53.5, 13.2, 60.6, 58.6)),
           2: ('T_UI_Ex_Lunge', (54.5, 13.2, 58.6, 58.6)), 1: ('T_UI_Ex_JumpSquat', (56.6, 13.2, 54.4, 58.6)),
           6: ('T_UI_Ex_CrossCrunch', (68.4, 13.2, 30.8, 58.6))}
OBL_BOX = (83.8, 42.5, 58.6, 58.6)
def set_pic(img, tex_name, off4):
    # a fresh brush value each time (12/15: brush / layout structs read from one widget and written to another stayed linked to
    # the first widget, so rows 4 / 5 got the pictures their source rows had been given meanwhile)
    tex = unreal.load_asset(HT + '/' + tex_name)
    br = img.get_editor_property('brush')
    br.set_editor_property('resource_object', tex)
    isz = br.get_editor_property('image_size')
    isz.set_editor_property('x', off4[2]); isz.set_editor_property('y', off4[3])
    br.set_editor_property('image_size', isz)
    img.set_editor_property('brush', br)
    sl = img.get_editor_property('slot'); ld = sl.get_editor_property('layout_data'); off = ld.get_editor_property('offsets')
    off.left, off.top, off.right, off.bottom = off4
    ld.set_editor_property('offsets', off); sl.set_editor_property('layout_data', ld)
def row_pics(W):
    for k, ex in enumerate(ORDER):
        if ex in ROW_PIC:
            set_pic(W['Ex%dIcon' % k], *ROW_PIC[ex])
        else:
            fit_icon(W['Ex%dIcon' % k], 'T_UI_Ex_Oblique', OBL_BOX)
ORANGE, WHITE = '(R=0.838,G=0.342,B=0.034,A=1.0)', '(R=1.0,G=1.0,B=1.0,A=1.0)'   # = build_setup2_logic.py

def mgr_cdo():
    return cdo_of(unreal.load_asset(MGR))
def ex_texts():
    c = mgr_cdo()
    return [str(x) for x in c.get_editor_property('ExNames')], [str(x) for x in c.get_editor_property('ExCounts')]
def skip_chain(g):
    ev = [n for n in BT.find_nodes(g, 'SkipKey') if isinstance(n, unreal.K2Node_CustomEvent)]
    if len(ev) != 1:
        raise RuntimeError('SkipKey event found %d times' % len(ev))
    q = exec_pin(ev[0], True).list_connected_pins()
    br = q[0].get_owning_node() if len(q) == 1 else None
    if br is None or not title(br).startswith('branch'):
        raise RuntimeError('SkipKey is not followed by a Branch')
    cs = br and [p.get_owning_node() for p in pin(br, 'then', True).list_connected_pins()]
    return ev[0], br, cs
def setup_rows(W):
    out = {}
    for k in range(6):
        if 'Btn_Ex%d' % k not in W:
            out[k] = None; continue
        ic = W['Ex%dIcon' % k]
        ro = ic.get_editor_property('brush').get_editor_property('resource_object')
        out[k] = {'name': str(W['Ex%dName' % k].get_editor_property('text')), 'count': str(W['Ex%dCount' % k].get_editor_property('text')),
                  'icon': ro.get_name() if ro else None, 'y': round(offsets(W['Btn_Ex%d' % k])[1], 1)}
    return out
def bound(g, k, dname):
    key = ('on' + dname + '(btn_ex%d)' % k).lower()
    return [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_ComponentBoundEvent) and key in title(n).replace(' ', '').lower()]
def state():
    st = {'BaseRoutine': list(mgr_cdo().get_editor_property('BaseRoutine'))}
    g = BT.get_graph(unreal.load_asset(MGR), 'EventGraph')
    ev, br, cs = skip_chain(g)
    st['skipkey_true'] = [title(n) for n in cs]
    wbp = unreal.load_asset(SETUPW)
    W = wbp_widgets(wbp)
    st['AddIds'] = list(cdo_of(wbp).get_editor_property('AddIds'))
    st['rows'] = setup_rows(W)
    gs = BT.get_graph(wbp, 'EventGraph')
    st['handlers'] = {k: [d for d in ('Clicked', 'Hovered', 'Unhovered') if bound(gs, k, d)] for k in range(6)}
    st['scroll_h'] = round(W['ExScroll_Size'].get_editor_property('height_override'), 1)
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    st['icons'] = {}
    for nm in ICONS:
        t = unreal.load_asset(HT + '/' + nm)
        refs = ar.get_referencers(HT + '/' + nm, unreal.AssetRegistryDependencyOptions())
        st['icons'][nm] = {'size': [t.blueprint_get_size_x(), t.blueprint_get_size_y()], 'used_by': sorted(str(r).split('/')[-1] for r in refs)}
    st['banner3'] = [round(v, 1) for v in offsets(wbp_widgets(unreal.load_asset(HUDW))['BannerEx3Icon'])]
    return st

def step_check():
    R['state'] = state(); L('check', json.dumps(R['state'], ensure_ascii=False))

def step_icons():
    for nm in ICONS:
        fn = SRC_TR + nm + '.png'
        if not os.path.exists(fn):
            raise RuntimeError('missing ' + fn + ' (run Docs/UI_Source/GameHUD/tools/make_team_oblique_icon.py)')
        own = tex_settings(HT + '/' + nm)
        if own is None:
            raise RuntimeError('expected the existing asset ' + nm)
        t = unreal.AssetImportTask()
        t.filename = fn; t.destination_path = HT; t.destination_name = nm
        t.automated = True; t.save = False; t.replace_existing = True
        AT.import_asset_tasks([t])
        tex = unreal.load_asset(HT + '/' + nm)
        for k, v in own[1].items():
            tex.set_editor_property(k, v)
        L('icon', nm, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), 'saved', EAL.save_asset(HT + '/' + nm, only_if_is_dirty=False))
    # the HUD banner picture of the oblique (BannerEx3Icon) had the wide sit-up's box (114 x 67): fit the new standing figure into
    # the box the cross crunch banner picture uses (BannerEx6Icon, 97.6 high, same centre) - no stretching
    hud = unreal.load_asset(HUDW)
    W = wbp_widgets(hud)
    l6, t6, w6, h6 = offsets(W['BannerEx6Icon'])
    wh = fit_icon(W['BannerEx3Icon'], 'T_UI_Ex_Oblique', (l6 + w6 / 2, t6 + h6 / 2, h6, h6))
    L('HUD BannerEx3Icon', wh, [round(v, 1) for v in offsets(W['BannerEx3Icon'])])
    save_bp(hud, HUDW, ['EventGraph'])

def save_bp(bp, path, graphs):
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, graphs)
    L(path.split('/')[-1], 'nodes', total, 'errors', errs[:4])
    if errs:
        raise RuntimeError(path + ' has node errors - not saved')
    L(path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False))

def step_routine():
    bp = unreal.load_asset(MGR); c = cdo_of(bp)
    old = list(c.get_editor_property('BaseRoutine'))
    if old == NEW_BASE:
        L('routine already', old); return
    if old != OLD_BASE:
        raise RuntimeError('BaseRoutine is %s, not %s - not changed' % (old, OLD_BASE))
    c.set_editor_property('BaseRoutine', NEW_BASE)
    save_bp(bp, MGR, ['EventGraph'])
    L('BaseRoutine', old, '->', list(cdo_of(unreal.load_asset(MGR)).get_editor_property('BaseRoutine')))

def step_skip():
    bp = unreal.load_asset(MGR)
    g = BT.get_graph(bp, 'EventGraph')
    ev, br, cs = skip_chain(g)
    names = [title(n) for n in cs]
    if names == ['skipexercise']:
        L('skip already calls SkipExercise'); return
    if names != ['finishexit']:
        raise RuntimeError('SkipKey Branch True goes to %s, not FinishExit' % names)
    fe = cs[0]
    if exec_pin(fe, True).list_connected_pins():
        raise RuntimeError('FinishExit has something after it')
    x, y = node_xy(fe)
    se = call(g, 'SkipExercise', 'SkipExercise', x, y + 160)
    BT.delete_node(fe)
    link(pin(br, 'then', True), None, exec_pin(se), None)
    save_bp(bp, MGR, ['EventGraph'])
    L('SkipKey: Branch (TrainOn) True -> SkipExercise')

def step_addlist():
    wbp = unreal.load_asset(SETUPW)
    W = wbp_widgets(wbp)
    ids = list(cdo_of(wbp).get_editor_property('AddIds'))
    if ids == ORDER and 'Btn_Ex5' in W:
        L('add list already', ids); return
    if ids != OLD_ADD or 'Btn_Ex5' in W:
        raise RuntimeError('add list is %s (Btn_Ex5 %s), not the 12/15 5-row list - not changed' % (ids, 'Btn_Ex5' in W))
    names, counts = ex_texts()
    # 1) row 5 again (copy of row 4), one row below
    src = W['Btn_Ex4']
    nb = clone(wbp, src, lambda s: s.replace('Ex4', 'Ex5'), src.get_parent())
    sl = nb.get_editor_property('slot'); ld = sl.get_editor_property('layout_data'); off = ld.get_editor_property('offsets')
    off.top = offsets(src)[1] + ROW_STEP
    ld.set_editor_property('offsets', off); sl.set_editor_property('layout_data', ld)
    W = wbp_widgets(wbp)
    # 2) rows in ORDER: picture, name, count
    row_pics(W)
    for k, ex in enumerate(ORDER):
        set_text(W['Ex%dName' % k], names[ex]); set_text(W['Ex%dCount' % k], counts[ex])
        L('row', k, names[ex], counts[ex])
    W['ExScroll_Size'].set_editor_property('height_override', SCROLL_H4 + 2 * ROW_STEP)
    BT.compile_blueprint(wbp)
    cdo_of(wbp).set_editor_property('AddIds', ORDER)
    refresh_types(wbp)
    # 3) row 5 handlers = the chain rows 0 .. 4 have (build_boss_moves.py 12/07): click -> Mgr.RoutineAdd(AddIds[5]) -> added:
    #    Refresh -> SeenVersion -> PendingScrollEnd; hover / unhover -> the + orange / white
    g = BT.get_graph(wbp, 'EventGraph')
    k, btn = 5, 'Btn_Ex5'
    x0 = max(node_xy(n)[0] for n in BT.find_nodes(g, '')) + 600; y = 0
    e = bind_event(wbp, g, btn, 'OnClicked', x0, y)
    gm = get_self(g, 'Mgr', x0 + 200, y + 160); gai = get_self(g, 'AddIds', x0 + 200, y + 280)
    idk = node(g, find_tid(g, 'Get(acopy)', 'Utilities|Array|Get(acopy)'), x0 + 400, y + 280)
    link(gai, 'AddIds', idk, 'Array'); setv(idk, 'Dimension 1', str(k))
    ca = call(g, 'RoutineAdd', 'BPHomeManager', x0 + 640, y)
    link(e, 'then', ca, 'execute'); link(gm, 'Mgr', ca, 'self'); link(opin(idk, 'Output'), None, ca, 'ExId')
    bb = branch(g, ca, 'then', opin(ca, 'Added'), x0 + 960, y)
    r5 = call(g, 'Refresh', 'CallFunction|Refresh', x0 + 1220, y); link(bb, 'then', r5, 'execute')
    gv = get_ext(g, 'RoutineVersion', opin(gm, 'Mgr'), x0 + 1400, y + 200, 'BPHomeManager')
    ss = set_self(g, 'SeenVersion', x0 + 1480, y); link(r5, 'then', ss, 'execute'); link(gv, 'RoutineVersion', ss, 'SeenVersion')
    sp = set_self(g, 'PendingScrollEnd', x0 + 1740, y); link(ss, 'then', sp, 'execute'); setv(sp, 'PendingScrollEnd', 'true')
    for dname, col, dy in (('Hovered', ORANGE, 360), ('Unhovered', WHITE, 520)):
        e2 = bind_event(wbp, g, btn, 'On' + dname, x0, y + dy)
        gp = get_self(g, 'Ex5Plus', x0 + 200, y + dy + 100)
        sc = node_try(g, 'SetBrushTintColor', x0 + 400, y + dy, opin(gp, 'Ex5Plus'), lambda n, gp=gp: link(gp, 'Ex5Plus', n, 'self'))
        link(e2, 'then', sc, 'execute')
        cp = apin(sc, ['TintColor', 'InTintColor'])
        if not cp.set_pin_value('(SpecifiedColor=%s,ColorUseRule=UseColor_Specified)' % col):
            raise RuntimeError('set colour failed on ' + str(cp.get_pin_name()))
    L('row 5 handlers in')
    save_bp(wbp, SETUPW, ['EventGraph'])
    st = state()
    R['state'] = st
    ok = (st['AddIds'] == ORDER and [st['rows'][k]['name'] for k in range(6)] == [names[x] for x in ORDER]
          and all(st['handlers'][k] == ['Clicked', 'Hovered', 'Unhovered'] for k in range(6)) and abs(st['scroll_h'] - 646.7) < 0.2)
    L('after', json.dumps({'AddIds': st['AddIds'], 'rows': st['rows'], 'scroll_h': st['scroll_h']}, ensure_ascii=False), 'ok', ok)
    if not ok:
        raise RuntimeError('add list check failed after saving - see the log')

def step_rowpics():
    wbp = unreal.load_asset(SETUPW)
    W = wbp_widgets(wbp)
    if list(cdo_of(wbp).get_editor_property('AddIds')) != ORDER:
        raise RuntimeError('run addlist first')
    row_pics(W)
    save_bp(wbp, SETUPW, ['EventGraph'])
    W = wbp_widgets(unreal.load_asset(SETUPW))
    got = {k: (setup_rows(W)[k]['icon'], [round(v, 1) for v in offsets(W['Ex%dIcon' % k])]) for k in range(6)}
    L('row pictures', json.dumps(got))
    want = [ROW_PIC[ex][0] if ex in ROW_PIC else 'T_UI_Ex_Oblique' for ex in ORDER]
    if [got[k][0] for k in range(6)] != want:
        raise RuntimeError('row pictures are %s, want %s' % ([got[k][0] for k in range(6)], want))

STEP_FN = {'rowpics': step_rowpics, 'check': step_check, 'icons': step_icons, 'routine': step_routine, 'skip': step_skip, 'addlist': step_addlist}
for s_name in STEPS:
    try:
        L('step', s_name)
        STEP_FN[s_name]()
    except Exception as ex:
        R['err'].append('%s: %s\n%s' % (s_name, ex, traceback.format_exc()))
        L('ERROR in', s_name, ex, traceback.format_exc().replace('\n', ' / ')[-700:])
        break
os.makedirs(OUTD, exist_ok=True)
with open(OUTD + 'order_skip_' + '_'.join(STEPS) + '.json', 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(R['err']))
