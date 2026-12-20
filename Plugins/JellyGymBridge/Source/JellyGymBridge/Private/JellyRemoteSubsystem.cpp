// UJellyRemoteSubsystem - exhibition remote control (see header). Non-ASCII text is stored as universal character escapes.
#include "JellyRemoteSubsystem.h"
#include "JellyRemoteNavCore.h"
#include "JellyExhibitReset.h"

#include "Framework/Application/SlateApplication.h"
#include "Framework/Application/IInputProcessor.h"
#include "GenericPlatform/ICursor.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SViewport.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Fonts/FontMeasure.h"
#include "Styling/CoreStyle.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Brushes/SlateColorBrush.h"
#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetTree.h"
#include "UObject/UObjectIterator.h"
#include "UObject/UnrealType.h"
#include "Blueprint/GameViewportSubsystem.h"
#include "Components/Button.h"
#include "Components/Slider.h"
#include "Components/CheckBox.h"
#include "Components/ScrollBox.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SaveGame.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "EngineUtils.h"

DEFINE_LOG_CATEGORY(LogJellyRemote);

// ------------------------------------------------------------------ input pre-processor
class FJellyRemoteInput : public IInputProcessor
{
public:
	explicit FJellyRemoteInput(UJellyRemoteSubsystem* InOwner) : Owner(InOwner) {}
	virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override
	{
		UJellyRemoteSubsystem* S = Owner.Get();
		return S ? S->HandleKeyDown(InKeyEvent) : false;
	}
	virtual bool HandleKeyUpEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override
	{
		UJellyRemoteSubsystem* S = Owner.Get();
		return S ? S->HandleKeyUp(InKeyEvent) : false;
	}
	virtual bool HandleMouseMoveEvent(FSlateApplication& SlateApp, const FPointerEvent& MouseEvent) override
	{
		if (UJellyRemoteSubsystem* S = Owner.Get())
		{
			S->HandleMouseMove(MouseEvent);
		}
		return false;
	}
	virtual const TCHAR* GetDebugName() const override { return TEXT("JellyRemote"); }

private:
	TWeakObjectPtr<UJellyRemoteSubsystem> Owner;
};

// ------------------------------------------------------------------ overlay (frame, key log, next-visitor notice)
class SJellyRemoteOverlay : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SJellyRemoteOverlay) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs)
	{
		SetVisibility(EVisibility::HitTestInvisible);
	}
	void SetFrameStyle(const FLinearColor& Color, float Width, float Radius, float InMargin)
	{
		FrameBrush = MakeShared<FSlateRoundedBoxBrush>(FLinearColor::Transparent, Radius, Color, Width);
		FrameColor = Color;
		Margin = InMargin;
	}

	bool bFrame = false;
	FSlateRect FrameAbs;
	float FrameAlpha = 1.f;
	bool bLog = false;
	TArray<FString> LogLines;
	float Dim = 0.f;
	FString Toast;

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(8.f, 8.f); }

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override
	{
		const FVector2D Full = AllottedGeometry.GetLocalSize();
		if (bFrame && FrameBrush.IsValid())
		{
			// FrameAbs comes from the button's GetCachedGeometry() = tick space (desktop: includes where the window sits on the
			// screen), AllottedGeometry here is paint space (window). Convert with this widget's own tick-space geometry, else the
			// frame is off by the window's position (12/15 build test: windowed game -> frame 320 px right / 150 px down).
			const FGeometry& Tick = GetTickSpaceGeometry();
			const FVector2D TL0 = Tick.AbsoluteToLocal(FVector2D(FrameAbs.Left, FrameAbs.Top));
			const FVector2D BR0 = Tick.AbsoluteToLocal(FVector2D(FrameAbs.Right, FrameAbs.Bottom));
			const FVector2D TL = TL0 - FVector2D(Margin, Margin);
			const FVector2D BR = BR0 + FVector2D(Margin, Margin);
			const FVector2D Sz = BR - TL;
			if (Sz.X > 1.f && Sz.Y > 1.f)
			{
				// outline only: like UMG Image, the tint passed here is the fill (transparent); the outline colour breathes
				FrameBrush->OutlineSettings.Color = FSlateColor(FLinearColor(FrameColor.R, FrameColor.G, FrameColor.B, FrameColor.A * FrameAlpha));
				FSlateDrawElement::MakeBox(OutDrawElements, LayerId,
					AllottedGeometry.ToPaintGeometry(FVector2f(Sz), FSlateLayoutTransform(FVector2f(TL))),
					FrameBrush.Get(), ESlateDrawEffect::None, FLinearColor::Transparent);
			}
		}
		if (bLog && LogLines.Num() > 0)
		{
			const FSlateFontInfo Font = FCoreStyle::GetDefaultFontStyle("Regular", 16);
			const float W = 620.f;
			const float LineH = 26.f;
			const float H = 20.f + LineH * LogLines.Num();
			const FVector2D Pos(Full.X - W - 24.f, 24.f);
			FSlateDrawElement::MakeBox(OutDrawElements, LayerId + 1,
				AllottedGeometry.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(FVector2f(Pos))),
				&WhiteBrush, ESlateDrawEffect::None, FLinearColor(0.f, 0.f, 0.f, 0.72f));
			for (int32 i = 0; i < LogLines.Num(); ++i)
			{
				const FVector2D LinePos = Pos + FVector2D(12.f, 10.f + LineH * i);
				FSlateDrawElement::MakeText(OutDrawElements, LayerId + 2,
					AllottedGeometry.ToPaintGeometry(FVector2f(W - 24.f, LineH), FSlateLayoutTransform(FVector2f(LinePos))),
					LogLines[i], Font, ESlateDrawEffect::None, FLinearColor::White);
			}
		}
		if (Dim > 0.001f)
		{
			FSlateDrawElement::MakeBox(OutDrawElements, LayerId + 3,
				AllottedGeometry.ToPaintGeometry(FVector2f(Full), FSlateLayoutTransform()),
				&WhiteBrush, ESlateDrawEffect::None, FLinearColor(0.f, 0.f, 0.f, FMath::Clamp(Dim, 0.f, 1.f)));
		}
		if (!Toast.IsEmpty())
		{
			const FSlateFontInfo Font = FCoreStyle::GetDefaultFontStyle("Bold", 40);
			FVector2D TS(600.f, 60.f);
			if (FSlateApplication::IsInitialized())
			{
				TS = FVector2D(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Toast, Font));
			}
			const FVector2D P = (Full - TS) * 0.5f;
			const FVector2D PS = P + FVector2D(2.f, 3.f);
			FSlateDrawElement::MakeText(OutDrawElements, LayerId + 4,
				AllottedGeometry.ToPaintGeometry(FVector2f(TS), FSlateLayoutTransform(FVector2f(PS))),
				Toast, Font, ESlateDrawEffect::None, FLinearColor(0.f, 0.f, 0.f, 0.8f));
			FSlateDrawElement::MakeText(OutDrawElements, LayerId + 5,
				AllottedGeometry.ToPaintGeometry(FVector2f(TS), FSlateLayoutTransform(FVector2f(P))),
				Toast, Font, ESlateDrawEffect::None, FLinearColor::White);
		}
		return LayerId + 5;
	}

