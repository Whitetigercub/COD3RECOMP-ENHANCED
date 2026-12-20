# Phase 4A • Panzergrenadier asset review

Baseline 1a06b45 on feat/brutal-cod3-phase4. The forearm prototype is recoverable at that checkpoint. The tools prepare private assets for review. The branch contains the authoring and verification tools without generated geometry, archives, textures, palettes or renders.

## Outfit and cuts

The fixture uses the existing Panzergrenadier body with head 1, gear 3 and helmet 1. Asset preparation uses the verified Chambois character archive and the same body and head meshes already checked against Laison. Each region is independent.

| Region | Stock geometry and attachments |
|---|---|
| Head | Suppresses the head, neck and eye islands and the helmet attachment. Retains the stock closed garment collar and both hands in the companion mesh. The entirely empty LOD2 eye surface is explicitly marked for suppression. |
| Left arm | Clips near the shoulder and caps the sleeve. Removes the left hand from the companion mesh. Retains the clavicle and torso equipment. |
| Right arm | Clips near the shoulder and caps the sleeve. Removes the right hand from the companion mesh. Explicitly suppresses the wholly right-hand LOD2 secondary surface. Retains the clavicle and torso equipment. |
| Left leg | Clips the connected left leg at the proximal thigh and caps the opening under the coat. Removes the lower leg and boot as part of the same region. |
| Right leg | Clips the connected right leg at the proximal thigh and caps the opening under the coat. Removes the lower leg and boot as part of the same region. |

The shoulder cuts sit 3.5 native units outward from the upper-arm roots. Each thigh cut uses bind-space Z=33, about six native units below the hip joint. The coat conceals the proximal thigh in the bind view. This is a whole-region visual variant with a proximal stump. No custom materials are introduced. The caps use the existing material and a sample from the existing diffuse atlas.

The stock LOD4 right-leg component has two UV-split vertices at one position weighted to the left thigh. The builder classifies legs by connected geometry supported by aggregate bone weights. It preserves stock weights on surviving original vertices. The same issue therefore remains part of any retained stock geometry.

## Offline verification

- All 15 region and LOD combinations were generated and rendered. Each sheet includes the corresponding stock outfit.
- The verifier covered 84 surface records across stock and variants. There are 21 geometry deltas, five explicit suppressions and 58 stock references, including the stock fixture.
- All rendered parts retained their original 92-bone rigs. The verifier checked the original skeleton payload hashes, ordered palettes, material names, declarations, valid indices and packed weights against the stock archive.
- All 12 shoulder and thigh caps closed their cut loops. None introduced a new component in the welded topology check. A skinning comparison using the recorded pose measured a zero cap rim gap at the checked boundary samples.
- The five suppressions are three helmet draws, the LOD2 eyes in the head variant and the LOD2 right-hand secondary surface in the right-arm variant. Future substitution must honor those markers explicitly. Falling back to stock for a deliberately suppressed surface would reintroduce the removed geometry.
- 22/22 repository regression checks passed using 18 existing native test executables and four checkout Python tests.

The Blender sheets compare bind pose and one recorded native pose with identical camera and lighting per LOD. The posed preview aligns the gear-3 accessory that appears detached in the original LOD3 bind render. The variants retain that original accessory and its weights. Workbench approximates the diffuse appearance. A single posed still establishes neither live animation nor native material behavior.

No weapon model is part of this fixture. The attachment manifest records which native hand tag matters for each arm. Runtime attachment checks must establish whether a weapon has already dropped, is attached to the removed side or remains attached to the retained side. No weapon, helmet or empty-surface runtime behavior is implemented here.

## Private outputs and reproduction

Copy the scripts into work/phase4a beside the existing private work folders, outside Git. Run from the directory above work with Python, NumPy, Pillow and Blender. The build refuses an existing output directory. Review assets contain per-variant index streams and appended cap or seam vertices only where required. Stock vertex prefixes are reused by reference. Private GLBs are for Blender review. They are separate from the native deltas.

```powershell
$stage = 'work/phase4a'
$pose = (Resolve-Path 'work/campaign-validation/phase2f-matrices/chambois/2f2-ordered-draw/phase2f-prebind-92.bin').Path
python -B "$stage/build.py" --out "$stage/new-assets"
$assets = (Resolve-Path "$stage/new-assets").Path
blender -b --factory-startup --python-exit-code 1 --python "$stage/render.py" -- $assets
blender -b --factory-startup --python-exit-code 1 --python "$stage/render.py" -- $assets $pose
python -B "$stage/verify.py" $assets $pose $assets
python -B "$stage/sheets.py"
python -B "$stage/sheets.py" --posed
```

The verified output is work/phase4a/review-assets. The verifier matched its GLBs byte for byte against the review input at work/phase4a/assets. The full stock archive SHA-256 is 857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706. The review palette SHA-256 is 926c3f1e29d4738b28033c197e71b5db91992c5179f2b6781477ed76971c201d.

Stop for manual asset approval. Phase 4B and in-game validation remain pending.
