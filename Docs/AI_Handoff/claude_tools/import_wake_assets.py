# import_wake_assets.py - textures, sounds and media assets of the bunny wake scene (2026-12-13, HANDOFF 61)
#   Sources: Docs/UI_Source/Wake/textures + sounds (made by Docs/UI_Source/Wake/tools/wake_prep.py), Content/Movies/Wake0n.mp4
# Steps (P = {'steps': [...]}), each can run again (re-imports in place, sets the same values):
#   'check'  read only: every asset below exists with its settings -> PASS / FAIL lines, Saved/ClaudeSurvey/wake/import.json
#   'tex'    /Game/_Jelly/Wake/Textures/T_Wake_Neutral, _KeySheet, _MouthSheet, _KeyArc, _GoBtn, _GoBtn_H
#            /Game/_Jelly/UI/Textures/GameHUD/T_GH_Card_FullBody, T_GH_Card_Check
#            (UserInterface2D, group UI, no mips, never stream, sRGB)
#   'snd'    /Game/_Jelly/Wake/S_Wake_Tick (SC_SFX, volume 1.0)
#            /Game/_Jelly/Sound/VOICE/BUNNY/VO_BUNNY_WAKE_OneMore (SC_Voice, volume 0.85 = clip 05 is 4 dB hotter than the voice files)
#   'media'  /Game/_Jelly/Wake/MS_Wake0n (File Media Source ./Movies/Wake0n.mp4), MP_Wake0n (Media Player: play on open only 01,
#            loop only 03 · 07), MT_Wake0n (Media Texture of MP_Wake0n, clear colour transparent, no auto clear), n = 01 02 03 06 07
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/import_wake_assets.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| WKI'
import unreal, json, os, traceback

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
SRC = ROOT + 'Docs/UI_Source/Wake/'
OUTD = ROOT + 'Saved/ClaudeSurvey/wake/'
WAKE = '/Game/_Jelly/Wake'
WTEX = WAKE + '/Textures'
HUDTEX = '/Game/_Jelly/UI/Textures/GameHUD'
VOICE = '/Game/_Jelly/Sound/VOICE/BUNNY'
SC_SFX, SC_VOICE = '/Game/_Jelly/Sound/SC_SFX', '/Game/_Jelly/Sound/SC_Voice'
TEX = [(n, WTEX) for n in ('T_Wake_Neutral', 'T_Wake_KeySheet', 'T_Wake_MouthSheet', 'T_Wake_KeyArc', 'T_Wake_GoBtn', 'T_Wake_GoBtn_H')] + \
      [(n, HUDTEX) for n in ('T_GH_Card_FullBody', 'T_GH_Card_Check')]
SND = [('S_Wake_Tick', WAKE, SC_SFX, 1.0), ('VO_BUNNY_WAKE_OneMore', VOICE, SC_VOICE, 0.85)]
CLIPS = (1, 2, 3, 6, 7)
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'fails': [], 'log': []}
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| WKI ' + s)


def chk(name, cond, info=''):
    L(('PASS ' if cond else 'FAIL ') + name, info)
    if not cond:
        RES['fails'].append(name)


def load(path):
    return EAL.load_asset(path) if EAL.does_asset_exist(path) else None


def import_files(items):
    tasks = []
    for fn, dest in items:
        t = unreal.AssetImportTask()
        t.filename = fn; t.destination_path = dest; t.destination_name = os.path.splitext(os.path.basename(fn))[0]
        t.automated = True; t.save = False; t.replace_existing = True
        tasks.append(t)
    AT.import_asset_tasks(tasks)


def step_tex():
    import_files([(SRC + 'textures/' + n + '.png', d) for n, d in TEX])
    for n, d in TEX:
        tx = load(d + '/' + n)
        if tx is None:
            raise RuntimeError('texture missing after import: ' + n)
        tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tx.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
        tx.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tx.set_editor_property('never_stream', True)
        tx.set_editor_property('srgb', True)
        L('tex', n, 'saved', EAL.save_asset(d + '/' + n, only_if_is_dirty=False))


