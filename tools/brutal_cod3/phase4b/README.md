# Phase 4B • Private runtime integration

The branch starts at approved asset checkpoint bb4ea47. The renderer and native lifecycle foundation derive from 1a06b45. The private implementation keeps the original Chambois and Laison checkpoints recoverable.

## Runtime design

The fixture uses the existing private Laison alias installation. The existing native checks still verify the selected model, exact head family, mature corpse pose, full handle, animation tree owner, stock and alias registry records, vertex declaration and packet identity before submission. The region is stamped alongside the selection epoch and checked under the same submission lock. Region and toggle changes revoke selection before allowing another mature candidate. The renderer still keeps synthetic replacement buffers outside the deferred queue and retires them with the existing D3D11 event query.

A package contains only the draw records for its region. Stock rows carry a declaration and identity with no vertex or index payload. Replaced rows contain the approved stock vertex prefix, appended seam vertices and new index list. An empty surface is explicitly marked for suppression. Unchanged surfaces execute normally. Head removal also validates the stock helmet record for the approved helmet-1 attachment at every LOD. It suppresses only that selected corpse's helmet draw. Corpses with other helmets remain stock for the head region. Corpses with extra runtime model parts are ineligible. Torso kit and native poses are left intact.

The existing numbered debug control accepts an explicit region and an optional full handle. Use the existing off command to restore stock. The build starts with substitution disabled.

```text
1 head
2 left-arm 000041A8
3 off
```

The example handle is historical. The replay launcher writes controls into the private session folder. The normal executable uses the existing window-close path. The console quit issue is outside this review.

## Reproduction

Copy the authoring files to work/phase4b in the private workspace. This uses the approved region deltas in work/phase4a/review-assets, the existing work/phase3i3 staging sources and the existing Laison alias game installation. The repository tracks tooling and review notes. Generated binaries, screenshots, payloads, archives and raw logs stay private.

```powershell
python -B work/phase4b/pack.py
python -B work/phase4b/prepare.py
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase4b/compile.cmd
Pop-Location
python -B work/phase4b/run.py new-stock --mode stock --timed
python -B work/phase4b/run.py new-cycle --mode cycle
python -B work/phase4b/run.py new-restart --mode restart --region left-arm
```

Each session uses its own executable copy, DLLs, settings, save profile, screenshots and logs. The launcher checks the Laison alias archive SHA-256 and uses the existing route. The cycle mode pins the first matched handle for a same-character comparison and preserves the existing fallback. The active-close mode requests window close after the first actual substituted color record. Newly generated controls do not override a triggered pose safety stop.

The pre-build [disk audit](Disk-audit.md) found two separate redundant Phase 3H game copies and a duplicate executable with about 7.64 GiB of potential savings. No files were deleted.

## Verification checkpoint

Three bounded private Laison sessions used the same build. The final session held
the first fighting position and made one additional unpinned left-leg request
after the pinned comparison ended. The normal window-close path exited with
code 0 in all three sessions. No pose safety stop or host fault was recorded.

| Criterion | Status | Evidence |
| --- | --- | --- |
| Five variants prepared | PASS | All fifteen region/LOD combinations passed payload checks. The focused WARP test exercised stock, substitution, explicit draw suppression, stale epoch rejection and GPU retirement. |
| Left arm in game | PASS | LOD2 color on `0000C172` at tick 11416 and LOD4 color on `000041AB` at tick 13705. |
| Right arm in game | PASS | LOD2 color on `0000C172` at tick 10840. The isolated 354-index right-hand surface was suppressed. |
| Left leg in game | PASS (draw evidence) | LOD4 color on `00008199` at tick 25492, with 918 stock indices replaced by 804. Overlapping bodies obscure a definitive visual comparison. |
| Right leg and head in game | UNVERIFIED | No qualifying substituted color draw captured. Head requires the exact approved helmet-1 packet. The two arm targets wore helmet variants 3 and 4. |
| LOD3 and visual LOD transitions | UNVERIFIED | LOD2 and LOD4 color packets were observed. Transition continuity and full per-variant visual coverage remain open. |
| Mature corpse pose | PASS (sampled) | Each successful selection retained the native tree and matched 92/92 evaluated matrices at ticks +1, +2, +3, +4, +12 and +120. |
| Equipment and adjacent actors | UNVERIFIED (visual) | Arm and leg traces only replaced the selected handles, with stock drawing continuing for surrounding characters. Captures do not cover every gear or weapon case. |
| Same-character stock restoration | PASS (draw evidence) | Manually selecting head revoked the prior left-arm epoch. The same corpse `000041AB` submitted with its original 918 and 1026 index counts on the next tick. Explicit off was logged once the target was out of view. |
| GPU retirement and shutdown | PASS (observed) | Active epochs retired and their explicit GPU releases were logged. The last session closed with the left-leg selection still enabled. |
| Campaign restart and blood | PASS | Timed run logged 1,694 decals before restart, 27 fresh after and 1,709 native lifetime expirations. Permanent run logged 1,483 before and 74 fresh after with zero lifetime expirations. The timed run captured the return to the opening bridge. |
| Regression suite | PASS | 22/22 existing checks. |

The focused test and draw records confirm integration. Final gameplay appearance
for all five regions is still awaiting review. Private screenshots are
`outputs/Phase4B-arm-comparison.jpg`, `outputs/Phase4B-left-arm-lod4.jpg`,
`outputs/Phase4B-left-leg-lod4.jpg` and `outputs/Phase4B-stock-restart.jpg`.
The arm comparison is the same corpse through both selections. Grass and
overlapping bodies limit inspection of some cut boundaries.

The private build is `work/phase4b/CoD3.exe`. Run with a fresh session name;
`--hold-view` is available with the existing cycle launcher. Post-run SHA-256
for the build is
`351c72eee6f066c8ecb44c6e5cd8eac8075e7cb73f86268b90cdec4b0432bb0b`.
The original Laison archive remained
`c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f`.
The existing private alias archive remained
`1518b39fc095dba53e52edd8bf15a4e84aa629ea1036a826bc821ebe4dcc94f3`.
No archive swap or restoration was needed.
