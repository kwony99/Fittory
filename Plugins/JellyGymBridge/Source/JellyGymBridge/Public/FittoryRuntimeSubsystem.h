#pragma once
#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "HAL/PlatformProcess.h"
#include "Containers/Ticker.h"
#include "FittoryRuntimeSubsystem.generated.h"

// One AI owner per game instance, independent of level travel and mission zones.
UCLASS(Config=Game)
class JELLYGYMBRIDGE_API UFittoryRuntimeSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()
public:
    UPROPERTY(Config, BlueprintReadOnly, Category="Fittory|Runtime") bool bAutoStart = true;
    // Global veto also covers camera HUD flags serialized in existing levels.
    UPROPERTY(Config, BlueprintReadOnly, Category="Fittory|Runtime") bool bAllowCameraHUD = false;
    // Relative paths resolve against ProjectDir, including in packaged builds.
    UPROPERTY(Config, BlueprintReadOnly, Category="Fittory|Runtime") FString RuntimeDirectory = TEXT("Tools/FittoryAI");
    // Empty: use the runtime's .venv interpreter. Relative override: ProjectDir.
    UPROPERTY(Config, BlueprintReadOnly, Category="Fittory|Runtime") FString PythonExecutable;
    UPROPERTY(Config, BlueprintReadOnly, Category="Fittory|Runtime") float StartupTimeoutSeconds = 90.f;
    UPROPERTY(BlueprintReadOnly, Category="Fittory|Runtime") FString State = TEXT("disabled");
    UPROPERTY(BlueprintReadOnly, Category="Fittory|Runtime") FString LastError;
    UPROPERTY(BlueprintReadOnly, Category="Fittory|Runtime") FString LogPath;
    UFUNCTION(BlueprintCallable, Category="Fittory|Runtime") void StartRuntime();
    UFUNCTION(BlueprintCallable, Category="Fittory|Runtime") void StopRuntime();
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;
private:
    bool Poll(float DeltaTime);
    void Fail(const FString& Message);
    FProcHandle Process;
    FTSTicker::FDelegateHandle PollHandle;
    FString ControlDirectory;
    double StartedAt = 0.;
};
