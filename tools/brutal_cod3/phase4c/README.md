# Phase 4C private Laison gameplay checkpoint

Phase 4C starts from `359e04b`. It reuses the Phase 4B private renderer
object, assets, single-selection queue, exact handle and ownership checks,
per-draw stock fallback, GPU retirement, and evaluated-pose safety stop.

## Gameplay path

The private build is off at process start. The numbered `gameplay` control
opts into event-driven selection. The campaign actor callback
`sub_823E5828` receives the original death caused by the engine's damage
dispatch at `0x82562F98`. At that callsite, r7 carries the means of death
and r8 carries the weapon index. The observer accepts initial splash means
4, 6 and 10, or bullet means 1, 2 and 8 with a registered shotgun definition.
It checks the actor health, native handle generation and previously supported
body and head before queuing a region. Ordinary kills stay stock. The
existing capture and mature-pose gates still decide whether the model is
eligible to draw. No damage callback arguments are changed.

A native handle determines one region. Head is included only for the already
validated helmet-1 composition. The private prototype still tracks one
active replacement at a time. A second candidate may wait for the renderer
to retire the first. Disable, unsupported resource, selection retirement
and pose safety handling all reuse the existing Phase 4B paths.

The prior lethal-physics experiment identified the native simulation
allocation and impulse path, but it observed a path the game had already
admitted. The checked path has explicit actor and model flags, an active
physics component and a native simulation capacity check. Phase 4C leaves
those gates in charge and does not request or force a separate ragdoll.
That requirement remains open.

## Reproduction

The tooling runs beside the Phase 4B private build and reuses the private
Laison alias installation. Original assets, payloads, executables and
captures are kept outside Git.

```powershell
python -B work/phase4c/prepare.py
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase4c/relink.cmd
Pop-Location
python -B work/phase4c/run.py new-timed --mode gameplay --timed --seconds 243
python -B work/phase4c/run.py new-permanent --mode gameplay --seconds 243
```

The existing Laison replay starts stock, enables at 65 seconds and drives
the standard grenade input. It disables the feature before the native
restart, then reenables it with a fresh control serial. The title closes
through the verified window-close path. Each run creates private
configuration, saves, logs and screenshots.

To control an already running private diagnostic session, write a higher
serial followed by `gameplay` or `off` to that session's
`phase3a-control.txt`. Region controls from Phase 4B remain available for
debug replay. Start from the unchanged archive hashes described in
[Phase 4B](../phase4b/README.md).

## Disk cleanup

The audit compared all 424 relative files in each of
`work/phase3h/pose/game` and `work/phase3h/lifetime/game` against the
retained Phase 3H compatibility installation by SHA-256. All matched,
and all 848 removed asset copies had a single link. The removed
`work/phase3i3/laison-close/CoD3.exe` was byte-identical to the retained
`work/phase3i3/laison-validated/CoD3.exe`. No campaign executable was
running during cleanup. Neither install was referenced by the active
Phase 4 launcher. The historic Phase 3H launcher can be reproduced by
recopying the retained compatibility game into its original private
directory. The previous window-close session can likewise be reproduced
with its retained identical executable.

Only those three paths were removed. The historical session directories,
configuration, screenshots, traces, approved refs, private Laison alias
installation and working Phase 4B build were preserved. Drive D free
space increased by 8,207,126,528 bytes (7.64 GiB), from 31,299,354,624
to 39,506,481,152 bytes. The deleted file lengths totaled 8,207,455,602
bytes. The complete comparison manifest and used-space readings are
available privately as `work/phase4c-duplicates.json` and
`work/phase4c-cleanup-totals.json`.

For manual review, run `python -B work/phase4c/run.py review --mode manual`
with an unused session name. Manual mode starts stock with normal input.
Use `1 gameplay` in the session's control file to opt in and `2 off`
to restore the stock selection. Close the game window when finished.

