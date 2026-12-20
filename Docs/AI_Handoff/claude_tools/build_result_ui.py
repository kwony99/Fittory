# build_result_ui.py - (12/06 night, HANDOFF.md 38) no on-screen Print String + new success / fail signs
# Editor Python, not during Play, BP steps with L_Home open (L_MainStage / L_JellyRoom / L_Art are never saved):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_result_ui.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Steps (P['steps'], in this order when making everything again):
#   'check'  read only: every Print String / Print Text in project Blueprints (screen on / off), the result textures,
#            what WBP_Subtitle ShowResult shows
#   'prints' every Print String / Print Text in project Blueprints: Print to Screen = false (Print to Log stays on, so the
#            Output Log still has them) -> compile + save the Blueprints that changed
#   'tex'    Docs/UI_Source/GameHUD/textures/T_GH_Result_Success.png / T_GH_Result_Fail.png -> /Game/_Jelly/UI/Textures/GameHUD
#            (UI group, no mips, UserInterface2D like the UI team's countdown pictures)
#   'wire'   WBP_Subtitle ShowResult: the Select feeding Set Brush from Texture (CountdownImage) gets
#            Option 0 (fail) = T_GH_Result_Fail, Option 1 (success) = T_GH_Result_Success. Nothing else changes
#            (CountdownImage keeps render scale 0.4, match size, 0.8 s)
# Log 'CLAUDE| RUI', Saved/ClaudeSurvey/resultui/build_result_ui.json
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| RUI ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['check'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
OUTJ = ROOT + 'Saved/ClaudeSurvey/resultui/build_result_ui.json'
GH = '/Game/_Jelly/UI/Textures/GameHUD'
SRC_TEX = ROOT + 'Docs/UI_Source/GameHUD/textures/'
TEXES = ['T_GH_Result_Success', 'T_GH_Result_Fail']
SUB = '/Game/_Jelly/UI/WBP_Subtitle'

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

def _title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '').lower()

def project_blueprints():
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    out = []
    for pkg, cls in [('/Script/Engine', 'Blueprint'), ('/Script/UMGEditor', 'WidgetBlueprint')]:
        f = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath(pkg, cls)], package_paths=['/Game'], recursive_paths=True)
        out += [str(a.package_name) for a in ar.get_assets(f)]
    return sorted(p for p in out if not p.startswith('/Game/StarterContent') and '/Developers/' not in p)

def print_nodes():
    # [(bp path, bp, graph, node)] for every Print String / Print Text
    res = []
    for path in project_blueprints():
        try:
            bp = unreal.load_asset(path)
            graphs = BT.list_graphs(bp)
        except Exception as ex:
            L('skip', path, ex); continue
        for g in graphs:
            for n in BT.find_nodes(g, ''):
                if _title(n) in ('printstring', 'printtext'):
                    res.append((path, bp, g, n))
    return res

def step_check():
    out = {'prints': [], 'tex': {}, 'show_result': None}
    for path, bp, g, n in print_nodes():
        ex_in = pin(n, 'execute')
        out['prints'].append([path.split('/')[-1], g.get_name(), n.get_name(), bool(ex_in.list_connected_pins()),
                              pin(n, 'bPrintToScreen').get_pin_value(), pin(n, 'bPrintToLog').get_pin_value()])
    out['screen_on'] = sum(1 for p in out['prints'] if str(p[4]).lower() == 'true')
    for t in TEXES:
        a = unreal.load_asset(GH + '/' + t) if EAL.does_asset_exist(GH + '/' + t) else None
        out['tex'][t] = [a.blueprint_get_size_x(), a.blueprint_get_size_y()] if a else 'missing'
    sel = result_select()
    out['show_result'] = {p: pin(sel, p).get_pin_value() for p in ('Option 0', 'Option 1')} if sel else 'not found'
    R['check'] = out
    L('check', json.dumps(out, ensure_ascii=False))

def step_prints():
    changed = {}
    for path, bp, g, n in print_nodes():
        if str(pin(n, 'bPrintToScreen').get_pin_value()).lower() == 'false':
            if unreal.EditorAssetLibrary.load_asset(path) and path.split('/')[-1] in P.get('resave', []):
                changed.setdefault(path, [bp, set()])[1].add(g.get_name())
            continue
        setv(n, 'bPrintToScreen', 'false')
        if str(pin(n, 'bPrintToLog').get_pin_value()).lower() != 'true':
            setv(n, 'bPrintToLog', 'true')
        changed.setdefault(path, [bp, set()])[1].add(g.get_name())
        L('screen off', path.split('/')[-1], g.get_name(), n.get_name())
    for path, (bp, graphs) in changed.items():
        finish_bp(bp, path, sorted(graphs))
    L('prints changed in', sorted(p.split('/')[-1] for p in changed))

def step_tex():
    for name in TEXES:
        if not os.path.exists(SRC_TEX + name + '.png'):
            raise RuntimeError('missing ' + SRC_TEX + name + '.png (run Docs/UI_Source/GameHUD/tools/make_result_signs.py)')
        t = unreal.AssetImportTask()
        t.filename = SRC_TEX + name + '.png'; t.destination_path = GH; t.destination_name = name
        t.automated = True; t.save = False; t.replace_existing = True
        AT.import_asset_tasks([t])
        tex = unreal.load_asset(GH + '/' + name)
        if tex is None:
            raise RuntimeError('import failed ' + name)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)   # UserInterface2D
        tex.set_editor_property('srgb', True)
        tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
        L('tex', name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), EAL.save_asset(GH + '/' + name, only_if_is_dirty=False))

def result_select():
    # the Select whose output feeds ShowResult's Set Brush from Texture (CountdownImage)
    wbp = unreal.load_asset(SUB)
    g = BT.get_graph(wbp, 'EventGraph')
    evs = [n for n in BT.find_nodes(g, '') if _title(n) == 'showresult' and isinstance(n, unreal.K2Node_CustomEvent)]
    if len(evs) != 1:
        raise RuntimeError('ShowResult event %d' % len(evs))
    seen, todo = set(), [evs[0]]
    while todo:
        n = todo.pop(0)
        if n.get_name() in seen:
            continue
        seen.add(n.get_name())
        if _title(n) == 'setbrushfromtexture':
            src = [q.get_owning_node() for q in pin(n, 'Texture').list_connected_pins()]
            if src and _title(src[0]) == 'select':
                return src[0]
        for p in n.list_all_pins():
            if p.get_pin_direction() == OUT:
                for q in p.list_connected_pins():
                    todo.append(q.get_owning_node())
    return None

def step_wire():
    sel = result_select()
    if sel is None:
        raise RuntimeError('ShowResult Select not found')
    want = {'Option 0': GH + '/T_GH_Result_Fail.T_GH_Result_Fail', 'Option 1': GH + '/T_GH_Result_Success.T_GH_Result_Success'}
    for p, path in want.items():
        if unreal.load_object(None, path) is None:
            raise RuntimeError('run tex first: ' + path)
        setv(sel, p, path)
        v = pin(sel, p).get_pin_value()
        if 'T_GH_Result' not in str(v):
            raise RuntimeError('%s did not take: %s' % (p, v))
        L('ShowResult', p, '=', v)
    finish_bp(unreal.load_asset(SUB), SUB, ['EventGraph'])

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
