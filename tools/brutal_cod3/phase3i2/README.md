# Phase 3I.2 • Replacement resource safety

The private build extends Phase 3I.1 from f5cff7a. The three Phase 3H branches and the protected release refs remain at their recorded checkpoints. Experimental substitution defaults to off and the existing pose safety stop remains active.

## Implementation

- `prepare.py` stages private renderer, actor, window and campaign-dispatch sources from the existing build inputs. The normal repository build keeps its original sources.
- The guest draw path validates the full entity handle against the live slot, corpse type, original model, tree owner and body or head part at packet emission. It stamps the capture with the selection epoch at queue time. The immediate host submission holds the selection lock and validates the capture epoch and cache owner before using geometry. A retired or repeated handle cannot authorize a stale selection. Unsupported draws use the stock path.
- `live_geometry.inc` keeps strong references to independently owned replacement buffers. Shared native meshes, textures, materials, animation trees and pose storage remain native responsibilities. The cache explicitly unbinds its own vertex views and index buffer and updates the renderer's state mirror. Replacement buffers remain outside the deferred host queue.
- Draw, swap and idle present process retirement. Retirement inserts a D3D11 event query and keeps the cache alive until GPU completion or device removal. The pool bounds outstanding retired batches and falls back if a new upload would exceed it. Campaign shutdown messages revoke the selection. Window close stops new replacements and attempts a bounded retirement drain before handing control to the existing host exit path.
- `run.py` sends the window-close message to the private game process in place of the campaign console command during automated validation. It records a timeout as a failure. The direct lifetime-agent test used the game's window-close handler through an OS message, with no scheduled campaign inputs. It did not use physical keyboard or mouse input.

## Shutdown controls

The lifetime agent used separate save paths and copies of each build. Stock, diagnostic with observer disabled and diagnostic configured with observer enabled each acknowledged `Com_Quit_f`. All three stopped producing frames and continued advancing audio. Each logged a guest breakpoint and none logged entry to `Kernel::Exit`. The process also remained alive after an OS window-close request reached the existing window handler in a separately launched diagnostic session. The enabled baseline did not record an attributed draw before quit. Restart was unnecessary to reproduce the console failure.

The narrow diagnosis is that console quit stalls before the host exit entry point. The direct window handler crosses a separate host teardown boundary. The last log line in the original direct test cannot distinguish network shutdown, log cleanup and `ExitProcess`. The stage's window hook produces a separate marker immediately before `ExitProcess` after the renderer, network and log steps return.

## Reproduction

From the directory containing work, with the original 3I.1 staging output and compiler/linker inputs available, run

```powershell
$tools = "work/COD3RECOMP-ENHANCED/tools/brutal_cod3/phase3i2"
python -B "$tools/prepare.py" work
Push-Location work/COD3RECOMP-ENHANCED/build
& ../../phase3i2/compile.cmd
Pop-Location
python -B "$tools/run.py" work new-timed --timed
python -B "$tools/run.py" work new-permanent
```

The cache test compiles with MSVC C++20 with the staged header and source include directory in the include path. It links d3d11.lib and runs with a WARP device and synthetic buffers. It exercises stale generation and epoch rejection, context unbinding and GPU completion without another draw. Build and run it outside Git. Raw game data, executables and screenshots stay private.

## Validation results

| Criterion | Result | Evidence |
|---|---|---|
| QA application shutdown | PASS | Both campaign sessions closed through WM_CLOSE and exited with code 0. The final session wrote phase3i2-host-exit.txt after the renderer, network and log steps returned. |
| Native console quit | FAIL | Stock and both diagnostic controls stalled after Com_Quit_f and before Kernel::Exit. The exact native wait and the earlier direct-window timeout remain unresolved. The launcher avoids console quit for QA. |
| Resource retirement without another draw | PASS on WARP | Bound synthetic replacement buffers were unbound and a queued GPU copy completed before the retirement event released the cache. Readback matched. |
| Generation and stale selection rejection | PASS in focused test | A valid tag selected the replacement. Both a superseded epoch with an identical handle and a reused slot with a different handle received stock behavior. Native slot generation change was separately observed in 6bf6192. |
| Stock campaign and mission restart | PASS | Both sessions rendered stock Laison and returned to the opening bridge after map_restart. The final build logged the campaign generation boundary with the observer disabled. Neither log contains a host fault or unhandled exception marker. |
| Timed decals | PASS | The intermediate safety build created and expired 1,276 timed decals. 53 creations followed the restart request. |
| Permanent decals | PASS | The final build created 1,750 permanent decals with no lifetime expiration. 63 creations followed the restart request. |
| Regression suite | PASS | All 22 checks returned zero. Eighteen existing native test binaries and four current Python tests ran in the private test directory. |
| Active replacement teardown and leak detection | UNVERIFIED | Private campaign runs kept substitution disabled. GPU ordering and release were exercised with synthetic resources. Live replacement across mission transitions, device destruction, native allocation return and long-run leak checks remain open. No leak was confirmed. |

Final executable SHA-256 9a0e733b0f04224d295750048f170fa3c5c546278cbde2a760f289ed3b8fc2a6. Confirmed equal in the final permanent session. The timed session used the earlier ownership and retirement build before the explicit window and campaign-dispatch hooks. Private logs are in work/phase3i2. The shutdown matrix logs are preserved under shutdown-controls. The inspected screenshots are collected in outputs/Phase3I2-stock-restart.jpg. They demonstrate stock rendering and restart. No experimental geometry was enabled for these sessions.

The Laison character archive retained its SHA-256 of c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f. Stop at this checkpoint for review before Phase 3I.3.
