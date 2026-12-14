"""Build the private Phase 3F integration from the native capture sources."""
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "phase3e6"


def replace(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


def main():
    for path in BASE.iterdir():
        if path.suffix in (".h", ".cpp", ".obj", ".cmd", ".rsp"):
            shutil.copyfile(path, HERE / path.name)
    for name in ("compile.cmd", "link.rsp"):
        path = HERE / name
        path.write_text(path.read_text().replace("phase3e6", "phase3f"))

    path = HERE / "capture.h"
    path.write_text(path.read_text() + """
#include <atomic>
extern std::atomic<uint32_t> renderLocalCorpse;
extern std::atomic<bool> renderLocalFailed;
extern std::atomic<uint64_t> renderLocalScreenshot;
""")
    path = HERE / "enemy_wounds.cpp"
    source = path.read_text()
    source = replace(source, "#include <atomic>", """#include <atomic>

std::atomic<uint32_t> renderLocalCorpse{};
std::atomic<bool> renderLocalFailed{};
std::atomic<uint64_t> renderLocalScreenshot{};
""")
    source = replace(source, "        tracked.treeFreed = true;", """        tracked.treeFreed = true;
        if (renderLocalCorpse.load() == handle) renderLocalCorpse.store(0);""")
    source = replace(source, "            phase3aPending.clear();", """            renderLocalCorpse.store(0);
            phase3aBound.clear();
            phase3aPending.clear();""")
    source = replace(source, "    phase3aStopped = true;", """    phase3aStopped = true;
    renderLocalCorpse.store(0);""")
    source = replace(source, "        phase3aCollectStock.store(false);\n        phase3aPending.clear();", """        renderLocalCorpse.store(0);
        phase3aCollectStock.store(false);
        phase3aPending.clear();""")
    source = replace(source, "    if (poseTick % 12 == 0) Phase3AControl(base, file);", """    if (poseTick % 12 == 0) Phase3AControl(base, file);
    if (renderLocalFailed.exchange(false)) Phase3AStop(file, renderLocalCorpse.load(), "native draw incompatible");""")
    source = replace(source, "        if (Phase2FEntity(base, handle) != tracked.after.entity)\n        {", """        if (Phase2FEntity(base, handle) != tracked.after.entity)
        {
            if (renderLocalCorpse.load() == handle) renderLocalCorpse.store(0);""")
    source = replace(source, "    if (!phase3aEnabled || phase3aStopped || poseTick % Phase3APoseInterval) return;",
                     "    if (!phase3aEnabled || phase3aStopped || !phase3aBound.empty() || poseTick % Phase3APoseInterval) return;")
    begin = source.index("        Phase2FSnapshot after;\n        const auto result = Phase2FTryBind(context")
    end = source.index("        phase3aPending.erase(handle);", begin)
    source = source[:begin] + """        const auto age = poseTick - pending.observedAt;
        phase3aBound.emplace(handle, Phase3ABound{poseTick, before, before.matrices});
        renderLocalCorpse.store(handle);
""" + source[end:]
    source = source.replace("Phase 3A experimental corpse replacement is off by default",
                            "Phase 3F experimental draw substitution is off by default")
    source = source.replace("evaluated mature-corpse pose changed; stopped further binds",
                            "evaluated mature-corpse pose changed")
    source = replace(source, "    PoseFrame(ctx, base);\n    AssetFrame(ctx, base);",
                     """    PoseFrame(ctx, base);
    Phase3AFrame(ctx, base);
    static const char* camera = getenv("COD3_PHASE3F_CAMERA");
    if (camera && std::string_view(camera) == "1") AssetFrame(ctx, base);""")
    source = replace(source, "    const auto selected = phase2fTarget.load();\n    const auto entity = Phase2FEntity(base, selected);",
                     "    const auto selected = renderLocalCorpse.load();\n    const auto entity = Phase2FEntity(base, selected);")
    camera_start = source.index("    const auto bindTick", source.index("void AssetFrame("))
    camera_end = source.index("    const float yaw", camera_start)
    source = source[:camera_start] + """    const auto stage = ((poseTick - selectedAt) / 120) % 4;
    const float range = 106.f;
""" + source[camera_end:]
    source = replace(source, "void CorpseTreeFree(uint8_t* base, uint32_t tree, uint32_t caller)\n{",
                     "void CorpseTreeFree(uint8_t* base, uint32_t tree, uint32_t caller)\n{\n    EnemyWounds::Phase3ATreeFree(base, tree);")
    source = replace(source, "    if(d.check==2 && event.capture.handle){", """    if(d.check==2 && event.capture.handle){
        if ((mode & 7) == 4 && event.choice.role == 1 && a.type == 13 && phase3aCollectStock.load())
        {
            std::lock_guard drawLock(phase3aDrawMutex);
            phase3aDraws[a.handle].lastStock = a.tick;
        }
        if (a.handle == renderLocalCorpse.load() && !renderLocalFailed.load()) captureActor=event.capture;""")
    source = replace(source, "        captureActor=event.capture;\n        captureActor.mode=mode&7;",
                     "        captureActor.mode=mode&7;")
    source = replace(source, "thread_local AssetDraw drawingAsset{};", """struct DepthPacket
{
    AssetDraw draw;
    std::array<uint32_t, 4> tail;
};
std::unordered_map<uint32_t, DepthPacket> depthPackets;
thread_local AssetDraw drawingAsset{};""")
    source = replace(source, "    nativePackets[Guest::GpuOffset(after)] = drawingAsset;", """    const auto address = Guest::GpuOffset(after);
    depthPackets.erase(address);
    nativePackets[address] = drawingAsset;""")
    source = replace(source, """    const auto item = nativePackets.find(Guest::GpuOffset(last));
    if (item == nativePackets.end()) return;
    const auto event = item->second;
    nativePackets.erase(item);""", """    const auto address = Guest::GpuOffset(last);
    const auto pass = mode & 7;
    const auto selected = renderLocalCorpse.load();
    const auto tail = [&] {
        std::array<uint32_t, 4> words{};
        for (unsigned i = 0; i < words.size(); ++i)
            words[i] = Guest::Read32(Guest::Base, address - 4 * i);
        return words;
    };
    AssetDraw event{};
    if (const auto item = nativePackets.find(address); item != nativePackets.end())
    {
        event = std::move(item->second);
        nativePackets.erase(item);
        // The depth prepass can decode the same indirect packet again under
        // color mode. Keep only selected-packet identity, for this present.
        if (selected && event.actor.handle == selected && pass == 5 && mask && event.capture.handle)
            depthPackets.insert_or_assign(address, DepthPacket{event, tail()});
    }
    else if (pass == 4)
    {
        const auto item = depthPackets.find(address);
        if (item == depthPackets.end()) return;
        const bool same = selected && item->second.draw.actor.handle == selected && item->second.tail == tail();
        if (same) event = std::move(item->second.draw);
        depthPackets.erase(item);
        if (!same) return;
    }
    else return;""")
    source = replace(source, "    shotLabel=nullptr;\n    if (phase3aPresentedHandle)", """    {
        std::lock_guard lock(assetDrawMutex);
        depthPackets.clear();
    }
    shotLabel=nullptr;
    if (phase3aPresentedHandle)""")
    source = replace(source, "    shotLabel=nullptr;\n    if (phase3aPresentedHandle)", """    shotLabel=nullptr;
    if (const auto request = renderLocalScreenshot.exchange(0))
    {
        snprintf(path, sizeof(path), "phase3f-%08X-native-lod%u.png", uint32_t(request >> 32), uint32_t(request));
        shotLabel = path;
        Overlay::RequestScreenshot();
        return;
    }
    if (phase3aPresentedHandle)""")
    source = replace(source, "    const auto& d=event.choice;\n    if(d.check", """    const auto& d=event.choice;
    if (a.handle == renderLocalCorpse.load() && d.role && (d.check != 2 || !event.capture.handle))
        renderLocalFailed.store(true);
    if(d.check""")
    path.write_text(source)

    path = HERE / "render_d3d11.cpp"
    source = path.read_text()
    source = replace(source, "#include <atomic>", "#include <atomic>\n#include <set>\n#include <tuple>")
    source = replace(source, """void ReplayColorBefore(const RenderState::DrawCommand&, ID3D11Buffer*);
void ReplayColorAfter(const RenderState::DrawCommand&);""",
                     "void UseCorpseGeometry(RenderState::DrawCommand&, const CapturedActor&);\nvoid RetireCorpseGeometry();")
    source = replace(source, "        if (captureActor.handle) ReplayColorBefore(command,indexBuffer);\n", "")
    source = replace(source, "        ReplayColorAfter(command);\n", "")
    begin = source.index("namespace\n{\nstruct OwnedSurface")
    end = source.index("void Render::Draw(", begin)
    reader = source[begin:source.index("void ReplayLog", begin)]
    source = source[:begin] + reader + '}\n#include "live_geometry.inc"\n\n' + source[end:]
    source = replace(source, "    if (!Start()) return;\n    Timed timed(RenderStats::Frame().drawNanoseconds);",
                     "    if (!Start()) return;\n    RetireCorpseGeometry();\n    Timed timed(RenderStats::Frame().drawNanoseconds);")
    source = replace(source, "            ExecuteDraw(command);\n        }\n    }\n    captureActor={};",
                     "            UseCorpseGeometry(command, captureActor);\n            ExecuteDraw(command);\n        }\n    }\n    captureActor={};")
    path.write_text(source)


if __name__ == "__main__":
    main()