private:
	TSharedPtr<FSlateRoundedBoxBrush> FrameBrush;
	FLinearColor FrameColor = FLinearColor::White;
	FSlateColorBrush WhiteBrush = FSlateColorBrush(FLinearColor::White);
	float Margin = 6.f;
};

// ------------------------------------------------------------------ helpers
namespace
{
	TArray<FString> SplitList(const FString& S)
	{
		TArray<FString> Out;
		S.ParseIntoArray(Out, TEXT(","), true);
		for (FString& X : Out)
		{
			X.TrimStartAndEndInline();
		}
		return Out;
	}

	void ToKeys(const TArray<FString>& Names, TArray<FKey>& Out)
	{
		for (const FString& N : Names)
		{
			const FKey K{FName(*N)};
			if (K.IsValid())
			{
				Out.AddUnique(K);
			}
			else
			{
				UE_LOG(LogJellyRemote, Warning, TEXT("JellyRemote: unknown key name '%s' in settings"), *N);
			}
		}
	}

	/** Mouse could press it: visible all the way up, enabled, not see-through, drawn. */
	bool IsPressable(const UWidget* W, const UUserWidget* Screen)
	{
		if (!W || !Screen)
		{
			return false;
		}
		if (W->GetVisibility() != ESlateVisibility::Visible)
		{
			return false;
		}
		float Opacity = 1.f;
		for (const UWidget* P = W; P; P = P->GetParent())
		{
			const ESlateVisibility V = P->GetVisibility();
			if (V == ESlateVisibility::Collapsed || V == ESlateVisibility::Hidden || (P != W && V == ESlateVisibility::HitTestInvisible))
			{
				return false;
			}
			if (!P->GetIsEnabled())
			{
				return false;
			}
			Opacity *= P->GetRenderOpacity();
		}
		const ESlateVisibility SV = Screen->GetVisibility();
		if (SV == ESlateVisibility::Collapsed || SV == ESlateVisibility::Hidden || SV == ESlateVisibility::HitTestInvisible || !Screen->GetIsEnabled())
		{
			return false;
		}
		Opacity *= Screen->GetRenderOpacity();
		if (Opacity < 0.05f)
		{
			return false;
		}
		if (!W->GetCachedWidget().IsValid())
		{
			return false;
		}
		const FVector2D Size = W->GetCachedGeometry().GetAbsoluteSize();
		return Size.X >= 2.f && Size.Y >= 2.f;
	}

	bool IsComboKey(const FKey& K)
	{
		const FString N = K.GetFName().ToString();
		if (N.Len() == 1 && FChar::IsAlpha(N[0]))
		{
			return true;
		}
		static const TCHAR* Others[] = {TEXT("Zero"), TEXT("One"), TEXT("Two"), TEXT("Three"), TEXT("Four"), TEXT("Five"), TEXT("Six"),
			TEXT("Seven"), TEXT("Eight"), TEXT("Nine"), TEXT("F1"), TEXT("F2"), TEXT("F3"), TEXT("F4"), TEXT("F5"), TEXT("F6"), TEXT("F7"), TEXT("F8")};
		for (const TCHAR* O : Others)
		{
			if (N == O)
			{
				return true;
			}
		}
		return false;
	}

	void PlayButtonSound(const FSlateSound& Sound)
	{
		if (FSlateApplication::IsInitialized())
		{
			FSlateApplication::Get().PlaySound(Sound);
		}
	}

	FJellyNavRect ToNav(const FSlateRect& R)
	{
		return FJellyNavRect{R.Left, R.Top, R.Right - R.Left, R.Bottom - R.Top};
	}

	/** ZOrder the widget was added to the viewport with (UGameViewportSubsystem::GetWidgetSlot, called through reflection). */
	int32 ViewportZOrder(UWidget* W)
	{
		UGameViewportSubsystem* VS = GEngine ? GEngine->GetEngineSubsystem<UGameViewportSubsystem>() : nullptr;
		UFunction* Fn = VS ? VS->FindFunction(TEXT("GetWidgetSlot")) : nullptr;
		if (!Fn || Fn->ParmsSize <= 0)
		{
			return 0;
		}
		uint8* Buf = (uint8*)FMemory_Alloca(Fn->ParmsSize);
		FMemory::Memzero(Buf, Fn->ParmsSize);
		for (TFieldIterator<FProperty> It(Fn); It && It->HasAnyPropertyFlags(CPF_Parm); ++It)
		{
			It->InitializeValue_InContainer(Buf);
		}
		int32 Z = 0;
		FObjectPropertyBase* WP = nullptr;
		FStructProperty* RP = nullptr;
		for (TFieldIterator<FProperty> It(Fn); It && It->HasAnyPropertyFlags(CPF_Parm); ++It)
		{
			if (It->HasAnyPropertyFlags(CPF_ReturnParm))
			{
				RP = CastField<FStructProperty>(*It);
			}
			else if (!WP)
			{
				WP = CastField<FObjectPropertyBase>(*It);
			}
		}
		if (WP && RP)
		{
			WP->SetObjectPropertyValue_InContainer(Buf, W);
			VS->ProcessEvent(Fn, Buf);
			if (const FIntProperty* ZP = CastField<FIntProperty>(RP->Struct->FindPropertyByName(TEXT("ZOrder"))))
			{
				Z = ZP->GetPropertyValue_InContainer(RP->ContainerPtrToValuePtr<void>(Buf));
			}
		}
		for (TFieldIterator<FProperty> It(Fn); It && It->HasAnyPropertyFlags(CPF_Parm); ++It)
		{
			It->DestroyValue_InContainer(Buf);
		}
		return Z;
	}
}

