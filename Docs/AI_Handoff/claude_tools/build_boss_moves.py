# build_boss_moves.py - boss moves (side lunge lane change, cross crunch punch) + training exercises 5 / 6
# (12/07, HANDOFF.md 40, plan Docs/AI_Handoff/plans/2026-12-07-boss-moves-plan.md, design Docs/AI_Handoff/specs/2026-12-07-boss-moves-design.md)
# Editor Python, not during Play. BP steps with L_Home open (L_MainStage / L_JellyRoom / L_Art are never saved):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_boss_moves.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Steps (P['steps'], each can run again):
#   'check'  read only -> Saved/ClaudeSurvey/bossmoves/check.json + log: textures (size, settings vs their pair asset), and the
#            boss / training parts the later steps change (each part shows 'old' or 'new')
#   'tex'    Docs/UI_Source/GameHUD/textures: T_GH_Card_SideLunge / _CrossCrunch (new, settings copied from T_GH_Card_Lunge),
#            T_GH_Card_Oblique_L / _R and T_GH_Demo_Oblique_L / _R (re-imported, their own settings kept) -> /Game/_Jelly/UI/Textures/GameHUD
#            Docs/UI_Source/Training/textures: T_UI_Ex_SideLunge / _CrossCrunch (settings from T_UI_Ex_Lunge),
#            T_UI_ExSq_SideLunge / _CrossCrunch (from T_UI_ExSq_Lunge) -> /Game/_Jelly/Home/UI/Textures
#            (pictures: Docs/UI_Source/GameHUD/tools/make_team_move_icons.py)
#   'arena'  BP_BossArena: new event BossCrossCrunch (Branch AttackOn -> DoPunch), BossSquatDown's AttackOn True branch -> nothing
#            (the DoPunch call there is taken out), variables LaserTipDone / AttackTipDone (bool, false), StartLaser card
#            '사이드 런지로 피하기' + first laser line TIP_LASER 2.5 s (Branch LaserTipDone: true = old line), StartAttackTurn card
#            '크로스 크런치로 펀치' + first attack line TIP_ATTACK 2.5 s right after the card (the 2.2 s BS_14 reminder stays)
#   'gm'     BP_GameManager: boss Switch on String - 'stretch' case unlinked (oblique ignored in the boss fight), Default ->
#            Branch(== 'sidelunge') -> the old Get OSC Message Integer -> BossStretch(Dir) / Branch(== 'crosscrunch') -> BossCrossCrunch;
#            key X -> Branch(BossActive) -> BossArena.BossCrossCrunch (test key, like J / I / O)
#   'subtitle' WBP_Subtitle.CardIconFor: before the old rules, '크로스 크런치' -> T_GH_Card_CrossCrunch, '사이드 런지' and
#            '가운데 줄로 이동' -> T_GH_Card_SideLunge (the old '런지' / '줄' rules would pick the lunge / oblique icon)
#   'home'   BP_HomeManager: exercise arrays get items 5 (사이드 런지) / 6 (크로스 크런치) (ExNames ExCounts ExReps ExTags ExIcons
#            ExKinds ExAnims ExCues ExKcal), HandleMotion rules ('sidelunge', kind 5) / ('crosscrunch', kind 6) -> AddRep(Dir) after
#            the 'lunge' rule, the "left / right counted apart" tests (CurKind == 3 in AddRep / Counted / SkipExercise) -> 3 or 5 or 6
#   'hud'    WBP_TrainingHUD: banner groups BannerEx5 (copy of BannerEx1) / BannerEx6 (copy of BannerEx4) with the new icon / name /
#            tag, Banners Make Array + [5] [6], ExIconsSq + 2, Refresh's CurKind == 3 (side pill shown + its left / right text) -> 3 / 5 / 6,
#            Refresh's banner For Loop LastIndex 4 -> 6 (it showed banners 0 .. 4 only)
#   'hudfit' WBP_TrainingHUD order rows 0 .. 5: Row<k>Name + Row<k>Count into a HorizontalBox Row<k>Line (x 130.3, 260.3 wide, one
#            name line high), the name in a ScaleBox Row<k>NameFit (scale to fit, down only, centred) -> a long name ("크로스 크런치"
#            next to "10회 × 2") shrinks instead of running into the count; names that fit stay as they were
#   'setup'  WBP_TrainingSetup: add rows Btn_Ex4 / Btn_Ex5 (copies of Btn_Ex3, 106.3 px apart, ExScroll_Size + 2 rows), AddIds
#            [0, 4, 2, 1, 5, 6], their OnClicked -> Mgr.RoutineAdd(AddIds[k]) -> Refresh and hover tint like the other rows
#   'done'   WBP_TrainComplete: ExIconsSq + 2, Refresh's ExKinds[..] == 3 (count text "좌 n회 · 우 n회") -> 3 / 5 / 6
#   'level'  L_Home (open): the HomeManager instance's exercise arrays get items 5 / 6 too (instance-editable arrays keep their own
#            copy) -> Save Current Level (L_Home only)
#   order when making everything: tex, arena, gm, subtitle (gm needs BossCrossCrunch compiled), home, hud, hudfit, setup, done, level
#   ⚠️ never reload a dirty asset from a script (EditorLoadingAndSavingUtils.reload_packages): it opened a modal prompt and froze the
#   editor (12/07). 'setup' takes away its own half-made handlers instead; the clone steps set icon / text / place again on a re-run
# Log 'CLAUDE| BMV'
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
R = {'log': [], 'err': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| BMV ' + s)
try:
    P
except NameError:
    P = {}
STEPS = P.get('steps', ['check'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
OUTD = ROOT + 'Saved/ClaudeSurvey/bossmoves/'
GH = '/Game/_Jelly/UI/Textures/GameHUD'
HT = '/Game/_Jelly/Home/UI/Textures'
SRC_GH = ROOT + 'Docs/UI_Source/GameHUD/textures/'
SRC_TR = ROOT + 'Docs/UI_Source/Training/textures/'
# texture -> (content folder, source folder, settings from: an existing pair asset, or None = keep its own)
TEX = {
    'T_GH_Card_SideLunge': (GH, SRC_GH, GH + '/T_GH_Card_Lunge'),
    'T_GH_Card_CrossCrunch': (GH, SRC_GH, GH + '/T_GH_Card_Lunge'),
    'T_GH_Card_Oblique_L': (GH, SRC_GH, None),
    'T_GH_Card_Oblique_R': (GH, SRC_GH, None),
    'T_GH_Demo_Oblique_L': (GH, SRC_GH, None),
    'T_GH_Demo_Oblique_R': (GH, SRC_GH, None),
    'T_UI_Ex_SideLunge': (HT, SRC_TR, HT + '/T_UI_Ex_Lunge'),
    'T_UI_Ex_CrossCrunch': (HT, SRC_TR, HT + '/T_UI_Ex_Lunge'),
    'T_UI_ExSq_SideLunge': (HT, SRC_TR, HT + '/T_UI_ExSq_Lunge'),
    'T_UI_ExSq_CrossCrunch': (HT, SRC_TR, HT + '/T_UI_ExSq_Lunge'),
}
TEX_PROPS = ['compression_settings', 'srgb', 'mip_gen_settings', 'lod_group', 'filter', 'never_stream', 'address_x', 'address_y']

def tex_settings(path):
    a = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
    if a is None:
        return None
    out = {}
    for p in TEX_PROPS:
        try:
            out[p] = a.get_editor_property(p)
        except Exception:
            pass
    return a, out

def settings_text(st):
    return {k: str(v) for k, v in st.items()}

# ---------------- check ----------------
CHECKS = []          # later steps add (name, function) pairs; each function returns a json-able value

def check_tex():
    out = {}
    for name, (folder, src, pair) in TEX.items():
        got = tex_settings(folder + '/' + name)
        if got is None:
            out[name] = 'missing'
            continue
        a, st = got
        row = {'size': [a.blueprint_get_size_x(), a.blueprint_get_size_y()], 'settings': settings_text(st)}
        if pair:
            pg = tex_settings(pair)
            row['pair'] = pair.split('/')[-1] if pg else 'pair missing'
            row['same_as_pair'] = bool(pg) and settings_text(pg[1]) == settings_text(st)
        out[name] = row
    for pair in sorted(set(p for _, _, p in TEX.values() if p)):
        out['pair ' + pair.split('/')[-1]] = 'ok' if EAL.does_asset_exist(pair) else 'missing'
    return out
CHECKS.append(('tex', check_tex))

def step_check():
    res = {}
    for name, fn in CHECKS:
        try:
            res[name] = fn()
        except Exception as ex:
            res[name] = 'check failed: %s' % ex
            R['err'].append(traceback.format_exc())
        L('check', name, json.dumps(res[name], ensure_ascii=False))
    R['check'] = res

# ---------------- tex ----------------
def step_tex():
    for name, (folder, src, pair) in TEX.items():
        fn = src + name + '.png'
        if not os.path.exists(fn):
            raise RuntimeError('missing ' + fn + ' (run Docs/UI_Source/GameHUD/tools/make_team_move_icons.py)')
        keep = None
        if pair:
            pg = tex_settings(pair)
            if pg is None:
                raise RuntimeError('pair asset missing ' + pair)
            keep = pg[1]
        else:
            own = tex_settings(folder + '/' + name)
            if own is None:
                raise RuntimeError('expected existing asset ' + folder + '/' + name)
            keep = own[1]
        t = unreal.AssetImportTask()
        t.filename = fn; t.destination_path = folder; t.destination_name = name
        t.automated = True; t.save = False; t.replace_existing = True
        AT.import_asset_tasks([t])
        tex = unreal.load_asset(folder + '/' + name)
        if tex is None:
            raise RuntimeError('import failed ' + name)
        for k, v in keep.items():
            tex.set_editor_property(k, v)
        L('tex', name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(),
          'settings from', pair.split('/')[-1] if pair else 'itself', EAL.save_asset(folder + '/' + name, only_if_is_dirty=False))


# ---------------- boss: shared ----------------
BPD = '/Game/_Jelly/Blueprints/'
GM, ARENA = BPD + 'BP_GameManager', BPD + 'BP_BossArena'
SUB = '/Game/_Jelly/UI/WBP_Subtitle'
TIP_LASER = '레이저다! 옆으로 크게 내딛어 앉아서 피해!'
OLD_LASER = '레이저다! 옆으로 피해!'
TIP_ATTACK = '무릎을 들고 반대쪽 팔꿈치로 콩! 크로스 크런치로 때리자!'
LASER_CARD, ATTACK_CARD = '사이드 런지로 피하기', '크로스 크런치로 펀치'
ICON_RULES = [('크로스 크런치', 'T_GH_Card_CrossCrunch'), ('사이드 런지', 'T_GH_Card_SideLunge'), ('가운데 줄로 이동', 'T_GH_Card_SideLunge')]
def _first(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '').lower()
def custom_event(g, name):
    out = []
    for n in BT.find_nodes(g, ''):
        if not isinstance(n, unreal.K2Node_CustomEvent):
            continue
        try:
            nm = str(n.get_editor_property('custom_function_name'))
        except Exception:
            nm = str(n.get_node_title()).split('\n')[0].strip()
        if nm == name:
            out.append(n)
    if len(out) > 1:
        raise RuntimeError('custom event %s found %d times' % (name, len(out)))
    return out[0] if out else None
def pval(n, name):
    try:
        return str(pin(n, name).get_pin_value())
    except Exception:
        return ''
def src_titles(p):
    return [_first(q.get_owning_node()) for q in p.list_connected_pins()]
def cget(g, name, x, y):
    n = BT.create_node(g, 'Variables|Default|Get' + name, IP(x, y))
    if n is None:
        raise RuntimeError('no getter for ' + name)
    return n
def cset(g, var, x, y):
    n = BT.create_node(g, 'Variables|Default|Set' + var, IP(x, y))
    if n is None:
        raise RuntimeError('no setter for ' + var)
    return n
def gout(n):
    return pins(n, OUT)[0]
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
                errs.append([gname, n.get_name(), str(n.get_node_title()).split('\n')[0], em[:160]])
    return total, errs
def finish_bp(bp, path, graphs):
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, graphs)
    L(path.split('/')[-1], 'nodes', total, 'errors', errs)
    if errs:
        raise RuntimeError('%s has node errors - not saved' % path)
    L(path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False))
def insert_after(n, pname, build):
    p = pin(n, pname, True)
    nxt = list(p.list_connected_pins())
    for q in nxt:
        p.break_single_pin_link(q)
    for t in build(p):
        for q in nxt:
            link(t, None, q, None)
def say_node(g, x, y, line, dur):
    sy = node(g, 'Class|BPBunny|Say', x, y)
    link(gout(cget(g, 'Bunny', x - 200, y + 220)), None, sy, 'self')
    setv(sy, 'Line', line); setv(sy, 'Duration', dur)
    return sy
def boss_switch(g):
    for n in BT.find_nodes(g, ''):
        if type(n).__name__ != 'K2Node_SwitchString':
            continue
        names = [str(p.get_pin_name()) for p in pins(n, OUT)]
        if 'squatdown' in names and 'bosssquatdown' in src_titles(pin(n, 'squatdown', True)):
            return n
    raise RuntimeError('boss Switch on String not found')
def chain_words(n, depth=0):
    # CardIconFor: words of the Contains rules from the Return node inwards
    out = []
    while n is not None and depth < 20:
        if type(n).__name__ != 'K2Node_Select':
            break
        c = [q.get_owning_node() for q in pin(n, 'Index').list_connected_pins()]
        out.append(pval(c[0], 'Substring') if c else '?')
        nxt = [q.get_owning_node() for q in pin(n, 'Option 0').list_connected_pins()]
        n = nxt[0] if nxt else None
        depth += 1
    return out

# ---------------- boss: check ----------------
def check_boss():
    out = {}
    bp = unreal.load_asset(ARENA); g = BT.get_graph(bp, 'EventGraph')
    out['arena_vars'] = [v for v in ('LaserTipDone', 'AttackTipDone') if v in var_names(bp)]
    cc = custom_event(g, 'BossCrossCrunch')
    out['BossCrossCrunch'] = sorted(set(_first(n) for n in owned_nodes(cc))) if cc else None
    sq = custom_event(g, 'BossSquatDown')
    br = [n for n in owned_nodes(sq) if _first(n) == 'branch' and 'getattackon' in src_titles(pin(n, 'Condition'))]
    out['squat_attack_then'] = src_titles(pin(br[0], 'then', True)) if br else 'branch not found'
    for ev, key in (('StartLaser', 'laser'), ('StartAttackTurn', 'attack')):
        nodes = owned_nodes(custom_event(g, ev))
        cards = [n for n in nodes if _first(n) == 'showactioncard']
        out[key + '_card'] = [pval(n, 'ActionName')[-30:] for n in cards]
        out[key + '_says'] = [pval(n, 'Line') for n in nodes if _first(n) == 'say']
    gbp = unreal.load_asset(GM); gg = BT.get_graph(gbp, 'EventGraph')
    sw = boss_switch(gg)
    out['gm_stretch_case'] = src_titles(pin(sw, 'stretch', True))
    out['gm_default'] = src_titles(pin(sw, 'Default', True))
    out['gm_default_words'] = sorted(set(pval(n, 'B') for n in owned_nodes(sw) if pval(n, 'B') in ('sidelunge', 'crosscrunch')))
    keys = [n for n in BT.find_nodes(gg, '') if type(n).__name__ == 'K2Node_InputKey']
    out['gm_keys'] = sorted(_first(n) for n in keys)
    xk = [n for n in keys if _first(n) == 'x']
    out['gm_key_x'] = sorted(set(_first(n) for n in owned_nodes(xk[0]))) if xk else None
    wbp = unreal.load_asset(SUB); gf = BT.get_graph(wbp, 'CardIconFor')
    rs = [n for n in BT.find_nodes(gf, '') if isinstance(n, unreal.K2Node_FunctionResult)][0]
    first = [q.get_owning_node() for q in pin(rs, 'Icon').list_connected_pins()]
    out['card_icon_words'] = chain_words(first[0]) if first else []
    new = (out['arena_vars'] == ['LaserTipDone', 'AttackTipDone'] and out['BossCrossCrunch'] and 'dopunch' in out['BossCrossCrunch']
           and out['squat_attack_then'] == [] and any(LASER_CARD in c for c in out['laser_card'])
           and any(ATTACK_CARD in c for c in out['attack_card']) and TIP_LASER in out['laser_says'] and OLD_LASER in out['laser_says']
           and TIP_ATTACK in out['attack_says'] and out['gm_stretch_case'] == [] and out['gm_default_words'] == ['crosscrunch', 'sidelunge']
           and out['gm_key_x'] and 'bosscrosscrunch' in out['gm_key_x'] and out['card_icon_words'][:3] == [w for w, _ in ICON_RULES])
    out['state'] = 'new' if new else 'old'
    return out
CHECKS.append(('boss', check_boss))

# ---------------- boss: arena ----------------
def step_arena():
    bp = unreal.load_asset(ARENA); g = BT.get_graph(bp, 'EventGraph')
    for v in ('LaserTipDone', 'AttackTipDone'):
        if v not in var_names(bp):
            BT.add_variable(bp, v, 'bool', None, None)
            L('arena var', v)
    BT.compile_blueprint(bp)
    # BossCrossCrunch: Branch(AttackOn) -> DoPunch
    if custom_event(g, 'BossCrossCrunch') is None:
        x, y = node_xy(custom_event(g, 'DoPunch'))
        x, y = x, y - 700
        ev = BT.add_event(bp, 'BossCrossCrunch', IP(x, y)) or custom_event(g, 'BossCrossCrunch')
        br = branch(g, ev, 'then', gout(cget(g, 'AttackOn', x + 120, y + 220)), x + 360, y)
        dp = node(g, 'CallFunction|DoPunch', x + 700, y)
        link(br, 'then', dp, 'execute')
        L('arena BossCrossCrunch made')
    else:
        L('arena BossCrossCrunch already there')
    # BossSquatDown: AttackOn True -> nothing
    sq = custom_event(g, 'BossSquatDown')
    br = [n for n in owned_nodes(sq) if _first(n) == 'branch' and 'getattackon' in src_titles(pin(n, 'Condition'))]
    if len(br) != 1:
        raise RuntimeError('BossSquatDown AttackOn branch found %d times' % len(br))
    tp = pin(br[0], 'then', True)
    for q in list(tp.list_connected_pins()):
        dn = q.get_owning_node()
        tp.break_single_pin_link(q)
        if _first(dn) == 'dopunch' and not any(r.list_connected_pins() for r in [exec_pin(dn)]):
            BT.delete_node(dn)
            L('arena BossSquatDown: DoPunch call taken out')
    # StartLaser: card + first-laser line
    nodes = owned_nodes(custom_event(g, 'StartLaser'))
    for c in [n for n in nodes if _first(n) == 'showactioncard']:
        if not pin(c, 'ActionName').set_pin_value(LASER_CARD) or LASER_CARD not in pval(c, 'ActionName'):
            raise RuntimeError('laser card text not set')
    if 'getlasertipdone' in [_first(n) for n in nodes]:
        L('arena StartLaser tip already there')
    else:
        old = [n for n in nodes if _first(n) == 'say' and pval(n, 'Line') == OLD_LASER]
        if len(old) != 1:
            raise RuntimeError('StartLaser old Say found %d times' % len(old))
        sy = old[0]
        srcs = list(exec_pin(sy).list_connected_pins())
        dsts = list(exec_pin(sy, True).list_connected_pins())
        for a in srcs:
            a.break_single_pin_link(exec_pin(sy))
        x, y = node_xy(sy)
        b = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x - 60, y + 700)
        for a in srcs:
            link(a, None, b, 'execute')
        link(gout(cget(g, 'LaserTipDone', x - 260, y + 900)), None, b, 'Condition')
        link(b, 'then', sy, 'execute')
        st = cset(g, 'LaserTipDone', x + 260, y + 820); setv(st, 'LaserTipDone', 'true')
        link(b, 'else', st, 'execute')
        s2 = say_node(g, x + 560, y + 820, TIP_LASER, '2.5')
        link(st, 'then', s2, 'execute')
        for d in dsts:
            link(pin(s2, 'then', True), None, d, None)
        L('arena StartLaser tip line in')
    # StartAttackTurn: card + first-attack line right after the card
    nodes = owned_nodes(custom_event(g, 'StartAttackTurn'))
    cards = [n for n in nodes if _first(n) == 'showactioncard']
    if len(cards) != 1:
        raise RuntimeError('StartAttackTurn card found %d times' % len(cards))
    if not pin(cards[0], 'ActionName').set_pin_value(ATTACK_CARD) or ATTACK_CARD not in pval(cards[0], 'ActionName'):
        raise RuntimeError('attack card text not set')
    if 'getattacktipdone' in [_first(n) for n in nodes]:
        L('arena StartAttackTurn tip already there')
    else:
        x, y = node_xy(cards[0])
        def build(p):
            b = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x + 60, y + 700)
            link(p, None, b, 'execute')
            link(gout(cget(g, 'AttackTipDone', x - 140, y + 900)), None, b, 'Condition')
            st = cset(g, 'AttackTipDone', x + 380, y + 820); setv(st, 'AttackTipDone', 'true')
            link(b, 'else', st, 'execute')
            s2 = say_node(g, x + 680, y + 820, TIP_ATTACK, '2.5')
            link(st, 'then', s2, 'execute')
            return [pin(b, 'then', True), pin(s2, 'then', True)]
        insert_after(cards[0], 'then', build)
        L('arena StartAttackTurn tip line in')
    finish_bp(bp, ARENA, ['EventGraph'])

