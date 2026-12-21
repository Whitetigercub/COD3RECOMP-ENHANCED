# Phase 4C.1 private native actor station

Based on 94a2af1. The published b102919 room, display stations and map builder remain unchanged. The private overlay uses the existing V4 room and a separate Chambois character package. Use only in the prepared local workspace. The original source archives and hardlinked room inputs must remain immutable.

## Reproduce

Copy this directory into work/phase4c1 beside the prepared Phase 4C translation unit, Phase 4B payloads and private compatibility installation. Run from the workspace root with Python 3.11+ and the existing Visual Studio and LLVM toolchains.

~~~powershell
python -B work/phase4c1/prepare.py
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase4c1/relink.cmd
Pop-Location
python -B work/phase4c1/run.py stage --stage
python -B work/phase4c1/run.py trial01 --timed --pad '5:start 8:a 48:rt/2 53:rs 59:ly-/1.5 61:ry-38/0.4'
~~~

Use a fresh session name per launch. The runner explicitly enables gameplay mode and the lab, isolates saves and configuration, requests timed screenshots and requests window close after 75 seconds. Omit --timed for permanent decals. The executable alone defaults off. Staging requires the approved private alias char.cod (78ade44f...1faaa) and V4 zn01.cod (5679f296...6f763). No game data is distributed here.

## Behavior and evidence

The station selects a supported live campaign actor with its original tree and attachments and invokes the native teleport builtin 824B7C70. It does not construct an actor or edit health. Only that handle can enter gameplay selection in the lab. After native death processing, a missing owned physics component or simulation pointer cancels the queued choice. This checks the engine response and does not independently force ragdoll activation. The existing mature visible corpse and pose checks remain in force.

In the first run, handle 00004214 had health 100, type 11 and tree B5DCC180. At tick 6516 explosion means 4 selected left leg. Component 82601630 owned the victim and referenced simulation 82644290. The actor moved under physics and converted to type 13 with the same handle and tree. Its last observed LOD2 color submission at 6613 still used stock geometry. The body landed behind the camera at (-511,-4141.4,486.3). Selection alone does not demonstrate substitution.

Two subsequent placements showed campaign navigation could take a living actor through the elevated floor. The revised station uses bounded native repositioning on drift for that generation only while health stays positive. Reset requires a fresh process. Equipment stays native and can vary across launches.

## Regression scope

All 18 existing executable tests and four Python checks passed on rerun. The hitmarker color assertion initially failed once and passed with the same binary. SP was privately compiled and linked. MP linked using existing objects including the Jolly object missing from the prior response file. No MP gameplay claim. The first run logged eight-second world decals and lifetime removals. The back run logged zero-expiry world decals without decal lifetime removal during observation.

## Revised build

SP SHA-256 2C52858872501E4A16E0BBF1C7FB84A4939364487FCD57AAB39C235707E7446F. The hold session used input "5:start 8:a 53:rs 59:ly-/1.5 61:ry-38/0.4" in permanent mode. Actor 00004212, tree B5DC0B30, started at 100 health. At tick 6600 means 4 selected right leg, component 826010C0 referenced simulation 826485D0. The corpse retained its original tree and settled at (-509,-4098.9,486.4). Selection passed at tick 7284 after 348 observed ticks. At 7285 the color packet recorded owner 00004212, count 92, diff 0. phase3f-draw.log confirms pass 4 LOD2 10104 -> 8706 indices and pass 5 LOD4 918 -> 804. GPU retirement and release were logged at shutdown. These measurements establish a real draw after stabilization, not first-frame continuity or visible LOD transitions. The foreground partly obscured the result.

The angle session used "5:start 8:a 53:rs 59:ly-/1.5 61:ry-38/0.85 62:lx-/0.32" and timed decals. Handle 00004210 retained tree B5DB9D00. Tick 6703 reported component 826005E0 and simulation 8264A770. Tick 7284 again submitted right leg in the LOD2 color pass, count 92 diff 0. Writing "2 off" to phase3a-control.txt was acknowledged at tick 7524, safetyStop=0. GPU release was logged. The orientation made the far leg difficult to inspect. Disable acknowledgement alone cannot establish visual restoration. The runner now samples the last seconds more frequently.

The private runner includes god mode for the player, never the selected actor. The explosion is ordinary game input. Neither the selected region nor the animation is forced. The existing shotgun definition filter and ordinary bullet exclusion are unchanged. Live shotgun and ordinary lethal control tests, all five visual variants, LOD3 and visible transitions, exact outfit repeatability, individual retirement and restart within a running process remain unverified. No Laison confirmation until the controlled checks pass.


The closeup session used permanent mode and "5:start 8:a 53:rs 59:ly-/1.12 60:ry-38/1.6". Handle 00004213, tree B5DC99D0, means 4 at 6609, simulation 82644290. Left leg passed at 7116 after 212 observed ticks. Pass 4 LOD2 changed 10104 to 8628 and pass 5 LOD4 changed 918 to 804. The side view shows one leg clearly. Control off at 8040 had safetyStop=0. At 8400 the same handle and tree still submitted a stock source packet with 92 matrices and diff=0. This source packet is upstream of substitution. The final screenshots do not unambiguously show restoration. GPU release and clean window close confirmed. The closeup log recorded 72 placement calls including initial placement. Native repositioning kept this moving actor available until death but can cause visible movement corrections. Keep the experiment disabled by default and withhold approval.
