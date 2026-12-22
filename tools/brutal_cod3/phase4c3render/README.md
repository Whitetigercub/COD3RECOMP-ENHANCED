# Character sticker rendering probe

The private build extends dfddc3f. The character, blood masks and world-rendering objects stay in the previous local workspace. The generator compiles a separate copy of the blood pass so the probe can query one sticker draw and restore the usual depth state before returning.

~~~powershell
python -B work/phase4c3render/prepare.py
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase4c3render/relink.cmd
Pop-Location
python -B work/phase4c3render/run.py matched --place-test-sticker --region left-leg --pad '5:start 8:a 53:rs 59:ly-/1.12 60:ry-38/1.6'
~~~

The lab request creates a single sticker. Use one test sticker per probe session. Only this sticker receives the test color, size, offset and depth options. The automatic sequence advances every 240 game-loop ticks from placement and repeats through the settled corpse pose.

| Phase | Color and mask | Depth | Anchor |
| --- | --- | --- | --- |
| 0 | Opaque magenta, 4x size | Standard reverse-Z test | Original |
| 1 | Opaque magenta, gameplay size | Standard reverse-Z test | Original |
| 2 | Opaque magenta, gameplay size | Disabled for one draw | Original |
| 3 | Opaque magenta, gameplay size | Standard reverse-Z test | Three units farther outward |
| 4 | Original blood mask and size | Standard reverse-Z test | Same outward offset as phase 3 |
| 5 | Original blood mask, 4x size | Standard reverse-Z test | Same outward offset as phase 3 |

The draw is two-sided. The GPU query counts fragments passing the selected depth and clipping tests. It cannot establish that the mask contributes visible color. Check final screenshots for that. The temporary depth-disabled phase leaves color writes on for this sticker only. Gameplay rendering never uses that branch without the private lab request.

The initial contrast replay used four phases of 540 ticks. All 20 depth-tested samples at the original offset were nonzero for the large opaque quad. The depth-disabled quad also rendered. The large offset quad was visibly clipped along clothing and equipment. The small blood version still produced samples and retained its anchor through native simulation 82644290 on handle 0000421D, but the blood shape was inconclusive in the resulting close frames. The first run changed mask and footprint together. The repeated six-phase test isolates those factors and considers the settled pose separately.

## Matched-size run

Actor 00004216 kept tree B5DD2E60. It received native simulation 82644290 at tick 5978, entered type 13 by tick 6024 and kept the sticker anchor across left-leg replacement and stock restoration. The window-close run exited with code 0.

Opaque magenta rendered on the living torso with depth on. Returning to the original blood mask and normal alpha produced a small dark mark in the close living frame 091341. The larger blood mask is clearly visible in 091343. This verifies texture and transparency through the same depth-tested pipeline. The large magenta quad can be seen over the moving/settling body's torso at 091400. It visibly floats because it extends beyond the jacket.

The settled, stationary matched comparison is more informative than comparing medians across different poses. At the original offset the gameplay-size opaque quad produced 442 passing samples with depth active and 442 with depth disabled. The two screenshots at 091410 and 091413 show the same small magenta shape at the upper jacket. The outward shift at 091416 visibly lifted the patch away from the jacket and returned 420 samples. The sampled settled pose therefore does not show evidence that clothing depth hid the small quad, and the extra offset is visibly unsuitable for this pose. The small projected footprint and the dark transparent mask explain why a valid draw can be hard to identify. These tests establish no general texture, face-culling or transform failure. They do not establish the absence of local intersection in other poses.

The textured phase rendered on the moving living actor. The run did not reach phase 4 or 5 again after the corpse settled. Anchor continuity and opaque visibility across ragdoll are confirmed. A persistent visible blood mark throughout ragdoll and a flush surface fit remain unverified. Keep the extra offset and depth override confined to the private probe. No campaign gameplay validation was performed in this phase.

## Extended settled-pose run

Run with the same arguments and use session name settled plus --settled to extend the window. Actor 00004213 kept tree B5DC3790 and entered native simulation 82646430 at tick 4756. The camera looked at its back after it came to rest. Over the final settled samples the gameplay-size opaque chest mark passed 8 samples at the original offset and 663 with depth disabled. A small magenta sliver is visible in 091630. In 091632 the full magenta mark draws through the body. The three-unit outward shift returned zero samples for both the small opaque and textured patch in this pose. The small and enlarged blood masks remained hidden in the depth-tested frames. The orientation and viewed side explain the loss of coverage in this case. This is different from the first settled pose, where disabling depth changed zero samples. There is no single offset that fits both tested poses.

The results establish that the normal blood texture works on the living model and that the same anchor moves with the ragdoll. The side facing the floor can legitimately hide a chest decal. The upright living pose and the visible magenta motion do not establish persistent visible blood throughout arbitrary ragdoll poses. A fixed bone-local quad remains a poor proxy for the clothing surface in some poses. The production blood pass and sticker settings retain their original code. Both matched-size sessions exited through normal window close. No regression suite rerun was performed for this private probe.
