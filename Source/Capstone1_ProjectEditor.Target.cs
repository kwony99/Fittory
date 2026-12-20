using UnrealBuildTool;
public class Capstone1_ProjectEditorTarget : TargetRules
{
    public Capstone1_ProjectEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Capstone1_Project");
    }
}
