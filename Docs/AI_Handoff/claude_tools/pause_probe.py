# pause_probe.py - read only survey for the stage pause (12/15 밤, HANDOFF 74). Editor Python, not during Play.
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pause_probe.py',encoding='utf-8').read())
# Writes Saved/ClaudeSurvey/pause/probe.json: BP_GameManager events (first exec nodes), key events (+ execute when paused), member
# variables, the OSC handler, node type ids for the pause nodes. Log 'CLAUDE| PPR'
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
OUTD = ROOT + 'Saved/ClaudeSurvey/pause/'
os.makedirs(OUTD, exist_ok=True)
R = {'err': []}
def L(*a):
    unreal.log('CLAUDE| PPR ' + ' '.join(str(x) for x in a))
def title(n):
    return str(n.get_node_title()).split('\n')[0].strip()
def nexts(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]
GM = '/Game/_Jelly/Blueprints/BP_GameManager'
try:
    bp = unreal.load_asset(GM)
    g = BT.get_graph(bp, 'EventGraph')
    nodes = BT.find_nodes(g, '')
    R['nodes'] = len(nodes)
    ev = {}
    keys = []
    other_events = []
    for n in nodes:
        cls = n.get_class().get_name()
        if isinstance(n, unreal.K2Node_CustomEvent):
            nx = []
            for p in pins(n, OUT):
                if is_exec(p):
                    nx += [title(m) for m in nexts(p)]
            ev.setdefault(title(n), []).append(nx)
        elif isinstance(n, unreal.K2Node_InputKey):
            k = str(n.get_editor_property('input_key').get_editor_property('key_name'))
            d = {'key': k}
            for prop in ('execute_when_paused', 'control', 'alt', 'shift', 'command', 'consume_input'):
                try:
                    d[prop] = n.get_editor_property(prop)
                except Exception as ex:
                    d[prop] = 'n/a'
            outs = {}
            for p in pins(n, OUT):
                if is_exec(p):
                    outs[str(p.get_pin_name())] = [title(m) for m in nexts(p)]
            d['outs'] = outs
            keys.append(d)
        elif 'Event' in cls or 'Delegate' in cls or 'Bind' in cls:
            nx = []
            for p in pins(n, OUT):
                if is_exec(p):
                    nx += [title(m) for m in nexts(p)]
            other_events.append([cls, title(n), nx])
    R['custom_events'] = ev
    R['keys'] = keys
    R['other_events'] = other_events
    # member variables
    try:
        R['vars'] = [str(v) for v in unreal.BlueprintEditorLibrary.get_member_variable_names(bp)] if hasattr(unreal.BlueprintEditorLibrary, 'get_member_variable_names') else 'n/a'
    except Exception as ex:
        R['vars'] = 'ERR %s' % ex
    cdo = unreal.get_default_object(unreal.load_class(None, GM + '.BP_GameManager_C'))
    want = ['RunStarted', 'BossActive', 'GameOverShown', 'PlayerRef', 'JellyRef', 'GameOverWidget', 'ClearWidget', 'TutClearWidget',
            'StartWidget', 'IsMainStage', 'WaitingStart', 'PauseWidget']
    have = {}
    for w in want:
        try:
            have[w] = str(cdo.get_editor_property(w))
        except Exception as ex:
            have[w] = 'MISSING'
    R['cdo'] = have
    tys = {}
    for filt in ['IsGamePaused', 'SetGamePaused', 'SetInputModeGameOnly', 'SetInputModeGameAndUI', 'SetInputModeUIOnly',
                 'RemovefromParent', 'CreateWidget', 'AddtoViewport', 'OpenLevel', 'BackSpace', 'Escape', 'SetShowMouseCursor',
                 'GetActorOfClass', 'IsInViewport']:
        ids = [str(t) for t in BT.find_node_types(g, filt, [])]
        tys[filt] = ids[:12]
    R['types'] = tys
    # the old pause in the training HUD (WBP_TrainingHUD buttons) for reference: which events does Btn_Resume call
    L('nodes', R['nodes'], 'events', len(ev), 'keys', len(keys))
except Exception as ex:
    R['err'].append(traceback.format_exc())
    L('ERROR', ex, traceback.format_exc().replace('\n', ' / ')[-600:])
with open(OUTD + 'probe.json', 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
L('done errors', len(R['err']))
