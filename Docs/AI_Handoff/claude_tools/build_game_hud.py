# build_game_hud.py - new look of the game HUD pieces from the designer mockups (2026-11-30, HANDOFF 24, Docs/UI_Source/GameHUD/)
# Editor Python, not during Play. Steps (P['steps'], default = all in this order):
#   tex       Docs/UI_Source/GameHUD/textures/T_GH_*.png -> /Game/_Jelly/UI/Textures/GameHUD (UI texture settings)
#             outlined rounded boxes use the baked T_GH_Box9_* textures (textures/_box9.json), see rounded()
#   camview   WBP_CameraView: new root 'Frame' (Overlay, clips), camera picture covers the box (ScaleToFill), guide text / badge / waiting
#             panel stay unscaled on top. C++ names (CameraImage, StatusText, TrackingBadge, WaitingPanel) unchanged
#   expanel   WBP_ExercisePanel: panel / labels / two 3:4 boxes / count bar from spec 'expanel'; Tick splits CountText into CountNow / CountMax
#   subpanel  WBP_Subtitle: practice panel on the right from the start, new panel end values, demo pictures T_GH_Demo_Squat / _Oblique, slot defaults
#   card      WBP_Subtitle: horizontal action card (CardCanvas), CardBG / TimeBar look, card + camera panel + wind gauge slots
#   cardlogic WBP_Subtitle function CardIconFor(Name) -> icon; ShowActionCard uses it; BP_Player card title "3초 안에"
#   campanel  WBP_CameraPanel: no title, the camera fills the panel (6 px navy frame with rounded corners)
#   bosshud   WBP_BossHP left of the new card (right edge 16 px left of it), WBP_BossItem below the new gauge
#   gauge     WBP_WindGauge: m05 look (panel, key, cells), UpdateCells pictures, PlayDamage step 139
#   tutstart  WBP_TutorialStart from spec 'tutstart' + bool ShowLunge (Construct picks the 4th step)
#   mainstart WBP_MainStageStart from spec 'mainstart' + HomeButton -> L_Home, Tick = new intro (Dim, BgBlur, PanelGroup)
#   tutclear  WBP_TutorialClear from spec 'tutclear' + GoHome / Retry (fade 0.35 s -> Open Level)
#   tutend    BP_Player TutorialEnd: no black fade, mouse cursor + Game And UI, ManagerRef.TutClearWidget; BP_GameManager Enter -> GoHome
#   home      WBP_Home.ChapterDesc / WBP_ChapterSelect.CardCName = "폐기 레일"
#   reload    (only when named) discard unsaved changes of the WIDGET blueprints in P['reload'] after a step stopped half way
#             (never actor blueprints: reloading BP_Player / BP_GameManager crashed the editor)
# Re-runnable: widgets are found by name (moved / restyled, not doubled), graph parts are skipped when already there.
# Run: py P={'steps':['tex']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_game_hud.py',encoding='utf-8').read())
# Log 'CLAUDE| GH'.
import unreal, json, os, traceback
ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
from editor_toolset.toolsets.blueprint import _BlueprintCache
def L(*a):
    unreal.log('CLAUDE| GH ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
ALL = ['tex', 'camview', 'expanel', 'subpanel', 'card', 'cardlogic', 'campanel', 'bosshud', 'gauge', 'tutstart', 'mainstart', 'tutclear', 'tutend', 'home']
P.setdefault('steps', ALL)
S = 1920.0 / 1672.0
SRC = ROOT + 'Docs/UI_Source/GameHUD/'
TEXP = '/Game/_Jelly/UI/Textures/GameHUD'
UI = '/Game/_Jelly/UI'
FONT = unreal.load_asset('/Game/_Jelly/Home/UI/Fonts/F_NotoSansKR')
SPEC = json.load(open(SRC + 'spec/spec_gamehud.json', encoding='utf-8')) if os.path.exists(SRC + 'spec/spec_gamehud.json') else {}
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
UMG = unreal.get_default_object(unreal.UMGToolSet)
HTI = unreal.SlateVisibility.HIT_TEST_INVISIBLE
SHTI = unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE
NAVY = (5, 32, 54)
# ---------------- brushes / text ----------------
def V2S(x, y):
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
    sc = unreal.SlateColor(); sc.set_editor_property('specified_color', lin(c)); return sc
def tex(name):
    for d in (TEXP, '/Game/_Jelly/Home/UI/Textures', UI + '/Textures/Tutorial'):
        t = unreal.load_asset(d + '/' + name)
        if t is not None:
            return t
    raise RuntimeError('texture missing ' + name)
_B9 = {}
def _n3(c):
    return [round(float(v), 3) for v in c[:3]]
def _b9_key(fill, outline, ow, rad, scale):
    return {'fill': _n3(fill) + [round(float(fill[3]) if len(fill) > 3 else 1.0, 3)], 'outline': _n3(outline),
            'ow': round(float(ow), 3), 'rad': round(float(rad), 3), 'scale': round(float(scale), 5)}
def rounded(fill, outline=None, ow=2.0, rad=12, scale=S):
    # outlined boxes: UE 5.8 draws a ROUNDED_BOX outline even at render opacity 0 (the HUD fades with opacity) ->
    # use the baked 9-slice texture with the same values (Docs/UI_Source/GameHUD/textures/_box9.json, make_gamehud_tex.py)
    if outline:
        if not _B9 and os.path.exists(SRC + 'textures/_box9.json'):
            _B9.update(json.load(open(SRC + 'textures/_box9.json', encoding='utf-8')))
        k = _b9_key(fill, outline, ow, rad, scale)
        for nm, d in _B9.items():
            if all(d[f] == k[f] for f in k):
                t = tex(nm)
                if t is not None:
                    return ibrush(t, (d['size'], d['size']), None, unreal.SlateBrushDrawType.BOX, d['corner'] / float(d['size']))
        L('no 9-slice texture for', k, '- ROUNDED_BOX (its outline shows through opacity 0)')
    b = unreal.SlateBrush()
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX)
    b.set_editor_property('tint_color', scol(fill))
    o = unreal.SlateBrushOutlineSettings()
    r = rad * scale
    o.set_editor_property('corner_radii', unreal.Vector4(r, r, r, r))
    o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS)
    o.set_editor_property('color', scol(outline if outline else (0, 0, 0, 0.0)))
    o.set_editor_property('width', float(ow * scale) if outline else 0.0)
    b.set_editor_property('outline_settings', o)
    return b
def ibrush(t, size, tint=None, draw=unreal.SlateBrushDrawType.IMAGE, margin=None):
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
def finfo(weight, px):
    fi = unreal.SlateFontInfo()
    fi.set_editor_property('font_object', FONT); fi.set_editor_property('typeface_font_name', weight)
    fi.set_editor_property('size', float(px * S * 0.75))
    return fi
def btn_style(e):
    st = unreal.ButtonStyle(); r = e.get('rad', 12)
    if e['style'] == 'orange':
        t = tex('T_UI_Orange9'); sz = (4 * r * S, 4 * r * S)
        n = ibrush(t, sz, (255, 255, 255, 1.0), unreal.SlateBrushDrawType.BOX, 0.25)
        h = ibrush(t, sz, (255, 236, 214, 1.0), unreal.SlateBrushDrawType.BOX, 0.25)
        p = ibrush(t, sz, (214, 200, 186, 1.0), unreal.SlateBrushDrawType.BOX, 0.25)
    else:
        f = e['fill']; o = e['outline']
        n = rounded(f, o, e.get('ow', 2.0), r)
        h = rounded([min(255, v * 1.35 + 10) for v in f[:3]], [min(255, v * 1.15 + 20) for v in o[:3]], e.get('ow', 2.0), r)
        p = rounded([v * 0.8 for v in f[:3]], o, e.get('ow', 2.0), r)
    st.set_editor_property('normal', n); st.set_editor_property('hovered', h); st.set_editor_property('pressed', p)
    st.set_editor_property('disabled', n)
    st.set_editor_property('normal_padding', unreal.Margin(0, 0, 0, 0)); st.set_editor_property('pressed_padding', unreal.Margin(0, 0, 0, 0))
    return st
