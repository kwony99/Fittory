# build_home_tab_game.py - home play panel tabs: 스토리 -> 게임 (gamepad icon) and the order 훈련소 · 게임 · 배틀 (2026-12-10 night, HANDOFF 52)
#   User 12/10 22:32 (+ the team's two home pictures, Docs/UI_Source/Home/mockups_v3/): "홈 화면에서 스토리라는 이름을 게임로 수정해야해.
#   아마 지금은 스토리, 훈련소 순서로 버튼이 있을텐데 훈련소, 게임 순으로 버튼의 순서도 바꿔줘."
# Only the tab row of WBP_Home changes. The widget / variable names stay (Btn_TabStory, TabStoryOn ... = now the 게임 tab), so the
# graph, SetTab(Index) and every "StartTab 1 = 훈련소 tab" caller keep working: Index 0 = 게임, 1 = 훈련소 as before.
#   - Btn_TabTraining takes the first place (mockup x 960..1184), Btn_TabStory the second (1184..1400); their On / Off groups and
#     backgrounds get the new widths
#   - icon + text x inside each tab measured on the team pictures (mockup px x 1920/1672, same way as spec_home2.py place() / vtext()):
#     dumbbell ink x 1004, 훈련소 ink x 1065 / gamepad box (1238.5, 238.5)-(1287, 272), 게임 ink x 1301; y and font sizes unchanged
#   - T_UI_Icon_Gamepad (white mask with holes, Docs/UI_Source/Home/tools/gamepad_icon.py) replaces T_UI_Icon_Book in both looks,
#     tints kept (dark on the orange On tab, white on the navy Off tab)
# Steps (P = {'steps': [...]}) - each can run again: 'tex', 'widget', 'check'
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_home_tab_game.py',encoding='utf-8').read(), {'P': {'steps': ['tex','widget','check']}})
# Log 'CLAUDE| HTG'.
import unreal, json, os, traceback

ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
WBP = '/Game/_Jelly/Home/UI/WBP_Home'
TEXD = '/Game/_Jelly/Home/UI/Textures'
PAD_PNG = ROOT + 'Docs/UI_Source/Home/textures_v3/T_UI_Icon_Gamepad.png'
PAD = TEXD + '/T_UI_Icon_Gamepad'
S = 1920.0 / 1672.0
PANEL_X = 940.0                       # PlayPanel left edge in the mockup
TAB_Y = 221.0
TAB_TRAIN = (960.0, 1184.0)           # first place now
TAB_GAME = (1184.0, 1400.0)           # second place
GAME_TEXT = '게임'
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps'])}


def L(*a):
    unreal.log('CLAUDE| HTG ' + ' '.join(str(x) for x in a))


def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v


def widgets(wbp):
    W = {}
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w
    return W


def V2S(x, y):
    v = unreal.DeprecateSlateVector2D()
    try:
        v.set_editor_property('x', float(x)); v.set_editor_property('y', float(y))
    except Exception:
        v.import_text('(X=%f,Y=%f)' % (float(x), float(y)))
    return v


def get_rect(w):
    o = w.get_editor_property('slot').get_editor_property('layout_data').get_editor_property('offsets')
    return [o.left, o.top, o.right, o.bottom]


def set_rect(w, x=None, y=None, wd=None, ht=None):
    s = w.get_editor_property('slot')
    ld = s.get_editor_property('layout_data')
    o = ld.get_editor_property('offsets')
    r = [o.left, o.top, o.right, o.bottom]
    for i, v in enumerate((x, y, wd, ht)):
        if v is not None:
            r[i] = float(v)
    ld.set_editor_property('offsets', unreal.Margin(r[0], r[1], r[2], r[3]))
    s.set_editor_property('layout_data', ld)


def step_tex():
    task = unreal.AssetImportTask()
    task.set_editor_property('filename', PAD_PNG)
    task.set_editor_property('destination_path', TEXD)
    task.set_editor_property('destination_name', 'T_UI_Icon_Gamepad')
    task.set_editor_property('replace_existing', True)
    task.set_editor_property('automated', True)
    task.set_editor_property('save', False)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = unreal.load_asset(PAD)
    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property('never_stream', True)
    tex.set_editor_property('srgb', True)
    RES['tex'] = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
    L('tex', RES['tex'], 'saved', EAL.save_asset(PAD, only_if_is_dirty=False))