# ---------------- boss: game manager ----------------
def step_gm():
    bp = unreal.load_asset(GM); g = BT.get_graph(bp, 'EventGraph')
    sw = boss_switch(g)
    st = pin(sw, 'stretch', True)
    olds = list(st.list_connected_pins())
    dflt = pin(sw, 'Default', True)
    if dflt.list_connected_pins():
        L('gm boss Default already linked', src_titles(dflt))
    else:
        if len(olds) != 1 or _first(olds[0].get_owning_node()) != 'getoscmessageintegeratindex':
            raise RuntimeError('boss stretch case is not the OSC integer node: %s' % src_titles(st))
        getint = olds[0].get_owning_node()
        sel = pin(sw, 'Selection').list_connected_pins()[0]
        x, y = node_xy(sw)
        b1 = branch(g, sw, 'Default', str_is(g, sel, 'sidelunge', x + 260, y + 900), x + 560, y + 800)
        link(b1, 'then', getint, 'execute')
        b2 = branch(g, b1, 'else', str_is(g, sel, 'crosscrunch', x + 560, y + 1100), x + 860, y + 1000)
        cc = node(g, 'Class|BPBossArena|BossCrossCrunch', x + 1160, y + 1000)
        link(gout(cget(g, 'BossArena', x + 900, y + 1200)), None, cc, 'self')
        link(b2, 'then', cc, 'execute')
        L('gm boss Default -> sidelunge / crosscrunch')
    for q in olds:
        st.break_single_pin_link(q)
        L('gm boss stretch case unlinked')
    keys = [n for n in BT.find_nodes(g, '') if type(n).__name__ == 'K2Node_InputKey']
    if any(_first(n) == 'x' for n in keys):
        L('gm key X already there')
    else:
        jk = [n for n in keys if _first(n) == 'j'][0]
        x, y = node_xy(jk)
        x, y = x, y + 900
        kx = node(g, 'Input|KeyboardEvents|X', x, y)
        br = branch(g, kx, 'Pressed', gout(cget(g, 'BossActive', x + 80, y + 220)), x + 300, y)
        cc = node(g, 'Class|BPBossArena|BossCrossCrunch', x + 620, y)
        link(gout(cget(g, 'BossArena', x + 380, y + 220)), None, cc, 'self')
        link(br, 'then', cc, 'execute')
        L('gm key X -> BossCrossCrunch')
    finish_bp(bp, GM, ['EventGraph'])