def anchor_data(off, amin, amax, align):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(*amin)); an.set_editor_property('maximum', unreal.Vector2D(*amax))
    ad.set_editor_property('anchors', an); ad.set_editor_property('alignment', unreal.Vector2D(*align))
    return ad
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
# ---------------- widget tree ----------------
def tree(wbp):
    W = {}
    res = UMG.call_method('GetWidgets', (wbp,))
    for info in res.get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w
    return W
def parent_name(w):
    try:
        p = w.get_parent()
        return p.get_name() if p else None
    except Exception:
        return None
def get_or_add(wbp, W, cls, nm, parent):
    if nm in W:
        w = W[nm]
        if parent is not None and parent_name(w) != parent.get_name():
            UMG.call_method('MoveWidget', (wbp, w, parent, -1))
            W.clear(); W.update(tree(wbp)); w = W[nm]
            L(wbp.get_name(), 'moved', nm, '->', parent.get_name())
        return w
    info = UMG.call_method('AddWidget', (wbp, cls, nm, parent, -1))
    w = as_obj(info.get_editor_property('widget'))
    if w is None:
        raise RuntimeError('AddWidget failed ' + nm)
    if w.get_name() != nm:
        L(wbp.get_name(), 'renamed', nm, '->', w.get_name())
    W[w.get_name()] = w
    return w
def remove(wbp, W, names):
    for nm in names:
        if nm in W:
            UMG.call_method('RemoveWidget', (wbp, W[nm]))
            L(wbp.get_name(), 'removed', nm)
    W.clear(); W.update(tree(wbp))
def var_on(wbp, w):
    UMG.call_method('ToggleWidgetAsVariable', (wbp, w, True))
def overlay_slot(w, h='fill', v='fill', pad=(0, 0, 0, 0)):
    sl = w.get_editor_property('slot')
    HA = {'fill': unreal.HorizontalAlignment.H_ALIGN_FILL, 'left': unreal.HorizontalAlignment.H_ALIGN_LEFT,
          'center': unreal.HorizontalAlignment.H_ALIGN_CENTER, 'right': unreal.HorizontalAlignment.H_ALIGN_RIGHT}
    VA = {'fill': unreal.VerticalAlignment.V_ALIGN_FILL, 'top': unreal.VerticalAlignment.V_ALIGN_TOP,
          'center': unreal.VerticalAlignment.V_ALIGN_CENTER, 'bottom': unreal.VerticalAlignment.V_ALIGN_BOTTOM}
    for k, val in (('horizontal_alignment', HA[h]), ('vertical_alignment', VA[v]), ('padding', unreal.Margin(*[float(x) for x in pad]))):
        try:
            sl.set_editor_property(k, val)
        except Exception as ex:
            L('slot prop', k, 'failed on', w.get_name(), ex)
def build_section(sec, W=None, root_widget=None):
    wbp = unreal.load_asset(sec['wbp'])
    if W is None:
        W = tree(wbp)
    remove(wbp, W, sec.get('remove', []))
    root = root_widget or W[sec['root']]
    rect_of = {None: sec['rect']}; container = {None: root}
    for e in sec['els']:
        t = e['type']; pn = e.get('parent'); pr = rect_of.get(pn, sec['rect'])
        parent_w = container[pn] if pn in container else W[pn]
        if t == 'canvas':
            w = get_or_add(wbp, W, unreal.CanvasPanel, e['name'], parent_w); w.set_editor_property('visibility', SHTI)
            container[e['name']] = w; rect_of[e['name']] = e['rect']
        elif t == 'box':
            w = get_or_add(wbp, W, unreal.Image, e['name'], parent_w)
            w.set_editor_property('brush', rounded(e['fill'], e.get('outline'), e.get('ow', 2.0), e.get('rad', 12)))
            w.set_editor_property('visibility', HTI)
        elif t == 'nine':
            w = get_or_add(wbp, W, unreal.Image, e['name'], parent_w)
            c = e.get('corner', 24) * S
            w.set_editor_property('brush', ibrush(tex(e['tex']), (4 * c, 4 * c), None, unreal.SlateBrushDrawType.BOX, 0.25))
            w.set_editor_property('visibility', HTI)
        elif t == 'img':
            w = get_or_add(wbp, W, unreal.Image, e['name'], parent_w)
            x0, y0, x1, y1 = e['rect']
            draw = unreal.SlateBrushDrawType.BOX if e.get('draw') == 'box' else unreal.SlateBrushDrawType.IMAGE
            size = ((x1 - x0) * S, (y1 - y0) * S) if e.get('draw') != 'box' else (56.0, 56.0)
            w.set_editor_property('brush', ibrush(tex(e['tex']), size, e.get('tint'), draw, e.get('margin')))
            w.set_editor_property('visibility', HTI)
        elif t == 'text':
            w = get_or_add(wbp, W, unreal.TextBlock, e['name'], parent_w)
            w.set_editor_property('text', e['s'])
            w.set_editor_property('font', finfo(e['weight'], e['px']))
            w.set_editor_property('color_and_opacity', scol(e['color']))
            if e.get('shadow'):
                sx, sy, sa = e['shadow']
                w.set_editor_property('shadow_offset', unreal.Vector2D(sx * S, sy * S))
                w.set_editor_property('shadow_color_and_opacity', unreal.LinearColor(0, 0, 0, float(sa)))
            w.set_editor_property('justification', {'L': unreal.TextJustify.LEFT, 'C': unreal.TextJustify.CENTER, 'R': unreal.TextJustify.RIGHT}[e['align']])
            w.set_editor_property('visibility', HTI)
        elif t == 'button':
            w = get_or_add(wbp, W, unreal.Button, e['name'], parent_w)
            w.set_editor_property('widget_style', btn_style(e))
            w.set_editor_property('background_color', unreal.LinearColor(1, 1, 1, 1))
            w.set_editor_property('visibility', unreal.SlateVisibility.VISIBLE)
            var_on(wbp, w)
        elif t == 'blur':
            w = get_or_add(wbp, W, unreal.BackgroundBlur, e['name'], parent_w)
            w.set_editor_property('blur_strength', float(e.get('strength', 6)))
            w.set_editor_property('visibility', HTI)
        elif t == 'keep':
            if e['name'] not in W:
                raise RuntimeError('keep: no widget ' + e['name'])
            w = get_or_add(wbp, W, None, e['name'], parent_w)
            if e.get('vis') is False:
                w.set_editor_property('visibility', unreal.SlateVisibility.COLLAPSED)
        else:
            raise RuntimeError('unknown type ' + t)
        if e.get('vis') is False and t != 'keep':
            w.set_editor_property('visibility', unreal.SlateVisibility.COLLAPSED)
        if e.get('var') and t != 'button':
            var_on(wbp, w)
        sl = w.get_editor_property('slot')
        if not isinstance(sl, unreal.CanvasPanelSlot):
            continue
        if e.get('stretch'):
            ad = anchor_data((0, 0, 0, 0), (0, 0), (1, 1), (0, 0))
        else:
            ax, ay = e.get('anchor') or (0, 0)
            apx, apy = pr[0] + ax * (pr[2] - pr[0]), pr[1] + ay * (pr[3] - pr[1])
            if t == 'text':
                axt = {'L': 0.0, 'C': 0.5, 'R': 1.0}[e['align']]
                ad = anchor_data(((e['pos'][0] - apx) * S, (e['pos'][1] - apy) * S, 0, 0), (ax, ay), (ax, ay), (axt, 0.0))
            else:
                x0, y0, x1, y1 = e['rect']
                ad = anchor_data(((x0 - apx) * S, (y0 - apy) * S, (x1 - x0) * S, (y1 - y0) * S), (ax, ay), (ax, ay), (0, 0))
        sl.set_editor_property('layout_data', ad)
        sl.set_editor_property('auto_size', t == 'text')
        sl.set_editor_property('z_order', int(e.get('z') or 0))
    return wbp, W
