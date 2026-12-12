# BRUTAL COD3 Phase 2F private prototype

The archive builder and observer use locally owned Chambois files. Keep the candidate archive, extracted meshes, diagnostic builds, screenshots, saves and runtime logs in the private diagnostic workspace.

## Resource preparation

Run `register_variants.py STOCK_CHAR_COD PHASE_2D_CHAR_COD PRIVATE_OUTPUT_COD` using Python 3.11 or later. It finds the repository's `tools/kapf` by default. Supply `--kapf-tools` if the builder runs from a private workspace copy.

The stock and Phase 2D SHA-256 values are pinned. The builder makes six separately named MESH resources and six MESHFILE bundles. The four body descriptors share those three body variants. Each descriptor preserves its own flags. A separate head-1 descriptor addresses the three matching companion variants. IIBS, XMB, XMPI and the archive directory receive the new entries. XMPI aliases share the original bind arrays. All existing model IDs remain present.

| LOD | Body bundle | Head and hands bundle |
|---|---|---|
| 2 | `brutal_pnz_b2` | `brutal_pnz_h2` |
| 3 | `brutal_pnz_b3` | `brutal_pnz_h3` |
| 4 | `brutal_pnz_b4` | `brutal_pnz_h4` |

APKF block 9 has capacity for complete stock relocation groups displaced by the extra meshes. Their names, GPU bytes, CPU payloads, imports and fix-up targets are checked from the rebuilt block. Cloned meshes use the Phase 2D payloads and still point to the corresponding stock skeleton and material records. All original bank limits and the ten-block count stay in effect.

## Private observer

`registration.inc` runs the native name lookup and records all three nested LOD records and compatibility keys. `bind_corpse.inc` implements the private debug request. The regular Enhanced build has no integration point for either snippet.

For the local campaign harness, copy the observer files and `build_corpse.py` into the private `work/phase2f` folder. The latter extends the existing `work/phase2e-frames` and `work/corpse-pose-trace` diagnostics and links against the local Enhanced build. The prior diagnostics and their build products are prerequisites. Run `python -B work/phase2f/build_corpse.py --reuse` from the private diagnostic workspace.

The registration observer is enabled with `COD3_PHASE2F_REGISTER=1`. Binding also requires `COD3_PHASE2F_BIND=1` and a request in the isolated process's working directory. Write `1 00004216` to `phase2f-bind.txt` to request an exact full hexadecimal handle, using the handle from the current run. `1 corpse` selects a nearby eligible corpse. `1 next` watches a nearby eligible living actor and waits for its ordinary native death. Increment the decimal request number for a new request.

The debug observer checks identity, stock slots, death state, evaluated pose and recent intact color submission. It resolves both aliases and checks their three native compatibility records before calling the native setter on body slot 0 and companion slot 2. Both selections precede one composite refresh on the game thread. The observer reads the evaluated pose and animation tree. It issues no pose writes. If the setter rejects either alias, the observer tries to restore both stock slots before refreshing. If ownership becomes invalid, it stops further requests. If ownership is still valid and the rebuilt composition fails validation, it attempts a native stock restore.

The trace records intact and damaged color packets by full handle and requested LOD, if the renderer submits the selected actor. A packet-correlated screenshot and its camera fallback have distinct filenames. Treat fallback captures as camera evidence. The native pass requires matching entity, palette and color-packet evidence. A successful setter return alone cannot establish visual continuity.

## Runtime review

The private registration replay resolved separate body and head-1 descriptor names and their six nested LOD records. In two separate trials, the original animation tree remained owned by the selected handle after the two-slot bind, then freed at cleanup. One trial matched all 92 evaluated matrices through tick +120. The other differed at indices 58–91 on the next four sampled ticks and retired before a later result. Neither emitted a verified selected-corpse damaged color packet.

Stock body surfaces disappeared when the generated archive was loaded with binding disabled. Preserving numeric IIBS identities and untouched KAPF bank metadata did not clear the defect. Running `--probe-packing-only` retained the original IIBS, XMB and XMPI payloads and still reproduced the missing stock draw. A fresh replay of the original archive produced intact native stock body draws at all three LODs. This puts the blocker on the packed resource or loading path. The exact native failure remains open. The archive is a private research candidate and fails the runtime isolation gate.

All 22 existing repository checks passed. The private playtest copies were restored, booted with stock files and hash-checked. No visual pass or later gameplay work was approved at this checkpoint.

## Phase 2F.1 archive integrity

The Phase 2F archive dispatched the same MAT payload through both the stock and damaged MLTI lists. Native MAT initialization reads the shader name at offset `+4` and then stores the resolved shader there. Dispatching the same payload again replaced a working stock shader with the fallback. The repaired builder clones the seven MAT records for aliases and retains their stock shader and texture imports. It retains the original SKEL records. Chambois's SKEL handler does not write these payloads, and they have no tail imports.

Run `python tools/brutal_cod3/validate_archive_integrity.py STOCK_CHAR_COD CANDIDATE_COD --allow-duplicate SKEL --min-new-per-category 6` to check MLTI member identity and IIBS order. For the end-to-end catalog check, also pass `--stock-catalog STOCK_LOG --candidate-catalog CANDIDATE_LOG`. A catalog row contains the category number, numeric index, resource address in hexadecimal and the resource name. Category 2 is MESHFILE and category 3 is MESH.

With dynamic replacement disabled, the repaired candidate restored stock body color draws at LOD2, LOD3 and LOD4. The live catalog retained all 64 stock MESHFILE bindings and the same 72 of 90 stock MESH bindings, alongside six new bindings of each category. All 82 distinct stock MAT labels had the same observed shader setup as on the original archive. The timed blood replay produced 756 static-world decals and 421 observed lifetime removals. Dynamic corpse replacement remains a separate review phase.

## Phase 2F.2 native replacement

The XMPI loader resolves MESH names from the table at `+36` into the native draw table at `+44`. The earlier alias shared those tables with stock and selected the original geometry after a successful slot setter. Each alias now has private render tables pointing to its already validated MESH. Alias mesh bundles dispatch in the archive's mesh pass, before XMPI initialization. The stock bind arrays and native animation checks remain in use. The debug observer verifies the six distinct native MESH selections before it calls either setter.

The original 34-matrix pattern was reproduced while a corpse still referenced its stock body and companion. A native color draw after the corrected bind used the damaged body and companion together. Its 92-matrix palette matched the complete pre-bind snapshot byte for byte. The same corpse subsequently submitted the damaged meshes at LOD2, LOD3 and LOD4, then released its original tree and retired its handle after native mission restart.