# ---------------- boss: card icons ----------------
def step_subtitle():
    wbp = unreal.load_asset(SUB); gf = BT.get_graph(wbp, 'CardIconFor')
    rs = [n for n in BT.find_nodes(gf, '') if isinstance(n, unreal.K2Node_FunctionResult)][0]
    ip = pin(rs, 'Icon')
    cur = list(ip.list_connected_pins())
    if len(cur) != 1:
        raise RuntimeError('CardIconFor return has %d links' % len(cur))
    if chain_words(cur[0].get_owning_node())[:3] == [w for w, _ in ICON_RULES]:
        L('subtitle CardIconFor rules already there')
        return
    ts = [n for n in BT.find_nodes(gf, '') if _first(n) == 'tostring(text)']
    if len(ts) != 1:
        raise RuntimeError('To String (Text) found %d times' % len(ts))
    s_out = opin(ts[0], 'ReturnValue')
    ids = [str(t) for t in BT.find_node_types(gf, 'Select', [])]
    gen = sorted([t for t in ids if t.split('|')[-1] == 'Select'], key=len)
    if not gen:
        raise RuntimeError('no generic Select node type; got %s' % ids[:20])
    ip.break_single_pin_link(cur[0])
    x, y = node_xy(rs)
    target = ip
    for k, (word, tx) in enumerate(ICON_RULES):
        sel = node(gf, gen[0], x - 260 - k * 300, y + 600 + k * 180)
        if not pin(sel, 'ReturnValue', True).try_create_connection(target):
            raise RuntimeError('select %d output link failed' % k)
        c = node(gf, find_any(gf, [('Contains', 'Utilities|String|Contains'), ('Contains', 'String|Contains')]), x - 560 - k * 300, y + 800 + k * 180)
        link(s_out, None, c, 'SearchIn'); setv(c, 'Substring', word)
        if not pin(c, 'ReturnValue', True).try_create_connection(pin(sel, 'Index')):
            raise RuntimeError('select index link failed')
        tp = GH + '/' + tx + '.' + tx
        unreal.load_object(None, tp)
        setv(sel, 'Option 1', tp)
        if tx not in pval(sel, 'Option 1'):
            raise RuntimeError('Option 1 did not take ' + tx)
        target = pin(sel, 'Option 0')
    if not cur[0].try_create_connection(target):
        raise RuntimeError('old rules could not be linked behind the new ones')
    L('subtitle CardIconFor rules', chain_words([q.get_owning_node() for q in ip.list_connected_pins()][0]))
    finish_bp(wbp, SUB, ['CardIconFor', 'EventGraph'])

