# ground_survey.py - editor, read-only: floor heights for BP_Bunny UpdateGround (12/03, HANDOFF 27)
#   py GS='map'; GS_MAP='/Game/_Jelly/Maps/L_MainStage'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/ground_survey.py',encoding='utf-8').read())
#   GS='map'   : dirty packages + open GS_MAP only when nothing is unsaved (never saves)
#   GS='deck'  : (L_MainStage open) line traces (complex / simple) and sphere traces (radius GS_R) straight down on the boss clearing
#                and on the belts, plus BP_Bunny class default mesh offset and the level bunny (BaseZ, JumpZ)
#   GS='profile': (map open) floor across the lanes: for GS_PX x values, y from -GS_PY to +GS_PY every 10 - line trace (mesh triangles)
#                and box trace (half size GS_BOX, the planned UpdateGround footprint) from GS_G + 45 down to GS_G - 60
#   GS='bunny' : (any map) does the open level have a BP_Bunny (to build BP_Bunny on a map without one)
# Result: Saved/ClaudeSurvey/floor/ground_survey_<mode>.json, log 'CLAUDE| GS'
import unreal, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/floor'
os.makedirs(OUTD, exist_ok=True)
BUNNY = '/Game/_Jelly/Blueprints/BP_Bunny'
def _F(*a):
    unreal.log('CLAUDE| GS ' + ' '.join(str(x) for x in a))
try:
    GS
except NameError:
    GS = 'deck'
try:
    GS_R
except NameError:
    GS_R = 12.0
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
W = UES.get_editor_world()
def dirty():
    d = []
    for fn in ('get_dirty_content_packages', 'get_dirty_map_packages'):
        d += [p.get_name() for p in getattr(unreal.EditorLoadingAndSavingUtils, fn)()]
    return d
def hit_of(h):
    t = h.to_tuple() if h is not None else None
    if not t or not t[0]:
        return None
    return [round(t[5].z, 2), t[9].get_actor_label() if t[9] else None, round(t[4].z, 2)]