def compile_save_wbp(wbp, path):
    ok = UMG.call_method('CompileWidgetBlueprint', (wbp,))
    st = str(wbp.get_editor_property('status'))
    L(path.split('/')[-1], 'compiled', ok, st)
    if 'ERROR' in st.upper():
        raise RuntimeError('compile error (not saved) ' + path)
    EAL.save_asset(path, only_if_is_dirty=False)
def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '')
def ev_name(n):
    try:
        return str(n.get_editor_property('custom_function_name'))
    except Exception:
        return title(n)
def by_name(g, nm):
    for n in BT.find_nodes(g, ''):
        if n.get_name() == nm:
            return n
    return None
def setpin(n, pname, val):
    p = pin(n, pname)
    if not p.set_pin_value(str(val)):
        raise RuntimeError('pin %s refused %s' % (pname, val))
def set_obj_pin(n, pname, path):
    unreal.load_object(None, path)
    p = pin(n, pname); p.set_pin_value(path)
    if path.split('.')[-1] not in str(p.get_pin_value()):
        raise RuntimeError('object pin %s empty (%s)' % (pname, p.get_pin_value()))
def tpath(name):
    return TEXP + '/' + name + '.' + name
def owned_pure(n, dead):
    # pure nodes feeding n whose every output goes into dead nodes
    out = []
    for p in pins(n, IN):
        for q in p.list_connected_pins():
            m = q.get_owning_node()
            if m in dead or m in out or has_exec(m):
                continue
            outs = [r.get_owning_node() for pp in pins(m, OUT) for r in pp.list_connected_pins()]
            if all(o in dead or o in out or o is n for o in outs):
                out.append(m); out += [x for x in owned_pure(m, dead | {n}) if x not in out]
    return out
STEPS = {}
def step(f):
    STEPS[f.__name__[5:]] = f; return f
# =============== tex ===============
@step
def step_tex():
    d = SRC + 'textures/'
    files = sorted(f for f in os.listdir(d) if f.startswith('T_GH_') and f.endswith('.png') and (not P.get('only_tex') or f[:-4] in P['only_tex']))
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        t.filename = d + f; t.destination_path = TEXP; t.destination_name = f[:-4]
        t.automated = True; t.save = False; t.replace_existing = True
        tasks.append(t)
    AT.import_asset_tasks(tasks)
    n = 0
    for f in files:
        path = TEXP + '/' + f[:-4]
        tx = unreal.load_asset(path)
        if tx is None:
            L('missing after import', path); continue
        tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tx.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
        tx.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tx.set_editor_property('never_stream', True); tx.set_editor_property('srgb', True)
        EAL.save_asset(path, only_if_is_dirty=False); n += 1
    L('tex', n, '/', len(files))
# =============== camview ===============
@step
def step_camview():
    path = UI + '/WBP_CameraView'; wbp = unreal.load_asset(path); W = tree(wbp)
    if 'Frame' not in W:
        res = UMG.call_method('WrapWidgets', (wbp, [W['Fit']], unreal.Overlay.static_class()))
        W = tree(wbp)
        new = [n for n in W if n not in ('Fit', 'ViewSize', 'View', 'WaitingPanel', 'CameraImage', 'StatusText', 'TrackingBadge', 'BadgeText')]
        L('wrap made', new)
        UMG.call_method('RenameWidget', (wbp, W[new[0]], 'Frame')); W = tree(wbp)
    fr = W['Frame']
    if parent_name(fr) is not None:
        raise RuntimeError('Frame is not the root (parent %s)' % parent_name(fr))
    fr.set_editor_property('clipping', unreal.WidgetClipping.CLIP_TO_BOUNDS)
    fr.set_editor_property('visibility', HTI)
    for nm in ('WaitingPanel', 'StatusText', 'TrackingBadge'):
        get_or_add(wbp, W, None, nm, fr)
    # order in Frame: WaitingPanel, Fit (camera), StatusText, TrackingBadge
    UMG.call_method('MoveWidget', (wbp, W['WaitingPanel'], fr, 0)); W = tree(wbp)
    W['Fit'].set_editor_property('stretch', unreal.Stretch.SCALE_TO_FILL)
    overlay_slot(W['Fit'], 'fill', 'fill')
    wp = W['WaitingPanel']; overlay_slot(wp, 'fill', 'fill')
    wp.set_editor_property('background', rounded((9, 26, 44), None, 0, 0))
    stx = W['StatusText']; overlay_slot(stx, 'center', 'bottom', (14 * S, 0, 14 * S, 16 * S))
    stx.set_editor_property('font', finfo('Bold', 19)); stx.set_editor_property('color_and_opacity', scol((255, 255, 255)))
    stx.set_editor_property('shadow_offset', unreal.Vector2D(0, 2)); stx.set_editor_property('shadow_color_and_opacity', unreal.LinearColor(0, 0, 0, 0.75))
    stx.set_editor_property('justification', unreal.TextJustify.CENTER); stx.set_editor_property('auto_wrap_text', True)
    tb = W['TrackingBadge']; overlay_slot(tb, 'left', 'bottom', (14 * S, 0, 0, 14 * S))
    tb.set_editor_property('background', rounded((4, 22, 48, 0.92), (40, 78, 128), 1.5, 19))
    tb.set_editor_property('padding', unreal.Margin(10 * S, 5 * S, 14 * S, 6 * S))
    if 'BadgeRow' not in W:
        UMG.call_method('WrapWidgets', (wbp, [W['BadgeText']], unreal.HorizontalBox.static_class())); W = tree(wbp)
        new = [n for n in W if n.startswith('HorizontalBox')]
        UMG.call_method('RenameWidget', (wbp, W[new[0]], 'BadgeRow')); W = tree(wbp)
    dot = get_or_add(wbp, W, unreal.Image, 'BadgeDot', W['BadgeRow'])
    UMG.call_method('MoveWidget', (wbp, dot, W['BadgeRow'], 0)); W = tree(wbp); dot = W['BadgeDot']
    dot.set_editor_property('brush', rounded((24, 230, 60), None, 0, 8))
    db = dot.get_editor_property('brush'); db.set_editor_property('image_size', V2S(15 * S, 15 * S)); dot.set_editor_property('brush', db)
    sl = dot.get_editor_property('slot')
    sl.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER); sl.set_editor_property('padding', unreal.Margin(0, 0, 8 * S, 0))
    bt = W['BadgeText']; bt.set_editor_property('font', finfo('Bold', 23)); bt.set_editor_property('color_and_opacity', scol((255, 255, 255)))
    bt.set_editor_property('text', '인식 중')
    sl = bt.get_editor_property('slot'); sl.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)
    sl.set_editor_property('padding', unreal.Margin(0, 0, 0, 0))
    compile_save_wbp(wbp, path)
    L('camview tree', [(n, parent_name(w)) for n, w in tree(wbp).items()])