# ---------------- training: shared ----------------
HB = '/Game/_Jelly/Home/Blueprints'
HOME_MGR = HB + '/BP_HomeManager'
HUDW, SETUPW, DONEW = '/Game/_Jelly/Home/UI/WBP_TrainingHUD', '/Game/_Jelly/Home/UI/WBP_TrainingSetup', '/Game/_Jelly/Home/UI/WBP_TrainComplete'
ANIMS = '/Game/_SourceArt/bunny_v3/Anims/'
NEW_EX = {5: {'name': '사이드 런지', 'count': '10회 × 2', 'reps': 20, 'tag': '하체', 'icon': 'T_UI_Ex_SideLunge', 'sq': 'T_UI_ExSq_SideLunge',
              'kind': 5, 'anim': 'Idle_V3', 'cue': '옆으로 크게 내딛고 그쪽 무릎을 굽혀 앉아 보자!', 'kcal': 0.5},
          6: {'name': '크로스 크런치', 'count': '10회 × 2', 'reps': 20, 'tag': '코어', 'icon': 'T_UI_Ex_CrossCrunch', 'sq': 'T_UI_ExSq_CrossCrunch',
              'kind': 6, 'anim': 'Idle_V3', 'cue': '무릎을 들면서 반대쪽 팔꿈치로 콩! 번갈아 해 보자!', 'kcal': 0.3}}
EX_ARRAYS = [('ExNames', 'text', 'name'), ('ExCounts', 'text', 'count'), ('ExReps', 'int', 'reps'), ('ExTags', 'text', 'tag'),
             ('ExIcons', 'tex', 'icon'), ('ExKinds', 'int', 'kind'), ('ExAnims', 'anim', 'anim'), ('ExCues', 'text', 'cue'), ('ExKcal', 'float', 'kcal')]
SPLIT_GRAPHS = {HOME_MGR: ['AddRep', 'Counted', 'SkipExercise'], HUDW: ['Refresh'], DONEW: ['Refresh']}
ADD_IDS = [0, 4, 2, 1, 5, 6]
ROW_STEP = 106.3
SCROLL_H4 = 434.0669860839844
def _as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
def ex_value(kind, v):
    if kind == 'text':
        return unreal.Text(v)
    if kind == 'int':
        return int(v)
    if kind == 'float':
        return float(v)
    if kind == 'tex':
        return unreal.load_asset(HT + '/' + v)
    return unreal.load_asset(ANIMS + v)
