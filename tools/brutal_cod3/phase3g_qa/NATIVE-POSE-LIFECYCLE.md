# Phase 3G.9 — Native pose and resource lifecycle

Two bounded fresh private Laison River sessions used the stock campaign
observer and the Phase 3G.8 crossing route. The player used the existing
player-only god command. No checkpoint, renderer change, experimental
geometry, memory writes, game asset changes or native damage changes were
used.

## Acceptance

| Criterion | Result | Observation |
| --- | --- | --- |
| Positive-health pose evaluation | UNVERIFIED | Captured all 92 body slots inside the 96-slot armed model. Only slots 0–25 showed live updates. Evaluation of the other 66 at positive health was not demonstrated. |
| Same-entity death transition | PASS | Native damage reduced handle 0000C16E from 79 to -71. The same entity became type 13 and cleared its actor pointer. Direct callback entry and return were not traced. |
| First-frame corpse pose continuity | UNVERIFIED | The last type 11 snapshot and first type 13 snapshot differed at slots 26–91. The readbacks are asynchronous and do not identify the first rendered frame or establish a discontinuity in it. |
| Settled corpse pose stability | PASS | All 92 slots matched byte-for-byte across 944 corpse readbacks spanning 50.8 seconds. |
| Animation-tree ownership and cleanup | PASS | Tree B5DD21D0 retained the target owner through conversion. At retirement it left the live list, its five active records returned to the free list, and its allocator boundary changed to the observed free state. |
| Model-resource cleanup | UNVERIFIED | The old per-entity model and pose storage were identified. The pose allocation did not yield an unambiguous free boundary. Shared body meshes were still referenced by live actors. |
| Safe entity-slot reuse | PASS | The table cleared slot 366 and changed its generation. Later Canadian actor 0001016E occupied the slot with a different tree and runtime model. The retired handle could no longer resolve. This verifies references at the entity-table boundary. |

## Selected subject and pose mapping

The tracked G43 Panzergrenadier was slot 366, handle 0000C16E, runtime
model 827E3600 and animation tree B5DD21D0. Its body was A24F28A0
(variant 4), gear A24F23A0 (variant 1), head A24F2520 (variant 2) and
helmet A24F2A20 (variant 4), with a G43 at tag_weapon_right. These model
slots remained the same in the native corpse census. The weapon detached
during death.

The native composition had two parts while armed. The part offsets at
model +104 put the body at slot 0 and the weapon part at slot 92. The
corpse had one part and 92 slots. This is why the previous 92-only
sampler skipped the equipped actor. Model +104 is the first part's bone
offset. The earlier description of it as a pose-valid flag was incorrect.

The read-only sampler verifies the entity handle and animation-tree
owner, keeps only finite matrices, and repeats both the model header and
matrix read before accepting a sample. The final living sample retained
10 animation records including advancing weighted nodes. In 235
consecutive positive-health comparisons, the first 26 body slots updated
214 times each. The tail of 66 stayed byte-identical across those
samples. A finite, nonzero matrix is insufficient to establish that it
was evaluated in the current pose. The last positive-health sample and
first corpse sample differed in all 92 body slots, with about 0.89 s of
native death animation between them.

At 29.110 s on the sampler clock, health was 79. At 29.156 s, health
was -71 and the model had dropped to 92 slots. At 29.953 s, the actor
was still type 11 during the death animation. The 30.000 s sample was
type 13, with the same model, tree and pose address. Its 26 leading
matrices matched the last type 11 sample, and its 66 trailing matrices
differed. All 92 remained stable through 80.813 s. The first stock run
independently showed the same 66-slot split for handle 00008162. This
demonstrates a stock transition in the sampled buffer and does not
resolve first-frame visual continuity.

## Retirement and allocator evidence

At sampler time 80.875 s, slot 366 reported a null pointer and the next
generation 0001016E. The verified tree-list walk no longer contained
B5DD21D0. Records 51, 59, 118, 223 and 254 were all on the native animation
record free list. The old owner field remained readable in the retired
block, which is consistent with the allocator retaining old payload
bytes. At 91.735 s the entity table and stock census identified the
Canadian replacement using the new handle.

A separate, read-only allocator sample caught the tree's 2,416-byte
chunk on both sides of retirement. The following chunk's flags changed
from 1161 to 1160 and its previous-span word changed from 0 to 2416.
This matches native free behavior in sub_820CCBC8, which records a free
predecessor by clearing the following chunk's low flag and recording the
span. This confirms return of the watched tree block to the native
allocator independently of entity retirement. It does not imply
operating-system decommit or archive unload. The selected pose-storage
block did not show an equivalently conclusive boundary. Model-pool
release and final shared asset lifetime therefore remain open.

## Evidence and checkpoint

Raw logs, screenshots and compressed observation streams are retained
under work/phase3g6/laison-g9-stock and laison-g9-registry. Private
scripts sample only the isolated game process. Phase3G9-C16E files in
outputs contain the selected matrix data, entity lifecycle, native
damage and census lines, part composition, and raw allocator header
comparisons. The two in-game screenshots document the crossing and
fighting position and do not identify a target draw. The stock archive
SHA-256 values match Phase 3G.8. All 22 regression checks passed using
18 existing native binaries and four current Python regression checks.
The report is the only tracked change. Experimental geometry stayed
disabled and the protected checkpoints, main and stable tag were
preserved. Stop at this review checkpoint.
