# Make Soldiers More Jolly — custom Santa hat pipeline

An original, low-poly Santa hat (red fabric crown, thick white fur brim,
white pom-pom, forward-drooping tip) authored in Blender and converted to
native CoD3 skinned meshes. While the **Make Soldiers More Jolly** setting
(F11 menu, Multiplayer tab in MP builds / Gameplay tab in SP builds; tooltip
"Increases festive spirit. Does not improve morale."; off by default;
persisted as `jolly_soldiers` in `CoD3Recomp.ini`) is on, the hat's custom
guest vertex/index buffers are field-swapped onto the stock helmet meshes
of supported soldiers. Turning it off writes the stock descriptor fields
back verbatim, restoring the original helmet exactly. Unsupported models
are never touched. No gameplay, animation-state, blood-renderer or
dismemberment changes.

Supported sets (one generated buffer set each): **US private** and
**Wehrmacht** helmets at **LOD2, LOD3 and LOD4** (all helmet variants of
each soldier). The rejected stock-helmet vertex-warp experiment is kept
only as the rollback checkpoint `ecc338a`; the approved US-LOD2 prototype
is `bc2585d`.

## Asset: Blender → OBJ

`make_hat.py` (Blender 2.79, headless):

```
blender --background --factory-startup --python tools/jolly/make_hat.py -- tools/jolly
```

It lathes a profile (fur-brim rings, red crown bending forward, drooping
tip) plus an icosphere pom-pom, at three resolutions, renders preview
angles to `preview/`, saves `santa_hat.blend`, and writes
`santa_hat_lod{2,3,4}.obj` with a manual OBJ writer (2.79's OBJ exporter
addon is unavailable headless). The writer calls `scene.update()` before
reading `matrix_world` — without it the pom-pom exports at radius 1.0
(stale matrices; renders evaluate correctly, exports do not).

Blender triangle counts: LOD2 848 (528 hat + 320 pom-pom), LOD3 276,
LOD4 110. Materials per face group: `WhiteFur` (brim, pom-pom),
`SantaRed` (crown).

## Conversion: OBJ → native 60-byte skinned verts

`convert_hat.py` (needs `tools/kapf` + `tools/brutal_cod3` on the path;
run with `python -I` from the repo root, archive = a private extracted
game's `mp/rouen/rouen.cod`):

```
python -I tools/jolly/convert_hat.py --obj tools/jolly/santa_hat_lod2.obj \
    --archive <private-game>/mp/rouen/rouen.cod --block 16 \
    --mesh-prefix c_uspriv_ng_helm1_lod2 --auto-fit \
    --out CoD3Host/jolly_hat_us1_lod2_data.h --name Us1Lod2
```

Per target mesh it:

1. **Loads the stock template** with `tools/brutal_cod3/native.py`'s
   `Body` (60-byte declaration: position, bone slots, weights, DEC3N
   normal, three UV sets, colour, DEC3N tangent/binormal; BE u16
   triangle-list indices). The skeleton is resolved through the mesh's
   own SKEL reference — APKF name-pool names are truncated to 28 chars
   and collide, so name-prefix selection is ambiguous.
2. **Fits the hat** (`--auto-fit`, ratios from the approved US LOD2 fit:
   brim radius 0.9605 × stock half-width, brim base at 0.4075 of the
   stock box height, centred on the stock box; forward = −Y in bind
   space, verified in-engine). Explicit `--scale/--z0/--centre-*` still
   override for iteration.
3. **Normals/tangents** from the hat geometry: smooth area-weighted
   vertex normals; tangents from UV derivatives, orthogonalised;
   binormal = tangent × normal (matches stock handedness, measured).
   Packed DEC3N (10-bit fields at shifts 0/10/20).
4. **UVs** cylindrical around the hat axis (seam at the back, seam-crossing
   faces split by duplicating corner verts) into a generated 512² atlas:
   red woven fabric (v 0.02–0.60) and white streaked fur (v 0.60–0.98),
   zoned per Blender material (brim/pom-pom fur, crown red). UV1/UV2 copy
   UV0 so any sampler stays aligned. Colour word is `0xFFFFFFFF`.
5. **Skinning transfer**: each hat vertex copies bone slots + weights
   from its nearest stock helmet vertex in bind space — 100% of verts
   land on `bip01 helmet`, so head tracking is the stock helmet's.
6. **Indices** are the Blender triangles (winding flipped only if the
   fit basis were a mirror; signed-volume sign is checked against stock).
7. Emits a C++ header (`CoD3Host/jolly_hat_<set>_data.h`): guest vertex
   words, indices, bind box, and (only in the US LOD2 header, via
   `--no-embed-textures` elsewhere) the embedded atlas/grey PNGs.

Generation table (representative stock mesh per set; all variants of the
soldier share the set):

| Set | OBJ | Block | Stock mesh prefix | Guest verts/indices |
|---|---|---|---|---|
| US LOD2 (`Us1Lod2`, approved) | lod2 | 16 | `c_uspriv_ng_helm1_lod2` | 461 / 2544 |
| US LOD3 (`UsLod3`) | lod3 | 17 | `c_uspriv_ng_helm1_lod3` | 161 / 828 |
| US LOD4 (`UsLod4`) | lod4 | 17 | `c_uspriv_ng_helm3_lod4` | 70 / 330 |
| WM LOD2 (`WmLod2`) | lod2 | 16 | `c_wrmchtmp_helm1_lod2` | 461 / 2544 |
| WM LOD3 (`WmLod3`) | lod3 | 17 | `c_wrmchtmp_lod3_helm_1` | 161 / 828 |
| WM LOD4 (`WmLod4`) | lod4 | 17 | `c_wermchtmp_ng_lod4_helm_1` | 70 / 330 |

## Host integration (`CoD3Host/mp_fixes.cpp`, MP only)

`JollyFrame` (called beside `WorldFitFrame`) classifies each registered
`helmmp` mesh by part name (US private / Wehrmacht) and LOD; unsupported
names are skipped. Per set, buffers are built once with
`Guest::AllocateExtended` and field-swapped onto the stock mesh — the
MG42/Webley view-swap pattern: triangle count (`mesh+28`), vertex/index
counts (`piece+88/+104`), vdesc/idesc buffer pointers and sizes, plus
recomputed box/spheres. Stock fields are saved on first apply and
written back verbatim on toggle-off. A reload guard (vdesc pointer or
buffer mismatch) forces recapture after map restarts instead of trusting
stale state. Colour is a host texture override keyed on the hat vertex
buffer (`Render::SetMeshTexture`): atlas on slots 5 and 4, flat grey on
0/1/2/3/6 (slot assignment from the renderer's first-draw log in
verify-jolly4). The atlas/grey PNGs are embedded in the US LOD2 header
and written beside the exe on first build. `COD3_JOLLY_FLIP_AT="98,110"`
is a test aid that flips the effective state at those elapsed seconds to
exercise live ON→OFF→ON toggling headlessly.

## Verification (MP Test Lab station, 2026-12-14)

- **Approved appearance** (verify-jolly5): red crown, white brim/pom-pom,
  forward droop, eyes clear, on hitched head tracking.
- **Final** (verify-jolly7-final): all 20 US/WM LOD2–4 meshes swapped
  with `MeshBuffer` readback OK; live flips at 98s (all 20 restored) and
  110s (all 20 re-applied); map restart at 130s with pose persistence;
  far poses (400/550u) still hatted. LOD3 buffers drawn (texture log).
- **Far** (verify-jolly8-far): poses to 2000u still drew LOD2/LOD3 only —
  the game did not select LOD4 at station distances, so LOD4 is verified
  by descriptor readback + identical offline conversion, not by a
  station screenshot. (In the war run the US LOD4 buffer was drawn in
  0-texture passes.)
- **War/motion** (verify-jolly9-war): roaming War bots wear the hats in
  motion (head tracking, running); a Wehrmacht soldier in feldgrau is
  visible hatted; WM LOD2/LOD3 buffers drawn with the atlas.
- **Disabled** (verify-jolly6-off): stock helmets untouched, 60 fps.
- **Performance**: station median 60.0 fps on and off (frame-capped);
  median cpu 0.93ms on vs 1.19ms off in the two station runs — no
  measurable regression.
- **Regressions**: all 22 repository checks pass, both in the main
  checkout (feature files copied in) and compiled against the feature
  branch's own `CoD3Host` sources (clang-cl `/O2`; blood_test needs
  `/O2` + a 16MB stack for its multi-array main frame).