def extend(obj, var, kind, key):
    arr = list(obj.get_editor_property(var))[:5]
    if len(arr) != 5:
        raise RuntimeError('%s has %d items before 5 / 6' % (var, len(arr)))
    arr += [ex_value(kind, NEW_EX[i][key]) for i in (5, 6)]
    obj.set_editor_property(var, arr)
def cdo_of(bp):
    return unreal.get_default_object(bp.generated_class())
def title(n):
    return str(n.get_node_title()).split('\n')[0]
def is_kind_src(p):
    for q in p.list_connected_pins():
        n = q.get_owning_node(); t = title(n)
        if 'CurKind' in t:
            return True
        if t.startswith('Get (a copy)'):
            try:
                if any('ExKinds' in title(r.get_owning_node()) for r in pin(n, 'Array').list_connected_pins()):
                    return True
            except Exception:
                pass
    return False
def split_sites(bp, gnames):
    out = []
    for gname in gnames:
        g = BT.get_graph(bp, gname)
        for n in BT.find_nodes(g, ''):
            try:
                a, b = pin(n, 'A'), pin(n, 'B')
            except Exception:
                continue
            if str(b.get_pin_value()) == '3' and not b.list_connected_pins() and is_kind_src(a) and 'Equal' in title(n):
                out.append((g, n))
    return out
def widened(n):
    for d in opin(n, 'ReturnValue').list_connected_pins():
        o = d.get_owning_node()
        if _first(o) == 'orboolean':
            for q in pins(o, IN):
                for r in q.list_connected_pins():
                    if pval(r.get_owning_node(), 'B') == '5':
                        return True
    return False
def widen(g, eq):
    if widened(eq):
        return False
    a_src = pin(eq, 'A').list_connected_pins()[0]
    outp = opin(eq, 'ReturnValue')
    dests = list(outp.list_connected_pins())
    x, y = node_xy(eq)
    e5 = op(g, 'Equal(==)', a_src, None, x, y + 150, '5')
    e6 = op(g, 'Equal(==)', a_src, None, x, y + 300, '6')
    for d in dests:
        outp.break_single_pin_link(d)
    o1 = bool_or(g, outp, e5, x + 240, y + 80)
    o2 = bool_or(g, o1, e6, x + 420, y + 160)
    for d in dests:
        link(o2, None, d, None)
    return True
def wbp_widgets(wbp):
    W = {}
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = _as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w
    return W
COMMON_PROPS = ['visibility', 'render_opacity', 'render_transform', 'render_transform_pivot', 'clipping']
CLASS_PROPS = {'Image': ['brush', 'color_and_opacity'],
               'TextBlock': ['text', 'font', 'color_and_opacity', 'justification', 'shadow_offset', 'shadow_color_and_opacity',
                             'auto_wrap_text', 'min_desired_width', 'text_overflow_policy'],
               'Button': ['widget_style', 'color_and_opacity', 'background_color', 'is_focusable', 'click_method', 'touch_method', 'press_method'],
               'CanvasPanel': [], 'SizeBox': ['width_override', 'height_override']}
SLOT_PROPS = ['layout_data', 'auto_size', 'z_order', 'padding', 'horizontal_alignment', 'vertical_alignment']
def copy_props(src, dst):
    miss = []
    for p in COMMON_PROPS + CLASS_PROPS.get(type(src).__name__, []):
        try:
            dst.set_editor_property(p, src.get_editor_property(p))
        except Exception:
            miss.append(p)
    ss, ds = src.get_editor_property('slot'), dst.get_editor_property('slot')
    if ss is not None and ds is not None:
        for p in SLOT_PROPS:
            try:
                ds.set_editor_property(p, ss.get_editor_property(p))
            except Exception:
                pass
    return miss
def add_widget(wbp, cls, name, parent, idx=-1):
    res = UMG.call_method('AddWidget', (wbp, cls, name, parent, idx))
    w = None
    try:
        w = _as_obj(res.get_editor_property('widget'))
    except Exception:
        w = _as_obj(res)
    if w is None or w.get_name() != name:
        w = wbp_widgets(wbp).get(name)
    if w is None:
        raise RuntimeError('AddWidget %s failed' % name)
    return w
def clone(wbp, src, rename, parent):
    nw = add_widget(wbp, type(src).static_class(), rename(src.get_name()), parent)
    miss = copy_props(src, nw)
    try:
        UMG.call_method('ToggleWidgetAsVariable', (wbp, nw, True))
    except Exception as ex:
        L('variable flag failed', nw.get_name(), ex)
    if isinstance(src, unreal.PanelWidget):
        for i in range(src.get_children_count()):
            clone(wbp, src.get_child_at(i), rename, nw)
    L('clone', src.get_name(), '->', nw.get_name(), 'not copied' if miss else '', miss if miss else '')
    return nw
def fit_icon(img, tex_name, box):
    # box = (centre x, centre y, w, h): the picture fills the box as far as it can without stretching
    tex = unreal.load_asset(HT + '/' + tex_name)
    br = img.get_editor_property('brush')
    br.set_editor_property('resource_object', tex)
    tw, th = tex.blueprint_get_size_x(), tex.blueprint_get_size_y()
    sc = min(box[2] / tw, box[3] / th)
    w, h = tw * sc, th * sc
    isz = br.get_editor_property('image_size')                # FDeprecateSlateVector2D: set its x / y, not a Vector2D
    isz.set_editor_property('x', w); isz.set_editor_property('y', h)
    br.set_editor_property('image_size', isz)
    img.set_editor_property('brush', br)
    sl = img.get_editor_property('slot')
    ld = sl.get_editor_property('layout_data')
    off = ld.get_editor_property('offsets')
    off.left, off.top, off.right, off.bottom = box[0] - w / 2, box[1] - h / 2, w, h
    ld.set_editor_property('offsets', off)
    sl.set_editor_property('layout_data', ld)
    return round(w, 1), round(h, 1)
def offsets(w):
    off = w.get_editor_property('slot').get_editor_property('layout_data').get_editor_property('offsets')
    return off.left, off.top, off.right, off.bottom
def set_text(w, s):
    w.set_editor_property('text', unreal.Text(s))

