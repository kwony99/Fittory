# wake_graph_helpers.py - the graph builder shared by build_wake_widget.py and build_wake_gm.py (2026-12-13, HANDOFF 61)
# Not run on its own: a builder does (after bp_build_helpers.py)
#   exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/wake_graph_helpers.py', encoding='utf-8').read(), globals())
#   GB(graph, x, y).at(start_node, 'then') = a cursor along an exec chain: .call / .setvar / .branch / .seq / .vis / .opacity,
#   pure values .v (exact variable getter) / .add .sub .mul .div / .lt .le .gt .ge .eq .ne / .and_ .or_ .not_ / .clampf ...
#   Obj('/Game/...Asset.Asset') = an object literal for a pin; TID = node type ids probed in UE 5.8 (widget_probe)
import unreal, json
from editor_toolset.toolsets.blueprint import BlueprintTools as BT


def events_of(g):
    # custom events by name (the CustomFunctionName property cannot be read from Python here: the node title is the name)
    out = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_CustomEvent):
            out[str(n.get_node_title()).split('\n')[0].strip()] = n
    return out



def graph_errors(bp, names):
    errs = []
    for gname in names:
        try:
            gg = BT.get_graph(bp, gname)
        except Exception:
            continue
        if gg is None:
            continue
        for n in BT.find_nodes(gg, ''):
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append('%s/%s: %s' % (gname, str(n.get_node_title()).split('\n')[0], em))
    return errs



# =================== graph builder ===================
TID = {'branch': 'Utilities|FlowControl|Branch', 'seq': 'Utilities|FlowControl|Sequence', 'delay': 'Utilities|FlowControl|Delay',
       'clampf': 'Math|Float|Clamp(Float)', 'clampi': 'Math|Integer|Clamp(Integer)', 'floor': 'Math|Float|Floor',
       'tofloat': 'Math|Conversions|ToFloat(Integer)', 'selectf': 'Math|Float|SelectFloat', 'sin': 'Math|Trig|Sin(Radians)',
       'secs': 'Math|Timespan|GetTotalSeconds', 'aget': 'Utilities|Array|Get(acopy)', 'mkarr': 'Utilities|Array|MakeArray',
       'snd2d': 'Audio|PlaySound2D', 'gameui': 'Input|SetInputModeGameAndUI', 'gameonly': 'Input|SetInputModeGameOnly',
       'cursor': 'Class|PlayerController|SetShowMouseCursor', 'mp_play': 'Media|MediaPlayer|Play', 'mp_pause': 'Media|MediaPlayer|Pause',
       'mp_rewind': 'Media|MediaPlayer|Rewind', 'mp_close': 'Media|MediaPlayer|Close', 'mp_time': 'Media|MediaPlayer|GetTime',
       'mp_playing': 'Media|MediaPlayer|IsPlaying', 'mp_open': 'Media|MediaPlayer|OpenSource',
       'bind_end': 'Media|MediaPlayer|BindEventtoOnEndReached', 'unbind_end': 'Media|MediaPlayer|UnbindallEventsfromOnEndReached',
       'setpos': 'Layout|CanvasSlot|SetPosition', 'canvasslot': 'Slot|SlotasCanvasSlot', 'opacity': 'Widget|SetRenderOpacity',
       'scale': 'Widget|Transform|SetRenderScale', 'vis': 'Widget|SetVisibility', 'actorof': 'Actor|GetActorOfClass',
       'create': 'UserInterface|CreateWidget', 'viewport': 'UserInterface|Viewport|AddtoViewport', 'remove': 'Widget|RemovefromParent',
       'fmt': 'Utilities|Text|FormatText', 'owner': 'Widget|GetOwningPlayer', 'and': 'Math|Boolean|ANDBoolean',
       'or': 'Math|Boolean|ORBoolean', 'not': 'Math|Boolean|NOTBoolean', 'mkv2': 'Math|Vector2D|MakeVector2D',
       'ev_tick': 'AddEvent|UserInterface|EventTick', 'ev_destruct': 'AddEvent|UserInterface|EventDestruct',
       'ev_construct': 'AddEvent|UserInterface|EventConstruct', 'length': 'Utilities|Array|Length'}
HTI, HID, COL, VISI = 'HitTestInvisible', 'Hidden', 'Collapsed', 'Visible'


class Obj:
    def __init__(self, path):
        self.path = path


def lit(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, float):
        return '%.5f' % v
    return str(v)


def tid_or(g, tid, filt, must):
    ids = {str(t) for t in BT.find_node_types(g, filt, [])}
    if tid in ids:
        return tid
    cand = sorted([t for t in ids if must in t], key=len)
    if not cand:
        raise RuntimeError('no node type %s (%s); got %s' % (tid, filt, sorted(ids)[:12]))
    return cand[0]


