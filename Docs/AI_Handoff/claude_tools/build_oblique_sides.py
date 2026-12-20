# build_oblique_sides.py - oblique left / right pictures and the word 'oblique' everywhere (12/06 오후, HANDOFF.md 35).
# Editor Python, NOT during Play, BP steps with L_Home open (BP_Player / BP_BossArena are placed in L_MainStage / L_JellyRoom).
# Professor's feedback: call it '오블리크' (not '옆구리'), and show the right-side movement for a right move, left for left.
# Steps (P['steps'], each re-runnable):
#   'check'  read only: textures, WBP_Subtitle.ShowObliqueSide, the inserted nodes, texts with '옆구리'
#   'sub'    WBP_Subtitle: new function ShowObliqueSide(Right) = exercise panel demo T_GH_Demo_Oblique_R / _L + instruction text;
#            ShowObliquePractice calls ShowObliqueSide(true) at the end (right first);
#            ShowActionCard: after the icon ▷ Sequence: then_0 = if the card name has '오블리크': '오른쪽' -> T_GH_Card_Oblique_R,
#            '왼쪽' -> T_GH_Card_Oblique_L (else the icon stays), then_1 = what ran before (show the card)
#   'player' BP_Player: StartChallenge card name = '오른쪽 오블리크' (stretch_right) / '왼쪽 오블리크' (stretch_left) / the trigger's
#            CardName (others) — the level triggers keep their old text (L_MainStage is never saved);
#            OnStretch practice: right done -> ShowObliqueSide(false), left done -> ShowObliqueSide(true)
#   'boss'   BP_BossArena: every pin text with '옆구리' -> '오블리크' (laser card "옆구리로 피하기" -> "오블리크로 피하기")
# Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_oblique_sides.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| OBS', Saved/ClaudeSurvey/oblique/build_oblique_sides.json
import unreal, json, os, re, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| OBS ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['check'])
OUTJ = ROOT + 'Saved/ClaudeSurvey/oblique/build_oblique_sides.json'
TEX = '/Game/_Jelly/UI/Textures/GameHUD/'
SUB = '/Game/_Jelly/UI/WBP_Subtitle'
PLAYER = '/Game/_Jelly/Blueprints/BP_Player'
ARENA = '/Game/_Jelly/Blueprints/BP_BossArena'
CARD = {'R': TEX + 'T_GH_Card_Oblique_R.T_GH_Card_Oblique_R', 'L': TEX + 'T_GH_Card_Oblique_L.T_GH_Card_Oblique_L'}
DEMO = {'R': TEX + 'T_GH_Demo_Oblique_R.T_GH_Demo_Oblique_R', 'L': TEX + 'T_GH_Demo_Oblique_L.T_GH_Demo_Oblique_L'}
SIDE_TEXT = {'R': '오른쪽 무릎과 팔꿈치를 붙여 주세요', 'L': '왼쪽 무릎과 팔꿈치를 붙여 주세요'}   # '시범처럼 ...' was wider than the panel (12/06 test)
CARD_NAME = {'stretch_right': '오른쪽 오블리크', 'stretch_left': '왼쪽 오블리크'}
OLD_WORD, NEW_WORD = '옆구리', '오블리크'

def _title(n):
    # first line of the node title without spaces ("Show Action Card\nTarget is WBP Subtitle" -> 'showactioncard')
    return str(n.get_node_title()).split('\n')[0].replace(' ', '').lower()
def _first_line(n):
    return str(n.get_node_title()).split('\n')[0].strip()
def custom_event(g, name):
    out = []
    for n in BT.find_nodes(g, ''):
        if not isinstance(n, unreal.K2Node_CustomEvent):
            continue
        try:
            nm = str(n.get_editor_property('custom_function_name'))
        except Exception:
            nm = _first_line(n)
        if nm == name:
            out.append(n)
    if len(out) != 1:
        raise RuntimeError('custom event %s found %d times' % (name, len(out)))
    return out[0]
def find_one(nodes, title, test=None, what=''):
    out = [n for n in nodes if _title(n) == title.lower() and (test is None or test(n))]
    if len(out) != 1:
        raise RuntimeError('%s %s found %d times' % (title, what, len(out)))
    return out[0]
def pval(n, name):
    try:
        return str(pin(n, name).get_pin_value())
    except Exception:
        return ''
