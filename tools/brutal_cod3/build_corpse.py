"""Extend the private Phase 2E observer without changing the Enhanced checkout."""
from pathlib import Path

here = Path(__file__).resolve().parent
observer = here.with_name("phase2e-frames")
root = observer.parent


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"observer anchor moved: {old}")
    return text.replace(old, new)


asset = (observer / "asset.inc").read_text()
asset = replace_once(asset, "    return name.ends_with", '    if (name == Phase2FDamagedHead) return 1;\n    return name.ends_with')
asset = replace_once(asset,
                     'Coop::ResName(base, Coop::ModelSlot(base, entity, 0)).starts_with("c_pnzgren1_lod2_multi4_");',
                     '(Phase2FSupported(base, entity) ||\n'
                     '            Coop::ResName(base, Coop::ModelSlot(base, entity, 2)) == Phase2FDamagedHead);')
start = asset.index("    const auto goal=")
end = asset.index("    const auto handle = ", start)
asset = asset[:start] + """    const auto selected = phase2fTarget.load();
    const auto entity = Phase2FEntity(base, selected);
    if (!Affected(base, entity) || phase2fAbort.load()) { focusActor.store(0); return; }
""" + asset[end:]
asset = replace_once(asset, "    const auto stage = (poseTick-selectedAt)/115%3;",
                     """    const auto bindTick = phase2fBoundTick.load();
    const auto sinceBind = bindTick && poseTick >= bindTick ? poseTick - bindTick : 0;
    const auto firstColor = phase2fFirstPoseColor.load() == handle;
    const auto stage = !firstColor ? 0u : (sinceBind / 300) % 4;
    const auto sweep = stage >= 2 ? stage - 1 : 0;""")
asset = replace_once(asset, "    const float range = corpse ? 99.f : 104.f;",
                     "    const float range = corpse ? (sweep == 2 ? 740.f : sweep == 1 ? 350.f : 92.f) : 104.f;")

draw = (observer / "draw.inc").read_text()
if (here / "matrix_writer.inc").exists():
    draw = replace_once(draw, 'extern "C" uint32_t PoseWriterBefore(uint8_t*, uint32_t, uint32_t) { return 0; }\n'
                              'extern "C" void PoseWriterAfter(uint8_t*, uint32_t, uint32_t, uint32_t, uint32_t) {}',
                        (here / "matrix_writer.inc").read_text())
draw = replace_once(draw, "struct AssetDraw { AssetActor actor; uint32_t command, submesh, indices; };",
                    "struct AssetDraw { AssetActor actor; uint32_t command, submesh, indices; std::shared_ptr<Phase2FMatrices> palette; };")
draw = replace_once(draw, "        case 7995: return 2;\n        case 1704: return 3;\n        case 864: return 4;",
                    "        case 7995: case 9258: return 2;\n        case 1704: case 1998: return 3;\n        case 864: case 1026: return 4;")
draw = replace_once(draw,
                    "    if (!AssetLod(indices) && !(actorDraw.outfit == 1 && CompanionLod(indices))) return;",
                    """    if (actorDraw.handle == phase2fTarget.load())
    {
        static uint32_t previous = 0;
        static std::array<uint32_t, 64> seenIndices{};
        if (previous != actorDraw.handle) { previous = actorDraw.handle; seenIndices.fill(0); }
        const auto free = std::find(seenIndices.begin(), seenIndices.end(), 0u);
        if (indices && std::find(seenIndices.begin(), free, indices) == free && free != seenIndices.end())
        {
            *free = indices;
            fprintf(PoseLog(), "%u QUEUE h=%08X type=%u indices=%u submesh=%08X\\n",
                    actorDraw.tick, actorDraw.handle, actorDraw.type, indices, submesh);
            fflush(PoseLog());
        }
    }
    if (!AssetLod(indices) && !(actorDraw.outfit == 1 && CompanionLod(indices))) return;""")
