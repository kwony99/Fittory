#pragma once
#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "FittoryCameraWidget.generated.h"

class UFittoryReceiverComponent;
class UImage;
class UTextBlock;
class UProgressBar;

// Native demo HUD: no binary Widget Blueprint required. Replace with your own UMG later.
UCLASS()
class JELLYGYMBRIDGE_API UFittoryCameraWidget : public UUserWidget
{
    GENERATED_BODY()
public:
    UPROPERTY(BlueprintReadWrite, Category="Fittory") TObjectPtr<UFittoryReceiverComponent> Receiver;
    UPROPERTY(BlueprintReadWrite, Category="Fittory") FString Heading;
    UPROPERTY(BlueprintReadWrite, Category="Fittory") FString StatusOverride;
protected:
    virtual TSharedRef<SWidget> RebuildWidget() override;
    virtual void NativeTick(const FGeometry& Geometry, float DeltaTime) override;
private:
    UPROPERTY(Transient) TObjectPtr<UImage> CameraImage;
    UPROPERTY(Transient) TObjectPtr<UTextBlock> TitleText;
    UPROPERTY(Transient) TObjectPtr<UTextBlock> CountText;
    UPROPERTY(Transient) TObjectPtr<UTextBlock> FeedbackText;
    UPROPERTY(Transient) TObjectPtr<UTextBlock> CameraStatus;
    UPROPERTY(Transient) TObjectPtr<UProgressBar> ProgressBar;
    // Short packet gaps must not blink the panel; hold the last good frame/text.
    float StaleSeconds = 0.f;
    FString HeldFeedback;
};