def links_to(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]
def set_obj(n, pname, path):
    unreal.load_object(None, path)
    setv(n, pname, path)
    got = pval(n, pname)
    if path.split('.')[-1] not in got:
        raise RuntimeError('object pin %s.%s did not take %s (got %s)' % (n.get_node_title(), pname, path, got))
def wcall2(g, what, ctx_pin, x, y, cls=None):
    # Image and Border share the node id 'Appearance|SetBrushfromTexture'; create_node picks Border unless the class is given
    # as the 4th argument (same as build_game_hud.py / build_warmup_panel.py, HANDOFF.md 5454 line)
    tid = find_tid(g, what.replace('From', 'from'), 'Appearance|' + what.replace('From', 'from'))
    n = BT.create_node(g, tid, IP(x, y), cls or unreal.Image.static_class())
    if n is None:
        raise RuntimeError('could not create %s (%s)' % (what, tid))
    try:
        link(ctx_pin, None, n, 'self')
    except RuntimeError:
        BT.delete_node(n)
        raise
    return n
def insert_after(g, n, pname, build):
    p = pin(n, pname, True)
    nxt = list(p.list_connected_pins())
    for q in nxt:
        p.break_single_pin_link(q)
    for t in build(p):
        for q in nxt:
            link(t, None, q, None)
def node_errors(bp, graphs):
    errs, total = [], 0
    for gname in graphs:
        try:
            gg = BT.get_graph(bp, gname)
        except Exception:
            continue
        for n in BT.find_nodes(gg, ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append([gname, n.get_name(), str(n.get_node_title()), em[:160]])
    return total, errs
def finish(bp, path, graphs):
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, graphs)
    L(path.split('/')[-1], 'nodes', total, 'errors', errs)
    if errs:
        raise RuntimeError('%s has node errors - not saved' % path)
    L(path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False))

# ---------------- WBP_Subtitle ----------------
def step_sub():
    wbp = unreal.load_asset(SUB)
    # function ShowObliqueSide(Right): Branch(Right) ▷ Set Brush (DemoImage, _R / _L) ▷ Set Text (Instruction, side text)
    g = fgraph(wbp, 'ShowObliqueSide', True)
    fparam(g, 'Right', 'bool')
    BT.compile_blueprint(wbp)
    en = entry(g)
    br = branch(g, en, 'then', pin(en, 'Right', True), 260, 0)
    for k, (side, outp) in enumerate((('R', 'then'), ('L', 'else'))):
        y = -220 + 440 * k
        ep = WV(g, 'ExercisePanel', 380, y + 160)
        di = pin(get_ext(g, 'DemoImage', ep, 620, y + 160, 'WBPExercisePanel'), 'DemoImage', True)
        sb = wcall2(g, 'SetBrushFromTexture', di, 900, y)
        link(br, outp, sb, 'execute'); set_obj(sb, 'Texture', DEMO[side]); setv(sb, 'bMatchSize', 'true')
        ep2 = WV(g, 'ExercisePanel', 1100, y + 160)
        ins = pin(get_ext(g, 'Instruction', ep2, 1320, y + 160, 'WBPExercisePanel'), 'Instruction', True)
        st = node(g, find_tid(g, 'SetText(Text)', 'Widget|SetText(Text)'), 1560, y)
        link(sb, 'then', st, 'execute'); link(ins, None, st, 'self'); setv(st, 'InText', SIDE_TEXT[side])
    BT.compile_blueprint(wbp)
    eg = BT.get_graph(wbp, 'EventGraph')
    # ShowObliquePractice: ... Set Text (Instruction, "시범을 보고 양 옆 ...") ▷ ShowObliqueSide(true) ▷ (as before)
    ev = custom_event(eg, 'ShowObliquePractice')
    ch = owned_nodes(ev)
    if any(_title(n) == 'showobliqueside' for n in ch):
        L('ShowObliquePractice already calls ShowObliqueSide')
    else:
        stx = find_one(ch, 'SetText(Text)', lambda n: '양 옆' in pval(n, 'InText'), 'with 양 옆')
        x, y = node_xy(stx)
        def b_practice(src):
            c = node(eg, 'CallFunction|ShowObliqueSide', x + 120, y + 260)
            link(src, None, c, 'execute'); setv(c, 'Right', 'true')
            return [pin(c, 'then', True)]
        insert_after(eg, stx, 'then', b_practice)
    # ShowActionCard: Set Brush (CardImage, CardIconFor) ▷ Sequence ▷ then_0: oblique side icon / then_1: as before
    ev = custom_event(eg, 'ShowActionCard')
    ch = owned_nodes(ev)
    if any(_title(n) == 'sequence' for n in ch):
        L('ShowActionCard already has the side icon')
    else:
        sbr = find_one(ch, 'SetBrushfromTexture', None, 'in ShowActionCard')
        x, y = node_xy(sbr)
        name_pin = pin(ev, 'ActionName', True)
        def b_card(src):
            sq = node(eg, find_tid(eg, 'Sequence', 'Utilities|FlowControl|Sequence'), x + 100, y + 300)
            link(src, None, sq, 'execute')
            def has(word, xx, yy):
                ts = node(eg, find_tid(eg, 'ToString(Text)', 'ToString(Text)'), xx - 300, yy + 140)
                link(name_pin, None, ts, 'InText')
                c = node(eg, find_tid(eg, 'Contains', 'String|Contains'), xx - 60, yy + 140)
                link(ts, 'ReturnValue', c, 'SearchIn'); setv(c, 'Substring', word)
                return pin(c, 'ReturnValue', True)
            b1 = branch(eg, sq, 'then_0', has('오블리크', x + 400, y + 300), x + 400, y + 300)
            b2 = branch(eg, b1, 'then', has('오른쪽', x + 700, y + 300), x + 700, y + 300)
            for side, prev, xx, yy in (('R', (b2, 'then'), x + 1000, y + 300), ('L', None, x + 1300, y + 560)):
                if prev is None:
                    b3 = branch(eg, b2, 'else', has('왼쪽', x + 1000, y + 560), x + 1000, y + 560)
                    prev = (b3, 'then')
                img = WV(eg, 'CardImage', xx - 160, yy + 160)
                s = wcall2(eg, 'SetBrushFromTexture', img, xx, yy)
                link(prev[0], prev[1], s, 'execute'); set_obj(s, 'Texture', CARD[side]); setv(s, 'bMatchSize', 'true')
            return [pin(sq, 'then_1', True)]
        insert_after(eg, sbr, 'then', b_card)
    finish(wbp, SUB, ['EventGraph', 'ShowObliqueSide', 'CardIconFor'])