draw = replace_once(draw, "    drawCommands[command] = {actorDraw,command,submesh,indices};",
                    """    std::shared_ptr<Phase2FMatrices> palette;
    const auto target = phase2fTarget.load();
    const auto bound = phase2fBoundTick.load();
    if ((actorDraw.handle == target && bound && actorDraw.tick >= bound &&
         (actorDraw.tick - bound < 16 || phase2fFirstPoseColor.load() != target)) ||
        Phase3AWantsPalette(actorDraw.handle, actorDraw.tick))
    {
        const auto skin = ReadWord(base, command + 136);
        const auto queue = Pointer(skin) ? ReadWord(base, skin + 8) : 0;
        if (Pointer(queue) && ReadWord(base, skin + 4) == Phase2FBones)
        {
            palette = std::make_shared<Phase2FMatrices>();
            memcpy(palette->data(), base + queue, palette->size());
        }
    }
    drawCommands[command] = {actorDraw,command,submesh,indices,palette};""")
start = draw.index("    if (!lod)\n")
end = draw.index("\n}\n", start)
draw = draw[:start] + """    const bool body = lod != 0;
    const auto level = body ? lod : CompanionLod(event.indices);
    const bool damaged = event.indices == 9486 || event.indices == 2544 || event.indices == 876 ||
        event.indices == 7995 || event.indices == 1704 || event.indices == 864;
    Phase3AColor(actor.handle, actor.tick, actor.type, level, event.indices,
                 body, damaged, event.palette.get());
    if (body && !damaged)
    {
        std::lock_guard guard(phase2fSeenMutex);
        phase2fSeenTick[actor.handle] = actor.tick;
    }
    if (actor.handle != phase2fTarget.load()) return;
    if (body && !damaged && actor.type == 13)
        phase2fIntactCorpseColor.store(actor.handle);
    static std::array<unsigned, 12> lastHandle{};
    const unsigned key = (level - 2) + (body ? 0u : 3u) + (damaged ? 6u : 0u);
    if (lastHandle[key] != actor.handle)
    {
        lastHandle[key] = actor.handle;
        fprintf(PoseLog(), "%u COLOR h=%08X type=%u %s lod=%u indices=%u damaged=%u model=%08X tree=%08X owner=%08X submesh=%08X opcode=%02X\\n",
                actor.tick, actor.handle, actor.type, body ? "body" : "head", level, event.indices,
                unsigned(damaged), actor.model, actor.tree, actor.owner, event.submesh, opcode);
        fflush(PoseLog());
    }
    if (event.palette)
    {
        static unsigned lastCompared = 0;
        static uint32_t comparedHandle = 0;
        if (lastCompared != actor.tick || comparedHandle != actor.handle)
        {
            phase2fFirstPoseColor.store(actor.handle);
            if (comparedHandle != actor.handle)
            {
                if (auto* dump = fopen("phase2f-first-color-92.bin", "wb"))
                {
                    fwrite(event.palette->data(), 1, event.palette->size(), dump);
                    fclose(dump);
                }
            }
            Phase2FCompare("COLOR-MATRICES", actor.tick, actor.handle, event.palette->data());
            lastCompared = actor.tick;
            comparedHandle = actor.handle;
        }
    }
    if (body && actor.handle == focusActor.load()) renderedActor = event;""" + draw[end:]
draw = replace_once(draw, "    auto event=renderedActor;", r'''    if (phase3aPresentedHandle)
    {
        snprintf(path, sizeof(path), "phase3a-%08X-damaged-lod%u.png", phase3aPresentedHandle, phase3aPresentedLod);
        if (auto* file = Phase3ALog())
        {
            fprintf(file, "%u PRESENT h=%08X lod=%u image=%s\n", poseTick, phase3aPresentedHandle, phase3aPresentedLod, path);
            fflush(file);
        }
        phase3aPresentedHandle = 0;
        shotLabel = path;
        Overlay::RequestScreenshot();
        return;
    }
    auto event=renderedActor;''')
