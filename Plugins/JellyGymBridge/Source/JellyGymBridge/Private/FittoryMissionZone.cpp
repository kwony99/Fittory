#include "FittoryMissionZone.h"
#include "FittoryReceiverComponent.h"
#include "FittoryCameraWidget.h"
#include "FittoryRuntimeSubsystem.h"
#include "Engine/GameInstance.h"
#include "Components/BoxComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "HAL/PlatformTime.h"

AFittoryMissionZone::AFittoryMissionZone()
{
    PrimaryActorTick.bCanEverTick = true;
    Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("MissionTrigger"));
    SetRootComponent(Trigger);
    Trigger->SetBoxExtent(FVector(120.f, 120.f, 150.f));
    Trigger->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Trigger->SetCollisionResponseToAllChannels(ECR_Ignore);
    Trigger->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
    Trigger->SetGenerateOverlapEvents(true);
    Trigger->OnComponentBeginOverlap.AddDynamic(this, &AFittoryMissionZone::EnterZone);
    Receiver = CreateDefaultSubobject<UFittoryReceiverComponent>(TEXT("ExerciseReceiver"));
    Receiver->ServerUrl = TEXT("ws://127.0.0.1:8768");
    Receiver->ProtocolName = TEXT("fittory.exercise.v1");
    AddTickPrerequisiteComponent(Receiver);
}

void AFittoryMissionZone::EnterZone(UPrimitiveComponent* Component, AActor* Other,
    UPrimitiveComponent* OtherComponent, int32 BodyIndex, bool bSweep, const FHitResult& Hit)
{
    if (APawn* Player = Cast<APawn>(Other)) StartForPlayer(Player);
}

bool AFittoryMissionZone::StartForPlayer(APawn* Player)
{
    if (!IsValid(Player) || !Player->IsLocallyControlled() || !Player->IsPlayerControlled()
        || bCompleted || bMissionRunning) return false;
    if ((Exercise != TEXT("squat") && Exercise != TEXT("lunge")) || TargetReps < 1 || TargetReps > 100)
    {
        LastError = TEXT("Exercise must be squat/lunge and TargetReps must be 1..100.");
        OnMissionFailed.Broadcast(LastError);
        return false;
    }
    for (TActorIterator<AFittoryMissionZone> It(GetWorld()); It; ++It)
        if (*It != this && It->bMissionRunning) return false;
    for (TActorIterator<AFittoryMissionZone> It(GetWorld()); It; ++It)
        if (*It != this)
        {
            It->CleanupHUD(); It->Receiver->Disconnect(); It->CleanupAt = 0.;
        }
    CleanupHUD();
    CleanupAt = 0.;
    if (auto* Runtime = GetGameInstance()->GetSubsystem<UFittoryRuntimeSubsystem>())
        if (Runtime->bAutoStart && (Runtime->State == TEXT("error") || Runtime->State == TEXT("stopped")))
            Runtime->StartRuntime();
    bMissionRunning = true;
    ActiveMissionId.Reset(); PendingRequest.Reset(); LastError.Reset();
    StartedAt = LastFreshAt = FPlatformTime::Seconds();
    RetryAt = StartedAt + 2.;
    Receiver->Connect();
    if (bLockCharacterMovement)
    {
        LockedCharacter = Cast<ACharacter>(Player);
        if (LockedCharacter && LockedCharacter->GetCharacterMovement())
        {
            auto* Movement = LockedCharacter->GetCharacterMovement();
            SavedMovementMode = static_cast<uint8>(Movement->MovementMode.GetValue());
            SavedCustomMode = Movement->CustomMovementMode;
            Movement->StopMovementImmediately();
            Movement->DisableMovement();
        }
    }
    const auto* CameraPolicy = GetGameInstance()->GetSubsystem<UFittoryRuntimeSubsystem>();
    if (bShowCameraHUD && CameraPolicy && CameraPolicy->bAllowCameraHUD)
    {
        if (auto* PC = Cast<APlayerController>(Player->GetController()))
        {
            HUD = CreateWidget<UFittoryCameraWidget>(PC, UFittoryCameraWidget::StaticClass());
            if (HUD)
            {
                HUD->Receiver = Receiver;
                HUD->Heading = Exercise == TEXT("squat") ? TEXT("스쿼트 미션") : TEXT("제자리 런지 미션");
                HUD->StatusOverride = TEXT("운동 미션을 준비하고 있어요.");
                HUD->AddToViewport(50);
                HUD->SetVisibility(ESlateVisibility::HitTestInvisible);
            }
        }
    }
    OnMissionEntered.Broadcast();
    return true;
}

