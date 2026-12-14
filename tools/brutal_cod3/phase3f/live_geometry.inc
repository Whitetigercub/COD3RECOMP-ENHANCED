// Included by the private D3D11 renderer. The existing render lock owns this cache.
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
    std::vector<OwnedSurface> surfaces;
    std::vector<CorpseGpuSurface> gpu;
    std::set<std::tuple<unsigned, unsigned, unsigned, unsigned>> reported;
};

CorpseGeometryCache corpseGeometry;

void CorpseDrawLog(const char* event, uint32_t handle, const CapturedActor& actor = {},
                   uint32_t indexCount = 0)
{
    if (FILE* file = fopen("phase3f-draw.log", "a"))
    {
        fprintf(file, "%s h=%08X tick=%u pass=%u mask=%08X lod=%u part=%u stock=%u actual=%u\n",
                event, handle, actor.tick, actor.mode, actor.mask, actor.lod, actor.part, actor.indices, indexCount);
        fclose(file);
    }
}

void RetireCorpseGeometry()
{
    if (corpseGeometry.owner && (corpseGeometry.owner != renderLocalCorpse.load() || renderLocalFailed.load()))
    {
        CorpseDrawLog("gpu-release", corpseGeometry.owner);
        // Candidate draws execute synchronously with respect to the host queue.
        // D3D11 retains the GPU references needed by submitted commands.
        corpseGeometry = {};
    }
}

ComPtr<ID3D11Buffer> CorpseBuffer(const std::vector<uint8_t>& bytes, UINT binding, UINT misc = 0)
{
    ComPtr<ID3D11Buffer> buffer;
    const D3D11_BUFFER_DESC desc{unsigned(bytes.size()), D3D11_USAGE_IMMUTABLE, binding, 0, misc, 0};
    const D3D11_SUBRESOURCE_DATA data{bytes.data(), 0, 0};
    g_device->CreateBuffer(&desc, &data, &buffer);
    return buffer;
}

bool LoadCorpseGeometry(uint32_t owner)
{
    CorpseGeometryCache next;
    next.owner = owner;
    next.surfaces = ReplayGeometry();
    if (next.surfaces.size() != 8) return false;
    for (const auto& surface : next.surfaces)
    {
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

void UseCorpseGeometry(RenderState::DrawCommand& command, const CapturedActor& actor)
{
    if (!actor.handle || actor.handle != renderLocalCorpse.load() || renderLocalFailed.load()) return;
    if (actor.mode != 4 && actor.mode != 5) return;
    const auto fail = [&](const char* reason) {
        CorpseDrawLog(reason, actor.handle, actor);
        renderLocalFailed.store(true);
    };
    if (!command.indexed || command.indexCount != actor.indices || command.rectangles
        || command.baseVertex != 0 || command.bufferCount != 1 || !command.buffers[0].view
        || command.topology != D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST)
        return fail("unsupported-command");
    if (!corpseGeometry.owner && !LoadCorpseGeometry(actor.handle)) return fail("geometry-upload-failed");
    const auto& surfaces = corpseGeometry.surfaces;
    const auto found = std::find_if(surfaces.begin(), surfaces.end(), [&](const auto& item) {
        return item.lod == actor.lod && item.part == actor.part && item.stockIndices == actor.indices;
    });
    if (found == surfaces.end() || actor.declarationWords * 4 != found->declaration.size()
        || memcmp(actor.declaration, found->declaration.data(), found->declaration.size()) != 0)
        return fail("declaration-mismatch");
    D3D11_SHADER_RESOURCE_VIEW_DESC original{};
    command.buffers[0].view->GetDesc(&original);
    if (original.Format != DXGI_FORMAT_R32_TYPELESS || original.ViewDimension != D3D11_SRV_DIMENSION_BUFFEREX
        || original.BufferEx.FirstElement != 0 || original.BufferEx.Flags != D3D11_BUFFEREX_SRV_FLAG_RAW)
        return fail("unsupported-vertex-view");

    const auto& gpu = corpseGeometry.gpu[found - surfaces.begin()];
    command.buffers[0].view = gpu.vertices.Get();
    command.indexBuffer = gpu.indices.Get();
    command.indices32 = false;
    command.indexRingOffset = 0;
    command.indexCount = found->indexCount;
    command.triangles = command.indexCount / 3;
    if (corpseGeometry.reported.emplace(actor.mode, actor.mask, actor.part, actor.indices).second)
    {
        CorpseDrawLog("substituted", actor.handle, actor, command.indexCount);
        if (actor.mode == 4 && actor.part == 1)
            renderLocalScreenshot.store((uint64_t(actor.handle) << 32) | actor.lod);
    }
}
}
