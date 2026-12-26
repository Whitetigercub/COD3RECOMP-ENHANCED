#include "brutal_assets.h"

#include <array>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <string>
#include <system_error>
#include <vector>

#include <windows.h>
#include <bcrypt.h>

namespace BrutalAssets
{
namespace fs = std::filesystem;
namespace
{
    struct ExpectedFile { const char* name; const char* sha256; };
    constexpr ExpectedFile payloads[]{
        {"phase4-head.bin", "ea0deb1139407b1bf8a45527621c2ed446e819e7052043ace43549d622e45d5a"},
        {"phase4-left-arm.bin", "002f0f388e949fbf5a64ca3940b3268efa56896ad925d40cc601a3a460f425e4"},
        {"phase4-left-leg.bin", "846b339b3a2f78638207d76a282c933b2073f111e599d5414547df16c57b04ec"},
        {"phase4-right-arm.bin", "d4e716217ebbe19f234b6a8963a61f943f6a47ba043a66ae99ceaaf3a9ac753c"},
        {"phase4-right-leg.bin", "6e6078aef094302cbc5de6d669af595abc4cc68cc7a374f46c2b0843d5074688"},
        {"character-decals.bin", "bb2097eb727b014858b176932d2966160576da2de32bdea5b33345418a8d0306"},
    };
    constexpr ExpectedFile mace2Payloads[]{
        {"phase4-mace2-head.bin", "bb1835548c33326bb0e0f761070424fb867bf411fd0487bf89cf269f13756679"},
        {"phase4-mace2-left-arm.bin", "7e2f22a6da2adaf92c5438b6ce9ba6e716a3a57b3cc936fce09d2f56f6a8de4a"},
        {"phase4-mace2-left-leg.bin", "cc0591e190ecfbb837dc1161f8af1682d6ca15db2ab7d0cc56344f672cb126d0"},
        {"phase4-mace2-right-arm.bin", "d3b0bcdfe6b8033192f0c5cac451065cdfd4c2e9a47562fd66d33071ae416243"},
        {"phase4-mace2-right-leg.bin", "dd8ce259f5afd20cf958f3e17952439422fd16bc1f31f8d569a7ed6096f83046"},
    };
    constexpr ExpectedFile islandPayloads[]{
        {"phase4-island-head.bin", "f6855cce9e6d8bdffa38f70370d2d4bf07c366feb7da02e9af51bd430f3ffe89"},
        {"phase4-island-left-arm.bin", "ee65bafb1305f3a6d22c068723585da1287c5c18c6b5fc894e0dd99e5e157095"},
        {"phase4-island-left-leg.bin", "afc0a797e47b94eef194769e802283c12435426f603ae958b45aa4e98979c464"},
        {"phase4-island-right-arm.bin", "056b2217cb8157329c0bf6540b54b8bf99c6acc8ce8f7297f857ac418cc411c1"},
        {"phase4-island-right-leg.bin", "867b7b9ce9ccbb7a42cf0f4d8ad23dfca616dad19c23577db841578ff67a21b5"},
    };
    constexpr ExpectedFile fuelplntPayloads[]{
        {"phase4-fuelplnt-head.bin", "ea2b14fce97cec9a4563414d9aeb8d7e6c1667765f4af46119a3e74c190dddc0"},
        {"phase4-fuelplnt-left-arm.bin", "d86067c16c0c181ec31f0b9f41a2b7495c0e7b27a85def7f825df26f7b8251f6"},
        {"phase4-fuelplnt-left-leg.bin", "df1b18453ebc2957dad56d6c2f144d003d42fbf5ccb3cf97e56fff742a529209"},
        {"phase4-fuelplnt-right-arm.bin", "6b9cdae034e65a5714edc2f8d83a932606f1476941e81940e53c6b81bcc35a2c"},
        {"phase4-fuelplnt-right-leg.bin", "d90071590427208d0186f52cf76c433a5e7c6165ada285e3575825e834640b7a"},
    };
    constexpr ExpectedFile nightdPayloads[]{
        {"phase4-nightd-head.bin", "3f690af6f80f090837a78ad9e1b7c7b7623572c4e091e5dd7ac8206cc4a1dc72"},
        {"phase4-nightd-left-arm.bin", "972c4228006e8afb29234a8385eeae8cc0e97974acbc71d19215ff4b1581c6b2"},
        {"phase4-nightd-left-leg.bin", "36c8a8a34126dce54215c54d46babae2f5e8c5108d95dc494c162ec23d1904c2"},
        {"phase4-nightd-right-arm.bin", "a0ce90f921c711b0381ab6bdfefc482b2235ee8a2647af98b6823e2d4d6fed0b"},
        {"phase4-nightd-right-leg.bin", "b6742b81d6e611277be3c0748f27412917868d4f2b85d9c33405ef4edbbc7e26"},
    };
    constexpr ExpectedFile forestPayloads[]{
        {"phase4-forest-head.bin", "1f8f85b343ce1770f82d7e2316c0517583c4fa73adf5fb66a65bb0d112b604c3"},
        {"phase4-forest-left-arm.bin", "2d3fb7ddb595843aab7f3537086063975f122d640bec684e7135a44e4919a853"},
        {"phase4-forest-left-leg.bin", "42300b28fe94dbd33c1b081fcbccef562662089fa2cdcbedbf37da4d0cf2346e"},
        {"phase4-forest-right-arm.bin", "fc4e5e9debc4da231c78bf91eb8766dd838fa5bffa06adeead99697f57b3e318"},
        {"phase4-forest-right-leg.bin", "8e099ef5a9c394099f3e02483029e87acd82046cf8c0a4b750b52f7ebf6136e0"},
    };
    constexpr ExpectedFile hostagePayloads[]{
        {"phase4-hostage-head.bin", "782043dcdcd91774b33ad2292b31a659ee3469e1e56e40e3b67dda1bad0dbc84"},
        {"phase4-hostage-left-arm.bin", "bdbd4edf88143ef73d2dfdfa171cd4b097fd02cde15ab7abc5f7f283e7992e50"},
        {"phase4-hostage-left-leg.bin", "ef268dfffe60f8089cdd287ff798974c48261e9dd853b154ce32db32bc80dbd8"},
        {"phase4-hostage-right-arm.bin", "fa87da0cbd66f0cc832bbfbb36e5cf9db8c20a4ca80aca868d2a6750d13e6f53"},
        {"phase4-hostage-right-leg.bin", "1a7a384d6ffd4bf9a73876dafe2785905ccf09382a75331ae781cad3059a3c0c"},
    };
    struct CampaignProfile
    {
        const char* campaign;
        const char* stockRelative;
        const char* stockSha256;
        const char* generatedName;
        const char* generatedSha256;
        unsigned stockModelCount;
        const char* payloadPrefix;
        bool ready{};
    };
    CampaignProfile campaigns[]{
        {"chambois", "sp/chambois/char.cod",
         "857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706", "chambois.cod",
         "d44e729073ef95543f8b3122187f6888cae8c98d9b8ad560a36f1827f32dc408", 90, "phase4-"},
        {"laison", "sp/laison/chars.cod",
         "c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f", "laison.cod",
         "1518b39fc095dba53e52edd8bf15a4e84aa629ea1036a826bc821ebe4dcc94f3", 148, "phase4-"},
        {"blkbrn", "sp/blkbrn/chars.cod",
         "45682eaac33b191236bf7c6bd8d2a92a31fdeb25f1f46c4eb74f79f0c3d7b7bd", "blkbrn.cod",
         "b4f3e9c6f13c76fe4115918baa6399164d99674526475ad1b384164000beed56", 100, "phase4-"},
        {"falaise", "sp/falaise/chars.cod",
         "73ea44244167f29481eb5f00a20e478afe0046fd720d6c83eb35827682590de9", "falaise.cod",
         "4fe96aeb84f2726c699433c4659fa75a20352e486fb7512411f1f7b97139c8d5", 109, "phase4-"},
        {"stbert", "sp/stbert/chars.cod",
         "a852ebd7de541822add27e41f175c8be05ec435a5cda1bdce422ead7428bddab", "stbert.cod",
         "51497d24b375bc8ff4da2c8002eefc1f3f1a09e1c70cc403f8eb8b843051d18a", 165, "phase4-"},
        {"crssrds", "sp/crssrds/chars.cod",
         "e424405382c4d62c1fcc95063f316412bf4fa00eecae7a89aa67450a5287f5b3", "crssrds.cod",
         "69c625f86f2197e2b375039ed3898c6f18d432650509f6c3cd0581545614743e", 111, "phase4-"},
        {"mace2", "sp/mace2/chars.cod",
         "1ba1e7fc0bdea66960d413f23ab0cb3abea3b895d550e0324e24e3e925275e79", "mace2.cod",
         "0ba730f87b0f494780bde72f714ae49f9e456d99b75a18f97d256fc5b1f519fe", 95, "phase4-mace2-"},
        {"island", "sp/island/chars.cod",
         "4f849f4379b393421be4ad31c7e5f0f4d25105f2524247bba5abce53ccc89019", "island.cod",
         "5487e058d7031c74b991144a81b22bec55aa96be3d3fd316daf18d9768969ea8", 81, "phase4-island-"},
        {"fuelplnt", "sp/fuelplnt/chars.cod",
         "d5f89edc19784b10306a30530d8bb6217f570aaad386778e12f29e97d5c8fb4e", "fuelplnt.cod",
         "d4422975926eed27673468fbbaaa8339c807d99a9fbf76c4adf655d4d8f5f5ec", 83, "phase4-fuelplnt-"},
        {"nightd", "sp/nightd/chars.cod",
         "483404a43bf605851798a0ff6a23b7dccce2a100585cbe28e28582b4285fdf5e", "nightd.cod",
         "6db687571931de93c534314a882b957f9102bb440c7c7d41a4339980788d3b99", 79, "phase4-nightd-"},
        {"forest", "sp/forest/chars.cod",
         "2705f14ace00b4042de83675e345aa95d80b3f749a6debd2dab14703eda63155", "forest.cod",
         "6a85055fed18a4fbcc636b3250a7cf4c9fa6c730d3543559ffbbb657c5917780", 117, "phase4-forest-"},
        {"hostage", "sp/hostage/chars.cod",
         "1306614f333e4182a6bcedffc119f074331ad5b9b01279c43b35ae7513e8f57c", "hostage.cod",
         "0d0d824c4850768c8bbc4f6c8085bb7ec2d80179114c75fa3802da9dd0e7bcc6", 86, "phase4-hostage-"},
    };
    fs::path cache;
    std::string currentCampaign;
    const char* status = "Experimental assets are unavailable. Stock assets are in use.";

