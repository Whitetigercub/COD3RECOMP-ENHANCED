# Enhanced v0.6.4 stable source baseline

The `enhanced-v0.6.4` tag identifies the validated Enhanced code at `35def5a1d6126df2deaea3a29b8bae64e5f08dd6`. It incorporates upstream `v0.6.4` at `ee2d32eab5d6dd346c5207aaf39cb0e43d4fb4ff`. The `backup/pre-upstream-v0.6.4-20261202` branch preserves the previous Enhanced source at `df8d3173bc12f2bb7c754a9f80fbdde3ca828ef9`.

## Build provenance

The validated builds used Windows x64 Release, Clang 21.1.8, Ninja, the Visual Studio 2022 Windows SDK toolchain, FFmpeg avcodec major 62, and the pinned XenonRecomp revision with the combined [Enhanced patch](../tools/patches/ENHANCED-SETUP.md). The build requires disc files supplied by the player. These hashes identify the validated local copies.

| Executable | SHA-256 |
| --- | --- |
| `CoD3.exe` | `149E268DE469CF3975DBC73141A7D75EE9CA6728286A51E191660DB605A4D900` |
| `CoD3MP.exe` | `7EB55A52E64A79A91CC96ED4275071B5F630A0611592F6B74D79B1732214B3BA` |

## Validation and limits

- Both executables built. All 22 repository test programs passed. The standalone launcher passed its offline core, UI and worker tests.
- Live campaign checks covered visible blood on Chambois, The Island and Forest, timed and permanent decals, checkpoint recovery and a Forest-to-Island mission-completion relaunch. The maintainer completed the Forest fuse with a mouse and Direct Mouse Aim enabled. A logging-only replay verified live five-wound movement with the torso and cleanup on death. Close-up visual coverage of all five marks was limited.
- The multiplayer executable completed the local 24-step Eder Dam bot pose test, and two local co-op copies connected and loaded Forest. Imported weapon kits sometimes fell back to stock assets with the local base-disc data. Cross-PC networking and full campaign coverage remain open.
- Matched short runs with Watch Memory Writes enabled measured baseline → integrated median FPS of 59.0 → 60.0 on Chambois, 50.0 → 56.1 on The Island, and 59.0 → 59.1 on Forest. The Island had a slower worst sampled frame in that comparison.
- Forcing a Chambois-to-Island console transition after a checkpoint restart hit the same guest-memory fault on both the previous and integrated builds. The native mission-completion relaunch passed in the tested Forest-to-Island route.

Launch Enhanced directly with its game executables. The source tag marks a build and regression reference. The upstream updater remains separate, and the tag carries no binary or game-asset payload.