# ---------------- training: check ----------------
def check_train():
    out = {}
    bp = unreal.load_asset(HOME_MGR); cdo = cdo_of(bp)
    out['mgr_len'] = {v: len(cdo.get_editor_property(v)) for v, _, _ in EX_ARRAYS}
    out['mgr_56'] = {v: [str(x)[-30:] for x in list(cdo.get_editor_property(v))[5:7]] for v, _, _ in EX_ARRAYS}
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    acts = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
            if a.get_class().get_name() == 'BP_HomeManager_C'] if world and world.get_name() == 'L_Home' else []
    out['inst_len'] = {v: len(acts[0].get_editor_property(v)) for v, _, _ in EX_ARRAYS} if acts else 'L_Home not open'
    g = BT.get_graph(bp, 'HandleMotion')
    out['rules'] = [pval(n, 'B') for n in BT.find_nodes(g, '') if 'Equal Exactly' in title(n)]
    out['split'] = {}
    for path, gnames in SPLIT_GRAPHS.items():
        b2 = unreal.load_asset(path)
        out['split'][path.split('/')[-1]] = [[gg.get_name(), widened(n)] for gg, n in split_sites(b2, gnames)]
    hud = unreal.load_asset(HUDW); W = wbp_widgets(hud)
    out['hud_banners'] = sorted(k for k in W if k.startswith('BannerEx') and k[8:].isdigit())
    ma = [n for n in BT.find_nodes(BT.get_graph(hud, 'EventGraph'), '') if type(n).__name__ == 'K2Node_MakeArray'
          and any('bannerex' in s for p in pins(n, IN) for s in src_titles(p))]
    out['hud_make_array'] = len([p for p in pins(ma[0], IN) if p.list_connected_pins()]) if ma else 'not found'
    out['hud_icons'] = len(cdo_of(hud).get_editor_property('ExIconsSq'))
    out['hud_banner_loop'] = [str(pin(n, 'LastIndex').get_pin_value()) for n in banner_loops(hud)]
    out['hud_name_fit'] = sum(1 for k in range(6) if isinstance(W.get('Row%dName' % k) and W['Row%dName' % k].get_parent(), unreal.ScaleBox))
    st = unreal.load_asset(SETUPW); W2 = wbp_widgets(st)
    out['setup_rows'] = sorted(k for k in W2 if k.startswith('Btn_Ex') and k[6:].isdigit())
    out['setup_addids'] = [int(x) for x in cdo_of(st).get_editor_property('AddIds')]
    out['setup_scroll_h'] = round(W2['ExScroll_Size'].get_editor_property('height_override'), 1) if 'ExScroll_Size' in W2 else None
    out['setup_clicks'] = sorted(title(n) for n in BT.find_nodes(BT.get_graph(st, 'EventGraph'), '')
                                 if isinstance(n, unreal.K2Node_ComponentBoundEvent) and ('Btn_Ex4' in title(n) or 'Btn_Ex5' in title(n)))
    out['done_icons'] = len(cdo_of(unreal.load_asset(DONEW)).get_editor_property('ExIconsSq'))
    sg = unreal.load_asset(HB + '/SG_Training')
    out['save_vars'] = var_names(sg) if sg else 'missing'
    new = (all(v == 7 for v in out['mgr_len'].values()) and 'sidelunge' in out['rules'] and 'crosscrunch' in out['rules']
           and all(all(w for _, w in v) and len(v) >= 1 for v in out['split'].values()) and len(out['split']['BP_HomeManager']) == 3
           and 'BannerEx6' in out['hud_banners'] and out['hud_make_array'] == 7 and out['hud_icons'] == 7 and out['hud_banner_loop'] == ['6'] and out['hud_name_fit'] == 6
           and 'Btn_Ex5' in out['setup_rows'] and out['setup_addids'] == ADD_IDS and len(out['setup_clicks']) == 6 and out['done_icons'] == 7
           and (out['inst_len'] == 'L_Home not open' or all(v == 7 for v in out['inst_len'].values())))
    out['state'] = 'new' if new else 'old'
    return out
CHECKS.append(('train', check_train))

# ---------------- training: manager ----------------
def step_home():
    bp = unreal.load_asset(HOME_MGR); cdo = cdo_of(bp)
    for var, kind, key in EX_ARRAYS:
        extend(cdo, var, kind, key)
    L('home arrays', {v: len(cdo.get_editor_property(v)) for v, _, _ in EX_ARRAYS})
    g = BT.get_graph(bp, 'HandleMotion')
    words = [pval(n, 'B') for n in BT.find_nodes(g, '') if 'Equal Exactly' in title(n)]
    if 'sidelunge' in words:
        L('home HandleMotion rules already there')
    else:
        lw = [n for n in BT.find_nodes(g, '') if 'Equal Exactly' in title(n) and pval(n, 'B') == 'lunge']
        if len(lw) != 1:
            raise RuntimeError('lunge rule found %d times' % len(lw))
        andn = opin(lw[0], 'ReturnValue').list_connected_pins()[0].get_owning_node()
        br = [q.get_owning_node() for q in opin(andn, 'ReturnValue').list_connected_pins() if _first(q.get_owning_node()) == 'branch'][0]
        en = entry(g)
        motion, dirp = pin(en, 'Motion', True), pin(en, 'Dir', True)
        ep = pin(br, 'else', True)
        nxt = list(ep.list_connected_pins())
        for q in nxt:
            ep.break_single_pin_link(q)
        x, y = node_xy(br)
        prev = ep
        for k, (word, kind) in enumerate((('sidelunge', 5), ('crosscrunch', 6))):
            xx, yy = x + 900 + k * 900, y + 900
            se = str_is(g, motion, word, xx, yy + 220)
            ke = op(g, 'Equal(==)', gout(cget(g, 'CurKind', xx, yy + 360)), None, xx + 200, yy + 360, str(kind))
            an = bool_and(g, se, ke, xx + 400, yy + 280)
            b = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), xx + 600, yy)
            link(prev, None, b, 'execute'); link(an, None, b, 'Condition')
            ar = node(g, 'CallFunction|AddRep', xx + 860, yy - 160)
            link(b, 'then', ar, 'execute'); link(dirp, None, ar, 'Dir')
            prev = pin(b, 'else', True)
        for q in nxt:
            link(prev, None, q, None)
        L('home HandleMotion rules sidelunge / crosscrunch in')
    n_new = sum(1 for gg, n in split_sites(bp, SPLIT_GRAPHS[HOME_MGR]) if widen(gg, n))
    L('home split sites widened', n_new)
    finish_bp(bp, HOME_MGR, ['HandleMotion'] + SPLIT_GRAPHS[HOME_MGR] + ['EventGraph'])

# ---------------- training: HUD ----------------
def banner_loops(wbp):
    # the Refresh For Loop whose index picks from Banners (it showed banners 0 .. LastIndex)
    g = BT.get_graph(wbp, 'Refresh')
    out = []
    for n in BT.find_nodes(g, ''):
        if not title(n).startswith('For Loop'):
            continue
        idx = [p for p in pins(n, OUT) if str(p.get_pin_name()) == 'Index']
        if idx and any(any('getbanners' in t for t in src_titles(pin(q.get_owning_node(), 'Array')))
                       for q in idx[0].list_connected_pins() if title(q.get_owning_node()).startswith('Get (a copy)')):
            out.append(n)
    return out
