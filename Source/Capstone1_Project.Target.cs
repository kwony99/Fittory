using UnrealBuildTool;
public class Capstone1_ProjectTarget : TargetRules
{
    public Capstone1_ProjectTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Capstone1_Project");
    }
}
