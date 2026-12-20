# Phase 3I.3 • Private Laison runtime review

Baseline d52498d on feat/brutal-cod3-phase3i. The native renderer still uses the approved render-local buffer replacement, mature-corpse comparison, owner checks, selection epoch and D3D11 retirement path. The default is off. The test only enables the feature in an isolated session by writing the existing numbered control file.

## Private Laison profile

Laison has 148 stock MESH and 76 stock MESHFILE identities. The Chambois profile expects 90 and 64 before six additions. A Laison-specific profile requires the loaded Laison campaign module and a 154-entry native mesh registry. It searches only the final six rows for the expected aliases and keeps the original uniqueness, shared skeleton, 92-bone, submesh, part, packet, palette and ownership checks. Depth replay retains candidate stock attribution before selection. Actual replacement continues to require the selected full handle and matching epoch.

The private package reuses the established archive builder with Laison block locations and bank limits. It uses six stock-like aliases as native compatibility records. The existing independently owned payload supplies the damaged geometry. The packer retains stock identities and compares original dependencies, imports, CPU and GPU payloads where required. It verifies all original bank limits and rereads the output. The original Laison character archive stays untouched.

| Verified input or output | SHA-256 |
|---|---|
| Original Laison chars.cod | c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f |
| Private alias package | 1518b39fc095dba53e52edd8bf15a4e84aa629ea1036a826bc821ebe4dcc94f3 |
| Existing host geometry | 4f1a3d423186e0cd22f43cabc84eadbf6910c50b077de68590466aa61124e9c8 |

The session uses a separate copy of the character archive and private executables, DLLs, settings, saves and logs. The other game files are immutable hardlinks to the private stock installation. The launcher checks the input digests before using them. It sends WM_CLOSE through the existing window path. It leaves console quit out of the replay.

## Runtime evidence

- stock-alias loaded and rendered Laison with the private package and no substitution. It exited with code 0. All 181 timed decal creations expired naturally.
- restart-active verified native alias, registry and shared-skeleton links. Stock body color replay before selection was missing from this observer revision. The trial ended normally through window close while substitution was still unobserved.
- laison-validated used the Laison depth replay attribution. Corpse 0000C16E qualified after 144 observed ticks and received actual body color substitution at LOD3 and LOD4 and head color substitution at LOD3. The first substituted body draw at tick 18045 submitted 2544 indices given 2634 stock indices. Epoch 1 was the only replacement epoch. All scheduled samples through tick +120 compared all 92 transforms with zero differences.
- Native restart ended the campaign generation. The epoch 1 resources entered retirement and reported GPU completion. Tree B5E81CB0 was freed and handle 0000C16E retired. This confirms retirement in the restart sequence. It leaves independent retirement during ordinary gameplay open.
- laison-validated returned to campaign gameplay and recorded 1,899 permanent decal creations before the restart request and 94 afterward. No lifetime expirations or fault markers were recorded. It exited through window close with code 0.
- The captured native LOD3 and LOD4 frames show tall grass across the character's position. These captures record the presentation but cannot establish visual continuity, equipment alignment or unaffected neighbors.

## Reproduction

Copy the authored Python files in this directory into work/phase3i3 beside the preserved private 3I.2 staging output and the original Phase 2F packer inputs. Run these from the directory containing work.

```powershell
python -B work/phase3i3/package.py work/phase3i3/laison-alias.cod
python -B work/phase3i3/prepare.py
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase3i3/compile.cmd
Pop-Location
python -B work/phase3i3/run.py stock-alias stock --timed
python -B work/phase3i3/run.py laison-validated restart
python -B work/phase3i3/run.py laison-close active
python -B work/phase3i3/run.py laison-toggle disable
```

Use new names for repeated sessions. The active close run reuses the verified executable from laison-validated and requests close as soon as the first substituted body color record appears. The disable run enables the existing collision-checked diagnostic camera and sends the existing off command five seconds after a body color replacement. Captures depend on visible native actors and camera geometry.

## Final checks

The toggle trial captured native LOD2 body and all three head surfaces for 000041A8. The first substituted body draw at tick 15153 used 9486 indices given 10104 stock indices. The head group used 7995 in place of 9258 on the modified surface and retained the 354 and 360 index counts on the other surfaces. All six scheduled pose comparisons through tick +120 matched all 92 transforms. At tick 15576 the existing control switched off. At tick 15577 the same handle, tree and runtime model submitted stock color packets with counts 10104, 9258, 354 and 360. The epoch 1 GPU cache retired. The camera returned to the player viewpoint on disable.

The separate active-close trial reached its bounded limit without a qualifying replacement. It closed normally with no active cache. All five sessions exited with code 0 through window close. No memory fault, fallback, device removal or GPU drain timeout was recorded in the tested sessions.

| Criterion | Result | Evidence |
|---|---|---|
| Native replacement at LOD2, LOD3 and LOD4 | PASS for sampled color draws | LOD2 on 000041A8. LOD3 body and head and LOD4 body on 0000C16E. The native parts can select different LODs. |
| Sampled native pose continuity | PASS | Both corpses matched all 92 matrices at ticks +1, +2, +3, +4, +12 and +120. |
| First presented frame and visual LOD continuity | UNVERIFIED | Native draw-triggered captures and a later LOD2 camera view are available. Grass obscured the early captures. No exact presentation identifier or clear, same-view transition was captured. |
| Character isolation | PASS for replacement attribution | Only the selected full handle and epoch logged replacement in each successful session. A visually matched neighboring control remains unverified. |
| Restart and native corpse retirement | PASS during restart | 0000C16E tree free and handle retirement plus successful GPU retirement for its epoch. Independent ordinary entity retirement remains unverified. |
| Window close with an active replacement cache | UNVERIFIED | Clean window close observed. The active-close trial did not produce an eligible selection and the successful trials had already retired their caches. |
| Stock restoration | PASS in trace | The same 000041A8 handle submitted all four stock color packets after off. The cache retired. Matched-view visual restoration remains unverified. |
| Timed and permanent blood decals and restart | PASS | 181 timed creations and expirations with substitution off. 1993 permanent creations in the restart trial, including 94 after restart. The toggle trial recorded a further 1593 permanent creations. |
| Regression suite | PASS | All 22 checks passed after the final build. Eighteen existing native binaries and four checkout Python tests. |
| Long-run leaks or stale references | UNVERIFIED | No confirmed leak or stale draw. The bounded tests do not establish device-wide resource accounting. |

The image outputs are Phase3I3-LOD2-camera.jpg and Phase3I3-native-lods.jpg. The second sheet contains the obscured LOD3 and LOD4 captures. Raw native packet, pose, selection and GPU logs are under work/phase3i3. The final regression log is tests/final-results.txt in that private directory.

Keep the implementation disabled by default. This is a review checkpoint. First-frame visual continuity, matched neighboring visibility, independent entity retirement and active-cache window-close remain open.
