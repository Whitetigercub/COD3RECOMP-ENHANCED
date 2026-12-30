# BRUTAL COD3 V0.1.2

Multi-corpse dismemberment: up to eight simultaneous dismembered corpses, with per-corpse failure isolation and shared geometry caching. Everything since V0.1.1. No new campaign support: the same **12 experimental asset profiles** as V0.1.1. No game files are included: you need your own copy of Call of Duty 3. Per-mission support remains as documented in the README (BRUTAL COD3 V0.1.1 table, with corrections below).

---

## Multiple simultaneous corpses

- Up to **eight** qualifying corpses can be dismembered at the same time, each with its own selection epoch.
- When all eight slots are taken, additional qualifying corpses simply stay stock. Existing selections are never evicted to make room.
- Dismemberment is still off by default. **F11 → Gameplay → Blood & Gore.**

**Compatibility (unchanged from V0.1.1):**

- 12 supported experimental asset profiles: chambois, laison, blkbrn, falaise, stbert, crssrds, mace2, island, fuelplnt, nightd, forest, hostage.
- Mayenne remains excluded, Saint-Lô remains excluded, and the Hostage! officer variant remains excluded. Mixed-outfit payloads remain out of scope.
- Your original stock archives are never modified. Experimental assets are generated into a versioned cache next to the game (`cache/brutal-v011-7`) and activated only when their hashes match the expected payloads; otherwise the game falls back to stock.

*(The README's V0.1.1 table listed Mayenne Bridge as supported; there is no Mayenne profile in the shipped code, so Mayenne is excluded in V0.1.2. The README has been corrected.)*

## Failure isolation

- If one corpse fails validation (bad capture, pose divergence, unsupported draw, geometry upload failure, and so on), **only that corpse** is revoked and blocked for the rest of the mission. The failure is logged with handle, epoch, region, reason, and context (`CORPSE-FAILED`), and its tracking state is cleaned up (`CORPSE-CLEANUP`).
- Other selected corpses keep rendering. A shared geometry cache is not retired while another selected corpse still uses it.
- Stale or revoked captures fall back to stock silently; they never resurrect a failed corpse or affect others.
- Genuinely shared failures (device removed, renderer unavailable/start failure, completion-query failure on a live device) still take the distinct global safety stop: all selections are revoked and dismemberment stops for the mission (`SAFETY-STOP`), while deferred GPU retirement is preserved.

## Geometry caches and GPU retirement

- Replacement geometry is cached per **campaign + region** and shared between corpses in the same campaign/region.
- Retired caches are released only after their GPU completion query reports done. Resources are never released early; a failed query on a live device keeps the cache deferred indefinitely.
- Shutdown drains eligible caches within a bounded 500 ms budget (`DrainCorpseGeometryForExit`); on timeout the resources are left deferred rather than force-released.

## Diagnostics and QA

- Draw-log events now record handle, epoch, region, campaign, and index counts, including `CORPSE-RENDER-VALIDATED`, `CORPSE-DRAW-SUBMITTED`, and deduped `CORPSE-RENDER-FALLBACK` records.
- `scripts/phase25_qa.py` is the repeatable runtime QA runner: scripted map/fallback runs, event-driven two-corpse screenshot capture with manifests, `--approach`, `--clean-exit` (real `WM_CLOSE` shutdown), and a drain-test mode.
- Regression coverage expanded to 23 checks, including deterministic multi-corpse selection, per-corpse failure isolation, shared-cache lifetime, and exit-drain cases A–F over the production retirement/drain code.

### Verified results

- Regression suite: **23/23 PASS**
- Host build: **successful** (`scripts/recompile.ps1 -BuildHost`, exit 0)
- Python QA scripts: **syntax validation successful**
- Real-process evidence: two simultaneous corpse selections with distinct handles/epochs observed; replacement geometry validated and submitted for both; deferred retirement and completion-gated release observed during gameplay; clean exits (code 0) in observed runs
- Scripted active and fallback QA passed across all 12 supported maps (Phase 2.4); stock archive hashes unchanged

### Known unverified behavior

- **Pixel-level visual correctness is not verified.** Draw submission is proven; that substituted geometry appears correctly on screen at corpse distance is not.
- **Live independent despawn isolation is not verified** (one corpse tree-freed while another keeps submitting). Deterministic unit coverage passes.
- **Live pending-cache GPU drain during `WM_CLOSE` is not verified.** Drain logic is covered by deterministic tests over the production code with simulated query outcomes; that is not live GPU evidence.

These are evidence gaps, not demonstrated defects. Nothing above should be read as claiming visual proof from logs or live shutdown verification from mocked queries.

---

*Source baseline: `main` @ `eb9757798fa30766b8d6966e6750c25d09898d35` plus the uncommitted V0.1.2 changes. See the packaged manifest for the exact release-file list.*
