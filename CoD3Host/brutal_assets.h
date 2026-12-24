#pragma once

#include <filesystem>
#include <string_view>

namespace BrutalAssets
{
    void Prepare(const std::filesystem::path& executableDirectory, const std::filesystem::path& gameRoot);
    bool Ready();
    bool Supports(std::string_view campaign);
    unsigned StockCount(std::string_view campaign);
    std::filesystem::path Payload(std::string_view name);
    std::filesystem::path Archive(std::string_view relativePath);
    const char* Status();
}
