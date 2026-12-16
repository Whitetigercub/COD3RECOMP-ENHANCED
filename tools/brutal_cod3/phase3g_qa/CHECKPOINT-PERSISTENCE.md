# Phase 3G.6 checkpoint persistence

## Baseline and isolation

Stock campaign data came from the private stock capture. The unmodified
SP observer executable was the archived Test Lab runtime, SHA-256
`accc0b8b970ed783df9593e377f63e319d0f6060b19f1a3ae7dc4d76b241e0a1`.
No map, gameplay code, renderer or assets changed. All sessions ran under
the same Windows user and native offline profile. The native save root
defaults to the executable's adjacent saves directory. COD3_SAVES changes
only that root. LOCALAPPDATA was local to each session for cache isolation.
A write probe succeeded in each private root. No installed or personal save
directory was mounted or written. The existing private Chambois fixture was
copied into a seed backup and then copied again for each working session.

The monitor records relative filenames, byte size, UTC modification time
in nanoseconds since the Unix epoch, and SHA-256. It samples four times per
second. This captures observed file changes and the exit snapshot without
claiming a trace of every filesystem call. Game logs show the content
enumeration and native menu actions.

## Positive control

Continue from the same existing Chambois seed loaded Chambois whether
the launcher used the default directory or redirected saves. Both runs
first reported the player at approximately (-904,-4405,-278). The built-in
test launcher therefore does not categorically prevent reading saves.

A separate default-path run used the same private seed and loaded
Chambois. Restart Checkpoint was visible. Save Last Checkpoint opened
with Cancel selected. The native capture after Up showed OK selected
before the scheduled A press. Within the observation window the
existing campaign container was rewritten with the same bytes.
The display-name sidecar timestamp also changed.

| File | Before UTC mtime ns | After UTC mtime ns | Size | SHA-256 before and after |
|---|---:|---:|---:|---|
| COD3_SaveSPV1.0 | 1797246543779035400 | 1797425863875147800 | 6928 | 19bdec555227e142896049c8507c5bd0f402dfe08280a35ab15e733019b0929e |
| displayname.txt | 1797425745990459800 | 1797425863874147400 | 28 | 5fef5f36a0e2137004802b82acd997c6842f3cb3909a8555ecb2cac216a3bb04 |
| options-sp.bin | 1794497635666007000 | 1794497635666007000 | 52 | 3698a24d3e09b1a2028724c99f31ce1e3811d1b9355085fd75c691db8f4e9f03 |

The display-name row uses the value just before save. The game also
touched that sidecar during the initial Continue enumeration. The console
quit request was queued, but the timed control still needed process
termination. The writes occurred before termination. This checks file
persistence across process lifetimes, with graceful exit unverified.

## Reproduction

From the repository root with Python 3.11, use the archived private
work/test-lab layout. Each case name must be new.

```powershell
$qa = 'tools/brutal_cod3/phase3g_qa/observe_save.py'
$seed = '../test-lab/verify-sp28-stock/saves'
$load = '5:start 8:a 35:down 38:a 42:a'
python -B $qa qa-default --seed $seed --pad $load --seconds 73
python -B $qa qa-redirect --seed $seed --pad $load --seconds 73 --redirect
python -B $qa qa-save --seed $seed --pad "$load 72:start 74:down 75:down 76:down 77:down 79:a 82:up 123:a" --shots '73 78 81 85 105 126 134' --commands '139:quit' --seconds 145
python -B $qa qa-cold-1 --seed ../phase3g6/qa-save/saves --pad $load --seconds 73
python -B $qa qa-cold-2 --seed ../phase3g6/qa-save/saves --pad $load --seconds 73
python -B $qa qa-laison --map laison --pad '5:start 8:a 48:ly+/4 55:ly+/4 64:ly+/4 72:ly+/4 82:ly+/4 95:start' --shots '45 55 65 75 85 96 101' --seconds 108
```

Check the save screenshot at 85 seconds before the scheduled 123-second
confirmation. If the highlight or dialog differs, end that private test
before confirmation. Do not copy personal profiles into the trial.

## Assessment

Both cold launches from copies of the rewritten Chambois container used
Continue without spmap, loaded Chambois and entered at (-904,-4405,-278).
They settled near (-898,-4437,-281). Both had the same campaign payload
hash before and after the run. This demonstrates save update and cold
resume on the tested stock runtime.

Laison fresh starts used spmap to select the mission and ordinary movement
controls afterward. The initial straight route advanced from
(-7357,12384,467) to (-6262,9141,424). The alternative route with the opposite
turn and the forward route did not establish a native checkpoint. The
pause menu hid Restart Checkpoint in those runs and each monitored save
folder contained only options-sp.bin. An additional foreground run loaded
the normal gameplay view; desktop input interrupted the attempt to
operate it. No equivalent manually progressed checkpoint or manual save
comparison was completed. These observations distinguish mission movement
from a saveable checkpoint. They do not prove that no checkpoint exists
later in Laison.

The narrow confirmed failure is upstream of writing a Laison checkpoint:
the tested routes did not expose a native checkpoint to save. The known
Cancel default is also a real automation hazard. The positive control
demonstrates that the tested profile, permissions, both save paths and
automated menu inputs can support persistence. It does not exclude
map-specific or mission-entry-specific behavior after a checkpoint is
reached. No save-system defect was confirmed. Later Laison persistence is
open and is independent of renderer compatibility work.

All 22 regression checks passed using the 18 existing C++ test binaries
and four current Python tests.

The river-bank-directed follow-up reversed the earlier unsuccessful
turn and reached (-6061,12294,503). Restart Checkpoint was still hidden.
This was a separate route test, with no change to the mission rules.
