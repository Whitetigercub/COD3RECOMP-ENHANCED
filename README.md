# <img src="cod3recomplogo3.png" alt="COD3RECOMP-ENHANCED logo" width="600">


**Call of Duty 3 (Xbox 360) on PC, with the fixes and improvements I want.**

This is my campaign-focused enhanced fork of [hovg-N8/CoD3Recomp](https://github.com/hovg-N8/CoD3Recomp). The current integrated upstream baseline is **CoD3Recomp v0.6.4**, maintained here as **Enhanced v0.6.4**. The validated source is on `main` and pinned by the [`enhanced-v0.6.4` tag](https://github.com/Whitetigercub/COD3RECOMP-ENHANCED/tree/enhanced-v0.6.4). My focus is the campaign, with custom improvements maintained on top of upstream. [Stable baseline and validation](docs/ENHANCED-BASELINE-0.6.4.md)

The game itself is **NOT INCLUDED**. You need your own Xbox 360 version of Call of Duty 3. Legal shit, I know.

If you want the technical write-up, [here's the formal README](docs/README-FORMAL-BACKUP.md).

## ADDED CHANGES

- Added **Make Soldiers More Jolly**: optional Santa hats for supported soldiers in singleplayer and multiplayer, with custom 3D models and textures. Available through F11, off by default. *Increases festive spirit. Does not improve morale.*
- Published **[BRUTAL COD3 V0.1 Experimental](#brutal-cod3-v01-experimental)**. The source includes the opt-in SP development build tools for five-region dismemberment and surface-conforming Character Blood Decals.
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

On a standard build, torso bullet hits leave up to five bone-following marks on a living enemy. A sixth hit replaces the oldest mark. The marks clear on death or when the owner becomes invalid. The renamed option still reads the old `enemy_wounds` setting and saves it as `character_blood_decals`.

The experimental build uses the same damage hook and the same toggle to render surface-conforming marks on the supported jacket. Unsupported living enemies use the original bone-following fallback. Each qualifying hit is submitted through one path.

## BRUTAL COD3 V0.1 Experimental

V0.1 publishes the source and build tools for the experimental SP prototype from `af8c6de`. The prototype requires the [prepared private SP build and local game inputs](tools/brutal_cod3/phase4c3final/README.md). A standard build from `main` exposes the renamed stock decal option. The experimental dismemberment path requires explicit opt-in in the prepared build and defaults to off.

- **Dismemberment.** The supported Panzergrenadier can receive one geometry variant per death: head, left arm, right arm, left leg or right leg. All five rendered in native LOD2 color draws after explosive deaths and native ragdoll activation in the SP Test Lab. The renderer retains the original skeleton and ownership checks, and falls back to stock when its safety checks fail. Ordinary rifle deaths use the stock path. Shotgun recognition is present, with lethal activation still unverified. [Gameplay validation](tools/brutal_cod3/phase4c2/README.md)
- **Character Blood Decals.** The private build has one F11 control for the former Enemy Wounds feature. Size ranges from **0.5× to 3.0×** with a **1.0×** default and optional random variation for new marks. Lifetime ranges from **0 to 600 seconds**, where **0** keeps marks until owner cleanup or eviction. Capacity defaults to **5 per character** and **60 globally**, with limits of **1–16 per character** and **1–60 globally**. World decals keep their own settings. [Decal settings and validation](tools/brutal_cod3/phase4c3final/README.md)
- **Validation limits.** The established checkpoint passed **22/22** existing regression checks and logged creation of timed and permanent world decals. Surface marks were observed on a living actor and through native ragdoll and a left-leg geometry swap. Dismemberment can appear after the ragdoll settles. Full three-LOD visual coverage for all five variants, same-hit close-up footage through ragdoll, and normal-campaign replacement rendering remain unverified.

Detached-limb physics, bloody stumps and blood trails are deferred to V0.2.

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

Forest index-buffer handling dropped from roughly **38.5 µs to 0.12 µs per draw** in the controlled comparison. The old fork (`b22188d`) and stock upstream also reproduced severe slowdowns with memory watch disabled, which makes the issue much more about the per-install configuration state than a clean merge regression.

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

You'll need your **own Xbox 360 game dump**, not files from this repo. The upstream build needs **CMake 3.20+**, **Ninja**, **Clang**, and **Visual Studio Build Tools / Windows SDK**. Clang is required for the hosted toolchain and the runtime compile path.

Put your own `default.xex` in `CoD3RecompLib/private/default.xex`. From the repo root, run:

```powershell
.\scripts\recompile.ps1 -BuildTools -BuildLib -BuildHost
```

Then run the built `CoD3.exe` from its output directory. On first launch, setup can use a disc image or an extracted game folder. To point it straight at an ISO, run this **from the executable's folder**:

```powershell
.\CoD3.exe --iso "D:\path\Call of Duty 3.iso"
```

These commands come from the existing upstream build script and README. I haven't freshly verified a clean build on every machine, so I won't claim that every setup is verified. More details are in the upstream docs and build scripts.

## AI disclosure, just being clear

**This project was assisted with Codex and playtested by me.** You're free to dislike AI-assisted development, but I'd rather be transparent about my tools than pretend I didn't use them.

I still decide what goes into my fork, and I actually play the game.

Original game assets are not provided. Upstream code and third-party components keep their own attribution and licensing requirements. This README doesn't magically relicense anybody else's work.

This is an experimental fork, not a polished, bug-free release. I'm improving a game I wanted to play on PC and documenting the bugs instead of hiding them.