// ------------------------------------------------------------------ lifetime
void UJellyRemoteSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (UpKeys.Num() == 0) UpKeys = {TEXT("Up"), TEXT("Gamepad_DPad_Up")};
	if (DownKeys.Num() == 0) DownKeys = {TEXT("Down"), TEXT("Gamepad_DPad_Down")};
	if (LeftKeys.Num() == 0) LeftKeys = {TEXT("Left"), TEXT("Gamepad_DPad_Left")};
	if (RightKeys.Num() == 0) RightKeys = {TEXT("Right"), TEXT("Gamepad_DPad_Right")};
	if (AcceptKeys.Num() == 0) AcceptKeys = {TEXT("Enter"), TEXT("Gamepad_FaceButton_Bottom")};
	if (BackKeys.Num() == 0) BackKeys = {TEXT("BackSpace"), TEXT("Gamepad_FaceButton_Right")};
	if (BackKeysGameOnly.Num() == 0) BackKeysGameOnly = {TEXT("Escape")};
	if (IgnoreKeys.Num() == 0) IgnoreKeys = {TEXT("Tab")};
	if (BackNames.Num() == 0) BackNames = {TEXT("Btn_Back"), TEXT("Btn_X"), TEXT("Btn_Close"), TEXT("Btn_Exit"), TEXT("Btn_Resume"), TEXT("Btn_Pause")};

	ToKeys(UpKeys, KUp);
	ToKeys(DownKeys, KDown);
	ToKeys(LeftKeys, KLeft);
	ToKeys(RightKeys, KRight);
	ToKeys(AcceptKeys, KAccept);
	ToKeys(BackKeys, KBack);
	if (!GIsEditor)
	{
		ToKeys(BackKeysGameOnly, KBack);
	}
	ToKeys(IgnoreKeys, KIgnore);
	KReset = FKey(FName(*ResetKey));
	KKeyLog = FKey(FName(*KeyLogKey));
	{
		// "Ctrl+Alt+A" -> modifiers + key (remote hot-key button A also sends Ctrl+Alt+1 and Ctrl+Alt+F1: only A skips)
		TArray<FString> Parts;
		SkipChord.ParseIntoArray(Parts, TEXT("+"), true);
		for (FString P : Parts)
		{
			P.TrimStartAndEndInline();
			if (P.Equals(TEXT("Ctrl"), ESearchCase::IgnoreCase)) bSkipCtrl = true;
			else if (P.Equals(TEXT("Alt"), ESearchCase::IgnoreCase)) bSkipAlt = true;
			else if (P.Equals(TEXT("Shift"), ESearchCase::IgnoreCase)) bSkipShift = true;
			else KSkip = FKey(FName(*P));
		}
	}

	for (const FString& Line : ScreenRules)
	{
		TArray<FString> Parts;
		Line.ParseIntoArray(Parts, TEXT("|"), true);
		if (Parts.Num() == 0)
		{
			continue;
		}
		FRule R;
		for (int32 i = 1; i < Parts.Num(); ++i)
		{
			FString Key, Val;
			if (!Parts[i].Split(TEXT("="), &Key, &Val))
			{
				continue;
			}
			Key.TrimStartAndEndInline();
			if (Key == TEXT("first")) R.First = SplitList(Val);
			else if (Key == TEXT("back")) R.Back = SplitList(Val);
			else if (Key == TEXT("skip")) R.Skip = SplitList(Val);
			else if (Key == TEXT("modal")) R.Modal = SplitList(Val);
			else if (Key == TEXT("inset"))
			{
				// "Name:fx:fy": the button picture has transparent edges, the frame hugs the visible part
				for (const FString& N : SplitList(Val))
				{
					TArray<FString> Bits;
					N.ParseIntoArray(Bits, TEXT(":"), true);
					if (Bits.Num() == 3)
					{
						R.Inset.Add(Bits[0].TrimStartAndEnd(), FVector2D(FCString::Atof(*Bits[1]), FCString::Atof(*Bits[2])));
					}
				}
			}
			else if (Key == TEXT("nav"))
			{
				for (const FString& N : SplitList(Val))
				{
					FString From, To;
					if (N.Split(TEXT("="), &From, &To))
					{
						R.Nav.Add(From.TrimStartAndEnd(), To.TrimStartAndEnd());
					}
				}
			}
		}
		Rules.Add(Parts[0].TrimStartAndEnd(), R);
	}

	if (FSlateApplication::IsInitialized())
	{
		Input = MakeShared<FJellyRemoteInput>(this);
		FSlateApplication::Get().RegisterInputPreProcessor(Input, 0);
	}
	TickHandle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UJellyRemoteSubsystem::Tick));
	Log(FString::Printf(TEXT("ready (rules %d, editor %d, skip %s)"), Rules.Num(), GIsEditor ? 1 : 0, KSkip.IsValid() ? *SkipChord : TEXT("none")));
}

void UJellyRemoteSubsystem::Deinitialize()
{
	FTSTicker::GetCoreTicker().RemoveTicker(TickHandle);
	if (Input.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(Input);
	}
	Input.Reset();
	RestoreScale();
	if (UGameViewportClient* C = OverlayClient.Get())
	{
		if (Overlay.IsValid())
		{
			C->RemoveViewportWidgetContent(Overlay.ToSharedRef());
		}
	}
	Overlay.Reset();
	if (UGameViewportClient* C = CloseHookClient.Get())
	{
		C->OnWindowCloseRequested().Unbind();
	}
	Super::Deinitialize();
}

