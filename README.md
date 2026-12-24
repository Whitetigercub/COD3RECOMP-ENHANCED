# <img src="cod3recomplogo3.png" alt="COD3RECOMP-ENHANCED logo" width="600">


**Call of Duty 3 (Xbox 360) on PC, with the fixes and improvements I want.**

This is my campaign-focused enhanced fork of [hovg-N8/CoD3Recomp](https://github.com/hovg-N8/CoD3Recomp). The current integrated upstream baseline is **CoD3Recomp v0.6.4**, maintained here as **Enhanced v0.6.4**. The validated source is on `main` and pinned by the [`enhanced-v0.6.4` tag](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED/tree/enhanced-v0.6.4). My focus is the campaign, with custom improvements maintained on top of upstream. [Stable baseline and validation](docs/ENHANCED-BASELINE-0.6.4.md)

The game itself is **NOT INCLUDED**. You need your own Xbox 360 version of Call of Duty 3. Legal shit, I know.

If you want the technical write-up, [here's the formal README](docs/README-FORMAL-BACKUP.md).

## ADDED CHANGES

- Added **Make Soldiers More Jolly**: optional Santa hats for supported soldiers in singleplayer and multiplayer, with custom 3D models and textures. Available through F11, off by default. *Increases festive spirit. Does not improve morale.*
- Added **[BRUTAL COD3 V0.1 Experimental](#brutal-cod3-v01-experimental)** to the standard single-player build: experimental enemy dismemberment (**disabled by default**, opt in via F11 → Gameplay → Blood & Gore → Dismemberment (Experimental)), unified Character Blood Decals / Enemy Wounds, and automatic local asset preparation from your own game files on first setup - no separate experimental executable, QA launcher, or manual asset conversion. See the BRUTAL COD3 section below for what is implemented in V0.1, what is still experimental, and what is planned for V0.2.
- Added **customizable blood** with presets, directional spray, enhanced bloodstains, and optional Character Blood Decals. F11 → Gameplay → Blood & Gore.
- Added **modern COD-style hitmarkers**, with sound and customization. F11 - Gameplay.
- Added **damage-only camera flinch reduction**, reducing camera kick from taking damage. F11 - Gameplay.
- Added **M1 Garand partial reload**.
- Added optional **Improved sprint stamina**: roughly 3× longer sprint duration and 40% faster recharge rate (not increased sprint movement speed). F11 → Gameplay.
- Added **campaign walk-speed options**: Normal, Fast (+20%), and Faster (+40%), without deliberately scaling ADS, sprint, crouch, prone, or co-op movement. F11 → Gameplay.
- **Fixed three broken buttons:** RELOAD, BINOCULARS, and OBJECTIVES.
- Added **mouse and keyboard button icons/prompts** to the UI.
- Added **REAL mouse support for the menus**. Hovering highlights the right option, clicking actually selects it, and clicking empty space does nothing. **I've tested it in Single Player, other menus, and the title flow.**
- Added a native **Quit Game?** confirmation when pressing **Esc at the main menu**, with **Quit** and **Cancel**. This uses the game's own dialog and pointer paths rather than a separate Windows popup.
  - **Small limitation:** The quit confirmation is available from the main menu, not the initial **PRESS ENTER** screen. Press Enter to reach the menu before using Esc to quit.
- **Fixed the Forest bomb fuse-turning softlock** with Direct Mouse Aim on: scripted `StickSwirl` temporarily receives mouse-to-right-stick rotation; normal mouse aiming returns afterward. The rotation prompt uses a mouse/circular-arrow indicator rather than misleading `[V]`.
- **Fixed Restart Checkpoint confirmation remaining onscreen** after mouse-clicking Yes.
- Added experimental blood-decal projection filtering and rendering diagnostics.
- Integrated upstream's experimental **two-player co-op**. Upstream v0.6.4 expands revive, weapon and interaction sync, and includes multiplayer bot and tank updates.

## Credit where it's due

**[FrankHUN88453/CoD3Recomp](https://github.com/FrankHUN88453/CoD3Recomp) - [hovg-N8/CoD3Recomp](https://github.com/hovg-N8/CoD3Recomp) - [my fork](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED)**

Frank started the original CoD3Recomp project and PC renderer. hovg-N8/CoD3Recomp is the upstream project this fork follows; its v0.6.4 release is the current integrated upstream baseline. I maintain COD3RECOMP-ENHANCED and its additional campaign-focused changes on top. I didn't make their work and I'm not going to pretend I did.

Upstream supplies the underlying recompilation, renderer, campaign and multiplayer functionality, bots, restored content, and other engine improvements. **Those upstream features are NOT my additions.** This fork keeps upstream attribution and documents its own changes separately.

Phase 0 verified multiplayer startup and the local Eder Dam bot pose smoke test. Cross-PC multiplayer remains unverified.

I've kept the older upstream READMEs in [docs/UPSTREAM-README.md](docs/UPSTREAM-README.md), and their big development history is in [docs/PATCH-NOTES.md](docs/PATCH-NOTES.md). The upstream credits and history are still there if you care.

## Blood & Gore presets

Open **F11 → Gameplay → Blood & Gore** in the campaign and choose a **Blood Preset**.

| Preset | Blood amount | Particle density | Decal lifetime | Max decals | Splat size | Cloud size | Cloud opacity |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: |
| MINIMAL | 50% | Low | 12 seconds | 24 | 0.75× | 0.75× | 0.75× |
| NORMAL | 80% | Medium | 30 seconds | 64 | 1.00× | 1.00× | 1.00× |
| ENHANCED | 120% | High | 90 seconds | 256 | 1.15× | 1.15× | 1.10× |
| BRUTAL | 200% | Ultra | Permanent | 4,096 | 1.40× | 1.50× | 1.35× |

All four presets enable blood, decals, and blood physics and use the same blood color (RGB 0.30, 0.018, 0.012). Permanent decals still count toward the decal limit.

The manual sliders and toggles remain available. The selector shows **Custom** whenever the current values differ from all four presets. Choosing **Custom** leaves the current values in place. Opening the config or reloading a checkpoint does not silently overwrite your current values with a preset.

### Bloodstain Style

Open **F11 → Gameplay → Blood & Gore → Bloodstain Style** to choose how blood looks after it lands on a surface.

- **Enhanced (Default)** uses alpha-masked splatters and directional streaks with uneven opacity, irregular edges, holes, and satellite droplets.
- **Legacy Simple** uses the original solid-color decals.

Switching styles updates stains already in the scene. It preserves Blood Spray Style, your gore preset, and all manual blood settings. The existing `blood_stain_variation` key still saves the choice (`1` for Enhanced, `0` for Legacy Simple). If the key is missing, the game uses Enhanced.

### Blood Spray Style

Choose **Blood Spray Style** under **F11 → Gameplay → Blood & Gore**.

- **Classic** is the default and uses the original explosive particle spray. Existing INI files without a spray-style setting use Classic.
- **Directional (Experimental)** biases spray in the impact direction and varies the mist and particle spread, speed, size, and lifetime.

The style is saved separately as `blood_spray_style` (`0` for Classic, `1` for Directional). Switching styles keeps the selected gore preset, and selecting a gore preset keeps your spray style.

Note: the selected blood preset still applies with Directional spray; it changes the spray pattern only, not the preset values. All four gore presets are compatible with both Classic and Directional blood.

### Character Blood Decals (campaign)

Open **F11 → Gameplay → Blood & Gore → Character Blood Decals**. The option defaults to **Off** and is independent of the gore presets, Bloodstain Style, and Blood Spray Style.

Torso bullet hits on the supported Panzergrenadier jacket leave surface-conforming decals that follow native animation and ragdoll. Other living enemies use the original bone-following Enemy Wounds decal and clear it on death. One toggle controls both paths. Existing profiles still load `enemy_wounds`, and the game saves the selection as `character_blood_decals`.

| Character setting | Default | Range |
| --- | --- | --- |
| Size | 1.0× | 0.5×–3.0×, with optional variation on newly created marks |
| Lifetime | 0 seconds | 0–600 seconds. Zero keeps marks until owner cleanup or eviction. |
| Per-character limit | 5 | 1–16, capped by the global limit |
| Global limit | 60 | 1–60 shared across characters |

These settings are independent of world blood decals and dismemberment.

## BRUTAL COD3 V0.1 Experimental

**BRUTAL COD3 V0.1 Experimental is included in the standard public build.** Launch the standard **CoD3.exe** - there is no separate experimental executable and no private QA launcher to download or run. All BRUTAL features below are reached through the existing F11 settings.

### Automatic local asset preparation

Launch the standard **CoD3.exe** and select your Xbox 360 disc image or extracted game folder using the [normal setup workflow](#building-this-thing-windows). On first setup, the game runs its bundled asset helper automatically. No manual asset preparation and no Python install are needed on the player side.

The helper generates everything BRUTAL needs **locally from your own game files**: the five geometry variants, the skinned decal data, and compatible copies of the Chambois and Laison character archives, written under `cache/brutal-v01-1` beside the executable. Your source archives remain untouched, generated data is reused on subsequent launches, and **no proprietary game assets are distributed with this project** - they are created on your machine from your disc/folder. If the helper is missing, fails, or a compatible archive is unavailable, the affected campaign safely falls back to stock assets and normal rendering.

### Implemented in V0.1 Experimental

- **Experimental enemy dismemberment (disabled by default).** Open **F11 → Gameplay → Blood & Gore → Dismemberment (Experimental)** to opt in; it defaults to **Off** and existing profiles keep it off. When enabled, a qualifying lethal event can remove one of five regions - head, left arm, right arm, left leg, right leg - from a supported enemy corpse, rendered through the native ragdoll/corpse draw. Native ragdoll and a compatible stabilized corpse draw are required; pose and ownership safety checks keep stock rendering whenever a replacement would be unsafe.
- **Character Blood Decals and Enemy Wounds.** The unified **Character Blood Decals** toggle (same F11 panel, own toggle, defaults **Off**) drives both the surface-conforming torso decals on the supported Panzergrenadier jacket and the original bone-following Enemy Wounds path on other living enemies (cleared on death). Existing profiles still load the legacy `enemy_wounds` key and save as `character_blood_decals`. Size (default 1.0x, 0.5x-3.0x), lifetime (default 0, 0-600 seconds), per-character limit (default 5, 1-16) and global limit (default 60, 1-60) are unchanged - see [Character Blood Decals](#character-blood-decals-campaign) above. These settings are independent of the gore presets and of dismemberment.
- **Current compatibility.** Supported characters: the previously validated Panzergrenadier body and head combination, in compatible Chambois and Laison solo-campaign archives. Other characters, co-op, and multiplayer keep their usual stock appearance and rendering.

### Known experimental limitations (V0.1)

- Validation so far: native Test Lab runs rendered all five variants at LOD2 after explosive deaths. The shotgun classifier is present, but end-to-end shotgun activation remains unverified.
- Full visual coverage across all three LODs and all five variants remains open work.
- The experimental renderer substitutes **one corpse at a time**; additional qualifying deaths keep stock rendering until that corpse is retired.
- Only the supported Panzergrenadier in compatible Chambois/Laison archives is covered; everything else intentionally stays stock.

See the [gameplay checkpoint](tools/brutal_cod3/phase4c2/README.md) and [decal checkpoint](tools/brutal_cod3/phase4c3final/README.md) for the baseline evidence.

### Planned for V0.2 (not implemented in V0.1)

The following are **planned, not shipped in V0.1**: detached-limb physics, bloody stumps at the removal site, and blood trails. Do not expect them in this build; they are deferred to V0.2.

## Campaign movement and controls

**Walk Speed:** **F11 → Gameplay → Walk Speed** offers Normal (default), Fast (+20%), and Faster (+40%). Old 2×/3×/4× options migrate to the new choices. The override targets standing, unaimed solo-campaign walking, not sprint, ADS, other stances or co-op. The +20% mode has live distance checks; +40% passed focused acceleration tests, but its exact in-game travel distance wasn't measured. [PR #8](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED/pull/8).

**Improved Sprint Stamina:** An optional F11 Gameplay toggle drains stamina at one-third of the normal rate and recharges at 1.4× the normal rate. It extends sprint duration without increasing sprint movement speed. [PR #3](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED/pull/3).

**Forest charge fix:** The supply-cache fuse-turning sequence expects analog right-stick circles, not an R3 click. With Direct Mouse Aim enabled, the port now detects the active StickSwirl receiver, temporarily routes mouse movement into the analog stick, then restores normal aiming when the interaction ends. The rotation prompt shows a directional mouse icon, while **V remains mapped to R3** for actual stick-click interactions. This was manually confirmed working in Forest. The final prompt graphics, physical controller path, and every exceptional exit scenario have not all been separately playtested. [PR #11](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED/pull/11).

**Restart Checkpoint dialog:** Clicking Yes no longer leaves the native confirmation overlay stuck over resumed gameplay. [PR #7](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED/pull/7).

## Known menu bugs — still need fixing

The mouse now points at actual menu entries. These issues have been tracked:

- **Sensitivity sliders can keep changing after one click.**
- ~~Go from the title screen into the menus, then back to **PRESS ENTER**, and **Enter stops working**.~~ (Crossed off the active list after the latest menu update; retained here for reference.)

The sensitivity issue remains open; older brightness reports also need rechecking. The crossed-out title-gateway item is retained as a historical report. Mouse hover and clicks have been playtested successfully in the Single Player flow and the main menu.

See the [menu preview status](docs/MENU-POINTER-PREVIEW.md) and [bug log with reproduction/source leads](docs/MENU-SLIDER-BUGS.md). The slider fixes are deferred for a small follow-up patch.

## Current upstream baseline: CoD3Recomp v0.6.4

The current upstream project is [hovg-N8/CoD3Recomp](https://github.com/hovg-N8/CoD3Recomp). This fork integrates the exact upstream [`v0.6.4` release](https://github.com/hovg-N8/CoD3Recomp/tree/v0.6.4), source commit `ee2d32eab5d6dd346c5207aaf39cb0e43d4fb4ff`. The integration was completed on the dedicated branch and then merged into `main`. The validated Enhanced source is pinned by [`enhanced-v0.6.4`](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED/tree/enhanced-v0.6.4) at `35def5a1d6126df2deaea3a29b8bae64e5f08dd6`; the integration merge was followed by a small fix removing three duplicate scripted-action hooks.

The pre-integration Enhanced source is preserved on [`backup/pre-upstream-v0.6.4-20261202`](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED/tree/backup/pre-upstream-v0.6.4-20261202). The exact build provenance, conflict resolutions, executable hashes and validation limits are documented in [ENHANCED-BASELINE-0.6.4.md](docs/ENHANCED-BASELINE-0.6.4.md).

### Integration and validation

Both Windows Release executables built, and all 22 repository test programs passed. The upstream launcher's offline suite also passed 29 core checks, one UI construction check and seven worker checks. Live campaign checks confirmed visible blood on Chambois, The Island and Forest; timed and permanent decal behavior; fresh blood after checkpoint reload; and fresh blood after the tested Forest-to-Island mission-completion transition. The mouse-driven Forest fuse interaction was completed with Direct Mouse Aim enabled. A logging replay verified five-wound movement with the torso and cleanup on death, although close-up visual coverage of all five marks was limited.

Matched short runs with Watch Memory Writes enabled measured baseline → integrated median FPS of 59.0 → 60.0 on Chambois, 50.0 → 56.1 on The Island, and 59.0 → 59.1 on Forest. The Island had a slower worst sampled frame in that comparison. A forced console map transition fault reproduced on both the pre-integration and integrated builds; the tested native mission-completion transition passed.

The upstream v0.6.4 release adds experimental two-player campaign co-op, including revive and checkpoint handling, joiner weapon and event synchronization, plus multiplayer bot and tank changes. Phase 0 verified local multiplayer startup, the Eder Dam bot pose smoke test, and two local co-op copies connecting and loading Forest. Cross-PC networking, co-op revival, later checkpoints and full campaign coverage remain unverified.

Launch Enhanced directly with `CoD3.exe` or `CoD3MP.exe`. The upstream automatic updater is a standalone program for upstream installations. Keep Enhanced installations out of that launcher to protect Enhanced binaries and settings.

## Historical note: November 2026 v0.5.851 integration (superseded)

This section records the earlier upstream integration and its investigations. **v0.5.851 is no longer the current upstream baseline; the current integrated upstream is v0.6.4, documented above.**

Upstream **v0.5.851** was the previous integration baseline, merged through [PR #2](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED/pull/2). It was superseded by the v0.6.4 integration described above.

The November 12 backup belongs to that earlier integration. The later pre-v0.6.4 Enhanced baseline is preserved separately at [`backup/pre-upstream-v0.6.4-20261202`](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED/tree/backup/pre-upstream-v0.6.4-20261202).

Both Windows Release executables built successfully with FFmpeg enabled, and **19 automated checks passed**. Those checks cover native pointer handling, prompts, hitmarkers, blood simulation/GPU rendering, and weapon/menu integration.

### The 6–15 FPS playtest issue: configuration, not a demonstrated merge regression

A separate clean playtest installation initially ran Forest and The Island at extremely low frame rates. Controlled comparisons using the same warmed `d5503e3` executable and graphics settings isolate the cause to configuration and runtime state, not a demonstrated renderer regression from the upstream merge itself.

| Campaign map | Watch memory writes OFF | Watch memory writes ON |
| --- | ---: | ---: |
| Forest | 9.8 median FPS | 60.0 median FPS |
| The Island | 14.4 median FPS | 60.0 median FPS |

Forest index-buffer handling dropped from roughly **38.5 Âµs to 0.12 Âµs per draw** in the controlled comparison. The old fork (`b22188d`) and stock upstream also reproduced severe slowdowns with memory watch disabled, which makes the issue much more about the per-install configuration state than a clean merge regression.

**If a fresh installation runs at unexpectedly low FPS, check F11 → Watch memory writes before assuming the renderer is broken.** Texture-pool optimisation was also different between installations, which can affect the result if the initial game setup differs.

## Blood decals: the disappearing-blood incident

Earlier versions exhibited intermittent disappearing blood, most notoriously on **Chambois**. Extensive diagnostics confirmed that blood could be generated and drawn, but they never established a definitive root cause in the renderer or data path.

During the v0.6.4 integration validation, live captures confirmed visible blood on Chambois, The Island and Forest. Tests also confirmed timed decal expiry, permanent decal persistence, fresh blood after a checkpoint reload, and fresh blood after the tested Forest-to-Island mission-completion relaunch. The historical disappearing-blood issue's original root cause was never conclusively established, so regression testing remains mandatory.

The validation scope and remaining limitations are documented in [ENHANCED-BASELINE-0.6.4.md](docs/ENHANCED-BASELINE-0.6.4.md).

The existing experimental blood simulation, visuals and diagnostics remain in the fork. Further speculative renderer rewrites are **on hold**.

## Roadmap (planned, not implemented)

### Wave Defense vertical slice

A standalone single-player wave-survival mode is planned, reusing existing campaign systems where possible. **For the vertical slice, launch and map selection will live in the F11 overlay**, not a new standalone menu.

Claude's read-only feasibility audit found existing host-side soldier spawning, entity tracking, overlay/HUD, and campaign map-loading mechanisms. **Repeated hostile Axis spawning, independent AI behavior, and custom wave logic still need design work before any implementation is approved.**

## Building this thing (Windows)

You'll need your **own Xbox 360 game dump**, not files from this repo. The Windows build needs **CMake 3.20+**, **Ninja**, **Clang**, **Python 3.11+**, and **Visual Studio Build Tools / Windows SDK**. Clang is required for the hosted toolchain and the runtime compile path.

Fresh-clone prerequisite: initialize the XenonRecomp submodule and apply this repo's enhanced patch to it before building the tools — the generated recompiled code calls helpers (`PPCHalfToFloat`, `PPCFloatToHalf`, `simde_mm_vctuxs`) that exist only in the patched `XenonUtils/ppc_context.h`, so an unpatched submodule fails compilation of the generated `ppc_recomp.*.cpp` files:

```powershell
git submodule update --init
git -C tools/XenonRecomp apply ../../tools/patches/XenonRecomp-enhanced.patch
```

Put your own `default.xex` in `CoD3RecompLib/private/default.xex`. From the repo root, run:

```powershell
.\scripts\recompile.ps1 -BuildTools -BuildLib -BuildHost
```

The build script installs NumPy and PyInstaller into a local build environment to produce the bundled helper. Launch `build/CoD3Host/CoD3.exe` with its `brutal-assets` folder beside it. To stage a portable folder, run `cmake --install build --prefix ".\Enhanced"`. Players launch only `CoD3.exe`. To start setup with an ISO, run this **from the executable's folder**:

```powershell
.\CoD3.exe --iso "D:\path\Call of Duty 3.iso"
```

For an extracted game folder, run `CoD3.exe --game "D:\path\Call of Duty 3"` or select the folder in setup. Asset preparation uses your installed game files. It requires no additional player-side Python install or manual asset conversion.

## AI disclosure, just being clear

**This project was assisted with Codex and playtested by me.** You're free to dislike AI-assisted development, but I'd rather be transparent about my tools than pretend I didn't use them.

I still decide what goes into my fork, and I actually play the game.

Original game assets are not provided. Upstream code and third-party components keep their own attribution and licensing requirements. This README doesn't magically relicense anybody else's work.

This is an experimental fork, not a polished, bug-free release. I'm improving a game I wanted to play on PC and documenting the bugs instead of hiding them.
