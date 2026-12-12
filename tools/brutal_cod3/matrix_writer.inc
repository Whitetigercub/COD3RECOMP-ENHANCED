namespace EnemyWounds
{
namespace
{
uint32_t FacialPoseDigest(const uint8_t* base, uint32_t model)
{
    if (!Pointer(model) || model != phase2fObservedModel.load() || base[model + 104] ||
        base[model + 171] != Phase2FBones) return 0;
    const auto storage = ReadWord(base, model + 112);
    if (!Pointer(storage) || !Pointer(storage + 47 + Phase2FBones * 64)) return 0;
    auto digest = 2166136261u;
    for (unsigned offset = 58 * 64; offset < Phase2FBones * 64; offset += 4)
        digest = (digest ^ ReadWord(base, storage + 48 + offset)) * 16777619u;
    return digest;
}
}
}

extern "C" uint32_t PoseWriterBefore(uint8_t* base, uint32_t model, uint32_t)
{
    return EnemyWounds::FacialPoseDigest(base, model);
}

extern "C" void PoseWriterAfter(uint8_t* base, uint32_t model, uint32_t address,
                                uint32_t caller, uint32_t previous)
{
    using namespace EnemyWounds;
    if (!previous) return;
    const auto current = FacialPoseDigest(base, model);
    if (previous != current)
    {
        fprintf(PoseLog(), "%u FACIAL-POSE-WRITER h=%08X model=%08X fn=%08X caller=%08X digest=%08X>%08X\n",
                poseTick, phase2fTarget.load(), model, address, caller, previous, current);
        fflush(PoseLog());
    }
}
