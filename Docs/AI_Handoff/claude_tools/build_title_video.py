# build_title_video.py - the title background becomes a looping video + new 시작하기 / 종료하기 (2026-12-10 night, HANDOFF 51)
#   User 12/10 21:50: "타이틀 배경으로 나오는 UI를 영상으로 뽑았대. 이걸 넣고 가운데에 사진과 똑같은 버튼의 UI를 직접 뽑아서 넣어줬으면
#   좋겠어. 타이틀 배경 영상을 루프로 한거라 끊기기 않고 반복만 시켜면 될듯 해. 나머지 타이틀 UI는 제목과 밑에 부제는 그대로 두고
#   밑에 버튼들의 디자인만 보내준 사진과 같게 만들어줘"
# Movie file: Content/Movies/TitleLoop.mp4 = the team's Fittory_Title_Idle_Loop.mp4 (8 s, 1920x1080 30 fps H.264, no sound)
#   joined 4 times without re-encoding (32 s): WmfMedia holds ~0.1 s at every wrap, so the wrap comes every 32 s, not every 8 s
#   (ffmpeg -f concat -safe 0 -i list.txt -c copy -movflags +faststart TitleLoop.mp4, list.txt = 4 lines file '<8 s mp4>')
# Pictures: Docs/UI_Source/Title/video/ (title_video_prep.py -> textures/T_TitleV_* + title_video_layout.json)
# Steps (P = {'steps': [...]}) - each can run again:
#   'media'  /Game/_Jelly/Title/Video/ MS_TitleLoop (File Media Source ./Movies/TitleLoop.mp4) + MP_TitleLoop (Media Player,
#            play on open, loop) + MT_TitleLoop (Media Texture of MP_TitleLoop, clear colour see-through so the first picture
#            under it shows until the video has its first frame)
#   'tex'    textures/T_TitleV_*.png -> /Game/_Jelly/Title/Textures (UI settings as build_title.py)
#   'widget' WBP_Title: SceneBoard > BG = T_TitleV_VideoFirst (the video's first picture) + new Video (Image, MT_TitleLoop,
#            1920x1080, right above BG); the 26 Live* effect images of 49-8 go (the video moves by itself now);
#            StartButton / ExitButton = the new pictures, size + place from title_video_layout.json (normal / hovered = normal a bit
#            brighter / pressed = pressed picture). Logo (with its light sweep), Banner and the corners stay as they are.
#   'graph'  WBP_Title: variable TitlePlayer (Media Player); Event Construct ▷ Set TitlePlayer (MP_TitleLoop) ▷ Set Looping (true)
#            ▷ Open Source (MS_TitleLoop);  Event Destruct ▷ Close (TitlePlayer)   (the title is removed when 시작하기 is pressed)
#   'corners' (12/10 22:32, user: "모서리 틀 4개는 팀 사진처럼 숨기자") CornerTL / TR / BL / BR = Collapsed (the team picture has none);
#            'widget' does it too. Back: HIDE_CORNERS = False and run 'corners'
#   'check'  read only
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_title_video.py',encoding='utf-8').read(), {'P': {'steps': ['media','tex','widget','graph','check']}})
# Log 'CLAUDE| TTV'.
import unreal, json, os, traceback

ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
SRC = ROOT + 'Docs/UI_Source/Title/video/'
DIR = '/Game/_Jelly/Title'
VDIR = DIR + '/Video'
TEXD = DIR + '/Textures'
WBP = DIR + '/WBP_Title'
MS = VDIR + '/MS_TitleLoop'
MP = VDIR + '/MP_TitleLoop'
MT = VDIR + '/MT_TitleLoop'
MOVIE_FILE = './Movies/TitleLoop.mp4'
HOVER_TINT = (1.12, 1.10, 1.06, 1.0)
HIDE_CORNERS = True
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps'])}
AT = unreal.AssetToolsHelpers.get_asset_tools()


def L(*a):
    unreal.log('CLAUDE| TTV ' + ' '.join(str(x) for x in a))


def load(path):
    return unreal.load_asset(path) if EAL.does_asset_exist(path) else None


def title(n):
    return str(n.get_node_title()).split('\n')[0]


def make(path, cls, factory):
    a = load(path)
    if a is not None:
        return a, False
    d, name = path.rsplit('/', 1)
    a = AT.create_asset(name, d, cls, factory)
    if a is None:
        raise RuntimeError('could not make ' + path)
    return a, True


def pval(n, name):
    try:
        return str(pin(n, name).get_pin_value())
    except Exception as ex:
        return 'n/a %s' % ex


