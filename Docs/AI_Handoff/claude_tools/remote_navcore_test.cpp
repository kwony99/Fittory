// remote_navcore_test.cpp - g++ test for JellyRemoteNavCore (remote manager move / day number), no engine needed.
// Run (Claude workspace):  g++ -std=c++17 -DJELLY_NAV_STANDALONE -I<Private> remote_navcore_test.cpp <Private>/JellyRemoteNavCore.cpp && ./a.out
#include "JellyRemoteNavCore.h"
#include <cstdio>

static int Fails = 0;
#define CHECK(c) do { if (!(c)) { std::printf("FAIL line %d: %s\n", __LINE__, #c); ++Fails; } } while (0)

int main()
{
	using D = EJellyNavDir;
	{ // row_two
		FJellyNavRect R[] = {{0, 0, 100, 50}, {200, 0, 100, 50}};
		CHECK(JellyPickInDirection(R, 2, 0, D::Right) == 1);
		CHECK(JellyPickInDirection(R, 2, 1, D::Left) == 0);
		CHECK(JellyPickInDirection(R, 2, 1, D::Right) == -1);
		CHECK(JellyPickInDirection(R, 2, 0, D::Up) == -1);
	}
	{ // locker_grid: 3 x 2 cards + one wide button below
		FJellyNavRect R[] = {{0, 0, 200, 280}, {220, 0, 200, 280}, {440, 0, 200, 280},
		                     {0, 300, 200, 280}, {220, 300, 200, 280}, {440, 300, 200, 280}, {0, 650, 640, 80}};
		CHECK(JellyPickInDirection(R, 7, 0, D::Right) == 1);
		CHECK(JellyPickInDirection(R, 7, 0, D::Down) == 3);
		CHECK(JellyPickInDirection(R, 7, 4, D::Down) == 6);
		CHECK(JellyPickInDirection(R, 7, 6, D::Up) == 4);
	}
	{ // prefer_straight
		FJellyNavRect R[] = {{0, 0, 100, 100}, {150, 300, 100, 100}, {0, 400, 100, 100}};
		CHECK(JellyPickInDirection(R, 3, 0, D::Down) == 2);
	}
	{ // tie_lower_index
		FJellyNavRect R[] = {{100, 0, 100, 100}, {0, 200, 100, 100}, {200, 200, 100, 100}};
		CHECK(JellyPickInDirection(R, 3, 0, D::Down) == 1);
	}
	{ // bad_from
		FJellyNavRect R[] = {{0, 0, 10, 10}, {50, 0, 10, 10}};
		CHECK(JellyPickInDirection(R, 2, -1, D::Right) == -1);
		CHECK(JellyPickInDirection(R, 2, 2, D::Right) == -1);
		CHECK(JellyPickInDirection(nullptr, 0, 0, D::Right) == -1);
	}
	{ // top_left
		FJellyNavRect R[] = {{500, 10, 50, 50}, {10, 400, 50, 50}, {20, 20, 50, 50}};
		CHECK(JellyPickTopLeft(R, 3) == 2);
		CHECK(JellyPickTopLeft(R, 0) == -1);
	}
	{ // same_row_not_up: a button only 1 px higher is not "up"
		FJellyNavRect R[] = {{0, 100, 100, 50}, {200, 99.5f, 100, 50}};
		CHECK(JellyPickInDirection(R, 2, 0, D::Up) == -1);
	}
	{ // row_only_sideways: Right from a wide bottom button does not jump up to a tab above it (home screen 12/14)
		FJellyNavRect R[] = {{865, 767, 623, 84}, {1083, 336, 198, 61}, {877, 865, 600, 47}};
		CHECK(JellyPickInDirection(R, 3, 0, D::Right) == -1);
		CHECK(JellyPickInDirection(R, 3, 0, D::Up) == 1);
	}
	{ // sideways_cone: a slightly lower button to the right (no overlap) still counts when it is more right than down
		FJellyNavRect R[] = {{0, 0, 100, 40}, {300, 60, 100, 40}};
		CHECK(JellyPickInDirection(R, 2, 0, D::Right) == 1);
	}
	{ // home_tabs_up: Up from a tab may still go diagonally to the top bar
		FJellyNavRect R[] = {{877, 336, 205, 61}, {513, 154, 139, 46}, {315, 154, 167, 46}};
		CHECK(JellyPickInDirection(R, 3, 0, D::Up) == 1);
	}
	{ // day_numbers (= BP DayNumOf)
		CHECK(JellyDayNumber(2026, 328) == 9824);
		CHECK(JellyDayNumber(2026, 365) == 9861);
		CHECK(JellyDayNumber(2027, 1) == 9862);
		CHECK(JellyDayNumber(2028, 61) == JellyDayNumber(2028, 60) + 1);
	}
	if (Fails == 0) std::printf("ALL OK\n");
	return Fails == 0 ? 0 : 1;
}