    bool Matches(const fs::path& path, std::string_view expected)
    {
        std::error_code error;
        if (fs::file_size(path, error) > 48u * 1024 * 1024 || error) return false;
        std::ifstream input(path, std::ios::binary);
        if (!input) return false;
        BCRYPT_ALG_HANDLE algorithm{};
        BCRYPT_HASH_HANDLE hash{};
        if (BCryptOpenAlgorithmProvider(&algorithm, BCRYPT_SHA256_ALGORITHM, nullptr, 0) < 0) return false;
        const auto opened = BCryptCreateHash(algorithm, &hash, nullptr, 0, nullptr, 0, 0) == 0;
        bool valid = opened;
        std::vector<unsigned char> bytes(64 * 1024);
        while (valid && input)
        {
            input.read(reinterpret_cast<char*>(bytes.data()), bytes.size());
            if (input.gcount())
                valid = BCryptHashData(hash, bytes.data(), ULONG(input.gcount()), 0) == 0;
        }
        std::array<unsigned char, 32> digest{};
        valid = valid && input.eof() && BCryptFinishHash(hash, digest.data(), digest.size(), 0) == 0;
        if (opened) BCryptDestroyHash(hash);
        BCryptCloseAlgorithmProvider(algorithm, 0);
        constexpr char hex[] = "0123456789abcdef";
        for (size_t i = 0; valid && i < digest.size(); ++i)
            valid = expected[2 * i] == hex[digest[i] >> 4] && expected[2 * i + 1] == hex[digest[i] & 15];
        return valid;
    }

