# build_warmup_card.py - hip-circle (waist roll) warm-up card (2026-11-23, HANDOFF 17)
# Pictures: Docs/UI_Source/WarmupCard/T_UI_Warmup_Hip_Circle_Tile.png (1254x1254) / _Tile_Long.png (1201x1310)
#           (made with Docs/UI_Source/WarmupCard/tools, same look as the UI team cards)
# Editor Python, NOT during Play. Steps P['steps'] (each can run again):
#   'tex'   : import both PNGs -> /Game/_Jelly/UI/Textures/Tutorial/T_UI_Warmup_Hip_Circle_Tile(_Long)
#             (UserInterface2D = TC_EDITOR_ICON, UI group, no mips, sRGB - like T_UI_Squat_Tile)
#   'tile1' : WBP_MainStageStart Tile1 Brush.Image  T_UI_Warmup_Arm_Rotation_Tile -> T_UI_Warmup_Hip_Circle_Tile (size 150x150 kept)
#   'warm'  : BP_Player EventGraph
#             StartWarmup : ... BunnyRef.PlayIdle -> self.PlayIdle (K2Node_CallFunction_232) -> NEW ShowActionCard
#                           [Target <- SubtitleWidget, Title "태엽 감기!", ActionName "허리 돌리기 5회", Picture T_UI_Warmup_Hip_Circle_Tile_Long]
#             AddWarmup   : Branch(WindGauge >= WindMax) True -> Set IsWarmingUp false (K2Node_VariableSet_88)
#                           -> NEW HideActionCard [Target <- SubtitleWidget]  (card off at once)
#                           -> (old) ShowLine "태엽 완충! 이제 출발하자!" (K2Node_CallFunction_170)
#             (first try used ShowResult(Success): its HideActionCard comes 0.8 s later, but the first main stage trigger
#              Trig_01_Steam is only 279 units = 0.93 s from the start -> it could hide the first challenge card. 'warm' swaps it.)
#             Old nodes are checked by name, title and wires first; nothing changes if one does not match.
#   'save'  : compile BP_Player + WBP_MainStageStart, ErrorMsg of every node -> save the 2 textures, WBP_MainStageStart, BP_Player
#   'check' : read only: textures, Tile1 brush, the new nodes and their wires/values
# Run (all): py P={'steps':['tex','tile1','warm','save','check']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_warmup_card.py',encoding='utf-8').read())
# Log 'CLAUDE| WCARD'. Compiling BP_Player marks the open level as changed -> do not save the level for this.
import unreal, json, traceback
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['check'])
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, _BlueprintCache

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
SRC = ROOT + 'Docs/UI_Source/WarmupCard/'
TEXDIR = '/Game/_Jelly/UI/Textures/Tutorial'
TEX_TILE, TEX_LONG = 'T_UI_Warmup_Hip_Circle_Tile', 'T_UI_Warmup_Hip_Circle_Tile_Long'
WBP = '/Game/_Jelly/UI/WBP_MainStageStart'
TILE1 = WBP + '.WBP_MainStageStart:WidgetTree.Tile1'
PLAYER = '/Game/_Jelly/Blueprints/BP_Player'
CARD_TITLE, CARD_NAME = u'태엽 감기!', u'허리 돌리기 5회'
EAL = unreal.EditorAssetLibrary
IN, OUT = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT
MADE = []


def L(*a):
    unreal.log('CLAUDE| WCARD ' + ' '.join(str(x) for x in a))


def IP(x, y):
    return unreal.IntPoint(int(x), int(y))


def norm(s):
    return str(s).replace(' ', '').lower()


def is_exec(p):
    return 'exec' in str(p.get_pin_type_display_string()).lower()


def pins(n, d):
    return [p for p in n.list_all_pins() if p.get_pin_direction() == d]


def pin(n, name, out=False):
    for p in pins(n, OUT if out else IN):
        if str(p.get_pin_name()) == name:
            return p
    raise RuntimeError('pin %s (%s) not on %s; have %s' % (name, 'out' if out else 'in', n.get_node_title(),
                       [str(p.get_pin_name()) for p in pins(n, OUT if out else IN)]))


def exec_pin(n, out=False):
    for p in pins(n, OUT if out else IN):
        if is_exec(p):
            return p
    raise RuntimeError('no exec pin on ' + str(n.get_node_title()))


def dpin(n):
    for p in pins(n, OUT):
        if not is_exec(p):
            return p
    raise RuntimeError('no data out on ' + str(n.get_node_title()))


def link(pa, pb):
    if not pa.try_create_connection(pb):
        raise RuntimeError('link failed %s.%s -> %s.%s' % (pa.get_owning_node().get_node_title(), pa.get_pin_name(),
                                                           pb.get_owning_node().get_node_title(), pb.get_pin_name()))


def EX(a, b):
    # an exec output keeps one wire: connecting a new one drops the old one
    link(exec_pin(a, True), exec_pin(b))
    return b


