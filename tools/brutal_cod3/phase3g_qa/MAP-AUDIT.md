# Phase 3G.4 campaign suitability audit

## Recommendation

Use **Laison River (`laison`)** for the next stock-only QA round. Its opening
produced four individually named native Panzergrenadiers on the riverbank.
Two had the supported head-1 model. The exposed approach gives a wider
camera view than the woods or night convoy seen in the other checks.
Distant actors and intermittent smoke still limit close inspection.

Use **Operation Totalize (`falaise`)** as the backup. Two fresh launches
produced a Panzerschreck actor at nearly the same position, about four
units apart horizontally. Its outfit randomized between launches,
including head 2 versus head 3. The night convoy and scripted advance make
this a weaker visual site even though its spawn is predictable.

## Archive survey and shortlist

The counts are scene declarations, including unloaded zones. They are
neither concurrent live actors nor guarantees a given script spawns them.
The archive scan uses the main level and numbered zone scenes, and the
named character packs. Layout checks compare counts, striding, vertex and
index bytes. Rig checks compare 92 ordered bone names, parent indices and
inverse-bind transforms for the three Panzergrenadier body LODs. This does
not certify material bindings, palettes, runtime ownership or renderer
eligibility. For duplicate resource names the inventory records the last
matching archive in sorted order.

| Campaign map | Panzergrenadier declarations | Matching Chambois body LODs and rigs | Assessment |
|---|---:|---|---|
| Chambois | 145 | 3/3 | Baseline with existing Phase 3G integration. Random outfits, smoke and checkpoint issues from prior QA. |
| Laison River | 148 | 3/3 | Primary. Native named river-bank actors and open approach observed. |
| Falaise Road | 94 | 3/3 | Backup. Native Panzerschreck actor observed twice; randomized outfit and dark convoy. |
| Crossroads | 156 | 3/3 | Shortlisted on archive evidence. Three allied actors and zero live Axis actors at early census; later encounter needed. |
| Black Baron | 12 | 3/3 | Sparse actor sample; archive-only. |
| The Mace | 155 | 0/3 | Sampled body and rig signatures differ despite 92 bones and matching filenames. Archive-only. |
| Saint-Lô | 0 | 3/3 | Shared but unused in inspected placements. Nine live allies and no Axis at both early censuses. |
| St. Berthe | 79 | 3/3 | Archive-only reserve. No runtime or checkpoint evidence. |
| Forest | 0 | Family absent in scanned packs | Existing native diagnostics apply; different outfit family for this comparison. |
| Fuel Plant | 0 | Family absent in scanned packs | Archive-only; would require another asset audit. |
| Hostage | 0 | Family absent in scanned packs | Archive-only; two character packs inspected. |
| Island | 0 | Family absent in scanned packs | Archive-only; not a direct Panzergrenadier fixture. |
| Mayenne | 0 | Family absent in scanned packs | Archive-only; no direct Phase 3G asset match. |
| Night Drop | 0 | Family absent in scanned packs | Archive-only; no direct Phase 3G asset match. |
| Credits | 0 | No character pack | Excluded from gameplay comparison. |

## Native observations

The preserved Phase 3G executable ran against stock map archives with
private saves and diagnostics only. None of the captured starts used
replacement geometry. All four observed map openings cleared
introScreen. Some early captured frames showed color/depth artifacts or
overlays, so those frames cannot establish how clean the location looks
under normal play. The Laison run provided an actual color frame of the
road and open slope with patches of smoke. The Falaise run showed a dark
road and a red overlay. Crossroads showed vegetation and walls but no
clear close-range target. Saint-Lô was an additional negative control for
the difference between archive inventory and live availability.

Laison reported four named river-bank enemies, with
`river_bank_german_3_spawned` and `river_bank_german_4_spawned` using
head 1 in the first census. The two type-13 corpses observed were Canadian
allies. The trace proves a native actor and corpse path was active in the
level. It does not prove a qualifying Panzergrenadier corpse or a
repeatable fatal shot. Falaise maintained the Panzerschreck attachment
and a native generic_human tree across both starts, while the body, gear,
head and helmet changed.

The Phase 3G prototype includes a Chambois-specific mission guard and
hook call sites. Identical asset signatures do not make replacement
available on another level. Changing only the mission guard would skip
the validation this audit is meant to enable.

## Reproduction and follow-up

From the repository root, run the private read-only census and use an
unused session directory for each stock observation:

```bat
python -B tools/brutal_cod3/phase3g_qa/audit_maps.py "D:\StockGame" > map-survey.json
python -B tools/brutal_cod3/phase3g_qa/observe.py --map laison --census 18 --seconds 73 --pad "5:start 8:a 48:ly+/1.3" --game "D:\StockGame" --exe "D:\Phase3G\CoD3.exe" --support "D:\Runtime" --session "D:\Laison-qa-01"
```

Next bounded round: start from one native Laison checkpoint near the
river bank, reload it twice and compare the four named actors' full
outfits, equipment and position. Capture an unobstructed view and one
native death and cleanup sequence. Estimate one focused 60–90 minute QA
round if the checkpoint is reachable. If that passes, budget one to two
engineering days to validate map-specific render attribution, selection
and cleanup in an isolated branch before attempting a stock/modified
comparison. These are estimates, with no commitment to port the
prototype. Falaise is the fallback if the river-bank approach cannot be
made repeatable.

### Repeat and restart results

| Map | Fresh starts | Native restart / checkpoint |
|---|---|---|
| Laison | Two starts reproduced river-bank actors 1–4. A fifth appeared in the second census. Head 1 appeared on two live enemies in the first census and one in the second. | One native map_restart at 64 seconds replayed and cleared the intro; the player returned near (-7361,12385,468). No persisted mission checkpoint was produced. Later-checkpoint load is unverified. |
| Falaise | Two starts reproduced the Panzerschreck role near (3105,13398,110). | Unverified. |
| Crossroads | One start. No early Axis target in the observation window. | Unverified. |
| Saint-Lô | Two starts, both with nine live allies in the census and zero live Axis actors. | Unverified. |
| Chambois | Prior stock and V4 control starts cleared the intro. Randomization and smoke persisted. | Prior stock checkpoint use exists, but controlled later-checkpoint availability was unreliable. |

Laison's repeat and restart strengthen the case for testing the encounter,
with predictable roles and an initial checkpoint path still to establish.
They also demonstrate why the native spawn name is a better search key
than a runtime handle or position. The second launch changed all four
shared actors' outfit combinations. No Phase 3G eligibility, replacement
or normal-gameplay approval was inferred.