UWorld* UJellyRemoteSubsystem::GetGameWorld() const
{
	const UGameInstance* GI = GetGameInstance();
	return GI ? GI->GetWorld() : nullptr;
}

UGameViewportClient* UJellyRemoteSubsystem::GetViewportClient() const
{
	const UGameInstance* GI = GetGameInstance();
	return GI ? GI->GetGameViewportClient() : nullptr;
}

bool UJellyRemoteSubsystem::GameHasFocus() const
{
	if (!GIsEditor)
	{
		return true;
	}
	UGameViewportClient* C = GetViewportClient();
	if (!C || !FSlateApplication::IsInitialized())
	{
		return false;
	}
	const TSharedPtr<SViewport> VP = C->GetGameViewportWidget();
	if (!VP.IsValid())
	{
		return false;
	}
	const TSharedPtr<SWidget> VPW = VP;
	for (TSharedPtr<SWidget> W = FSlateApplication::Get().GetUserFocusedWidget(0); W.IsValid(); W = W->GetParentWidget())
	{
		if (W == VPW)
		{
			return true;
		}
	}
	return false;
}

// ------------------------------------------------------------------ screens
FString UJellyRemoteSubsystem::ScreenName(const UUserWidget* Screen)
{
	if (!Screen)
	{
		return FString();
	}
	FString N = Screen->GetClass()->GetName();
	N.RemoveFromEnd(TEXT("_C"));
	return N;
}

const UJellyRemoteSubsystem::FRule* UJellyRemoteSubsystem::RuleFor(const UUserWidget* Screen) const
{
	return Rules.Find(ScreenName(Screen));
}

void UJellyRemoteSubsystem::CollectCandidates(UUserWidget* Screen, const FRule* Rule, TArray<FCand>& Out) const
{
	Out.Reset();
	if (!Screen || !Screen->WidgetTree)
	{
		return;
	}
	Screen->WidgetTree->ForEachWidget([&](UWidget* W)
	{
		if (!W || !(W->IsA<UButton>() || W->IsA<USlider>() || W->IsA<UCheckBox>()))
		{
			return;
		}
		const FString N = W->GetName();
		if (Rule && Rule->Skip.Contains(N))
		{
			return;
		}
		if (!IsPressable(W, Screen))
		{
			return;
		}
		FCand C;
		C.Widget = W;
		C.Name = N;
		C.Rect = W->GetCachedGeometry().GetRenderBoundingRect();
		Out.Add(C);
	});
	// a menu inside the screen (pause menu): while one of its buttons shows, only its buttons can be chosen
	if (Rule && Rule->Modal.Num() > 0 && Out.ContainsByPredicate([Rule](const FCand& C) { return Rule->Modal.Contains(C.Name); }))
	{
		Out.RemoveAll([Rule](const FCand& C) { return !Rule->Modal.Contains(C.Name); });
	}
}

UUserWidget* UJellyRemoteSubsystem::RefreshTop()
{
	UWorld* World = GetGameWorld();
	UUserWidget* Best = nullptr;
	int32 BestZ = 0;
	int32 BlockZ = MIN_int32;
	if (World && bEnabled)
	{
		TArray<FCand> Tmp;
		for (TObjectIterator<UUserWidget> It; It; ++It)
		{
			UUserWidget* W = *It;
			if (!W || W->GetWorld() != World || !W->IsInViewport())
			{
				continue;
			}
			const int32 Z = ViewportZOrder(W);
			const ESlateVisibility V = W->GetVisibility();
			const bool bShown = V != ESlateVisibility::Collapsed && V != ESlateVisibility::Hidden && W->GetRenderOpacity() > 0.05f;
			if (bShown && BlockScreens.Contains(ScreenName(W)))
			{
				BlockZ = FMath::Max(BlockZ, Z);
				continue;
			}
			CollectCandidates(W, RuleFor(W), Tmp);
			if (Tmp.Num() == 0)
			{
				continue;
			}
			if (!Best || Z > BestZ || (Z == BestZ && W->GetUniqueID() > Best->GetUniqueID()))
			{
				Best = W;
				BestZ = Z;
			}
		}
		if (Best && BlockZ >= BestZ)
		{
			Best = nullptr;
		}
	}
	if (Best != Top.Get())
	{
		if (UUserWidget* Old = Top.Get())
		{
			if (UWidget* S = Selected.Get())
			{
				LastByScreen.Add(ScreenName(Old), S->GetName());
			}
		}
		RestoreScale();
		Selected.Reset();
		Top = Best;
		TopName = ScreenName(Best);
		TopChangedAt = FPlatformTime::Seconds();
		if (Best)
		{
			TArray<FCand> Cands;
			CollectCandidates(Best, RuleFor(Best), Cands);
			ChooseFirst(Best, Cands);
			Log(FString::Printf(TEXT("screen %s -> %s"), *TopName, Selected.IsValid() ? *Selected->GetName() : TEXT("-")));
		}
		else
		{
			Log(TEXT("screen none (keys go to the game)"));
		}
	}
	else if (Best)
	{
		// the chosen widget vanished (list closed, button hidden) -> choose again
		TArray<FCand> Cands;
		CollectCandidates(Best, RuleFor(Best), Cands);
		UWidget* Cur = Selected.Get();
		const bool bStill = Cur && Cands.ContainsByPredicate([Cur](const FCand& C) { return C.Widget.Get() == Cur; });
		if (!bStill)
		{
			ChooseFirst(Best, Cands);
		}
	}
	return Best;
}

FString UJellyRemoteSubsystem::LockerSkinButton() const
{
	if (!UGameplayStatics::DoesSaveGameExist(TEXT("Locker"), 0))
	{
		return TEXT("Btn_Card0");
	}
	USaveGame* SG = UGameplayStatics::LoadGameFromSlot(TEXT("Locker"), 0);
	if (!SG)
	{
		return TEXT("Btn_Card0");
	}
	if (const FNumericProperty* P = CastField<FNumericProperty>(SG->GetClass()->FindPropertyByName(TEXT("EquippedSkin"))))
	{
		const int64 V = P->GetSignedIntPropertyValue(P->ContainerPtrToValuePtr<void>(SG));
		return FString::Printf(TEXT("Btn_Card%lld"), V);
	}
	return TEXT("Btn_Card0");
}