# =============== expanel ===============
@step
def step_expanel():
    sec = SPEC['expanel']; path = sec['wbp']; wbp = unreal.load_asset(path); W = tree(wbp)
    pw, ph = sec['size']
    ps = W['PanelSize']; ps.set_width_override(pw * S); ps.set_height_override(ph * S)
    W['PanelBG'].set_editor_property('brush', ibrush(tex('T_GH_Panel9'), (4 * 24 * S, 4 * 24 * S), None, unreal.SlateBrushDrawType.BOX, 0.25))
    wbp, W = build_section(sec, W)
    sb = W['ScaleBox_0']; sb.set_editor_property('stretch', unreal.Stretch.SCALE_TO_FIT)
    # count: Tick splits CountText ("n / m") into CountNow / CountMax (callers keep writing CountText)
    g = BT.get_graph(wbp, 'EventGraph')
    BT.compile_blueprint(wbp); _BlueprintCache.invalidate(wbp)
    tick = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_Event) and 'Tick' in title(n)]
    tick = tick[0]
    if list(pin(tick, 'then', True).list_connected_pins()):
        L('expanel tick already set - skipped')
    else:
        x0, y0 = node_xy(tick)
        gt = node(g, find_any(g, [('GetText', 'TextBlock|GetText'), ('GetText', 'GetText(Text)'), ('GetText', None)], ctx=WV(g, 'CountText', x0, y0 + 300)), x0 + 200, y0 + 300)
        link(WV(g, 'CountText', x0, y0 + 300), None, gt, 'self')
        ts = node(g, find_tid(g, 'ToString(Text)', 'ToString(Text)'), x0 + 420, y0 + 300); link(opin(gt, 'ReturnValue'), None, ts, 'InText')
        sp = node(g, find_any(g, [('Split', 'Utilities|String|Split'), ('Split', 'String|Split')]), x0 + 640, y0 + 300)
        link(opin(ts, 'ReturnValue'), None, sp, 'SourceString'); setv(sp, 'InStr', ' / ')
        t1 = node(g, find_tid(g, 'ToText(String)', 'ToText(String)'), x0 + 900, y0 + 260); link(opin(sp, 'LeftS'), None, t1, 'InString')
        ap = node(g, find_any(g, [('Append', 'Utilities|String|Append'), ('Append', 'String|Append')]), x0 + 900, y0 + 420)
        setv(ap, 'A', '/ '); link(opin(sp, 'RightS'), None, ap, 'B')
        t2 = node(g, find_tid(g, 'ToText(String)', 'ToText(String)'), x0 + 1120, y0 + 420); link(opin(ap, 'ReturnValue'), None, t2, 'InString')
        s1 = set_text(g, tick, 'then', WV(g, 'CountNow', x0 + 1000, y0 + 160), opin(t1, 'ReturnValue'), x0 + 1200, y0)
        set_text(g, s1, 'then', WV(g, 'CountMax', x0 + 1400, y0 + 160), opin(t2, 'ReturnValue'), x0 + 1600, y0)
        L('expanel tick built')
    compile_save_wbp(wbp, path)
# =============== subpanel ===============
PANEL_END = dict(X=-(1672 - 1640) * S, Y=((71 + 838) / 2.0) * S - 540.0, Scale=1.0)
@step
def step_subpanel():
    path = UI + '/WBP_Subtitle'; wbp = unreal.load_asset(path); g = BT.get_graph(wbp, 'EventGraph')
    def ev(nm):
        r = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == nm]
        if len(r) != 1:
            raise RuntimeError('event %s: %d' % (nm, len(r)))
        return r[0]
    def chain(e):
        out = []; cur = e
        while True:
            nx = [p.get_owning_node() for p in exec_pin(cur, True).list_connected_pins()] if any(is_exec(p) for p in pins(cur, OUT)) else []
            if len(nx) != 1:
                break
            cur = nx[0]; out.append(cur)
        return out
    # ShowPracticePanel: PanelT 1, PanelAtCenter false
    for n in chain(ev('ShowPracticePanel')):
        t = title(n)
        if t == 'SetPanelT':
            setpin(n, 'PanelT', '1.0')
        if t == 'SetPanelAtCenter':
            setpin(n, 'PanelAtCenter', 'false')
    # end values (squat + oblique) and the squat demo picture
    for evn in ('UpdateExercisePanel', 'ShowObliquePractice'):
        for n in chain(ev(evn)):
            t = title(n)
            if t == 'SetPanelEndScale':
                setpin(n, 'PanelEndScale', '%.3f' % PANEL_END['Scale'])
            elif t == 'SetPanelEndX':
                setpin(n, 'PanelEndX', '%.3f' % PANEL_END['X'])
            elif t == 'SetPanelEndY':
                setpin(n, 'PanelEndY', '%.3f' % PANEL_END['Y'])
            elif t.startswith('SetBrushfromTexture') or t.startswith('SetBrushFromTexture'):
                v = str(pin(n, 'Texture').get_pin_value())
                if 'T_UI_DemoImage' in v:
                    set_obj_pin(n, 'Texture', tpath('T_GH_Demo_Squat'))
                elif '/T_UI_Oblique_Tile.' in v:
                    set_obj_pin(n, 'Texture', tpath('T_GH_Demo_Oblique'))
    W = tree(wbp)
    sl = W['ExercisePanel'].get_editor_property('slot')
    sl.set_editor_property('layout_data', anchor_data((PANEL_END['X'], PANEL_END['Y'], 0, 0), (1, 0.5), (1, 0.5), (1, 0.5)))
    sl.set_editor_property('auto_size', True)
    rt = W['ExercisePanel'].get_editor_property('render_transform'); rt.set_editor_property('scale', unreal.Vector2D(1, 1))
    W['ExercisePanel'].set_editor_property('render_transform', rt)
    compile_save_wbp(wbp, path)
    L('subpanel end', PANEL_END)
