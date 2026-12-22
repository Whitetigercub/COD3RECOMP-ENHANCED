# Enhanced Test Lab V1 — native graybox room

A playable graybox test room running inside COD3's native engine: a private
copy of the Rouen multiplayer map whose world geometry and collision are
replaced with five boxes built by the repository's existing native tools
(`tools/kapf`, `tools/cod2import`, `tools/carentan`). No engine code changes;
normal campaign, the blood renderer and the experimental character renderer
are untouched, and the original game files are never modified in place.

## The room

From `build_lab.py` (`BOXES`):

- Floor: `(-400,-400,0)..(400,400,32)` — walk surface at z=32.
- Four walls, 16 units thick, z=32..160, around the 800x800 interior.
- All `spawn_*`/`info_player_start` entities relocated to `(0,-180,36)`,
  facing yaw 90 (north, toward the far wall); `script_model`/`script_origin`
  entities moved far away; zone instances disabled; one BSP cell.
- Plain gray material (`labgray`) with a flat normal/specular pair, lit and
  shadowed by the native Rouen sun/sky.

## Build (private output only)

```bat
python tools\testlab\build_lab.py --tools tools --game <your extracted game> --output <new private dir>
```

The output directory must not exist yet and must be separate from `--game`.
Everything except `mp/rouen/{rouen,zn01,zn02,zn03}.cod` is hardlinked from
your game; those four files are generated. The generated directory contains
proprietary game assets — never commit it. Rebuilding from the same source
game is deterministic (the 2026-12-14 rebuild was byte-identical to the
first build: rouen.cod, zn01.cod, zn02.cod, zn03.cod hashes matched).

## Launch (interactive)

```bat
python tools\testlab\launch_lab.py --runtime <dir with CoD3MP.exe, the ffmpeg dlls and CoD3Recomp.ini> --game <private dir> --session <fresh session dir>
```

This copies the runtime into a fresh session folder (settings, saves and
screenshots stay there) and starts the normal game. Pick multiplayer, the
Rouen map (the graybox), and a side at side selection; you spawn at
`(0,-180)` facing the north wall. Quit/relaunch with a fresh session dir to
reset; in-game `map_restart` from the console also reloads the room.

## Verify (scripted)

```bat
python tools\testlab\launch_lab.py --runtime <runtime> --game <private dir> --session <fresh session dir> --verify
```

Uses the native big-test loader (`devmap rouen`, deathmatch, 4 bots), a
scripted side pick timed from the log timeline (devmap at ~20 s, menu up by
~30 s — the big test's own A taps are lost while `COD3_PAD` holds exist, so
the script presses A repeatedly from 30 s), then short movement legs
(forward/back/strafe) with `where` logging, screenshots in
`<session>\screenshots`, and a `map_restart` near the end. Expected log
evidence: `host health 100`, floor at z≈32.1, legs at ~200 u/s stopping at
the walls (coordinate ±368.9 = wall face 384 minus player radius), prematch
GO again after the restart, 60 fps throughout.

2026-12-14 evidence (sessions kept outside the repo): verify-v2 (forward
leg into the north wall at y=368.9, south-wall stop at y=-368.9), verify-v4
(strafe into the east wall at x=368.9), verify-v6 (4 bots; first-person
shots at spawn and mid-room follow the player, bots rejoin after
`map_restart`). Screenshots show the native-lit gray walls/floor and the
viewmodel; shadow evidence: face-dependent wall/floor shading, the sun
highlight on a bot's helmet in verify-v6's spawn shot, and the soldier
shadow on the wall behind the side-selection menu.

## V2 character station

The War spawn pools are now separate: `spawn_war_allies` at `(0,-260,36)`
facing north, `spawn_war_axis` at `(0,220,36)` facing south (270°); every
other pool keeps the V1 point. The station character(s) are native MP bots
held by the existing pose system (`bot_pose`, bots.cpp 0.5.206): still, not
firing, native idle animation, placed in a row in front of the host at a
fixed distance and facing. `launch_lab.py` writes a one-line `bot_kits.txt`
(rifleman, 0 frags/smokes) into each session so every station bot has the
same class look and throws no grenades.

Developer controls (interactive console with `~`, or scripted with
`COD3_CMD`; no new UI):

- `bot_add <n>` — add bots (assignment observed: both station bots join the
  host's team first, identical riflemen; prematch rebalance after
  `map_restart` can move one to the other side).
- `bot_pose <guns comma-separated> <distance 40..600> <facing>` — hold the
  bots still in front of you, each given the next gun in the list and
  respawned with it (e.g. `bot_pose m1garand,kar98 150 0`). Distance gives
  close/medium/distant inspection (native LOD selection by distance);
  facing turns the character relative to you (the pose-test steps use
  90 = right side, 0 = front, −90 = left side; our captures show rear,
  side-profile and front views across the step sequence).
- `bot_pose off` — release the bots. `bot_pose_test [distance]` — the
  built-in two-bot gun/facing screenshot sequence.
