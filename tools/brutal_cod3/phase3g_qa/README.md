# Phase 3G.3 native actor QA

This branch starts at 0389c99. The SP Test Lab b102919 supplies the private
room. The published package, builder and station are separate. Jolly
Soldiers e67c84e, main and the stable release tag are preserved.

## Reproduce the placement trial

Use Python 3.11 on Windows from this repository root. Supply the archived
V4 game directory, a fresh output on the same volume, the preserved
Phase 3G executable, and its support directory containing the DLLs and
configuration. Use a new session directory for each run.

```bat
python -B tools/brutal_cod3/phase3g_qa/stage.py "D:\V4-game" "D:\3g3-pair" --pair panzerschreck
python -B tools/brutal_cod3/phase3g_qa/observe.py --game "D:\3g3-pair" --exe "D:\Phase3G\CoD3.exe" --support "D:\Runtime" --session "D:\3g3-run" --census 14
```

For the rifle trial use a fresh output and `--pair rifle`. For the control
pass the original V4 directory straight to observe.py. The experiment is
off during observation. The launcher creates private saves and a private
cache. It runs the native campaign with normal scripts and queues player
god mode. Inspect CoD3.log and screenshots in the new session. Exit and
launch a fresh session to repeat. Unchanged game files are hardlinked.
Keep the generated game tree, captures and proprietary assets out of Git.

The staging script rewrites the copy of the zone 1 scene. It changes only
the two selected actor origins and angles. Panzerschreck uses existing
exports 252 and 384. Rifle uses exports 247 and 112. Class, spawn threads,
equipment and mission logic are stock. The V4 zone hash is checked before
staging. A repeat of the rifle build produced the same zone SHA-256.

## Results

The command issued at 14 seconds left the preserved executable in the
frontend. Issuing it at 24 seconds loaded Chambois and cleared the intro
in the untouched V4 control and both placement variants. The player
stayed at (-440,-4190,480).

| Case | Native type-11 actors in first census | Actor z range |
|---|---:|---|
| Untouched V4 | 15 | -315 to -206 |
| Panzerschreck positions | 15 | -309 to -152 |
| Rifle positions | 15 | -330 to -202 |

The staged coordinates are at z=484. No live actor in the first census
was at room elevation. Native AI events continued and included a type-11
Panzerschreck actor after the first census. The campaign can create live
actors, but moving these scene origins did not establish a controllable
pair in the room. No path or navigation rejection was inferred from the
positions alone.

The Phase 3G gate requires a supported stock body/head tuple, a real type-13
corpse with the actor pointer cleared and health at or below zero, a valid
owned handle and the expected pose. The animated V4 display cannot meet
that gate. The campaign script library documents a native actor teleport
builtin. The archived QA launcher has no validated way to invoke it on a
selected actor while preserving its lifecycle and maintaining a fixed
pair. No arbitrary memory edits or alternative eligibility path were used.

Controlled model and equipment consistency, death and pose continuity,
ownership, isolation, LODs, restoration and corpse cleanup remain
unverified. Fresh startup and player residency were observed. Restart of
a modified corpse session was not exercised. All 22 repository checks
passed using the 18 existing C++ test binaries and four Python tests.

At the later sample (22 seconds after mission entry), the Panzerschreck
variant had 16 live actors and three type-13 corpses. The corpses were
all at campaign terrain elevation and used heads 4, 2 and 2. They supplied
neither a visible graybox target nor the supported head-1 pairing.