    bool ValidPayloads(const fs::path& directory)
    {
        for (const auto& file : payloads)
            if (!Matches(directory / file.name, file.sha256)) return false;
        return true;
    }

    bool ValidOwnPayloads(const fs::path& directory, std::string_view prefix)
    {
        const ExpectedFile* files = nullptr;
        size_t count = 0;
        if (prefix == "phase4-mace2-") { files = mace2Payloads; count = std::size(mace2Payloads); }
        else if (prefix == "phase4-island-") { files = islandPayloads; count = std::size(islandPayloads); }
        else if (prefix == "phase4-fuelplnt-") { files = fuelplntPayloads; count = std::size(fuelplntPayloads); }
        else if (prefix == "phase4-nightd-") { files = nightdPayloads; count = std::size(nightdPayloads); }
        else if (prefix == "phase4-forest-") { files = forestPayloads; count = std::size(forestPayloads); }
        else if (prefix == "phase4-hostage-") { files = hostagePayloads; count = std::size(hostagePayloads); }
        else return true;
        for (size_t i = 0; i < count; ++i)
            if (!Matches(directory / files[i].name, files[i].sha256)) return false;
        return true;
    }

    bool RunHelper(const fs::path& exeDirectory, const fs::path& gameRoot, const fs::path& destination)
    {
        // These are Windows file paths, which cannot contain double quotes. The
        // directory arguments are absolute normalized paths without a trailing slash.
        const auto helper = exeDirectory / "brutal-assets" / "prepare-brutal-assets.exe";
        std::error_code error;
        if (!fs::is_regular_file(helper, error)) return false;
        auto arguments = L"\"" + helper.wstring() + L"\" \"" + gameRoot.wstring()
                         + L"\" \"" + destination.wstring() + L"\"";
        STARTUPINFOW startup{};
        startup.cb = sizeof(startup);
        PROCESS_INFORMATION process{};
        if (!CreateProcessW(helper.c_str(), arguments.data(), nullptr, nullptr, FALSE, CREATE_NO_WINDOW,
                            nullptr, exeDirectory.c_str(), &startup, &process))
            return false;
        CloseHandle(process.hThread);
        DWORD code{};
        const auto wait = WaitForSingleObject(process.hProcess, 180000);
        const auto success = wait == WAIT_OBJECT_0 && GetExitCodeProcess(process.hProcess, &code) && code == 0;
        CloseHandle(process.hProcess);
        return success;
    }
}

void Prepare(const fs::path& executableDirectory, const fs::path& gameRoot)
{
    // Do not open an alias archive for an unknown game revision, even if a
    // validated cache from another installation exists beside the executable.
    if (!Matches(gameRoot / "sp/chambois/char.cod",
                 "857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706"))
        return;
    auto directory = executableDirectory / "cache" / "brutal-v011-7";
    bool ownPayloadsMissing = false;
    for (const auto& profile : campaigns)
        if (std::string_view(profile.payloadPrefix) != "phase4-"
            && Matches(gameRoot / profile.stockRelative, profile.stockSha256)
            && !ValidOwnPayloads(directory, profile.payloadPrefix))
            ownPayloadsMissing = true;
    if (!ValidPayloads(directory) || ownPayloadsMissing)
    {
        std::error_code error;
        if (fs::exists(directory, error))
            directory += L"-" + std::to_wstring(GetCurrentProcessId()) + L"-" + std::to_wstring(GetTickCount64());
        if (!RunHelper(executableDirectory, gameRoot, directory) || !ValidPayloads(directory))
        {
            printf("BRUTAL COD3 V0.1: local asset preparation failed; using stock archives.\n");
            return;
        }
    }

    bool supported{};
    for (auto& profile : campaigns)
    {
        profile.ready = Matches(gameRoot / profile.stockRelative, profile.stockSha256)
                     && Matches(directory / profile.generatedName, profile.generatedSha256)
                     && ValidOwnPayloads(directory, profile.payloadPrefix);
        supported = supported || profile.ready;
    }
    if (supported)
    {
        cache = std::move(directory);
        status = "Experimental assets are ready for supported solo campaign characters.";
    }
    printf("BRUTAL COD3 V0.1: %s\n", status);
}

bool Ready() { return !cache.empty(); }
bool Supports(std::string_view campaign)
{
    for (const auto& profile : campaigns)
        if (profile.ready && campaign == profile.campaign) return true;
    return false;
}
unsigned StockCount(std::string_view campaign)
{
    for (const auto& profile : campaigns)
        if (campaign == profile.campaign) return profile.stockModelCount;
    return 0;
}
fs::path Payload(std::string_view name) { return Ready() ? cache / name : fs::path{}; }
void NoteCampaign(std::string_view campaign) { currentCampaign = campaign; }
std::string_view Campaign() { return currentCampaign; }
fs::path PayloadFor(std::string_view campaign, std::string_view region)
{
    for (const auto& profile : campaigns)
        if (profile.ready && campaign == profile.campaign)
            return cache / (std::string(profile.payloadPrefix) + std::string(region) + ".bin");
    return {};
}
fs::path Archive(std::string_view relativePath)
{
    for (const auto& profile : campaigns)
        if (profile.ready && relativePath == profile.stockRelative)
            return cache / profile.generatedName;
    return {};
}
const char* Status() { return status; }
}
