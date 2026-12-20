#include "JellyCameraPanelWidget.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Components/Widget.h"
#include "Engine/GameInstance.h"
#include "Engine/Texture2D.h"

void UJellyCameraPanelWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	UGameInstance* GameInstance = GetGameInstance();
	UJellyCameraFeedSubsystem* Feed = GameInstance ? GameInstance->GetSubsystem<UJellyCameraFeedSubsystem>() : nullptr;
	if (!Feed)
	{
		return;
	}

	UTexture2D* Texture = Feed->GetCameraTexture();
	if (CameraImage && Texture && ShownTexture.Get() != Texture)
	{
		CameraImage->SetBrushFromTexture(Texture, true);
		ShownTexture = Texture;
	}
	const bool bLive = Feed->IsCameraLive();
	if (CameraImage)
	{
		CameraImage->SetVisibility(bLive ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Hidden);
	}
	if (WaitingPanel)
	{
		WaitingPanel->SetVisibility(bLive ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	}

	const EJellyPoseState State = Feed->GetPoseState();
	if (!bStateSent || State != ShownState)
	{
		ShownState = State;
		bStateSent = true;
		OnPoseStateChanged(State);
	}
	if (TrackingBadge)
	{
		TrackingBadge->SetVisibility(State == EJellyPoseState::Tracking ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	}
	if (StatusText)
	{
		FText Text;
		switch (State)
		{
		case EJellyPoseState::Calibrating:
			Text = Feed->IsBodyVisible()
				? FText::Format(CalibratingText, FText::AsNumber(FMath::Max(0, FMath::CeilToInt(Feed->GetCalibrationRemaining()))))
				: CalibratingNoBodyText;
			break;
		case EJellyPoseState::Lost:
			Text = LostText;
			break;
		case EJellyPoseState::Tracking:
			Text = TrackingText;
			break;
		default:
			Text = NoCameraText;
			break;
		}
		StatusText->SetText(Text);
		StatusText->SetVisibility(Text.IsEmpty() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	}

	const int32 Events = Feed->GetEventCount();
	if (!bEventsInit)
	{
		bEventsInit = true;
		SeenEvents = Events;
	}
	else if (Events != SeenEvents)
	{
		SeenEvents = Events;
		OnActionRecognized(Feed->GetLastEventText());
	}
}