# =============== card ===============
@step
def step_card():
    sec = SPEC['card']; path = sec['wbp']; wbp = unreal.load_asset(path); W = tree(wbp)
    cx0, cy0, cx1, cy1 = sec['card']
    ac = W['ActionCard']; ac.set_width_override((cx1 - cx0) * S); ac.set_height_override((cy1 - cy0) * S)
    sl = ac.get_editor_property('slot')
    sl.set_editor_property('layout_data', anchor_data((-(1672 - cx1) * S, cy0 * S, 0, 0), (1, 0), (1, 0), (1, 0))); sl.set_editor_property('auto_size', True)
    W['CardBG'].set_editor_property('brush', rounded((3, 28, 55, 0.94), (46, 105, 155), 2.0, 18))
    cc = get_or_add(wbp, W, unreal.CanvasPanel, 'CardCanvas', W['Overlay_38'])
    overlay_slot(cc, 'fill', 'fill'); cc.set_editor_property('visibility', SHTI)
    # the old vertical box's children go into the canvas; CardName stays in its ScaleBox
    spec = dict(sec); spec['els'] = [dict(e) for e in sec['els']]
    for e in spec['els']:
        if e['name'] == 'CardName':
            e['parent'] = 'ScaleBox_0'
    wbp, W = build_section(spec, W, root_widget=cc)
    if 'CardContent' in W:
        try:
            kids = W['CardContent'].get_all_children()
        except Exception:
            kids = []
        if not kids:
            remove(wbp, W, ['CardContent'])
    sb = W['ScaleBox_0']; sb.set_editor_property('stretch', unreal.Stretch.SCALE_TO_FIT)
    sb.set_editor_property('stretch_direction', unreal.StretchDirection.DOWN_ONLY)
    cn = W['CardName']; csl = cn.get_editor_property('slot')
    try:
        csl.set_editor_property('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_LEFT)
        csl.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)
    except Exception as ex:
        L('CardName slot', ex)
    cn.set_editor_property('render_transform', unreal.WidgetTransform())
    W['CardTitle'].set_editor_property('render_transform', unreal.WidgetTransform())
    ci = W['CardImage']; isl = ci.get_editor_property('slot')
    # the icon keeps its own size (SetBrushFromTexture match size), centred on the mockup icon centre
    x0, y0, x1, y1 = [e for e in sec['els'] if e['name'] == 'CardImage'][0]['rect']
    isl.set_editor_property('layout_data', anchor_data((((x0 + x1) / 2 - cx0) * S, ((y0 + y1) / 2 - cy0) * S, 0, 0), (0, 0), (0, 0), (0.5, 0.5)))
    isl.set_editor_property('auto_size', True)
    tbb = W['TimeBarBox']; tbb.set_height_override(9 * S)
    tb = W['TimeBar']; st = tb.get_editor_property('widget_style')
    st.set_editor_property('background_image', rounded((33, 59, 80), None, 0, 5))
    st.set_editor_property('fill_image', rounded((255, 255, 255), None, 0, 5))
    tb.set_editor_property('widget_style', st); tb.set_editor_property('fill_color_and_opacity', lin((246, 189, 38)))
    # camera panel + wind gauge slots on the HUD
    px0, py0, px1, py1 = sec['campanel']
    csl = W['CameraPanel'].get_editor_property('slot')
    csl.set_editor_property('layout_data', anchor_data((-(1672 - px1) * S, py0 * S, 0, 0), (1, 0), (1, 0), (1, 0))); csl.set_editor_property('auto_size', True)
    gsc = GAUGE_W / 912.0
    wg = W['WindGauge']; gsl = wg.get_editor_property('slot')
    gsl.set_editor_property('layout_data', anchor_data((GAUGE_X, GAUGE_CY - 124 * gsc / 2.0, 0, 0), (0, 0), (0, 0), (0, 0))); gsl.set_editor_property('auto_size', True)
    rt = unreal.WidgetTransform(); rt.set_editor_property('scale', unreal.Vector2D(gsc, gsc)); wg.set_editor_property('render_transform', rt)
    wg.set_editor_property('render_transform_pivot', unreal.Vector2D(0, 0))
    compile_save_wbp(wbp, path)
GAUGE_W = (672 - 38) * S       # m10 gauge width -> 728 px
GAUGE_X = 38 * S
GAUGE_CY = 133.5               # same centre line as before (the boss HP bar sits on it, HANDOFF 14-24)
# =============== cardlogic ===============
CARD_RULES = [('점프', 'T_GH_Card_JumpSquat'), ('런지', 'T_GH_Card_Lunge'), ('허리', 'T_GH_Card_HipCircle'),
              ('오블리크', 'T_GH_Card_Oblique'), ('옆구리', 'T_GH_Card_Oblique'), ('줄', 'T_GH_Card_Oblique')]
@step
def step_cardlogic():
    path = UI + '/WBP_Subtitle'; wbp = unreal.load_asset(path)
    gf = fgraph(wbp, 'CardIconFor', True)
    try:
        fparam(gf, 'Name', 'text')
    except Exception as ex:
        L('text param kind text failed', ex); fparam(gf, 'Name', 'Text')
    fparam(gf, 'Icon', 'obj', out=True, cls=unreal.Texture2D.static_class())
    BT.compile_blueprint(wbp); _BlueprintCache.invalidate(wbp)
    en = entry(gf); en.set_node_pos(IP(0, 0))
    rs = result(gf)
    if rs is None:
        raise RuntimeError('CardIconFor has no return node')
    rs.set_node_pos(IP(2400, 0)); link(en, 'then', rs, 'execute')
    ts = node(gf, find_tid(gf, 'ToString(Text)', 'ToString(Text)'), 200, 300); link(pin(en, 'Name', True), None, ts, 'InText')
    s = opin(ts, 'ReturnValue')
    ids = [str(t) for t in BT.find_node_types(gf, 'Select', [])]
    gen = sorted([t for t in ids if t.split('|')[-1] == 'Select'], key=len)
    if not gen:
        raise RuntimeError('no generic Select node type; got %s' % ids[:20])
    # nested Select nodes (wildcard, typed by linking): rule k -> Option 1 = its icon, Option 0 = the next rules, Index = Contains(word)
    target = pin(rs, 'Icon')
    sels = []
    for k, (word, tx) in enumerate(CARD_RULES):
        sel = node(gf, gen[0], 2100 - k * 300, 100 + k * 180)
        if not pin(sel, 'ReturnValue', True).try_create_connection(target):
            raise RuntimeError('select %d output link failed' % k)
        c = node(gf, find_any(gf, [('Contains', 'Utilities|String|Contains'), ('Contains', 'String|Contains')]), 1800 - k * 300, 300 + k * 180)
        link(s, None, c, 'SearchIn'); setv(c, 'Substring', word)
        if not pin(c, 'ReturnValue', True).try_create_connection(pin(sel, 'Index')):
            raise RuntimeError('select index link failed')
        set_obj_pin(sel, 'Option 1', tpath(tx))
        target = pin(sel, 'Option 0'); sels.append(sel)
    set_obj_pin(sels[-1], 'Option 0', tpath('T_GH_Card_Squat'))
    if not list(pin(rs, 'Icon').list_connected_pins()):
        raise RuntimeError('CardIconFor return not linked')
    BT.compile_blueprint(wbp); _BlueprintCache.invalidate(wbp)
    g = BT.get_graph(wbp, 'EventGraph')
    sac = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == 'ShowActionCard'][0]
    # ShowActionCard ▷ SetText ▷ SetText ▷ (CardIconFor) ▷ SetBrushFromTexture(CardImage, icon, match size)
    chain = []; cur_n = sac
    for _ in range(6):
        nx = [p.get_owning_node() for p in exec_pin(cur_n, True).list_connected_pins()]
        if len(nx) != 1:
            break
        cur_n = nx[0]; chain.append(cur_n)
    names = [title(n) for n in chain]
    sb = [n for n in chain if title(n).lower().startswith('setbrushfromtexture')][0]
    if any(t.startswith('CardIconFor') for t in names):
        ci = [n for n in chain if title(n).startswith('CardIconFor')][0]
        L('ShowActionCard already calls CardIconFor')
    else:
        prev = [p.get_owning_node() for p in exec_pin(sb).list_connected_pins()][0]
        x0, y0 = node_xy(sb)
        ci = node(g, 'CallFunction|CardIconFor', x0, y0 - 300)
        link(pin(sac, 'ActionName', True), None, ci, 'Name')
        exec_pin(prev, True).break_single_pin_link(exec_pin(sb))
        link(exec_pin(prev, True), None, ci, 'execute'); link(ci, 'then', sb, 'execute')
        L('ShowActionCard -> CardIconFor inserted')
    if not list(pin(ci, 'Name').list_connected_pins()):
        link(pin(sac, 'ActionName', True), None, ci, 'Name')
    tp = pin(sb, 'Texture')
    if not any(q.get_owning_node() is ci for q in tp.list_connected_pins()):
        for q in list(tp.list_connected_pins()):
            tp.break_single_pin_link(q)
        link(pin(ci, 'Icon', True), None, sb, 'Texture')
    setpin(sb, 'bMatchSize', 'true')
    L('ShowActionCard texture <- CardIconFor.Icon, match size')
    compile_save_wbp(wbp, path)
    # BP_Player: card title
    bpp = '/Game/_Jelly/Blueprints/BP_Player'; bp = unreal.load_asset(bpp); gp = BT.get_graph(bp, 'EventGraph'); k = 0
    for n in BT.find_nodes(gp, ''):
        if title(n).startswith('ShowActionCard'):
            try:
                v = str(pin(n, 'Title').get_pin_value())
            except Exception:
                continue
            if '3초 안에 동작' in v:
                setpin(n, 'Title', '3초 안에'); k += 1
    BT.compile_blueprint(bp); EAL.save_asset(bpp, only_if_is_dirty=False)
    L('BP_Player card titles changed', k, str(bp.get_editor_property('status')))