def nxt(n):
    return [c.get_owning_node().get_name() for c in exec_pin(n, True).list_connected_pins()]


def node(g, tid, x, y):
    n = BT.create_node(g, tid, IP(x, y))
    if n is None:
        raise RuntimeError('could not create node ' + tid)
    MADE.append(n)
    return n


def other_node(g, name, x, y):
    # call of a WBP_Subtitle event: type id Class|WBPSubtitle|<name>, else search
    try:
        return node(g, 'Class|WBPSubtitle|' + name, x, y)
    except RuntimeError:
        ids = [str(t) for t in BT.find_node_types(g, name, [])]
        cand = sorted([t for t in ids if 'WBPSubtitle' in t and t.endswith('|' + name)], key=len)
        if not cand:
            raise RuntimeError('no node type for %s; got %s' % (name, ids[:15]))
        return node(g, cand[0], x, y)


def getter(g, var, x, y):
    try:
        return dpin(node(g, 'Variables|Default|Get' + var, x, y))
    except RuntimeError:
        ids = [str(t) for t in BT.find_node_types(g, 'Get' + var, [])]
        cand = sorted([t for t in ids if t.startswith('Variables|') and t.endswith('|Get' + var)], key=len)
        if not cand:
            raise RuntimeError('no getter for %s; got %s' % (var, ids[:12]))
        return dpin(node(g, cand[0], x, y))


def setv(n, name, value):
    p = pin(n, name)
    if not p.set_pin_value(str(value)):
        raise RuntimeError('set failed %s.%s = %s' % (n.get_node_title(), name, value))
    return p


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


def tex_path(name):
    return TEXDIR + '/' + name + '.' + name


def warm_nodes(g):
    N = {n.get_name(): n for n in BT.find_nodes(g, '')}
    sac = [n for n in N.values() if norm(n.get_node_title()) == norm('ShowActionCard') and
           any(c.get_owning_node().get_name() == 'K2Node_CallFunction_232' for c in exec_pin(n).list_connected_pins())]
    sr = [n for n in N.values() if norm(n.get_node_title()) in (norm('ShowResult'), norm('HideActionCard')) and
          any(c.get_owning_node().get_name() == 'K2Node_VariableSet_88' for c in exec_pin(n).list_connected_pins())]
    return N, sac, sr


def describe(n):
    d = {'name': n.get_name(), 'title': str(n.get_node_title())}
    for p in pins(n, IN):
        if is_exec(p):
            d['exec_from'] = [c.get_owning_node().get_name() for c in p.list_connected_pins()]
        else:
            src = [str(c.get_owning_node().get_node_title()) for c in p.list_connected_pins()]
            d[str(p.get_pin_name())] = src if src else str(p.get_pin_value())
    try:
        d['exec_to'] = nxt(n)
    except Exception:
        pass
    return d


