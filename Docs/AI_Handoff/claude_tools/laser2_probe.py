# laser2_probe.py - read only: where are the boss drone's eyes, and how does BP_BossArena draw the laser now?
# (2026-11-22 night, HANDOFF 14-26 - two lasers from the two eyes)
# A. SM_Drone_Body (mesh-local): vertex positions, triangles, per-triangle UVs (UV 0) -> Saved/ClaudeSurvey/laser2/body_mesh.json
#    + the body base colour texture(s) exported as PNG (the eye glow mask in M_Drone_EyeGlow comes from that texture)
# B. BP_BossArena: every node that uses the LaserBeam component + the LaserFire event chain -> Saved/ClaudeSurvey/laser2/bp_laser.json
# Nothing is changed or saved. Run (not during Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/laser2_probe.py',encoding='utf-8').read())
#   only one part: py L2P_PARTS=('part_a',);exec(...)
# Log 'CLAUDE| L2P'
import unreal, json, os, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = PROJ + 'Saved/ClaudeSurvey/laser2'
os.makedirs(OUT, exist_ok=True)
IN, OUTD = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT


def L(*a):
    unreal.log('CLAUDE| L2P ' + ' '.join(str(x) for x in a))


def first(r):
    return r[0] if isinstance(r, tuple) else r


def pick(r, cls):
    """the first item of a tuple result (or the result itself) that is a cls (functions also hand back the mesh)"""
    for x in (r if isinstance(r, tuple) else (r,)):
        if isinstance(x, cls):
            return x
    raise RuntimeError('no %s in %s' % (cls.__name__, [type(x).__name__ for x in (r if isinstance(r, tuple) else (r,))]))


def part_a():
    sm = unreal.load_asset('/Game/_SourceArt/Drone/SM_Drone_Body.SM_Drone_Body')
    mats = []
    for m in sm.get_editor_property('static_materials'):
        mi = m.get_editor_property('material_interface')
        mats.append([str(m.get_editor_property('material_slot_name')), mi.get_path_name() if mi else None])
    dm = first(unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        sm, unreal.new_object(unreal.DynamicMesh), unreal.GeometryScriptCopyMeshFromAssetOptions(),
        unreal.GeometryScriptMeshReadLOD()))
    Q = unreal.GeometryScript_MeshQueries
    LU = unreal.GeometryScript_List
    pos = LU.convert_vector_list_to_array(pick(Q.get_all_vertex_positions(dm, False), unreal.GeometryScriptVectorList))
    tris = LU.convert_triangle_list_to_array(pick(Q.get_all_triangle_indices(dm, False), unreal.GeometryScriptTriangleList))
    tids = LU.convert_index_list_to_array(pick(Q.get_all_triangle_i_ds(dm), unreal.GeometryScriptIndexList))
    L('mesh verts', len(pos), 'tris', len(tris), 'tri ids', len(tids))
    uv = []
    bad = 0
    for t in tids:
        r = Q.get_triangle_u_vs(dm, 0, t)
        v2 = [x for x in r if isinstance(x, unreal.Vector2D)]
        ok = [x for x in r if isinstance(x, bool)]
        if len(v2) != 3 or (ok and not ok[-1]):
            bad += 1
            uv.append(None)
            continue
        uv.append([round(v2[0].x, 5), round(v2[0].y, 5), round(v2[1].x, 5), round(v2[1].y, 5), round(v2[2].x, 5), round(v2[2].y, 5)])
    mid = []
    try:
        mid = list(LU.convert_index_list_to_array(pick(unreal.GeometryScript_Materials.get_all_triangle_material_i_ds(dm),
                                                         unreal.GeometryScriptIndexList)))
    except Exception as ex:
        L('material ids failed', ex)
    data = dict(materials=mats,
                pos=[[round(p.x, 3), round(p.y, 3), round(p.z, 3)] for p in pos],
                tris=[[t.x, t.y, t.z] for t in tris], uv=uv, mid=mid, uv_missing=bad)
    with open(OUT + '/body_mesh.json', 'w') as f:
        json.dump(data, f)
    L('wrote body_mesh.json, uv missing', bad, 'materials', mats)
    # textures of the body material(s)
    done = set()
    for slot, mp in mats:
        if not mp:
            continue
        mat = unreal.load_asset(mp)
        base = mat
        while isinstance(base, unreal.MaterialInstance):
            base = base.get_editor_property('parent')
        texs = unreal.MaterialEditingLibrary.get_used_textures(base) if base else []
        for tex in texs:
            if tex.get_path_name() in done:
                continue
            done.add(tex.get_path_name())
            fn = OUT + '/' + tex.get_name() + '.png'
            task = unreal.AssetExportTask()
            task.set_editor_property('object', tex)
            task.set_editor_property('filename', fn)
            task.set_editor_property('automated', True)
            task.set_editor_property('prompt', False)
            task.set_editor_property('replace_identical', True)
            task.set_editor_property('exporter', unreal.TextureExporterPNG())
            ok = unreal.Exporter.run_asset_export_task(task)
            L('texture', tex.get_path_name(), 'srgb', tex.get_editor_property('srgb'), 'export', ok, fn)


