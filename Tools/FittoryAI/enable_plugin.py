"""Enable the bridge in an existing project; preserve unrelated project settings."""
import json
from pathlib import Path
import re


def enable(project):
    files = list(project.glob("*.uproject"))
    if len(files) != 1:
        raise SystemExit("Expected exactly one .uproject next to Tools and Plugins")
    path = files[0]
    original = path.read_bytes()
    config = json.loads(original.decode("utf-8-sig"))
    plugins = config.setdefault("Plugins", [])
    plugin = next((p for p in plugins if p["Name"] == "JellyGymBridge"), None)
    if plugin is None:
        plugins.append(dict(Name="JellyGymBridge", Enabled=True))
    else:
        plugin["Enabled"] = True
    # Blueprint-only projects get a minimal build host; never replace an existing game module.
    if not config.get("Modules"):
        name = path.stem
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name):
            raise SystemExit("Add a C++ host module in Unreal for this project name first")
        source = project / "Source"
        files_to_add = {
            source / name / (name+".Build.cs"): f'''using UnrealBuildTool;
public class {name} : ModuleRules
{{
    public {name}(ReadOnlyTargetRules Target) : base(Target)
    {{
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new string[] {{ "Core", "CoreUObject", "Engine" }});
    }}
}}
''',
            source / name / (name+".cpp"): f'''#include "Modules/ModuleManager.h"
IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, {name}, "{name}");
''',
        }
        for suffix, kind in (("", "Game"), ("Editor", "Editor")):
            files_to_add[source / (name+suffix+".Target.cs")] = f'''using UnrealBuildTool;
public class {name}{suffix}Target : TargetRules
{{
    public {name}{suffix}Target(TargetInfo Target) : base(Target)
    {{
        Type = TargetType.{kind};
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("{name}");
    }}
}}
'''
        for target, content in files_to_add.items():
            if target.exists() and target.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Existing C++ file differs; merge manually: {target}")
        for target, content in files_to_add.items():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        config["Modules"] = [dict(Name=name, Type="Runtime", LoadingPhase="Default")]
    backup = path.with_suffix(".uproject.before_fittory")
    if not backup.exists():
        backup.write_bytes(original)
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("Enabled JellyGymBridge:", path.name)
    print("Generate project files and build the Editor target with your Unreal toolchain.")


if __name__ == "__main__":
    enable(Path(__file__).resolve().parents[2])