try:
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running - stop Play first')
    # ================= textures =================
    if 'tex' in P['steps']:
        AT = unreal.AssetToolsHelpers.get_asset_tools()
        for name in (TEX_TILE, TEX_LONG):
            t = unreal.AssetImportTask()
            t.filename = SRC + name + '.png'; t.destination_path = TEXDIR; t.destination_name = name
            t.automated = True; t.save = False; t.replace_existing = True
            AT.import_asset_tasks([t])
            tex = unreal.load_asset(TEXDIR + '/' + name)
            if tex is None:
                raise RuntimeError('import failed ' + name)
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property('srgb', True)
            L('tex', name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
    # ================= start screen Tile1 =================
    if 'tile1' in P['steps']:
        tex = unreal.load_asset(TEXDIR + '/' + TEX_TILE)
        img = unreal.find_object(None, TILE1)
        if img is None or tex is None:
            raise RuntimeError('Tile1 or texture missing %s %s' % (img, tex))
        br = img.get_editor_property('brush')
        old = br.get_editor_property('resource_object')
        L('tile1 before', old.get_name() if old else None, br.get_editor_property('image_size'))
        if old is None or old.get_name() not in ('T_UI_Warmup_Arm_Rotation_Tile', TEX_TILE):
            raise RuntimeError('Tile1 shows %s, expected the arm rotation tile' % old)
        img.modify()
        br.set_editor_property('resource_object', tex)
        img.set_editor_property('brush', br)
        wbp = unreal.load_asset(WBP)
        unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
        br2 = unreal.find_object(None, TILE1).get_editor_property('brush')
        L('tile1 after', br2.get_editor_property('resource_object').get_name(), br2.get_editor_property('image_size'))
    # ================= warm-up card in BP_Player =================
    if 'warm' in P['steps']:
        bp = unreal.load_asset(PLAYER)
        g = BT.get_graph(bp, 'EventGraph')
        N, sac_done, sr_done = warm_nodes(g)

        def need(name, title):
            n = N.get('K2Node_' + name)
            if n is None or norm(n.get_node_title()) != norm(title):
                raise RuntimeError('warm check: %s is %s, expected %s' % (name, None if n is None else n.get_node_title(), title))
            return n
        idle = need('CallFunction_232', 'Play Idle')
        setw = need('VariableSet_88', 'Set IsWarmingUp')
        line = need('CallFunction_170', 'Show Line')
        long_tex = unreal.load_object(None, tex_path(TEX_LONG))
        if long_tex is None:
            raise RuntimeError('texture missing - run tex first')
        # StartWarmup -> ShowActionCard
        if sac_done:
            L('warm: ShowActionCard already there', sac_done[0].get_name())
        else:
            if nxt(idle):
                raise RuntimeError('warm check: PlayIdle (232) already goes to %s' % nxt(idle))
            p = idle.get_node_pos()
            sac = other_node(g, 'ShowActionCard', p.x + 320, p.y)
            link(getter(g, 'SubtitleWidget', p.x + 80, p.y + 180), pin(sac, 'self'))
            setv(sac, 'Title', CARD_TITLE)
            setv(sac, 'ActionName', CARD_NAME)
            setv(sac, 'Picture', tex_path(TEX_LONG))
            EX(idle, sac)
            L('warm: added', describe(sac))
        # AddWarmup -> HideActionCard before "태엽 완충" (replaces an earlier ShowResult(Success) if it is there)
        cur = sr_done[0] if sr_done else None
        if cur is not None and norm(cur.get_node_title()) == norm('HideActionCard'):
            L('warm: HideActionCard already there', cur.get_name())
        else:
            if cur is not None:
                if nxt(cur) != [line.get_name()]:
                    raise RuntimeError('warm check: ShowResult goes to %s, expected %s' % (nxt(cur), line.get_name()))
                p = cur.get_node_pos()
                old_get = [c.get_owning_node() for c in pin(cur, 'self').list_connected_pins()]
            else:
                if nxt(setw) != [line.get_name()]:
                    raise RuntimeError('warm check: Set IsWarmingUp (88) goes to %s, expected %s' % (nxt(setw), line.get_name()))
                p = setw.get_node_pos(); q = line.get_node_pos()
                line.set_node_pos(IP(q.x + 300, q.y))
                p = unreal.IntPoint(p.x + 260, p.y)
                old_get = []
            hide = other_node(g, 'HideActionCard', p.x, p.y)
            link(getter(g, 'SubtitleWidget', p.x - 200, p.y + 200), pin(hide, 'self'))
            EX(setw, hide)
            EX(hide, line)
            if cur is not None:
                BT.delete_node(cur)
                for gn in old_get:
                    if norm(gn.get_node_title()) == norm('Get SubtitleWidget') and not dpin(gn).list_connected_pins():
                        BT.delete_node(gn)
                L('warm: ShowResult replaced')
            L('warm: added', describe(hide))
        BT.compile_blueprint(bp)
        _BlueprintCache.invalidate(bp)
    # ================= compile + errors + save =================
    if 'save' in P['steps']:
        res = {}
        for path, graphs in ((PLAYER, ['EventGraph']), (WBP, ['EventGraph'])):
            bp = unreal.load_asset(path)
            unreal.BlueprintEditorLibrary.compile_blueprint(bp)
            total, errs = node_errors(bp, graphs)
            res[path.split('/')[-1]] = (str(bp.get_editor_property('status')), total, errs)
        L('compile', res)
        if any(v[2] for v in res.values()):
            raise RuntimeError('node errors - not saved')
        for path in (TEXDIR + '/' + TEX_TILE, TEXDIR + '/' + TEX_LONG, WBP, PLAYER):
            L('saved', path.split('/')[-1], EAL.save_asset(path, only_if_is_dirty=False))
    # ================= read only check =================
    if 'check' in P['steps']:
        for name in (TEX_TILE, TEX_LONG):
            t = unreal.load_asset(TEXDIR + '/' + name)
            L('check tex', name, None if t is None else (t.blueprint_get_size_x(), t.blueprint_get_size_y(),
              str(t.get_editor_property('compression_settings')), str(t.get_editor_property('lod_group')),
              str(t.get_editor_property('mip_gen_settings'))))
        img = unreal.find_object(None, TILE1)
        br = img.get_editor_property('brush')
        L('check tile1', br.get_editor_property('resource_object').get_name(), br.get_editor_property('image_size'))
        bp = unreal.load_asset(PLAYER)
        g = BT.get_graph(bp, 'EventGraph')
        N, sac_done, sr_done = warm_nodes(g)
        L('check ShowActionCard', [describe(n) for n in sac_done])
        L('check end of warm-up', [describe(n) for n in sr_done])
        L('check status', str(bp.get_editor_property('status')))
    L('DONE', P['steps'])
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
    for n in MADE:
        try:
            BT.delete_node(n)
        except Exception:
            pass
    if MADE:
        L('ERR cleanup: deleted %d new nodes' % len(MADE))