start = draw.index("    if (!actor.handle || actor.handle != focusActor.load())")
end = draw.index("\n}\nextern \"C\" void VisualAfterPresent", start)
draw = draw[:start] + """    if (!actor.handle || actor.handle != focusActor.load() || cameraApplied.load() < 3)
    {
        static uint32_t lastCameraTarget{};
        static unsigned lastCameraStage{99};
        const uint32_t target = focusActor.load();
        const unsigned stage = shotPhase.load();
        if (target && cameraApplied.load() >= 3 && (lastCameraTarget != target || lastCameraStage != stage))
        {
            lastCameraTarget = target;
            lastCameraStage = stage;
            snprintf(path, sizeof(path), "phase2f-%08X-camera-stage%u.png", target, stage);
            shotLabel = path;
            Overlay::RequestScreenshot();
        }
        return;
    }
    const auto lod = AssetLod(event.indices);
    const bool damaged = event.indices == 9486 || event.indices == 2544 || event.indices == 876;
    const auto type = actor.type == 11 ? "intact-alive" : damaged ? "damaged" : "intact-dead";
    const unsigned key = (lod - 2) + (actor.type == 11 ? 0u : damaged ? 6u : 3u);
    static std::array<uint32_t, 9> screenshotHandles{};
    static uint32_t settledHandle{};
    static unsigned firstDamagedSwap{};
    if (damaged && screenshotHandles[key] != actor.handle &&
        screenshotHandles[6] != actor.handle && screenshotHandles[7] != actor.handle &&
        screenshotHandles[8] != actor.handle)
        firstDamagedSwap = swap;
    if (damaged && screenshotHandles[key] == actor.handle && settledHandle != actor.handle &&
        firstDamagedSwap && swap > firstDamagedSwap + 10 && shotPhase.load() <= 1)
    {
        settledHandle = actor.handle;
        snprintf(path, sizeof(path), "phase2f-%08X-settled-close.png", actor.handle);
        shotLabel = path;
        fprintf(PoseLog(), "%u PRESENT %s swap=%u h=%08X lod=%u indices=%u\\n",
                actor.tick, path, swap, actor.handle, lod, event.indices);
        fflush(PoseLog());
        Overlay::RequestScreenshot();
        return;
    }
    if (screenshotHandles[key] == actor.handle) return;
    screenshotHandles[key] = actor.handle;
    snprintf(path, sizeof(path), "phase2f-%08X-%s-lod%u.png", actor.handle, type, lod);
    shotLabel = path;
    fprintf(PoseLog(), "%u PRESENT %s swap=%u h=%08X lod=%u indices=%u\\n",
            actor.tick, path, swap, actor.handle, lod, event.indices);
    fflush(PoseLog());
    Overlay::RequestScreenshot();""" + draw[end:]

(here / "asset.inc").write_text((here / "registration.inc").read_text() + "\n" +
                                (here / "bind_corpse.inc").read_text() + "\n" +
                                (here / "phase3a.inc").read_text() + "\n" + asset)
(here / "draw.inc").write_text(draw)
source = (observer / "build.py").read_text()
source = replace_once(source, "    AssetFrame(ctx, base);\\n",
                      "    Phase2FRegistration(ctx, base);\\n    if (Phase3ADebug()) Phase3AFrame(ctx, base);\\n    else Phase2FFrame(ctx, base);\\n    AssetFrame(ctx, base);\\n")
source = replace_once(source, '(previous / "hooks.inc").read_text()',
                      r'''insert((previous / "hooks.inc").read_text(),
                                "    for (const auto& subject : EnemyWounds::poseSubjects)",
                                "    EnemyWounds::Phase3ATreeFree(base, tree);\n")''')
source = source.replace("#include <cstdio>\\n", "#include <cstdio>\\n#include <charconv>\\n#include <vector>\\n")
exec(compile(source, str(here / "build.py"), "exec"), {"__file__": str(here / "build.py"), "__name__": "__main__"})
