# Phase 4C.2 controlled campaign gameplay

Private overlay on 0afc69a. Existing Panzergrenadier resources and Phase 4B renderer object required. Default off. No asset files, title binaries or personal saves belong in Git.

## Reproduction

Use the original prepared Windows workspace. Copy these files to work/phase4c2 beside the prepared Phase 4C.1 build inputs, V4 room, Phase 4B payloads and private compatibility dependencies. The generator reads the previous private translation unit and build response files. From the workspace root run

~~~powershell
python -B work/phase4c2/prepare.py
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase4c2/relink.cmd
& ../../phase4c2/mp.cmd
Pop-Location
python -B work/phase4c2/run.py trial01 --region head
python -B work/phase4c2/results.py
~~~

Use a new session name for each run. Valid choices are head, left-arm, right-arm, left-leg and right-leg. Omit --region to use the original handle-based selection. Use --timed for eight-second decals. The launcher explicitly opts in, uses the verified private room, saves screenshots under each session, requests off at 75 seconds and closes the isolated window six seconds later. Timing depends on load speed. The diagnostic camera follows the actual corpse after conversion, including after off. Its wider angle does not force any LOD.

## What changed

The lab selector only resolves a region after the engine has reported a supported lethal event for the station handle. It cannot generate a death. The head case checks the helmet composition at placement and again at selection. The original callback performs the native death response. The existing component owner and simulation test rejects a missing native response. There is no independent physics call or duplicate impulse. No change to ordinary campaign selection or to the blood renderer.

The first head session recorded a masked body depth draw without the matching color attribution. The lab now uses the existing Laison packet replay tracking with command-tail comparisons and expiry. The actual map identity and map-specific registry checks remain separate. The first right-arm run lost 46 lab ticks across a blast. Previously the player had to stay within two units of floor height even after entry. Once a valid actor is present, the same room bounds now allow the player to rise less than 80 units above the floor. The original entry and generation checks remain. No corpse is teleported.

## Evidence interpretation

A GAMEPLAY-DEATH record establishes selection only. Require the same handle in NATIVE-PHYSICS and REPLACED, a pass 4 substitution in phase3f-draw.log, and the matching C-PACKET in stock-corpse-pose.log. A packet count of 92 and diff of zero compares the evaluated palette at submission. It does not imply a frozen pose throughout death. A pass 5 record alone cannot prove visible color output. The GPU release observed on disable is distinct from individual entity retirement.

## Final lab results

SP SHA-256 0C92BA4E474554167DABAE2CB2EA535C45442DAB9FAC790674599495D619E445. Run check.py in the private work/phase4c2 directory to compare the five recorded runs to the Phase 4A manifest, approved index and appended vertex data, and native submissions. The validator uses Python assertions. Do not use Python optimization mode.

| Session | Full handle | Tree | Death tick | Color tick | LOD2 replacement indices |
| --- | --- | --- | ---: | ---: | --- |
| headfinal | 00004210 | B5DB6400 | 6739 | 7236 | 9258 to 2172, 360 and 1092 suppressed |
| leftarmfinal | 00004215 | B5DCA360 | 6806 | 7241 | 10104 to 9150, 9258 to 7995 |
| rightarmfinal | 00004213 | B5DC6D10 | 6782 | 7209 | 10104 to 9234, 9258 to 8349, 354 suppressed |
| leftlegfinal | 00004210 | B5DB7020 | 6745 | 7280 | 10104 to 8628 |
| rightleg | 0000421C | B5DE9730 | 6795 | 7252 | 10104 to 8706 |

Each row is a fresh process. Identical numeric handles across runs denote different actors. Each had one qualifying lethal event, a native physics component with simulation, a type-13 corpse with the original tree and matching owner, and an exact 92-matrix submission comparison. Only the target handle received substitutions. All five returned visually to stock after off and logged GPU release without a pose stop. The native camera moved between some captures. The head case retained a separate dropped helmet already visible before selection. Substitution occurs after stabilization and is visibly delayed. No claim of instantaneous transition.

All three LODs were verified in each payload. The room produced LOD2 color and some LOD4 secondary draws. LOD3 and distant color rendering for all five are unverified. No matched neighbor visual test or direct individual allocation release test. Normal window close succeeded. Timed floor marks faded and expired. Permanent marks remained on the floor after disabling geometry. The marks were centered on the initial impact and often outside the camera view after physics moved the actor. No new blood effects were introduced.

Both SP and MP linked using prepared objects. SP rebuilt the private gameplay translation unit. MP was a link check only. The first MP link reused the earlier private output directory. Both relative and absolute output paths are now redirected. Restoring the two original executable timestamp fields recovered the exact previous MP SHA-256 6AFFA0BCBC133A9B82BAFF59E5385B6477EBCFE9C913C1BDC862E4A1DEFB4E4E. The private debug symbols were regenerated and their original byte identity is unverified. The earlier SP executable still matched its recorded hash. All 18 existing executable regression checks and four Python checks passed twice.

## Campaign check

The existing Phase 4C launcher was copied alongside the new executable as laison.py. Running it with laison --mode gameplay --seconds 230 used the private Laison package without the station or region selector. Handle 00008171 selected right leg at tick 7125 from cause 4 and had an owned component 82601630 and simulation 826420F0. The camera remained by the river. No replacement submission was recorded. Campaign rendering remains unverified. The game acknowledged off at 18264 and accepted gameplay again at 21732. A native map restart returned the view to the bridge, created fresh permanent decals and completed with process exit 0. This was not an active replacement retirement test.

Run probe.py only for a separate diagnostic build. Relink from the same build folder with ../../phase4c2probe/relink.cmd. Its additional logging reads registered campaign definitions at station entry without changing inventory. The rifle trial did not produce a lethal event. The session named shotgun queued the native give command, but the name of a trial is not evidence that the game equipped a particular item.

The classifier trace in the separate names run recorded index 5 as m1garand with shotgun=0 and index 15 as shotgun with shotgun=1. The lethal event on 0000821E at 5228 used index 5, means 2, and stayed stock. A second native inventory-switch trial ended with the actor alive. No lethal index-15 event was observed. Shotgun activation and its ragdoll response remain unverified. The native death dispatch is the only request path used. The feature cannot initiate a second request if the engine does not create a simulation.

Keep this milestone private. No general gameplay approval, full visual LOD coverage or publication is implied.
