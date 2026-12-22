// Included on the title thread by the private enemy_wounds translation unit.
bool gameplayMode{};
struct GameplayDeath
{
    uint32_t entity{};
    Region region{};
};
std::unordered_map<uint32_t, GameplayDeath> gameplayDeaths;

bool ReadGameplayBytes(const uint8_t* base, uint32_t address, void* output, size_t length)
{
    SIZE_T read{};
    return Pointer(address) &&
        ReadProcessMemory(GetCurrentProcess(), base + address, output, length, &read) &&
        read == length;
}

uint32_t ReadGameplayWord(const uint8_t* base, uint32_t address)
{
    uint32_t word{};
    return ReadGameplayBytes(base, address, &word, sizeof(word)) ? __builtin_bswap32(word) : 0;
}

bool GameplayShotgun(const uint8_t* base, uint32_t weapon)
{
    if (!weapon || weapon >= 160) return false;
    const auto list = ReadGameplayWord(base, 0x82A2A2E0u);
    if (!Pointer(list)) return false;
    const auto def = ReadGameplayWord(base, list + 4 * weapon);
    if (!Pointer(def)) return false;
    const auto text = ReadGameplayWord(base, def + 8);
    char name[40]{};
    if (!ReadGameplayBytes(base, text, name, sizeof(name)-1)) return false;
    const std::string_view value(name);
    return value == "shotgun" || value == "shotgun_sp" || value == "shotgun_mp";
}

void ObserveGameplayDeath(const PPCContext& ctx, const uint8_t* base)
{
    if (!gameplayMode || !phase3aEnabled || phase3aStopped || renderLocalFailed.load() ||
        !inPrivateLaison || Coop::GetMode() != Coop::Mode::Off || ctx.lr != 0x82562F98)
        return;

    const auto entity = ctx.r3.u32;
    if (!Pointer(entity) || base[entity] != 11 || !ReadWord(base, entity + 532) ||
        int32_t(ReadWord(base, entity + 776)) > 0 || !Phase2FSupported(base, entity))
        return;

    const auto handle = ReadWord(base, entity + 500);
    if (Phase2FEntity(base, handle) != entity || gameplayDeaths.contains(handle)) return;

    const auto means = ctx.r7.u32;
    const auto weapon = ctx.r8.u32;
    Region region = Region::None;
    if (Phase4CExplosion(means) || (Phase4CBullet(means) && GameplayShotgun(base, weapon)))
    {
        constexpr std::array regions{Region::LeftArm, Region::RightArm, Region::LeftLeg,
                                     Region::RightLeg, Region::Head};
        const auto count = Phase4HelmetReady(base, entity) ? regions.size() : regions.size() - 1;
        region = regions[(handle ^ (handle >> 14)) % count];
        gameplayDeaths.emplace(handle, GameplayDeath{entity, region});
    }

    if (auto* file = Phase3ALog())
    {
        fprintf(file, "%u GAMEPLAY-DEATH h=%08X means=%u weapon=%u region=%s\n",
                poseTick, handle, means, weapon, RegionName(region));
        fflush(file);
    }
}

Region GameplayRegion(uint32_t handle, uint32_t entity)
{
    const auto found = gameplayDeaths.find(handle);
    return found != gameplayDeaths.end() && found->second.entity == entity
        ? found->second.region : Region::None;
}