void UJellyRemoteSubsystem::ChooseFirst(UUserWidget* Screen, const TArray<FCand>& Cands)
{
	if (Cands.Num() == 0)
	{
		Select(nullptr, false);
		return;
	}
	auto FindName = [&Cands](const FString& N) -> UWidget*
	{
		const FCand* C = Cands.FindByPredicate([&N](const FCand& X) { return X.Name == N; });
		return C ? C->Widget.Get() : nullptr;
	};
	if (const FString* Last = LastByScreen.Find(ScreenName(Screen)))
	{
		if (UWidget* W = FindName(*Last))
		{
			Select(W, false);
			return;
		}
	}
	if (const FRule* R = RuleFor(Screen))
	{
		for (FString N : R->First)
		{
			if (N == TEXT("%LockerSkin%"))
			{
				N = LockerSkinButton();
			}
			if (UWidget* W = FindName(N))
			{
				Select(W, false);
				return;
			}
		}
	}
	TArray<FJellyNavRect> Rects;
	for (const FCand& C : Cands)
	{
		Rects.Add(ToNav(C.Rect));
	}
	const int32 I = JellyPickTopLeft(Rects.GetData(), Rects.Num());
	Select(I >= 0 ? Cands[I].Widget.Get() : nullptr, false);
}

void UJellyRemoteSubsystem::RestoreScale()
{
	if (UWidget* W = ScaledWidget.Get())
	{
		W->SetRenderScale(ScaledOrig);
	}
	ScaledWidget.Reset();
}

void UJellyRemoteSubsystem::Select(UWidget* W, bool bSound)
{
	if (W && W == Selected.Get())
	{
		return;
	}
	RestoreScale();
	Selected = W;
	if (!W)
	{
		return;
	}
	ScaledOrig = W->GetRenderTransform().Scale;
	W->SetRenderScale(ScaledOrig * SelectScale);
	ScaledWidget = W;
	for (UWidget* P = W->GetParent(); P; P = P->GetParent())
	{
		if (UScrollBox* SB = Cast<UScrollBox>(P))
		{
			SB->ScrollWidgetIntoView(W, true);
			break;
		}
	}
	if (bSound)
	{
		if (const UButton* B = Cast<UButton>(W))
		{
			PlayButtonSound(B->GetStyle().HoveredSlateSound);
		}
		else if (const UCheckBox* CB = Cast<UCheckBox>(W))
		{
			PlayButtonSound(CB->GetWidgetStyle().HoveredSlateSound);
		}
	}
}

// ------------------------------------------------------------------ actions
bool UJellyRemoteSubsystem::DoMove(int32 Dir)
{
	UUserWidget* Screen = RefreshTop();
	UWidget* Cur = Selected.Get();
	if (!Screen || !Cur)
	{
		return false;
	}
	if (USlider* SL = Cast<USlider>(Cur))
	{
		if (Dir == 2 || Dir == 3)
		{
			const float Step = FMath::Max(SL->GetStepSize(), SliderStep); // slider steps (0.01) are too small for a remote
			const float Old = SL->GetValue();
			const float New = FMath::Clamp(Old + (Dir == 3 ? Step : -Step), SL->GetMinValue(), SL->GetMaxValue());
			if (FMath::IsNearlyEqual(Old, New))
			{
				return false;
			}
			SL->SetValue(New);
			SL->OnValueChanged.Broadcast(New);
			SL->OnMouseCaptureEnd.Broadcast();
			Log(FString::Printf(TEXT("slider %s %.2f -> %.2f"), *SL->GetName(), Old, New));
			return true;
		}
	}
	TArray<FCand> Cands;
	CollectCandidates(Screen, RuleFor(Screen), Cands);
	const int32 From = Cands.IndexOfByPredicate([Cur](const FCand& C) { return C.Widget.Get() == Cur; });
	if (From < 0)
	{
		return false;
	}
	static const TCHAR* DirNames[] = {TEXT("Up"), TEXT("Down"), TEXT("Left"), TEXT("Right")};
	const int32 D = FMath::Clamp(Dir, 0, 3);
	int32 To = -1;
	if (const FRule* R = RuleFor(Screen))
	{
		if (const FString* Fixed = R->Nav.Find(Cands[From].Name + TEXT(".") + DirNames[D]))
		{
			const FString FixedName = *Fixed;
			To = Cands.IndexOfByPredicate([&FixedName](const FCand& C) { return C.Name == FixedName; });
		}
	}
	if (To < 0)
	{
		TArray<FJellyNavRect> Rects;
		for (const FCand& C : Cands)
		{
			Rects.Add(ToNav(C.Rect));
		}
		static const EJellyNavDir Dirs[] = {EJellyNavDir::Up, EJellyNavDir::Down, EJellyNavDir::Left, EJellyNavDir::Right};
		To = JellyPickInDirection(Rects.GetData(), Rects.Num(), From, Dirs[D]);
	}
	if (To < 0)
	{
		Log(FString::Printf(TEXT("move %s -> (edge) %s"), DirNames[D], *Cands[From].Name));
		return false;
	}
	Select(Cands[To].Widget.Get(), true);
	Log(FString::Printf(TEXT("move %s -> %s"), DirNames[D], *Cands[To].Name));
	return true;
}

bool UJellyRemoteSubsystem::PressWidget(UWidget* W)
{
	if (UButton* B = Cast<UButton>(W))
	{
		TWeakObjectPtr<UButton> WB = B;
		const FString N = B->GetName();
		PlayButtonSound(B->GetStyle().PressedSlateSound);
		++AcceptCount;
		Log(FString::Printf(TEXT("press %s"), *N));
		B->OnPressed.Broadcast();
		if (WB.IsValid())
		{
			WB->OnReleased.Broadcast();
		}
		if (WB.IsValid())
		{
			WB->OnClicked.Broadcast();
		}
		return true;
	}
	if (UCheckBox* CB = Cast<UCheckBox>(W))
	{
		const bool bNew = !CB->IsChecked();
		CB->SetIsChecked(bNew);
		PlayButtonSound(bNew ? CB->GetWidgetStyle().CheckedSlateSound : CB->GetWidgetStyle().UncheckedSlateSound);
		++AcceptCount;
		Log(FString::Printf(TEXT("check %s %d"), *CB->GetName(), bNew ? 1 : 0));
		CB->OnCheckStateChanged.Broadcast(bNew);
		return true;
	}
	return false;
}

