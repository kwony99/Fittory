using UnrealBuildTool;

public class JellyGymBridge : ModuleRules
{
    public JellyGymBridge(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "UMG", "InputCore" });
        PrivateDependencyModuleNames.AddRange(new string[] { "WebSockets", "Json", "ImageCore", "RHI", "RenderCore", "Slate", "SlateCore", "ApplicationCore" });
    }
}
