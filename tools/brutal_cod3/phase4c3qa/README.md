# Character Blood Decals visual check

Private Test Lab tools derived from 7337e31. To build, copy this directory to work/phase4c3qa beside the prepared Phase 4C.3 objects and generated source files. Run the existing toolchain from its build directory.

~~~powershell
python -B work/phase4c3qa/prepare.py
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase4c3qa/relink.cmd
Pop-Location
python -B work/phase4c3qa/run.py visual --place-test-sticker --region left-leg --pad '5:start 8:a 45:lx+/0.32 47:lx-/0.32 53:rs 59:ly-/1.12 60:ry-38/1.6'
~~~

With Character Blood Decals enabled, F11 shows **Place Test Lab Blood Sticker** when the station has a valid living actor. Close F11 to view the mark. The button queues that actor's full handle for the game thread. The automated replay queues one equivalent request. Both use a central upper-torso point facing the player and the same mask, sizing, depth, ownership and expiry code as ordinary damage. The lab test does not inflict damage or alter the native pose. The surface point is an approximation specific to the station test.

Regression history from 7337e31 includes an intermittent hitmarker color assertion failure at line 81. The initial result was 21/22. The unchanged hitmarkers_test.exe then passed 8,220 checks on a targeted repeat. Treat the hitmarker regression as intermittent until the discrepancy is reproduced and resolved.

## One-pass results

The scripted request placed one test sticker on handle 00004211 with animation tree B5DBC520 and no damage. The station actor crouched and ran under native AI. The tracked center and normal changed during that movement. At tick 6230 the same actor entered native ragdoll simulation 82644290. The sticker center changed from (-452.27,-4342.37,503.05) at tick 6120 to (-467.31,-4333.70,533.53) at tick 6240. After type 13 conversion it retained tree B5DBC520 and settled at (-618.19,-4225.09,492.38). The anchor persisted after disabling the left-leg replacement at tick 7716. Window close returned zero.

Native damage independently created the same mask layer on other actors, including 00004210 and 0000421F. This exercises the same sticker creation path. The automated replay tested the shared request handler. The F11 click itself was not driven interactively.

The native captures include the living actor in motion and the same actor during and after ragdoll. First-person geometry obscured much of the living torso. The close ragdoll and settled views expose the jacket, but no character sticker can be identified in those frames. Red floor marks are world decals. The visual check does not pass. Surface clipping, floating and z-fighting remain unverified. The test point is tag-local and has no surface-fit guarantee. The evidence supports anchor tracking and ordinary gameplay creation. Hold visual approval and Phase 4D.
