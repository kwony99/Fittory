# train_no_sidelunge.py - take 사이드 런지 (exercise 5) out of the 훈련소 운동 추가 list (12/15 오후, HANDOFF 68)
# User 15:31: "크로스 크런치는 보스전 때 하지만 사이드 런지는 하지 않으니 사이드 런지는 훈련소에서 빼자."
# Editor Python, not during Play, L_Home may be open (no level is saved):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/train_no_sidelunge.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Steps (P['steps']):
#   'check'  read only: AddIds, the add rows (name / count / icon / y), Btn_Ex<k> handlers, ExScroll_Size, nodes that use Ex5
#   'setup'  WBP_TrainingSetup: row 4 (was 사이드 런지) becomes 크로스 크런치 - Ex4Icon gets Ex5Icon's picture and place,
#            Ex4Name / Ex4Count get Ex5's text - AddIds [0, 4, 2, 1, 5, 6] -> [0, 4, 2, 1, 6] (row 4's click handler reads
#            AddIds[4], so it now adds 6), row 5's three handlers (On Clicked / Hovered / Unhovered (Btn_Ex5) with the nodes
#            hanging off them) and the Btn_Ex5 widget tree go, ExScroll_Size 646.7 -> 540.4 (one row less)
#            Runs once: when AddIds is already [0, 4, 2, 1, 6] and there is no Btn_Ex5 it only says so.
# Kept on purpose: BP_HomeManager exercise 5 (ExNames ... ExCues, HandleMotion 'sidelunge' rule), WBP_TrainingHUD BannerEx5,
#   WBP_TrainComplete icon 5, the Python side lunge check - nothing can add 5 any more, the parts just stay unused (a routine
#   is not saved, EnsureRoutine starts from BaseRoutine [0, 1, 2, 3] every time).
# build_boss_moves.py 'setup' would put row 5 back - it now refuses to run (see its step_setup).
# Log 'CLAUDE| TNS', result Saved/ClaudeSurvey/setup/no_sidelunge_<steps>.json
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| TNS ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['check'])
SETUPW = '/Game/_Jelly/Home/UI/WBP_TrainingSetup'
OLD_IDS, NEW_IDS = [0, 4, 2, 1, 5, 6], [0, 4, 2, 1, 6]
ROW_STEP = 106.3
SCROLL_H4 = 434.0669860839844          # the list when it had 4 rows (build_boss_moves.py)
OUTD = ROOT + 'Saved/ClaudeSurvey/setup/'

def _as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
def wbp_widgets(wbp):
    W = {}
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = _as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w
    return W
def cdo_of(bp):
    return unreal.get_default_object(bp.generated_class())
def title(n):
    return str(n.get_node_title()).split('\n')[0]
def offsets(w):
    off = w.get_editor_property('slot').get_editor_property('layout_data').get_editor_property('offsets')
    return [round(off.left, 1), round(off.top, 1), round(off.right, 1), round(off.bottom, 1)]
def row_info(W, k):
    if 'Btn_Ex%d' % k not in W:
        return None
    ic = W.get('Ex%dIcon' % k)
    ro = ic.get_editor_property('brush').get_editor_property('resource_object') if ic else None
    return {'name': str(W['Ex%dName' % k].get_editor_property('text')), 'count': str(W['Ex%dCount' % k].get_editor_property('text')),
            'icon': ro.get_name() if ro else None, 'icon_box': offsets(ic) if ic else None, 'y': offsets(W['Btn_Ex%d' % k])[1]}
def bound(g, k, dname):
    key = ('on' + dname + '(btn_ex%d)' % k).lower()
    return [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_ComponentBoundEvent) and key in title(n).replace(' ', '').lower()]
def component(start):
    # every node linked to start through any pin (the handler chain); stops with an error if it reaches another event
    seen, todo = {start.get_name(): start}, [start]
    while todo:
        n = todo.pop()
        for p in n.list_all_pins():
            for q in p.list_connected_pins():
                m = q.get_owning_node()
                if m.get_name() not in seen:
                    if isinstance(m, (unreal.K2Node_Event, unreal.K2Node_ComponentBoundEvent)):
                        raise RuntimeError('%s reaches another event %s - not removed' % (title(start), title(m)))
                    seen[m.get_name()] = m; todo.append(m)
    return list(seen.values())
def ex5_users(g):
    return [title(n) for n in BT.find_nodes(g, '') if 'ex5' in title(n).replace(' ', '').lower()]
def state(wbp):
    W = wbp_widgets(wbp)
    g = BT.get_graph(wbp, 'EventGraph')
    return {'AddIds': list(cdo_of(wbp).get_editor_property('AddIds')),
            'rows': {k: row_info(W, k) for k in range(6)},
            'handlers': {k: [d for d in ('Clicked', 'Hovered', 'Unhovered') if bound(g, k, d)] for k in range(6)},
            'scroll_h': round(W['ExScroll_Size'].get_editor_property('height_override'), 1),
            'ex5_nodes': ex5_users(g), 'ex5_widgets': sorted(k for k in W if 'Ex5' in k), 'nodes': len(BT.find_nodes(g, ''))}

