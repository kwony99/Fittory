#pragma once
#include <algorithm>
#include <cmath>

// Engine-independent core, tested with a standard C++ compiler.
// This filters display values only; never use its output to award repetitions.
struct FJellyGymMotionFilter
{
    float Value = 0.f;
    bool HasValue = false;
    void Invalidate() { HasValue = false; }
    float Step(float Target, float DeltaSeconds, float SmoothSeconds)
    {
        if (!std::isfinite(Target) || !std::isfinite(DeltaSeconds) || !std::isfinite(SmoothSeconds)) return Value;
        Target = std::max(0.f, std::min(1.f, Target));
        if (!HasValue) { Value = Target; HasValue = true; return Value; }
        const float Alpha = 1.f-std::exp(-std::max(0.f,DeltaSeconds)/std::max(.01f,SmoothSeconds));
        Value += (Target-Value)*Alpha;
        return Value;
    }
};