# =============== campanel ===============
@step
def step_campanel():
    sec = SPEC['card']; path = UI + '/WBP_CameraPanel'; wbp = unreal.load_asset(path); W = tree(wbp)
    px0, py0, px1, py1 = sec['campanel']
    ps = W['PanelSize']; ps.set_width_override((px1 - px0) * S); ps.set_height_override((py1 - py0) * S)
    W['PanelBG'].set_editor_property('brush', rounded(NAVY, (24, 44, 70), 2.0, 18))
    pc = W['PanelContent']; sl = pc.get_editor_property('slot'); sl.set_editor_property('padding', unreal.Margin(6, 6, 6, 6))
    W['PanelTitle'].set_editor_property('visibility', unreal.SlateVisibility.COLLAPSED)
    m = get_or_add(wbp, W, unreal.Image, 'CamMask', W['PanelOverlay'])
    m.set_editor_property('brush', ibrush(tex('T_GH_CamMask9'), (56.0, 56.0), list(NAVY) + [1.0], unreal.SlateBrushDrawType.BOX, 0.25))
    m.set_editor_property('visibility', HTI); overlay_slot(m, 'fill', 'fill', (5, 5, 5, 5))
    compile_save_wbp(wbp, path)
# =============== bosshud ===============
@step
def step_bosshud():
    card_left = 1920 - (1672 - 1281) * S          # left edge of the new action card on a 1920 screen
    path = UI + '/WBP_BossHP'; wbp = unreal.load_asset(path); W = tree(wbp)
    sl = W['HPRoot'].get_editor_property('slot'); lay = sl.get_editor_property('layout_data'); off = lay.get_editor_property('offsets')
    x = -(1920 - (card_left - 16))
    sl.set_editor_property('layout_data', anchor_data((x, off.top, off.right, off.bottom), (1, 0), (1, 0), (1, 0)))
    compile_save_wbp(wbp, path)
    gauge_bottom = GAUGE_CY + 124 * (GAUGE_W / 912.0) / 2.0
    path = UI + '/WBP_BossItem'; wbp = unreal.load_asset(path); W = tree(wbp)
    sl = W['ItemRoot'].get_editor_property('slot'); lay = sl.get_editor_property('layout_data'); off = lay.get_editor_property('offsets')
    ny = round(gauge_bottom + 18)
    dy = ny - off.top
    if abs(dy) > 0.5:
        sl.set_editor_property('layout_data', anchor_data((off.left, ny, off.right, off.bottom), (0, 0), (0, 0), (0, 0)))
        gl = W['GotText'].get_editor_property('slot'); lay2 = gl.get_editor_property('layout_data'); o2 = lay2.get_editor_property('offsets')
        gl.set_editor_property('layout_data', anchor_data((o2.left, o2.top + dy, o2.right, o2.bottom), (0, 0), (0, 0), (0, 0.5)))
    compile_save_wbp(wbp, path)
    L('bosshud HP right edge', round(card_left - 16), 'item top', ny)
# =============== gauge ===============
@step
def step_gauge():
    path = UI + '/WBP_WindGauge'; wbp = unreal.load_asset(path); W = tree(wbp)
    sb = W['SizeBox_20']; sb.set_width_override(912.0); sb.set_height_override(124.0)
    W['GaugePanel'].set_editor_property('brush', rounded((5, 25, 41), (40, 82, 120), 4.0, 22, scale=1.0))
    overlay_slot(W['GaugePanel'], 'fill', 'fill', (0, 0, 0, 0))   # left/top slot drew the box at its 32x32 default size
    key = get_or_add(wbp, W, unreal.Image, 'KeyImage', W['Overlay_0'])
    kt = tex('T_GH_Gauge_Key'); key.set_editor_property('brush', ibrush(kt, (kt.blueprint_get_size_x(), kt.blueprint_get_size_y())))
    overlay_slot(key, 'left', 'top', (37, 27, 0, 0)); key.set_editor_property('visibility', HTI)
    UMG.call_method('MoveWidget', (wbp, key, W['Overlay_0'], 1)); W = tree(wbp)
    cb = W['CellBox']; overlay_slot(cb, 'fill', 'fill', (187, 27, 29, 27))
    for i in range(1, 6):
        c = W['Cell%d' % i]; s2 = c.get_editor_property('slot')
        s2.set_editor_property('padding', unreal.Margin(1, 0, 1, 0))
        c.set_editor_property('brush', ibrush(tex('T_GH_Gauge_CellOn'), (137, 70)))
    db = W['DamageBorder']; dbt = db.get_editor_property('brush').get_editor_property('resource_object')
    g_ = 16
    db.set_editor_property('brush', ibrush(dbt, (137 + 2 * g_, 70 + 2 * g_)))
    overlay_slot(db, 'left', 'top', (188 - g_, 27 - g_, 0, 0))
    # graph: cell pictures + damage step
    gu = BT.get_graph(wbp, 'UpdateCells'); k = 0
    for n in BT.find_nodes(gu, ''):
        for p in pins(n, IN):
            v = str(p.get_pin_value())
            if 'T_UI_Gauge_Cell_Gray' in v:
                set_obj_pin(n, str(p.get_pin_name()), tpath('T_GH_Gauge_CellOff')); k += 1
            elif 'T_UI_Gauge_Cell_Orange' in v:
                set_obj_pin(n, str(p.get_pin_name()), tpath('T_GH_Gauge_CellOn')); k += 1
            elif 'T_GH_Gauge_Cell' in v:
                k += 1                                   # already swapped on an earlier run
    g = BT.get_graph(wbp, 'EventGraph'); k2 = 0
    for n in BT.find_nodes(g, ''):
        if title(n) in ('integer*integer', 'Multiply', 'int*int') or 'Multiply' in title(n) or '*' in title(n):
            for p in pins(n, IN):
                if str(p.get_pin_value()) in ('109', '139'):
                    p.set_pin_value('139'); k2 += 1
    L('gauge pins', k, 'step pins', k2)
    if k < 2 or k2 < 1:
        raise RuntimeError('gauge graph pins not found (%d, %d)' % (k, k2))
    compile_save_wbp(wbp, path)