- `cg_drawgun 0`, `cg_draw2D 0` — hide viewmodel/HUD for clean captures.
  `where` — log player position. `god`, `noclip`, `notarget` — devmap
  cheats. `map_restart` — reset (pose state persists, so the station is
  re-posed after the reload).
- Identification: the log prints per-bot loadout (slot, side, kit), pose
  weapon assignment (`bots: pose: slot N given <gun> … to hold weapon W`)
  and bot record dumps (position, health, state) at each screenshot;
  `world_models.txt` in the session records gun fits.

`--verify` now drives this station in War mode: Down+A side pick, two
`bot_add` bots, then `bot_pose` steps at distances 150/100/250 and facings
0/90/−90/180 with screenshots ≥7 s after each command (every `bot_pose`
respawns the bots at their side pools, so short settles put respawn
smoke/push on camera), a walk leg, and `map_restart` with pose still on.

2026-12-14 station evidence (verify-station4): player Allies at the south
pool, stationary at `(30,-260)` during inspection, two rifleman bots held
at exact pose distances (record dumps constant, velocity 0), screenshots
showing rear, side-profile (close) and front views of the pair with native
materials/lighting; walk leg at ~213 u/s after pose steps; health 100
through the restart prematch GO. verify-station3 (player Axis from the
north pool) shows the German pair from the other side.

## Make Soldiers More Jolly (custom Santa hats) — final verification

The optional F11 **Make Soldiers More Jolly** feature (off by default,
`jolly_soldiers` in the ini) swaps genuine Blender-authored Santa-hat
geometry onto US-private and Wehrmacht MP helmets at LOD2/3/4; see
`tools/jolly/README.md` for the conversion pipeline. Station evidence
(2026-12-14): verify-jolly5 (approved US LOD2 appearance: red crown,
white brim/pom-pom, forward droop, eyes clear), verify-jolly7-final
(all 20 meshes swapped with readback, live OFF at 98s / ON at 110s via
`COD3_JOLLY_FLIP_AT`, map restart at 130s with pose persistence, far
poses hatted), verify-jolly8-far (poses to 2000u; the game stayed on
LOD2/LOD3 there, so LOD4 is readback-verified rather than pictured),
verify-jolly9-war (roaming War bots, hats in motion incl. a Wehrmacht
soldier), verify-jolly6-off (stock helmets untouched, same 60 fps).
All 22 repository regression checks pass (also against the feature
branch's own sources). MP-only by construction (the swap code is
`#ifdef COD3_MP`, and the checkbox is hidden in the SP executable); SP
is unaffected — see the campaign assessment in `tools/jolly/README.md`.
Actual F11 menu clicking was verified manually in manual-launch-1
(2026-12-14): F11 → Multiplayer → *Make Soldiers More Jolly* checked
shows Santa hats, unchecked restores stock helmets (user screenshots;
session log shows multiple live apply/restore cycles and the ini flip
persisted by Apply). Automated F11 posting had been stopped per
direction after repeated load-stall coincidences
(verify-jolly10/12/14/16/17/18); the live toggle path is also verified
via `COD3_JOLLY_FLIP_AT` (verify-jolly7).

## Campaign compatibility (MP bots vs campaign NPCs): PARTIAL pipeline, INCOMPATIBLE as BRUTAL validation

Shared (confirmed): archive/container formats and skeleton assets —
`mp/global.cod` and `sp/global.cod` both carry `soldier.xeskel`,
`soldier_ng.xeskel`, `viewmodel_hands.xeskel`; the same kapf readers parse
MP and SP archives, SP bodies use the same skinned triangle-list layout
(60-byte declaration, palette skinning; `tools/brutal_cod3`), and both
binaries render through the same host Xenos→HLSL/D3D11 backend built from
the same `CoD3Host` sources, including color/depth/shadow passes. MP bot
rigs log 92/96 bones; the SP Panzergrenadier body rig is 92 bones.
Pose-filling and LOD-by-distance mechanisms exist on both sides (native
LOD2–4, with a live LOD4→LOD3 switch, observed in the SP Phase 3A work).

Divergent: separate guest binaries (SP `CoD3.exe` vs MP `CoD3MP.exe`, with
mapped-but-distinct functions); different asset sets and binding paths —
MP bots are session clients bound to side/class soldier assets from the MP
archives via the kit callback, animated by the MP client path, while
campaign characters are per-character bodies/skeletons/materials in SP
level character archives (`Chambois_characters`: `c_dixon`, `c_pnzgren`,
…, each with its own `skeleton_c_*`) bound as script-driven actors with
body/head/gear slots. Campaign *guns* cross over only through explicit
world-fit transforms (`world_models.txt`); no equivalent character fit
exists.

