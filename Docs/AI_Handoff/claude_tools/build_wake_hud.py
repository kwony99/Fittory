# build_wake_hud.py - the HUD card for the bunny wake scene (2026-12-13, HANDOFF 61)
#   WBP_Subtitle (the game HUD): a count "n/5" at the right end of the card's bar line + three card icon rules.
# Steps (P = {'steps': [...]}), each can run again:
#   'check' read only: the card widgets (class, parent, slot), ShowActionCard inputs, CardIconFor's outer rule, what exists
#           -> Saved/ClaudeSurvey/wake/hud_check.json
#   'hud'   - TextBlock CardCount in the card canvas: white, CardName's font at size 21, right edge at mockup x 1616,
#             centre on the bar line (mockup y 214.5), Collapsed
#           - function SetCardCount(Count: Text): empty -> CardCount Collapsed + TimeBarBox full width (mockup 1301..1621);
#             else CardCount = Count, shown, TimeBarBox ends before it (mockup 1301..1566) (mockups wake_m2 / wake_m3)
#           - ShowActionCard ▷ StopTimeBar ▷ SetCardCount("") ▷ (as before): a new card never keeps an old count
#           - CardIconFor, before the old rules: '전신' -> T_GH_Card_FullBody, '골반' -> T_GH_Card_HipCircle,
#             '완료' -> T_GH_Card_Check
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_wake_hud.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| WKH'. Play test: pie_wake_test.py scene 'hud'.
import unreal, json, os, traceback

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
OUTD = ROOT + 'Saved/ClaudeSurvey/wake/'
HUD = '/Game/_Jelly/UI/WBP_Subtitle'
TEXP = '/Game/_Jelly/UI/Textures/GameHUD'
S = 1920 / 1672
CARD_X0, CARD_Y0 = 1281, 108                     # card rect origin in the mockups (HUD spec 'card')
BAR_X0, BAR_X1_FULL, BAR_X1_SHORT = 1301, 1621, 1566
COUNT_RIGHT, COUNT_CY, COUNT_SIZE = 1616, 214.5, 21
NEW_RULES = [('전신', 'T_GH_Card_FullBody'), ('골반', 'T_GH_Card_HipCircle'), ('완료', 'T_GH_Card_Check')]   # outermost first
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'log': []}


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| WKH ' + s)


def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v


def tree(wbp):
    W = {}
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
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


def anchor_data(off, amin, amax, align):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(*amin)); an.set_editor_property('maximum', unreal.Vector2D(*amax))
    ad.set_editor_property('anchors', an); ad.set_editor_property('alignment', unreal.Vector2D(*align))
    return ad


def slot_info(w):
    sl = w.get_editor_property('slot')
    if sl is None:
        return None
    d = {'slot': sl.get_class().get_name()}
    if isinstance(sl, unreal.CanvasPanelSlot):
        ld = sl.get_editor_property('layout_data')
        o = ld.get_editor_property('offsets'); a = ld.get_editor_property('anchors'); al = ld.get_editor_property('alignment')
        d.update(offsets=[round(o.left, 1), round(o.top, 1), round(o.right, 1), round(o.bottom, 1)],
                 anchors=[a.minimum.x, a.minimum.y, a.maximum.x, a.maximum.y], align=[al.x, al.y],
                 auto_size=sl.get_editor_property('auto_size'), z=sl.get_editor_property('z_order'))
    return d


def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '')


def ev_name(n):
    try:
        return str(n.get_editor_property('custom_function_name'))
    except Exception:
        return title(n)


def set_obj_pin(n, pname, path):
    unreal.load_object(None, path)
    p = pin(n, pname); p.set_pin_value(path)
    if path.split('.')[-1] not in str(p.get_pin_value()):
        raise RuntimeError('object pin %s empty (%s)' % (pname, p.get_pin_value()))


def tpath(name):
    return TEXP + '/' + name + '.' + name


def node_errors(bp, graphs):
    errs = []
    for gname in graphs:
        try:
            gg = BT.get_graph(bp, gname)
        except Exception:
            continue
        for n in BT.find_nodes(gg, ''):
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append('%s/%s: %s' % (gname, title(n), em))
    return errs