# ---------------- media ----------------
def step_media():
    ms, new_ms = make(MS, unreal.FileMediaSource, unreal.FileMediaSourceFactoryNew())
    ms.set_file_path(MOVIE_FILE)
    mp, new_mp = make(MP, unreal.MediaPlayer, unreal.MediaPlayerFactoryNew())
    mp.set_editor_property('play_on_open', True)
    mp.set_editor_property('loop', True)
    mt, new_mt = make(MT, unreal.MediaTexture, unreal.MediaTextureFactoryNew())
    mt.set_editor_property('media_player', mp)
    for k, v in (('auto_clear', True), ('clear_color', unreal.LinearColor(0, 0, 0, 0))):
        try:
            mt.set_editor_property(k, v)
        except Exception as ex:
            L('media texture', k, ex)
    for a in (ms, mp, mt):
        EAL.save_loaded_asset(a, False)
    RES['media'] = [str(ms.get_editor_property('file_path')), mp.get_editor_property('play_on_open'), mp.get_editor_property('loop')]
    L('media', 'source new' if new_ms else 'source kept', RES['media'], '| player new' if new_mp else '| player kept',
      '| texture new' if new_mt else '| texture kept')


# ---------------- textures ----------------
def step_tex():
    d = SRC + 'textures/'
    files = sorted(f for f in os.listdir(d) if f.startswith('T_TitleV_') and f.lower().endswith('.png'))
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        t.filename = d + f; t.destination_path = TEXD; t.destination_name = f[:-4]
        t.automated = True; t.save = False; t.replace_existing = True
        tasks.append(t)
    AT.import_asset_tasks(tasks)
    n = 0
    for f in files:
        path = TEXD + '/' + f[:-4]
        tex = unreal.load_asset(path)
        if tex is None:
            raise RuntimeError('missing after import ' + path)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property('never_stream', True)
        tex.set_editor_property('srgb', True)
        EAL.save_asset(path, only_if_is_dirty=False); n += 1
    RES['tex'] = n
    L('textures', n, '/', len(files), files)


# ---------------- widget ----------------
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v


def V2S(x, y):
    v = unreal.DeprecateSlateVector2D()
    try:
        v.set_editor_property('x', float(x)); v.set_editor_property('y', float(y))
    except Exception:
        v.import_text('(X=%f,Y=%f)' % (float(x), float(y)))
    return v


def scol(c):
    sc = unreal.SlateColor()
    sc.set_editor_property('specified_color', unreal.LinearColor(*c))
    return sc


def brush_of(res, size, tint=(1, 1, 1, 1)):
    if isinstance(res, str):
        res = unreal.load_asset(res if res.startswith('/') else TEXD + '/' + res)
    if res is None:
        raise RuntimeError('brush resource missing')
    b = unreal.SlateBrush()
    b.set_editor_property('resource_object', res)
    b.set_editor_property('image_size', V2S(size[0], size[1]))
    b.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE)
    b.set_editor_property('tint_color', scol(tint))
    return b


def anchor_data(off):
    ad = unreal.AnchorData()
    ad.set_editor_property('offsets', unreal.Margin(float(off[0]), float(off[1]), float(off[2]), float(off[3])))
    an = unreal.Anchors(); an.set_editor_property('minimum', unreal.Vector2D(0, 0)); an.set_editor_property('maximum', unreal.Vector2D(0, 0))
    ad.set_editor_property('anchors', an)
    ad.set_editor_property('alignment', unreal.Vector2D(0, 0))
    return ad


def widgets(wbp):
    W, order = {}, []
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w; order.append(w.get_name())
    return W, order


