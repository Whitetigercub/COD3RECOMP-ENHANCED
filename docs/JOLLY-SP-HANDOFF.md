# Jolly Soldiers V1.1 (campaign) — handoff for Sol

Checkpoint: `05068f4` on `feature/jolly-soldiers-sp` (from main `b8a0cc4`).
MP V1 is merged and unaffected in behaviour (engine moved verbatim; both
targets build). **The SP prototype is not visually confirmed.** Read this
before continuing; do not spend more cycles on the polling approach
(below) — it was tried and ruled out with evidence.

## What works (verified in-engine, SP Chambois, stock archives)

- **SP twin hook found**: MP `sub_82446AB8` ↔ SP `sub_8242F0C0`
  (tools/mpmatch reversed: instruction similarity 0.977, runner-up 0.178).
  Hooked in `CoD3Host/jolly_soldiers.cpp` (SP only): enumerates model
  lists exactly like MP (models at list+20, count at +16; per model:
  output count +32, names +36, found-count +40, found +44). Registration
  logs real names, e.g. `c_uspriv_ng_helm1_lod2.c_uspriv_ng_Lod2_helm1`
  at `A5DF8140`.
- **SP guest heap range trap**: SP heap pointers sit at `0xA1EE…`/`0xA5DF…`,
  above MP's `0xA0000000` checks. `JollyMeshBuffer`/`JollyReadText` use
  `< 0xC0000000` (Coop::Valid range). Copying MP range checks verbatim
  silently rejects everything — this cost several runs.
- **Swap applies**: SP US Lod2 set built (461 verts / 2544 indices),
  descriptor readback `MeshBuffer ok vbuf 48000000`, both registered
  Lod2 instances swapped. Log lines:
  `jolly: c_uspriv_ng_helm1_lod2... (SP US Lod2) ... now draws the custom Santa hat`.
- **Converter**: `tools/jolly/convert_hat.py --archive sp/chambois/char.cod
  --block 8 --mesh-prefix c_uspriv_ng_helm1_lod2 --auto-fit` produces
  `CoD3Host/jolly_hat_spuslod2_data.h`. SP US helmet differs from MP
  (631 verts, jaw/neck skinning, 9 palette slots) — transfer is per-mesh,
  all hat verts landed on `bip01 helmet`. Duplicate MESH entries in
  char.cod blocks are handled (first match wins).
- **Frame call**: `JollyFrame(base)` from coop.cpp's `sub_82535E80` hook
  (SP only, runs every frame). F11 checkbox restored in the SP Gameplay
  tab (exact tooltip preserved); MP copy stays in the Multiplayer tab.

## The blocker (evidence, verify-spjolly13/14/15-close sessions)

No red hats in any campaign screenshot at 5–25m soldier distances, and
**zero** renderer mesh-texture matches for the SP hat buffer
(`48000000` → key `20000000` never logged). Two live hypotheses:

1. **LOD selection**: SP soldiers at those ranges draw Lod3/Lod4 meshes
   (registered but override −1 in the prototype), so the swapped Lod2
   buffer is simply never drawn. MP drew Lod2 at 150u (3.8m); SP
   thresholds are unmeasured — the close-teleport run (hops to ~2m
   expected) still showed stock helmets, which weakens but does not
   kill this theory (teleport positions were guessed; no soldier may
   actually have been within Lod2 range).
2. **SP draw path doesn't consume our descriptor**: SP character draws
   may read VB/IB from a per-actor surface struct copied at bind time
   (actor model at `entity+508`, cf. tools/brutal_cod3/bind_corpse.inc),
   not from the enumeration mesh struct we swap. In MP the enumeration
   struct is the drawn one (proven); in SP this is unproven either way.

## Ruled out (don't retry)

- Actor polling via `Coop::EntityAt` + `ModelSlot`: alive AI soldiers
  are type 7 (not 11), and `ModelSlot` offsets (e+556 / e+984) return
  nothing valid for AI actors in solo (509 entities scanned, 0 valid
  slot resources). That API is for player puppets set via G_SetModel.

## Next steps for Sol (in order)

1. **Force a guaranteed Lod2 draw**: place the player <2m from a US
   soldier (e.g. noclip/teleport onto a kneeling squad member at spawn,
   verified by eye in shot) and watch for (a) red hat, (b) a
   `mesh texture ... 20000000: made` log line. That single observation
   discriminates hypothesis 1 vs 2.
2. If (b) never fires at point-blank: trace which struct the SP
   character renderer reads VB/IB from (actor model at entity+508 →
   parts; compare with the enumeration mesh at found[]). Swap there
   instead, or patch both.
3. If texture matches but colours are wrong: SP material slot layout
   may differ from MP's (slots 5+4 assumption came from MP logs);
   use the renderer's first-draw slot dump to pin the diffuse slot.
4. Only then expand: SP US Lod3/Lod4 sets (converter jobs ready:
   block 9 prefixes `c_uspriv_ng_helm1_lod3/lod4`), pnzgren sets
   (block 8/9/17-style prefixes per `tools/brutal_cod3/outfit.py`),
   checklist in the V1.1 brief §6/§8.

## Repro

SP stock run (no graybox, no script/map changes):

```
CoD3.exe (build/CoD3Host) + game.path -> private-game-station
COD3_MAP=chambois,14  COD3_PAD="5:start 8:a"  COD3_COOP_SHOTS=...
COD3_CMD="24:god;55:noclip;60:setviewpos ...;150:quit"  ini jolly_soldiers=1
```

Sessions: `verify-spjolly13` (swap applied, no draw), `verify-spjolly15-close`
(teleport hops, still no draw). MP regression: launch_lab verify still
passes with the shared engine (hats on/off via flip hook).
