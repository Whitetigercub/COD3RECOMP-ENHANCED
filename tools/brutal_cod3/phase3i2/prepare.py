"""Build the private Phase 3I.2 renderer from the Phase 3I.1 staging output."""
import argparse
from pathlib import Path
import shutil

parser = argparse.ArgumentParser()
parser.add_argument("work", type=Path)
work = parser.parse_args().work.resolve()
source, output = work / "phase3i", work / "phase3i2"
output.mkdir(exist_ok=True)
here = Path(__file__).parent

def edit(old, new):
    global code
    if code.count(old) != 1:
        raise ValueError(f"3I.1 template drift: {old}")
    code = code.replace(old, new)

host = work/"COD3RECOMP-ENHANCED/CoD3Host"
compile_cmd = (source/"compile.cmd").read_text().replace(str(source), str(output))
response = (source/"link.rsp").read_text().replace(str(source), str(output))
compiler = next(line for line in compile_cmd.splitlines() if "enemy_wounds.cpp" in line)
new_commands = []
for name in ("window", "table_trace"):
    old_obj = f"CoD3Host\\CMakeFiles\\CoD3.dir\\{name}.cpp.obj"
    if response.count(old_obj) != 1:
        raise ValueError(f"3I.1 linker input drift: {old_obj}")
    response = response.replace(old_obj, f'"{output/name}.obj"')
    new_commands.append(compiler.replace("enemy_wounds", name))
linker = next(line for line in compile_cmd.splitlines() if "lld-link.exe" in line)
(output/"compile.cmd").write_text(compile_cmd.replace(linker,"\n".join(new_commands+[linker])))
(output/"link.rsp").write_text(response)
shutil.copyfile(source/"bindings.inc", output/"bindings.inc")
shutil.copyfile(here/"live_geometry.inc", output/"live_geometry.inc")

code = (source/"capture.h").read_text()
edit("#include <atomic>", '''#include <atomic>
#include <mutex>
extern std::mutex corpseSelectionMutex;
extern uint64_t corpseSelectionEpoch; // protected by corpseSelectionMutex''')
edit("palette[92*64]{};", "palette[92*64]{};\n    uint64_t selectionEpoch{};")
(output/"capture.h").write_text(code)

code = (source/"enemy_wounds.cpp").read_text()
code = code.replace("renderLocalCorpse.store(0);","RevokeCorpseSelection();")
edit("std::atomic<uint32_t> renderLocalCorpse{};", '''#include <mutex>
std::atomic<uint32_t> renderLocalCorpse{};
std::mutex corpseSelectionMutex;
uint64_t corpseSelectionEpoch{};

void RevokeCorpseSelection()
{
    std::lock_guard lock(corpseSelectionMutex);
    if (renderLocalCorpse.exchange(0)) ++corpseSelectionEpoch;
}''')
edit("        renderLocalCorpse.store(handle);", '''        {
            std::lock_guard lock(corpseSelectionMutex);
            ++corpseSelectionEpoch;
            renderLocalCorpse.store(handle);
        }''')
edit('    if (renderLocalFailed.exchange(false)) Phase3AStop(file, renderLocalCorpse.load(), "native draw incompatible");', '''    if (renderLocalFailed.load()) {
        Phase3AStop(file, renderLocalCorpse.load(), "native draw incompatible");
        renderLocalFailed.store(false);
    }''')
edit("        memcpy(recorded.palette,base+queue,sizeof recorded.palette);", '''        if (!passive) {
            std::lock_guard lock(corpseSelectionMutex);
            if (a.handle == renderLocalCorpse.load())
                recorded.selectionEpoch = corpseSelectionEpoch;
        }
        memcpy(recorded.palette,base+queue,sizeof recorded.palette);''')
edit("    if(d.check){\n        auto check=d;", '''    if(d.check){
        const auto& a = drawingAsset.actor;
        if (Phase2FEntity(base, a.handle) != a.entity || !Phase2FDead(base, a.entity) ||
            ReadWord(base, a.entity + 508) != a.model ||
            ReadWord(base, a.entity + 552) != a.tree || !Pointer(a.tree) ||
            ReadWord(base, a.tree + 12) != a.handle ||
            !Phase2FSupported(base, a.entity) ||
            Coop::ModelSlot(base, a.entity, d.role == 1 ? 0 : 2) != drawingAsset.slot)
            d.check = 0;
    }
    if(d.check){
        auto check=d;''')
(output/"enemy_wounds.cpp").write_text(code)

code = (source/"render_d3d11.cpp").read_text()
edit("            UseCorpseGeometry(command, captureActor);", '''            // Selection revocation cannot cross the validated immediate submission.
            std::unique_lock selection(corpseSelectionMutex, std::defer_lock);
            if (captureActor.handle) selection.lock();
            const auto stockIndex = command.indexBuffer;
            UseCorpseGeometry(command, captureActor);''')
edit("            activeObservation=nullptr;", '''            if (command.indexBuffer != stockIndex) UnbindCorpseGeometry();
            activeObservation=nullptr;''')
edit("    RenderQueue::Sync(12);", "    RenderQueue::Sync(12);\n    RetireCorpseGeometry();")
edit("    RenderQueue::Sync(13);", "    RenderQueue::Sync(13);\n    RetireCorpseGeometry();")
(output/"render_d3d11.cpp").write_text(code)

code = (host/"window.cpp").read_text()
edit('#include "render.h"', '#include "render.h"\nvoid DrainCorpseGeometryForExit();')
edit('            Net::PublicShutdown();', '''            DrainCorpseGeometryForExit();
            printf("phase3i2: renderer exit drain returned\\n");
            Net::PublicShutdown();''')
edit('            ExitProcess(0);', '''            // This marker is separate from the redirected game log.
            if (FILE* marker = fopen("phase3i2-host-exit.txt", "w"))
            {
                fputs("Renderer drain, network shutdown and log finish returned. Entering ExitProcess.\\n", marker);
                fclose(marker);
            }
            ExitProcess(0);''')
(output/"window.cpp").write_text(code)

code = (host/"table_trace.cpp").read_text()
edit('extern "C" PPC_FUNC(__imp__sub_8256E920);', '''void RevokeCorpseSelection();
extern "C" PPC_FUNC(__imp__sub_8256E920);''')
edit('    if (message == 1) Coroutines::NewGeneration();', '''    if (message == 1)
    {
        RevokeCorpseSelection();
        Coroutines::NewGeneration();
    }''')
(output/"table_trace.cpp").write_text(code)

code = (output/"render_d3d11.cpp").read_text()
edit('#include "live_geometry.inc"', '''#include "live_geometry.inc"

void DrainCorpseGeometryForExit()
{
    corpseGeometryClosing.store(true);
    // Keep window shutdown responsive if the renderer is already stalled.
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(500);
    do
    {
        std::unique_lock lock(g_mutex, std::try_to_lock);
        if (lock.owns_lock())
        {
            RetireCorpseGeometry();
            if (!corpseGeometry.owner && retiredCorpseGeometry.empty()) return;
        }
        Sleep(5);
    }
    while (std::chrono::steady_clock::now() < deadline);
    CorpseDrawLog("gpu-drain-timeout", 0);
}''')
(output/"render_d3d11.cpp").write_text(code)
