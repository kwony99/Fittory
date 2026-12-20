#pragma once
#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Containers/Ticker.h"
#include "JellyCameraFeedSubsystem.generated.h"

class UTexture2D;

/** Pose state written by runner_pose.py (Tools/vision/jellygym/camfeed.py). */
UENUM(BlueprintType)
enum class EJellyPoseState : uint8
{
	NoCamera    UMETA(DisplayName = "No Camera"),   // no picture yet, Python not running, or pictures stopped
	Calibrating UMETA(DisplayName = "Calibrating"), // "stand still, whole body" (see GetCalibrationRemaining)
	Tracking    UMETA(DisplayName = "Tracking"),    // whole body recognised, actions are being judged
	Lost        UMETA(DisplayName = "Lost")         // whole body not visible
};

/**
 * Webcam picture from runner_pose.py, shared through the named memory block "FittoryCamFeed".
 * Python writes a person-centred 3:4 picture with the pose skeleton (360x480, BGRA) and a few numbers;
 * this subsystem copies each new picture into CameraTexture (no compression, no network).
 * One per game instance (= each Play). Blueprint: Get Game Instance Subsystem (Jelly Camera Feed Subsystem).
 * Layout must match Tools/vision/jellygym/camfeed.py (version 1).
 */
UCLASS()
class JELLYGYMBRIDGE_API UJellyCameraFeedSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()
public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Texture that always holds the newest camera picture (None until the first picture). */
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") UTexture2D* GetCameraTexture() const { return CameraTexture; }
	/** True while new pictures keep arriving (newest one is younger than StaleSeconds). */
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") bool IsCameraLive() const;
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") EJellyPoseState GetPoseState() const;
	/** Seconds left in the "stand still" calibration (only while Calibrating). */
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") float GetCalibrationRemaining() const { return CalibrationRemaining; }
	/** Whole body visible in the newest picture. */
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") bool IsBodyVisible() const { return bBodyVisible; }
	/** Webcam pictures per second measured by Python. */
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") float GetCameraFps() const { return CameraFps; }
	/** MediaPipe time per picture (ms). */
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") float GetPoseMilliseconds() const { return PoseMs; }
	/** Capture -> texture delay of the newest picture (seconds). */
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") float GetPictureDelaySeconds() const { return PictureDelay; }
	/** Newest recognised action text from Python (e.g. "STRETCH LEFT", "REP +1"). */
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") FString GetLastEventText() const { return LastEventText; }
	/** Increases by one for every recognised action. */
	UFUNCTION(BlueprintPure, Category = "Jelly|Camera") int32 GetEventCount() const { return EventCount; }
	/** Ask runner_pose.py to calibrate again (same as R in its debug window). */
	UFUNCTION(BlueprintCallable, Category = "Jelly|Camera") void RequestRecalibrate();

	/** Pictures older than this count as "camera stopped". */
	UPROPERTY(BlueprintReadWrite, Category = "Jelly|Camera") float StaleSeconds = 1.0f;

private:
	bool Tick(float DeltaTime);
	bool TryOpen();
	void Close();

	FTSTicker::FDelegateHandle TickHandle;
	void* MappingHandle = nullptr;
	uint8* View = nullptr;
	SIZE_T ViewBytes = 0;
	double NextOpenTry = 0.0;
	bool bLoggedConnect = false;
	bool bHeaderSeen = false;
	uint64 LastSeq = 0;
	double LastPictureClock = 0.0;
	uint32 RawState = 0;
	float CalibrationRemaining = 0.f;
	bool bBodyVisible = false;
	float CameraFps = 0.f;
	float PoseMs = 0.f;
	float PictureDelay = 0.f;
	uint32 LastEventSeq = 0;
	int32 EventCount = 0;
	FString LastEventText;

	UPROPERTY(Transient) TObjectPtr<UTexture2D> CameraTexture;
};
