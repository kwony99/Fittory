#include "JellyGymReceiverComponent.h"
#include "IWebSocket.h"
#include "WebSocketsModule.h"
#include "Modules/ModuleManager.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "HAL/PlatformTime.h"
#include "Misc/DateTime.h"
#include "Misc/ScopeLock.h"

// A single replaceable inbox prevents message queues growing when the game stalls.
// Socket callbacks only touch this shared plain-data object, never game objects.
struct FJellyGymInbox
{
    FCriticalSection Mutex;
    FString Latest;
};

UJellyGymReceiverComponent::UJellyGymReceiverComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.bTickEvenWhenPaused = true;
}

void UJellyGymReceiverComponent::Connect()
{
    Disconnect();
    // The Python server binds to loopback; use a port on this same machine.
    Inbox = MakeShared<FJellyGymInbox, ESPMode::ThreadSafe>();
    const auto SharedInbox = Inbox;
    FModuleManager::LoadModuleChecked<FWebSocketsModule>(TEXT("WebSockets"));
    Socket = FWebSocketsModule::Get().CreateWebSocket(ServerUrl);
    Socket->OnMessage().AddLambda([SharedInbox](const FString& Message)
    {
        if (Message.Len() > 65536) return;
        FScopeLock Lock(&SharedInbox->Mutex);
        SharedInbox->Latest = Message;
    });
    Socket->Connect();
}

void UJellyGymReceiverComponent::Invalidate()
{
    bMotionValid = false;
    bRecognitionValid = false;
    bQualityAssessed = false;
    MotionFilter.Invalidate();
    Phase = TEXT("tracking_lost");
}

void UJellyGymReceiverComponent::Disconnect()
{
    if (Socket.IsValid())
    {
        Socket->OnMessage().Clear();
        Socket->Close();
        Socket.Reset();
    }
    Inbox.Reset();
    bConnected = false;
    bBaselineNextPacket = true; // reconnect never triggers actions performed offline
    Invalidate();
}

void UJellyGymReceiverComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    Disconnect();
    Super::EndPlay(EndPlayReason);
}

void UJellyGymReceiverComponent::Consume(const FString& Message)
{
    TSharedPtr<FJsonObject> Object;
    const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Message);
    if (!FJsonSerializer::Deserialize(Reader, Object) || !Object.IsValid()) return;
    double Version, Seq, Count, AgeMs, T;
    FString NewSession, SentUtc, NewPhase, Mode, SourceMode;
    bool bStale, bTracking, bSynthetic;
    if (!Object->TryGetNumberField(TEXT("schema_version"), Version) || Version != 2
        || !Object->TryGetNumberField(TEXT("sequence"), Seq)
        || !Object->TryGetNumberField(TEXT("repetition_count"), Count)
        || !Object->TryGetNumberField(TEXT("source_age_ms"), AgeMs)
        || !Object->TryGetNumberField(TEXT("timestamp_s"), T)
        || !Object->TryGetStringField(TEXT("session_id"), NewSession)
        || !Object->TryGetStringField(TEXT("sent_at_utc"), SentUtc)
        || !Object->TryGetStringField(TEXT("phase"), NewPhase)
        || !Object->TryGetStringField(TEXT("source_mode"), SourceMode)
        || !Object->TryGetBoolField(TEXT("stale"), bStale)
        || !Object->TryGetBoolField(TEXT("tracking_valid"), bTracking)
        || !Object->TryGetBoolField(TEXT("synthetic_model"), bSynthetic)) return;
    if (!FMath::IsFinite(Seq) || Seq < 0 || Seq > 9007199254740991. || Seq != static_cast<double>(static_cast<int64>(Seq))
        || !FMath::IsFinite(Count) || Count < 0 || Count > MAX_int32 || Count != static_cast<double>(static_cast<int32>(Count))
        || !FMath::IsFinite(AgeMs) || AgeMs < 0 || !FMath::IsFinite(T) || T < 0 || NewSession.IsEmpty()) return;
    const bool bNewSession = NewSession != Session;
    if (!bNewSession && (static_cast<int64>(Seq) <= Sequence || Count < RepetitionCount || T < SourceTime)) return;
    FDateTime Sent;
    if (!FDateTime::ParseIso8601(*SentUtc, Sent)) return;
    // Both programs run on one host. UTC is only for wire age, not animation dt.
    const double WireAge = FMath::Max(0., (FDateTime::UtcNow()-Sent).GetTotalSeconds());
    SourceAgeMs = static_cast<float>(AgeMs+WireAge*1000.);
    const double Remaining = FMath::Max(0., static_cast<double>(TimeoutSeconds))-SourceAgeMs/1000.;
    const bool bFresh = Remaining > 0 && !bStale;
    const int32 Delta = bNewSession || bBaselineNextPacket ? 0 : static_cast<int32>(Count)-RepetitionCount;
    if (bNewSession) MotionFilter.Invalidate();
    Object->TryGetStringField(TEXT("recognition_mode"), Mode);
    RecognitionMode = Mode;
    Session = NewSession;
    Sequence = static_cast<int64>(Seq);
    RepetitionCount = static_cast<int32>(Count);
    SourceTime = T;
    bBaselineNextPacket = false;
    Phase = bFresh ? NewPhase : TEXT("tracking_lost");
    ExpiresAt = FPlatformTime::Seconds()+FMath::Max(0.,Remaining);
    bRecognitionValid = bFresh && bTracking && Phase != TEXT("unknown") && Phase != TEXT("tracking_lost");
    bQualityAssessed = false;
    Object->TryGetBoolField(TEXT("quality_assessed"), bQualityAssessed);
    bQualityAssessed = bQualityAssessed && bRecognitionValid;
    const TSharedPtr<FJsonObject>* Motion = nullptr;
    bool bValid = false;
    double Value = 0.;
    bMotionValid = bFresh && Object->TryGetObjectField(TEXT("motion"), Motion) && Motion && (*Motion).IsValid()
        && (*Motion)->TryGetBoolField(TEXT("valid"), bValid) && bValid
        && (*Motion)->TryGetNumberField(TEXT("value"), Value) && FMath::IsFinite(Value) && Value >= 0 && Value <= 1;
    if (bMotionValid) TargetMotion = static_cast<float>(Value);
    else MotionFilter.Invalidate();
    const bool bLiveModel = SourceMode == TEXT("live") && Mode == TEXT("learned") && !bSynthetic;
    if (bRecognitionValid && Delta > 0 && (bLiveModel || bAllowDemoEvents)) OnRepetitions.Broadcast(Delta);
}

void UJellyGymReceiverComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    bConnected = Socket.IsValid() && Socket->IsConnected();
    if (!bConnected) { Invalidate(); return; }
    if (Inbox.IsValid())
    {
        FString Message;
        {
            FScopeLock Lock(&Inbox->Mutex);
            Message = MoveTemp(Inbox->Latest);
            Inbox->Latest.Reset();
        }
        if (!Message.IsEmpty()) Consume(Message);
    }
    if (FPlatformTime::Seconds() > ExpiresAt) { Invalidate(); return; }
    if (bMotionValid)
    {
        SmoothedMotion = MotionFilter.Step(TargetMotion, DeltaTime, SmoothSeconds);
    }
    // On missing/stale input the display freezes. No extrapolated reps or hold time.
}