void AFittoryMissionZone::Tick(float Dt)
{
    Super::Tick(Dt);
    const double Now = FPlatformTime::Seconds();
    if (!bMissionRunning)
    {
        if (CleanupAt > 0. && Now >= CleanupAt)
        {
            CleanupHUD(); Receiver->Disconnect(); CleanupAt = 0.;
        }
        return;
    }
    const auto* Runtime = GetGameInstance()->GetSubsystem<UFittoryRuntimeSubsystem>();
    if (Runtime && Runtime->bAutoStart && Runtime->State == TEXT("error"))
    {
        Finish(false, Runtime->LastError);
        return;
    }
    // Allow a full connection window AFTER a long model/camera startup.
    if (Runtime && Runtime->State == TEXT("starting")) StartedAt = Now;
    if (!Receiver->bAutoReconnect && !Receiver->bConnected && Now >= RetryAt)
    {
        Receiver->Connect();
        RetryAt = Now + 2.;
    }
    if (Receiver->bFresh)
    {
        LastFreshAt = Now;
        if (ActiveMissionId.IsEmpty() && PendingRequest.IsEmpty())
        {
            PendingRequest = Receiver->StartScene(Exercise, TargetReps);
            if (!PendingRequest.IsEmpty()) SentAt = Now;
        }
        if (!PendingRequest.IsEmpty() && Receiver->LastRequestId == PendingRequest)
        {
            if (!Receiver->bLastRequestOK)
            {
                Finish(false, Receiver->LastRequestError);
                return;
            }
            if (Receiver->LastRequestMissionId.IsEmpty() || Receiver->LastRequestMissionId != Receiver->MissionId
                || Receiver->ExpectedExercise != Exercise || Receiver->TargetRepetitions != TargetReps)
            {
                Finish(false, TEXT("Mission changed before start acknowledgement. Retry this zone."));
                return;
            }
            ActiveMissionId = Receiver->LastRequestMissionId;
            PendingRequest.Reset();
            if (HUD) HUD->StatusOverride.Reset();
            OnMissionStarted.Broadcast();
            if (!bMissionRunning) return; // A Blueprint handler may cancel.
        }
        if (!ActiveMissionId.IsEmpty())
        {
            if (Receiver->MissionId != ActiveMissionId)
            {
                Finish(false, TEXT("Python restarted or another controller changed the mission. Retry this zone."));
                return;
            }
            // State-based completion also works if the event was missed during reconnect.
            if (Receiver->Stage == TEXT("complete") && Receiver->AcceptedRepetitions >= TargetReps)
            {
                Finish(true, TEXT(""));
                return;
            }
        }
    }
    if (!PendingRequest.IsEmpty() && Now-SentAt > 5.)
        Finish(false, TEXT("Mission start response timed out. Check Python and retry this zone."));
    else if (ActiveMissionId.IsEmpty() && Now-StartedAt > 10.
        && !(Runtime && Runtime->State == TEXT("starting")))
        Finish(false, TEXT("AI connection is not ready. Check Saved/Fittory/Runtime logs and retry this zone."));
    else if (!ActiveMissionId.IsEmpty() && Now-LastFreshAt > 15.)
        Finish(false, TEXT("Camera connection lost. Check Python and retry this zone."));
}

void AFittoryMissionZone::RestoreMovement()
{
    if (IsValid(LockedCharacter) && LockedCharacter->GetCharacterMovement())
        LockedCharacter->GetCharacterMovement()->SetMovementMode(static_cast<EMovementMode>(SavedMovementMode), SavedCustomMode);
    LockedCharacter = nullptr;
}

void AFittoryMissionZone::Finish(bool bSuccess, const FString& Error)
{
    if (!bMissionRunning) return;
    bMissionRunning = false;
    LastError = Error;
    RestoreMovement();
    CleanupAt = FPlatformTime::Seconds() + 3.;
    if (bSuccess)
    {
        bCompleted = true; // Set before callbacks to prevent duplicate completion.
        if (IsValid(GateActor) && GateActor != this)
        {
            GateActor->SetActorEnableCollision(false);
            if (bHideGateOnComplete) GateActor->SetActorHiddenInGame(true);
        }
        OnMissionCompleted.Broadcast();
    }
    else
    {
        if (Receiver->bFresh && !ActiveMissionId.IsEmpty() && Receiver->MissionId == ActiveMissionId)
            Receiver->SendAction(TEXT("leave_scene"));
        if (HUD) HUD->StatusOverride = TEXT("AI 연결 실패: ") + Error;
        UE_LOG(LogTemp, Warning, TEXT("Fittory mission: %s"), *Error);
        OnMissionFailed.Broadcast(Error);
    }
}

void AFittoryMissionZone::CancelMission()
{
    Finish(false, TEXT("Mission cancelled."));
}

void AFittoryMissionZone::CleanupHUD()
{
    if (HUD) { HUD->RemoveFromParent(); HUD = nullptr; }
}

void AFittoryMissionZone::EndPlay(const EEndPlayReason::Type Reason)
{
    if (bMissionRunning && Receiver->bFresh && !ActiveMissionId.IsEmpty() && Receiver->MissionId == ActiveMissionId)
        Receiver->SendAction(TEXT("leave_scene"));
    RestoreMovement();
    CleanupHUD();
    Receiver->Disconnect();
    Super::EndPlay(Reason);
}
