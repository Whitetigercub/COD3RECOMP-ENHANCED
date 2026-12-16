# Phase 3G.8 — Laison River matched corpse validation

Baseline `c26e307` on `feat/brutal-cod3-phase3g-native-qa`. Fresh private
stock sessions used the established south-bank crossing into the first
fighting position. The runs started without a checkpoint and used the
player-only `god` command. The experiment kept geometry substitution
disabled and made no changes to enemy behavior, the renderer, the blood
system, original archives or personal saves.

## Evidence standard

An exact control shares body, gear, head, helmet and weapon attachment
with the target. Native actor censuses label the classes, resources and
handles. External read-only sampling used the stock guest mapping and
verified the entity table generation, entity handle, runtime model and
animation tree owner before recording a pose. The sampler reads the known
92-bone layout when the model's pose-valid flag allows it and the data is
finite. It rechecks the entity, model and tree references around the
buffer copy.

These are asynchronous reads of runtime pose storage. They do not
identify a particular submitted draw or show every intermediate pose.
Type 11 can persist after health becomes negative, so a last type 11
pose captured at negative health is evidence from the death animation,
not pre-hit continuity. The stock probe logs up to 150 non-player damage
events. Later sampled health changes and corpse conversion may lack a
corresponding damage line.

## Session A

Slots 489 and 491 formed an exact living G43 pair. Handles `000041E9`
and `000041EB` shared body `A24F24A0` (variant 2), gear `A24F27A0`
(variant 3), head `A24F2320` (variant 1), helmet `A24F2420` (variant 1)
and the G43 at `tag_weapon_right`. Their separate trees `B5E99160` and
`B5E9F290` still had active animation records at the later census. Both
actors remained type 11 with the same model references and equipment.

The separate MP40 actor `000041B1` (slot 433) converted to type 13,
cleared its actor pointer and kept its original owned tree `B5DEDC40`.
Compared with the last type 11 sample, which already showed negative
health, 91 of 92 slots differed in the first corpse sample about 172 ms
later. The first and last corpse samples matched in all 92 slots over
22.7 seconds. This was an unpaired death. The native damage console
recorded an earlier hit but did not record the fatal event.

## Session B

The closest corpse/control comparison was between target `000081A5`
(slot 421) and living `00004188` (slot 392). Both used the same stock
body 3 (`A24F26A0`), gear 1 (`A24F23A0`), head 1 (`A24F2320`) and
MP40 at `tag_weapon_right`. The target had helmet 4 (`A24F2A20`) and the
living actor had helmet 3 (`A24F2820`). This disqualifies the control.
The living actor remained at positive health and kept its original
equipment and owned tree `B5E07320`.

The target converted to type 13 and cleared its actor pointer. Its
runtime model and tree `B5E17E40` remained, but its readable matrix
buffer moved from `B5E40640` to `B5E85BA0`. The two observed samples
across conversion differed in 91 of 92 slots. The type 11 sample was
already at negative health. The first and last observed corpse samples
matched in all 92 slots over 7.5 seconds.

Both A and B showed generation advancement at shared teardown after
the scheduled quit. This evidence does not establish individual
in-mission retirement or the release of a selected allocation. Older
corpse slot reuse in native census data is separate evidence.

## Session C — native retirement during gameplay

This replay omitted the scheduled quit. Allied damage reduced
Panzergrenadier `000041A2` (slot 418) from 25 to -42. The same handle
became type 13, with model `82827900`, tree `B5E4C8E0`, and the actor
pointer cleared. Its first and final readable corpse poses matched in
all 92 slots over 45.8 seconds. The table then cleared the entity pointer
and advanced the slot generation to `000081A2` while the mission
continued. No exact living match accompanied this death.

The trace also followed `00008156` (slot 342) through a logged fatal hit
from 25 to -50, conversion, a readable 92-slot corpse pose, and native
retirement. Its corpse moved between observations. The first and last
corpse samples differed in all 92 slots. The slot advanced to
`0000C156` with a null pointer, then the stock census showed a Canadian
actor occupying it as `00010156`. This directly ties slot reuse to a
specific corpse observed before death.

The old tree headers were still readable with their old owner values
immediately after the entity handles retired. That read establishes
neither allocator release nor a leak. The existing heap trace reports
aggregate allocations and frees and does not tie a successful free to
these tree or model addresses. Release of the selected allocations
remains unverified.

## Reproducing the observation

The private observer, runner variants and read-only capture tools are in
`work/phase3g6` alongside `laison-g8-a`, `laison-g8-b` and
`laison-g8-c`. Run with a fresh case name and the archived private stock
build and asset directories. The phase 3G.7 report contains the controller
route through the opening, across the river and into the first fight.
The phase 3G.8 session files include the runtime position trace, original
rendered screenshots and compressed pose readbacks. These are private
evidence. Only this report is tracked in Git.


## Review checkpoint

The three bounded replays established an exact living/living match,
unpaired native deaths with observed 92-slot corpse poses, and
in-mission retirement with reuse of a traced corpse slot. They did not
produce a corpse and exact living control in the same comparison. A
positive-health evaluated pose tied to the exact target, a visual
comparison of the matched actors, and allocator-level release of the
target's tree and model resources also remain unverified. Phase 3G.8
does not meet acceptance.

All 22 regression checks passed using the 18 existing native test
binaries and four Python regression checks. Stock archive hashes for
laison.cod, chars.cod, zn01.cod and zn02.cod matched the previous QA
checkpoint. All three executable copies matched the archived stock
observer SHA-256. The main and stable refs and the named experimental
checkpoints remain in place.

Local evidence files include Phase3G8-Reproduction.txt, the A/B/C
entity comparisons, matrix and handle summaries, the C native runtime
trace, the three fighting-position screenshots and Phase3G8-regressions.txt.
The screenshots provide battlefield context. They are not labeled
same-entity render submissions.