bool UJellyRemoteSubsystem::DoAccept(bool bFromKey)
{
	UUserWidget* Screen = RefreshTop();
	UWidget* Cur = Selected.Get();
	if (!Screen || !Cur)
	{
		return false;
	}
	if (bFromKey && FPlatformTime::Seconds() - TopChangedAt < AcceptGuardSeconds)
	{
		Log(TEXT("accept ignored (screen just changed)"));
		return false;
	}
	return PressWidget(Cur);
}

bool UJellyRemoteSubsystem::DoBack()
{
	UUserWidget* Screen = RefreshTop();
	if (!Screen)
	{
		return false;
	}
	const FRule* R = RuleFor(Screen);
	const TArray<FString>& Names = (R && R->Back.Num() > 0) ? R->Back : BackNames;
	TArray<FCand> Cands;
	CollectCandidates(Screen, R, Cands);
	for (const FString& N : Names)
	{
		if (const FCand* C = Cands.FindByPredicate([&N](const FCand& X) { return X.Name == N; }))
		{
			if (UWidget* W = C->Widget.Get())
			{
				Select(W, false);
				Log(FString::Printf(TEXT("back -> %s"), *N));
				return PressWidget(W);
			}
		}
	}
	Log(TEXT("back: no back button here"));
	return false;
}

bool UJellyRemoteSubsystem::DoSkip()
{
	// same as Ctrl+Space: the level's manager (BP_GameManager / BP_HomeManager) has the event SkipKey
	UWorld* World = GetGameWorld();
	if (!World)
	{
		return false;
	}
	const FName FnName(*SkipFunction);
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		UFunction* Fn = It->FindFunction(FnName);
		if (Fn && Fn->ParmsSize == 0)
		{
			Log(FString::Printf(TEXT("skip -> %s.%s"), *It->GetName(), *SkipFunction));
			It->ProcessEvent(Fn, nullptr);
			return true;
		}
	}
	Log(TEXT("skip: no actor with ") + SkipFunction);
	return false;
}

bool UJellyRemoteSubsystem::RemoteSkip() { return DoSkip(); }
bool UJellyRemoteSubsystem::RemoteMove(int32 Dir) { return DoMove(Dir); }
bool UJellyRemoteSubsystem::RemoteAccept() { return DoAccept(false); }
bool UJellyRemoteSubsystem::RemoteBack() { return DoBack(); }
void UJellyRemoteSubsystem::ExhibitReset() { StartReset(); }

void UJellyRemoteSubsystem::SetRemoteEnabled(bool bOn)
{
	bEnabled = bOn;
	Log(bOn ? TEXT("enabled") : TEXT("disabled"));
}

void UJellyRemoteSubsystem::ToggleKeyLog()
{
	bKeyLog = !bKeyLog;
	Log(bKeyLog ? TEXT("key log on") : TEXT("key log off"));
}

FString UJellyRemoteSubsystem::GetTopScreenName()
{
	RefreshTop();
	return Top.IsValid() ? TopName : FString();
}

FString UJellyRemoteSubsystem::GetSelectedName()
{
	RefreshTop();
	return Selected.IsValid() ? Selected->GetName() : FString();
}

bool UJellyRemoteSubsystem::GetSelectedRect(FVector2D& Pos, FVector2D& Size)
{
	RefreshTop();
	if (UWidget* W = Selected.Get())
	{
		const FSlateRect R = W->GetCachedGeometry().GetRenderBoundingRect();
		Pos = FVector2D(R.Left, R.Top);
		Size = FVector2D(R.Right - R.Left, R.Bottom - R.Top);
		return true;
	}
	return false;
}

bool UJellyRemoteSubsystem::GetFrameRect(FVector2D& Pos, FVector2D& Size) const
{
	if (!bFrameShown)
	{
		return false;
	}
	Pos = FVector2D(FrameNow.Left, FrameNow.Top);
	Size = FVector2D(FrameNow.Right - FrameNow.Left, FrameNow.Bottom - FrameNow.Top);
	return true;
}

FString UJellyRemoteSubsystem::GetCandidatesText()
{
	UUserWidget* Screen = RefreshTop();
	TArray<FCand> Cands;
	CollectCandidates(Screen, RuleFor(Screen), Cands);
	FString Out;
	for (const FCand& C : Cands)
	{
		Out += FString::Printf(TEXT("%s|%.0f|%.0f|%.0f|%.0f;"), *C.Name, C.Rect.Left, C.Rect.Top, C.Rect.Right - C.Rect.Left, C.Rect.Bottom - C.Rect.Top);
	}
	return Out;
}

// ------------------------------------------------------------------ keys
UJellyRemoteSubsystem::EKind UJellyRemoteSubsystem::Classify(const FKey& K) const
{
	if (KUp.Contains(K)) return EKind::Up;
	if (KDown.Contains(K)) return EKind::Down;
	if (KLeft.Contains(K)) return EKind::Left;
	if (KRight.Contains(K)) return EKind::Right;
	if (KAccept.Contains(K)) return EKind::Accept;
	if (KBack.Contains(K)) return EKind::Back;
	if (KIgnore.Contains(K)) return EKind::Ignore;
	return EKind::None;
}

void UJellyRemoteSubsystem::HideCursorForRemote()
{
	const UGameInstance* GI = GetGameInstance();
	APlayerController* PC = GI ? GI->GetFirstLocalPlayerController() : nullptr;
	if (PC && PC->bShowMouseCursor)
	{
		PC->bShowMouseCursor = false;
		bHidCursor = true;
	}
}

void UJellyRemoteSubsystem::HandleMouseMove(const FPointerEvent& Event)
{
	if (bHidCursor && FVector2D(Event.GetCursorDelta()).Size() > 2.f)
	{
		const UGameInstance* GI = GetGameInstance();
		if (APlayerController* PC = GI ? GI->GetFirstLocalPlayerController() : nullptr)
		{
			PC->bShowMouseCursor = true;
		}
		bHidCursor = false;
	}
}

