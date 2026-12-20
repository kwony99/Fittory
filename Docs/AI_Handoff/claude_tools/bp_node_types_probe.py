# bp_node_types_probe.py (was b44_types2.py) - which node type ids BlueprintTools.create_node can really make in BP_BossArena (2026-11-22, HANDOFF.md 14-21)
#  Lists class categories of other blueprints ('Class|BPBunny|...'), operators, trig, flow control, IsValid macro; makes one node of each and
#  writes its pins. Change the paths / names at the top to probe another blueprint.
#  Temporary nodes far below the BP_BossArena EventGraph (Y 90000+), deleted again. Not during Play.
#  Out: Saved/ClaudeSurvey/b44/types2.json   Log 'CLAUDE| B44T2'
#  Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/bp_node_types_probe.py',encoding='utf-8').read())
import unreal, json, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def L(*a):
    unreal.log('CLAUDE| B44T2 ' + ' '.join(str(x) for x in a))
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/b44/'
IN, OUT = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT
R = {'cat': {}, 'made': {}, 'err': [], 'sets': {}}
made = []
def IP(x, y):
    return unreal.IntPoint(int(x), int(y))
def pinfo(p):
    return [str(p.get_pin_name()), 'in' if p.get_pin_direction() == IN else 'out', str(p.get_pin_type_display_string())[:60], str(p.get_pin_value())[:50]]
def outp(n):
    for p in n.list_all_pins():
        if p.get_pin_direction() == OUT and 'exec' not in str(p.get_pin_type_display_string()).lower():
            return p
