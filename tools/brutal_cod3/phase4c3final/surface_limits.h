#pragma once

// A hard bound on one sticker's clipped mesh, with the original 60-sticker pool.
namespace SurfaceDecalLimits
{
    constexpr unsigned TrianglesPerSticker = 384;
    constexpr unsigned Stickers = 60;
    constexpr unsigned Vertices = TrianglesPerSticker * 3 * Stickers;
}
