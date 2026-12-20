// JellyExhibitReset - "next visitor" saves for the exhibition (F10 in UJellyRemoteSubsystem).
#pragma once
#include "CoreMinimal.h"

class UWorld;
class UClass;

namespace JellyExhibit
{
	/**
	 * Writes the Training slot with two demo days (the day before yesterday and yesterday), so finishing one training
	 * today gives the 3-day reward. SaveClass = SG_Training. Fields: Days, SessDay, SessStart, SessEnd, SessSec, SessKcal, SessText.
	 * If a field is missing or has an unexpected type nothing is written and OutError says why.
	 */
	bool WriteDemoTraining(UClass* SaveClass, const FDateTime& Now, FString& OutError);

	/** Demo Training slot, delete the Locker slot (Settings untouched), then open Level (no options = opening first). */
	bool ResetForNextVisitor(UWorld* World, UClass* SaveClass, const FString& Level, FString& OutError);
}
