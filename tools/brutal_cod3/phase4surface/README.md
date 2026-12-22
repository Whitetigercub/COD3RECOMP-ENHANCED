# Surface-conforming character sticker

This private prototype uses a piece of the native chest surface. It starts from ee580a8 and uses the prepared QA build and diagnostic camera. Production presets and the rigid gameplay sticker remain available for comparison.

## Geometry

The exporter clips an eight-unit square against the front jacket. It selects the connected surface at the ray hit and rejects unrelated layers outside the depth band. Each new triangle corner stores a source face, its barycentric coordinates on that face, and a decal UV. The numbered faces are referenced in their corresponding native LOD. Evaluation skins the three source vertices with their original influences and interpolates the result. It does not approximate the clipped corner by averaging its skin weights and skinning it independently. The interpolation takes place after skinning and stays on the rendered triangle even if its corners deform differently. No geometric separation, fixed world offset, or depth-test bypass is applied.

Each LOD has its own patch. The offline verifier checks that all five approved geometry deltas retain every source triangle, then checks the bind pose and three recorded native corpse palettes for coplanarity and consistent winding. Maximum plane error was 6.44e-15 native units in the offline reference. LOD2 contains 108 patch triangles, LOD3 contains 28 and LOD4 contains 14. These counts describe the sticker patch. No body meshes were edited.

## Private live test

Copy this directory into work/phase4surface next to the prepared Phase 4C.3 QA and render probe inputs. The exporter uses the original private character archive through the existing Phase 4A reader. The generated bone-local vertex data belongs only in the private build folder.

~~~powershell
python -B work/phase4surface/pack.py
python -B work/phase4surface/prepare.py
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase4surface/relink.cmd
Pop-Location
python -B work/phase4surface/run.py native --settled --place-test-sticker --region left-leg --pad '5:start 8:a 53:rs 59:ly-/1.12 60:ry-38/1.6'
~~~

The lab button uses the supported actor and the approved central jacket patch. The title thread evaluates the original bone weights through native world tags. A body color submission provides the LOD. The private overlay validates handle generation, model, tree and draw freshness, and submits no sticker geometry when those checks fail. The existing depth-tested blood pass handles mask sampling and compositing. This test is specific to one supported Test Lab actor. Dynamic hit-to-face lookup is outside this prototype. The older gameplay decal path is unchanged.

## Validation

Handle 00004214 kept tree B5DCB880. The native LOD2 body color draw reported 92 matrices with diff=0. The private overlay produced 324 sticker vertices while the actor crouched and stood. The engine allocated native ragdoll simulation 8263FF50 at tick 6535. The blood mark is visible on the front of the jacket in the early corpse frame at 09:48:50 and on the settled jacket at 09:48:56, after the left-leg replacement at tick 6996. It kept the LOD2 patch after disabling the left-leg replacement at tick 10956. The native window close returned code 0. No floating patch or conspicuous clipping was visible in the reviewed frames. These are sampled views. They do not prove absence of flicker between frames. The live test observed only LOD2 and one geometry variant. The three-LOD and five-variant coverage above is offline.

All 22 existing checks passed after rerunning the G43 source check with a repository-specific Git ownership setting. The initial result was 21/22 because Git refused the repository from the test process. The hitmarker test passed in this run. Its prior intermittent failure remains documented in Phase 4C.3. SP was privately compiled and linked. MP was outside this lab-only change.

The live prototype tests one fixed chest patch. Normal gameplay hit-to-triangle placement, multiple live surface patches, live LOD transitions and cleanup across a native restart remain open. No production rollout or Phase 4D advancement.
