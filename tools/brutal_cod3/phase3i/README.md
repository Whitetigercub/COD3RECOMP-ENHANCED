# Phase 3I.1 • Private Laison stock observer

Branch feat/brutal-cod3-phase3i, parent 6bf6192. Reviewed cd60c11, ca8fbc3 and a38dd1e. No integration into ordinary builds. Leave Phase 3I.2 and 3I.3 pending review.

## Reproduce privately

Use the preserved Phase 3F staging tree and its original build objects as documented in ../phase3f/README.md. The absolute paths in its response file must still point at that installation. The existing private Phase 3H compatibility installation supplies stock data and the three runtime DLLs. From the directory containing work, in PowerShell, run

```powershell
$tools = "work/COD3RECOMP-ENHANCED/tools/brutal_cod3/phase3i"
python -B "$tools/prepare.py" work
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase3i/compile.cmd
Pop-Location
python -B "$tools/run.py" work new-timed --timed
python -B "$tools/run.py" work new-permanent
python -B "$tools/summarize.py" work/phase3i/new-timed work/phase3i/new-permanent
```

Use a fresh name per session. The launcher checks the stock Laison character archive SHA-256, copies the executable and DLLs, sets private save, configuration and cache paths and uses the existing B route. It schedules god, map_restart at 196 seconds and quit at 261 seconds. It terminates only its own process at 280 seconds if necessary. A quit request alone cannot establish normal teardown. No extra storage-dialog inputs. Outfit, camera and survival vary.

## Observer boundary

prepare.py requires exact template anchors. It produces private copies of the actor and D3D11 sources. COD3_I1_STOCK=laison enables read-only collection. The flag is an operator selection, not a runtime map identity check. The launcher fixes the map, and logs must confirm the mission. This mode does not request aliases, set replacement eligibility or enable the experimental switch. Keep all existing substitution and pose checks. No change to native assets, damage, blood rendering, animation or queue implementation.

Match an exact supported composition, full handle and tree owner, unique part and LOD, source and command mesh. Compare all 92 body matrices bytewise. For the passive armed case allow the documented 96-slot two-part layout with offsets 0 and 92. No equipment slot is treated as a body transform. Revalidate at dispatch. Compare the four-word packet tail at decode and restrict depth reuse to the current present. A tag is local to the decoding thread. Use the existing COD3_DRAWTHREAD=0 option so the audit can follow immediate execution. No threaded-renderer acceptance is implied.

bindings.inc observes indexed color calls after DrawIndexed. It reads back actual shader views and samplers, compares pointers with the command and samples supported mip-zero texture rows without driver padding once per view address. The diagnostic hashes are FNV-based fingerprints. Address reuse, unsupported formats, missing joins and missing hashes cannot establish identity. The material digest includes runtime values. Matching view counts alone cannot resolve named imports. summarize.py joins tick, handle, LOD, role and index count for coverage only. Review raw records for ambiguities.

## Static comparison

Rechecked the Phase 3H six-mesh comparison, including the close head. Ordered geometry, 92-bone rigs, palettes, declarations and material names agree across all eight surfaces. Agent A resolved the previously differing references in the stock archives. GPU payload SHA-256 matches for each pair. The CPU records differ at words 0x10 and 0x14.

| Texture | Chambois / Laison block | Bytes | SHA-256 |
|---|---|---:|---|
| canyon2 | 5 / 10 | 147456 | f9ce495a324c2b51dbfc7c9b2a11c3ceca19ae444de1a78fa2071756c5381b29 |
| c_pnzgren_head1_s | 8 / 11 | 106496 | b5c0e32cb3ca77f9c48019b27cd670f2a560a76e6134d30a251741f0563aaa12 |
| c_generic_headsw_s | 8 / 12 | 32768 | 2bdee842ac77ebe2a2fd782edb4dec9a24833e703be6b1d7f83ed0829f54a20c |

The first switches from imported to local, the others from local to imported. Inspect the 360-index eye surface and the 9258/354-index face surfaces separately. Material parameter ordinals are not shader slots.

## Runtime record

All captures and proprietary data remain in the private work tree. The three session folders are under work/phase3i. For each, consult CoD3.log, stock-corpse-pose.log, i1-bindings.log when present and screenshots. The first two sessions used intermediate builds. These were stock gameplay with a diagnostic executable. No damaged resources were loaded.