Consequence: the MP station **cannot reliably validate the BRUTAL COD3
campaign prototype** (SP corpse body/head replacement in solo Chambois,
gated on native death, stock color draws and SP draw-resource binding —
none of which an MP bot exercises). It validates the shared host renderer,
MP LOD/lighting/shadow behavior and gun fit only. Unverified: anim
retargeting between the SP/Mp rigs beyond bone counts, exact per-binary
LOD thresholds, and staging SP bodies into MP archives (not attempted;
treat as out of scope). Simplest campaign-native display: use the existing
SP Phase 2F/3A private Chambois harness as the campaign station (it already
renders stock/damaged SP bodies at LOD2–4 in-engine), complemented by the
offline `tools/brutal_cod3` GLB renders per LOD — not an MP bot.

## SP graybox (Chambois) — checkpoint, intro beat blocks play

`build_lab_sp.py` adapts the MP builder to the Chambois single-player
template with the same native tools: a low-curb graybox room (floor +
32-unit curb) appended in zn01 on the original `info_player_start`
(-904,-4405,-261, floor top at the start height), all zone cells/
collision retained, zone instances disabled, level scene stock. SP
`one_cell` forcing is deliberately not used (it blocks the intro beat;
see status below). `launch_lab_sp.py` follows the proven SP harness pattern
(`CoD3.exe` + `game.path`, `COD3_MAP=chambois,<second>` issuing `spmap`,
`COD3_PAD` menu drive, `COD3_COOP_SHOTS` captures, optional `--seed-saves`
and `--checkpoint` Continue-resume).

Status (2026-12-14, verify-sp1..sp28): the package **loads and renders** in
the native SP engine. Fresh-start builds that force BSP cells
(`scene.one_cell`, as the MP builder does) or disable level-scene
instances stay on the mission title card forever — the Chambois intro
beat never completes (actors sunk/in-room, room at the original start,
`devmap`, all zones retained, low-curb walls, and `introScreen` console
overrides were all tried against that configuration). The shipped
builder therefore leaves the BSP and level instances stock and retains
every zone's cells/collision (room appended in zn01, low curb walls):
fresh `spmap` starts then clear the title like stock (verify-sp22:
gameplay, squad town fight) and the player is free after the opening
beats, with the room's collision appended at the start area. Trade-off:
without `one_cell` the room's own geometry is not the visible surface at
the start (original terrain/cells cover that BSP cell), and script
objectives periodically drag the player back to the squad/town.

Checkpoint path (V3.1): manual pause-menu `SAVE LAST CHECKPOINT` **does**
persist (confirm dialog defaults to Cancel — press Up for OK first;
verify-sp14/15/27/28): the 6,928-byte container changes in its
last-mission fields (7→13) with a fresh mtime, while autosaves alone
write nothing in scripted background runs. Saves at 30 s and at 140 s
produced byte-identical containers (same early checkpoint reference), and
resuming that seed on one-cell builds still title-locked (verify-sp16/
sp20), while resuming the reference profile's Forest checkpoint reached
gameplay with no title stick (verify-sp9). A later Chambois checkpoint
(by normal interactive play past the first autosave trigger, then
pause → SAVE LAST CHECKPOINT → quit) seeded with `--checkpoint` on a
one-cell graybox build is the remaining route to a visible, playable SP
room; it is documented here, not yet demonstrated. The SP character
station is therefore **not implemented**: it sits behind the same
beat/visibility trade-off. MP V1/V2 are unaffected (separate
packages/launchers).

## Known limitations

- **Lone-player deathmatch:** with zero bots the view switches to the fixed
  letterboxed intermission camera ~26 s after GO while the player record
  keeps moving (verify-v2..v4 logs, screenshots identical while `where`
  moved). Use bots (the verify script uses 4) for a following first-person
  view in scripted runs.
- **Unstick aid:** holding into a wall for over 2 s trips the host's
  existing unstick aid, which teleports the player back a few seconds.
  Brief wall contact (the collision stop itself) is fine.
- **Single spawn point (non-War pools):** those pools still share the V1
  point, so bots can stack/push briefly at match start; War pools are
  separate (above) and posed bots are placed by `bot_pose` regardless.
  Side pick by scripted Down+A landed Allies in one run and Axis in
  another — the station works from either pool.
- **Open top:** there is no ceiling; the sky is visible over the
  128-unit-high walls.
- **Scripted-run artifacts:** some verify screenshots are pure-black
  frames (identical 10,648-byte files across runs) or smoke/helmet-at-feet
  frames coinciding with bot respawn batches from `bot_pose` commands and
  prematch/post-restart fades, while the host record stays alive at health
  100 and neighboring captures are clean (verify-v6, verify-station1–4
  logs). Long settles between pose commands avoid most of them; movement/
  collision evidence is in the `where`/bot-record logs regardless.
- The generated game directory is private by construction (hardlinks to
  your own disc dump plus generated zones). Only these scripts are
  committed; keep generated archives, sessions and screenshots out of git.

## Regressions

All 22 existing checks pass on this branch (2026-12-14): the 18 C++ tests
in `tests/` rebuilt and run, plus `g43_selection_test.py`,
`player_storage_patch_test.py`, `server_client_scan_patch_test.py` and
`session_player_patch_test.py`. No `CoD3Host`/`CoD3RecompLib` source differs
from `main` on this branch.
