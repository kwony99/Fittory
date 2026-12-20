# build_home_ui.py - builds the home UI widget blueprints from the layout specs (2026-11-20, HANDOFF 15)
# Specs: Docs/UI_Source/Home/spec/spec_<WBP>.json (made from the 5 mockups, coordinates in mockup px 1672x941).
#   Another folder can be given with P['spec_dir'] (must end with '/'), e.g. the locker: Docs/UI_Source/Locker/spec/ (HANDOFF 16).
#   'var': True on any element makes it a variable (buttons are always variables, texts only with var).
# Every element becomes a UMG widget at 1920x1080 (x 1920/1672): group -> CanvasPanel, box -> Image (RoundedBox brush),
# img -> Image (texture), text -> TextBlock (F_NotoSansKR, auto size), button -> Button (+ CanvasPanel <name>_Content), blur -> BackgroundBlur,
# 🆕 (2026-11-24) nine -> Image with the orange 9-slice (T_UI_Orange9, drawn as Box) that is not a button (e.g. the active tab look).
# 🆕 (2026-11-24, locker) scroll -> ScrollBox (bar style from the spec: track / thumb rounded boxes, no edge shadows)
#     + SizeBox <name>_Size (content w x h) + CanvasPanel <name>_Content; children of the scroll go into that canvas,
#     their rects are absolute mockup coordinates (as if not scrolled), the content's top-left = the scroll's top-left.
#     🆕 (2026-11-24, training setup) 'always': False -> the bar only shows when the content is longer than the box;
#     'size_var': True -> <name>_Size is a variable (the graph sets its height for a list that grows).
# 🆕 (2026-11-24, training setup) a 'box' button can have its own hovered / pressed look: 'hfill', 'houtline', 'how' (outline width), 'pfill'.
# 'stretch_xy': True on any element = full stretch to its parent (e.g. a full-screen background picture).
# 🆕 (2026-11-24, record popup) text 'wrap': <width in mockup px> -> auto wrap at that width (two-line record texts).
# 🆕 (2026-11-24, phase 6) box 'block': True -> Visible (hit-testable) like 'DimTint': a popup's full-screen dim then keeps clicks
#     from reaching the screen under it (훈련 기록 / 훈련 보상 over the setup screen or the training HUD).
# 🆕 (2026-11-24, training HUD) widget -> a user widget of class 'cls' (e.g. WBP_CameraView in WBP_TrainingHUD), hit-test invisible;
#     'vis': False on any element (not only groups) -> Collapsed at start (the graph shows it).
# 🆕 (2026-11-27, HANDOFF 20) P['ui_dir'] = the folder of the widget blueprint (default /Game/_Jelly/Home/UI; textures still from
#     /Game/_Jelly/Home/UI/Textures), e.g. /Game/_Jelly/UI for the stage clear panel WBP_StageClear2.
#     slider -> ProgressBar <name>_Bar on 'track' (rounded track_col background + fill_tex as Box 9-slice, margin 0.45 x) under a
#     Slider <name> whose thumb is knob_tex (knob_px mockup px); the Slider spans x0 - knob w / 2 .. x1 + knob w / 2 so its knob
#     centre = x0 + value * (x1 - x0) = the end of the fill; no bar of its own, IndentHandle off, step 0.01. Both are variables.
#     toggle -> CheckBox drawn with on_tex / off_tex (hovered: light tint), variable. Button style 'tex3' = the picture tex9 as a
#     horizontal 3-slice (Box, margin cap / 0 / cap / 0; tex9_px = its size in screen px, default = the picture's own size).
#     'block': True on an img (like box) = Visible, so clicks do not reach the screen under it (settings opens on top of home).
# Widgets are added with UMGToolSet (call_method on its CDO). Run with P={'only': ['WBP_Home'], 'fresh': True}.
#   fresh=True deletes the old widget blueprint first (only before the event graphs exist!). fresh=False keeps the asset and
#   re-applies slots/properties to widgets that already exist (names must not change), adding missing ones.
# Run: py P={'only':['WBP_Home']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_home_ui.py',encoding='utf-8').read())
# Log 'CLAUDE| HUI'.
import unreal, json, os, traceback
def L(*a):
    unreal.log('CLAUDE| HUI ' + ' '.join(str(x) for x in a))