# =============== tutstart ===============
@step
def step_tutstart():
    sec = SPEC['tutstart']; path = sec['wbp']; wbp = unreal.load_asset(path)
    wbp, W = build_section(sec)
    # z order: blur under dim; old 'Dim' brush already replaced by the box
    ensure_var(wbp, 'ShowLunge', 'bool', editable=True)
    BT.compile_blueprint(wbp); _BlueprintCache.invalidate(wbp)
    g = BT.get_graph(wbp, 'EventGraph')
    con = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_Event) and 'Construct' in title(n) and 'Pre' not in title(n)][0]
    nx = [q.get_owning_node() for q in pin(con, 'then', True).list_connected_pins()]
    if nx:
        done = isinstance(nx[0], unreal.K2Node_IfThenElse) and any(
            title(q.get_owning_node()).lower().startswith('setbrushfromtexture') and list(pin(q.get_owning_node(), 'self').list_connected_pins())
            for q in pin(nx[0], 'then', True).list_connected_pins())
        if not done:
            raise RuntimeError('tutstart Construct is half built - reload WBP_TutorialStart from disk and run again')
        L('tutstart construct already set - skipped')
    else:
        x0, y0 = node_xy(con)
        br = branch(g, con, 'then', G(g, 'ShowLunge', x0, y0 + 260), x0 + 300, y0)
        icp = WV(g, 'Step4Icon', x0 + 400, y0 + 300)
        # Image's Set Brush from Texture (the type id is shared with Border's: pass the class)
        sbt = BT.create_node(g, find_tid(g, 'SetBrushfromTexture', 'Appearance|SetBrushfromTexture'), IP(x0 + 600, y0), unreal.Image.static_class())
        if sbt is None:
            raise RuntimeError('could not create Image.SetBrushFromTexture')
        link(br, 'then', sbt, 'execute'); link(icp, None, sbt, 'self')
        set_obj_pin(sbt, 'Texture', tpath('T_GH_Step_Lunge'))
        txt = node(g, find_tid(g, 'MakeLiteralText', 'MakeLiteralText'), x0 + 800, y0 + 300); setv(txt, 'Value', '런지')
        set_text(g, sbt, 'then', WV(g, 'Step4Text', x0 + 900, y0 + 200), opin(txt, 'ReturnValue'), x0 + 1100, y0)
        L('tutstart construct built')
    compile_save_wbp(wbp, path)
# =============== mainstart ===============
@step
def step_mainstart():
    sec = SPEC['mainstart']; path = sec['wbp']; wbp = unreal.load_asset(path); g = BT.get_graph(wbp, 'EventGraph')
    # 1) Tick: Set Elapsed ▷ (old animation of removed widgets) ▷ Branch (Closing)  ->  Set Elapsed ▷ (new intro) ▷ Branch (Closing)
    se = [n for n in BT.find_nodes(g, '') if title(n) == 'SetElapsed']
    if len(se) != 1:
        raise RuntimeError('mainstart: SetElapsed nodes %d' % len(se))
    se = se[0]
    chain_ = []; cur = se; brc = None
    for _ in range(80):
        nx = [p.get_owning_node() for p in exec_pin(cur, True).list_connected_pins()]
        if not nx:
            break
        cur = nx[0]
        if isinstance(cur, unreal.K2Node_IfThenElse):
            brc = cur; break
        chain_.append(cur)
    def uses(n, wname):
        for p in pins(n, IN):
            for q in p.list_connected_pins():
                if title(q.get_owning_node()).lower() == 'get' + wname.lower() or str(q.get_pin_name()) == wname:
                    return True
        return False
    built = any(uses(n, 'PanelGroup') for n in chain_)
    if brc is None and not built:
        raise RuntimeError('mainstart: no Branch(Closing) after SetElapsed')
    if not built:
        ds = set(chain_); extra = []
        for n in chain_:
            extra += [m for m in owned_pure(n, ds) if m not in extra]
        for n in extra + chain_:
            BT.delete_node(n)
        L('mainstart tick: deleted', len(chain_), 'exec +', len(extra), 'pure')
    wbp, W = build_section(sec)
    for nm in ('BgBlur', 'Dim', 'PanelGroup'):        # the intro animates these from the graph
        var_on(wbp, W[nm])
    BT.compile_blueprint(wbp); _BlueprintCache.invalidate(wbp)
    g = BT.get_graph(wbp, 'EventGraph')
    if built:
        L('mainstart intro already built')
    else:
        x0, y0 = node_xy(se); el = pin(se, 'Output_Get', True)
        def mr(a0, a1, x, y):
            n = node(g, find_tid(g, 'MapRangeClamped', 'MapRangeClamped'), x, y)
            link(el, None, n, 'Value'); setv(n, 'InRangeA', a0); setv(n, 'InRangeB', a1); setv(n, 'OutRangeA', '0.0'); setv(n, 'OutRangeB', '1.0')
            return opin(n, 'ReturnValue')
        a1 = mr('0.0', '0.3', x0 + 200, y0 + 300)
        s1 = set_opacity(g, se, 'then', WV(g, 'Dim', x0 + 300, y0 + 200), a1, x0 + 400, y0)
        s2 = set_opacity(g, s1, 'then', WV(g, 'BgBlur', x0 + 600, y0 + 200), a1, x0 + 700, y0)
        a2 = mr('0.1', '0.4', x0 + 800, y0 + 300)
        s3 = set_opacity(g, s2, 'then', WV(g, 'PanelGroup', x0 + 900, y0 + 200), a2, x0 + 1000, y0)
        lp = node(g, find_tid(g, 'Lerp', 'Math|Float|Lerp'), x0 + 1100, y0 + 340); setv(lp, 'A', '28.0'); setv(lp, 'B', '0.0'); link(a2, None, lp, 'Alpha')
        tr = node(g, find_tid(g, 'SetRenderTranslation', 'Transform|SetRenderTranslation'), x0 + 1300, y0)
        link(s3, 'then', tr, 'execute'); link(WV(g, 'PanelGroup', x0 + 1200, y0 + 200), None, tr, 'self')
        link(vec2(g, None, opin(lp, 'ReturnValue'), x0 + 1250, y0 + 380, xl=0.0), None, tr, 'Translation')
        link(tr, 'then', brc, 'execute')
        L('mainstart intro built')
    # 2) HomeButton -> Open Level L_Home
    has = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_ComponentBoundEvent) and 'HomeButton' in str(n.get_node_title())]
    if has:
        L('mainstart HomeButton already bound')
    else:
        e = bind_event(wbp, g, 'HomeButton', 'OnClicked', 0, 3000)
        ol = node(g, find_tid(g, 'OpenLevel(byName)', 'OpenLevel(byName)'), 300, 3000); link(e, 'then', ol, 'execute'); setv(ol, 'LevelName', 'L_Home')
    compile_save_wbp(wbp, path)
# =============== tutclear ===============
@step
def step_tutclear():
    sec = SPEC['tutclear']; path = sec['wbp']; wbp = unreal.load_asset(path)
    wbp, W = build_section(sec)
    g0 = BT.get_graph(wbp, 'EventGraph')
    have = [ev_name(n) for n in BT.find_nodes(g0, '') if isinstance(n, unreal.K2Node_CustomEvent)]
    for nm in ('GoHome', 'Retry'):
        if nm not in have:
            BT.add_event(wbp, nm, IP(0, 0))
    BT.compile_blueprint(wbp); _BlueprintCache.invalidate(wbp)
    g = BT.get_graph(wbp, 'EventGraph')
    evs = {ev_name(n): n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) in ('GoHome', 'Retry')}
    for k, (nm, lvl) in enumerate((('GoHome', 'L_Home'), ('Retry', 'L_JellyRoom'))):
        e = evs[nm]; e.set_node_pos(IP(0, 600 + k * 500))
        if list(pin(e, 'then', True).list_connected_pins()):
            continue
        cm = node(g, find_tid(g, 'GetPlayerCameraManager', 'GetPlayerCameraManager'), 150, 800 + k * 500)
        fd = node(g, find_tid(g, 'StartCameraFade', 'StartCameraFade', ctx=opin(cm, 'ReturnValue')), 350, 600 + k * 500)
        link(e, 'then', fd, 'execute'); link(opin(cm, 'ReturnValue'), None, fd, 'self')
        setv(fd, 'FromAlpha', '0.0'); setv(fd, 'ToAlpha', '1.0'); setv(fd, 'Duration', '0.35'); setv(fd, 'bHoldWhenFinished', 'true')
        dl = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay'), 700, 600 + k * 500); link(fd, 'then', dl, 'execute'); setv(dl, 'Duration', '0.4')
        ol = node(g, find_tid(g, 'OpenLevel(byName)', 'OpenLevel(byName)'), 950, 600 + k * 500); link(exec_pin(dl, True), None, ol, 'execute'); setv(ol, 'LevelName', lvl)
    BT.compile_blueprint(wbp); _BlueprintCache.invalidate(wbp)
    for k, (btn, nm) in enumerate((('HomeButton', 'GoHome'), ('RetryButton', 'Retry'))):
        has = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_ComponentBoundEvent) and btn in str(n.get_node_title())]
        if has:
            continue
        e = bind_event(wbp, g, btn, 'OnClicked', 0, 1800 + k * 300)
        c = node(g, 'CallFunction|' + nm, 300, 1800 + k * 300); link(e, 'then', c, 'execute')
    compile_save_wbp(wbp, path)
