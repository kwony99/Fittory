#include "FittoryRuntimeSubsystem.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

void UFittoryRuntimeSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    if (bAutoStart) StartRuntime();
}

void UFittoryRuntimeSubsystem::StartRuntime()
{
    if (Process.IsValid() || IsRunningDedicatedServer()) return;
    const FWorldContext* Context = GetGameInstance()->GetWorldContext();
    // A single physical camera is not shared between multiplayer PIE clients.
    if (Context && (Context->RunAsDedicated || (Context->WorldType == EWorldType::PIE && Context->PIEInstance > 0))) return;
    LastError.Reset();
    FString Root = FPaths::IsRelative(RuntimeDirectory)
        ? FPaths::Combine(FPaths::ProjectDir(), RuntimeDirectory) : RuntimeDirectory;
    Root = FPaths::ConvertRelativePathToFull(Root);
    FString Python = PythonExecutable;
    if (Python.IsEmpty())
    {
#if PLATFORM_WINDOWS
        Python = FPaths::Combine(Root, TEXT(".venv/Scripts/python.exe"));
#else
        Python = FPaths::Combine(Root, TEXT(".venv/bin/python"));
#endif
    }
    else if (FPaths::IsRelative(Python)) Python = FPaths::Combine(FPaths::ProjectDir(), Python);
    Python = FPaths::ConvertRelativePathToFull(Python);
    if (!FPaths::FileExists(Python) || !FPaths::FileExists(FPaths::Combine(Root, TEXT("jellygym/managed_runtime.py"))))
    {
        Fail(FString::Printf(TEXT("AI files or Python environment missing. Complete Tools/FittoryAI/setup_windows.bat once. Runtime: %s; Python: %s"), *Root, *Python));
        return;
    }
    ControlDirectory = FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectSavedDir(),
        TEXT("Fittory/Runtime"), FGuid::NewGuid().ToString(EGuidFormats::Digits)));
    LogPath = FPaths::Combine(ControlDirectory, TEXT("runtime.log"));
    if (!IFileManager::Get().MakeDirectory(*ControlDirectory, true))
    {
        Fail(TEXT("Cannot create Saved/Fittory/Runtime directory."));
        return;
    }
    const FString Arguments = FString::Printf(TEXT("-u -m jellygym.managed_runtime --control-dir \"%s\" --parent-pid %u"),
        *ControlDirectory, FPlatformProcess::GetCurrentProcessId());
    Process = FPlatformProcess::CreateProc(*Python, *Arguments, false, true, true, nullptr, 0, *Root, nullptr, nullptr);
    if (!Process.IsValid())
    {
        Fail(TEXT("Failed to start the AI interpreter. Check PythonExecutable and filesystem permissions."));
        return;
    }
    State = TEXT("starting");
    StartedAt = FPlatformTime::Seconds();
    UE_LOG(LogTemp, Display, TEXT("Fittory AI starting. Log: %s"), *LogPath);
    PollHandle = FTSTicker::GetCoreTicker().AddTicker(
        FTickerDelegate::CreateUObject(this, &UFittoryRuntimeSubsystem::Poll), .2f);
}

bool UFittoryRuntimeSubsystem::Poll(float DeltaTime)
{
    FString Json;
    TSharedPtr<FJsonObject> Status;
    if (FFileHelper::LoadFileToString(Json, *FPaths::Combine(ControlDirectory, TEXT("status.json")))
        && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Status) && Status.IsValid())
    {
        FString NewState, Message;
        Status->TryGetStringField(TEXT("state"), NewState);
        Status->TryGetStringField(TEXT("message"), Message);
        if (NewState == TEXT("error"))
        {
            Fail(Message);
            return false;
        }
        if (NewState == TEXT("ready") && State == TEXT("starting"))
        {
            State = TEXT("ready");
            UE_LOG(LogTemp, Display, TEXT("Fittory AI and camera ready."));
        }
    }
    if (!FPlatformProcess::IsProcRunning(Process))
    {
        int32 Code = -1;
        FPlatformProcess::GetProcReturnCode(Process, &Code);
        Fail(FString::Printf(TEXT("AI process exited (code %d). See %s"), Code, *LogPath));
        return false;
    }
    if (State == TEXT("starting") && FPlatformTime::Seconds()-StartedAt > FMath::Max(1.f, StartupTimeoutSeconds))
    {
        Fail(FString::Printf(TEXT("AI startup timed out. Check camera permissions, models and %s"), *LogPath));
        return false;
    }
    return true;
}

void UFittoryRuntimeSubsystem::Fail(const FString& Message)
{
    StopRuntime();
    State = TEXT("error");
    LastError = Message;
    UE_LOG(LogTemp, Error, TEXT("Fittory AI: %s"), *Message);
}

void UFittoryRuntimeSubsystem::StopRuntime()
{
    FTSTicker::GetCoreTicker().RemoveTicker(PollHandle);
    PollHandle.Reset();
    if (Process.IsValid())
    {
        // Signal only our unique run. Never terminate a manually started AI by name/port.
        FFileHelper::SaveStringToFile(TEXT("stop"), *FPaths::Combine(ControlDirectory, TEXT("stop")));
        FProcHandle OwnedProcess = Process;
        Process.Reset();
        const double Deadline = FPlatformTime::Seconds() + 7.;
        // Reap without blocking the game thread or Play/Stop. Python also watches
        // the editor/game PID, including when no more engine ticks are available.
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
            [OwnedProcess, Deadline](float) mutable
            {
                if (FPlatformProcess::IsProcRunning(OwnedProcess))
                {
                    if (FPlatformTime::Seconds() < Deadline) return true;
                    FPlatformProcess::TerminateProc(OwnedProcess, true);
                }
                FPlatformProcess::CloseProc(OwnedProcess);
                return false;
            }), .2f);
    }
    State = TEXT("stopped");
}

void UFittoryRuntimeSubsystem::Deinitialize()
{
    StopRuntime();
    Super::Deinitialize();
}