void UJellyRemoteSubsystem::NoteKey(const FKeyEvent& Event, const FString& What)
{
	FString Line;
	if (Event.IsControlDown()) Line += TEXT("Ctrl+");
	if (Event.IsAltDown()) Line += TEXT("Alt+");
	if (Event.IsShiftDown()) Line += TEXT("Shift+");
	Line += Event.GetKey().GetFName().ToString();
	Line += TEXT("  \u2192  ");
	Line += What;
	KeyLines.Add(Line);
	while (KeyLines.Num() > 6)
	{
		KeyLines.RemoveAt(0);
	}
}

bool UJellyRemoteSubsystem::HandleKeyDown(const FKeyEvent& Event)
{
	if (!bEnabled || !GameHasFocus())
	{
		return false;
	}
	const FKey K = Event.GetKey();
	const bool bCtrl = Event.IsControlDown();
	const bool bAlt = Event.IsAltDown();
	const bool bShift = Event.IsShiftDown();

	if (K == KReset && !bCtrl && !bAlt)
	{
		if (!Event.IsRepeat())
		{
			NoteKey(Event, FString(TEXT("\uB2E4\uC74C \uAD00\uB78C\uAC1D")));
			StartReset();
		}
		EatenKeys.Add(K);
		return true;
	}
	if (K == KKeyLog && !bCtrl && !bAlt)
	{
		if (!Event.IsRepeat())
		{
			ToggleKeyLog();
			NoteKey(Event, FString(TEXT("\uD0A4 \uD655\uC778 \uD310")));
		}
		EatenKeys.Add(K);
		return true;
	}
	if (bCtrl && bShift && !bAlt && K == EKeys::Q)
	{
		if (!Event.IsRepeat())
		{
			if (GIsEditor)
			{
				NoteKey(Event, FString(TEXT("\uAC8C\uC784 \uB044\uAE30 (\uBE4C\uB4DC \uAC8C\uC784\uC5D0\uC11C\uB9CC)")));
			}
			else
			{
				NoteKey(Event, FString(TEXT("\uAC8C\uC784 \uB044\uAE30")));
				bAllowQuit = true;
				Log(TEXT("quit (Ctrl+Shift+Q)"));
				UKismetSystemLibrary::QuitGame(GetGameWorld(), nullptr, EQuitPreference::Quit, false);
			}
		}
		EatenKeys.Add(K);
		return true;
	}
	if (KSkip.IsValid() && K == KSkip && bCtrl == bSkipCtrl && bAlt == bSkipAlt && bShift == bSkipShift)
	{
		if (!Event.IsRepeat())
		{
			NoteKey(Event, DoSkip() ? FString(TEXT("\uC2A4\uD0B5")) : FString(TEXT("\uC2A4\uD0B5 \uBC1B\uC744 \uACF3 \uC5C6\uC74C")));
		}
		EatenKeys.Add(K);
		return true;
	}
	if (bEatModifierCombos && (bCtrl || bAlt) && IsComboKey(K))
	{
		NoteKey(Event, FString(TEXT("\uC870\uD569 \uD0A4 \uBA39\uC74C (\uAC8C\uC784\uC73C\uB85C \uC548 \uAC10)")));
		Log(FString::Printf(TEXT("combo swallowed %s%s%s"), bCtrl ? TEXT("Ctrl+") : TEXT(""), bAlt ? TEXT("Alt+") : TEXT(""), *K.GetFName().ToString()));
		EatenKeys.Add(K);
		return true;
	}

	const EKind Kind = Classify(K);
	if (Kind == EKind::None)
	{
		NoteKey(Event, FString(TEXT("\uB9AC\uBAA8\uCEE8 \uD0A4 \uC544\uB2D8 (\uAC8C\uC784\uC73C\uB85C)")));
		return false;
	}
	UUserWidget* Screen = RefreshTop();
	if (!Screen)
	{
		NoteKey(Event, FString(TEXT("\uBC84\uD2BC \uD654\uBA74 \uC5C6\uC74C (\uAC8C\uC784\uC73C\uB85C)")));
		return false;
	}
	EatenKeys.Add(K);
	HideCursorForRemote();
	const double Now = FPlatformTime::Seconds();
	if (Kind == EKind::Up || Kind == EKind::Down || Kind == EKind::Left || Kind == EKind::Right)
	{
		if (Event.IsRepeat() && Now - LastMoveAt < RepeatSeconds)
		{
			return true;
		}
		LastMoveAt = Now;
		const int32 Dir = Kind == EKind::Up ? 0 : Kind == EKind::Down ? 1 : Kind == EKind::Left ? 2 : 3;
		DoMove(Dir);
		NoteKey(Event, FString(TEXT("\uC774\uB3D9 \u2192 ")) + GetSelectedName());
		return true;
	}
	if (Kind == EKind::Accept)
	{
		if (!Event.IsRepeat())
		{
			const FString N = Selected.IsValid() ? Selected->GetName() : FString();
			if (DoAccept(true))
			{
				NoteKey(Event, FString(TEXT("\uB204\uB984 ")) + N);
			}
			else
			{
				NoteKey(Event, FString(TEXT("\uC548 \uB204\uB984")));
			}
		}
		return true;
	}
	if (Kind == EKind::Back)
	{
		if (!Event.IsRepeat())
		{
			if (DoBack())
			{
				NoteKey(Event, FString(TEXT("\uB4A4\uB85C")));
			}
			else
			{
				NoteKey(Event, FString(TEXT("\uB4A4\uB85C \uBC84\uD2BC \uC5C6\uC74C")));
			}
		}
		return true;
	}
	NoteKey(Event, FString(TEXT("\uBB34\uC2DC")));
	return true;
}

bool UJellyRemoteSubsystem::HandleKeyUp(const FKeyEvent& Event)
{
	return EatenKeys.Remove(Event.GetKey()) > 0;
}

// ------------------------------------------------------------------ next visitor
void UJellyRemoteSubsystem::StartReset()
{
	if (ResetStartAt > 0.0)
	{
		return;
	}
	ResetStartAt = FPlatformTime::Seconds();
	bResetDone = false;
	Log(TEXT("next visitor: fading"));
}