# =============== tutend ===============
@step
def step_tutend():
    gmp = '/Game/_Jelly/Blueprints/BP_GameManager'; gm = unreal.load_asset(gmp)
    ensure_var(gm, 'TutClearWidget', 'obj', unreal.load_object(None, UI + '/WBP_TutorialClear.WBP_TutorialClear_C'))
    BT.compile_blueprint(gm); _BlueprintCache.invalidate(gm)
    bpp = '/Game/_Jelly/Blueprints/BP_Player'; bp = unreal.load_asset(bpp); g = BT.get_graph(bp, 'EventGraph')
    te = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == 'TutorialEnd'][0]
    # walk: ... CreateWidget(TutorialClear) ▷ AddToViewport ▷ IsValid(ManagerRef) ▷ VoiceBunny ▷ Delay 2.5 ▷ StartCameraFade
    seq = []; cur = te
    for _ in range(40):
        nx = [p.get_owning_node() for p in exec_pin(cur, True).list_connected_pins()] if any(is_exec(p) for p in pins(cur, OUT)) else []
        if not nx:
            break
        cur = nx[0]; seq.append(cur)
    cw = [n for n in seq if title(n).startswith('CreateWidget')]
    if not cw:
        raise RuntimeError('TutorialEnd: no CreateWidget in chain %s' % [title(n) for n in seq])
    cw = cw[0]
    done = [n for n in seq if title(n).startswith('SetShowMouseCursor') or title(n).startswith('SetbShowMouseCursor')]
    if done:
        L('TutorialEnd already changed - skipped')
    else:
        # the black fade goes; the delay before it now leads to cursor + input mode.
        # all new nodes are made first (nothing changed yet if one fails), then the fade is removed and the links made
        fd = [n for n in seq if title(n).startswith('StartCameraFade')]
        if len(fd) != 1:
            raise RuntimeError('TutorialEnd fade nodes: %d' % len(fd))
        fd = fd[0]
        dl = [q.get_owning_node() for q in exec_pin(fd).list_connected_pins()][0]
        x0, y0 = node_xy(dl); made = []
        try:
            pc = node(g, 'Game|GetPlayerController', x0 + 120, y0 + 260); made.append(pc)
            im = node(g, find_tid(g, 'SetInputModeGameAndUI', 'Input|SetInputModeGameAndUI'), x0 + 300, y0); made.append(im)
            sc = node(g, 'Class|PlayerController|SetShowMouseCursor', x0 + 650, y0); made.append(sc)      # the id other tools use
            mr = get_self(g, 'ManagerRef', x0 + 700, y0 + 300); made.append(mr)
            # another blueprint's variable setter: 'Class|BPGameManager|Set…' (found without context pins)
            stw = node(g, 'Class|BPGameManager|SetTutClearWidget', x0 + 950, y0); made.append(stw)
        except Exception:
            for n in made:
                BT.delete_node(n)
            raise
        BT.delete_node(fd)
        setpin(dl, 'Duration', '0.3')
        link(exec_pin(dl, True), None, im, 'execute'); link(opin(pc, 'ReturnValue'), None, im, 'PlayerController')
        link(im, 'then', sc, 'execute'); link(opin(pc, 'ReturnValue'), None, sc, 'self'); setv(sc, 'bShowMouseCursor', 'true')
        # ManagerRef.TutClearWidget = the clear widget (for Enter)
        link(sc, 'then', stw, 'execute'); link(pin(mr, 'ManagerRef', True), None, stw, 'self'); link(opin(cw, 'ReturnValue'), None, stw, 'TutClearWidget')
        L('TutorialEnd: fade removed, cursor + TutClearWidget')
    BT.compile_blueprint(bp); st = str(bp.get_editor_property('status')); L('BP_Player', st)
    if 'ERROR' in st.upper():
        raise RuntimeError('BP_Player compile error (not saved)')
    EAL.save_asset(bpp, only_if_is_dirty=False)
    # GM Enter: IsValid(TutClearWidget) ? GoHome : (old chain)
    gg = BT.get_graph(gm, 'EventGraph'); ik = []
    for n in BT.find_nodes(gg, ''):
        if isinstance(n, unreal.K2Node_InputKey):
            try:
                if str(n.get_editor_property('input_key').get_editor_property('key_name')) == 'Enter':
                    ik.append(n)
            except Exception:
                pass
    if len(ik) != 1:
        raise RuntimeError('Enter key nodes: %d' % len(ik))
    pp = pin(ik[0], 'Pressed', True); tg = list(pp.list_connected_pins())
    if tg and 'isvalid' in title(tg[0].get_owning_node()).lower():
        L('Enter already checks TutClearWidget - skipped')
    else:
        x0, y0 = node_xy(ik[0])
        gh = node(gg, 'Class|WBPTutorialClear|GoHome', x0 + 700, y0 - 500); link(G(gg, 'TutClearWidget', x0 + 500, y0 - 380), None, gh, 'self')
        old = tg[0]; pp.break_single_pin_link(old)
        iv, okp, nop = valid_branch(gg, ik[0], 'Pressed', G(gg, 'TutClearWidget', x0 + 150, y0 - 600), x0 + 300, y0 - 500)
        link(iv, okp, gh, 'execute'); link(iv, nop, old, None)
        L('Enter: TutClearWidget check inserted')
    BT.compile_blueprint(gm); st = str(gm.get_editor_property('status')); L('BP_GameManager', st)
    if 'ERROR' in st.upper():
        raise RuntimeError('BP_GameManager compile error (not saved)')
    EAL.save_asset(gmp, only_if_is_dirty=False)
# =============== reload (discard unsaved changes of assets: P['reload'] = ['/Game/...', ...]) ===============
@step
def step_reload():
    # widget blueprints only. Reloading BP_Player / BP_GameManager (actors placed in the open level) crashed the editor
    # (2026-11-30, assertion ObjectValuePtr.IsResolved in ReloadPackages) - never reload actor blueprints this way
    for a in P.get('reload', []):
        if '/Blueprints/' in a:
            raise RuntimeError('reload refuses actor blueprints: ' + a)
    pk = []
    for a in P.get('reload', []):
        k = unreal.find_package(a) if hasattr(unreal, 'find_package') else None
        pk.append(k if k is not None else unreal.load_package(a))
    r = unreal.EditorLoadingAndSavingUtils.reload_packages(pk, unreal.ReloadPackagesInteractionMode.ASSUME_POSITIVE)
    L('reload', P.get('reload'), r)
# =============== home ===============
@step
def step_home():
    for path, nm in (('/Game/_Jelly/Home/UI/WBP_Home', 'ChapterDesc'), ('/Game/_Jelly/Home/UI/WBP_ChapterSelect', 'CardCName')):
        wbp = unreal.load_asset(path); W = tree(wbp)
        W[nm].set_editor_property('text', '폐기 레일')
        compile_save_wbp(wbp, path)
try:
    for s in P['steps']:
        L('==', s)
        STEPS[s]()
    L('DONE', P['steps'])
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
