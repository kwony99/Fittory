# build_wake_voice.py - the sound member's voices in the bunny wake scene (2026-12-15, HANDOFF 67)
#   The scene's lines come from the sound member's recordings (Drive 01_스토리_튜토리얼 (태엽 감기 첫 만남)) instead of the
#   machine voices inside the teammate's clips 01 / 02 / 06 (and 05 = VO_BUNNY_WAKE_OneMore). The widget side is
#   build_wake_widget.py 'logic' (lines, voices, waits); this file does the assets and the GM.
# Steps (P = {'steps': [...]}), each can run again:
#   'check'  read only: source WAVs, voice assets, the GM's three clip-sound volume nodes -> Saved/ClaudeSurvey/wake/wake_voice.json
#   'home'   open L_Home when nothing is unsaved (the GM compile then leaves L_JellyRoom alone)
#   'import' Saved/SoundSource/VOICE/BUNNY/<name>.wav (made by wake_voice_prep.py) -> /Game/_Jelly/Sound/VOICE/BUNNY/<name>
#            (SC_Voice, volume 1.4, no loop): S2_03 S2_04 S3_01 S3_02 S4_01 S4_05 S4_06 replace the 11/30 takes in place,
#            S3_02_1 / _2 / _3 are new
#   'gm'     BP_GameManager StartWake: SetVolumeMultiplier of WakeSound01 / 02 / 06 1.2 -> 0 (the clip sounds still run, so the
#            players keep their clocks - HANDOFF 49-7 - but say nothing), compile, save
#   'verify' read only: volumes 0, GM / WBP_BunnyWake compile clean, WBP_BunnyWake uses the new voices and not WAKE_OneMore
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_wake_voice.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE_WKV' (no bar in the typed line)
import unreal, json, os, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/wake/'
SRC = ROOT + 'Saved/SoundSource/VOICE/BUNNY/'
VO = '/Game/_Jelly/Sound/VOICE/BUNNY'
SC_VOICE = '/Game/_Jelly/Sound/SC_Voice'
GM_PATH = '/Game/_Jelly/Blueprints/BP_GameManager'
WB_PATH = '/Game/_Jelly/Wake/WBP_BunnyWake'
HOME_MAPS = ['/Game/_Jelly/Maps/L_Home', '/Game/_Jelly/Home/L_Home']
VOICE_VOL = 1.4
NAMES = ['VO_BUNNY_S2_03', 'VO_BUNNY_S2_04', 'VO_BUNNY_S3_01', 'VO_BUNNY_S3_02', 'VO_BUNNY_S4_01', 'VO_BUNNY_S4_05',
         'VO_BUNNY_S4_06', 'VO_BUNNY_S3_02_1', 'VO_BUNNY_S3_02_2', 'VO_BUNNY_S3_02_3']
WAKE_SOUNDS = ['WakeSound01', 'WakeSound02', 'WakeSound06']
CLIP_VOL = 0.0
EAL = unreal.EditorAssetLibrary
LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'log': []}


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE_WKV ' + s)


def dirty():
    return [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()] + \
           [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]


def title(n):
    return str(n.get_node_title()).split('\n')[0]


def vol_nodes(gm):
    # the SetVolumeMultiplier nodes whose target is one of the three clip sounds (in StartWake)
    out = {}
    g = BT.get_graph(gm, 'EventGraph')
    for n in BT.find_nodes(g, ''):
        if 'volumemultiplier' not in str(n.get_node_title()).replace(' ', '').lower():
            continue
        tgt = None
        for p in n.list_all_pins():
            if str(p.get_pin_name()) == 'self':
                for q in p.list_connected_pins():
                    tgt = title(q.get_owning_node()).strip()
                    tgt = tgt[4:] if tgt.startswith('Get ') else tgt
        if tgt in WAKE_SOUNDS:
            vp = [p for p in n.list_all_pins() if 'volume' in str(p.get_pin_name()).lower()][0]
            out[tgt] = (n, vp)
    return out


def step_check():
    RES['sources'] = {n: os.path.isfile(SRC + n + '.wav') for n in NAMES}
    RES['assets'] = {n: EAL.does_asset_exist(VO + '/' + n) for n in NAMES}
    for n in NAMES:
        L('  check', n, 'source' if RES['sources'][n] else 'NO source', '/ asset' if RES['assets'][n] else '/ NO asset')
    vn = vol_nodes(unreal.load_asset(GM_PATH))
    RES['clip_volumes'] = {k: str(v[1].get_pin_value()) for k, v in vn.items()}
    L('  clip sound volumes', RES['clip_volumes'])
    if not vn:
        g = BT.get_graph(unreal.load_asset(GM_PATH), 'EventGraph')
        L('  volume-like nodes', [str(n.get_node_title()).replace('\n', ' / ') for n in BT.find_nodes(g, '') if 'olume' in str(n.get_node_title())][:8])


