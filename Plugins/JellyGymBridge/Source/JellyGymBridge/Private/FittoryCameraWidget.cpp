#include "FittoryCameraWidget.h"
#include "FittoryReceiverComponent.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Border.h"
#include "Components/VerticalBox.h"
#include "Components/SizeBox.h"
#include "Components/ScaleBox.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Components/ProgressBar.h"

TSharedRef<SWidget> UFittoryCameraWidget::RebuildWidget()
{
    if (!WidgetTree) WidgetTree = NewObject<UWidgetTree>(this, TEXT("WidgetTree"));
    if (!WidgetTree->RootWidget)
    {
        auto* Root = WidgetTree->ConstructWidget<UCanvasPanel>();
        WidgetTree->RootWidget = Root;
        auto* Border = WidgetTree->ConstructWidget<UBorder>();
        Border->SetBrushColor(FLinearColor(.025f, .035f, .055f, .94f));
        Border->SetPadding(FMargin(16.f));
        auto* CanvasSlot = Root->AddChildToCanvas(Border);
        CanvasSlot->SetAnchors(FAnchors(1.f, 0.f));
        CanvasSlot->SetAlignment(FVector2D(1.f, 0.f));
        CanvasSlot->SetPosition(FVector2D(-24.f, 80.f));
        CanvasSlot->SetAutoSize(true);
        auto* Width = WidgetTree->ConstructWidget<USizeBox>();
        Width->SetWidthOverride(560.f);
        Border->SetContent(Width);
        auto* Column = WidgetTree->ConstructWidget<UVerticalBox>();
        Width->SetContent(Column);
        TitleText = WidgetTree->ConstructWidget<UTextBlock>();
        Column->AddChildToVerticalBox(TitleText);
        CountText = WidgetTree->ConstructWidget<UTextBlock>();
        Column->AddChildToVerticalBox(CountText);
        auto* PictureSize = WidgetTree->ConstructWidget<USizeBox>();
        PictureSize->SetHeightOverride(360.f);
        Column->AddChildToVerticalBox(PictureSize);
        auto* Fit = WidgetTree->ConstructWidget<UScaleBox>();
        Fit->SetStretch(EStretch::ScaleToFit);
        PictureSize->SetContent(Fit);
        CameraImage = WidgetTree->ConstructWidget<UImage>();
        Fit->SetContent(CameraImage);
        CameraStatus = WidgetTree->ConstructWidget<UTextBlock>();
        CameraStatus->SetAutoWrapText(true);
        Column->AddChildToVerticalBox(CameraStatus);
        ProgressBar = WidgetTree->ConstructWidget<UProgressBar>();
        Column->AddChildToVerticalBox(ProgressBar);
        FeedbackText = WidgetTree->ConstructWidget<UTextBlock>();
        FeedbackText->SetAutoWrapText(true);
        Column->AddChildToVerticalBox(FeedbackText);
    }
    return Super::RebuildWidget();
}

void UFittoryCameraWidget::NativeTick(const FGeometry& Geometry, float Dt)
{
    Super::NativeTick(Geometry, Dt);
    if (!TitleText || !IsValid(Receiver)) return;
    TitleText->SetText(FText::FromString(Heading));
    // A packet gap of a few hundred ms is normal on a laptop; only a real dropout
    // (>1.5 s) should change what the panel shows. Counting/judgement is unaffected:
    // this grace is display-only and never feeds repetitions or tracking decisions.
    StaleSeconds = Receiver->bFresh ? 0.f : StaleSeconds+Dt;
    const bool Live = StaleSeconds < 1.5f;
    if (Receiver->bFresh && Receiver->bPreviewValid && Receiver->CameraTexture)
        CameraImage->SetBrushFromTexture(Receiver->CameraTexture, true);
    const bool ShowPicture = Live && Receiver->CameraTexture != nullptr;
    CameraImage->SetVisibility(ShowPicture ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Hidden);
    CameraStatus->SetText(FText::FromString(ShowPicture ? TEXT("LIVE CAMERA") : TEXT("카메라 연결을 기다리고 있어요.")));
    const bool ShowState = StatusOverride.IsEmpty() && Live;
    CountText->SetText(FText::FromString(ShowState
        ? FString::Printf(TEXT("%d / %d"), Receiver->AcceptedRepetitions, Receiver->TargetRepetitions) : TEXT("-- / --")));
    ProgressBar->SetPercent(ShowState ? Receiver->Progress : 0.f);
    if (Receiver->bFresh && !Receiver->Feedback.IsEmpty()) HeldFeedback = Receiver->Feedback;
    FeedbackText->SetText(FText::FromString(!StatusOverride.IsEmpty() ? StatusOverride :
        Live && !HeldFeedback.IsEmpty() ? HeldFeedback : TEXT("연결을 확인하고 있어요. 잠시 기다려 주세요.")));
}