void UJellyRemoteSubsystem::DoReset()
{
	bResetDone = true;
	UClass* SaveClass = LoadClass<USaveGame>(nullptr, *TrainingSaveClass);
	FString Err;
	if (!JellyExhibit::ResetForNextVisitor(GetGameWorld(), SaveClass, ExhibitLevel, Err))
	{
		Log(TEXT("next visitor FAILED: ") + Err);
		ResetStartAt = 0.0;
		bResetDone = false;
		FailToastUntil = FPlatformTime::Seconds() + 3.0;
		return;
	}
	LastByScreen.Empty();
	Log(TEXT("next visitor: saves reset, opening ") + ExhibitLevel);
}

// ------------------------------------------------------------------ frame
bool UJellyRemoteSubsystem::OnWindowCloseRequested()
{
	if (bAllowQuit || !bBlockWindowClose)
	{
		return true;
	}
	Log(TEXT("window close blocked (Alt+F4). Quit = Ctrl+Shift+Q"));
	return false;
}

void UJellyRemoteSubsystem::EnsureOverlay()
{
	UGameViewportClient* C = GetViewportClient();
	if (!C)
	{
		return;
	}
	if (!GIsEditor && bBlockWindowClose && CloseHookClient.Get() != C)
	{
		C->OnWindowCloseRequested().BindUObject(this, &UJellyRemoteSubsystem::OnWindowCloseRequested);
		CloseHookClient = C;
	}
	const bool bAttached = Overlay.IsValid() && OverlayClient.Get() == C && Overlay->GetParentWidget().IsValid();
	if (bAttached)
	{
		return;
	}
	if (!Overlay.IsValid())
	{
		SAssignNew(Overlay, SJellyRemoteOverlay);
		Overlay->SetFrameStyle(FrameColor, FrameWidth, FrameRadius, FrameMargin);
	}
	else if (UGameViewportClient* Old = OverlayClient.Get())
	{
		Old->RemoveViewportWidgetContent(Overlay.ToSharedRef());
	}
	C->AddViewportWidgetContent(Overlay.ToSharedRef(), 1000);
	OverlayClient = C;
	bFrameShown = false;
}

void UJellyRemoteSubsystem::UpdateOverlay(float DeltaTime)
{
	if (!Overlay.IsValid())
	{
		return;
	}
	UWidget* W = Top.IsValid() ? Selected.Get() : nullptr;
	if (W && W->GetCachedWidget().IsValid())
	{
		FSlateRect Target = W->GetCachedGeometry().GetRenderBoundingRect();
		if (const FRule* R = RuleFor(Top.Get()))
		{
			if (const FVector2D* In = R->Inset.Find(W->GetName()))
			{
				const float DX = (Target.Right - Target.Left) * In->X;
				const float DY = (Target.Bottom - Target.Top) * In->Y;
				Target = FSlateRect(Target.Left + DX, Target.Top + DY, Target.Right - DX, Target.Bottom - DY);
			}
		}
		if (!bFrameShown)
		{
			FrameNow = Target;
		}
		else
		{
			const float A = 1.f - FMath::Exp(-DeltaTime / 0.027f); // about 95 % of the way in 0.08 s
			FrameNow = FSlateRect(FMath::Lerp(FrameNow.Left, Target.Left, A), FMath::Lerp(FrameNow.Top, Target.Top, A),
				FMath::Lerp(FrameNow.Right, Target.Right, A), FMath::Lerp(FrameNow.Bottom, Target.Bottom, A));
		}
		bFrameShown = true;
	}
	else
	{
		bFrameShown = false;
	}
	BreathT += DeltaTime;
	Overlay->bFrame = bFrameShown;
	Overlay->FrameAbs = FrameNow;
	Overlay->FrameAlpha = 0.925f + 0.075f * FMath::Sin(BreathT * 2.f * PI * 1.2f);
	Overlay->bLog = bKeyLog;
	Overlay->LogLines = KeyLines;
	const double Now = FPlatformTime::Seconds();
	if (ResetStartAt > 0.0)
	{
		Overlay->Dim = FMath::Clamp(float((Now - ResetStartAt) / 0.3), 0.f, 1.f);
		Overlay->Toast = FString(TEXT("\uB2E4\uC74C \uAD00\uB78C\uAC1D \uC900\uBE44 \uC911\u2026"));
	}
	else
	{
		Overlay->Dim = 0.f;
		if (Now < FailToastUntil)
		{
			Overlay->Toast = FString(TEXT("\uB418\uB3CC\uB9AC\uAE30 \uC2E4\uD328 (\uB85C\uADF8 \uD655\uC778)"));
		}
		else
		{
			Overlay->Toast.Reset();
		}
	}
	Overlay->Invalidate(EInvalidateWidgetReason::Paint);
}

bool UJellyRemoteSubsystem::Tick(float DeltaTime)
{
	UWorld* World = GetGameWorld();
	if (!World)
	{
		return true;
	}
	// a new level: remembered choices belong to the old screens (popups remember only within one level),
	// and the next-visitor fade ends (the overlay itself can stay in the viewport across levels)
	if (LastWorld.Get() != World)
	{
		LastWorld = World;
		LastByScreen.Empty();
		if (bResetDone)
		{
			ResetStartAt = 0.0;
			bResetDone = false;
		}
	}
	if (bResetDone && FPlatformTime::Seconds() - ResetStartAt > 15.0)
	{
		Log(TEXT("next visitor: no new level after 15 s, fade removed"));
		ResetStartAt = 0.0;
		bResetDone = false;
	}
	EnsureOverlay();
	if (ResetStartAt > 0.0 && !bResetDone && FPlatformTime::Seconds() - ResetStartAt >= 0.35)
	{
		DoReset();
	}
	RefreshTop();
	UpdateOverlay(DeltaTime);
	return true;
}

void UJellyRemoteSubsystem::Log(const FString& Line)
{
	LastLog = Line;
	UE_LOG(LogJellyRemote, Log, TEXT("JellyRemote: %s"), *Line);
}
