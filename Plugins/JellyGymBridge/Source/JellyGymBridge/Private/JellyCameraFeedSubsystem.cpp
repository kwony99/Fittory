#include "JellyCameraFeedSubsystem.h"
#include "Engine/Texture2D.h"
#include "HAL/PlatformTime.h"
#include "HAL/PlatformMisc.h"
#include "Misc/DateTime.h"

#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif

namespace JellyCamFeed
{
	// Must match Tools/vision/jellygym/camfeed.py (layout version 1)
	static const TCHAR* BlockName = TEXT("FittoryCamFeed");
	constexpr uint32 Magic = 0x4D414346; // "FCAM"
	constexpr uint32 Version = 1;
	constexpr int32 OffMagic = 0, OffVersion = 4, OffHeaderBytes = 8, OffWidth = 12, OffHeight = 16, OffStride = 20,
		OffSlotCount = 24, OffSlotBytes = 28, OffSeq = 32, OffSlot = 40, OffState = 44, OffFrameTime = 48,
		OffCalib = 64, OffFps = 68, OffInfer = 72, OffBody = 76, OffEventSeq = 80, OffEventText = 84,
		EventTextBytes = 44, OffCmdSeq = 128, OffCmdCode = 132, MinHeader = 256;

	template <typename T> T Read(const uint8* Base, int32 Offset)
	{
		T Value;
		FMemory::Memcpy(&Value, Base + Offset, sizeof(T));
		return Value;
	}
	template <typename T> void Write(uint8* Base, int32 Offset, T Value)
	{
		FMemory::Memcpy(Base + Offset, &Value, sizeof(T));
	}
	double UnixNow()
	{
		return (FDateTime::UtcNow() - FDateTime(1970, 1, 1)).GetTotalSeconds();
	}
}

void UJellyCameraFeedSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	TickHandle = FTSTicker::GetCoreTicker().AddTicker(
		FTickerDelegate::CreateUObject(this, &UJellyCameraFeedSubsystem::Tick), 0.f);
}

void UJellyCameraFeedSubsystem::Deinitialize()
{
	FTSTicker::GetCoreTicker().RemoveTicker(TickHandle);
	TickHandle.Reset();
	Close();
	Super::Deinitialize();
}

bool UJellyCameraFeedSubsystem::TryOpen()
{
#if PLATFORM_WINDOWS
	HANDLE Handle = ::OpenFileMappingW(FILE_MAP_READ | FILE_MAP_WRITE, false, JellyCamFeed::BlockName);
	if (!Handle)
	{
		return false;
	}
	void* Ptr = ::MapViewOfFile(Handle, FILE_MAP_READ | FILE_MAP_WRITE, 0, 0, 0);
	if (!Ptr)
	{
		::CloseHandle(Handle);
		return false;
	}
	MEMORY_BASIC_INFORMATION Info;
	FMemory::Memzero(Info);
	const SIZE_T Got = ::VirtualQuery(Ptr, &Info, sizeof(Info));
	MappingHandle = Handle;
	View = static_cast<uint8*>(Ptr);
	ViewBytes = Got ? Info.RegionSize : 0;
	return true;
#else
	return false;
#endif
}

void UJellyCameraFeedSubsystem::Close()
{
#if PLATFORM_WINDOWS
	if (View)
	{
		::UnmapViewOfFile(View);
	}
	if (MappingHandle)
	{
		::CloseHandle(MappingHandle);
	}
#endif
	View = nullptr;
	MappingHandle = nullptr;
	ViewBytes = 0;
}

