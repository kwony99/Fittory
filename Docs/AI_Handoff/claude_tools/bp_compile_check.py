# bp_compile_check.py (was b44_check.py) - compile + list every node with an ErrorMsg (2026-11-22, HANDOFF.md 14-21). Changes nothing but the compile.
# py CHECK=['/Game/_Jelly/UI/WBP_BossItem']; CHECK_GRAPHS={'/Game/_Jelly/UI/WBP_BossItem':['ShowGot','UseItem']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/bp_compile_check.py',encoding='utf-8').read())
#   EventGraph is always checked, CHECK_GRAPHS adds function graphs. -> Saved/ClaudeSurvey/b44/check.json, log CLAUDE_B44CK <name> <status> nodes N errors N
import unreal, json, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
try:
    CHECK
except NameError:
    CHECK = ['/Game/_Jelly/Blueprints/BP_BossArena']
R = {}
for path in CHECK:
    d = {}
    try:
        bp = unreal.load_asset(path)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        d['status'] = str(bp.get_editor_property('status'))
        errs = []; total = 0
        graphs = []
        for gname in ['EventGraph'] + [str(x) for x in (CHECK_GRAPHS.get(path, []) if 'CHECK_GRAPHS' in globals() else [])]:
            try:
                graphs.append((gname, BT.get_graph(bp, gname)))
            except Exception:
                pass
        for gname, g in graphs:
            for n in BT.find_nodes(g, ''):
                total += 1
                try:
                    js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                    em = json.loads(js).get('ErrorMsg', '') if js else ''
                except Exception as ex:
                    em = 'probe failed %s' % ex
                if em:
                    errs.append([gname, n.get_name(), n.get_node_title(), em[:200]])
        d['nodes'] = total; d['errors'] = errs
    except Exception:
        d['err'] = traceback.format_exc()
    R[path] = d
    unreal.log('CLAUDE_B44CK %s %s nodes %s errors %s' % (path.split('/')[-1], d.get('status'), d.get('nodes'), len(d.get('errors', [])) if 'errors' in d else d.get('err', '')[:300]))
json.dump(R, open(ROOT + 'Saved/ClaudeSurvey/b44/check.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