def step_hud():
    wbp = unreal.load_asset(HUDW); W = wbp_widgets(wbp)
    for k, src_k in ((5, 1), (6, 4)):
        name = 'BannerEx%d' % k
        if name in W:
            L('hud', name, 'already there (icon / text set again)')
        else:
            src = W['BannerEx%d' % src_k]
            clone(wbp, src, lambda s, a='Ex%d' % src_k, b='Ex%d' % k: s.replace(a, b), src.get_parent())
            W = wbp_widgets(wbp)
        ic = W['BannerEx%dIcon' % src_k]
        l0, t0, w0, h0 = offsets(ic)
        L('hud', name, 'icon', fit_icon(W[name + 'Icon'], NEW_EX[k]['icon'], (l0 + w0 / 2, t0 + h0 / 2, 90.0, 97.6)))
        set_text(W[name + 'Name'], NEW_EX[k]['name']); set_text(W[name + 'TagText'], NEW_EX[k]['tag'])
    BT.compile_blueprint(wbp)
    cdo = cdo_of(wbp)
    icons = list(cdo.get_editor_property('ExIconsSq'))[:5] + [unreal.load_asset(HT + '/' + NEW_EX[i]['sq']) for i in (5, 6)]
    cdo.set_editor_property('ExIconsSq', icons)
    refresh_types(wbp)
    g = BT.get_graph(wbp, 'EventGraph')
    ma = [n for n in BT.find_nodes(g, '') if type(n).__name__ == 'K2Node_MakeArray' and any('bannerex' in s for p in pins(n, IN) for s in src_titles(p))]
    if len(ma) != 1:
        raise RuntimeError('Banners Make Array found %d times' % len(ma))
    ma = ma[0]
    while len(pins(ma, IN)) < 7:
        BT.add_node_pin(ma)
    x, y = node_xy(ma)
    for k in (5, 6):
        pk = pin(ma, '[%d]' % k)
        if not pk.list_connected_pins():
            gb = get_self(g, 'BannerEx%d' % k, x - 300, y + 80 * k)
            link(pins(gb, OUT)[0], None, pk, None)
    n_new = sum(1 for gg, n in split_sites(wbp, SPLIT_GRAPHS[HUDW]) if widen(gg, n))
    L('hud split sites widened', n_new)
    bl = banner_loops(wbp)
    if len(bl) != 1:
        raise RuntimeError('banner For Loop found %d times' % len(bl))
    setv(bl[0], 'LastIndex', '6')                       # banners 0 .. 6 (was 0 .. 4: BannerEx5 / 6 never shown)
    L('hud banner loop LastIndex', pin(bl[0], 'LastIndex').get_pin_value())
    finish_bp(wbp, HUDW, ['EventGraph', 'Refresh'])

# ---------------- training: HUD order rows, long names ----------------
# Row<k>Name sits at x 130.3 (left) and Row<k>Count is right-aligned at x 390.6: "크로스 크런치" + "10회 × 2" needs ~305 of the 260.
# Both go into a HorizontalBox 130.3 .. 390.6 (Row<k>Line): count Auto on the right, the name in a ScaleBox (Row<k>NameFit,
# scale to fit, down only) in the Fill slot -> a name keeps its size when it fits and shrinks only as far as the count needs.
FIT_LEFT, FIT_TOP, FIT_RIGHT = 130.3, 13.8, 390.6      # the name's old place / the count's right edge (survey5)
COUNT_TOP = 14.4
NAME_LINE_H = 45.7       # one line of the 23.68 pt Noto Sans KR Bold name (31.6 px x 1.448): a name that fits stays exactly where it was
COUNT_GAP = 14.0
def step_hudfit():
    wbp = unreal.load_asset(HUDW); W = wbp_widgets(wbp)
    for k in range(6):
        nm, ct, row = W['Row%dName' % k], W['Row%dCount' % k], W['Row%d' % k]
        if isinstance(nm.get_parent(), unreal.ScaleBox):
            L('hudfit row', k, 'already wrapped (slots set again)')
        else:
            hb = add_widget(wbp, unreal.HorizontalBox.static_class(), 'Row%dLine' % k, row, row.get_child_index(nm))
            sb = add_widget(wbp, unreal.ScaleBox.static_class(), 'Row%dNameFit' % k, hb)
            UMG.call_method('MoveWidget', (wbp, nm, sb, -1))
            UMG.call_method('MoveWidget', (wbp, ct, hb, -1))
            W = wbp_widgets(wbp)
        nm, ct, hb, sb = W['Row%dName' % k], W['Row%dCount' % k], W['Row%dLine' % k], W['Row%dNameFit' % k]
        if nm.get_parent() != sb or ct.get_parent() != hb:
            raise RuntimeError('row %d: move failed (%s, %s)' % (k, nm.get_parent(), ct.get_parent()))
        l, t = FIT_LEFT, FIT_TOP
        ct_top = COUNT_TOP
        cs = hb.get_editor_property('slot')
        ld = cs.get_editor_property('layout_data'); off = ld.get_editor_property('offsets')
        off.left, off.top, off.right, off.bottom = l, t, FIT_RIGHT - FIT_LEFT, NAME_LINE_H
        ld.set_editor_property('offsets', off)
        ld.set_editor_property('anchors', unreal.Anchors(minimum=unreal.Vector2D(0, 0), maximum=unreal.Vector2D(0, 0)))
        ld.set_editor_property('alignment', unreal.Vector2D(0, 0))
        cs.set_editor_property('layout_data', ld); cs.set_editor_property('auto_size', False)
        sb.set_editor_property('stretch', unreal.Stretch.SCALE_TO_FIT)
        sb.set_editor_property('stretch_direction', unreal.StretchDirection.DOWN_ONLY)
        hs = sb.get_editor_property('slot')
        hs.set_editor_property('size', unreal.SlateChildSize(value=1.0, size_rule=unreal.SlateSizeRule.FILL))
        hs.set_editor_property('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_LEFT)
        hs.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_FILL)
        ns = nm.get_editor_property('slot')
        ns.set_editor_property('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_LEFT)
        ns.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)   # a shrunk name stays on the line
        rs = ct.get_editor_property('slot')
        rs.set_editor_property('size', unreal.SlateChildSize(value=1.0, size_rule=unreal.SlateSizeRule.AUTOMATIC))
        rs.set_editor_property('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_RIGHT)
        rs.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_TOP)
        rs.set_editor_property('padding', unreal.Margin(left=COUNT_GAP, top=round(ct_top - t, 2), right=0.0, bottom=0.0))
        L('hudfit row', k, 'line', (round(l, 1), round(t, 1), round(FIT_RIGHT - FIT_LEFT, 1)), 'count pad top', round(ct_top - t, 2))
    finish_bp(wbp, HUDW, ['EventGraph', 'Refresh'])

