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
    fs::path cache;
    bool chambois{}, laison{};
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
        const auto wait = WaitForSingleObject(process.hProcess, 45000);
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
    auto directory = executableDirectory / "cache" / "brutal-v01-1";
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

    chambois = Matches(directory / "chambois.cod",
                       "d44e729073ef95543f8b3122187f6888cae8c98d9b8ad560a36f1827f32dc408");
    laison = Matches(gameRoot / "sp/laison/chars.cod",
                     "c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f")
          && Matches(directory / "laison.cod",
                     "1518b39fc095dba53e52edd8bf15a4e84aa629ea1036a826bc821ebe4dcc94f3");
    if (chambois || laison)
    {
        cache = std::move(directory);
        status = "Experimental assets are ready for supported solo campaign characters.";
    }
    printf("BRUTAL COD3 V0.1: %s\n", status);
}

bool Ready() { return !cache.empty(); }
bool Supports(std::string_view campaign)
{
    return (campaign == "chambois" && chambois) || (campaign == "laison" && laison);
}
fs::path Payload(std::string_view name) { return Ready() ? cache / name : fs::path{}; }
fs::path Archive(std::string_view relativePath)
{
    if (chambois && relativePath == "sp/chambois/char.cod") return cache / "chambois.cod";
    if (laison && relativePath == "sp/laison/chars.cod") return cache / "laison.cod";
    return {};
}
const char* Status() { return status; }
}
