# hud_widget_probe.py - read only: widgets of a widget blueprint with class, canvas slot, text, brush / progress style (12/11, HANDOFF.md 59)
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/hud_widget_probe.py',encoding='utf-8').read(), {'P': {'wbp': ['/Game/_Jelly/UI/WBP_BossHP']}})
#   'only': [names] to print just those. Log 'CLAUDE| HWP', file Saved/ClaudeSurvey/probe/hud_<wbp>.json
import unreal, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
P = globals().get('P') or {}
UMG = unreal.get_default_object(unreal.UMGToolSet)
def col(c):
    try:
        return [round(c.r, 3), round(c.g, 3), round(c.b, 3), round(c.a, 3)]
    except Exception:
        try:
            s = c.get_editor_property('specified_color')
            return [round(s.r, 3), round(s.g, 3), round(s.b, 3), round(s.a, 3)]
        except Exception:
            return str(c)[:60]
def brush(b):
    try:
        res = b.get_editor_property('resource_object')
        d = {'res': res.get_name() if res else None, 'tint': col(b.get_editor_property('tint_color')),
             'draw': str(b.get_editor_property('draw_as')).split('.')[-1]}
        try:
            d['size'] = str(b.get_editor_property('image_size'))[:60]
            ol = b.get_editor_property('outline_settings')
            d['radius'] = str(ol.get_editor_property('corner_radii'))[:60]
            d['outline'] = [col(ol.get_editor_property('color')), ol.get_editor_property('width')]
        except Exception:
            pass
        return d
    except Exception as e:
        return 'err %s' % e
for path in P.get('wbp', []):
    wbp = unreal.load_asset(path)
    res = UMG.call_method('GetWidgets', (wbp,))
    ws = []
    for info in res.get_editor_property('widgets'):
        v = info.get_editor_property('widget')
        if isinstance(v, str):
            v = unreal.find_object(None, v.split("'")[1] if "'" in v else v)
        if v is not None:
            ws.append(v)
    out = []
    for w in ws:
        if P.get('only') and w.get_name() not in P['only']:
            continue
        d = {'name': w.get_name(), 'cls': w.get_class().get_name()}
        try:
            d['vis'] = str(w.get_editor_property('visibility')).split('.')[-1]
        except Exception:
            pass
        try:
            par = w.get_parent()
            d['parent'] = par.get_name() if par else None
        except Exception:
            pass
        try:
            s = w.slot
            if isinstance(s, unreal.CanvasPanelSlot):
                lay = s.get_editor_property('layout_data')
                o = lay.get_editor_property('offsets'); a = lay.get_editor_property('anchors'); al = lay.get_editor_property('alignment')
                d['slot'] = {'pos': [round(o.left, 1), round(o.top, 1)], 'size': [round(o.right, 1), round(o.bottom, 1)],
                             'anchor': [a.minimum.x, a.minimum.y, a.maximum.x, a.maximum.y], 'align': [al.x, al.y],
                             'auto': s.get_editor_property('auto_size'), 'z': s.get_editor_property('z_order')}
            elif s is not None:
                d['slot'] = s.get_class().get_name()
        except Exception as e:
            d['slot'] = 'err %s' % e
        if isinstance(w, unreal.TextBlock):
            d['text'] = str(w.get_editor_property('text'))
            try:
                f = w.get_editor_property('font')
                d['font'] = {'obj': f.get_editor_property('font_object').get_name() if f.get_editor_property('font_object') else None,
                             'face': str(f.get_editor_property('typeface_font_name')), 'size': f.get_editor_property('size'),
                             'outline': f.get_editor_property('outline_settings').get_editor_property('outline_size')}
                d['color'] = col(w.get_editor_property('color_and_opacity'))
            except Exception as e:
                d['font'] = 'err %s' % e
        if isinstance(w, unreal.Image):
            d['brush'] = brush(w.get_editor_property('brush'))
            try:
                d['color'] = col(w.get_editor_property('color_and_opacity'))
            except Exception:
                pass
        if isinstance(w, unreal.Border):
            d['brush'] = brush(w.get_editor_property('background'))
            d['brush_color'] = col(w.get_editor_property('brush_color'))
        if isinstance(w, unreal.ProgressBar):
            st = w.get_editor_property('widget_style')
            d['bg'] = brush(st.get_editor_property('background_image'))
            d['fill_img'] = brush(st.get_editor_property('fill_image'))
            d['fill_color'] = col(w.get_editor_property('fill_color_and_opacity'))
            d['percent'] = w.get_editor_property('percent')
        if isinstance(w, unreal.SizeBox):
            try:
                d['h'] = [w.get_editor_property('b_override_height_override'), w.get_editor_property('height_override')]
            except Exception:
                pass
        out.append(d)
    os.makedirs(ROOT + 'Saved/ClaudeSurvey/probe', exist_ok=True)
    with open(ROOT + 'Saved/ClaudeSurvey/probe/hud_%s.json' % path.split('/')[-1], 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1, default=str)
    unreal.log('CLAUDE| HWP %s widgets %d' % (path.split('/')[-1], len(out)))
