#pragma once
#include <cstdio>
#include <cstdint>
#include <string_view>
#include <initializer_list>

enum class Region : uint32_t { None, Head, LeftArm, RightArm, LeftLeg, RightLeg };
inline const char* RegionName(Region region)
{
    switch(region) {
    case Region::Head: return "head";
    case Region::LeftArm: return "left-arm";
    case Region::RightArm: return "right-arm";
    case Region::LeftLeg: return "left-leg";
    case Region::RightLeg: return "right-leg";
    default: return "stock";
    }
}
inline Region ParseRegion(std::string_view name)
{
    for (auto r : {Region::Head,Region::LeftArm,Region::RightArm,Region::LeftLeg,Region::RightLeg})
        if (name==RegionName(r)) return r;
    return Region::None;
}
extern Region corpseRegion; // protected by corpseSelectionMutex
struct CapturedActor {
    uint32_t handle{}, tick{}, lod{}, part{}, mode{}, mask{}, indices{}, mesh{}, submesh{}, alias{}, slot{};
    uint32_t declarationWords{}, materialParameters{};
    uint8_t declaration[512]{}, material[4096]{}, palette[92*64]{};
    uint64_t selectionEpoch{};
    Region region{};
};
extern thread_local CapturedActor captureActor;

#include <atomic>
#include <mutex>
extern std::mutex corpseSelectionMutex;
extern uint64_t corpseSelectionEpoch; // protected by corpseSelectionMutex
extern std::atomic<uint32_t> renderLocalCorpse;
extern std::atomic<bool> renderLocalFailed;
