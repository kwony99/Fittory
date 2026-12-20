# skip_lane_probe.py - read only (12/15 밤, HANDOFF 73): why a skip from a side lane runs past the boss.
# Open L_MainStage first (open_level_safe.py). Writes Saved/ClaudeSurvey/probe/skip_lane.txt, log 'CLAUDE| SLP'
#   - custom event names of BP_Player / BP_Bunny / BP_GameManager / BP_MainStageEndZone / BP_BossArena
#   - L_MainStage actors: BP_MainStageEndZone (location, scale, box extent, world box), BP_BossArena, player / bunny start
import unreal, os
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/probe/skip_lane.txt'
lines = []
def L(*a):
    lines.append(' '.join(str(x) for x in a))
for name in ('BP_Player', 'BP_Bunny', 'BP_GameManager', 'BP_MainStageEndZone', 'BP_BossArena'):
    try:
        bp = unreal.load_asset('/Game/_Jelly/Blueprints/' + name)
        g = BT.get_graph(bp, 'EventGraph')
        evs = sorted(set(str(n.get_node_title()).split('\n')[0] for n in BT.find_nodes(g, '')
                         if isinstance(n, (unreal.K2Node_CustomEvent, unreal.K2Node_Event))))
        L('##', name, 'events', len(evs), ' , '.join(evs))
    except Exception as e:
        L('##', name, 'ERR', str(e)[:160])
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
L('## world', w.get_name())
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    cn = a.get_class().get_name()
    if any(k in cn for k in ('MainStageEndZone', 'BossArena', 'BP_Player', 'BP_Bunny', 'BP_GameManager')):
        loc, rot, sc = a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()
        L('actor', a.get_actor_label(), cn, 'loc', [round(loc.x), round(loc.y), round(loc.z)], 'yaw', round(rot.yaw, 1),
          'scale', [round(sc.x, 2), round(sc.y, 2), round(sc.z, 2)])
        for c in a.get_components_by_class(unreal.BoxComponent):
            ext = c.get_editor_property('box_extent')
            o, e = c.get_world_location(), c.get_scaled_box_extent()
            L('   box', c.get_name(), 'extent', [round(ext.x), round(ext.y), round(ext.z)], 'world center',
              [round(o.x), round(o.y), round(o.z)], 'scaled extent', [round(e.x), round(e.y), round(e.z)],
              'gen overlap', c.get_editor_property('generate_overlap_events'))
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            if c.get_editor_property('generate_overlap_events') and not isinstance(c, unreal.BoxComponent):
                L('   overlap comp', c.get_name(), c.get_class().get_name())
        try:
            for v in ('LaneWidth', 'MainLaneWidth', 'TurnYaw'):
                L('   ', v, a.get_editor_property(v))
        except Exception:
            pass
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8').write('\n'.join(lines))
unreal.log('CLAUDE| SLP done %d lines' % len(lines))
