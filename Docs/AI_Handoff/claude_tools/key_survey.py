# key_survey.py - read only: every keyboard key event (K2Node_InputKey) in the game's blueprints (12/15, HANDOFF 71)
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/key_survey.py',encoding='utf-8').read(), {})
#   -> Saved/ClaudeSurvey/probe/key_survey.json + log 'CLAUDE| KEYS <bp> <keys>'
import unreal, json, os
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/probe/key_survey.json'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
res = {}
paths = [p for p in unreal.EditorAssetLibrary.list_assets('/Game/_Jelly', recursive=True, include_folder=False)
         if '/Blueprints/' in p or '/UI/' in p or '/Maps/' in p]
paths += ['/Game/Levels/L_Art', '/Game/Levels/L_Start']
for path in paths:
    try:
        ad = unreal.EditorAssetLibrary.find_asset_data(path)
        cls = str(ad.asset_class_path.asset_name)
        if cls not in ('Blueprint', 'WidgetBlueprint', 'World'):
            continue
        if cls == 'World':
            continue   # level blueprints: opening the map is not wanted here
        bp = unreal.load_asset(path)
        keys = []
        for attr in ('ubergraph_pages', 'function_graphs'):
            try:
                gs = list(bp.get_editor_property(attr))
            except Exception:
                gs = []
            if attr == 'ubergraph_pages' and not gs:
                try:
                    gs = [BT.get_graph(bp, 'EventGraph')]
                except Exception:
                    gs = []
            for g in gs:
                for n in BT.find_nodes(g, ''):
                    if isinstance(n, unreal.K2Node_InputKey):
                        t = str(n.get_node_title()).replace('\n', ' ')
                        keys.append(t)
        if keys:
            res[path] = sorted(keys)
            unreal.log('CLAUDE| KEYS %s %s' % (path.split('/')[-1], ' , '.join(sorted(keys))))
    except Exception as e:
        unreal.log('CLAUDE| KEYS ERR %s %s' % (path, str(e)[:160]))
open(OUT, 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1))
unreal.log('CLAUDE| KEYS done %d blueprints with keys, %d paths' % (len(res), len(paths)))
