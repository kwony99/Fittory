// JellyExhibitReset - see header. Korean text is stored as universal character escapes.
#include "JellyExhibitReset.h"
#include "JellyRemoteNavCore.h"
#include "GameFramework/SaveGame.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "UObject/UnrealType.h"

namespace
{
	struct FDemoSession
	{
		int32 DaysAgo;
		int32 Start;   // minute of the day
		int32 End;
		int32 Sec;
		int32 Kcal;
		FString Text;
	};

	FArrayProperty* ArrayField(UClass* C, const TCHAR* Name, bool bString, FString& Err)
	{
		FArrayProperty* A = CastField<FArrayProperty>(C->FindPropertyByName(FName(Name)));
		if (!A)
		{
			Err += FString::Printf(TEXT("missing array %s; "), Name);
			return nullptr;
		}
		const bool bOk = bString ? A->Inner->IsA<FStrProperty>() : A->Inner->IsA<FNumericProperty>();
		if (!bOk)
		{
			Err += FString::Printf(TEXT("%s has type %s; "), Name, *A->Inner->GetClass()->GetName());
			return nullptr;
		}
		return A;
	}

	void AddNumber(FArrayProperty* A, UObject* Obj, double V)
	{
		FScriptArrayHelper H(A, A->ContainerPtrToValuePtr<void>(Obj));
		const int32 I = H.AddValue();
		FNumericProperty* N = CastField<FNumericProperty>(A->Inner);
		if (N->IsFloatingPoint())
		{
			N->SetFloatingPointPropertyValue(H.GetRawPtr(I), V);
		}
		else
		{
			N->SetIntPropertyValue(H.GetRawPtr(I), (int64)FMath::RoundToDouble(V));
		}
	}

	void AddString(FArrayProperty* A, UObject* Obj, const FString& S)
	{
		FScriptArrayHelper H(A, A->ContainerPtrToValuePtr<void>(Obj));
		const int32 I = H.AddValue();
		CastField<FStrProperty>(A->Inner)->SetPropertyValue(H.GetRawPtr(I), S);
	}
}

bool JellyExhibit::WriteDemoTraining(UClass* SaveClass, const FDateTime& Now, FString& OutError)
{
	if (!SaveClass || !SaveClass->IsChildOf(USaveGame::StaticClass()))
	{
		OutError = TEXT("training save class not found");
		return false;
	}
	FString Err;
	FArrayProperty* Days = ArrayField(SaveClass, TEXT("Days"), false, Err);
	FArrayProperty* SDay = ArrayField(SaveClass, TEXT("SessDay"), false, Err);
	FArrayProperty* SStart = ArrayField(SaveClass, TEXT("SessStart"), false, Err);
	FArrayProperty* SEnd = ArrayField(SaveClass, TEXT("SessEnd"), false, Err);
	FArrayProperty* SSec = ArrayField(SaveClass, TEXT("SessSec"), false, Err);
	FArrayProperty* SKcal = ArrayField(SaveClass, TEXT("SessKcal"), false, Err);
	FArrayProperty* SText = ArrayField(SaveClass, TEXT("SessText"), true, Err);
	if (!Err.IsEmpty())
	{
		OutError = Err;
		return false;
	}
	USaveGame* SG = UGameplayStatics::CreateSaveGameObject(SaveClass);
	if (!SG)
	{
		OutError = TEXT("could not create the training save object");
		return false;
	}
	// 12/15: the first record named the side lunge - it left the training list, so it says lunge now
	const FDemoSession Demo[] = {
		{2, 1110, 1124, 840, 32, FString(TEXT("\uC2A4\uCFFC\uD2B8 10\uD68C \u00B7 \uB7F0\uC9C0 10\uD68C"))},
		{1, 1145, 1157, 720, 28, FString(TEXT("\uC810\uD504 \uC2A4\uCFFC\uD2B8 10\uD68C \u00B7 \uD06C\uB85C\uC2A4 \uD06C\uB7F0\uCE58 10\uD68C"))},
	};
	for (const FDemoSession& D : Demo)
	{
		const FDateTime Day = Now - FTimespan::FromDays(D.DaysAgo);
		const int32 DayNum = JellyDayNumber(Day.GetYear(), Day.GetDayOfYear());
		AddNumber(Days, SG, DayNum);
		AddNumber(SDay, SG, DayNum);
		AddNumber(SStart, SG, D.Start);
		AddNumber(SEnd, SG, D.End);
		AddNumber(SSec, SG, D.Sec);
		AddNumber(SKcal, SG, D.Kcal);
		AddString(SText, SG, D.Text);
	}
	if (!UGameplayStatics::SaveGameToSlot(SG, TEXT("Training"), 0))
	{
		OutError = TEXT("SaveGameToSlot(Training) failed");
		return false;
	}
	return true;
}

bool JellyExhibit::ResetForNextVisitor(UWorld* World, UClass* SaveClass, const FString& Level, FString& OutError)
{
	if (!World)
	{
		OutError = TEXT("no world");
		return false;
	}
	if (!WriteDemoTraining(SaveClass, FDateTime::Now(), OutError))
	{
		return false;
	}
	if (UGameplayStatics::DoesSaveGameExist(TEXT("Locker"), 0))
	{
		UGameplayStatics::DeleteGameInSlot(TEXT("Locker"), 0);
	}
	UGameplayStatics::OpenLevel(World, FName(*Level));
	return true;
}