def compile_save(wbp, graphs):
    UMG.call_method('CompileWidgetBlueprint', (wbp,))
    st = str(wbp.get_editor_property('status'))
    errs = node_errors(wbp, graphs)
    L('compiled', st, 'node errors', errs)
    if 'ERROR' in st.upper() or errs:
        raise RuntimeError('compile errors - not saved')
    L('saved', EAL.save_asset(HUD, only_if_is_dirty=False))


def card_select_rules(gf):
    # words of the Select chain from the return node inwards
    rs = result(gf)
    words = []
    cur = list(pin(rs, 'Icon').list_connected_pins())
    for _ in range(20):
        if not cur:
            break
        sel = cur[0].get_owning_node()
        try:
            idx = pin(sel, 'Index')
        except RuntimeError:
            break
        c = [q.get_owning_node() for q in idx.list_connected_pins()]
        words.append(str(pin(c[0], 'Substring').get_pin_value()) if c else '?')
        try:
            cur = list(pin(sel, 'Option 0').list_connected_pins())
        except RuntimeError:
            break
    return words


def step_check():
    wbp = unreal.load_asset(HUD)
    W = tree(wbp)
    card = {}
    for nm in ('ActionCard', 'CardImage', 'CardDivider', 'CardTitle', 'CardName', 'TimeBarBox', 'TimeBar', 'CardCount'):
        w = W.get(nm)
        card[nm] = None if w is None else dict(cls=w.get_class().get_name(), parent=parent_name(w), **(slot_info(w) or {}))
    for nm, w in W.items():
        if parent_name(w) and card.get('TimeBarBox') and parent_name(w) == card['TimeBarBox']['parent'] and nm not in card:
            card[nm] = dict(cls=w.get_class().get_name(), parent=parent_name(w), **(slot_info(w) or {}))
    if W.get('TimeBarBox') is not None:
        tb = W['TimeBarBox']
        for k in ('width_override', 'height_override'):
            try:
                card['TimeBarBox'][k] = tb.get_editor_property(k)
            except Exception as ex:
                card['TimeBarBox'][k] = 'n/a %s' % ex
    if W.get('CardName') is not None:
        f = W['CardName'].get_editor_property('font')
        card['CardName']['font'] = [f.get_editor_property('font_object').get_path_name() if f.get_editor_property('font_object') else None,
                                    str(f.get_editor_property('typeface_font_name')), f.get_editor_property('size')]
    if W.get('CardTitle') is not None:
        f = W['CardTitle'].get_editor_property('font')
        card['CardTitle']['font'] = [f.get_editor_property('font_object').get_path_name() if f.get_editor_property('font_object') else None,
                                     str(f.get_editor_property('typeface_font_name')), f.get_editor_property('size')]
    RES['card'] = card
    for nm, d in card.items():
        L('widget', nm, json.dumps(d, ensure_ascii=False, default=str))
    g = BT.get_graph(wbp, 'EventGraph')
    sac = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == 'ShowActionCard']
    RES['ShowActionCard_inputs'] = [[str(p.get_pin_name()), str(p.get_pin_type_display_string())] for p in pins(sac[0], OUT)
                                    if not is_exec(p)] if sac else None
    chain = []
    if sac:
        n = sac[0]
        for _ in range(4):
            nx = [p.get_owning_node() for p in exec_pin(n, True).list_connected_pins()]
            if len(nx) != 1:
                break
            n = nx[0]; chain.append(title(n))
    RES['ShowActionCard_chain'] = chain
    L('ShowActionCard inputs', RES['ShowActionCard_inputs'], 'chain', chain)
    names = [str(getattr(f, 'name', f)) for f in BT.list_function_graphs(wbp)] if hasattr(BT, 'list_function_graphs') else []
    RES['functions'] = names
    try:
        gf = BT.get_graph(wbp, 'CardIconFor')
        RES['icon_rules'] = card_select_rules(gf)
    except Exception as ex:
        RES['icon_rules'] = 'err %s' % ex
    try:
        BT.get_graph(wbp, 'SetCardCount'); RES['has_SetCardCount'] = True
    except Exception:
        RES['has_SetCardCount'] = False
    L('icon rules (outer first)', RES['icon_rules'], '| SetCardCount', RES['has_SetCardCount'], '| CardCount', W.get('CardCount') is not None)