# ---------------- BP_Player ----------------
def step_player():
    bp = unreal.load_asset(PLAYER)
    eg = BT.get_graph(bp, 'EventGraph')
    ev = custom_event(eg, 'StartChallenge')
    ch = owned_nodes(ev)
    sac = find_one(ch, 'ShowActionCard', None, 'in StartChallenge')
    an = pin(sac, 'ActionName')
    src = links_to(an)
    if src and src[0].get_path_name() != ev.get_path_name():
        L('StartChallenge card name already from the action:', [_title(n) for n in src])
    else:
        for q in list(an.list_connected_pins()):
            q.break_single_pin_link(an)
        x, y = node_xy(sac)
        act = pin(ev, 'Action', True)
        def is_act(word, xx, yy):
            e = node(eg, find_tid(eg, 'EqualExactly(String)', 'EqualExactly(String)'), xx, yy)
            link(act, None, e, 'A'); setv(e, 'B', word)
            return pin(e, 'ReturnValue', True)
        ts = node(eg, find_tid(eg, 'ToString(Text)', 'ToString(Text)'), x - 1300, y + 520)
        link(pin(ev, 'CardName', True), None, ts, 'InText')
        sl = node(eg, find_tid(eg, 'SelectString', 'SelectString'), x - 1000, y + 420)
        setv(sl, 'A', CARD_NAME['stretch_left']); link(ts, 'ReturnValue', sl, 'B')
        link(is_act('stretch_left', x - 1300, y + 380), None, sl, 'bPickA')
        sr = node(eg, find_tid(eg, 'SelectString', 'SelectString'), x - 700, y + 360)
        setv(sr, 'A', CARD_NAME['stretch_right']); link(sl, 'ReturnValue', sr, 'B')
        link(is_act('stretch_right', x - 1000, y + 300), None, sr, 'bPickA')
        tt = node(eg, find_tid(eg, 'ToText(String)', 'ToText(String)'), x - 400, y + 360)
        link(sr, 'ReturnValue', tt, 'InString'); link(tt, 'ReturnValue', an, None)
    # OnStretch practice: Set ObliqueRightDone true ▷ Subtitle.ShowObliqueSide(false) ▷ ObliqueRep (and the left one with true)
    ev = custom_event(eg, 'OnStretch')
    ch = owned_nodes(ev)
    for var, right in (('ObliqueRightDone', 'false'), ('ObliqueLeftDone', 'true')):
        st = find_one(ch, 'Set' + var, lambda n: pval(n, var).lower() == 'true', 'true')
        nxt = links_to(pin(st, 'then', True))
        if nxt and _title(nxt[0]) == 'showobliqueside':
            L('OnStretch', var, 'already shows the other side'); continue
        x, y = node_xy(st)
        def b_side(srcp, x=x, y=y, right=right):
            c = node(eg, 'Class|WBPSubtitle|ShowObliqueSide', x + 60, y + 260)
            link(srcp, None, c, 'execute'); setv(c, 'Right', right)
            link(G(eg, 'SubtitleWidget', x - 200, y + 380), None, c, 'self')
            return [pin(c, 'then', True)]
        insert_after(eg, st, 'then', b_side)
    finish(bp, PLAYER, ['EventGraph'])