def set_obj_pin(n, pname, path):
    unreal.load_object(None, path)
    p = pin(n, pname); p.set_pin_value(path)
    if path.split('.')[-1] not in str(p.get_pin_value()):
        raise RuntimeError('object pin %s empty (%s)' % (pname, p.get_pin_value()))


_VT = {}


def var_tid(g, kind, var):
    # exact getter / setter of a member variable: 'BlendA' must not give GetBlendAlpha (bp_build_helpers matches substrings)
    key = (g.get_path_name(), kind, var)
    if key not in _VT:
        ids = [str(t) for t in BT.find_node_types(g, kind + var, [])]
        cand = sorted([t for t in ids if t.startswith('Variables|') and t.split('|')[-1] == kind + var], key=len)
        if not cand:
            raise RuntimeError('no %s node for %s; got %s' % (kind, var, ids[:10]))
        _VT[key] = cand[0]
    return _VT[key]


def vget(g, var, x, y):
    return pin(node(g, var_tid(g, 'Get', var), x, y), var, True)


def vset(g, var, x, y):
    return node(g, var_tid(g, 'Set', var), x, y)


class GB:
    def __init__(self, g, x=0, y=0):
        self.g, self.x, self.y, self.k, self.cur = g, x, y, 0, None

    def fork(self, n, p, dy=650):
        b = GB(self.g, self.x, self.y + dy)
        b.cur = (n, p)
        return b

    def at(self, n, p='then'):
        self.cur = (n, p)
        return self

    def _pxy(self):
        self.k += 1
        return self.x - 260 + (self.k % 4) * 130, self.y + 170 + (self.k // 4 % 6) * 70

    def _exy(self):
        self.x += 300
        return self.x, self.y

    def mk(self, tid, ex=False):
        x, y = self._exy() if ex else self._pxy()
        return node(self.g, tid, x, y)

    def _out(self):
        a, ap = self.cur
        if isinstance(ap, unreal.BlueprintGraphPin):
            return ap
        try:
            return pin(a, ap, True)
        except RuntimeError:
            if ap == 'then':
                return exec_pin(a, True)
            raise

    def go(self, n, outp='then'):
        pa = self._out()
        pb = exec_pin(n)
        if not pa.try_create_connection(pb):
            raise RuntimeError('exec link failed %s -> %s' % (pa.get_owning_node().get_node_title(), n.get_node_title()))
        self.cur = (n, outp)
        return n

    def join(self, other_b):
        # the other builder's cursor also goes into this one's next node: returns a helper to call after go()
        return other_b._out()

    def arg(self, n, k, val):
        if val is None:
            return
        if isinstance(val, unreal.BlueprintGraphPin):
            link(val, None, n, k)
        elif isinstance(val, Obj):
            set_obj_pin(n, k, val.path)
        else:
            setv(n, k, lit(val))

    def call(self, tid, target=None, outp='then', **args):
        n = self.mk(tid, True)
        self.go(n, outp)
        if target is not None:
            link(target, None, n, 'self')
        for k, v in args.items():
            self.arg(n, k, v)
        return n

    def setvar(self, var, val):
        x, y = self._exy()
        n = vset(self.g, var, x, y)
        self.go(n)
        self.arg(n, var, val)
        return n

    def branch(self, cond):
        n = self.mk(TID['branch'], True)
        self.go(n, 'then')
        link(cond, None, n, 'Condition')
        return n

    def seq(self, k):
        n = self.mk(TID['seq'], True)
        self.go(n, 'then_0')
        for _ in range(10):
            if len(pins(n, OUT)) >= k:
                break
            BT.add_node_pin(n)
        return n

    def vis(self, wpin, v):
        return self.call(TID['vis'], target=wpin, InVisibility=v)

    def opacity(self, wpin, v):
        return self.call(TID['opacity'], target=wpin, InOpacity=v)

    # ---- pure values
    def v(self, var):
        x, y = self._pxy()
        return vget(self.g, var, x, y)

    def bin(self, sym, a, b):
        x, y = self._pxy()
        if isinstance(b, unreal.BlueprintGraphPin):
            return op(self.g, sym, a, b, x, y)
        return op(self.g, sym, a, None, x, y, bval=lit(b))

    def add(self, a, b): return self.bin('Add', a, b)
    def sub(self, a, b): return self.bin('Subtract', a, b)
    def mul(self, a, b): return self.bin('Multiply', a, b)
    def div(self, a, b): return self.bin('Divide', a, b)
    def lt(self, a, b): return self.bin('Less(<)', a, b)
    def le(self, a, b): return self.bin('LessEqual(<=)', a, b)
    def gt(self, a, b): return self.bin('Greater(>)', a, b)
    def ge(self, a, b): return self.bin('GreaterEqual(>=)', a, b)
    def eq(self, a, b): return self.bin('Equal(==)', a, b)
    def ne(self, a, b): return self.bin('NotEqual(!=)', a, b)

    def _bool2(self, kind, ps):
        out = ps[0]
        for p in ps[1:]:
            n = self.mk(TID[kind]); link(out, None, n, 'A'); link(p, None, n, 'B'); out = opin(n, 'ReturnValue')
        return out

    def and_(self, *ps): return self._bool2('and', ps)
    def or_(self, *ps): return self._bool2('or', ps)

    def not_(self, p):
        n = self.mk(TID['not']); link(p, None, n, 'A'); return opin(n, 'ReturnValue')

    def clampf(self, p, lo, hi):
        n = self.mk(TID['clampf']); self.arg(n, 'Value', p); self.arg(n, 'Min', lo); self.arg(n, 'Max', hi); return opin(n, 'ReturnValue')

    def clampi(self, p, lo, hi):
        n = self.mk(TID['clampi']); self.arg(n, 'Value', p); self.arg(n, 'Min', lo); self.arg(n, 'Max', hi); return opin(n, 'ReturnValue')

    def floor(self, p):
        n = self.mk(TID['floor']); link(p, None, n, 'A'); return opin(n, 'ReturnValue')

    def tofloat(self, p):
        n = self.mk(TID['tofloat']); link(p, None, n, 'InInt'); return opin(n, 'ReturnValue')

    def selectf(self, a, b, cond):
        n = self.mk(TID['selectf']); self.arg(n, 'A', a); self.arg(n, 'B', b); link(cond, None, n, 'bPickA'); return opin(n, 'ReturnValue')

    def sin(self, p):
        n = self.mk(TID['sin']); link(p, None, n, 'A'); return opin(n, 'ReturnValue')

    def aget(self, var, idx):
        x, y = self._pxy()
        gv = vget(self.g, var, x, y)
        n = self.mk(TID['aget'])
        link(gv, None, n, 'Array')
        self.arg(n, 'Dimension 1', idx)
        return opin(n, 'Output')

    def secs(self, mp_pin):
        t = self.mk(TID['mp_time'])
        if has_exec(t):
            raise RuntimeError('MediaPlayer GetTime is not pure here')
        link(mp_pin, None, t, 'self')
        n = self.mk(TID['secs']); link(opin(t, 'ReturnValue'), None, n, 'A'); return opin(n, 'ReturnValue')

    def playing(self, mp_pin):
        t = self.mk(TID['mp_playing'])
        if has_exec(t):
            raise RuntimeError('MediaPlayer IsPlaying is not pure here')
        link(mp_pin, None, t, 'self')
        return opin(t, 'ReturnValue')

    def ext(self, var, obj_pin, tag):
        x, y = self._pxy()
        n = get_ext(self.g, var, obj_pin, x, y, tag)
        return pin(n, disp(var), True)

    def v2(self, xp, yp):
        n = self.mk(TID['mkv2'])
        self.arg(n, 'X', xp); self.arg(n, 'Y', yp)
        return opin(n, 'ReturnValue')

    def fmt(self, f, *args):
        n = self.mk(TID['fmt']); setv(n, 'Format', f)
        for k, a in enumerate(args):
            link(a, None, n, str(k))
        return opin(n, 'Result')

    def slotpos(self, wpin, vec):
        cs = self.mk(TID['canvasslot']); link(wpin, None, cs, 'Widget')
        return self.call(TID['setpos'], target=opin(cs, 'ReturnValue'), InPosition=vec)


def selfcall_tid(g, name):
    ids = [str(t) for t in BT.find_node_types(g, name, [])]
    cand = sorted([t for t in ids if t.startswith('CallFunction|') and t.split('|')[-1].replace(' ', '') == name], key=len)
    if not cand:
        raise RuntimeError('no call node for %s; got %s' % (name, ids[:10]))
    return cand[0]


def ensure_override(g, key, name_part):
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_Event) and not isinstance(n, unreal.K2Node_CustomEvent) and \
                name_part.lower() in str(n.get_node_title()).replace(' ', '').lower():
            return n
    return node(g, TID[key], 0, 0)


def clear_event_body(ev):
    k = 0
    for n in owned_nodes(ev):
        try:
            BT.delete_node(n); k += 1
        except Exception:
            pass
    return k


