# BRUTAL COD3 Phase 2F checkpoint

Phase 2F reached technical validation at `ed29f6a`. One mature Chambois Panzergrenadier corpse accepted independently registered damaged body and head-1 resources. The native renderer submitted both damaged resources at LOD2, LOD3 and LOD4. The first captured damaged color submission used a byte-identical copy of all 92 pre-bind matrices. Other actors retained their original model slots, and the original animation tree was freed and its full entity handle retired on native mission restart. All 22 repository regression checks passed at this checkpoint.

A stock corpse also changed the same 34 facial matrices before any bind. A very early experimental bind showed changes in that range through tick +120, so visual continuity for early-death replacement remains unverified.

## Controlled preview

The private preview used the existing stock and modified LOD2 outfits with the same captured corpse pose, camera and studio lighting. Each outfit used head 1, gear 2 and helmet 3. The captured corpse wore gear 1. The left forearm and hand are absent in the modified view and the capped elbow is visible. The right hand, head, helmet, shoulders and visible kit align with stock. The exposed cap is faceted at close range. The full-body PNGs differed at 22,714 of 1,075,200 pixels, all within the edited arm region.

This fixed-pose offline comparison establishes geometry and visible alignment for the tested preview. Live visual acceptance remains pending because the earlier native capture was obstructed. The preview does not exercise the live transition, native lighting or equipment dynamics.

Use the existing privately generated Phase 2D outfit exports described in `tools/brutal_cod3/Usage.md` and the saved `phase2f-prebind-92.bin` dump from the successful model replacement replay. The recorded palette SHA-256 is `926c3f1e29d4738b28033c197e71b5db91992c5179f2b6781477ed76971c201d` and matches the first captured damaged palette. The script loads both exports, validates their posed joint positions against the recorded data and writes four PNGs plus input and camera metadata.

```powershell
blender -b --factory-startup --python-exit-code 1 --python tools/brutal_cod3/preview_corpse.py -- PRIVATE_ASSET_ROOT PRIVATE_PALETTE_FILE PRIVATE_OUTPUT_ROOT
```

Keep the models, archives, palettes, renders, clips and raw runtime traces in the private diagnostic workspace.
