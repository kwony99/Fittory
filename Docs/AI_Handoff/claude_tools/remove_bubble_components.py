# remove_bubble_components.py - deleted the old speech bubble components (2026-11-18, HANDOFF.md 14-12). Record only: already applied.
# BP_Bunny 'SpeechBubble' and BP_Drone 'TalkBubble' (WidgetComponents) -> SubobjectDataSubsystem.delete_subobject -> compile.
# Re-running is harmless ('not found'). Run as editor python while PIE is NOT running. Log 'CLAUDE| RB'. Save the BPs afterwards.
# Pattern for other components: handles = k2_gather_subobject_data_for_blueprint(bp); pass handles[0] (first handle) as the context;
#   find the handle whose get_variable_name(get_data(h)) is the component name; delete_subobject(handles[0], that handle, bp).
import unreal, traceback
def L(*a):
    unreal.log('CLAUDE| RB ' + ' '.join(str(x) for x in a))
try:
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    for bpp, comp in [('/Game/_Jelly/Blueprints/BP_Bunny', 'SpeechBubble'), ('/Game/_Jelly/Blueprints/BP_Drone', 'TalkBubble')]:
        bp = unreal.load_asset(bpp)
        handles = sds.k2_gather_subobject_data_for_blueprint(bp)
        target = None
        for h in handles:
            if str(lib.get_variable_name(lib.get_data(h))) == comp:
                target = h
        if target is None:
            L('not found', bpp, comp)
            continue
        n = sds.delete_subobject(handles[0], target, bp)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        left = [str(lib.get_variable_name(lib.get_data(h))) for h in sds.k2_gather_subobject_data_for_blueprint(bp)]
        L('deleted', bpp, comp, n, 'still there' if comp in left else 'gone')
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
