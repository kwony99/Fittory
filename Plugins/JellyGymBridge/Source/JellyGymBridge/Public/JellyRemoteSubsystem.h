#pragma once
#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Containers/Ticker.h"
#include "InputCoreTypes.h"
#include "Layout/SlateRect.h"
#include "JellyRemoteSubsystem.generated.h"

class UUserWidget;
class UWidget;
class UButton;
class UGameViewportClient;
class FJellyRemoteInput;
class SJellyRemoteOverlay;
struct FKeyEvent;
struct FPointerEvent;

DECLARE_LOG_CATEGORY_EXTERN(LogJellyRemote, Log, All);

/**
 * Exhibition remote control (design: Docs/AI_Handoff/specs/2026-12-08-remote-control-design.md + 12/14 changes).
 * A PC remote that types like a keyboard: arrows move between the buttons of the top screen, Enter presses,
 * Backspace (and Esc in the built game) presses the screen's back button. An orange frame shows the chosen button.
 * The top screen = the viewport widget with the highest ZOrder that has a button the mouse could press.
 * No such screen (opening, running, boss fight) -> keys go to the game untouched.
 * Remote hot-key button A (Ctrl+Alt+A) = skip, same as Ctrl+Space.
 * Operator keys on the laptop: F10 = next visitor (demo saves + L_JellyRoom), F9 = key log,
 * Ctrl+Shift+Q = quit the built game (Alt+F4 is blocked there).
 * Ctrl / Alt combinations with letters, digits and F1-F8 (remote hot-key buttons) are always swallowed.
 * One per game instance. Settings: Config/DefaultGame.ini [/Script/JellyGymBridge.JellyRemoteSubsystem].
 */
UCLASS(Config = Game)
class JELLYGYMBRIDGE_API UJellyRemoteSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()
public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Move the frame: 0 up, 1 down, 2 left, 3 right (left / right change a chosen slider). True if something changed. */
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") bool RemoteMove(int32 Dir);
	/** Press the chosen button (same as the mouse: OnPressed, OnReleased, OnClicked). True if pressed. */
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") bool RemoteAccept();
	/** Press the top screen's back button (BackNames order). True if one was pressed. */
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") bool RemoteBack();
	/** Same as Ctrl+Space (and the remote hot-key button set in SkipChord): calls SkipKey on the level manager. */
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") bool RemoteSkip();
	/** Next visitor (= F10): demo saves, then the exhibition level. */
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") void ExhibitReset();
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") void SetRemoteEnabled(bool bOn);
	/** Key log panel on / off (= F9). */
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") void ToggleKeyLog();

	/** Widget class name of the top screen without _C, empty while no screen takes the remote. */
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") FString GetTopScreenName();
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") FString GetSelectedName();
	/** Chosen widget's rectangle in desktop pixels (absolute Slate space). */
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") bool GetSelectedRect(FVector2D& Pos, FVector2D& Size);
	/** Frame rectangle as drawn now, desktop pixels. */
	UFUNCTION(BlueprintPure, Category = "Jelly|Remote") bool GetFrameRect(FVector2D& Pos, FVector2D& Size) const;
	/** "Name|x|y|w|h;..." of every widget the remote can choose on the top screen (tests). */
	UFUNCTION(BlueprintCallable, Category = "Jelly|Remote") FString GetCandidatesText();
	UFUNCTION(BlueprintPure, Category = "Jelly|Remote") int32 GetAcceptCount() const { return AcceptCount; }
	UFUNCTION(BlueprintPure, Category = "Jelly|Remote") FString GetLastLog() const { return LastLog; }
	UFUNCTION(BlueprintPure, Category = "Jelly|Remote") bool IsKeyLogOn() const { return bKeyLog; }
	/** True while the next-visitor black fade is on (F10 until the new level starts). */
	UFUNCTION(BlueprintPure, Category = "Jelly|Remote") bool IsFading() const { return ResetStartAt > 0.0; }

	// ---- settings (DefaultGame.ini) ----
	UPROPERTY(Config) bool bEnabled = true;
	UPROPERTY(Config) TArray<FString> UpKeys;
	UPROPERTY(Config) TArray<FString> DownKeys;
	UPROPERTY(Config) TArray<FString> LeftKeys;
	UPROPERTY(Config) TArray<FString> RightKeys;
	UPROPERTY(Config) TArray<FString> AcceptKeys;
	UPROPERTY(Config) TArray<FString> BackKeys;
	/** Back keys only in the built game (Esc ends Play in the editor). */
	UPROPERTY(Config) TArray<FString> BackKeysGameOnly;
	/** Swallowed while a screen takes the remote (Tab would move UMG keyboard focus). */
	UPROPERTY(Config) TArray<FString> IgnoreKeys;
	UPROPERTY(Config) FString ResetKey = TEXT("F10");
	UPROPERTY(Config) FString KeyLogKey = TEXT("F9");
	/** Remote button for skip (= Ctrl+Space). The hot-key button A sends Ctrl+Alt+A, Ctrl+Alt+1 and Ctrl+Alt+F1 at once: only the first one skips. */
	UPROPERTY(Config) FString SkipChord = TEXT("Ctrl+Alt+A");
	/** Event without inputs on the level manager that skip calls. */
	UPROPERTY(Config) FString SkipFunction = TEXT("SkipKey");
	/** Swallow Ctrl / Alt + letter, digit, F1-F8 (remote hot-key buttons must not reach the game's dev keys). */
	UPROPERTY(Config) bool bEatModifierCombos = true;
	/** Built game only: Alt+F4 / window close does nothing; Ctrl+Shift+Q quits. */
	UPROPERTY(Config) bool bBlockWindowClose = true;
	/** Default back button names, first visible one wins. */
	UPROPERTY(Config) TArray<FString> BackNames;
	/** Screens that hide everything below them (no buttons themselves): while shown, the remote does nothing. */
	UPROPERTY(Config) TArray<FString> BlockScreens;
	/** One line per screen: WBP_Name|first=A,B|back=C|skip=D|modal=E,F|inset=Btn:0.03:0.12|nav=From.Up=To,From2.Left=To2  (%LockerSkin% = Btn_Card + EquippedSkin). */
	UPROPERTY(Config) TArray<FString> ScreenRules;
	UPROPERTY(Config) FString ExhibitLevel = TEXT("/Game/_Jelly/Maps/L_JellyRoom");
	UPROPERTY(Config) FString TrainingSaveClass = TEXT("/Game/_Jelly/Home/Blueprints/SG_Training.SG_Training_C");
	UPROPERTY(Config) FLinearColor FrameColor = FLinearColor(0.930111f, 0.351533f, 0.012983f, 1.f);
	UPROPERTY(Config) float FrameWidth = 4.f;
	UPROPERTY(Config) float FrameRadius = 14.f;
	UPROPERTY(Config) float FrameMargin = 6.f;
	UPROPERTY(Config) float SelectScale = 1.04f;
	UPROPERTY(Config) float RepeatSeconds = 0.15f;
	UPROPERTY(Config) float AcceptGuardSeconds = 0.2f;
	UPROPERTY(Config) float SliderStep = 0.05f;

	// called by the input pre-processor
	bool HandleKeyDown(const FKeyEvent& Event);
	bool HandleKeyUp(const FKeyEvent& Event);
	void HandleMouseMove(const FPointerEvent& Event);

