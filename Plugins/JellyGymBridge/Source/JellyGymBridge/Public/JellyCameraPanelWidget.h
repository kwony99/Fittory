#pragma once
#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "JellyCameraFeedSubsystem.h"
#include "JellyCameraPanelWidget.generated.h"

class UImage;
class UTextBlock;
class UWidget;
class UTexture2D;

/**
 * Parent class for the camera panel Widget Blueprint (WBP_CameraPanel).
 * In the Widget Blueprint, name the widgets like this and they are filled automatically every frame:
 *   CameraImage   (Image, required)      - the webcam picture with the pose skeleton
 *   StatusText    (Text, optional)       - Korean guide text (calibration countdown, step back, ...)
 *   TrackingBadge (any widget, optional) - shown only while the body is recognised
 *   WaitingPanel  (any widget, optional) - shown while there is no camera picture yet
 * The guide texts below can be changed in Class Defaults. Use {0} in CalibratingText for the countdown.
 */
UCLASS(Abstract)
class JELLYGYMBRIDGE_API UJellyCameraPanelWidget : public UUserWidget
{
	GENERATED_BODY()
public:
	UPROPERTY(BlueprintReadOnly, Category = "Jelly|Camera", meta = (BindWidget)) TObjectPtr<UImage> CameraImage;
	UPROPERTY(BlueprintReadOnly, Category = "Jelly|Camera", meta = (BindWidgetOptional)) TObjectPtr<UTextBlock> StatusText;
	UPROPERTY(BlueprintReadOnly, Category = "Jelly|Camera", meta = (BindWidgetOptional)) TObjectPtr<UWidget> TrackingBadge;
	UPROPERTY(BlueprintReadOnly, Category = "Jelly|Camera", meta = (BindWidgetOptional)) TObjectPtr<UWidget> WaitingPanel;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jelly|Camera")
	FText NoCameraText = FText::FromString(TEXT("\uCE74\uBA54\uB77C \uC900\uBE44 \uC911\u2026"));
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jelly|Camera")
	FText CalibratingText = FText::FromString(TEXT("\uAC00\uB9CC\uD788 \uC11C \uC788\uC5B4 \uC8FC\uC138\uC694  {0}"));
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jelly|Camera")
	FText CalibratingNoBodyText = FText::FromString(TEXT("\uBAB8 \uC804\uCCB4\uAC00 \uD654\uBA74\uC5D0 \uBCF4\uC774\uAC8C \uC11C \uC8FC\uC138\uC694"));
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jelly|Camera")
	FText LostText = FText::FromString(TEXT("\uBAB8 \uC804\uCCB4\uAC00 \uBCF4\uC774\uAC8C \uB4A4\uB85C \uBB3C\uB7EC\uB098 \uC8FC\uC138\uC694"));
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jelly|Camera")
	FText TrackingText;

	/** Current state shown by this panel. */
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") EJellyPoseState GetShownPoseState() const { return ShownState; }

	/** Called when the pose state changes (for panel animations in the Widget Blueprint). */
	UFUNCTION(BlueprintImplementableEvent, Category = "Jelly|Camera") void OnPoseStateChanged(EJellyPoseState NewState);
	/** Called when Python recognised an action (text such as "STRETCH LEFT", "REP +1", "TWIST +1"). */
	UFUNCTION(BlueprintImplementableEvent, Category = "Jelly|Camera") void OnActionRecognized(const FString& ActionText);

protected:
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	TWeakObjectPtr<UTexture2D> ShownTexture;
	EJellyPoseState ShownState = EJellyPoseState::NoCamera;
	bool bStateSent = false;
	int32 SeenEvents = 0;
	bool bEventsInit = false;
};