S = 1920.0 / 1672.0
UIP = '/Game/_Jelly/Home/UI'
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
UMG = unreal.get_default_object(unreal.UMGToolSet)
try:
    P
except NameError:
    P = {}
P.setdefault('only', ['WBP_Home']); P.setdefault('fresh', False); P.setdefault('save', True); P.setdefault('ui_dir', UIP)
SPEC = P.get('spec_dir') or os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'Docs/UI_Source/Home/spec/').replace('\\', '/')
FONT = unreal.load_asset(UIP + '/Fonts/F_NotoSansKR')
VIS_HTI = unreal.SlateVisibility.HIT_TEST_INVISIBLE
VIS_SHTI = unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE
def V2S(x, y):
    # FSlateBrush::ImageSize is FDeprecateSlateVector2D in UE 5.x
    v = unreal.DeprecateSlateVector2D()
    try:
        v.set_editor_property('x', float(x)); v.set_editor_property('y', float(y))
    except Exception:
        v.import_text('(X=%f,Y=%f)' % (float(x), float(y)))
    return v
def lin(c):
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    a = c[3] if len(c) > 3 else 1.0
    return unreal.LinearColor(f(c[0]), f(c[1]), f(c[2]), float(a))
def scol(c):
    sc = unreal.SlateColor()
    sc.set_editor_property('specified_color', lin(c))
    return sc
def tex(name):
    t = unreal.load_asset(UIP + '/Textures/' + name)
    if t is None:
        raise RuntimeError('texture missing ' + name)
    return t
def rounded_brush(fill, outline=None, ow=1.5, radii=(12, 12, 12, 12)):
    b = unreal.SlateBrush()
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX)
    b.set_editor_property('tint_color', scol(fill))
    o = unreal.SlateBrushOutlineSettings()
    o.set_editor_property('corner_radii', unreal.Vector4(radii[0] * S, radii[1] * S, radii[2] * S, radii[3] * S))
    o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS)
    if outline:
        o.set_editor_property('color', scol(outline)); o.set_editor_property('width', float(ow * S))
    else:
        o.set_editor_property('color', scol((0, 0, 0, 0.0))); o.set_editor_property('width', 0.0)
    b.set_editor_property('outline_settings', o)
    return b
def image_brush(t, size, tint=None, draw=unreal.SlateBrushDrawType.IMAGE, margin=None):
    b = unreal.SlateBrush()
    b.set_editor_property('resource_object', t)
    b.set_editor_property('image_size', V2S(size[0], size[1]))
    b.set_editor_property('draw_as', draw)
    b.set_editor_property('tint_color', scol(tint if tint else (255, 255, 255, 1.0)))
    if margin is not None:
        b.set_editor_property('margin', unreal.Margin(margin, margin, margin, margin))
    return b
def nobrush():
    b = unreal.SlateBrush(); b.set_editor_property('draw_as', unreal.SlateBrushDrawType.NO_DRAW_TYPE); return b