def step_check():
    st = state(unreal.load_asset(SETUPW))
    R['state'] = st
    L('check', json.dumps(st, ensure_ascii=False))

def step_setup():
    wbp = unreal.load_asset(SETUPW)
    st = state(wbp)
    L('before', json.dumps(st, ensure_ascii=False))
    if st['AddIds'] == NEW_IDS and st['rows'][5] is None:
        L('setup already done - nothing changed'); R['state'] = st; return
    if st['AddIds'] != OLD_IDS or st['rows'][5] is None or st['rows'][4]['name'] != '사이드 런지' or st['rows'][5]['name'] != '크로스 크런치':
        raise RuntimeError('unexpected setup (AddIds %s, rows 4 / 5 %s / %s) - not changed' % (st['AddIds'], st['rows'][4], st['rows'][5]))
    W = wbp_widgets(wbp)
    # 1) row 4 shows 크로스 크런치: the same picture, picture place and text as row 5 had (the rows have the same inner layout)
    i4, i5 = W['Ex4Icon'], W['Ex5Icon']
    i4.set_editor_property('brush', i5.get_editor_property('brush'))
    s4, s5 = i4.get_editor_property('slot'), i5.get_editor_property('slot')
    s4.set_editor_property('layout_data', s5.get_editor_property('layout_data'))
    for part in ('Name', 'Count'):
        W['Ex4' + part].set_editor_property('text', W['Ex5' + part].get_editor_property('text'))
    # 2) row 5's handlers and everything hanging off them
    g = BT.get_graph(wbp, 'EventGraph')
    gone = 0
    for dname in ('Clicked', 'Hovered', 'Unhovered'):
        for ev in bound(g, 5, dname):
            nodes = component(ev)
            for n in nodes:
                BT.delete_node(n)
            gone += len(nodes)
            L('removed On %s (Btn_Ex5) with' % dname, len(nodes) - 1, 'nodes')
    left = ex5_users(g)
    if left:
        raise RuntimeError('nodes still use Ex5: %s' % left)
    # 3) the Btn_Ex5 widget tree (removing the button should take its children; any left are removed one by one)
    UMG.call_method('RemoveWidget', (wbp, W['Btn_Ex5']))
    for k in sorted(k for k in wbp_widgets(wbp) if 'Ex5' in k):
        UMG.call_method('RemoveWidget', (wbp, wbp_widgets(wbp)[k]))
        L('removed left-over widget', k)
    W = wbp_widgets(wbp)
    if any('Ex5' in k for k in W):
        raise RuntimeError('Ex5 widgets left: %s' % sorted(k for k in W if 'Ex5' in k))
    # 4) list height: 5 rows
    want_h = SCROLL_H4 + ROW_STEP
    W['ExScroll_Size'].set_editor_property('height_override', want_h)
    BT.compile_blueprint(wbp)
    cdo_of(wbp).set_editor_property('AddIds', NEW_IDS)
    BT.compile_blueprint(wbp)
    errs = []
    for n in BT.find_nodes(g, ''):
        try:
            js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
            em = json.loads(js).get('ErrorMsg', '') if js else ''
        except Exception as ex:
            em = 'probe failed %s' % ex
        if em:
            errs.append([n.get_name(), title(n), em[:160]])
    st2 = state(wbp)
    R['state'] = st2
    L('after', json.dumps(st2, ensure_ascii=False), 'errors', errs)
    ok = (st2['AddIds'] == NEW_IDS and st2['rows'][5] is None and st2['rows'][4]['name'] == '크로스 크런치'
          and st2['rows'][4]['icon'] == 'T_UI_Ex_CrossCrunch' and st2['handlers'][4] == ['Clicked', 'Hovered', 'Unhovered']
          and st2['handlers'][5] == [] and abs(st2['scroll_h'] - round(want_h, 1)) < 0.2 and not errs)
    if not ok:
        raise RuntimeError('check after the change failed - not saved')
    L('saved', EAL.save_asset(SETUPW, only_if_is_dirty=False), 'nodes removed', gone)

STEP_FN = {'check': step_check, 'setup': step_setup}
for st_name in STEPS:
    try:
        L('step', st_name)
        STEP_FN[st_name]()
    except Exception as ex:
        R['err'].append('%s: %s\n%s' % (st_name, ex, traceback.format_exc()))
        L('ERROR in', st_name, ex)
        break
os.makedirs(OUTD, exist_ok=True)
with open(OUTD + 'no_sidelunge_' + '_'.join(STEPS) + '.json', 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(R['err']))