- **Actual F11 menu interaction**: NOT verified — automation stopped per
  direction after repeated attempts (verify-jolly10/12/14/16/17/18):
  posting F11/mouse messages to the game window during scripted station
  runs reliably coincided with the game stalling or crashing during
  map loading on this machine (guest thread spin-up at the fixed-time
  console commands; plain launch_lab control runs without the driver
  pass). The toggle logic itself is verified live via
  `COD3_JOLLY_FLIP_AT` (above); the menu wiring is the same
  settings/overlay path as every other F11 option. Manual F11 clicking
  remains the outstanding check for a human session.
- **SP hidden**: the checkbox is `#ifdef COD3_MP` in the Multiplayer tab
  and removed from the SP-only Gameplay tab; the SP binary contains
  neither the label nor the tooltip (strings check), and the SP exe
  starts to the title cleanly.
- **Persistence**: `jolly_soldiers` round-trips through the existing
  settings load/save ( exercised in both states across the runs above).

## Campaign (SP) compatibility — assessed separately: not supported, by construction

`mp_fixes.cpp` is compiled only under `#ifdef COD3_MP`; the SP binary
contains none of the hat-swap code, so campaign soldiers are unaffected
and the F11 checkbox (visible in the SP Gameplay tab) is inert there.
SP helmet resources are also different assets (per-level character
archives, e.g. `char.cod` panzergrenadier helmets) whose names the
classifier does not match. Extending to SP would need its own mesh
mapping and an SP-compiled swap site; the converter itself is
archive-agnostic and could target SP meshes, but that is out of scope
here (and the SP Test Lab was not used).

## Extending to future headwear

1. Author the asset in Blender (new profile/materials), export OBJ LODs
   with `make_hat.py`'s writer pattern (mind the `scene.update()`).
2. Pick representative stock meshes per soldier/LOD; run the converter
   (`--auto-fit`) to a new `jolly_hat_<set>_data.h`.
3. Add the set to `g_jollySets[]` + classification in `JollySetFor`, and
   (if new colours are needed) extend the atlas/zone logic in the
   converter and the slot registration in `JollyBuildSet`.
4. Verify in the MP Test Lab station (close/side/rear, toggle, restart)
   before expanding scope. No other hat styles are included yet.
