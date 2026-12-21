# Phase 4C.3 private character decal prototype

The parent milestone 456289f is published on feat/brutal-cod3-phase4. This stage uses the prepared private 4C.2 runtime and existing Test Lab package.

## Build and launch

Copy these files into work/phase4c3 in the prepared local workspace. The generator needs the 4C.2 generated translation unit and response files and the existing phase2b-visual overlay source. The build references the existing toolchain and private linker inputs.

~~~powershell
python -B work/phase4c3/prepare.py
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase4c3/relink.cmd
& ../../phase4c3/mp.cmd
Pop-Location
python -B work/phase4c3/run.py trial01 --region left-leg
~~~

Use a fresh session name. The test launcher opts in to character decals unless --stock-stickers is passed. Use --sticker-seconds 8 for timed character stickers and --timed for timed world decals independently. The executable starts with character decals disabled when character-blood-decals.cfg is absent. The F11 Blood panel has a separate Character Blood Decals (Experimental) checkbox. Configure the private file with four integers in order. Enable is 0 or 1. Lifetime is 0 (permanent) or 1 through 600 seconds. Per-character limit is 1 through 5. Global limit is 1 through 60. Restart after editing the file.

## Implementation and limits

The documented script functions did not establish a native skinned decal mechanism. The prototype reuses the established native torso tag query and the blood pass's transparent mask atlas. Small tangent quads follow the native upper and lower torso transforms and use the existing depth test. An incoming torso bullet trace supplies the surface normal and anchor. The feature validates the full entity generation, the model and the tree owner. Stale or temporarily invalid transforms submit no vertices. Timed marks fade in the last second. Existing map reset calls clear the sticker pool. Live multiplayer links its existing objects.

This is a torso-only prototype using rigid tag-local quads. It does not project onto or clip against animated mesh triangles. Armor, tight animation deformation and unusual LOD profiles can change the visible surface under a sticker. The central-torso restriction reduces overlap with the five cut regions. It does not prove that the footprint is over retained geometry at every angle. The existing renderer's vertex limit is shared with the legacy living wounds if both features are enabled. Runtime acceptance requires rendered comparisons.

## Initial validation

The permanent prototype run logged 11 confirmed attachments across 10 native enemy handles, including two on 0000829A. The disabled control logged zero character attachments. The station grenade case on 00004215 selected left leg, produced native LOD3 color output with 2634 to 2190 indices and logged replacement GPU release. That target did not have a recorded sticker.

Over seconds 35–75, the permanent prototype run logged a median of 56 FPS with a range of 48–60. The stock run logged a median of 54 FPS with a range of 29–60. These runs differ in actor activity and weapon outcomes. This is a smoke comparison with multiple tracked owners and cannot establish the sticker performance cost.

The previous five-region validation script passed against the archived 4C.2 sessions. All 22 regression checks passed after rerunning the intermittent hitmarker color assertion with the same binary. SP rebuilt and linked. MP relinked with the existing objects and separate output paths. The original V4 room and character archives matched their recorded SHA-256 values.

The timed diagnostic build logged 10 attachments and nine readable corpse anchors, with nine sticker expiry events during the run. The two marks on 00004220 retained animation tree B5E02820 after conversion. No station sticker was recorded for 0000421B, which rendered an LOD2 left-leg delta. The timed floor decal 361 rendered at multiple alpha values and expired on schedule. The permanent run also logged floor decals inside the room with no expiry.

The final aim replay recorded a lethal stock rifle death for station actor 00004216 without a qualifying character attachment. Elsewhere in the same native mission, a pair on 000080B0 retained tree B5DFA430 and each found a valid corpse pose. After map_restart the log recorded four releases for invalidated owners, including both stickers on 000080B0, and new floor decal creation. The process exited with code 0 through window close.

Visual acceptance remains open. None of the station actors acquired a verified sticker during the captured runs. The floor decals visible in the timed screenshot are world effects. Corpse tag evaluation and restart retirement passed diagnostically, while visible ragdoll motion, close-up sticker shape, matched character isolation, all five sticker/variant combinations and on-character LOD transitions remain unverified. No continuous character decal recording was obtained.