All 22 existing checks passed in work/phase4c/tests/results.txt. The Git
history-based selection test needed a process-local ownership setting
because the checkout and QA process use different Windows accounts.
The renderer and blood objects were reused directly. The resulting build
SHA-256 is `e2954b1e1e3b955d118d539c8a1190f822ff4e2c65764621c91c3030491be2b9`.

## Initial Laison runs

The replays used the normal player movement, grenade and fire controls and
the existing `god` command for repeatable private QA. No enemy was spawned,
re-equipped, teleported or assigned damage. The native cause-4 grenade
deaths `0000818C`, `00014171` and `00008189` queued left leg, left arm
and right leg respectively after native restart. None of those three
corpses submitted a replacement color draw in the observation window.

The second run's independent damage trace distinguished three other
cases. Grenade fatality `000041AA` used head-3 and remained unsupported.
The player's grenade later hit supported `00008173` when it had already
become a corpse. The weapon-19 bullet death for that handle was recorded
with stock geometry in gameplay mode.

A diagnostic command then pinned the mature `00008173` corpse using its
approved head-1 and helmet-1 outfit. The native LOD3 color pass replaced the
1,998-index head packet with 588 indices and suppressed only the selected
264-index helmet packet. Samples at ticks +1, +2, +3, +4, +12 and +120
matched the baseline for all 92 evaluated matrices. Native restart freed
tree `B5E4C2A0` owned by the target, retired the full handle at the next
tick, and retired and released the corresponding GPU resource epoch.
The camera captures show the battlefield and nearby stock soldiers but
vegetation obscures the cut boundary. This establishes draw and cleanup
evidence for the diagnostic head case.

The timed run created 1,322 decals before restart and 95 fresh decals
afterward. The 1,417 decals expired through the existing timer. The
permanent run created 1,128 before and 78 after restart, with zero lifetime
expirations. The timed capture sheet shows the return to the opening bridge.
Private captures are `outputs/Phase4C-Laison-gameplay-and-restart.jpg` and
`outputs/Phase4C-head-LOD3-comparison.jpg`.

## Final ridge check and acceptance

A final 156-second run aimed toward the ridge using the independent damage
trace. The supported corpse `000141C4` came from a weapon-19 bullet death
and stayed stock in gameplay mode. The grenade trace did not yield a
qualifying visible corpse. A pinned right-leg diagnostic on the known
corpse submitted a native LOD4 color draw, replacing 918 indices with
804. All 92 sampled matrices matched through tick +120. After the capture,
the explicit off command revoked the region and logged its GPU release
before window-close exit. The camera returned to the player when turned
off, so same-view visual stock restoration remained unverified. The
private comparison capture
`outputs/Phase4C-right-leg-LOD4-comparison.jpg` shows the target in tall grass.

| Check | Result |
| --- | --- |
| Disabled default and ordinary deaths | PASS. Each run started stock. Two matching rifle deaths logged stock while gameplay mode was on. |
| Native grenade event selection | PASS for means 4 reaching the queue with one region per matched death. Natural replacement reaching a rendered frame is UNVERIFIED. |
| Shotgun in campaign | UNVERIFIED. The classifier checks the native weapon definition. No fatal shotgun event was captured. |
| Native ragdoll request | NOT IMPLEMENTED. The native death path remains in charge. A verified opt-in request and live response are still needed. |
| Head and right leg | PASS for diagnostic native draws at LOD3 and LOD4. The capture angles and vegetation leave visual approval open. |
| Model, equipment and neighboring actors | PASS for diagnostic ownership, unchanged matrices and selected-handle draw attribution. Full visual equipment and isolation checks remain UNVERIFIED. |
| Visible LOD transitions and same-view stock restoration | UNVERIFIED. The native diagnostic draws establish two distinct LODs, and off revoked the active epoch. |
| Restart, resource release and shutdown | PASS. Restart invalidated the active head handle and freed its tree and resources. Off released the right-leg epoch. All three native window-close runs exited with code 0. |
| Blood, decals and regression suite | PASS. Both lifetime modes survived restart and all 22 checks passed. |

The live findings support manual review of the private build. Phase 4C is
still open for an end-to-end natural activation, a native ragdoll request
and visual approval.
