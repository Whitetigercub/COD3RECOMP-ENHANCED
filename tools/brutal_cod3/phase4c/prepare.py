"""Build the private gameplay fixture from the checkpointed Phase 4B outputs."""
from pathlib import Path
import os

here = Path(__file__).resolve().parent
phase4b = here.parent / "phase4b"

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Phase 4B template changed at {old!r}")
    return text.replace(old, new)

def stage():
    source = (phase4b / "enemy_wounds.cpp").read_text()
    changes = (
        ('#include "settings.h"', '#include "settings.h"\n#include "rules.h"\n#include <windows.h>'),
        ('bool Phase4HelmetReady(const uint8_t* base, uint32_t entity);',
         'bool Phase4HelmetReady(const uint8_t* base, uint32_t entity);\n#include "gameplay.inc"'),
        ('    if(region!=Region::None && (fields==2 || fields==3))',
         '    if ((action == "gameplay" && fields == 2) ||\n'
         '        (region != Region::None && (fields == 2 || fields == 3)))'),
        ('        requestedRegion=region;', '        gameplayMode = action == "gameplay";\n'
         '        gameplayDeaths.clear();\n        requestedRegion = region;'),
        ('RegionName(region),requestedHandle,unsigned(phase3aEnabled));',
         'gameplayMode ? "gameplay" : RegionName(region), requestedHandle, unsigned(phase3aEnabled));'),
        ('        phase3aEnabled = action == "on" && !phase3aStopped;',
         '        gameplayMode = false;\n        gameplayDeaths.clear();\n'
         '        if (requestedRegion == Region::None) requestedRegion = Region::LeftArm;\n'
         '        phase3aEnabled = action == "on" && !phase3aStopped;'),
        ('Use on, off, status or inspect HEX_HANDLE',
         'Use gameplay, a region name, off, status or inspect HEX_HANDLE'),
        ('    phase3aStopped = true;', '    phase3aStopped = true;\n    gameplayDeaths.clear();'),
        ('        phase3aCollectStock.store(false);\n        phase3aPending.clear();',
         '        phase3aCollectStock.store(false);\n        gameplayDeaths.clear();\n        phase3aPending.clear();'),
        ('    if (poseTick % 12 == 0) Phase3AControl(base, file);',
         '    if (poseTick % 12 == 0)\n    {\n        Phase3AControl(base, file);\n'
         '        std::erase_if(gameplayDeaths, [&](const auto& entry) {\n'
         '            return Phase2FEntity(base, entry.first) != entry.second.entity;\n        });\n    }'),
        ('        if (requestedRegion==Region::Head && !Phase4HelmetReady(base,entity)) continue;',
         '        const auto region = gameplayMode ? GameplayRegion(handle, entity) : requestedRegion;\n'
         '        if (region == Region::None || (region == Region::Head && !Phase4HelmetReady(base, entity))) continue;'),
        ('            corpseRegion=requestedRegion;', '            corpseRegion = region;'),
        ('    auto subject = EnemyWounds::WatchDying(ctx, base);',
         '    EnemyWounds::ObserveGameplayDeath(ctx, base);\n'
         '    auto subject = EnemyWounds::WatchDying(ctx, base);'),
    )
    for old, new in changes:
        source = replace_once(source, old, new)
    # Reuse the Phase 4B renderer object. Only the title-thread observer changes.
    (here / "enemy_wounds.cpp").write_text(source)
    (here / "capture.h").write_bytes((phase4b / "capture.h").read_bytes())
    (here / "bindings.inc").write_bytes((phase4b / "bindings.inc").read_bytes())
    response = (phase4b / "link.rsp").read_text()
    for name in ("enemy_wounds.obj", "CoD3.exe", "CoD3.lib"):
        for separator in ("/", os.sep):
            response = response.replace(f"{phase4b}{separator}{name}", f"{here}{separator}{name}")
    (here / "link.rsp").write_text(response)
    build_lines = (phase4b / "compile.cmd").read_text().splitlines()
    script = "\n".join(line for line in build_lines if "render_d3d11.cpp" not in line)
    script = script.replace(str(phase4b), str(here)) + "\n"
    (here / "relink.cmd").write_text(script)

if __name__ == "__main__":
    stage()