bool UJellyCameraFeedSubsystem::Tick(float DeltaTime)
{
	using namespace JellyCamFeed;
	const double Clock = FPlatformTime::Seconds();
	if (!View)
	{
		if (Clock < NextOpenTry)
		{
			return true;
		}
		NextOpenTry = Clock + 0.5; // Python creates the block a few seconds after Play starts
		if (!TryOpen())
		{
			return true;
		}
	}
	if (ViewBytes < (SIZE_T)MinHeader || Read<uint32>(View, OffMagic) != Magic || Read<uint32>(View, OffVersion) != Version)
	{
		return true; // writer not ready yet (or another layout version)
	}
	const int32 HeaderBytes = (int32)Read<uint32>(View, OffHeaderBytes);
	const int32 Width = (int32)Read<uint32>(View, OffWidth);
	const int32 Height = (int32)Read<uint32>(View, OffHeight);
	const int32 Stride = (int32)Read<uint32>(View, OffStride);
	const uint32 SlotCount = Read<uint32>(View, OffSlotCount);
	const uint32 SlotBytes = Read<uint32>(View, OffSlotBytes);
	if (HeaderBytes < MinHeader || Width <= 0 || Height <= 0 || Width > 4096 || Height > 4096 || Stride < Width * 4
		|| SlotCount == 0 || SlotCount > 4 || (uint64)SlotBytes < (uint64)Stride * Height
		|| (uint64)HeaderBytes + (uint64)SlotBytes * SlotCount > (uint64)ViewBytes)
	{
		return true;
	}
	if (!bLoggedConnect)
	{
		bLoggedConnect = true;
		UE_LOG(LogTemp, Display, TEXT("Jelly camera feed connected: %dx%d"), Width, Height);
	}

	// Status numbers, every tick
	RawState = Read<uint32>(View, OffState);
	CalibrationRemaining = Read<float>(View, OffCalib);
	CameraFps = Read<float>(View, OffFps);
	PoseMs = Read<float>(View, OffInfer);
	bBodyVisible = Read<uint32>(View, OffBody) != 0;
	const uint32 EventSeq = Read<uint32>(View, OffEventSeq);
	if (!bHeaderSeen)
	{
		bHeaderSeen = true;
		LastEventSeq = EventSeq; // ignore actions from before this Play
	}
	else if (EventSeq != LastEventSeq)
	{
		LastEventSeq = EventSeq;
		ANSICHAR Text[EventTextBytes + 1];
		FMemory::Memcpy(Text, View + OffEventText, EventTextBytes);
		Text[EventTextBytes] = 0;
		LastEventText = FString(ANSI_TO_TCHAR(Text));
		++EventCount;
	}

	// New picture?
	const uint64 Seq = Read<uint64>(View, OffSeq);
	if (Seq == 0 || Seq == LastSeq)
	{
		return true;
	}
	const uint32 Slot = Read<uint32>(View, OffSlot);
	if (Slot >= SlotCount)
	{
		return true;
	}
	const double FrameTime = Read<double>(View, OffFrameTime);
	const int32 RowBytes = Width * 4;
	const uint8* Source = View + HeaderBytes + (SIZE_T)SlotBytes * Slot;
	uint8* Pixels = new uint8[(SIZE_T)RowBytes * Height];
	if (Stride == RowBytes)
	{
		FMemory::Memcpy(Pixels, Source, (SIZE_T)RowBytes * Height);
	}
	else
	{
		for (int32 Y = 0; Y < Height; ++Y)
		{
			FMemory::Memcpy(Pixels + (SIZE_T)Y * RowBytes, Source + (SIZE_T)Y * Stride, RowBytes);
		}
	}
	FPlatformMisc::MemoryBarrier();
	const uint64 SeqAfter = Read<uint64>(View, OffSeq);
	if (SeqAfter != Seq && SeqAfter != Seq + 1)
	{
		delete[] Pixels; // Python wrote two more pictures while we copied: this slot may be mixed, skip it
		return true;
	}
	LastSeq = Seq;
	LastPictureClock = Clock;
	PictureDelay = (float)FMath::Max(0.0, UnixNow() - FrameTime);

	if (!CameraTexture || CameraTexture->GetSizeX() != Width || CameraTexture->GetSizeY() != Height)
	{
		CameraTexture = UTexture2D::CreateTransient(Width, Height, PF_B8G8R8A8);
		if (!CameraTexture)
		{
			delete[] Pixels;
			return true;
		}
		CameraTexture->NeverStream = true;
		CameraTexture->SRGB = true;
		CameraTexture->Filter = TF_Bilinear;
		CameraTexture->UpdateResource();
	}
	FUpdateTextureRegion2D* Region = new FUpdateTextureRegion2D(0, 0, 0, 0, Width, Height);
	CameraTexture->UpdateTextureRegions(0, 1, Region, RowBytes, 4, Pixels,
		[](uint8* Data, const FUpdateTextureRegion2D* Regions)
		{
			delete[] Data;
			delete Regions;
		});
	return true;
}

bool UJellyCameraFeedSubsystem::IsCameraLive() const
{
	return CameraTexture != nullptr && LastPictureClock > 0.0 && FPlatformTime::Seconds() - LastPictureClock < StaleSeconds;
}

EJellyPoseState UJellyCameraFeedSubsystem::GetPoseState() const
{
	if (!IsCameraLive())
	{
		return EJellyPoseState::NoCamera;
	}
	switch (RawState)
	{
	case 1: return EJellyPoseState::Calibrating;
	case 2: return EJellyPoseState::Tracking;
	case 3: return EJellyPoseState::Lost;
	default: return EJellyPoseState::NoCamera;
	}
}

void UJellyCameraFeedSubsystem::RequestRecalibrate()
{
	using namespace JellyCamFeed;
	if (!View || ViewBytes < (SIZE_T)MinHeader)
	{
		return;
	}
	Write<uint32>(View, OffCmdCode, 1u);
	FPlatformMisc::MemoryBarrier();
	Write<uint32>(View, OffCmdSeq, Read<uint32>(View, OffCmdSeq) + 1u);
	UE_LOG(LogTemp, Display, TEXT("Jelly camera: recalibration requested"));
}