def box(x, y, z0, z1, hs, cx):
    return hit_of(unreal.SystemLibrary.box_trace_single(W, unreal.Vector(x, y, z0), unreal.Vector(x, y, z1), unreal.Vector(hs, hs, 2.0),
                  unreal.Rotator(0, 0, 0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, cx, [], unreal.DrawDebugTrace.NONE, True))
def line(x, y, z0, z1, cx):
    return hit_of(unreal.SystemLibrary.line_trace_single(W, unreal.Vector(x, y, z0), unreal.Vector(x, y, z1),
                  unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, cx, [], unreal.DrawDebugTrace.NONE, True))
def sphere(x, y, z0, z1, r, cx):
    return hit_of(unreal.SystemLibrary.sphere_trace_single(W, unreal.Vector(x, y, z0), unreal.Vector(x, y, z1), r,
                  unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, cx, [], unreal.DrawDebugTrace.NONE, True))
R = {'mode': GS, 'world': W.get_name(), 'dirty': dirty()}
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    _F('Play is running - stop it first')
elif GS == 'map':
    # /Engine/EngineMaterials/DefaultMaterial has been "dirty" all day (12/03) and map loads did not prompt for it -> only game packages count
    if [d for d in R['dirty'] if not d.startswith('/Engine/')]:
        _F('map NOT switched, unsaved:', R['dirty'])
    else:
        ok = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(GS_MAP)
        R['loaded'] = ok
        R['world_after'] = UES.get_editor_world().get_name()
        _F('map', json.dumps(R, ensure_ascii=False))
elif GS == 'profile':
    try:
        GS_PX
    except NameError:
        GS_PX = [47000.0]
    try:
        GS_PY
    except NameError:
        GS_PY = 700.0
    try:
        GS_G
    except NameError:
        GS_G = 344.5
    try:
        GS_BOX
    except NameError:
        GS_BOX = 22.0
    rows = []
    for x in GS_PX:
        y = -GS_PY
        while y <= GS_PY + 0.1:
            l = line(x, y, GS_G + 45, GS_G - 60, True)
            b = box(x, y, GS_G + 45, GS_G - 60, GS_BOX, True)
            rows.append([x, y, l[0] if l else None, l[1] if l else None, b[0] if b else None, b[1] if b else None])
            y += 10.0
    R['rows'] = rows
    _F('profile', json.dumps(rows, ensure_ascii=False))
elif GS == 'xprofile':
    # floor along X (line trace, mesh triangles) for GS_XY y values, x from GS_X0 to GS_X1 every GS_DX
    try:
        GS_G
    except NameError:
        GS_G = 344.5
    rows = []
    for y in GS_XY:
        x = GS_X0
        while x <= GS_X1 + 0.1:
            l = line(x, y, GS_G + 45, GS_G - 60, True)
            rows.append([x, y, l[0] if l else None, l[1] if l else None])
            x += GS_DX
    R['rows'] = rows
    _F('xprofile', len(rows))
elif GS == 'bunny':
    cls = unreal.load_class(None, BUNNY + '.BP_Bunny_C')
    R['bunnies'] = [a.get_actor_label() for a in unreal.GameplayStatics.get_all_actors_of_class(W, cls)]
    _F('bunny', json.dumps(R, ensure_ascii=False))
elif GS == 'deck':
    G0 = 344.5   # the level bunny's ground Z on the main stage (BaseZ)
    pts = []
    for x in (49900.0, 50300.0, 50650.0, 51000.0, 51400.0):
        for y in [-470.0, -460.0, -450.0, -60.0, -40.0, -30.0, -20.0, -15.0, -10.0, -5.0, 0.0, 5.0, 10.0, 15.0, 20.0, 30.0, 40.0, 60.0, 450.0, 460.0, 470.0]:
            pts.append((x, y))
    for x in (47000.0, 48000.0, 49000.0, 49600.0):     # belts before the clearing
        for y in (-460.0, 0.0, 460.0):
            pts.append((x, y))
    rows = []
    for x, y in pts:
        rows.append({'x': x, 'y': y,
                     'line_cx': line(x, y, G0 + 45, G0 - 60, True), 'line_simple': line(x, y, G0 + 45, G0 - 60, False),
                     'sph_cx': sphere(x, y, G0 + 45, G0 - 60, GS_R, True), 'sph_simple': sphere(x, y, G0 + 45, G0 - 60, GS_R, False)})
    R['rows'] = rows
    cdo = unreal.get_default_object(unreal.load_class(None, BUNNY + '.BP_Bunny_C'))
    try:
        sm = cdo.get_editor_property('SkeletalMesh')
        R['cdo_mesh_rel'] = [str(sm.get_editor_property('relative_location')), str(sm.get_editor_property('relative_rotation')),
                             str(sm.get_editor_property('relative_scale3d'))]
    except Exception as e:
        R['cdo_mesh_rel'] = 'err %s' % e
    lv = []
    for a in unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, BUNNY + '.BP_Bunny_C')):
        d = {'label': a.get_actor_label(), 'loc': str(a.get_actor_location())}
        for k in ('BaseZ', 'JumpZ', 'LaneWidth'):
            try:
                d[k] = a.get_editor_property(k)
            except Exception as e:
                d[k] = '?'
        try:
            d['mesh_rel'] = str(a.get_editor_property('SkeletalMesh').get_editor_property('relative_location'))
        except Exception:
            pass
        lv.append(d)
    R['level_bunny'] = lv
    # short summary: per (x, y) the sphere complex z
    _F('deck summary', json.dumps([[r['x'], r['y'], r['sph_cx'][0] if r['sph_cx'] else None, r['line_cx'][0] if r['line_cx'] else None,
                                    (r['line_cx'][1] if r['line_cx'] else None)] for r in rows], ensure_ascii=False))
    _F('deck bunny', json.dumps({'cdo': R['cdo_mesh_rel'], 'level': lv}, ensure_ascii=False))
with open(OUTD + '/ground_survey_%s.json' % GS, 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