# ---------------- training: setup ----------------
def step_setup():
    # 12/15 오후: 사이드 런지 is out of the add list (train_no_sidelunge.py, HANDOFF 68). This step would put row 5 and
    # AddIds [0, 4, 2, 1, 5, 6] back, so it stops here; remove these two lines only if 사이드 런지 should come back
    raise RuntimeError('setup is retired (12/15): 사이드 런지 was taken out of the 훈련소 add list - see train_no_sidelunge.py')
    wbp = unreal.load_asset(SETUPW); W = wbp_widgets(wbp)
    l2, t2, w2, h2 = offsets(W['Ex2Icon'])
    box = (l2 + w2 / 2, t2 + h2 / 2, w2, h2)
    y3 = offsets(W['Btn_Ex3'])[1]
    for k, ex in ((4, 5), (5, 6)):
        name = 'Btn_Ex%d' % k
        if name in W:
            L('setup', name, 'already there (place / icon / text set again)'); nb = W[name]
        else:
            src = W['Btn_Ex3']
            nb = clone(wbp, src, lambda s, b='Ex%d' % k: s.replace('Ex3', b), src.get_parent())
        sl = nb.get_editor_property('slot'); ld = sl.get_editor_property('layout_data'); off = ld.get_editor_property('offsets')
        off.top = y3 + (k - 3) * ROW_STEP
        ld.set_editor_property('offsets', off); sl.set_editor_property('layout_data', ld)
        W = wbp_widgets(wbp)
        L('setup', name, 'y', round(off.top, 1), 'icon', fit_icon(W['Ex%dIcon' % k], NEW_EX[ex]['icon'], box))
        set_text(W['Ex%dName' % k], NEW_EX[ex]['name']); set_text(W['Ex%dCount' % k], NEW_EX[ex]['count'])
    sz = W['ExScroll_Size']
    want_h = SCROLL_H4 + 2 * ROW_STEP                    # the list was 4 rows tall (434.07); 2 more rows
    sz.set_editor_property('height_override', want_h)
    L('setup scroll height', round(want_h, 1))
    BT.compile_blueprint(wbp)
    cdo_of(wbp).set_editor_property('AddIds', ADD_IDS)
    refresh_types(wbp)
    g = BT.get_graph(wbp, 'EventGraph')
    ORANGE, WHITE = '(R=0.838,G=0.342,B=0.034,A=1.0)', '(R=1.0,G=1.0,B=1.0,A=1.0)'   # = build_setup2_logic.py ORANGE_LIN / WHITE_LIN
    def bound(k, dname):
        key = ('on' + dname + '(btn_ex%d)' % k).lower()
        return [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_ComponentBoundEvent) and key in title(n).replace(' ', '').lower()]
    # a run that stopped half way can leave an event with nothing after it (+ loose getters right of it): take those away
    for k in (4, 5):
        for dname in ('Clicked', 'Hovered', 'Unhovered'):
            for ev in bound(k, dname):
                if not pin(ev, 'then', True).list_connected_pins():
                    ex, ey = node_xy(ev)
                    BT.delete_node(ev)
                    loose = [n for n in BT.find_nodes(g, '') if node_xy(n)[0] >= ex - 1 and abs(node_xy(n)[1] - ey) < 400
                             and not any(q.list_connected_pins() for q in n.list_all_pins())]
                    for n in loose:
                        BT.delete_node(n)
                    L('setup', 'Btn_Ex%d' % k, dname, 'half-made handler removed with', len(loose), 'loose nodes')
    x0 = max(node_xy(n)[0] for n in BT.find_nodes(g, '')) + 600
    # the same chain build_setup2_logic.py made for rows 0 .. 3: click -> RoutineAdd(AddIds[k]) -> added: Refresh + SeenVersion +
    # PendingScrollEnd; hover / unhover -> the + orange / white
    for k in (4, 5):
        btn = 'Btn_Ex%d' % k
        y = (k - 4) * 900
        if bound(k, 'Clicked'):
            L('setup', btn, 'click handler already there')
        else:
            e = bind_event(wbp, g, btn, 'OnClicked', x0, y)
            gm = get_self(g, 'Mgr', x0 + 200, y + 160); gai = get_self(g, 'AddIds', x0 + 200, y + 280)
            idk = node(g, find_tid(g, 'Get(acopy)', 'Utilities|Array|Get(acopy)'), x0 + 400, y + 280)
            link(gai, 'AddIds', idk, 'Array'); setv(idk, 'Dimension 1', str(k))
            ca = call(g, 'RoutineAdd', 'BPHomeManager', x0 + 640, y)
            link(e, 'then', ca, 'execute'); link(gm, 'Mgr', ca, 'self'); link(opin(idk, 'Output'), None, ca, 'ExId')
            bb = branch(g, ca, 'then', opin(ca, 'Added'), x0 + 960, y)
            r4 = call(g, 'Refresh', 'CallFunction|Refresh', x0 + 1220, y); link(bb, 'then', r4, 'execute')
            gv4 = get_ext(g, 'RoutineVersion', opin(gm, 'Mgr'), x0 + 1400, y + 200, 'BPHomeManager')
            ss4 = set_self(g, 'SeenVersion', x0 + 1480, y); link(r4, 'then', ss4, 'execute'); link(gv4, 'RoutineVersion', ss4, 'SeenVersion')
            sp4 = set_self(g, 'PendingScrollEnd', x0 + 1740, y); link(ss4, 'then', sp4, 'execute'); setv(sp4, 'PendingScrollEnd', 'true')
            L('setup', btn, 'click handler in')
        for dname, col, dy in (('Hovered', ORANGE, 360), ('Unhovered', WHITE, 520)):
            if bound(k, dname):
                L('setup', btn, dname, 'handler already there'); continue
            e2 = bind_event(wbp, g, btn, 'On' + dname, x0, y + dy)
            pname = 'Ex%dPlus' % k
            gp = get_self(g, pname, x0 + 200, y + dy + 100)
            sc = node_try(g, 'SetBrushTintColor', x0 + 400, y + dy, opin(gp, pname), lambda n, gp=gp, pname=pname: link(gp, pname, n, 'self'))
            link(e2, 'then', sc, 'execute')
            cp = apin(sc, ['TintColor', 'InTintColor'])
            if not cp.set_pin_value('(SpecifiedColor=%s,ColorUseRule=UseColor_Specified)' % col):
                raise RuntimeError('set colour failed on ' + str(cp.get_pin_name()))
            L('setup', btn, dname, 'handler in')
    finish_bp(wbp, SETUPW, ['EventGraph'])

# ---------------- training: completion screen ----------------
def step_done():
    wbp = unreal.load_asset(DONEW)
    cdo = cdo_of(wbp)
    icons = list(cdo.get_editor_property('ExIconsSq'))[:5] + [unreal.load_asset(HT + '/' + NEW_EX[i]['sq']) for i in (5, 6)]
    cdo.set_editor_property('ExIconsSq', icons)
    n_new = sum(1 for gg, n in split_sites(wbp, SPLIT_GRAPHS[DONEW]) if widen(gg, n))
    L('done split sites widened', n_new)
    finish_bp(wbp, DONEW, ['Refresh', 'EventGraph'])

# ---------------- training: L_Home instance ----------------
def step_level():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None or world.get_name() != 'L_Home':
        raise RuntimeError('open L_Home first (now %s)' % (world.get_name() if world else None))
    acts = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
            if a.get_class().get_name() == 'BP_HomeManager_C']
    if len(acts) != 1:
        raise RuntimeError('HomeManager found %d times' % len(acts))
    a = acts[0]
    for var, kind, key in EX_ARRAYS:
        if len(a.get_editor_property(var)) != 7:
            extend(a, var, kind, key)
    L('level instance', {v: len(a.get_editor_property(v)) for v, _, _ in EX_ARRAYS})
    L('level saved', unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())

STEP_FN = {'check': step_check, 'tex': step_tex, 'arena': step_arena, 'gm': step_gm, 'subtitle': step_subtitle,
           'home': step_home, 'hud': step_hud, 'hudfit': step_hudfit, 'setup': step_setup, 'done': step_done, 'level': step_level}
for st in STEPS:
    try:
        L('step', st)
        STEP_FN[st]()
    except Exception as ex:
        R['err'].append('%s: %s\n%s' % (st, ex, traceback.format_exc()))
        L('ERROR in', st, ex)
        break
os.makedirs(OUTD, exist_ok=True)
with open(OUTD + ('check.json' if STEPS == ['check'] else 'build_' + '_'.join(STEPS) + '.json'), 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(R['err']))
