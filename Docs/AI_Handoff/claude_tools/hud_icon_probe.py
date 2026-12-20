# hud_icon_probe.py - read only (12/15, HANDOFF 70): every Image in WBP_TrainingHUD / WBP_TrainComplete / WBP_TrainingSetup that shows a
#   T_UI_Ex* / T_UI_ExSq* picture: its brush image size, draw as, its slot offsets / size and its parent -> log 'CLAUDE| HIP'
import unreal, json
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
NS = {'P': {'steps': []}}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_boss_moves.py', encoding='utf-8').read(), NS)
out = {}
for path in ('/Game/_Jelly/Home/UI/WBP_TrainingHUD', '/Game/_Jelly/Home/UI/WBP_TrainComplete'):
    wbp = unreal.load_asset(path)
    W = NS['wbp_widgets'](wbp)
    rows = []
    for n, w in sorted(W.items()):
        if not isinstance(w, unreal.Image):
            continue
        br = w.get_editor_property('brush')
        ro = br.get_editor_property('resource_object')
        if ro is None or 'T_UI_Ex' not in ro.get_name():
            continue
        isz = br.get_editor_property('image_size')
        sl = w.get_editor_property('slot')
        info = {'w': n, 'tex': ro.get_name(), 'img': [round(isz.get_editor_property('x'), 1), round(isz.get_editor_property('y'), 1)], 'draw': str(br.get_editor_property('draw_as')),
                'parent': w.get_parent().get_name() if w.get_parent() else None, 'slot': type(sl).__name__ if sl else None}
        try:
            off = sl.get_editor_property('layout_data').get_editor_property('offsets')
            info['off'] = [round(off.left, 1), round(off.top, 1), round(off.right, 1), round(off.bottom, 1)]
        except Exception:
            pass
        rows.append(info)
    out[path.split('/')[-1]] = rows
    try:
        out[path.split('/')[-1] + '_ExIconsSq'] = [t.get_name() if t else None for t in NS['cdo_of'](wbp).get_editor_property('ExIconsSq')]
    except Exception as ex:
        out[path.split('/')[-1] + '_ExIconsSq'] = str(ex)[:80]
mgr = NS['cdo_of'](unreal.load_asset('/Game/_Jelly/Home/Blueprints/BP_HomeManager'))
out['mgr_ExIcons'] = [t.get_name() if t else None for t in mgr.get_editor_property('ExIcons')]
unreal.log('CLAUDE| HIP ' + json.dumps(out, ensure_ascii=False))
