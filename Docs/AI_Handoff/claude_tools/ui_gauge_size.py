# ui_gauge_size.py - size of the wind gauge (WBP_WindGauge) on the HUD (2026-11-22, HANDOFF.md 14-24). Not during Play. SAVES WBP_Subtitle.
#   Run: py P={'scale':1.15}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/ui_gauge_size.py',encoding='utf-8').read())
#   The gauge is the widget `WindGauge` inside WBP_Subtitle (main HUD): canvas slot at (24, top), auto size, Render Transform Scale s, pivot (0, 0).
#   Until 11/22 s = 1.4 (made 1.4x for the main game-over work, 5c14604) -> visible bar x 37 ~ 985, y 101 ~ 167 (design 1920x1080).
#   The visible bar sits at y 55 ~ 102 inside the gauge (local, before scale). To keep the bar on the same row as the boss HP bar
#   (WBP_BossHP: y 100 ~ 166, centre 133), the slot top is moved so the bar centre stays at P['center_y'] (133.5):
#       top = center_y - 78.5 * s          (s 1.4 -> top 24 = as before)
#   P: scale (default 1.15), center_y (133.5), left (24), dry (True = only log)
# Log CLAUDE_GS. Compiles + saves WBP_Subtitle only when something changed.
import unreal, traceback
try:
    P
except NameError:
    P = {}
EAL = unreal.EditorAssetLibrary
UMG = unreal.get_default_object(unreal.UMGToolSet)
PATH = '/Game/_Jelly/UI/WBP_Subtitle'
def L(*a):
    unreal.log('CLAUDE_GS ' + ' '.join(str(x) for x in a))
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    s = float(P.get('scale', 1.15))
    cy = float(P.get('center_y', 133.5))
    left = float(P.get('left', 24.0))
    top = round(cy - 78.5 * s, 1)
    wbp = unreal.load_asset(PATH)
    gauge = None
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None and w.get_name() == 'WindGauge':
            gauge = w
    if gauge is None:
        raise RuntimeError('WindGauge widget not found in WBP_Subtitle')
    rt = gauge.get_editor_property('render_transform')
    sl = gauge.get_editor_property('slot')
    ld = sl.get_editor_property('layout_data')
    of = ld.get_editor_property('offsets')
    old_s = rt.get_editor_property('scale')
    L('before scale', round(old_s.x, 3), round(old_s.y, 3), 'offsets', of.left, of.top, of.right, of.bottom,
      'pivot', gauge.get_editor_property('render_transform_pivot'))
    bar = (left + 9 * s, left + 686 * s, top + 55 * s, top + 102 * s)   # x0, x1, y0, y1
    L('after scale', s, 'slot top', top, '-> visible bar x %.0f ~ %.0f, y %.0f ~ %.0f' % bar)
    if P.get('dry'):
        L('DRY - nothing changed')
    else:
        rt.set_editor_property('scale', unreal.Vector2D(s, s))
        gauge.set_editor_property('render_transform', rt)
        gauge.set_editor_property('render_transform_pivot', unreal.Vector2D(0.0, 0.0))
        ld.set_editor_property('offsets', unreal.Margin(left, top, of.right, of.bottom))
        sl.set_editor_property('layout_data', ld)
        unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
        chk = gauge.get_editor_property('render_transform').get_editor_property('scale')
        chk_top = gauge.get_editor_property('slot').get_editor_property('layout_data').get_editor_property('offsets').top
        L('check scale', round(chk.x, 3), round(chk.y, 3), 'top', chk_top)
        L('saved', EAL.save_asset(PATH, only_if_is_dirty=False))
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
