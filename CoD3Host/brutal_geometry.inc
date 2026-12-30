// Included by the SP D3D11 renderer. The existing render lock owns these caches.
#include "brutal_capture.h"
#include "brutal_corpse_state.h"

namespace
{
struct CorpseGpuSurface
{
    ComPtr<ID3D11ShaderResourceView> vertices;
    ComPtr<ID3D11Buffer> indices;
};

struct CorpseGeometryCache
{
    uint32_t lastHandle{};
    uint64_t lastEpoch{};
    bool completionFailed{};
    ComPtr<ID3D11Query> completion;
    std::vector<OwnedSurface> surfaces;
    std::vector<CorpseGpuSurface> gpu;
    std::set<std::tuple<unsigned, unsigned, unsigned, unsigned, uint32_t>> reported;
};

std::atomic<bool> corpseGeometryClosing{};
CorpseGeometryRegistry<CorpseGeometryCache> corpseGeometryCaches;

bool CorpseDeviceLost()
{
    return !g_device || FAILED(g_device->GetDeviceRemovedReason());
}

void CorpseDrawLog(const char* event, uint32_t handle, const CapturedActor& actor = {},
                   uint32_t indexCount = 0, uint64_t epoch = 0, std::string_view campaign = {})
{
    if (FILE* file = fopen("phase3f-draw.log", "a"))
    {
        fprintf(file, "%s h=%08X tick=%u pass=%u mask=%08X lod=%u part=%u stock=%u actual=%u epoch=%llu region=%s campaign=%s\n",
                event, handle, actor.tick, actor.mode, actor.mask, actor.lod, actor.part, actor.indices, indexCount, (unsigned long long)epoch, RegionName(actor.region),
                campaign.empty() ? "-" : std::string(campaign).c_str());
        fclose(file);
    }
}

void UnbindCorpseCache(const CorpseGeometryCache& cache)
{
    // Replacement only changes the first vertex buffer and the index buffer.
    // The existing state mirror must agree with the explicit unbind.
    for (const auto& surface : cache.gpu)
    {
        for (unsigned slot = 0; slot < std::size(g_bound.vertexBuffers); ++slot)
        {
            if (g_bound.vertexBuffers[slot] != surface.vertices.Get()) continue;
            ID3D11ShaderResourceView* empty = nullptr;
            g_context->VSSetShaderResources(32 + slot, 1, &empty);
            g_bound.vertexBuffers[slot] = nullptr;
        }
        if (g_bound.indexBuffer == surface.indices.Get())
        {
            g_context->IASetIndexBuffer(nullptr, DXGI_FORMAT_R16_UINT, 0);
            g_bound.indexBuffer = nullptr;
            g_bound.indexBufferSet = false;
        }
    }
}

void UnbindCorpseGeometry()
{
    corpseGeometryCaches.ForEachActive([](std::string_view, Region, const CorpseGeometryCache& cache) {
        UnbindCorpseCache(cache);
    });
}

void RetireCorpseGeometry()
{
    if (!corpseGeometryCaches.ActiveCount() && !corpseGeometryCaches.RetiredCount()) return;
    size_t retired = 0;
    {
        std::lock_guard lock(corpseSelectionMutex);
        const bool closing = corpseGeometryClosing.load();
        retired = corpseGeometryCaches.RetireUnused(
            [&](std::string_view campaign, Region region) {
                return closing || !corpseSelections.AnyFor(campaign, region);
            },
            [&](std::string_view, Region retireRegion, CorpseGeometryCache& cache) {
                UnbindCorpseCache(cache);
                g_context->End(cache.completion.Get());
                CapturedActor stub{};
                stub.region = retireRegion;
                CorpseDrawLog("gpu-retirement-pending", cache.lastHandle, stub, 0, cache.lastEpoch);
            });
    }
    if (retired) g_context->Flush();
    corpseGeometryCaches.ReleaseCompleted([&](CorpseGeometryCache& cache) {
        CorpseQueryResult queryResult = CorpseQueryResult::Pending;
        if (!cache.completionFailed)
        {
            const auto result = g_context->GetData(cache.completion.Get(), nullptr, 0, D3D11_ASYNC_GETDATA_DONOTFLUSH);
            queryResult = result == S_OK ? CorpseQueryResult::Complete
                          : result == S_FALSE ? CorpseQueryResult::Pending
                                              : CorpseQueryResult::Failed;
        }
        switch (ClassifyCorpseRelease(queryResult, CorpseDeviceLost(), cache.completionFailed))
        {
            case CorpseReleaseDecision::Release:
                CorpseDrawLog("gpu-release", cache.lastHandle, {}, 0, cache.lastEpoch);
                return true;
            case CorpseReleaseDecision::Keep:
                return false;
            case CorpseReleaseDecision::KeepFailedReportGlobal:
                // A completion query that fails on a live device cannot prove
                // the GPU finished with these resources. Keep them deferred.
                cache.completionFailed = true;
                CorpseDrawLog("gpu-query-failed", cache.lastHandle, {}, 0, cache.lastEpoch);
                ReportCorpseGlobalFailure("completion-query-failed", cache.lastHandle,
                                          "deferred-retirement-preserved");
                return false;
            case CorpseReleaseDecision::ReleaseReportGlobal:
                CorpseDrawLog("gpu-device-removed", cache.lastHandle, {}, 0, cache.lastEpoch);
                ReportCorpseGlobalFailure("device-removed", cache.lastHandle,
                                          cache.completionFailed ? "deferred-retirement" : "completion-query");
                return true;
        }
        return false;
    });
}

ComPtr<ID3D11Buffer> CorpseBuffer(const std::vector<uint8_t>& bytes, UINT binding, UINT misc = 0)
{
    ComPtr<ID3D11Buffer> buffer;
    const D3D11_BUFFER_DESC desc{unsigned(bytes.size()), D3D11_USAGE_IMMUTABLE, binding, 0, misc, 0};
    const D3D11_SUBRESOURCE_DATA data{bytes.data(), 0, 0};
    g_device->CreateBuffer(&desc, &data, &buffer);
    return buffer;
}

enum class CorpseGeometryLoad
{
    Loaded,
    Capacity,
    InvalidSurface,
    AllocationFailed,
    QueryFailed,
    DeviceLost,
};

CorpseGeometryLoad LoadCorpseGeometry(std::string_view campaign, Region region,
                                      const CapturedActor* actor = nullptr)
{
    if (corpseGeometryCaches.Find(campaign, region)) return CorpseGeometryLoad::Loaded;
    if (corpseGeometryCaches.ActiveCount() >= CorpseGeometryRegistry<CorpseGeometryCache>::MaxActive)
    {
        static bool logged = false;
        if (!logged)
        {
            logged = true;
            CorpseDrawLog("geometry-cache-full", actor ? actor->handle : 0,
                          actor ? *actor : CapturedActor{}, 0, actor ? actor->selectionEpoch : 0);
        }
        return CorpseGeometryLoad::Capacity;
    }
    CorpseGeometryCache next;
    const D3D11_QUERY_DESC query{D3D11_QUERY_EVENT, 0};
    if (FAILED(g_device->CreateQuery(&query, &next.completion)))
        return CorpseDeviceLost() ? CorpseGeometryLoad::DeviceLost : CorpseGeometryLoad::QueryFailed;
    next.surfaces = ReplayGeometry(campaign, region);
    if (next.surfaces.empty() || next.surfaces.size() > 32) return CorpseGeometryLoad::InvalidSurface;
    for (const auto& surface : next.surfaces)
    {
        if(surface.mode!=1) { next.gpu.emplace_back(); continue; }
        if (surface.vertices.size() % 4 || surface.indexCount % 3) return CorpseGeometryLoad::InvalidSurface;
        const auto vertices = CorpseBuffer(surface.vertices, D3D11_BIND_SHADER_RESOURCE,
                                           D3D11_RESOURCE_MISC_BUFFER_ALLOW_RAW_VIEWS);
        auto indices = CorpseBuffer(surface.indices, D3D11_BIND_INDEX_BUFFER);
        if (!vertices || !indices)
            return CorpseDeviceLost() ? CorpseGeometryLoad::DeviceLost : CorpseGeometryLoad::AllocationFailed;
        D3D11_SHADER_RESOURCE_VIEW_DESC desc{};
        desc.Format = DXGI_FORMAT_R32_TYPELESS;
        desc.ViewDimension = D3D11_SRV_DIMENSION_BUFFEREX;
        desc.BufferEx.NumElements = unsigned(surface.vertices.size() / 4);
        desc.BufferEx.Flags = D3D11_BUFFEREX_SRV_FLAG_RAW;
        ComPtr<ID3D11ShaderResourceView> view;
        if (FAILED(g_device->CreateShaderResourceView(vertices.Get(), &desc, &view)))
            return CorpseDeviceLost() ? CorpseGeometryLoad::DeviceLost : CorpseGeometryLoad::AllocationFailed;
        next.gpu.push_back({std::move(view), std::move(indices)});
    }
    auto* entry = corpseGeometryCaches.FindOrAdd(campaign, region);
    if (!entry) return CorpseGeometryLoad::Capacity;
    const auto surfaceCount = next.surfaces.size();
    entry->cache = std::move(next);
    {
        CapturedActor stub = actor ? *actor : CapturedActor{};
        stub.region = region;
        CorpseDrawLog("geometry-cache-loaded", actor ? actor->handle : 0, stub,
                      unsigned(surfaceCount), actor ? actor->selectionEpoch : 0);
    }
    return CorpseGeometryLoad::Loaded;
}

bool SuppressOrReplaceCorpseGeometry(RenderState::DrawCommand& command, const CapturedActor& actor)
{
    // Render::Draw holds corpseSelectionMutex whenever captureActor.handle is set.
    static std::set<std::tuple<uint32_t, uint64_t, std::string_view>> fallbackSeen;
    const auto fallbackLog = [&](std::string_view reason, std::string_view campaign = {}) {
        // One stock-fallback record per handle/epoch/reason: stale or failed
        // captures can be presented every draw until cleanup drains.
        if (fallbackSeen.emplace(actor.handle, actor.selectionEpoch, reason).second)
            CorpseDrawLog("CORPSE-RENDER-FALLBACK", actor.handle, actor, 0, actor.selectionEpoch, campaign);
    };
    if (corpseGeometryClosing.load() || !actor.handle || !actor.selectionEpoch ||
        actor.region == Region::None) return false;
    if (!CurrentCorpseSelection(corpseSelections, actor.handle, actor.selectionEpoch, actor.region))
    {
        const char* staleReason = corpseSelections.Blocked(actor.handle, actor.entity)
                                      ? "blocked-capture-stock" : "stale-capture-stock";
        CorpseDrawLog(staleReason, actor.handle, actor, 0, actor.selectionEpoch);
        fallbackLog(staleReason);
        return false;
    }
    uint64_t epoch{};
    Region region{};
    std::string_view campaign;
    if (!corpseSelections.Lookup(actor.handle, epoch, region, &campaign) ||
        epoch != actor.selectionEpoch || region != actor.region || campaign.empty())
    {
        CorpseDrawLog("stale-capture-stock", actor.handle, actor, 0, actor.selectionEpoch);
        fallbackLog("stale-capture-stock");
        return false;
    }
    if (!Settings::DismembermentEnabled() || (actor.mode != 4 && actor.mode != 5)) return false;
    bool cacheLoaded = false;
    size_t surfaceIndex = size_t(-1);
    const auto fail = [&](const char* reason, const char* detail = "") {
        char context[288];
        snprintf(context, sizeof(context),
                 "draw tick=%u lod=%u part=%u stock=%u mode=%u mask=%u epoch=%llu region=%s cacheLoaded=%u surface=%d %s",
                 actor.tick, actor.lod, actor.part, actor.indices, actor.mode, actor.mask,
                 (unsigned long long)actor.selectionEpoch, RegionName(actor.region),
                 unsigned(cacheLoaded), surfaceIndex == size_t(-1) ? -1 : int(surfaceIndex),
                 detail ? detail : "");
        CorpseDrawLog(reason, actor.handle, actor, 0, actor.selectionEpoch);
        fallbackLog(reason, campaign);
        ReportCorpseFailureLocked(actor.handle, actor.entity, reason, context);
        return false;
    };
    auto* entry = corpseGeometryCaches.Find(campaign, region);
    if (!entry)
    {
        const auto loaded = LoadCorpseGeometry(campaign, region, &actor);
        if (loaded == CorpseGeometryLoad::Capacity) return false;
        if (loaded == CorpseGeometryLoad::DeviceLost)
        {
            CorpseDrawLog("device-removed-upload", actor.handle, actor, 0, actor.selectionEpoch);
            ReportCorpseGlobalFailureLocked("device-removed", actor.handle, "geometry-cache");
            return false;
        }
        if (loaded == CorpseGeometryLoad::InvalidSurface)
            return fail("missing-or-invalid-geometry-surface", "payload-or-surface");
        if (loaded == CorpseGeometryLoad::QueryFailed)
            return fail("completion-query-failed", "cache-query-creation");
        if (loaded == CorpseGeometryLoad::AllocationFailed)
            return fail("geometry-upload-failed", "buffer-or-view-creation");
        entry = corpseGeometryCaches.Find(campaign, region);
        if (!entry) return fail("geometry-upload-failed", "cache-missing-after-load");
    }
    cacheLoaded = true;
    auto& cache = entry->cache;
    cache.lastHandle = actor.handle;
    cache.lastEpoch = actor.selectionEpoch;
    const auto& surfaces = cache.surfaces;
    const auto found = std::find_if(surfaces.begin(), surfaces.end(), [&](const auto& item) {
        return item.lod == actor.lod && item.part == actor.part && item.stockIndices == actor.indices;
    });
    if (found == surfaces.end())
        return fail("missing-geometry-surface", "no-surface-for-lod-part-stock");
    surfaceIndex = size_t(found - surfaces.begin());
    if(found->mode==0) return false;
    if (!command.indexed || command.indexCount != actor.indices || command.rectangles
        || command.baseVertex != 0 || command.bufferCount != 1 || !command.buffers[0].view
        || command.topology != D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST)
        return fail("unsupported-command", "command-shape");
    if (actor.declarationWords * 4 != found->declaration.size()
        || memcmp(actor.declaration, found->declaration.data(), found->declaration.size()) != 0)
        return fail("declaration-mismatch", "declaration-bytes");
    D3D11_SHADER_RESOURCE_VIEW_DESC original{};
    command.buffers[0].view->GetDesc(&original);
    if (original.Format != DXGI_FORMAT_R32_TYPELESS || original.ViewDimension != D3D11_SRV_DIMENSION_BUFFEREX
        || original.BufferEx.FirstElement != 0 || original.BufferEx.Flags != D3D11_BUFFEREX_SRV_FLAG_RAW)
        return fail("unsupported-vertex-view", "vertex-srv-desc");

    const bool suppress=found->mode==2;
    const bool firstReported = cache.reported.emplace(actor.mode, actor.mask, actor.part, actor.indices, actor.handle).second;
    if (firstReported)
    {
        // All validation above passed for this draw shape: report it, then the
        // substituted/suppressed outcome as before.
        CorpseDrawLog("CORPSE-RENDER-VALIDATED", actor.handle, actor, found->indexCount, actor.selectionEpoch, campaign);
        CorpseDrawLog(suppress?"suppressed":"substituted", actor.handle, actor, found->indexCount, actor.selectionEpoch, campaign);
    }
    if(suppress) return true;
    const auto& gpu = cache.gpu[found - surfaces.begin()];
    if (!gpu.vertices || !gpu.indices)
        return fail("geometry-upload-failed", "gpu-surface-null");
    command.buffers[0].view = gpu.vertices.Get();
    command.indexBuffer = gpu.indices.Get();
    command.indices32 = false;
    command.indexRingOffset = 0;
    command.indexCount = found->indexCount;
    command.triangles = command.indexCount / 3;
    if (firstReported)
    {
        // Logged at the substitution point in Render::Draw: the command now
        // carries the replacement buffers and is submitted by the caller.
        CorpseDrawLog("CORPSE-DRAW-SUBMITTED", actor.handle, actor, found->indexCount, actor.selectionEpoch, campaign);
    }
    return false;
}
}