# ---------------- BP_BossArena ----------------
def all_graphs(bp):
    gs = []
    for attr in ('ubergraph_pages', 'function_graphs'):
        try:
            gs += list(bp.get_editor_property(attr))
        except Exception:
            pass
    if not gs:
        gs = [BT.get_graph(bp, 'EventGraph')]
    return gs
def step_boss():
    bp = unreal.load_asset(ARENA)
    hits = []
    for g in all_graphs(bp):
        for n in BT.find_nodes(g, ''):
            for p in n.list_all_pins():
                try:
                    v = str(p.get_pin_value())
                except Exception:
                    continue
                if OLD_WORD in v:
                    m = re.findall(r'"((?:[^"\\]|\\.)*)"', v)
                    src = m[-1] if m else v
                    new = src.replace(OLD_WORD, NEW_WORD)
                    ok = p.set_pin_value(new)
                    hits.append([str(g.get_name()), str(n.get_node_title()).split('\n')[0], str(p.get_pin_name()), src, new, bool(ok),
                                 str(p.get_pin_value())[-60:]])
    L('boss texts', hits)
    if any(not h[5] or NEW_WORD not in h[6] for h in hits):
        raise RuntimeError('a text did not change - not saved')
    if hits:
        finish(bp, ARENA, ['EventGraph'])

# ---------------- read-only check ----------------
def step_check():
    out = {}
    for k, pth in list(CARD.items()) + list(DEMO.items()):
        out[pth.split('.')[-1]] = EAL.does_asset_exist(pth.split('.')[0])
    wbp = unreal.load_asset(SUB)
    try:
        g = BT.get_graph(wbp, 'ShowObliqueSide'); out['ShowObliqueSide nodes'] = len(list(BT.find_nodes(g, '')))
    except Exception:
        out['ShowObliqueSide nodes'] = 'MISSING'
    eg = BT.get_graph(wbp, 'EventGraph')
    out['ShowObliquePractice calls side'] = any(_title(n) == 'showobliqueside' for n in owned_nodes(custom_event(eg, 'ShowObliquePractice')))
    out['ShowActionCard sequence'] = any(_title(n) == 'sequence' for n in owned_nodes(custom_event(eg, 'ShowActionCard')))
    bp = unreal.load_asset(PLAYER)
    eg = BT.get_graph(bp, 'EventGraph')
    sc = custom_event(eg, 'StartChallenge')
    sac = find_one(owned_nodes(sc), 'ShowActionCard')
    out['StartChallenge ActionName from'] = [_title(n) for n in links_to(pin(sac, 'ActionName'))]
    out['OnStretch side calls'] = sum(1 for n in owned_nodes(custom_event(eg, 'OnStretch')) if _title(n) == 'showobliqueside')
    bp = unreal.load_asset(ARENA)
    left = []
    for g in all_graphs(bp):
        for n in BT.find_nodes(g, ''):
            for p in n.list_all_pins():
                try:
                    if OLD_WORD in str(p.get_pin_value()):
                        left.append([str(n.get_node_title()).split('\n')[0], str(p.get_pin_name())])
                except Exception:
                    pass
    out['BossArena 옆구리 left'] = left
    R['check'] = out
    L('check', json.dumps(out, ensure_ascii=False))

try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for st in STEPS:
        L('== step', st)
        globals()['step_' + st]()
    L('DONE', STEPS)
except Exception:
    R['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / ')[-1500:])
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
with open(OUTJ, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