def pins_of(n):
    return {str(p.get_pin_name()): p for p in n.list_all_pins()}
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    bp = unreal.load_asset('/Game/_Jelly/Blueprints/BP_BossArena')
    g = BT.get_graph(bp, 'EventGraph')
    ed = unreal.BlueprintGraphEditor.get_graph_editor(g)
    R['n0'] = len(list(BT.find_nodes(g, '')))
    for f in ['BPBunny|', 'BPDrone|', 'BPPlayer|', 'WBPSubtitle|', 'WBPBossItem|', 'Utilities|FlowControl|', 'Math|Boolean|', 'Math|Trig|',
              'Math|Float|M', 'Math|Vector|Lerp', 'Math|Vector|Dist', 'Utilities|Operators|', 'Utilities|IsValid', 'Math|Integer|']:
        try:
            R['cat'][f] = [str(t) for t in BT.find_node_types(g, f, [])]
        except Exception as ex:
            R['cat'][f] = ['ERR ' + str(ex)[:200]]
    def mk(key, tid, x, y, ctx=None):
        e = {'tid': tid}
        n = None
        try:
            n = BT.create_node(g, tid, IP(x, y)); e['how'] = 'plain'
        except Exception as ex:
            e['plain_err'] = str(ex)[:120]
            if ctx is not None:
                try:
                    n = ed.create_node_from_name(tid, unreal.Vector2D(x, y), [ctx], None)
                    if isinstance(n, unreal.EdGraphNode):
                        n.set_node_pos(IP(x, y)); e['how'] = 'ctx'
                    else:
                        e['ctx_err'] = 'returned ' + str(n); n = None
                except Exception as ex2:
                    e['ctx_err'] = str(ex2)[:120]; n = None
        if n is not None:
            made.append(n)
            e['title'] = str(n.get_node_title())
            e['pins'] = [pinfo(p) for p in n.list_all_pins()]
            if ctx is not None:
                ps = pins_of(n)
                if 'self' in ps:
                    try:
                        e['link_self'] = ctx.try_create_connection(ps['self'])
                    except Exception as ex:
                        e['link_self'] = 'ERR ' + str(ex)[:80]
        R['made'][key] = e
        return n
    def first(cat, name):
        ids = [t for t in R['cat'].get(cat, []) if t.split('|')[-1].lower() == name.lower()]
        return sorted(ids, key=len)[0] if ids else None
    # getters for context
    gb = mk('GetBunny', 'Variables|Default|GetBunny', 0, 90000)
    gd = mk('GetDrone', 'Variables|Default|GetDrone', 0, 90300)
    gp = mk('GetPlayerRef', 'Variables|Default|GetPlayerRef', 0, 90600)
    gi = mk('GetItemWidget', 'Variables|Default|GetItemWidget', 0, 90900)
    y = 90000
    EXT = [('BPBunny|', ['Say', 'GetCurrentLane', 'GetSkeletalMesh', 'GetTargetY', 'PlayIdle', 'StepLane'], outp(gb)),
           ('BPDrone|', ['Talk', 'SetEyes', 'SetRotorBoost', 'SetEyeGlowNow', 'GetDefaultSceneRoot', 'GetHoverRoot'], outp(gd)),
           ('BPPlayer|', ['GetSubtitleWidget', 'GetIsDead', 'BossDamage'], outp(gp)),
           ('WBPBossItem|', ['ShowGot', 'UseItem'], outp(gi))]
    x = 1000
    SUBW = None
    for cat, names, ctxp in EXT:
        yy = 90000
        for nm in names:
            t = first(cat, nm)
            ctx_ids = []
            try:
                ctx_ids = [str(i) for i in BT.find_node_types(g, nm, [BT._pin_to_id(ctxp)])][:10]
            except Exception as ex:
                ctx_ids = ['ERR ' + str(ex)[:100]]
            R['made'][cat + nm + '#ctxids'] = ctx_ids
            n = None
            if t:
                n = mk(cat + nm, t, x, yy, ctxp); yy += 300
            if n is None:
                ct = sorted([i for i in ctx_ids if i.split('|')[-1].lower() == nm.lower()], key=len)
                if ct:
                    n = mk(cat + nm + '#viactx', ct[0], x + 400, yy, ctxp); yy += 300
            if nm == 'GetSubtitleWidget' and n is not None:
                SUBW = outp(n)
        x += 1000
    if SUBW is not None:
        yy = 90000
        for nm in ['ShowActionCard', 'StopTimeBar', 'StartTimeBar', 'ShowResult', 'SetHoldBar']:
            t = first('WBPSubtitle|', nm)
            ctx_ids = [str(i) for i in BT.find_node_types(g, nm, [BT._pin_to_id(SUBW)])][:10]
            R['made']['WBPSubtitle|' + nm + '#ctxids'] = ctx_ids
            n = None
            if t:
                n = mk('WBPSubtitle|' + nm, t, x, yy, SUBW); yy += 300
            if n is None:
                ct = sorted([i for i in ctx_ids if i.split('|')[-1].lower() == nm.lower()], key=len)
                if ct:
                    n = mk('WBPSubtitle|' + nm + '#viactx', ct[0], x + 400, yy, SUBW); yy += 300
            if n is not None and nm == 'ShowActionCard':
                ps = pins_of(n)
                for pn, val in [('Title', '부품 줍기!'), ('ActionName', '가운데 줄로 이동'), ('Picture', '/Game/_Jelly/UI/Textures/T_UI_Oblique_Tile_Long.T_UI_Oblique_Tile_Long')]:
                    if pn in ps:
                        R['sets']['ShowActionCard.' + pn] = [ps[pn].set_pin_value(val), pinfo(ps[pn])]
    # plain nodes: IsValid variants, flow control, booleans, trig, min, lerp, distance, int ops
    x += 1000
    yy = 90000
    want = []
    for t in R['cat'].get('Utilities|IsValid', []):
        if t == 'Utilities|IsValid':
            want.append(t)
    TRY = ['Utilities|FlowControl|Delay', 'Utilities|FlowControl|Sequence', 'Utilities|FlowControl|DoOnce']
    for cat in ['Math|Boolean|', 'Math|Trig|', 'Math|Float|M', 'Math|Vector|Lerp', 'Math|Vector|Dist']:
        for t in R['cat'].get(cat, []):
            low = t.lower()
            if any(k in low for k in ['orboolean', 'andboolean', 'notboolean', '|sin', '|cos', 'min(float)', 'max(float)', '|lerp(vector)', 'distance(vector)', '|vlerp', '|lerp']):
                TRY.append(t)
    for t in R['cat'].get('Utilities|Operators|', []):
        TRY.append(t)
    for t in R['cat'].get('Math|Integer|', []):
        if any(k in t.lower() for k in ['%', 'percent', 'modulo']):
            TRY.append(t)
    seen = set()
    for i, t in enumerate(want):
        mk('IsValid#%d' % i, t, x, yy); yy += 300
    for t in TRY:
        if t in seen:
            continue
        seen.add(t)
        mk(t, t, x + 500, yy); yy += 300
    # the IsValid macro directly from the macro table
    try:
        from editor_toolset.toolsets.blueprint import _BlueprintCache
        mac = _BlueprintCache.get_macros(g)
        R['macros'] = sorted(mac.keys())
    except Exception as ex:
        R['err'].append('macros ' + str(ex)[:120])
except Exception:
    R['err'].append(traceback.format_exc())
finally:
    k = 0
    for n in reversed(made):
        try:
            BT.delete_node(n); k += 1
        except Exception as ex:
            R['err'].append('delete ' + str(ex)[:100])
    try:
        R['deleted'] = k
        R['n1'] = len(list(BT.find_nodes(g, '')))
    except Exception:
        pass
    json.dump(R, open(OUTD + 'types2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L('done made', len(made), 'deleted', R.get('deleted'), 'n0', R.get('n0'), 'n1', R.get('n1'), 'err', len(R['err']))
