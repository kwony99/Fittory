# gohome_lhome.py - the main stage game over "홈" goes to the home map L_Home (2026-12-08, HANDOFF 42)
#   User 12/08 02:51: "튜토리얼 맵은 한번만 하게 하자. 홈 화면 맵(L_Home)으로 바꾸자."
#   Before: WBP_GameOver event GoHome ▷ Open Level (by Name) [L_JellyRoom] = the tutorial map (and since 12/08 the opening movie again).
#   Now:    ... Open Level (by Name) [L_Home]. WBP_StageClear (old clear screen) is a child of WBP_GameOver and uses the same event.
# Steps (P = {'steps': [...]}):
#   'check'  read only: Open Level level names / options in the GoHome / Retry events of WBP_GameOver, WBP_StageClear,
#            WBP_StageClear2, WBP_TutorialClear + the level open in the editor
#   'fix'    WBP_GameOver GoHome Open Level LevelName = L_Home, compile, save (refuses while Play runs)
#   'pie'    during Play: BP_GameManager.ShowGameOver (makes the WBP_GameOver) then its GoHome (the Play map should become L_Home)
#   'piecheck' during Play: which map the Play world is now + how long it has run
# Run:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/gohome_lhome.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| GOH', result Saved/ClaudeSurvey/gohome_lhome.json
import unreal, json, os, traceback

ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
OUTF = ROOT + 'Saved/ClaudeSurvey/gohome_lhome.json'
GO = '/Game/_Jelly/UI/WBP_GameOver'
WIDGETS = [GO, '/Game/_Jelly/UI/WBP_StageClear', '/Game/_Jelly/UI/WBP_StageClear2', '/Game/_Jelly/UI/WBP_TutorialClear']
TARGET = 'L_Home'
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'errors': [], 'log': []}


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| GOH ' + s)


def title(n):
    return str(n.get_node_title()).split('\n')[0]


def ev_name(n):
    try:
        return str(n.get_editor_property('custom_function_name'))
    except Exception:
        return title(n)


def opens(bp):
    # {event name: [[level name, options], ...]} for the custom events that hold an Open Level node
    out = {}
    try:
        g = BT.get_graph(bp, 'EventGraph')
    except Exception:
        return out
    for n in BT.find_nodes(g, ''):
        if not isinstance(n, unreal.K2Node_CustomEvent):
            continue
        rows = []
        for m in owned_nodes(n):
            if title(m).replace(' ', '').lower().startswith('openlevel'):
                row = []
                for nm in ('LevelName', 'Options'):
                    try:
                        row.append(str(pin(m, nm).get_pin_value()))
                    except Exception:
                        row.append(None)
                rows.append(row)
        if rows:
            out[ev_name(n)] = rows
    return out


def gohome_open(bp):
    g = BT.get_graph(bp, 'EventGraph')
    ev = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == 'GoHome']
    if len(ev) != 1:
        raise RuntimeError('GoHome events: %d' % len(ev))
    ol = [m for m in owned_nodes(ev[0]) if title(m).replace(' ', '').lower().startswith('openlevel')]
    if len(ol) != 1:
        raise RuntimeError('GoHome has %d Open Level nodes' % len(ol))
    return g, ol[0]


def node_errors(bp):
    errs, total = [], 0
    g = BT.get_graph(bp, 'EventGraph')
    for n in BT.find_nodes(g, ''):
        total += 1
        try:
            js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
            em = json.loads(js).get('ErrorMsg', '') if js else ''
        except Exception as ex:
            em = 'probe failed %s' % ex
        if em:
            errs.append('%s: %s' % (title(n), em))
    return total, errs


def game_world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def check():
    rows = {}
    for path in WIDGETS:
        if not EAL.does_asset_exist(path):
            rows[path.split('/')[-1]] = None
            continue
        bp = unreal.load_asset(path)
        rows[path.split('/')[-1]] = opens(bp)
    RES['opens'] = rows
    ed = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    RES['editor_level'] = ed.get_name() if ed else None
    RES['play'] = game_world() is not None
    go = rows.get('WBP_GameOver') or {}
    RES['state'] = 'new' if go.get('GoHome') and go['GoHome'][0][0] == TARGET else 'old'
    L('opens', json.dumps(rows, ensure_ascii=False), 'editor', RES['editor_level'], 'play', RES['play'], 'state', RES['state'])


def fix():
    if game_world() is not None:
        raise RuntimeError('Play is running - not touching WBP_GameOver')
    bp = unreal.load_asset(GO)
    g, ol = gohome_open(bp)
    before = str(pin(ol, 'LevelName').get_pin_value())
    if before == TARGET:
        L('GoHome already', TARGET); return
    setv(ol, 'LevelName', TARGET)
    after = str(pin(ol, 'LevelName').get_pin_value())
    if after != TARGET:
        raise RuntimeError('LevelName is %s after set' % after)
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp)
    L('WBP_GameOver GoHome', before, '->', after, 'nodes', total, 'errors', errs)
    if errs:
        raise RuntimeError('node errors - not saved')
    L('saved', EAL.save_asset(GO, only_if_is_dirty=False))


def pie():
    # Python has no Create Widget here -> the game manager's ShowGameOver makes the WBP_GameOver (GameOverWidget), then GoHome
    w = game_world()
    if w is None:
        raise RuntimeError('Play is not running')
    gcls = unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
    gm = unreal.GameplayStatics.get_actor_of_class(w, gcls)
    gm.call_method('ShowGameOver')
    wid = gm.get_editor_property('GameOverWidget')
    RES['pie_before'] = [w.get_outermost().get_name(), unreal.GameplayStatics.get_time_seconds(w), wid.get_class().get_name() if wid else None]
    wid.call_method('GoHome')
    L('GoHome called in', RES['pie_before'])


def piecheck():
    w = game_world()
    if w is None:
        raise RuntimeError('Play is not running')
    RES['pie_now'] = [w.get_outermost().get_name(), unreal.GameplayStatics.get_time_seconds(w)]
    L('play world now', RES['pie_now'])


STEP_FN = {'check': check, 'fix': fix, 'pie': pie, 'piecheck': piecheck}
try:
    for st in P['steps']:
        L('step', st)
        STEP_FN[st]()
except Exception as ex:
    RES['errors'].append(str(ex))
    L('ERROR', ex, traceback.format_exc().replace('\n', ' / ')[-1200:])
os.makedirs(os.path.dirname(OUTF), exist_ok=True)
json.dump(RES, open(OUTF, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
L('done', P['steps'], 'errors', len(RES['errors']))
