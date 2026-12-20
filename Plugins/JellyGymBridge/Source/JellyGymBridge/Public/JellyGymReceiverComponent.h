#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "JellyGymMotionFilter.h"
#include "JellyGymReceiverComponent.generated.h"

class IWebSocket;
struct FJellyGymInbox;
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FJellyGymRepetitions, int32, Delta);

UCLASS(ClassGroup=(Input), meta=(BlueprintSpawnableComponent))
class JELLYGYMBRIDGE_API UJellyGymReceiverComponent : public UActorComponent
{
    GENERATED_BODY()
public:
    UJellyGymReceiverComponent();
    UFUNCTION(BlueprintCallable, Category="JellyGym") void Connect();
    UFUNCTION(BlueprintCallable, Category="JellyGym") void Disconnect();
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="JellyGym") FString ServerUrl = TEXT("ws://127.0.0.1:8766");
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="JellyGym", meta=(ClampMin="0.01")) float SmoothSeconds = 0.08f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="JellyGym", meta=(ClampMin="0.05")) float TimeoutSeconds = 0.5f;
    // Test scaffolding must be explicitly enabled before mock/replay/baseline events fire.
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="JellyGym") bool bAllowDemoEvents = false;
    UPROPERTY(BlueprintReadOnly, Category="JellyGym") bool bConnected = false;
    UPROPERTY(BlueprintReadOnly, Category="JellyGym") bool bMotionValid = false;
    UPROPERTY(BlueprintReadOnly, Category="JellyGym") bool bRecognitionValid = false;
    UPROPERTY(BlueprintReadOnly, Category="JellyGym") bool bQualityAssessed = false;
    UPROPERTY(BlueprintReadOnly, Category="JellyGym") float SmoothedMotion = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="JellyGym") float SourceAgeMs = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="JellyGym") FString Phase;
    UPROPERTY(BlueprintReadOnly, Category="JellyGym") FString RecognitionMode;
    UPROPERTY(BlueprintReadOnly, Category="JellyGym") int32 RepetitionCount = 0;
    // Delta updates totals once. Do not replay Delta separate animation montages.
    UPROPERTY(BlueprintAssignable, Category="JellyGym") FJellyGymRepetitions OnRepetitions;
    virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
protected:
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
private:
    void Consume(const FString& Message);
    void Invalidate();
    TSharedPtr<IWebSocket> Socket;
    TSharedPtr<FJellyGymInbox, ESPMode::ThreadSafe> Inbox;
    FString Session;
    int64 Sequence = -1;
    double ExpiresAt = 0.;
    double SourceTime = -1.;
    float TargetMotion = 0.f;
    FJellyGymMotionFilter MotionFilter;
    bool bBaselineNextPacket = true;
};
