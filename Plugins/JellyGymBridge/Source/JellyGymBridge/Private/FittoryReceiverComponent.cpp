#include "FittoryReceiverComponent.h"
#include "IWebSocket.h"
#include "WebSocketsModule.h"
#include "Modules/ModuleManager.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "HAL/PlatformTime.h"
#include "Misc/DateTime.h"
#include "Misc/ScopeLock.h"
#include "Misc/Base64.h"
#include "Misc/Guid.h"
#include "Engine/Texture2D.h"
#include "ImageCore.h"
#include "ImageUtils.h"

struct FFittoryInbox { FCriticalSection Mutex; FString Latest; };
static bool ReadNumber(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, double& Value, double Min, double Max)
{
    return O->TryGetNumberField(Key, Value) && FMath::IsFinite(Value) && Value >= Min && Value <= Max;
}

UFittoryReceiverComponent::UFittoryReceiverComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.bTickEvenWhenPaused = true;
}
void UFittoryReceiverComponent::Connect()
{
    Disconnect();
    bWantsConnection = true;
    ReconnectAt = FPlatformTime::Seconds() + 2.;
    Inbox = MakeShared<FFittoryInbox, ESPMode::ThreadSafe>();
    const auto Shared = Inbox;
    FModuleManager::LoadModuleChecked<FWebSocketsModule>(TEXT("WebSockets"));
    Socket = FWebSocketsModule::Get().CreateWebSocket(ServerUrl);
    Socket->OnMessage().AddLambda([Shared](const FString& Message)
    {
        if (Message.Len() > 524288) return;
        FScopeLock Lock(&Shared->Mutex);
        Shared->Latest = Message;
    });
    Socket->Connect();
}
void UFittoryReceiverComponent::Invalidate()
{
    bFresh = bTrackingValid = bInputEnabled = bPreviewValid = bLowPose = false;
    bDepthReached = false;
    DepthProgress = 0.f;
    HoldSeconds = 0.f;
    Phase = TEXT("tracking_lost");
    RecognizedExercise = TEXT("unknown");
    MotionFilter.Invalidate();
}
void UFittoryReceiverComponent::Disconnect()
{
    bWantsConnection = false;
    if (Socket.IsValid()) { Socket->OnMessage().Clear(); Socket->Close(); Socket.Reset(); }
    Inbox.Reset();
    bConnected = false;
    bBaseline = true;
    SessionId.Reset();
    PreviewFrame = -1;
    Invalidate();
}
void UFittoryReceiverComponent::EndPlay(const EEndPlayReason::Type Reason)
{
    Disconnect();
    Super::EndPlay(Reason);
}
FString UFittoryReceiverComponent::Send(const TSharedRef<FJsonObject>& Command)
{
    if (!Socket.IsValid() || !Socket->IsConnected() || SessionId.IsEmpty() || !bFresh) return TEXT("");
    const FString Request = FGuid::NewGuid().ToString(EGuidFormats::Digits);
    Command->SetStringField(TEXT("protocol"), ProtocolName);
    Command->SetStringField(TEXT("session_id"), SessionId);
    Command->SetStringField(TEXT("mission_id"), MissionId);
    Command->SetStringField(TEXT("request_id"), Request);
    FString Json;
    const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Json);
    if (!FJsonSerializer::Serialize(Command, Writer)) return TEXT("");
    Socket->Send(Json);
    return Request;
}
FString UFittoryReceiverComponent::StartScene(FString NewSceneId, int32 TargetReps, float TargetHoldSeconds)
{
    auto Command = MakeShared<FJsonObject>();
    Command->SetStringField(TEXT("action"), TEXT("set_scene"));
    Command->SetStringField(TEXT("scene_id"), NewSceneId);
    if (TargetReps > 0) Command->SetNumberField(TEXT("target_reps"), TargetReps);
    if (TargetHoldSeconds > 0) Command->SetNumberField(TEXT("target_hold_seconds"), TargetHoldSeconds);
    return Send(Command);
}
FString UFittoryReceiverComponent::SendAction(FString Action)
{
    auto Command = MakeShared<FJsonObject>();
    Command->SetStringField(TEXT("action"), Action);
    return Send(Command);
}
void UFittoryReceiverComponent::UpdatePreview(const TSharedPtr<FJsonObject>& Packet)
{
    const TSharedPtr<FJsonObject>* Preview = nullptr;
    bPreviewValid = false;
    if (!Packet->TryGetObjectField(TEXT("preview"), Preview) || !Preview || !Preview->IsValid()) return;
    double Frame, Width, Height, T;
    FString Encoded;
    if (!ReadNumber(*Preview, TEXT("frame_id"), Frame, 0, 9007199254740991.)
        || !ReadNumber(*Preview, TEXT("timestamp_s"), T, 0, SourceTime)
        || SourceTime-T > .5
        || !ReadNumber(*Preview, TEXT("width"), Width, 1, 480)
        || !ReadNumber(*Preview, TEXT("height"), Height, 1, 480)) return;
    if (static_cast<int64>(Frame) == PreviewFrame) { bPreviewValid = CameraTexture != nullptr; return; }
    if (!(*Preview)->TryGetStringField(TEXT("jpeg_base64"), Encoded) || Encoded.Len() > 200000) return;
    TArray<uint8> Compressed;
    if (!FBase64::Decode(Encoded, Compressed)) return;
    FImage Image;
    if (!FImageUtils::DecompressImage(Compressed.GetData(), Compressed.Num(), Image)
        || Image.SizeX != static_cast<int32>(Width) || Image.SizeY != static_cast<int32>(Height)
        || Image.NumSlices != 1) return;
    Image.ChangeFormat(ERawImageFormat::BGRA8, EGammaSpace::sRGB);
    if (!CameraTexture || CameraTexture->GetSizeX() != Image.SizeX || CameraTexture->GetSizeY() != Image.SizeY)
    {
        CameraTexture = UTexture2D::CreateTransient(Image.SizeX, Image.SizeY, PF_B8G8R8A8);
        if (!CameraTexture) return;
        CameraTexture->NeverStream = true;
        CameraTexture->SRGB = true;
        CameraTexture->UpdateResource();
    }
    auto* Data = new uint8[Image.RawData.Num()];
    FMemory::Memcpy(Data, Image.RawData.GetData(), Image.RawData.Num());
    auto* Region = new FUpdateTextureRegion2D(0, 0, 0, 0, Image.SizeX, Image.SizeY);
    CameraTexture->UpdateTextureRegions(0, 1, Region, Image.SizeX*4, 4, Data,
        [](uint8* Bytes, const FUpdateTextureRegion2D* Regions) { delete[] Bytes; delete Regions; });
    PreviewFrame = static_cast<int64>(Frame);
    bPreviewValid = true;
}
void UFittoryReceiverComponent::Consume(const FString& Message)
{
    TSharedPtr<FJsonObject> O;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Message), O) || !O.IsValid()) return;
    FString Protocol, NewSession, SentUtc, NewMission, NewStage, NewScene, NewPhase;
    double Seq, EventSeq, Age, T, P, Hold, Reps;
    bool Stale, Tracking, Input, ShowDemo, Low;
    if (!O->TryGetStringField(TEXT("protocol"), Protocol) || Protocol != ProtocolName
        || !O->TryGetStringField(TEXT("session_id"), NewSession) || NewSession.IsEmpty()
        || !O->TryGetStringField(TEXT("sent_at_utc"), SentUtc)
        || !O->TryGetStringField(TEXT("mission_id"), NewMission)
        || !O->TryGetStringField(TEXT("scene_id"), NewScene)
        || !O->TryGetStringField(TEXT("stage"), NewStage)
        || !O->TryGetStringField(TEXT("phase"), NewPhase)
        || !ReadNumber(O, TEXT("sequence"), Seq, 0, 9007199254740991.)
        || !ReadNumber(O, TEXT("last_event_sequence"), EventSeq, 0, 9007199254740991.)
        || !ReadNumber(O, TEXT("timestamp_s"), T, 0, 1.e12)
        || !ReadNumber(O, TEXT("source_age_ms"), Age, 0, 1.e12)
        || !ReadNumber(O, TEXT("progress"), P, 0, 1)
        || !ReadNumber(O, TEXT("hold_seconds"), Hold, 0, 60)
        || !ReadNumber(O, TEXT("accepted_repetitions"), Reps, 0, MAX_int32)
        || !O->TryGetBoolField(TEXT("stale"), Stale)
        || !O->TryGetBoolField(TEXT("tracking_valid"), Tracking)
        || !O->TryGetBoolField(TEXT("input_enabled"), Input)
        || !O->TryGetBoolField(TEXT("show_demo"), ShowDemo)
        || !O->TryGetBoolField(TEXT("low_pose"), Low)) return;
    if (Seq != static_cast<double>(static_cast<int64>(Seq)) || EventSeq != static_cast<double>(static_cast<int64>(EventSeq))) return;
    const bool NewProcess = NewSession != SessionId;
    if (!NewProcess && (Seq <= Sequence || EventSeq < LastEventSequence || T < SourceTime)) return;
    FDateTime Sent;
    if (!FDateTime::ParseIso8601(*SentUtc, Sent)) return;
    const double Remaining = .5-Age/1000.-FMath::Max(0., (FDateTime::UtcNow()-Sent).GetTotalSeconds());
    const bool First = NewProcess || bBaseline || FPlatformTime::Seconds() > ExpiresAt;
    if (NewProcess) { PreviewFrame = -1; MotionFilter.Invalidate(); }
    SessionId = NewSession; Sequence = static_cast<int64>(Seq); SourceTime = T;
    bFresh = !Stale && Remaining > 0;
    ExpiresAt = FPlatformTime::Seconds()+FMath::Max(0., Remaining);
    SceneId = NewScene; MissionId = NewMission; Stage = NewStage; Phase = NewPhase;
    Progress = P; AcceptedRepetitions = static_cast<int32>(Reps);
    ExpectedExercise.Reset(); RecognizedExercise.Reset();
    O->TryGetStringField(TEXT("expected_exercise"), ExpectedExercise);
    O->TryGetStringField(TEXT("recognized_exercise"), RecognizedExercise);
    double Attempts, Rejected, Uncertain;
    AttemptedRepetitions = ReadNumber(O, TEXT("attempted_repetitions"), Attempts, 0, MAX_int32) ? static_cast<int32>(Attempts) : 0;
    RejectedRepetitions = ReadNumber(O, TEXT("rejected_repetitions"), Rejected, 0, MAX_int32) ? static_cast<int32>(Rejected) : 0;
    UncertainRepetitions = ReadNumber(O, TEXT("uncertain_repetitions"), Uncertain, 0, MAX_int32) ? static_cast<int32>(Uncertain) : 0;
    double Wrong, Target, Depth;
    WrongExerciseRepetitions = ReadNumber(O, TEXT("wrong_exercise_repetitions"), Wrong, 0, MAX_int32) ? static_cast<int32>(Wrong) : 0;
    TargetRepetitions = ReadNumber(O, TEXT("target_repetitions"), Target, 0, MAX_int32) ? static_cast<int32>(Target) : 0;
    DepthProgress = bFresh && Tracking && ReadNumber(O, TEXT("depth_progress"), Depth, 0, 1) ? Depth : 0.f;
    bool Reached = false;
    O->TryGetBoolField(TEXT("depth_reached"), Reached);
    bDepthReached = bFresh && Tracking && Reached;
    HoldSeconds = bFresh && Tracking ? Hold : 0.f;
    bTrackingValid = bFresh && Tracking; bInputEnabled = bTrackingValid && Input;
    bShowDemo = ShowDemo; bLowPose = bTrackingValid && Low;
    O->TryGetStringField(TEXT("feedback"), Feedback);
    double Crouch;
    if (bTrackingValid && ReadNumber(O, TEXT("crouch_amount"), Crouch, 0, 1)) TargetCrouch = Crouch;
    else MotionFilter.Invalidate();
    const TSharedPtr<FJsonObject>* Quality = nullptr;
    QualityDecision.Reset(); LastModelScore = -1.f;
    if (O->TryGetObjectField(TEXT("quality"), Quality) && Quality && Quality->IsValid())
    {
        (*Quality)->TryGetStringField(TEXT("decision"), QualityDecision);
        double Score;
        if (ReadNumber(*Quality, TEXT("model_score_correct"), Score, 0, 1)) LastModelScore = Score;
    }
    const TSharedPtr<FJsonObject>* Ack = nullptr;
    if (O->TryGetObjectField(TEXT("last_ack"), Ack) && Ack && Ack->IsValid())
    {
        (*Ack)->TryGetStringField(TEXT("request_id"), LastRequestId);
        LastRequestMissionId.Reset();
        (*Ack)->TryGetStringField(TEXT("mission_id"), LastRequestMissionId);
        (*Ack)->TryGetBoolField(TEXT("ok"), bLastRequestOK);
        LastRequestError.Reset(); (*Ack)->TryGetStringField(TEXT("error"), LastRequestError);
    }
    if (bFresh) UpdatePreview(O); else Invalidate();
    const TArray<TSharedPtr<FJsonValue>>* Events = nullptr;
    if (bFresh && !First && O->TryGetArrayField(TEXT("events"), Events) && Events && Events->Num() <= 64)
    {
        for (const auto& Value : *Events)
        {
            if (Value->Type != EJson::Object) continue;
            const auto E = Value->AsObject();
            double N; FString Mission, Type, Action, Reason;
            if (!ReadNumber(E, TEXT("sequence"), N, 0, EventSeq) || N <= LastEventSequence
                || !E->TryGetStringField(TEXT("mission_id"), Mission) || Mission != MissionId
                || !E->TryGetStringField(TEXT("type"), Type)) continue;
            E->TryGetStringField(TEXT("action"), Action); E->TryGetStringField(TEXT("reason"), Reason);
            if (ProtocolName == TEXT("fittory.exercise.v1") &&
                (Type == TEXT("repetition_assessed") || Type == TEXT("movement_ignored") || Type == TEXT("assessment_unavailable")))
            {
                FFittoryExerciseResult Result;
                Result.Type = Type; Result.MissionId = Mission; Result.Reason = Reason;
                E->TryGetStringField(TEXT("event_id"), Result.EventId);
                E->TryGetStringField(TEXT("decision"), Result.Decision);
                E->TryGetStringField(TEXT("feedback_code"), Result.FeedbackCode);
                E->TryGetStringField(TEXT("message"), Result.Message);
                E->TryGetStringField(TEXT("expected_exercise"), Result.ExpectedExercise);
                E->TryGetStringField(TEXT("recognized_exercise"), Result.RecognizedExercise);
                double Count;
                if (ReadNumber(E, TEXT("accepted_repetitions"), Count, 0, MAX_int32))
                    Result.AcceptedRepetitions = static_cast<int32>(Count);
                OnExerciseResult.Broadcast(Result);
            }
            OnFittoryEvent.Broadcast(Type, Action, Reason, Mission);
        }
    }
    LastEventSequence = static_cast<int64>(EventSeq);
    bBaseline = false;
}
void UFittoryReceiverComponent::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* TickFunction)
{
    Super::TickComponent(Dt, TickType, TickFunction);
    bConnected = Socket.IsValid() && Socket->IsConnected();
    if (!bConnected)
    {
        Invalidate();
        if (bWantsConnection && bAutoReconnect && FPlatformTime::Seconds() >= ReconnectAt) Connect();
        return;
    }
    if (Inbox.IsValid())
    {
        FString Message;
        { FScopeLock Lock(&Inbox->Mutex); Message = MoveTemp(Inbox->Latest); Inbox->Latest.Reset(); }
        if (!Message.IsEmpty()) Consume(Message);
    }
    if (FPlatformTime::Seconds() > ExpiresAt) { Invalidate(); return; }
    if (bTrackingValid) SmoothedCrouch = MotionFilter.Step(TargetCrouch, Dt, SmoothSeconds);
}