def button_style(e):
    st = unreal.ButtonStyle()
    r = e.get('rad', 12)
    if e['style'] == 'orange':
        t = tex('T_UI_Orange9'); sz = (4 * r * S, 4 * r * S)
        n = image_brush(t, sz, (255, 255, 255, 1.0), unreal.SlateBrushDrawType.BOX, 0.25)
        h = image_brush(t, sz, (255, 236, 214, 1.0), unreal.SlateBrushDrawType.BOX, 0.25)
        p = image_brush(t, sz, (214, 200, 186, 1.0), unreal.SlateBrushDrawType.BOX, 0.25)
    elif e['style'] == 'tex3':
        t = tex(e['tex9']); sz = e.get('tex9_px') or (t.blueprint_get_size_x(), t.blueprint_get_size_y()); c = float(e['cap'])
        def b3(tint):
            b = image_brush(t, sz, tint, unreal.SlateBrushDrawType.BOX)
            b.set_editor_property('margin', unreal.Margin(c, 0, c, 0))
            return b
        n = b3((255, 255, 255, 1.0)); h = b3((255, 236, 214, 1.0)); p = b3((214, 200, 186, 1.0))
    elif e['style'] == 'box':
        f = e['fill']; o = e['outline']
        n = rounded_brush(f, o, e.get('ow', 1.5), [r] * 4)
        if e.get('hfill'):
            h = rounded_brush(e['hfill'], e.get('houtline') or o, e.get('how') or e.get('ow', 1.5), [r] * 4)
        else:
            h = rounded_brush([min(255, v * 1.35 + 8) for v in f[:3]] + [f[3]], [min(255, v * 1.3 + 20) for v in o[:3]] + [1.0], e.get('ow', 1.5), [r] * 4)
        if e.get('pfill'):
            p = rounded_brush(e['pfill'], e.get('houtline') or o, e.get('how') or e.get('ow', 1.5), [r] * 4)
        else:
            p = rounded_brush([v * 0.8 for v in f[:3]] + [f[3]], o, e.get('ow', 1.5), [r] * 4)
    else:
        n = nobrush()
        h = rounded_brush((255, 255, 255, 0.10), None, 0, [r] * 4)
        p = rounded_brush((255, 255, 255, 0.18), None, 0, [r] * 4)
    st.set_editor_property('normal', n); st.set_editor_property('hovered', h); st.set_editor_property('pressed', p)
    st.set_editor_property('disabled', n)
    st.set_editor_property('normal_padding', unreal.Margin(0, 0, 0, 0)); st.set_editor_property('pressed_padding', unreal.Margin(0, 0, 0, 0))
    return st