def step_widget():
    wbp = unreal.load_asset(WBP)
    W = widgets(wbp)
    need = ['Btn_TabStory', 'Btn_TabTraining', 'TabStoryOn', 'TabStoryOff', 'TabTrainOn', 'TabTrainOff', 'TabStoryOnBg', 'TabStoryOffBg',
            'TabTrainOnBg', 'TabTrainOffBg', 'TabStoryOnIcon', 'TabStoryOffIcon', 'TabTrainOnIcon', 'TabTrainOffIcon',
            'TabStoryOnText', 'TabStoryOffText', 'TabTrainOnText', 'TabTrainOffText']
    miss = [n for n in need if n not in W]
    if miss:
        raise RuntimeError('WBP_Home is missing ' + ', '.join(miss))
    tx, tw = (TAB_TRAIN[0] - PANEL_X) * S, (TAB_TRAIN[1] - TAB_TRAIN[0]) * S
    gx, gw = (TAB_GAME[0] - PANEL_X) * S, (TAB_GAME[1] - TAB_GAME[0]) * S
    before = {'Btn_TabTraining': get_rect(W['Btn_TabTraining']), 'Btn_TabStory': get_rect(W['Btn_TabStory'])}
    # 1) the two tab buttons change places (y and height stay)
    set_rect(W['Btn_TabTraining'], x=tx, wd=tw)
    set_rect(W['Btn_TabStory'], x=gx, wd=gw)
    for n in ('TabTrainOn', 'TabTrainOff', 'TabTrainOnBg', 'TabTrainOffBg'):
        set_rect(W[n], wd=tw)
    for n in ('TabStoryOn', 'TabStoryOff', 'TabStoryOnBg', 'TabStoryOffBg'):
        set_rect(W[n], wd=gw)
    # 2) 훈련소 tab content (icon x from the texture's own ink, see spec_home2.place(); size and y unchanged)
    set_rect(W['TabTrainOnIcon'], x=(1004 - TAB_TRAIN[0]) * S - 3 * (get_rect(W['TabTrainOnIcon'])[2] / 54.0))
    set_rect(W['TabTrainOffIcon'], x=(1004 - TAB_TRAIN[0]) * S - 2 * (get_rect(W['TabTrainOffIcon'])[2] / 54.0))
    set_rect(W['TabTrainOnText'], x=(1065 - TAB_TRAIN[0]) * S)
    set_rect(W['TabTrainOffText'], x=(1065 - TAB_TRAIN[0]) * S)
    # 3) 게임 tab: gamepad icon (both looks, tints kept) + text
    pad = unreal.load_asset(PAD)
    if pad is None:
        raise RuntimeError('no ' + PAD + ' - run the tex step first')
    pw, ph = (1287.0 - 1238.5) * S, (272.0 - 238.5) * S
    for n in ('TabStoryOnIcon', 'TabStoryOffIcon'):
        b = W[n].get_editor_property('brush')
        b.set_editor_property('resource_object', pad)
        b.set_editor_property('image_size', V2S(pw, ph))
        W[n].set_editor_property('brush', b)
        set_rect(W[n], x=(1238.5 - TAB_GAME[0]) * S, y=(238.5 - TAB_Y) * S, wd=pw, ht=ph)
    for n in ('TabStoryOnText', 'TabStoryOffText'):
        W[n].set_editor_property('text', GAME_TEXT)
        set_rect(W[n], x=(1301 - TAB_GAME[0]) * S)
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
    st = str(wbp.get_editor_property('status')).split('.')[-1].split(':')[0]
    RES['widget'] = {'before': before, 'status': st}
    L('widget', st, 'saved', EAL.save_asset(WBP, only_if_is_dirty=False))


def bname(b):
    try:
        r = b.get_editor_property('resource_object')
        s = b.get_editor_property('image_size')
        t = b.get_editor_property('tint_color').get_editor_property('specified_color')
        return '%s %.1fx%.1f tint(%.2f,%.2f,%.2f)' % (r.get_name() if r else None, s.get_editor_property('x'), s.get_editor_property('y'), t.r, t.g, t.b)
    except Exception as ex:
        return 'n/a %s' % ex


def step_check():
    wbp = unreal.load_asset(WBP)
    W = widgets(wbp)
    out = {}
    for n in ('Btn_TabTraining', 'Btn_TabStory', 'Btn_TabBattle', 'TabTrainOn', 'TabTrainOnBg', 'TabStoryOn', 'TabStoryOnBg',
              'TabTrainOnIcon', 'TabTrainOffIcon', 'TabTrainOnText', 'TabTrainOffText', 'TabStoryOnIcon', 'TabStoryOffIcon',
              'TabStoryOnText', 'TabStoryOffText'):
        d = {'rect': [round(v, 2) for v in get_rect(W[n])]}
        c = W[n].get_class().get_name()
        if c == 'TextBlock':
            d['text'] = str(W[n].get_editor_property('text'))
        if c == 'Image':
            d['brush'] = bname(W[n].get_editor_property('brush'))
        out[n] = d
    out['story_left'] = [n for n, w in W.items() if w.get_class().get_name() == 'TextBlock' and '스토리' in str(w.get_editor_property('text'))]
    out['status'] = str(wbp.get_editor_property('status')).split('.')[-1].split(':')[0]
    RES['check'] = out
    L('check', json.dumps(out, ensure_ascii=False))


STEPS = {'tex': step_tex, 'widget': step_widget, 'check': step_check}
try:
    for s in P['steps']:
        L('step', s)
        STEPS[s]()
    L('done', json.dumps(RES, ensure_ascii=False, default=str)[:3000])
except Exception as ex:
    L('FAILED', ex, traceback.format_exc())