- **timed** counted only 92-slot actors. Corpse 000081A1 entered the LOD4 queue. No host match was established. 827 timed decal creations before the restart request and 78 after it all expired by lifetime. The player returned to the bridge. This preliminary observation is superseded by the armed observer.
- **permanent** included armed actors. Tick 12415 attributed LOD3 body and head to living 0000819D, tree B5E11210, model 82827800. Simultaneous LOD4 draws belonged to 000041AF, tree B5E6A670, model 82829300. At tick 12781 the first handle was type 13 with the same model and tree and zero body matrix differences between evaluated storage and the queue. These are individual draw comparisons. They cannot establish temporal continuity. The LOD2 body and three head surfaces of 0000C170 were queued at tick 9779. They did not reach a verified color record in this run.
- In permanent mode the log recorded 1,088 creations before the restart request and 93 after it, expires=0 and no lifetime destruction. The mission returned to the bridge. The counter ultimately reached 1,181. No claim that a mission restart clears all permanent decal data. This session cleared pending packet tags at every presentation boundary. It yielded two matched LOD3 body and two head records, 43 LOD4 body and 45 head records. Each recorded three views and four material parameters.
- **validation** distinguishes a pending, never-decoded packet from already-decoded depth reuse. Pending observations are discarded on address overwrite, packet mismatch or after two presentation boundaries. They convey no substitution rights. A depth replay still requires matching bytes within its original presentation. Tick 4011, handle 00008175, model 82820000, tree and owner B5E13B90 / 00008175, shows a packet decoded one boundary later. The host trace confirms the 1,026-index head. At tick 4053 the 918-index body used VS/PS handles ae/8f with two views instead of the three on a7/83. Both body textures sampled the same mip-zero fingerprints as their counterparts on the earlier build. Format 41 has no content fingerprint in this observer. Shader handles are process-local. Do not equate view count differences with missing assets.

## Validation build acceptance

| Criterion | Result | Evidence |
|---|---|---|
| Passive native draw attribution | PASS for sampled draws | 13,312 color records joined to a unique packet key with matching handle and tree owner and zero body differences. Excluded 48 ambiguous records and two unmatched complete records at the truncated log tail. |
| Six meshes and eight surfaces | PASS | LOD2 body 10104 and head 9258, 354, 360 each contributed 519 records. LOD3 body 2634 and head 1998 each contributed 792. LOD4 body 918 contributed 4,817 and head 1026 contributed 4,835. |
| Actual shader resource and sampler bindings | PASS within recorded commands | No joined view or sampler differed from the prepared draw. 277 joined LOD4 body draws used two views. The rest used three. No fixed count was imposed on the live renderer. |
| Three storage differences | PASS for mip zero | Recomputed BC1 fingerprints from stock tiled, pair-swapped archive bytes. Matched the sampled views below. Full archive GPU data also compared equal. Other resident mip levels remain unverified. |
| Stock gameplay and restart | PASS | Screenshots show the first fighting position and return to the bridge. No host fault or unhandled exception markers. No obvious corruption in the inspected frames. Screenshots are not synchronized to individual packets. |
| Timed and permanent decals | PASS in observed intervals | Validation recorded 1,926 timed creations and 1,926 lifetime expirations, including 71 creations after the restart request. Permanent results above are from the preceding observer revision. |
| Default off and unsupported fallback | PASS by construction for passive stock | No alias registration or substitution requested. No change to production eligibility. Unsupported replacement under an enabled experiment remains unverified. |
| Regression suite | PASS | 18 existing checkpoint native executables plus four current checkout Python tests. All 22 returned zero. See work/phase3i/tests/results.txt. |
| Orderly exit | FAIL | All three acknowledged Com_Quit_f and exceeded 280 seconds. The harness terminated its own processes. The final pose and binding files each end with a partial line. Cause and clean teardown unverified. |
| Threaded rendering, substitution and resource retirement | UNVERIFIED | Outside this stage. No approval for live replacement follows. |

Corpse 00008159 was observed at all three LODs. Tick 11923, presentation counter 6018, tree B5DA1F60 and model 82820200 identify all four LOD2 surfaces. Of the 13,380 logged color packet observations, 13,354 crossed one presentation boundary and 26 crossed none. This is diagnostic timing, not a guarantee of application resource lifetime.

Run `python -B "$tools/textures.py" work work/phase3i/validation/i1-bindings.log` on this private capture. The 64x64 canyon2 cube matched all six face fingerprints on pixel slot 2 of the 360-index draw. The 512x256 specular map matched slot 4 and the 128x128 noise swatch matched slot 5 on both 354 and 9258. These are observed bindings for these shader variants only. The stock Laison chars.cod digest before launch and after testing remained c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f.

**Decision**. Preserve this stock compatibility checkpoint. Keep the existing Chambois substitution gate and the pose fallback unchanged. Resolve the controlled exit failure before accepting the next stage. No merge or Phase 3I.2 work.
