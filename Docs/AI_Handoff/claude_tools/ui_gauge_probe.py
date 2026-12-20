# ui_gauge_probe.py - read-only: where and how big the wind gauge (WBP_WindGauge) and its HUD neighbours are (2026-11-22, HANDOFF.md 14-24). Not during Play.
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/ui_gauge_probe.py',encoding='utf-8').read())
#   For every widget in WBP_Subtitle (HUD), WBP_WindGauge, WBP_BossItem, WBP_BossHP: class, parent, canvas slot (anchors, offsets, alignment,
#   auto size, z order), render transform (translation, scale, angle) + pivot, visibility, image brush size, text size.
# Out: Saved/ClaudeSurvey/gauge/gauge_probe.json. Log CLAUDE_GP. Changes nothing.
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/gauge/'
os.makedirs(OUT, exist_ok=True)
UMG = unreal.get_default_object(unreal.UMGToolSet)
R = {}
def L(*a):
    unreal.log('CLAUDE_GP ' + ' '.join(str(x) for x in a))
def v2(v):
    try:
        return [round(v.x, 3), round(v.y, 3)]
    except Exception:
        return str(v)
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
def winfo(w):
    d = {'class': w.get_class().get_name()}
    try:
        p = w.get_parent()
        d['parent'] = p.get_name() if p else None
    except Exception:
        d['parent'] = '?'
    try:
        d['vis'] = str(w.get_editor_property('visibility')).split('.')[-1].rstrip('>').split(':')[0]
    except Exception:
        pass
    try:
        rt = w.get_editor_property('render_transform')
        d['rt'] = {'t': v2(rt.get_editor_property('translation')), 's': v2(rt.get_editor_property('scale')),
                   'shear': v2(rt.get_editor_property('shear')), 'angle': rt.get_editor_property('angle')}
        d['pivot'] = v2(w.get_editor_property('render_transform_pivot'))
    except Exception as ex:
        d['rt'] = str(ex)[:80]
    try:
        sl = w.get_editor_property('slot')
        if sl is not None:
            d['slot'] = sl.get_class().get_name()
            if isinstance(sl, unreal.CanvasPanelSlot):
                ld = sl.get_editor_property('layout_data')
                an = ld.get_editor_property('anchors'); of = ld.get_editor_property('offsets')
                d['anchors'] = [v2(an.get_editor_property('minimum')), v2(an.get_editor_property('maximum'))]
                d['offsets'] = [round(of.left, 2), round(of.top, 2), round(of.right, 2), round(of.bottom, 2)]
                d['align'] = v2(ld.get_editor_property('alignment'))
                d['auto'] = sl.get_editor_property('auto_size')
                d['z'] = sl.get_editor_property('z_order')
            else:
                for k in ('padding', 'horizontal_alignment', 'vertical_alignment', 'size'):
                    try:
                        d[k] = str(sl.get_editor_property(k))[:80]
                    except Exception:
                        pass
    except Exception as ex:
        d['slot_err'] = str(ex)[:80]
    for k in ('brush',):
        try:
            b = w.get_editor_property(k)
            d['brush'] = {'res': str(b.get_editor_property('resource_object').get_name()) if b.get_editor_property('resource_object') else None,
                          'size': v2(b.get_editor_property('image_size'))}
        except Exception:
            pass
    try:
        if isinstance(w, unreal.TextBlock):
            d['text'] = str(w.get_editor_property('text'))[:40]
            f = w.get_editor_property('font'); d['font_size'] = f.get_editor_property('size')
    except Exception:
        pass
    return d
try:
    for path in ('/Game/_Jelly/UI/WBP_Subtitle', '/Game/_Jelly/UI/WBP_WindGauge', '/Game/_Jelly/UI/WBP_BossItem', '/Game/_Jelly/UI/WBP_BossHP'):
        wbp = unreal.load_asset(path)
        res = UMG.call_method('GetWidgets', (wbp,))
        W = {}
        for info in res.get_editor_property('widgets'):
            w = as_obj(info.get_editor_property('widget'))
            if w is not None:
                W[w.get_name()] = winfo(w)
        R[path.split('/')[-1]] = W
        L(path, 'widgets', len(W))
    json.dump(R, open(OUT + 'gauge_probe.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    wg = R['WBP_Subtitle'].get('WindGauge')
    L('WindGauge in HUD', json.dumps(wg, ensure_ascii=False))
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
