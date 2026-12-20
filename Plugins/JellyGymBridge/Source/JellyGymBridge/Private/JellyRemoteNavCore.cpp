// JellyRemoteNavCore - see header.
#include "JellyRemoteNavCore.h"

int32 JellyPickInDirection(const FJellyNavRect* Rects, int32 Count, int32 From, EJellyNavDir Dir, float SideWeight)
{
	if (!Rects || From < 0 || From >= Count)
	{
		return -1;
	}
	const float FX = Rects[From].X + Rects[From].W * 0.5f;
	const float FY = Rects[From].Y + Rects[From].H * 0.5f;
	int32 Best = -1;
	float BestScore = 0.f;
	for (int32 i = 0; i < Count; ++i)
	{
		if (i == From)
		{
			continue;
		}
		const float CX = Rects[i].X + Rects[i].W * 0.5f;
		const float CY = Rects[i].Y + Rects[i].H * 0.5f;
		float Along = 0.f;
		float Side = 0.f;
		switch (Dir)
		{
		case EJellyNavDir::Up:    Along = FY - CY; Side = CX - FX; break;
		case EJellyNavDir::Down:  Along = CY - FY; Side = CX - FX; break;
		case EJellyNavDir::Left:  Along = FX - CX; Side = CY - FY; break;
		case EJellyNavDir::Right: Along = CX - FX; Side = CY - FY; break;
		}
		if (Along <= 1.f)
		{
			continue;
		}
		if (Side < 0.f)
		{
			Side = -Side;
		}
		if (Dir == EJellyNavDir::Left || Dir == EJellyNavDir::Right)
		{
			// sideways moves stay in the row: the rows must overlap, or the target is more sideways than up / down
			const bool bOverlap = Rects[i].Y < Rects[From].Y + Rects[From].H && Rects[From].Y < Rects[i].Y + Rects[i].H;
			if (!bOverlap && Side > Along)
			{
				continue;
			}
		}
		const float Score = Along + SideWeight * Side;
		if (Best < 0 || Score < BestScore)
		{
			Best = i;
			BestScore = Score;
		}
	}
	return Best;
}

int32 JellyPickTopLeft(const FJellyNavRect* Rects, int32 Count)
{
	int32 Best = -1;
	float BestD = 0.f;
	for (int32 i = 0; Rects && i < Count; ++i)
	{
		const float CX = Rects[i].X + Rects[i].W * 0.5f;
		const float CY = Rects[i].Y + Rects[i].H * 0.5f;
		const float D = CX * CX + CY * CY;
		if (Best < 0 || D < BestD)
		{
			Best = i;
			BestD = D;
		}
	}
	return Best;
}

int32 JellyDayNumber(int32 Year, int32 DayOfYear)
{
	return (Year - 2000) * 365 + (Year - 2001) / 4 + DayOfYear;
}