def step_snd():
    import_files([(SRC + 'sounds/' + n + '.wav', d) for n, d, _, _ in SND])
    for n, d, sc, vol in SND:
        w = load(d + '/' + n)
        if not isinstance(w, unreal.SoundWave):
            raise RuntimeError('not a SoundWave: ' + n)
        w.set_editor_property('sound_class_object', unreal.load_asset(sc))
        w.set_editor_property('volume', vol)
        L('snd', n, sc.split('/')[-1], vol, 'saved', EAL.save_asset(d + '/' + n, only_if_is_dirty=False))


def make(path, cls, factory):
    a = load(path)
    if a is not None:
        return a
    d, name = path.rsplit('/', 1)
    a = AT.create_asset(name, d, cls, factory)
    if a is None:
        raise RuntimeError('could not make ' + path)
    return a


def step_media():
    for n in CLIPS:
        ms = make('%s/MS_Wake%02d' % (WAKE, n), unreal.FileMediaSource, unreal.FileMediaSourceFactoryNew())
        ms.set_file_path(ROOT + 'Content/Movies/Wake%02d.mp4' % n)
        mp = make('%s/MP_Wake%02d' % (WAKE, n), unreal.MediaPlayer, unreal.MediaPlayerFactoryNew())
        mp.set_editor_property('play_on_open', n == 1)
        mp.set_editor_property('loop', n in (3, 7))
        mt = make('%s/MT_Wake%02d' % (WAKE, n), unreal.MediaTexture, unreal.MediaTextureFactoryNew())
        mt.set_editor_property('media_player', mp)
        mt.set_editor_property('clear_color', unreal.LinearColor(0, 0, 0, 0))
        mt.set_editor_property('auto_clear', False)
        for a in (ms, mp, mt):
            EAL.save_loaded_asset(a, False)
        L('media', n, ms.get_editor_property('file_path'))


def step_check():
    for n, d in TEX:
        tx = load(d + '/' + n)
        good = tx is not None and tx.get_editor_property('compression_settings') == unreal.TextureCompressionSettings.TC_EDITOR_ICON \
            and tx.get_editor_property('mip_gen_settings') == unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS
        chk('texture ' + n, good, '%dx%d' % (tx.blueprint_get_size_x(), tx.blueprint_get_size_y()) if tx else 'missing')
    for n, d, sc, vol in SND:
        w = load(d + '/' + n)
        good = isinstance(w, unreal.SoundWave) and w.get_editor_property('sound_class_object') == unreal.load_asset(sc) \
            and abs(w.get_editor_property('volume') - vol) < 1e-3
        chk('sound ' + n, good, '%.2f s' % w.get_editor_property('duration') if w else 'missing')
    for n in CLIPS:
        ms, mp, mt = (load('%s/%s_Wake%02d' % (WAKE, k, n)) for k in ('MS', 'MP', 'MT'))
        fp = ms.get_editor_property('file_path') if ms else ''
        chk('media source %02d' % n, ms is not None and fp.endswith('Movies/Wake%02d.mp4' % n) and
            os.path.isfile(ROOT + 'Content/Movies/Wake%02d.mp4' % n), fp)
        chk('media player %02d' % n, mp is not None and mp.get_editor_property('play_on_open') == (n == 1) and
            mp.get_editor_property('loop') == (n in (3, 7)))
        chk('media texture %02d' % n, mt is not None and mt.get_editor_property('media_player') == mp and
            mt.get_editor_property('clear_color').a == 0 and not mt.get_editor_property('auto_clear'))


try:
    for st in P['steps']:
        {'tex': step_tex, 'snd': step_snd, 'media': step_media, 'check': step_check}[st]()
    L('DONE', 'fails', len(RES['fails']))
except Exception as ex:
    RES['error'] = traceback.format_exc()
    L('ERROR', ex)
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'import.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
