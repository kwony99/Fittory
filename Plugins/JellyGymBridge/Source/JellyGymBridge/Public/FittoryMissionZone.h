#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FittoryMissionZone.generated.h"

class UBoxComponent;
class UPrimitiveComponent;
class UFittoryReceiverComponent;
class UFittoryCameraWidget;
class APawn;
class ACharacter;
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FFittoryZoneSignal);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FFittoryZoneError, FString, Message);

// Single local player, one active exercise station per world. Source-only drop-in actor.
UCLASS()
class JELLYGYMBRIDGE_API AFittoryMissionZone : public AActor
{
    GENERATED_BODY()
public:
    AFittoryMissionZone();
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Fittory") TObjectPtr<UBoxComponent> Trigger;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Fittory") TObjectPtr<UFittoryReceiverComponent> Receiver;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Fittory") FString Exercise = TEXT("squat");
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Fittory", meta=(ClampMin="1", ClampMax="100")) int32 TargetReps = 5;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Fittory") bool bShowCameraHUD = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Fittory") bool bLockCharacterMovement = true;
    // Optional simple door/barrier: disable collision on completion; use delegate for animated doors.
    UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category="Fittory") TObjectPtr<AActor> GateActor;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Fittory") bool bHideGateOnComplete = true;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bMissionRunning = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bCompleted = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString ActiveMissionId;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString LastError;
    UPROPERTY(BlueprintAssignable, Category="Fittory") FFittoryZoneSignal OnMissionEntered;
    UPROPERTY(BlueprintAssignable, Category="Fittory") FFittoryZoneSignal OnMissionStarted;
    UPROPERTY(BlueprintAssignable, Category="Fittory") FFittoryZoneSignal OnMissionCompleted;
    UPROPERTY(BlueprintAssignable, Category="Fittory") FFittoryZoneError OnMissionFailed;
    UFUNCTION(BlueprintCallable, Category="Fittory") bool StartForPlayer(APawn* Player);
    UFUNCTION(BlueprintCallable, Category="Fittory") void CancelMission();
    virtual void Tick(float DeltaSeconds) override;
protected:
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    UFUNCTION() void EnterZone(UPrimitiveComponent* Component, AActor* Other, UPrimitiveComponent* OtherComponent,
                             int32 BodyIndex, bool bSweep, const FHitResult& Hit);
    void Finish(bool bSuccess, const FString& Error);
    void RestoreMovement();
    void CleanupHUD();
    UPROPERTY(Transient) TObjectPtr<UFittoryCameraWidget> HUD;
    UPROPERTY(Transient) TObjectPtr<ACharacter> LockedCharacter;
    uint8 SavedMovementMode = 0;
    uint8 SavedCustomMode = 0;
    FString PendingRequest;
    double StartedAt = 0., SentAt = 0., LastFreshAt = 0., RetryAt = 0., CleanupAt = 0.;
};
