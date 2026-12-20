// Exercises the private cache with a real D3D11 WARP device and synthetic buffers.
#include <d3d11.h>
#include <wrl/client.h>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <set>
#include <tuple>
#include <vector>
#include <windows.h>
#include "capture.h"

using Microsoft::WRL::ComPtr;
std::atomic<uint32_t> renderLocalCorpse{0x416e};
std::atomic<bool> renderLocalFailed{};
std::atomic<uint64_t> renderLocalScreenshot{};
std::mutex corpseSelectionMutex;
uint64_t corpseSelectionEpoch = 1;
namespace {
ComPtr<ID3D11Device> g_device;
ComPtr<ID3D11DeviceContext> g_context;
struct {
    ID3D11ShaderResourceView* vertexBuffers[96]{};
    ID3D11Buffer* indexBuffer{};
    bool indexBufferSet{};
} g_bound;
struct OwnedSurface {
    std::vector<uint8_t> vertices, indices, declaration;
    unsigned lod{}, part{}, stockIndices{}, indexCount{};
};
std::vector<OwnedSurface> ReplayGeometry()
{
    OwnedSurface s;
    s.vertices.resize(48);
    s.indices.resize(6);
    s.declaration.resize(4);
    s.lod = 2;
    s.part = 1;
    s.stockIndices = s.indexCount = 3;
    return std::vector<OwnedSurface>(8, s);
}
}
namespace RenderState {
struct DrawCommand {
    bool indexed = true, rectangles = false, indices32 = false;
    unsigned indexCount = 3, baseVertex = 0, bufferCount = 1;
    unsigned topology = D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST, indexRingOffset = 0, triangles = 1;
    struct { ID3D11ShaderResourceView* view{}; } buffers[1];
    ID3D11Buffer* indexBuffer{};
};
}
#include "live_geometry.inc"

#define CHECK(x) do { if (!(x)) { fprintf(stderr,"failed at line %d: %s\n",__LINE__,#x); return 1; } } while(false)

int main()
{
    CHECK(SUCCEEDED(D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_WARP, nullptr, 0,
        nullptr, 0, D3D11_SDK_VERSION, &g_device, nullptr, &g_context)));
    CHECK(LoadCorpseGeometry(renderLocalCorpse.load(), corpseSelectionEpoch));
    CapturedActor actor{};
    actor.handle = renderLocalCorpse.load();
    actor.lod = 2;
    actor.part = 1;
    actor.mode = 4;
    actor.indices = 3;
    actor.declarationWords = 1;
    actor.selectionEpoch = corpseSelectionEpoch;
    RenderState::DrawCommand validCommand;
    validCommand.buffers[0].view = corpseGeometry.gpu.front().vertices.Get();
    UseCorpseGeometry(validCommand, actor);
    CHECK(validCommand.indexBuffer == corpseGeometry.gpu.front().indices.Get());

    ++corpseSelectionEpoch; // Same handle after a new selection.
    RenderState::DrawCommand command;
    UseCorpseGeometry(command, actor);
    CHECK(!command.indexBuffer && !renderLocalFailed.load());

    g_bound.vertexBuffers[3] = corpseGeometry.gpu.front().vertices.Get();
    g_bound.indexBuffer = corpseGeometry.gpu.front().indices.Get();
    g_bound.indexBufferSet = true;
    g_context->VSSetShaderResources(35,1,&g_bound.vertexBuffers[3]);
    g_context->IASetIndexBuffer(g_bound.indexBuffer,DXGI_FORMAT_R16_UINT,0);

    // Put actual GPU work ahead of the event while the replacement owns the source.
    D3D11_BUFFER_DESC stagingDesc{};
    g_bound.indexBuffer->GetDesc(&stagingDesc);
    stagingDesc.Usage = D3D11_USAGE_STAGING;
    stagingDesc.BindFlags = 0;
    stagingDesc.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    ComPtr<ID3D11Buffer> staging;
    CHECK(SUCCEEDED(g_device->CreateBuffer(&stagingDesc, nullptr, &staging)));
    g_context->CopyResource(staging.Get(), g_bound.indexBuffer);

    // Empty frame / idle present calls the same routine as a draw.
    for (unsigned i=0; i<200 && (corpseGeometry.owner || !retiredCorpseGeometry.empty()); ++i) {
        RetireCorpseGeometry();
        Sleep(5);
    }
    CHECK(!corpseGeometry.owner && retiredCorpseGeometry.empty());
    CHECK(!g_bound.vertexBuffers[3] && !g_bound.indexBufferSet);
    ComPtr<ID3D11ShaderResourceView> view;
    g_context->VSGetShaderResources(35,1,&view);
    CHECK(!view);
    ComPtr<ID3D11Buffer> index;
    DXGI_FORMAT format{};
    UINT offset{};
    g_context->IAGetIndexBuffer(&index,&format,&offset);
    CHECK(!index);

    D3D11_MAPPED_SUBRESOURCE readback{};
    CHECK(SUCCEEDED(g_context->Map(staging.Get(), 0, D3D11_MAP_READ, 0, &readback)));
    const uint8_t expected[6]{};
    const bool copied = memcmp(expected, readback.pData, sizeof expected) == 0;
    g_context->Unmap(staging.Get(), 0);
    CHECK(copied);

    renderLocalCorpse.store(0x816e); // A new generation in the original slot.
    ++corpseSelectionEpoch;
    UseCorpseGeometry(command, actor);
    CHECK(!command.indexBuffer && !renderLocalFailed.load() && !corpseGeometry.owner);
    puts("PASS: stale generation rejected, bindings cleared, and D3D11 event completed without another draw");
}
