#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "JellyGymMotionFilter.h"
#include "FittoryReceiverComponent.generated.h"

class IWebSocket;
class UTexture2D;
class FJsonObject;
struct FFittoryInbox;

// Per-attempt values: do not read the latest QualityDecision for an older event.
USTRUCT(BlueprintType)
struct JELLYGYMBRIDGE_API FFittoryExerciseResult
{
    GENERATED_BODY()
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString EventId;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString MissionId;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString Type;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString Decision;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString Reason;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString FeedbackCode;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString Message;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString ExpectedExercise;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString RecognizedExercise;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") int32 AcceptedRepetitions = 0;
};
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FFittoryExerciseResultEvent, const FFittoryExerciseResult&, Result);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FFittoryEvent, FString, Type, FString, Action, FString, Reason, FString, MissionId);

// Source implementation; compile and package with the project's actual UE version.
UCLASS(ClassGroup=(Input), meta=(BlueprintSpawnableComponent))
class JELLYGYMBRIDGE_API UFittoryReceiverComponent : public UActorComponent
{
    GENERATED_BODY()
public:
    UFittoryReceiverComponent();
    UFUNCTION(BlueprintCallable, Category="Fittory") void Connect();
    UFUNCTION(BlueprintCallable, Category="Fittory") void Disconnect();
    // Optional positive targets override config; use 0 to keep Python settings.
    UFUNCTION(BlueprintCallable, Category="Fittory") FString StartScene(FString NewSceneId, int32 TargetReps = 0, float TargetHoldSeconds = 0.f);
    // exercise.v1: pause, resume, recalibrate, restart. squat.v1 also supports demo_finished.
    // Returns request_id, empty if not ready to send; receipt is confirmed separately.
    UFUNCTION(BlueprintCallable, Category="Fittory") FString SendAction(FString Action);
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Fittory") FString ServerUrl = TEXT("ws://127.0.0.1:8767");
    // New squat/stationary-lunge runner: port 8768 and fittory.exercise.v1.
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Fittory") FString ProtocolName = TEXT("fittory.squat.v1");
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Fittory") float SmoothSeconds = .08f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Fittory") bool bAutoReconnect = true;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bConnected = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bFresh = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bTrackingValid = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bInputEnabled = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bShowDemo = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bLowPose = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bPreviewValid = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString SceneId;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString MissionId;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString Stage;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString Phase;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString Feedback;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString QualityDecision;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString ExpectedExercise;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString RecognizedExercise;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") int32 AttemptedRepetitions = 0;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") int32 RejectedRepetitions = 0;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") int32 UncertainRepetitions = 0;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") int32 WrongExerciseRepetitions = 0;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") int32 TargetRepetitions = 0;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") float DepthProgress = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bDepthReached = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") float LastModelScore = -1.f;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") float Progress = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") float HoldSeconds = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") float SmoothedCrouch = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") int32 AcceptedRepetitions = 0;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString LastRequestId;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString LastRequestMissionId;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") bool bLastRequestOK = false;
    UPROPERTY(BlueprintReadOnly, Category="Fittory") FString LastRequestError;
    UPROPERTY(Transient, BlueprintReadOnly, Category="Fittory") UTexture2D* CameraTexture = nullptr;
    // Events are deduplicated. Reconnect establishes a baseline, never replays actions.
    UPROPERTY(BlueprintAssignable, Category="Fittory") FFittoryEvent OnFittoryEvent;
    // One callback per assessed/ignored/interrupted movement, not per video frame.
    UPROPERTY(BlueprintAssignable, Category="Fittory") FFittoryExerciseResultEvent OnExerciseResult;
    virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
protected:
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
private:
    FString Send(const TSharedRef<FJsonObject>& Command);
    void Consume(const FString& Message);
    void UpdatePreview(const TSharedPtr<FJsonObject>& Packet);
    void Invalidate();
    TSharedPtr<IWebSocket> Socket;
    TSharedPtr<FFittoryInbox, ESPMode::ThreadSafe> Inbox;
    FString SessionId;
    int64 Sequence = -1;
    int64 LastEventSequence = 0;
    int64 PreviewFrame = -1;
    double ExpiresAt = 0.;
    double SourceTime = -1.;
    float TargetCrouch = 0.f;
    FJellyGymMotionFilter MotionFilter;
    bool bBaseline = true;
    bool bWantsConnection = false;
    double ReconnectAt = 0.;
};