def node_info(n):
    d = dict(name=n.get_name(), title=str(n.get_node_title()), cls=n.get_class().get_name(), ins=[], outs=[])
    for p in n.list_all_pins():
        links = [[c.get_owning_node().get_name(), str(c.get_owning_node().get_node_title()), str(c.get_pin_name())]
                 for c in p.list_connected_pins()]
        e = [str(p.get_pin_name()), str(p.get_pin_type_display_string()), str(p.get_pin_value())[:80], links]
        (d['ins'] if p.get_pin_direction() == IN else d['outs']).append(e)
    return d


def part_b():
    bp = unreal.load_asset('/Game/_Jelly/Blueprints/BP_BossArena')
    names = ['EventGraph', 'FindPartBoxes', 'PartUpdate', 'StunUpdate', 'HitUpdate', 'BossStretch', 'BunnyPush',
             'FindExitDoor', 'PrepareExitDoor', 'ExitUpdate', 'WindUpdate']
    res = dict(uses=[], chain=[], graphs={})
    for gname in names:
        try:
            g = BT.get_graph(bp, gname)
        except Exception:
            g = None
        if g is None:
            continue
        nodes = list(BT.find_nodes(g, ''))
        res['graphs'][gname] = len(nodes)
        for n in nodes:
            t = str(n.get_node_title()).replace(' ', '')
            if t in ('LaserBeam', 'LaserWarn') or 'LaserBeam' in t:
                info = node_info(n)
                info['graph'] = gname
                res['uses'].append(info)
            if gname == 'EventGraph' and n.get_class().get_name() == 'K2Node_CustomEvent' and t in ('LaserFire',):
                # walk the white exec wires from the event
                seen = set()
                stack = [n]
                while stack:
                    cur = stack.pop(0)
                    if cur.get_name() in seen:
                        continue
                    seen.add(cur.get_name())
                    info = node_info(cur)
                    res['chain'].append(info)
                    for p in cur.list_all_pins():
                        if p.get_pin_direction() == OUTD and 'exec' in str(p.get_pin_type_display_string()).lower():
                            for c in p.list_connected_pins():
                                stack.append(c.get_owning_node())
                    if len(seen) > 80:
                        break
    with open(OUT + '/bp_laser.json', 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    L('wrote bp_laser.json: uses', len(res['uses']), 'chain', len(res['chain']), 'graphs', res['graphs'])


for step in [s for s in (part_a, part_b) if s.__name__ in globals().get('L2P_PARTS', ('part_a', 'part_b'))]:
    try:
        step()
    except Exception:
        L('ERR', step.__name__, traceback.format_exc().replace('\n', ' / '))
L('done')