def step_widget():
    lay = json.load(open(SRC + 'title_video_layout.json', encoding='utf-8'))['items']
    wbp = load(WBP)
    W, order = widgets(wbp)
    for need in ('SceneBoard', 'BG', 'StartButton', 'ExitButton', 'Logo', 'Banner'):
        if need not in W:
            raise RuntimeError('WBP_Title has no ' + need + ' - is this the 49-8 title?')
    board, bg = W['SceneBoard'], W['BG']
    hti = unreal.SlateVisibility.HIT_TEST_INVISIBLE
    bg.set_editor_property('brush', brush_of(lay['VideoFirst']['tex'], lay['VideoFirst']['size']))
    # the 49-8 effect layers go: the video already has the moving drone, smoke, lights and the bunny
    gone = []
    for nm in order:
        if nm.startswith('Live') and nm in W:
            UMG.call_method('RemoveWidget', (wbp, W[nm])); gone.append(nm)
    W, order = widgets(wbp)
    if 'Video' not in W:
        kids = [board.get_child_at(i).get_name() for i in range(board.get_children_count())]
        idx = kids.index('BG') + 1
        info = UMG.call_method('AddWidget', (wbp, unreal.Image, 'Video', board, idx))
        W['Video'] = as_obj(info.get_editor_property('widget'))
    vid = W['Video']
    unreal.load_object(None, MT + '.MT_TitleLoop')
    vid.set_editor_property('brush', brush_of(MT, (1920, 1080)))
    vid.set_editor_property('visibility', hti)
    vid.get_editor_property('slot').set_editor_property('layout_data', bg.get_editor_property('slot').get_editor_property('layout_data'))
    for k in ('StartButton', 'ExitButton'):
        it = lay[k]; w, h = it['size']
        b = W[k]
        st = unreal.ButtonStyle()
        st.set_editor_property('normal', brush_of(it['normal'], (w, h)))
        st.set_editor_property('hovered', brush_of(it['normal'], (w, h), HOVER_TINT))
        st.set_editor_property('pressed', brush_of(it['pressed'], (w, h)))
        st.set_editor_property('disabled', brush_of(it['normal'], (w, h), (0.6, 0.6, 0.6, 1)))
        st.set_editor_property('normal_padding', unreal.Margin(0, 0, 0, 0)); st.set_editor_property('pressed_padding', unreal.Margin(0, 0, 0, 0))
        b.set_editor_property('widget_style', st)
        b.get_editor_property('slot').set_editor_property('layout_data', anchor_data((960 + it['x'] - w / 2, it['y'], w, h)))
    hide_corners(W)
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
    st = str(wbp.get_editor_property('status')).split('.')[-1].split(':')[0]
    RES['widget'] = {'removed': len(gone), 'status': st}
    L('widget', st, 'removed', len(gone), 'saved', EAL.save_asset(WBP, only_if_is_dirty=False))


def hide_corners(W):
    vis = unreal.SlateVisibility.COLLAPSED if HIDE_CORNERS else unreal.SlateVisibility.HIT_TEST_INVISIBLE
    done = []
    for k in ('CornerTL', 'CornerTR', 'CornerBL', 'CornerBR'):
        if k in W:
            W[k].set_editor_property('visibility', vis); done.append(k)
    return done


def step_corners():
    wbp = load(WBP)
    W, order = widgets(wbp)
    done = hide_corners(W)
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
    st = str(wbp.get_editor_property('status')).split('.')[-1].split(':')[0]
    RES['corners'] = {'hidden' if HIDE_CORNERS else 'shown': done, 'status': st}
    L('corners', done, st, 'saved', EAL.save_asset(WBP, only_if_is_dirty=False))


