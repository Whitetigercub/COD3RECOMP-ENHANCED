# BRUTAL COD3 Phase 3A experimental prototype

Phase 3A branches from the technically validated `ed29f6a` checkpoint. The controlled Phase 2F preview and its limits are in [the Phase 2F review](BRUTAL-COD3-PHASE-2F.md). Live visual acceptance is pending.

## Private development build

The experiment is in the existing private Chambois diagnostics build. It has no production menu entry or normal-release integration. Retain the existing Phase 2F harness prerequisites, including `work/phase2e-frames`, `work/corpse-pose-trace`, the older diagnostic objects and the locally built Enhanced checkout. Copy `build_corpse.py`, `registration.inc`, `matrix_writer.inc`, `bind_corpse.inc` and `phase3a.inc` from `tools/brutal_cod3` into a fresh private `work/phase3a` folder. Build with `python -B work/phase3a/build_corpse.py --reuse`.

The replacement uses the already reviewed Phase 2F.2 archive. Its SHA-256 is `78ade44f28f4d88216ce1fd1d554947cc46a77dff4c33c071645149a4af1faaa`. Stage it only in a private game root. The untouched stock archive SHA-256 is `857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706`. Keep both archives and all native derivatives outside Git. The register, archive and animation code are unchanged.

## Debug controls

Set `COD3_PHASE3A_DEBUG=1` for the private executable. Replacement starts off. Write one command to `phase3a-control.txt` in the game's working directory and increment the positive decimal sequence number for each command. The first field is the sequence number. Entity handles in `inspect` are hexadecimal and include the full generation value.

| Example | Behavior |
|---|---|
| `1 status` | Logs the experimental state, pending and modified counts, model variants of modified corpses, and encountered unsupported Panzergrenadier resource pairs. |
| `2 on` | Allows new eligible mature-corpse replacements. |
| `3 inspect 00004216` | Logs the current slots and eligibility state for that full handle. Use a handle from the current run. |
| `4 off` | Stops new replacements. Existing modified corpses remain with native ownership until normal cleanup. |

The control and native draw summaries are written to `phase3a.log`. The detailed matrix comparisons are written to `stock-corpse-pose.log`. The private renderer requests PNGs when it completes a newly observed damaged body LOD. Confirm visibility in the PNG before treating it as visual evidence.

## Replacement constraints

- Solo Chambois only. The supported stock body family comprises four resource descriptors sharing the reviewed Panzergrenadier body. The original companion must be head 1.
- Native death and a recent native stock body color draw are required. The observer waits at least 120 game-loop ticks from first eligible observation and requires six matching pose intervals sampled four ticks apart. This introduces an intentional visible delay if the corpse remains on screen. The actual elapsed time depends on game-loop cadence, visibility and pose evaluation.
- The Phase 2F binder independently resolves the six damaged draw resources and uses the native setter for body and head before a single native refresh. It retains the original tree, pose ownership, other slots and attachments. It checks other actors' slot sets across each bind, including any previously modified corpses.
- A corpse can bind once per full handle, while other eligible corpses can bind independently. An unsafe ownership, compatibility or evaluated-pose failure stops further attempts for the session. Missing aliases on the untouched stock archive preserve the stock slots.
- The development tool leaves the blood renderer, spawn, damage, death and cleanup paths as they were. There is no living-character replacement or support for other campaign levels.

## Native review results

The default-off replay rendered both stock parts at LOD2–4 without a bind. Two enabled replays rendered both damaged parts at all three LODs, including a native LOD4-to-LOD3 change on the same corpse. Two modified corpses coexisted within one game session. Four unique full handles bound across the two replays. The other actor slot sets, the retained animation trees and original equipment passed the per-bind checks. Native mission restart freed one modified corpse's tree and retired its handle. Native cleanup also freed and retired the later traversal corpse. The stock-archive fallback reached preflight, reported that the aliases were unavailable and kept the original model slots.

Three binds preserved all 92 matrices in their first captured native color draw. The fourth, `000080E7`, had passed the 436-tick maturity observation and six stable comparisons. Every finite transform then changed on refresh, the first color draw and the next tick. The safety stop prevented new binds. The failing corpse continued through native cleanup. Its visible transition and later matrix recovery remain unverified. This finding limits the prototype to opt-in testing and blocks live visual acceptance. The offline preview still establishes the geometry and visible alignment for its fixed pose.

All 22 repository regression checks passed. The disabled permanent and enabled timed replays both recorded bullet impacts, static-world decals and new blood after mission restart. Eight-second decals expired, and the permanent runs logged zero lifetime expirations. The traversal also recorded 152 bullet impacts and 2,674 permanent decal creations with the experiment enabled. All four private staging roots were restored to the original archive and hash-checked. No game assets, captures or raw logs are stored in Git.
