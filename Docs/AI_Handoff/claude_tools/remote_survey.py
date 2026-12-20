# remote_survey.py - read only: every widget blueprint under /Game/_Jelly and its buttons, for the remote-control design
#   (2026-12-08, HANDOFF 42). Per widget: buttons (name, class, inside which scroll box, default visibility, which events
#   the graph binds to it: OnClicked / OnPressed / OnHovered ...), sliders, scroll boxes, check boxes, nested user widgets,
#   and the key events of its graphs (OnKeyDown overrides, InputKey nodes).
# Run (any time, changes nothing):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/remote_survey.py',encoding='utf-8').read())
# Result Saved/ClaudeSurvey/remote_survey.json, log 'CLAUDE| RSV'
import unreal, json, os, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT

ROOT = 'C:/UnrealProjects/Capstone1_Project/'
OUTF = ROOT + 'Saved/ClaudeSurvey/remote_survey.json'
UMG = unreal.get_default_object(unreal.UMGToolSet)
RES = {'widgets': {}, 'errors': []}


def L(*a):
    unreal.log('CLAUDE| RSV ' + ' '.join(str(x) for x in a))


def as_obj(w):
    if isinstance(w, str):
        return unreal.find_object(None, w.split("'")[1] if "'" in w else w)
    return w


def widgets(wbp):
    out = []
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            out.append(w)
    return out


def chain(w):
    names = []
    p = w.get_parent()
    while p is not None:
        names.append(p.get_name() + ':' + p.get_class().get_name())
        p = p.get_parent()
    return names


def bound_events(wbp):
    ev = {}
    for gname in ['EventGraph']:
        try:
            g = BT.get_graph(wbp, gname)
        except Exception:
            continue
        for n in BT.find_nodes(g, ''):
            if isinstance(n, unreal.K2Node_ComponentBoundEvent):
                try:
                    comp = str(n.get_editor_property('component_property_name'))
                    dlg = str(n.get_editor_property('delegate_property_name'))
                    ev.setdefault(comp, []).append(dlg)
                except Exception as ex:
                    ev.setdefault('?', []).append(str(ex)[:60])
    return ev


def key_nodes(wbp):
    out = []
    for gname in ['EventGraph']:
        try:
            g = BT.get_graph(wbp, gname)
        except Exception:
            continue
        for n in BT.find_nodes(g, ''):
            if isinstance(n, unreal.K2Node_InputKey):
                try:
                    out.append(str(n.get_editor_property('input_key').get_editor_property('key_name')))
                except Exception:
                    out.append('?')
    return out


def fn_names(wbp):
    try:
        return [str(x) for x in BT.list_functions(wbp)]
    except Exception:
        try:
            return [g.get_name() for g in wbp.get_editor_property('function_graphs')]
        except Exception as ex:
            return ['? ' + str(ex)[:60]]


ar = unreal.AssetRegistryHelpers.get_asset_registry()
flt = unreal.ARFilter(package_paths=['/Game/_Jelly'], recursive_paths=True,
                      class_paths=[unreal.TopLevelAssetPath('/Script/UMGEditor', 'WidgetBlueprint')])
assets = ar.get_assets(flt)
L('widget blueprints', len(assets))
for a in assets:
    path = str(a.package_name)
    try:
        wbp = unreal.load_asset(path)
        ws = widgets(wbp)
        ev = bound_events(wbp)
        row = {'buttons': [], 'sliders': [], 'scrolls': [], 'checks': [], 'nested': [], 'keys': key_nodes(wbp),
               'functions': fn_names(wbp), 'parent': None}
        try:
            row['parent'] = wbp.get_editor_property('parent_class').get_name()
        except Exception:
            pass
        for w in ws:
            cls = w.get_class().get_name()
            nm = w.get_name()
            if isinstance(w, unreal.Button):
                par = chain(w)
                sc = [p for p in par if p.endswith(':ScrollBox')]
                try:
                    vis = str(w.get_editor_property('visibility')).split('.')[-1]
                except Exception:
                    vis = '?'
                row['buttons'].append({'name': nm, 'class': cls, 'events': ev.get(nm, []), 'scroll': sc[0] if sc else None,
                                       'vis': vis,
                                       'parent': par[0] if par else None})
            elif isinstance(w, unreal.Slider):
                row['sliders'].append({'name': nm, 'events': ev.get(nm, [])})
            elif isinstance(w, unreal.ScrollBox):
                row['scrolls'].append(nm)
            elif isinstance(w, unreal.CheckBox):
                row['checks'].append({'name': nm, 'events': ev.get(nm, [])})
            elif isinstance(w, unreal.UserWidget):
                row['nested'].append(nm + ':' + cls)
        RES['widgets'][path] = row
        L(path, 'buttons', len(row['buttons']), 'sliders', len(row['sliders']), 'scrolls', len(row['scrolls']))
    except Exception as ex:
        RES['errors'].append([path, str(ex)[:300]])
        L('ERROR', path, ex)
os.makedirs(os.path.dirname(OUTF), exist_ok=True)
json.dump(RES, open(OUTF, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
L('done', len(RES['widgets']), 'errors', len(RES['errors']))