def anchor_data(off, amin, amax, align):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(*amin)); an.set_editor_property('maximum', unreal.Vector2D(*amax))
    ad.set_editor_property('anchors', an)
    ad.set_editor_property('alignment', unreal.Vector2D(*align))
    return ad
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
def build(spec):
    name = spec['name']; path = P['ui_dir'] + '/' + name
    if P['fresh'] and EAL.does_asset_exist(path):
        EAL.delete_asset(path); L(name, 'deleted old')
    if EAL.does_asset_exist(path):
        wbp = unreal.load_asset(path)
    else:
        f = unreal.WidgetBlueprintFactory(); f.set_editor_property('parent_class', unreal.UserWidget)
        wbp = AT.create_asset(name, P['ui_dir'], unreal.WidgetBlueprint, f)
    W = {}
    try:
        res = UMG.call_method('GetWidgets', (wbp,))
        for info in res.get_editor_property('widgets'):
            w = as_obj(info.get_editor_property('widget'))
            if w is not None:
                W[w.get_name()] = w
    except Exception as ex:
        L(name, 'GetWidgets failed', ex)
    def add(cls, nm, parent):
        if nm in W:
            return W[nm]
        info = UMG.call_method('AddWidget', (wbp, cls, nm, parent, -1))
        w = as_obj(info.get_editor_property('widget'))
        if w is None:
            raise RuntimeError('AddWidget failed ' + nm)
        if w.get_name() != nm:
            L(name, 'renamed', nm, '->', w.get_name())
        W[nm] = w
        return w
    root = add(unreal.CanvasPanel, 'Root', None)
    els = {e['name']: e for e in spec['els']}
    rect_of = {None: [0, 0, 1672, 941]}
    container = {None: root}
    nvar = 0
    for e in spec['els']:
        t = e['type']; pn = e.get('parent')
        parent_w = container[pn]; pr = rect_of[pn]
        if t == 'group':
            w = add(unreal.CanvasPanel, e['name'], parent_w); container[e['name']] = w; rect_of[e['name']] = e['rect']
            w.set_editor_property('visibility', VIS_SHTI if e.get('vis', True) else unreal.SlateVisibility.COLLAPSED)
        elif t == 'button':
            w = add(unreal.Button, e['name'], parent_w)
            w.set_editor_property('widget_style', button_style(e))
            w.set_editor_property('background_color', unreal.LinearColor(1, 1, 1, 1))
            c = add(unreal.CanvasPanel, e['name'] + '_Content', w)
            c.set_editor_property('visibility', VIS_HTI)
            bs = c.get_editor_property('slot')
            bs.set_editor_property('padding', unreal.Margin(0, 0, 0, 0))
            bs.set_editor_property('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_FILL)
            bs.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_FILL)
            container[e['name']] = c; rect_of[e['name']] = e['rect']
            UMG.call_method('ToggleWidgetAsVariable', (wbp, w, True)); nvar += 1
        elif t == 'nine':
            w = add(unreal.Image, e['name'], parent_w)
            r = e.get('rad', 12)
            w.set_editor_property('brush', image_brush(tex(e.get('tex', 'T_UI_Orange9')), (4 * r * S, 4 * r * S), e.get('tint'), unreal.SlateBrushDrawType.BOX, 0.25))
            w.set_editor_property('visibility', VIS_HTI)
        elif t == 'scroll':
            w = add(unreal.ScrollBox, e['name'], parent_w)
            def sp(obj, prop, val):
                try:
                    obj.set_editor_property(prop, val)
                except Exception as ex:
                    L(name, e['name'], 'prop', prop, 'failed', ex)
            horiz = e.get('horizontal', True)
            sp(w, 'orientation', unreal.Orientation.ORIENT_HORIZONTAL if horiz else unreal.Orientation.ORIENT_VERTICAL)
            sp(w, 'scroll_bar_visibility', unreal.SlateVisibility.VISIBLE)
            sp(w, 'always_show_scrollbar', bool(e.get('always', True)))
            sp(w, 'allow_overscroll', False)
            bpl, bpt, bpr, bpb = e['bar_pad']   # (not pr: that is the parent rect below)
            sp(w, 'scrollbar_padding', unreal.Margin(bpl * S, bpt * S, bpr * S, bpb * S))
            r = e.get('bar_rad', 9); th = e['thumb']
            bs = unreal.ScrollBarStyle()
            track = rounded_brush(e['track'], None, 0, [r] * 4)
            # 🆕 (2026-11-24) every brush of the bar gets ImageSize = the thickness: the thumb / slot images are SImages whose
            # desired size is the brush ImageSize (default 32 x 32), so without this the bar is 32 px thick whatever 'thickness' says
            # (the setup lists were 27 mockup px wide and covered the rows' right edge)
            tk = float(e['bar_w'] * S)
            for k, b in [('horizontal_background_image', track), ('vertical_background_image', rounded_brush(e['track'], None, 0, [r] * 4)),
                         ('horizontal_top_slot_image', nobrush()), ('horizontal_bottom_slot_image', nobrush()),
                         ('vertical_top_slot_image', nobrush()), ('vertical_bottom_slot_image', nobrush()),
                         ('normal_thumb_image', rounded_brush(th, None, 0, [r] * 4)),
                         ('hovered_thumb_image', rounded_brush([min(255, v * 1.12 + 10) for v in th[:3]] + [1.0], None, 0, [r] * 4)),
                         ('dragged_thumb_image', rounded_brush([min(255, v * 1.2 + 16) for v in th[:3]] + [1.0], None, 0, [r] * 4))]:
                b.set_editor_property('image_size', V2S(tk, tk))
                sp(bs, k, b)
            sp(bs, 'thickness', float(e['bar_w'] * S))
            sp(w, 'widget_bar_style', bs)
            sbs = unreal.ScrollBoxStyle()
            for k in ('top_shadow_brush', 'bottom_shadow_brush', 'left_shadow_brush', 'right_shadow_brush'):
                sp(sbs, k, nobrush())
            sp(w, 'widget_style', sbs)
            sp(w, 'scrollbar_thickness', unreal.Vector2D(e['bar_w'] * S, e['bar_w'] * S))
            cw, ch = e['content']
            sz = add(unreal.SizeBox, e['name'] + '_Size', w)
            sz.set_width_override(float(cw * S)); sz.set_height_override(float(ch * S))
            if e.get('size_var'):
                UMG.call_method('ToggleWidgetAsVariable', (wbp, sz, True)); nvar += 1
            zs = sz.get_editor_property('slot')
            sp(zs, 'padding', unreal.Margin(0, 0, 0, 0))
            c = add(unreal.CanvasPanel, e['name'] + '_Content', sz)
            c.set_editor_property('visibility', VIS_SHTI)
            cs = c.get_editor_property('slot')
            sp(cs, 'padding', unreal.Margin(0, 0, 0, 0))
            sp(cs, 'horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_FILL)
            sp(cs, 'vertical_alignment', unreal.VerticalAlignment.V_ALIGN_FILL)
            container[e['name']] = c; rect_of[e['name']] = [e['rect'][0], e['rect'][1], e['rect'][0] + cw, e['rect'][1] + ch]
            if e.get('var'):
                UMG.call_method('ToggleWidgetAsVariable', (wbp, w, True)); nvar += 1
        elif t == 'slider':
            def sp(obj, prop, val):
                try:
                    obj.set_editor_property(prop, val)
                except Exception as ex:
                    L(name, e['name'], 'prop', prop, 'failed', ex)
            tx0, ty0, tx1, ty1 = e['track']; kw, kh = e['knob_px']; yc = (ty0 + ty1) / 2.0; th = ty1 - ty0
            pb = add(unreal.ProgressBar, e['name'] + '_Bar', parent_w)
            pst = pb.get_editor_property('widget_style')     # the default style, so fields not set here keep sane brushes
            sp(pst, 'background_image', rounded_brush(e['track_col'], None, 0, [th / 2.0] * 4))
            fb = image_brush(tex(e['fill_tex']), (64, 24), None, unreal.SlateBrushDrawType.BOX)
            fb.set_editor_property('margin', unreal.Margin(0.45, 0, 0.45, 0))
            sp(pst, 'fill_image', fb); sp(pst, 'marquee_image', nobrush())
            sp(pb, 'widget_style', pst); sp(pb, 'percent', float(e['value']))
            sp(pb, 'fill_color_and_opacity', unreal.LinearColor(1, 1, 1, 1))
            sp(pb, 'bar_fill_type', unreal.ProgressBarFillType.LEFT_TO_RIGHT)
            pb.set_editor_property('visibility', VIS_HTI)
            UMG.call_method('ToggleWidgetAsVariable', (wbp, pb, True)); nvar += 1
            w = add(unreal.Slider, e['name'], parent_w)
            sst = w.get_editor_property('widget_style')
            for k in ('normal_bar_image', 'hovered_bar_image', 'disabled_bar_image', 'pressed_bar_image'):
                if k == 'pressed_bar_image' and not hasattr(sst, k):
                    continue
                sp(sst, k, nobrush())
            kt = tex(e['knob_tex'])
            sp(sst, 'normal_thumb_image', image_brush(kt, (kw * S, kh * S)))
            sp(sst, 'hovered_thumb_image', image_brush(kt, (kw * S, kh * S), (255, 246, 230, 1.0)))
            sp(sst, 'disabled_thumb_image', image_brush(kt, (kw * S, kh * S), (180, 180, 180, 1.0)))
            if hasattr(sst, 'pressed_thumb_image'):
                sp(sst, 'pressed_thumb_image', image_brush(kt, (kw * S, kh * S), (236, 228, 214, 1.0)))
            sp(sst, 'bar_thickness', float(th * S))
            sp(w, 'widget_style', sst); sp(w, 'value', float(e['value'])); sp(w, 'indent_handle', False); sp(w, 'step_size', 0.01)
            sp(w, 'slider_bar_color', unreal.LinearColor(1, 1, 1, 0)); sp(w, 'slider_handle_color', unreal.LinearColor(1, 1, 1, 1))
            UMG.call_method('ToggleWidgetAsVariable', (wbp, w, True)); nvar += 1
            for ww, (rx0, ry0, rx1, ry1) in ((pb, (tx0, ty0, tx1, ty1)), (w, (tx0 - kw / 2.0, yc - kh / 2.0, tx1 + kw / 2.0, yc + kh / 2.0))):
                sl = ww.get_editor_property('slot')
                sl.set_editor_property('layout_data', anchor_data(((rx0 - pr[0]) * S, (ry0 - pr[1]) * S, (rx1 - rx0) * S, (ry1 - ry0) * S), (0, 0), (0, 0), (0, 0)))
                sl.set_editor_property('auto_size', False)
            continue
        elif t == 'toggle':
            def sp(obj, prop, val):
                try:
                    obj.set_editor_property(prop, val)
                except Exception as ex:
                    L(name, e['name'], 'prop', prop, 'failed', ex)
            w = add(unreal.CheckBox, e['name'], parent_w)
            rx0, ry0, rx1, ry1 = e['rect']; sz = ((rx1 - rx0) * S, (ry1 - ry0) * S)
            cst = w.get_editor_property('widget_style')
            on = tex(e['on_tex']); off = tex(e['off_tex'])
            for k in ('background_image', 'background_hovered_image', 'background_pressed_image'):
                if hasattr(cst, k):
                    sp(cst, k, nobrush())        # UE 5 draws these behind the check picture (default = a dark box)
            for k in ('foreground_color', 'hovered_foreground', 'pressed_foreground', 'checked_foreground', 'checked_hovered_foreground',
                      'checked_pressed_foreground', 'undetermined_foreground'):
                if hasattr(cst, k):
                    sp(cst, k, scol((255, 255, 255, 1.0)))   # the check picture is tinted with the foreground colour
            for k, b in (('unchecked_image', image_brush(off, sz)), ('unchecked_hovered_image', image_brush(off, sz, (228, 238, 255, 1.0))),
                         ('unchecked_pressed_image', image_brush(off, sz, (205, 215, 230, 1.0))), ('checked_image', image_brush(on, sz)),
                         ('checked_hovered_image', image_brush(on, sz, (255, 242, 228, 1.0))), ('checked_pressed_image', image_brush(on, sz, (225, 215, 200, 1.0))),
                         ('undetermined_image', nobrush()), ('undetermined_hovered_image', nobrush()), ('undetermined_pressed_image', nobrush())):
                sp(cst, k, b)
            sp(cst, 'check_box_type', unreal.SlateCheckBoxType.CHECK_BOX)
            sp(cst, 'padding', unreal.Margin(0, 0, 0, 0))
            sp(w, 'widget_style', cst)
            sp(w, 'checked_state', unreal.CheckBoxState.CHECKED if e.get('on', True) else unreal.CheckBoxState.UNCHECKED)
            UMG.call_method('ToggleWidgetAsVariable', (wbp, w, True)); nvar += 1
        elif t == 'blur':
            w = add(unreal.BackgroundBlur, e['name'], parent_w)
            w.set_editor_property('blur_strength', float(e.get('strength', 6)))
        elif t == 'box':
            w = add(unreal.Image, e['name'], parent_w)
            w.set_editor_property('brush', rounded_brush(e['fill'], e.get('outline'), e.get('ow', 1.5), e['radii']))
            w.set_editor_property('visibility', unreal.SlateVisibility.VISIBLE if e['name'] == 'DimTint' or e.get('block') else VIS_HTI)
        elif t == 'img':
            w = add(unreal.Image, e['name'], parent_w)
            w.set_editor_property('brush', image_brush(tex(e['tex']), e['tex_px'], e.get('tint')))
            w.set_editor_property('visibility', unreal.SlateVisibility.VISIBLE if e.get('block') else VIS_HTI)
        elif t == 'text':
            w = add(unreal.TextBlock, e['name'], parent_w)
            w.set_editor_property('text', e['s'])
            fi = unreal.SlateFontInfo()
            fi.set_editor_property('font_object', FONT); fi.set_editor_property('typeface_font_name', e['weight'])
            fi.set_editor_property('size', float(e['px'] * S * 0.75))
            w.set_editor_property('font', fi)
            w.set_editor_property('color_and_opacity', scol(e['color']))
            if e.get('shadow'):
                sx, sy, sa = e['shadow']
                w.set_editor_property('shadow_offset', unreal.Vector2D(sx * S, sy * S))
                w.set_editor_property('shadow_color_and_opacity', unreal.LinearColor(0, 0, 0, float(sa)))
            w.set_editor_property('justification', {'L': unreal.TextJustify.LEFT, 'C': unreal.TextJustify.CENTER, 'R': unreal.TextJustify.RIGHT}[e['align']])
            if e.get('wrap'):
                # 🆕 (2026-11-24, record popup) wrapped text: 'wrap' = line width in mockup px (the slot keeps auto size)
                w.set_editor_property('auto_wrap_text', True)
                w.set_editor_property('wrap_text_at', float(e['wrap'] * S))
            w.set_editor_property('visibility', VIS_HTI)
            if e.get('var'):
                UMG.call_method('ToggleWidgetAsVariable', (wbp, w, True)); nvar += 1
        elif t == 'widget':
            cls = unreal.load_class(None, e['cls'])
            if cls is None:
                raise RuntimeError('widget class missing ' + e['cls'])
            w = add(cls, e['name'], parent_w)
            w.set_editor_property('visibility', VIS_HTI)
        else:
            raise RuntimeError('unknown type ' + t)
        if e.get('vis') is False and t != 'group':
            w.set_editor_property('visibility', unreal.SlateVisibility.COLLAPSED)
        if e.get('var') and t not in ('button', 'text', 'scroll'):
            # groups / images / boxes the graph has to reach (locker: Card<i>Sel, Card<i>Lock, Detail<i>, EquipOn ...)
            UMG.call_method('ToggleWidgetAsVariable', (wbp, w, True)); nvar += 1
        # ---- slot layout ----
        sl = w.get_editor_property('slot')
        if not isinstance(sl, unreal.CanvasPanelSlot):
            continue
        x0, y0, x1, y1 = e.get('rect', [0, 0, 0, 0])
        pw, ph = pr[2] - pr[0], pr[3] - pr[1]
        if e.get('stretch_xy') or pn == 'Dim':
            ad = anchor_data((0, 0, 0, 0), (0, 0), (1, 1), (0, 0))
        elif e.get('stretch_x'):
            ad = anchor_data(((x0 - pr[0]) * S, (y0 - pr[1]) * S, (pr[2] - x1) * S, (y1 - y0) * S), (0, 0), (1, 0), (0, 0))
        else:
            ax, ay = e.get('anchor') or (0, 0)
            apx, apy = pr[0] + ax * pw, pr[1] + ay * ph
            if t == 'text':
                axt = {'L': 0.0, 'C': 0.5, 'R': 1.0}[e['align']]
                ad = anchor_data(((e['pos'][0] - apx) * S, (e['pos'][1] - apy) * S, 0, 0), (ax, ay), (ax, ay), (axt, 0.0))
            else:
                ad = anchor_data(((x0 - apx) * S, (y0 - apy) * S, (x1 - x0) * S, (y1 - y0) * S), (ax, ay), (ax, ay), (0, 0))
        sl.set_editor_property('layout_data', ad)
        sl.set_editor_property('auto_size', t == 'text')
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
    if P['save']:
        EAL.save_asset(path, only_if_is_dirty=False)
    L(name, 'widgets', len(W), 'vars', nvar, 'saved', P['save'])
try:
    for nm in P['only']:
        spec = json.load(open(SPEC + 'spec_%s.json' % nm, encoding='utf-8'))
        build(spec)
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
