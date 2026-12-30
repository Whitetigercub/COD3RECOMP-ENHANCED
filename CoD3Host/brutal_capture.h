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
struct CapturedActor {
    uint32_t handle{}, tick{}, lod{}, part{}, mode{}, mask{}, indices{}, mesh{}, submesh{}, alias{}, slot{};
    uint32_t declarationWords{}, materialParameters{};
    uint8_t declaration[512]{}, material[4096]{}, palette[92*64]{};
    uint64_t selectionEpoch{};
    Region region{};
    uint32_t entity{};
};
extern thread_local CapturedActor captureActor;

#include <atomic>
#include <mutex>
class CorpseSelectionTable;
extern std::mutex corpseSelectionMutex;
extern CorpseSelectionTable corpseSelections; // protected by corpseSelectionMutex

// Per-corpse failure handling. Callers of the *Locked forms must already hold
// corpseSelectionMutex. Local failures revoke, block and schedule cleanup for
// one handle only. Global failures revoke every selection and request the
// shared safety stop.
void ReportCorpseFailureLocked(uint32_t handle, uint32_t entity, const char* reason,
                               const char* context);
void ReportCorpseFailure(uint32_t handle, uint32_t entity, const char* reason,
                         const char* context);
void ReportCorpseGlobalFailureLocked(const char* reason, uint32_t handle, const char* context);
void ReportCorpseGlobalFailure(const char* reason, uint32_t handle, const char* context);
bool CorpseHandleBlocked(uint32_t handle, uint32_t entity = 0);
void ClearCorpseFailures();
