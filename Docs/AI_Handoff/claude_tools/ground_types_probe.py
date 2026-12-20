# ground_types_probe.py - which node types exist for build_ground.py (12/03, read-only, the UpdateGround graph must exist)
import unreal, json
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
bp = unreal.load_asset('/Game/_Jelly/Blueprints/BP_Bunny')
g = BT.get_graph(bp, 'UpdateGround')
out = {}
for f in ('GetAnimInstance', 'SingleNode', 'AnimationAsset', 'GetCurrentAsset', 'AnimSingleNodeInstance', 'GetAnimationMode', 'IsPlaying', 'GetPosition'):
    out[f] = [str(t) for t in BT.find_node_types(g, f, [])][:25]
unreal.log('CLAUDE| GTP ' + json.dumps(out, ensure_ascii=False))