private:
	struct FRule
	{
		TArray<FString> First;
		TArray<FString> Back;
		TArray<FString> Skip;
		TArray<FString> Modal; // while one of these shows, only these can be chosen (pause menu)
		TMap<FString, FVector2D> Inset; // frame shrunk by this part of the width / height on each side (picture with transparent edges)
		TMap<FString, FString> Nav; // "From.Up" -> "To"
	};
	struct FCand
	{
		TWeakObjectPtr<UWidget> Widget;
		FString Name;
		FSlateRect Rect;
	};
	enum class EKind : uint8 { None, Up, Down, Left, Right, Accept, Back, Ignore };

	bool Tick(float DeltaTime);
	UWorld* GetGameWorld() const;
	UGameViewportClient* GetViewportClient() const;
	bool GameHasFocus() const;
	EKind Classify(const FKey& Key) const;
	UUserWidget* RefreshTop();
	void CollectCandidates(UUserWidget* Screen, const FRule* Rule, TArray<FCand>& Out) const;
	const FRule* RuleFor(const UUserWidget* Screen) const;
	static FString ScreenName(const UUserWidget* Screen);
	void ChooseFirst(UUserWidget* Screen, const TArray<FCand>& Cands);
	void Select(UWidget* W, bool bSound);
	bool DoMove(int32 Dir);
	bool DoAccept(bool bFromKey);
	bool DoBack();
	bool PressWidget(UWidget* W);
	bool DoSkip();
	void StartReset();
	void DoReset();
	void EnsureOverlay();
	void UpdateOverlay(float DeltaTime);
	void RestoreScale();
	void HideCursorForRemote();
	bool OnWindowCloseRequested();
	void Log(const FString& Line);
	void NoteKey(const FKeyEvent& Event, const FString& What);
	FString LockerSkinButton() const;

	TSharedPtr<FJellyRemoteInput> Input;
	TSharedPtr<SJellyRemoteOverlay> Overlay;
	TWeakObjectPtr<UGameViewportClient> OverlayClient;
	TWeakObjectPtr<UGameViewportClient> CloseHookClient;
	FTSTicker::FDelegateHandle TickHandle;

	TMap<FString, FRule> Rules;
	TArray<FKey> KUp, KDown, KLeft, KRight, KAccept, KBack, KIgnore;
	FKey KReset, KKeyLog, KSkip;
	bool bSkipCtrl = false;
	bool bSkipAlt = false;
	bool bSkipShift = false;

	TWeakObjectPtr<UUserWidget> Top;
	FString TopName;
	TWeakObjectPtr<UWidget> Selected;
	TMap<FString, FString> LastByScreen;
	TWeakObjectPtr<UWorld> LastWorld;
	TWeakObjectPtr<UWidget> ScaledWidget;
	FVector2D ScaledOrig = FVector2D(1.f, 1.f);
	TSet<FKey> EatenKeys;
	double TopChangedAt = 0.0;
	double LastMoveAt = 0.0;
	double ResetStartAt = 0.0;
	double FailToastUntil = 0.0;
	bool bResetDone = false;
	bool bKeyLog = false;
	bool bHidCursor = false;
	bool bAllowQuit = false;
	int32 AcceptCount = 0;
	FString LastLog;
	TArray<FString> KeyLines;
	bool bFrameShown = false;
	FSlateRect FrameNow;
	float BreathT = 0.f;
};
