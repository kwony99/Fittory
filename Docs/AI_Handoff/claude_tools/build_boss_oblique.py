# build_boss_oblique.py - the boss lane change goes back to the oblique crunch (12/08 evening, HANDOFF.md 43)
#   User 12/08 19:17: cross crunch is recognised well, the side lunge is not -> the boss laser dodge (and the move to the
#   middle lane for the part) goes back to the oblique (/jelly/stretch +-1) like before 12/07. The cross crunch punch stays.
#   The side lunge stays in the training camp (exercise 5) and in Python.
# Editor Python, not during Play (L_MainStage may be open, it is never saved):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_boss_oblique.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Steps:
#   'check'    read only: boss Switch 'stretch' case / the sidelunge Branch, laser card + first laser line, CardIconFor rules
#              (word -> texture) -> Saved/ClaudeSurvey/bossmoves/oblique_check.json, state old / new
#   'gm'       BP_GameManager: boss Switch 'stretch' case -> the Get OSC Message Integer -> BossStretch(Dir) again;
#              Branch(== 'sidelunge') True no longer goes there (side lunge ignored in the boss; its False -> crosscrunch stays)
#   'arena'    BP_BossArena StartLaser: card '오블리크로 피하기' (the 12/02 text), first laser line TIP_LASER (2.5 s, still first time only)
#   'subtitle' WBP_Subtitle.CardIconFor: the '사이드 런지' and '가운데 줄로 이동' rules come out (their Select + Contains nodes deleted),
#              so the laser card / '가운데 줄로 이동' get the old oblique icons again; '크로스 크런치' stays first
# Uses the helpers of build_boss_moves.py (loaded with no steps). Log 'CLAUDE| BOB'
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
NS = {'P': {'steps': []}}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_boss_moves.py', encoding='utf-8').read(), NS)
P = globals().get('P') or {'steps': ['check']}
STEPS = P.get('steps', ['check'])
OUTF = ROOT + 'Saved/ClaudeSurvey/bossmoves/oblique_' + '_'.join(STEPS) + '.json'
RES = {'log': [], 'err': []}
LASER_CARD = '오블리크로 피하기'
TIP_LASER = '레이저다! 무릎을 들고 같은 쪽 팔꿈치로 콩! 오블리크로 피해!'
OLD_TIP = NS['TIP_LASER']                 # '레이저다! 옆으로 크게 내딛어 앉아서 피해!' (12/07)
DROP_WORDS = ['사이드 런지', '가운데 줄로 이동']
BT, pin, pval, _first, src_titles = NS['BT'], NS['pin'], NS['pval'], NS['_first'], NS['src_titles']


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| BOB ' + s)


def icon_rules(gf):
    # [(word, texture)] from the Return node inwards (Select Option 1 = texture when the word is in the name)
    rs = [n for n in BT.find_nodes(gf, '') if isinstance(n, unreal.K2Node_FunctionResult)][0]
    out, n = [], [q.get_owning_node() for q in pin(rs, 'Icon').list_connected_pins()]
    n = n[0] if n else None
    while n is not None and type(n).__name__ == 'K2Node_Select' and len(out) < 30:
        c = [q.get_owning_node() for q in pin(n, 'Index').list_connected_pins()]
        out.append((pval(c[0], 'Substring') if c else '?', pval(n, 'Option 1').split('.')[-1], n, c[0] if c else None))
        nx = [q.get_owning_node() for q in pin(n, 'Option 0').list_connected_pins()]
        n = nx[0] if nx else None
    return out


def gm_parts():
    bp = unreal.load_asset(NS['GM']); g = BT.get_graph(bp, 'EventGraph')
    sw = NS['boss_switch'](g)
    getint = [n for n in NS['owned_nodes'](sw) if _first(n) == 'getoscmessageintegeratindex' and
              'bossstretch' in [_first(q.get_owning_node()) for q in NS['exec_pin'](n, True).list_connected_pins()]]
    sl = [n for n in NS['owned_nodes'](sw) if _first(n) == 'branch' and
          any(pval(c, 'B') == 'sidelunge' for c in [q.get_owning_node() for q in pin(n, 'Condition').list_connected_pins()])]
    return bp, g, sw, getint, sl


