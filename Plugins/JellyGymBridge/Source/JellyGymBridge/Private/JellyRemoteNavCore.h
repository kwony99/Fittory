// JellyRemoteNavCore - engine-free helpers for the exhibition remote manager (UJellyRemoteSubsystem).
// Compiles without engine headers when JELLY_NAV_STANDALONE is defined (g++ test: Docs/AI_Handoff/claude_tools/remote_navcore_test.cpp).
#pragma once
#ifdef JELLY_NAV_STANDALONE
#include <cstdint>
typedef int32_t int32;
typedef uint8_t uint8;
#else
#include "CoreTypes.h"
#endif

/** Rectangle: top-left + size, all rectangles in the same space. */
struct FJellyNavRect
{
	float X, Y, W, H;
};

enum class EJellyNavDir : uint8
{
	Up,
	Down,
	Left,
	Right
};

/**
 * Next rectangle from From in Dir: among rectangles whose centre lies more than 1 px in that direction,
 * the one with the smallest (distance along Dir + SideWeight * sideways distance); ties -> lower index.
 * Left / Right only take rectangles in the same row (vertical overlap) or more sideways than up / down.
 * Returns -1 when there is none or From is out of range.
 */
int32 JellyPickInDirection(const FJellyNavRect* Rects, int32 Count, int32 From, EJellyNavDir Dir, float SideWeight = 2.f);

/** Rectangle whose centre is closest to (0, 0); -1 when Count is 0. */
int32 JellyPickTopLeft(const FJellyNavRect* Rects, int32 Count);

/** Day number used by the training save: (Year - 2000) * 365 + (Year - 2001) / 4 + DayOfYear (= BP_HomeManager DayNumOf). */
int32 JellyDayNumber(int32 Year, int32 DayOfYear);
