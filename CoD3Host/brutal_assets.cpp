#include "brutal_assets.h"

#include <array>
#include <cstdio>
#include <fstream>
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
    struct CampaignProfile
    {
        const char* campaign;
        const char* stockRelative;
        const char* stockSha256;
        const char* generatedName;
        const char* generatedSha256;
        unsigned stockModelCount;
        bool ready{};
    };
    CampaignProfile campaigns[]{
        {"chambois", "sp/chambois/char.cod",
         "857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706", "chambois.cod",
         "d44e729073ef95543f8b3122187f6888cae8c98d9b8ad560a36f1827f32dc408", 90},
        {"laison", "sp/laison/chars.cod",
         "c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f", "laison.cod",
         "1518b39fc095dba53e52edd8bf15a4e84aa629ea1036a826bc821ebe4dcc94f3", 148},
        {"blkbrn", "sp/blkbrn/chars.cod",
         "45682eaac33b191236bf7c6bd8d2a92a31fdeb25f1f46c4eb74f79f0c3d7b7bd", "blkbrn.cod",
         "b4f3e9c6f13c76fe4115918baa6399164d99674526475ad1b384164000beed56", 100},
        {"falaise", "sp/falaise/chars.cod",
         "73ea44244167f29481eb5f00a20e478afe0046fd720d6c83eb35827682590de9", "falaise.cod",
         "4fe96aeb84f2726c699433c4659fa75a20352e486fb7512411f1f7b97139c8d5", 109},
        {"stbert", "sp/stbert/chars.cod",
         "a852ebd7de541822add27e41f175c8be05ec435a5cda1bdce422ead7428bddab", "stbert.cod",
         "51497d24b375bc8ff4da2c8002eefc1f3f1a09e1c70cc403f8eb8b843051d18a", 165},
        {"crssrds", "sp/crssrds/chars.cod",
         "e424405382c4d62c1fcc95063f316412bf4fa00eecae7a89aa67450a5287f5b3", "crssrds.cod",
         "69c625f86f2197e2b375039ed3898c6f18d432650509f6c3cd0581545614743e", 111},
    };
    fs::path cache;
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
    auto directory = executableDirectory / "cache" / "brutal-v011-1";
    if (!ValidPayloads(directory))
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
                     && Matches(directory / profile.generatedName, profile.generatedSha256);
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
fs::path Archive(std::string_view relativePath)
{
    for (const auto& profile : campaigns)
        if (profile.ready && relativePath == profile.stockRelative)
            return cache / profile.generatedName;
    return {};
}
const char* Status() { return status; }
}