# ---------------- graph ----------------
def node_errors(bp):
    errs, total = [], 0
    for gr in [unreal.BlueprintEditorLibrary.find_event_graph(bp)]:
        for n in BT.find_nodes(gr, ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append('%s: %s' % (title(n), em[:140]))
    return total, errs


def step_graph():
    bp = load(WBP)
    g = unreal.BlueprintEditorLibrary.find_event_graph(bp)
    if any(title(n).replace(' ', '').lower() == 'opensource' for n in BT.find_nodes(g, '')):
        L('graph already built'); RES['graph'] = 'kept'; return
    ensure_var(bp, 'TitlePlayer', 'obj', unreal.MediaPlayer)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    ys = [node_xy(n)[1] for n in BT.find_nodes(g, '')] if 'node_xy' in globals() else []
    x, y = 0, (max(ys) + 400 if ys else 800)
    cons = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_Event) and 'Construct' in title(n) and 'Pre' not in title(n)]
    if cons:
        ec = cons[0]
        if pin(ec, 'then', True).list_connected_pins():
            raise RuntimeError('Event Construct is already used - look at it before adding the video')
        ec.set_node_pos(IP(x, y))
    else:
        ec = node(g, find_tid(g, 'EventConstruct', 'UserInterface|EventConstruct', ['Pre']), x, y)
    unreal.load_object(None, MP + '.MP_TitleLoop')
    sp = SET(g, ec, 'then', 'TitlePlayer', x + 300, y, lit=MP + '.MP_TitleLoop')
    if 'MP_TitleLoop' not in pval(sp, 'TitlePlayer'):
        raise RuntimeError('Set TitlePlayer did not take MP_TitleLoop: %s' % pval(sp, 'TitlePlayer'))
    sl = node(g, 'Media|MediaPlayer|SetLooping', x + 650, y)
    link(sp, 'then', sl, 'execute'); link(G(g, 'TitlePlayer', x + 480, y + 240), None, sl, 'self')
    setv(sl, 'Looping', 'true')
    unreal.load_object(None, MS + '.MS_TitleLoop')
    osn = node(g, 'Media|MediaPlayer|OpenSource', x + 1000, y)
    link(sl, 'then', osn, 'execute'); link(G(g, 'TitlePlayer', x + 830, y + 240), None, osn, 'self')
    setv(osn, 'MediaSource', MS + '.MS_TitleLoop')
    if 'MS_TitleLoop' not in pval(osn, 'MediaSource'):
        raise RuntimeError('Open Source did not take MS_TitleLoop: %s' % pval(osn, 'MediaSource'))
    des = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_Event) and 'Destruct' in title(n)]
    ed = des[0] if des else node(g, find_tid(g, 'EventDestruct', 'UserInterface|EventDestruct'), x, y + 500)
    if pin(ed, 'then', True).list_connected_pins():
        raise RuntimeError('Event Destruct is already used - look at it before adding Close')
    cl = node(g, 'Media|MediaPlayer|Close', x + 400, y + 500)
    link(ed, 'then', cl, 'execute'); link(G(g, 'TitlePlayer', x + 240, y + 740), None, cl, 'self')
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    total, errs = node_errors(bp)
    st = str(bp.get_editor_property('status')).split('.')[-1].split(':')[0]
    RES['graph'] = {'status': st, 'nodes': total, 'errors': errs}
    L('graph', st, 'nodes', total, 'errors', errs)
    if errs or st != 'BS_UP_TO_DATE':
        raise RuntimeError('WBP_Title has errors - not saved')
    L('graph saved', EAL.save_asset(WBP, only_if_is_dirty=False))


# ---------------- check ----------------
def bname(b):
    try:
        r = b.get_editor_property('resource_object')
        s = b.get_editor_property('image_size')
        return '%s %dx%d' % (r.get_name() if r else None, round(s.get_editor_property('x')), round(s.get_editor_property('y')))
    except Exception as ex:
        return 'n/a %s' % ex


def step_check():
    out = {}
    ms, mp, mt = load(MS), load(MP), load(MT)
    out['media'] = [str(ms.get_editor_property('file_path')) if ms else None,
                    [mp.get_editor_property('play_on_open'), mp.get_editor_property('loop')] if mp else None,
                    (mt.get_editor_property('media_player').get_name() if mt and mt.get_editor_property('media_player') else None)]
    out['movie_file'] = os.path.exists(ROOT + 'Content/Movies/TitleLoop.mp4')
    wbp = load(WBP)
    W, order = widgets(wbp)
    out['widgets'] = order
    out['live_left'] = [n for n in order if n.startswith('Live')]
    out['BG'] = bname(W['BG'].get_editor_property('brush'))
    out['Video'] = bname(W['Video'].get_editor_property('brush')) if 'Video' in W else None
    for k in ('StartButton', 'ExitButton'):
        stl = W[k].get_editor_property('widget_style')
        ofs = W[k].get_editor_property('slot').get_editor_property('layout_data').get_editor_property('offsets')
        out[k] = [bname(stl.get_editor_property('normal')), bname(stl.get_editor_property('pressed')),
                  [round(ofs.left, 1), round(ofs.top, 1), round(ofs.right, 1), round(ofs.bottom, 1)]]
    out['Logo'] = bname(W['Logo'].get_editor_property('brush'))
    out['Banner'] = bname(W['Banner'].get_editor_property('brush'))
    out['corners'] = {n: str(W[n].get_editor_property('visibility')).split('.')[-1].split(':')[0] for n in order if n.startswith('Corner')}
    g = unreal.BlueprintEditorLibrary.find_event_graph(wbp)
    out['graph'] = sorted(title(n) for n in BT.find_nodes(g, ''))
    out['status'] = str(wbp.get_editor_property('status')).split('.')[-1].split(':')[0]
    RES['check'] = out
    L('check', json.dumps(out, ensure_ascii=False))


STEPS = {'media': step_media, 'tex': step_tex, 'widget': step_widget, 'corners': step_corners, 'graph': step_graph, 'check': step_check}
try:
    for s in P['steps']:
        L('step', s)
        STEPS[s]()
    L('done', json.dumps(RES, ensure_ascii=False, default=str)[:3000])
except Exception as ex:
    L('FAILED', ex, traceback.format_exc())