def step_hud():
    wbp = unreal.load_asset(HUD)
    W = tree(wbp)
    tbb = W['TimeBarBox']
    canvas = tbb.get_parent()
    if not isinstance(canvas, unreal.CanvasPanel):
        raise RuntimeError('TimeBarBox parent is %s, not a canvas' % canvas.get_class().get_name())
    # ---- CardCount text
    if 'CardCount' not in W:
        info = UMG.call_method('AddWidget', (wbp, unreal.TextBlock, 'CardCount', canvas, -1))
        W = tree(wbp)
        L('added CardCount')
    cc = W['CardCount']
    UMG.call_method('ToggleWidgetAsVariable', (wbp, cc, True))
    f = W['CardName'].get_editor_property('font')
    fi = unreal.SlateFontInfo()
    fi.set_editor_property('font_object', f.get_editor_property('font_object'))
    fi.set_editor_property('typeface_font_name', f.get_editor_property('typeface_font_name'))
    fi.set_editor_property('size', float(COUNT_SIZE))
    cc.set_editor_property('font', fi)
    sc = unreal.SlateColor(); sc.set_editor_property('specified_color', unreal.LinearColor(1, 1, 1, 1))
    cc.set_editor_property('color_and_opacity', sc)
    cc.set_editor_property('justification', unreal.TextJustify.RIGHT)
    cc.set_editor_property('text', '5/5')
    cc.set_editor_property('visibility', unreal.SlateVisibility.COLLAPSED)
    sl = cc.get_editor_property('slot')
    sl.set_editor_property('layout_data', anchor_data(((COUNT_RIGHT - CARD_X0) * S, (COUNT_CY - CARD_Y0) * S, 0, 0), (0, 0), (0, 0), (1, 0.5)))
    sl.set_editor_property('auto_size', True)
    tsl = tbb.get_editor_property('slot')
    ld = tsl.get_editor_property('layout_data'); o = ld.get_editor_property('offsets')
    bar_h = o.bottom if not tsl.get_editor_property('auto_size') else 9 * S
    RES['bar_slot_before'] = [o.left, o.top, o.right, o.bottom, tsl.get_editor_property('auto_size')]
    L('TimeBarBox slot', RES['bar_slot_before'])
    UMG.call_method('CompileWidgetBlueprint', (wbp,))
    # ---- SetCardCount(Count: Text)
    gf = fgraph(wbp, 'SetCardCount', True)
    fparam(gf, 'Count', 'text')
    BT.compile_blueprint(wbp)
    en = entry(gf); en.set_node_pos(IP(0, 0))
    emp = node(gf, find_any(gf, [('TextIsEmpty', None), ('IsEmpty', 'Text|')]), 120, 260)
    link(pin(en, 'Count', True), None, emp, 'InText')
    br = branch(gf, en, 'then', opin(emp, 'ReturnValue'), 360, 0)
    full_w, short_w = (BAR_X1_FULL - BAR_X0) * S, (BAR_X1_SHORT - BAR_X0) * S
    # empty: hide the count, full bar
    cc_pin = WV(gf, 'CardCount', 600, -200)
    h1 = set_vis(gf, br, 'then', cc_pin, 900, -200, lit='Collapsed')
    sz1 = slot_call(gf, h1, 'then', 'SetSize', canvas_slot(gf, WV(gf, 'TimeBarBox', 1000, -40), 1180, -40),
                    vec2(gf, None, None, 1180, 60, xl=full_w, yl=bar_h), 1500, -200)
    # not empty: text, show, short bar
    st = set_text(gf, br, 'else', WV(gf, 'CardCount', 600, 300), pin(en, 'Count', True), 900, 300)
    h2 = set_vis(gf, st, 'then', WV(gf, 'CardCount', 1100, 460), 1300, 300, lit='HitTestInvisible')
    sz2 = slot_call(gf, h2, 'then', 'SetSize', canvas_slot(gf, WV(gf, 'TimeBarBox', 1400, 460), 1580, 460),
                    vec2(gf, None, None, 1580, 560, xl=short_w, yl=bar_h), 1900, 300)
    L('SetCardCount built; bar width full %.1f short %.1f height %.1f' % (full_w, short_w, bar_h))
    BT.compile_blueprint(wbp)
    # ---- ShowActionCard ▷ StopTimeBar ▷ SetCardCount("") ▷ ...
    g = BT.get_graph(wbp, 'EventGraph')
    sac = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == 'ShowActionCard'][0]
    stb = [p.get_owning_node() for p in exec_pin(sac, True).list_connected_pins()]
    if len(stb) != 1 or title(stb[0]) != 'StopTimeBar':
        raise RuntimeError('ShowActionCard does not start with StopTimeBar: %s' % [title(n) for n in stb])
    stb = stb[0]
    nxt = [p.get_owning_node() for p in exec_pin(stb, True).list_connected_pins()]
    if nxt and title(nxt[0]) == 'SetCardCount':
        L('ShowActionCard already clears the count')
    else:
        if len(nxt) != 1:
            raise RuntimeError('StopTimeBar has %d next nodes' % len(nxt))
        x, y = node_xy(stb)
        cnode = node(g, 'CallFunction|SetCardCount', x + 120, y - 260)
        exec_pin(stb, True).break_single_pin_link(exec_pin(nxt[0]))
        link(exec_pin(stb, True), None, cnode, 'execute'); link(cnode, 'then', nxt[0], 'execute')
        L('ShowActionCard ▷ StopTimeBar ▷ SetCardCount("") inserted')
    # ---- CardIconFor: three rules before the old ones
    gf2 = BT.get_graph(wbp, 'CardIconFor')
    have = card_select_rules(gf2)
    if have[:3] == [w for w, _ in NEW_RULES]:
        L('icon rules already there', have)
    else:
        rs = result(gf2)
        icon_in = pin(rs, 'Icon')
        old = list(icon_in.list_connected_pins())
        if len(old) != 1:
            raise RuntimeError('CardIconFor return Icon has %d links' % len(old))
        old = old[0]
        ts = [n for n in BT.find_nodes(gf2, '') if title(n).startswith('ToString(Text)')]
        if not ts:
            raise RuntimeError('no ToString(Text) node in CardIconFor')
        s_out = opin(ts[0], 'ReturnValue')
        ids = [str(t) for t in BT.find_node_types(gf2, 'Select', [])]
        gen = sorted([t for t in ids if t.split('|')[-1] == 'Select'], key=len)
        icon_in.break_single_pin_link(old)
        target = icon_in
        rx, ry = node_xy(rs)
        for k, (word, tx) in enumerate(NEW_RULES):
            sel = node(gf2, gen[0], rx - 300 - k * 300, ry + 500 + k * 180)
            if not pin(sel, 'ReturnValue', True).try_create_connection(target):
                raise RuntimeError('select %d output link failed' % k)
            c = node(gf2, find_any(gf2, [('Contains', 'Utilities|String|Contains'), ('Contains', 'String|Contains')]), rx - 600 - k * 300, ry + 700 + k * 180)
            link(s_out, None, c, 'SearchIn'); setv(c, 'Substring', word)
            if not pin(c, 'ReturnValue', True).try_create_connection(pin(sel, 'Index')):
                raise RuntimeError('select index link failed')
            set_obj_pin(sel, 'Option 1', tpath(tx))
            target = pin(sel, 'Option 0')
        if not old.try_create_connection(target):
            raise RuntimeError('old rules link failed')
        L('icon rules now', card_select_rules(gf2))
    compile_save(wbp, ['EventGraph', 'SetCardCount', 'CardIconFor'])


try:
    for st in P['steps']:
        {'check': step_check, 'hud': step_hud}[st]()
    L('DONE')
except Exception as ex:
    RES['error'] = traceback.format_exc()
    L('ERROR', ex, traceback.format_exc().replace('\n', ' / ')[-600:])
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'hud_check.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