def step_check():
    out = {}
    bp, g, sw, getint, sl = gm_parts()
    out['stretch_case'] = src_titles(pin(sw, 'stretch', True))
    out['getint_found'] = len(getint)
    out['sidelunge_branch_then'] = src_titles(pin(sl[0], 'then', True)) if sl else 'no branch'
    ab = unreal.load_asset(NS['ARENA']); ag = BT.get_graph(ab, 'EventGraph')
    nodes = NS['owned_nodes'](NS['custom_event'](ag, 'StartLaser'))
    out['laser_card'] = [pval(n, 'ActionName')[-30:] for n in nodes if _first(n) == 'showactioncard']
    out['laser_says'] = [pval(n, 'Line') for n in nodes if _first(n) == 'say']
    wb = unreal.load_asset(NS['SUB']); gf = BT.get_graph(wb, 'CardIconFor')
    out['icon_rules'] = [(w, t) for w, t, _, _ in icon_rules(gf)]
    words = [w for w, _ in out['icon_rules']]
    new = (out['stretch_case'] == ['getoscmessageintegeratindex'] and out['sidelunge_branch_then'] == []
           and any(LASER_CARD in c for c in out['laser_card']) and TIP_LASER in out['laser_says']
           and OLD_TIP not in out['laser_says'] and not any(w in words for w in DROP_WORDS) and words[:1] == ['크로스 크런치'])
    out['state'] = 'new' if new else 'old'
    RES['check'] = out
    L('check', json.dumps(out, ensure_ascii=False))


def step_gm():
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running')
    bp, g, sw, getint, sl = gm_parts()
    if len(getint) != 1 or len(sl) != 1:
        raise RuntimeError('getint %d / sidelunge branch %d' % (len(getint), len(sl)))
    gi, b = getint[0], sl[0]
    st = pin(sw, 'stretch', True)
    if not st.list_connected_pins():
        NS['link'](sw, 'stretch', gi, 'execute')
        L('gm stretch case -> getint -> BossStretch')
    tp = pin(b, 'then', True)
    for q in list(tp.list_connected_pins()):
        tp.break_single_pin_link(q)
        L('gm sidelunge branch True unlinked')
    NS['finish_bp'](bp, NS['GM'], ['EventGraph'])


def step_arena():
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running')
    bp = unreal.load_asset(NS['ARENA']); g = BT.get_graph(bp, 'EventGraph')
    nodes = NS['owned_nodes'](NS['custom_event'](g, 'StartLaser'))
    cards = [n for n in nodes if _first(n) == 'showactioncard']
    if not cards:
        raise RuntimeError('laser card not found')
    for c in cards:
        if not pin(c, 'ActionName').set_pin_value(LASER_CARD) or LASER_CARD not in pval(c, 'ActionName'):
            raise RuntimeError('laser card text not set')
    tips = [n for n in nodes if _first(n) == 'say' and pval(n, 'Line') in (OLD_TIP, TIP_LASER)]
    if len(tips) != 1:
        raise RuntimeError('first laser Say found %d times' % len(tips))
    NS['setv'](tips[0], 'Line', TIP_LASER)
    if pval(tips[0], 'Line') != TIP_LASER:
        raise RuntimeError('tip line not set')
    L('arena card', LASER_CARD, 'tip', TIP_LASER)
    NS['finish_bp'](bp, NS['ARENA'], ['EventGraph'])


def step_subtitle():
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running')
    wb = unreal.load_asset(NS['SUB']); gf = BT.get_graph(wb, 'CardIconFor')
    rules = icon_rules(gf)
    words = [r[0] for r in rules]
    if not any(w in words for w in DROP_WORDS):
        L('subtitle rules already out', words)
        return
    if words[0] != '크로스 크런치' or words[1:3] != DROP_WORDS:
        raise RuntimeError('unexpected rule order %s' % words[:4])
    keep, d1, d2 = rules[0][2], rules[1], rules[2]
    tail = [q for q in pin(d2[2], 'Option 0').list_connected_pins()]
    if len(tail) != 1:
        raise RuntimeError('old rules head not found')
    head = tail[0]
    o0 = pin(keep, 'Option 0')
    for q in list(o0.list_connected_pins()):
        o0.break_single_pin_link(q)
    pin(d2[2], 'Option 0').break_single_pin_link(head)
    if not head.try_create_connection(o0):
        raise RuntimeError('could not link the old rules behind 크로스 크런치')
    for _, _, sel, con in (d1, d2):
        BT.delete_node(sel)
        if con is not None:
            BT.delete_node(con)
    L('subtitle rules now', [(w, t) for w, t, _, _ in icon_rules(gf)])
    NS['finish_bp'](wb, NS['SUB'], ['CardIconFor', 'EventGraph'])


STEP_FN = {'check': step_check, 'gm': step_gm, 'arena': step_arena, 'subtitle': step_subtitle}
for st in STEPS:
    try:
        L('step', st)
        STEP_FN[st]()
    except Exception as ex:
        RES['err'].append('%s: %s %s' % (st, ex, traceback.format_exc()[-800:]))
        L('ERROR in', st, ex)
        break
os.makedirs(os.path.dirname(OUTF), exist_ok=True)
json.dump(RES, open(OUTF, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(RES['err']))