def step_home():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    if w == 'L_Home':
        L('  L_Home already open'); return
    d = dirty()
    if d:
        raise RuntimeError('unsaved packages %s - not switching maps' % d[:6])
    path = [m for m in HOME_MAPS if EAL.does_asset_exist(m)]
    if not path:
        raise RuntimeError('no L_Home')
    LS.load_level(path[0])
    L('  opened', path[0])


def step_import():
    AT = unreal.AssetToolsHelpers.get_asset_tools()
    tasks = []
    for n in NAMES:
        f = SRC + n + '.wav'
        if not os.path.isfile(f):
            raise RuntimeError('no source ' + f)
        t = unreal.AssetImportTask()
        t.set_editor_property('filename', f)
        t.set_editor_property('destination_path', VO)
        t.set_editor_property('destination_name', n)
        t.set_editor_property('automated', True)
        t.set_editor_property('replace_existing', True)
        t.set_editor_property('save', False)
        tasks.append(t)
    if any('//' in t.get_editor_property('destination_path') for t in tasks):
        raise RuntimeError('bad path')
    AT.import_asset_tasks(tasks)
    sc = unreal.load_asset(SC_VOICE)
    if sc is None:
        raise RuntimeError('no ' + SC_VOICE)
    RES['durations'] = {}
    for n in NAMES:
        w = unreal.load_asset(VO + '/' + n)
        if not isinstance(w, unreal.SoundWave):
            raise RuntimeError('not a SoundWave: ' + n)
        w.set_editor_property('sound_class_object', sc)
        w.set_editor_property('looping', False)
        w.set_editor_property('volume', VOICE_VOL)
        EAL.save_asset(VO + '/' + n, only_if_is_dirty=False)
        RES['durations'][n] = round(w.get_editor_property('duration'), 2)
        L('  ', n, 'duration %.2f' % w.get_editor_property('duration'))
    L('imported', len(NAMES))


def step_gm():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    if w != 'L_Home':
        raise RuntimeError('open L_Home first (step home)')
    gm = unreal.load_asset(GM_PATH)
    vn = vol_nodes(gm)
    if sorted(vn) != sorted(WAKE_SOUNDS):
        raise RuntimeError('StartWake volume nodes found: %s' % sorted(vn))
    for k, (n, vp) in vn.items():
        vp.set_pin_value('%.1f' % CLIP_VOL)
        L('  ', k, 'volume ->', vp.get_pin_value())
    BT.compile_blueprint(gm)
    st = str(gm.get_editor_property('status'))
    L('  GM compiled', st)
    if 'ERROR' in st.upper():
        raise RuntimeError('GM did not compile - not saved')
    L('  GM saved', EAL.save_asset(GM_PATH, only_if_is_dirty=False))


def step_verify():
    gm = unreal.load_asset(GM_PATH)
    vn = vol_nodes(gm)
    RES['clip_volumes'] = {k: str(v[1].get_pin_value()) for k, v in vn.items()}
    ok_vol = sorted(vn) == sorted(WAKE_SOUNDS) and all(abs(float(v[1].get_pin_value())) < 1e-6 for v in vn.values())
    wb = unreal.load_asset(WB_PATH)
    refs = set()
    for gname in ['EventGraph', 'UpdateTurn', 'StartWait', 'UpdateLines']:
        try:
            g = BT.get_graph(wb, gname)
        except Exception:
            continue
        if g is None:
            continue
        for n in BT.find_nodes(g, ''):
            for p in n.list_all_pins():
                try:
                    v = str(p.get_pin_value())
                except Exception:
                    continue
                if '/VOICE/BUNNY/' in v:
                    refs.add(v.split('.')[-1].strip("'\""))
    RES['wake_voice_refs'] = sorted(refs)
    want = {'VO_BUNNY_S2_03', 'VO_BUNNY_S2_04', 'VO_BUNNY_S3_01', 'VO_BUNNY_S4_01', 'VO_BUNNY_S4_05', 'VO_BUNNY_S3_02_1',
            'VO_BUNNY_S3_02_2', 'VO_BUNNY_S3_02_3', 'VO_BUNNY_EN_04'}
    RES['verify'] = {
        'clip volumes 0': ok_vol,
        'GM compiles': 'UP_TO_DATE' in str(gm.get_editor_property('status')),
        'WBP_BunnyWake compiles': 'UP_TO_DATE' in str(wb.get_editor_property('status')),
        'wake uses the 9 voices': want <= refs,
        'wake no WAKE_OneMore': 'VO_BUNNY_WAKE_OneMore' not in refs,
        'nothing unsaved': not dirty(),
    }
    for k, v in RES['verify'].items():
        L('  verify', 'PASS' if v else 'FAIL', k)
    L('  wake voice refs', sorted(refs))
    L('  unsaved', dirty())


try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for st in P['steps']:
        L('step', st)
        {'check': step_check, 'home': step_home, 'import': step_import, 'gm': step_gm, 'verify': step_verify}[st]()
    L('DONE')
except Exception:
    RES['error'] = traceback.format_exc()
    L('ERR', traceback.format_exc().replace('\n', ' / ')[-1500:])
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'wake_voice.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
