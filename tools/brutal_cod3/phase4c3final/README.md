# Phase 4C.3 — Character Blood Decals

The private SP build uses the existing Enemy Wounds damage hook for a single Character Blood Decals feature. The tracked stock build adopts the new name and retains its previous renderer. Old profiles can still load `enemy_wounds`. New saves write `character_blood_decals`.

## F11 settings

Open **Gameplay → Blood & Gore** in the private build.

| Setting | Default | Range |
| --- | --- | --- |
| Character Blood Decals | Off | Off / On |
| Character Blood Decal Size | 1.0× | 0.5×–3.0× |
| Randomize Character Blood Decal Size | Off | Up to ±20%, capped at the size range |
| Character Blood Decals Per Character | 5 | 1–16, capped by the global limit |
| Character Blood Decals Global Limit | 60 | 1–60 shared across characters |
| Character Blood Decal Lifetime | 0 seconds | 0–600, where 0 keeps decals until owner cleanup or eviction |

Size and variation affect new decals. Lowering a capacity prunes the oldest marks as needed. Character capacity and lifetime are independent of world decal settings. The existing world decal pass retains its own budget.

## Rendering and compatibility

The Enemy Wounds audit found an existing torso bullet-hit path with five bone-following marks for a living enemy and a fixed 12-enemy capacity. The private build keeps the existing gameplay filter. It projects eligible hits onto the closest compatible posed face of the jacket and clips the mark across connected mesh triangles. Points on the patch follow the original skinned triangle vertices. The depth test and original skeleton remain in use. The exporter restricts all three LOD tables to triangles retained by all five approved geometry variants. An unsupported living character uses the original bone-following mark through the same capacity and configuration. It clears on death as before.

The private surface path recognizes the supported Panzergrenadier in Chambois and private Laison. It requires a matching native body draw and validates the entity generation, model and animation-tree ownership. It drops a pending hit when it cannot find a valid anchor or safe fallback. The F11 Test Lab button requests a diagnostic mark through the same rendering path. Test marks and native hits share the same pool.

## Private build

Copy these tools into `work/phase4c3final` beside the prepared Phase 4A, Phase 4 surface and Test Lab inputs. The previous surface build must have generated its private source and link response first. Use the same toolchain as the baseline.

~~~powershell
python -B work/phase4c3final/pack.py
python -B work/phase4c3final/prepare.py
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase4c3final/relink.cmd
Pop-Location
python -B work/phase4c3final/run.py capacity --capacity-replay --per-character 7 --global-limit 12 --settled --legacy-setting --region left-leg
~~~

Each run creates a private profile and checks the existing Test Lab archive hashes before launching. The scripts generate private skinning tables locally. Game archives, generated geometry, binaries, saves and captures stay out of Git.

## Validation at the review checkpoint

- The private SP executable compiled and linked. All 22 existing checks passed, including the hitmarker check on this run. The previously reported intermittent hitmarker result still applies. These checks cover existing behavior. The private live runs below cover the new decal backend.
- The legacy profile key enabled the same feature. The capacity replay submitted seven simultaneous LOD2 patches on handle `00004213` at tick 5400. Two older patches kept size 1.0× and five newer ones used 1.8×. As additional actors entered the shared pool, older marks left that handle before death without an owner-release event, consistent with the 12-decal global limit in this run.
- In the native-hit replay without diagnostic stamps, the runtime created surface patches from qualifying damage events at LOD4, with per-hit sizes of 1.206× to 1.662× sampled on handle `00004278` at a 1.4× setting with variation enabled. Character lifetime expiration and invalid-owner cleanup were logged.
- Permanent world decals were created in the capacity replay. The native-hit replay created eight-second world decals and logged their expiration. The normal window-close path reached the renderer exit drain. The replay issued `map_restart`, but a new checkpoint load was not verified from that command.
- Offline geometry validation found 1084, 158 and 77 retained source faces at LOD2, LOD3 and LOD4. Live visual acceptance across all three LODs and all five variants remains open.
- Private Chambois archives matched the expected SHA-256 values before all launches. `char.cod` matched `78ade44f28f4d88216ce1fd1d554947cc46a77dff4c33c071645149a4af1faaa`. `zn01.cod` matched `5679f296f892d52edcf7755ac308f463bd95f2e674db9000421cf052aab6f763`.

The focused ragdoll replay kept one LOD2 test mark on handle `00004213` and tree `B5DC0700`. It submitted 294 vertices while the actor was alive and again after native ragdoll activation at tick 6646 and conversion to a type-13 corpse. The same mark remained visible after the left-leg geometry substitution at tick 7116. The sampled frames at 10:05:00 and 10:05:07 show the jacket during the transition and after settling. The latter also shows world blood on the floor. Gameplay-driven placement and ragdoll persistence were exercised in separate cases. A close-up of a single native hit from impact through ragdoll remains useful for manual review.
