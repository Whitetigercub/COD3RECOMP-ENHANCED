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

## Known limitations

- **Lone-player deathmatch:** with zero bots the view switches to the fixed
  letterboxed intermission camera ~26 s after GO while the player record
  keeps moving (verify-v2..v4 logs, screenshots identical while `where`
  moved). Use bots (the verify script uses 4) for a following first-person
  view in scripted runs.
- **Unstick aid:** holding into a wall for over 2 s trips the host's
  existing unstick aid, which teleports the player back a few seconds.
  Brief wall contact (the collision stop itself) is fine.
- **Single spawn point:** every spawn is the same point/angles, so bots
  stack there and can push the player slightly at match start.
- **Open top:** there is no ceiling; the sky is visible over the
  128-unit-high walls.
- **Scripted-run artifacts:** late verify screenshots can go black while
  bots fight with smoke in the tiny room (verify-v6; host record stayed
  alive at health 100). Movement/collision evidence is in the `where` log.
- The generated game directory is private by construction (hardlinks to
  your own disc dump plus generated zones). Only these scripts are
  committed; keep generated archives, sessions and screenshots out of git.

## Regressions

All 22 existing checks pass on this branch (2026-12-14): the 18 C++ tests
in `tests/` rebuilt and run, plus `g43_selection_test.py`,
`player_storage_patch_test.py`, `server_client_scan_patch_test.py` and
`session_player_patch_test.py`. No `CoD3Host`/`CoD3RecompLib` source differs
from `main` on this branch.
