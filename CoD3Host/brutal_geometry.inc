// Included by the SP D3D11 renderer. The existing render lock owns this cache.
namespace
{
struct CorpseGpuSurface
{
    ComPtr<ID3D11ShaderResourceView> vertices;
    ComPtr<ID3D11Buffer> indices;
};

struct CorpseGeometryCache
{
    uint32_t owner{};
    uint64_t epoch{};
    Region region{};
    ComPtr<ID3D11Query> completion;
    std::vector<OwnedSurface> surfaces;
    std::vector<CorpseGpuSurface> gpu;
    std::set<std::tuple<unsigned, unsigned, unsigned, unsigned>> reported;
};

std::atomic<bool> corpseGeometryClosing{};
CorpseGeometryCache corpseGeometry;
std::vector<CorpseGeometryCache> retiredCorpseGeometry;
constexpr size_t MaxRetiringCorpseCaches = 4;

void CorpseDrawLog(const char* event, uint32_t handle, const CapturedActor& actor = {},
                   uint32_t indexCount = 0, uint64_t epoch = 0)
{
    if (FILE* file = fopen("phase3f-draw.log", "a"))
    {
        fprintf(file, "%s h=%08X tick=%u pass=%u mask=%08X lod=%u part=%u stock=%u actual=%u epoch=%llu region=%s\n",
                event, handle, actor.tick, actor.mode, actor.mask, actor.lod, actor.part, actor.indices, indexCount, (unsigned long long)epoch, RegionName(actor.region));
        fclose(file);
    }
}

void UnbindCorpseGeometry()
{
    // Replacement only changes the first vertex buffer and the index buffer.
    // The existing state mirror must agree with the explicit unbind.
    for (const auto& surface : corpseGeometry.gpu)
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

void RetireCorpseGeometry()
{
    if (retiredCorpseGeometry.empty() && !corpseGeometry.owner) return;
    if (corpseGeometry.owner)
    {
        bool selected;
        {
            std::lock_guard lock(corpseSelectionMutex);
            selected = !corpseGeometryClosing.load() &&
                       corpseGeometry.owner == renderLocalCorpse.load() &&
                       corpseGeometry.epoch == corpseSelectionEpoch && !renderLocalFailed.load();
        }
        if (!selected)
        {
            UnbindCorpseGeometry();
            g_context->End(corpseGeometry.completion.Get());
            g_context->Flush();
            CorpseDrawLog("gpu-retirement-pending", corpseGeometry.owner, {}, 0, corpseGeometry.epoch);
            retiredCorpseGeometry.push_back(std::move(corpseGeometry));
            corpseGeometry = {};
        }
    }
    std::erase_if(retiredCorpseGeometry, [](const auto& retired) {
        const auto result = g_context->GetData(retired.completion.Get(), nullptr, 0, D3D11_ASYNC_GETDATA_DONOTFLUSH);
        if (result != S_OK && SUCCEEDED(g_device->GetDeviceRemovedReason())) return false;
        CorpseDrawLog(result == S_OK ? "gpu-release" : "gpu-device-removed", retired.owner, {}, 0, retired.epoch);
        return true;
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

bool LoadCorpseGeometry(uint32_t owner, uint64_t epoch, Region region)
{
    CorpseGeometryCache next;
    next.owner = owner;
    next.epoch = epoch;
    next.region = region;
    if (retiredCorpseGeometry.size() >= MaxRetiringCorpseCaches) return false;
    const D3D11_QUERY_DESC query{D3D11_QUERY_EVENT, 0};
    if (FAILED(g_device->CreateQuery(&query, &next.completion))) return false;
    next.surfaces = ReplayGeometry(region);
    if (next.surfaces.empty() || next.surfaces.size() > 32) return false;
    for (const auto& surface : next.surfaces)
    {
        if(surface.mode!=1) { next.gpu.emplace_back(); continue; }
        if (surface.vertices.size() % 4 || surface.indexCount % 3) return false;
        const auto vertices = CorpseBuffer(surface.vertices, D3D11_BIND_SHADER_RESOURCE,
                                           D3D11_RESOURCE_MISC_BUFFER_ALLOW_RAW_VIEWS);
        auto indices = CorpseBuffer(surface.indices, D3D11_BIND_INDEX_BUFFER);
        if (!vertices || !indices) return false;
        D3D11_SHADER_RESOURCE_VIEW_DESC desc{};
        desc.Format = DXGI_FORMAT_R32_TYPELESS;
        desc.ViewDimension = D3D11_SRV_DIMENSION_BUFFEREX;
        desc.BufferEx.NumElements = unsigned(surface.vertices.size() / 4);
        desc.BufferEx.Flags = D3D11_BUFFEREX_SRV_FLAG_RAW;
        ComPtr<ID3D11ShaderResourceView> view;
        if (FAILED(g_device->CreateShaderResourceView(vertices.Get(), &desc, &view))) return false;
        next.gpu.push_back({std::move(view), std::move(indices)});
    }
    corpseGeometry = std::move(next);
    return true;
}

bool SuppressOrReplaceCorpseGeometry(RenderState::DrawCommand& command, const CapturedActor& actor)
{
    if (corpseGeometryClosing.load() || !actor.handle || actor.handle != renderLocalCorpse.load() ||
        !actor.selectionEpoch || actor.selectionEpoch != corpseSelectionEpoch ||
        actor.region==Region::None || actor.region!=corpseRegion || renderLocalFailed.load()) return false;
    if (!Settings::DismembermentEnabled() || (actor.mode != 4 && actor.mode != 5)) return false;
    const auto fail = [&](const char* reason) {
        CorpseDrawLog(reason, actor.handle, actor);
        renderLocalFailed.store(true);
        return false;
    };
    if (corpseGeometry.owner &&
        (corpseGeometry.owner != actor.handle || corpseGeometry.epoch != actor.selectionEpoch || corpseGeometry.region!=actor.region)) return false;
    if (!corpseGeometry.owner && !LoadCorpseGeometry(actor.handle, actor.selectionEpoch, actor.region)) return fail("geometry-upload-failed");
    const auto& surfaces = corpseGeometry.surfaces;
    const auto found = std::find_if(surfaces.begin(), surfaces.end(), [&](const auto& item) {
        return item.lod == actor.lod && item.part == actor.part && item.stockIndices == actor.indices;
    });
    if(found!=surfaces.end() && found->mode==0) return false;
    if (!command.indexed || command.indexCount != actor.indices || command.rectangles
        || command.baseVertex != 0 || command.bufferCount != 1 || !command.buffers[0].view
        || command.topology != D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST)
        return fail("unsupported-command");
    if (found == surfaces.end() || actor.declarationWords * 4 != found->declaration.size()
        || memcmp(actor.declaration, found->declaration.data(), found->declaration.size()) != 0)
        return fail("declaration-mismatch");
    D3D11_SHADER_RESOURCE_VIEW_DESC original{};
    command.buffers[0].view->GetDesc(&original);
    if (original.Format != DXGI_FORMAT_R32_TYPELESS || original.ViewDimension != D3D11_SRV_DIMENSION_BUFFEREX
        || original.BufferEx.FirstElement != 0 || original.BufferEx.Flags != D3D11_BUFFEREX_SRV_FLAG_RAW)
        return fail("unsupported-vertex-view");

    const bool suppress=found->mode==2;
    if (corpseGeometry.reported.emplace(actor.mode, actor.mask, actor.part, actor.indices).second)
    {
        CorpseDrawLog(suppress?"suppressed":"substituted", actor.handle, actor, found->indexCount, actor.selectionEpoch);
    }
    if(suppress) return true;
    const auto& gpu = corpseGeometry.gpu[found - surfaces.begin()];
    command.buffers[0].view = gpu.vertices.Get();
    command.indexBuffer = gpu.indices.Get();
    command.indices32 = false;
    command.indexRingOffset = 0;
    command.indexCount = found->indexCount;
    command.triangles = command.indexCount / 3;
    return false;
}
}
