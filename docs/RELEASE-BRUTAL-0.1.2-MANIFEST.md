# BRUTAL COD3 V0.1.2 — Packaging Manifest (release candidate)

Status: **RC1 single-player release candidate.** This archive ships the
single-player build only. `CoD3MP.exe` is **excluded**: the on-disk binary
is the older 2026-12-15 build, not rebuilt with the V0.1.2 changes, and is
therefore stale/unverified for this release. No multiplayer parity is
implied. No commits, tags, or pushes.

Baseline: `main` @ `eb9757798fa30766b8d6966e6750c25d09898d35`, with the
uncommitted Phase 2.1–2.7 work in the tree (docs-only changes this stage:
below).

## Ship these files (explicit list — never copy a whole folder)

From `build\CoD3Host\`:

| File | Notes |
|---|---|
| `CoD3.exe` | Current instrumented build, 241,490,432 bytes. Verified linked (`EXIT=0`, Phase 2.7 audit). **PE Machine `0x8664` (AMD64/x64), verified by PE-header inspection (Phase 2.8 final packaging verification).** |
| `CoD3MP.exe` | **EXCLUDED from RC1.** Older 2026-12-15 build, not rebuilt with V0.1.2 changes; stale/unverified for this release. (PE Machine `0x8664` x64, but currency not verified.) |
| `brutal-assets\prepare-brutal-assets.exe` | 26,092,400 bytes. **PE Machine `0x8664` (AMD64/x64), verified.** Installed by CMake to `brutal-assets\` (`CoD3Host/CMakeLists.txt:125-158`). Required for active QA / asset preparation; missing helper → stock fallback. |

From the existing install folder `E:\Games\COD3-Enhanced-0851-Playtest\`
(FFmpeg DLLs are **not** emitted by the build):

| File | Notes |
|---|---|
| `avcodec-62.dll` | 91,620,864 bytes. **PE Machine `0x8664` (AMD64/x64), verified.** |
| `avutil-60.dll` | 3,021,824 bytes. **PE Machine `0x8664` (AMD64/x64), verified.** |
| `swresample-6.dll` | 747,008 bytes. **PE Machine `0x8664` (AMD64/x64), verified.** |
| `FFMPEG-LICENSE.txt` | Ship alongside the DLLs. |

From the repo:

| File | Notes |
|---|---|
| `README.md` | Corrected this stage (V0.1.2 headline, 12-map table, Mayenne Not yet, eight-corpse limit). |
| `docs\RELEASE-BRUTAL-0.1.2-NOTES.md` | Release notes (new this stage). |
| `docs\RELEASE-BRUTAL-0.1.2-MANIFEST.md` | This file. |

## Exclude (build-directory and QA leftovers — none of these ship)

- `*.pdb` (e.g. `CoD3.pdb` ~565 MB)
- `CoD3JollyQA.exe`, `CoD3JollyWMTrace.exe` (diagnostic hosts)
- `CoD3Recomp.ini` (48-byte QA enablement leftover in the build dir: dismemberment forced on — must NOT ship; players/users get defaults, `experimentalDismemberment = false`, `settings.h:200`)
- `game.path` (points at the E: install)
- `*.log`, `recomp*.log`, `brutal-cod3.log`, `phase3f-draw.log`
- `screenshots\`, `captures\`, `build\phase25-qa\` artifacts
- `phase24_qa.py`, `phase25_qa.py` QA scripts in `build\CoD3Host\`
- `cache\brutal-v011-7\` (generated at runtime by the helper; never ship a prebuilt cache)
- `game\` (the user's own Xbox 360 dump — never included)

## Runtime-generated (not packaged)

- `cache\brutal-v011-7\` — created on first launch by
  `brutal-assets\prepare-brutal-assets.exe` (or a PID/tick-suffixed sibling
  if the canonical dir is invalid). Missing/failed helper → stock archives,
  no crash (Phase 2.4 fallback PASS, all 12 maps).
- Saves and shader caches live beside the executable as configured by the
  user; the package ships none of them.

## Suggested packaging commands (run only after approval)

Stage into a clean folder with **explicit file copies** (no recursive copy
of `build\`):

```powershell
$stage = 'D:\other stuff\CodexProjects\BRUTAL-COD3-V0.1.2-rc1'
New-Item -ItemType Directory -Force "$stage\brutal-assets" | Out-Null
$repo = 'D:\other stuff\CodexProjects\2026-12-02\files-pasted-by-the-user-cod3recomp\work\COD3RECOMP-ENHANCED'
Copy-Item "$repo\build\CoD3Host\CoD3.exe" $stage
Copy-Item "$repo\build\CoD3Host\brutal-assets\prepare-brutal-assets.exe" "$stage\brutal-assets"
Copy-Item 'E:\Games\COD3-Enhanced-0851-Playtest\avcodec-62.dll' $stage
Copy-Item 'E:\Games\COD3-Enhanced-0851-Playtest\avutil-60.dll' $stage
Copy-Item 'E:\Games\COD3-Enhanced-0851-Playtest\swresample-6.dll' $stage
Copy-Item 'E:\Games\COD3-Enhanced-0851-Playtest\FFMPEG-LICENSE.txt' $stage
Copy-Item "$repo\README.md" $stage
Copy-Item "$repo\docs\RELEASE-BRUTAL-0.1.2-NOTES.md" $stage
Copy-Item "$repo\docs\RELEASE-BRUTAL-0.1.2-MANIFEST.md" $stage
# Add CoD3MP.exe here only if MP ships in this release.
Compress-Archive -Path "$stage\*" -DestinationPath 'D:\other stuff\CodexProjects\BRUTAL-COD3-V0.1.2-rc1.zip'
```

Then verify the zip contains exactly the staged list (no `.pdb`, `.ini`,
`game.path`, logs, or caches) before publishing.

## Verification referenced by this manifest

- Executable architecture **verified x64**: `CoD3.exe`,
  `brutal-assets\prepare-brutal-assets.exe`, and all three FFmpeg DLLs are
  PE Machine `0x8664` (AMD64) by header inspection (Phase 2.8 final
  packaging verification).
- Dependency caveat (unchanged, unresolved): `CoD3.exe` imports
  `D3DCOMPILER_47.dll`; its availability on a clean Windows installation
  remains **unverified**. It is an OS-provided component and is not shipped.
  All other imports are OS components; the CRT is statically linked (no
  VC++ redistributable needed), and the three shipped FFmpeg DLLs close the
  dynamically-loaded FFmpeg chain.
- Regression `TOTAL 23 FAIL 0`; host build `EXIT=0` (Phase 2.7 audit, re-run clean)
- Python syntax OK (`phase25_qa.py`, `sendkeys.py`)
- Stock `chambois\char.cod` SHA-256 `857a2e14…97f9706` unchanged
- 12 profiles only (`chambois, laison, blkbrn, falaise, stbert, crssrds,
  mace2, island, fuelplnt, nightd, forest, hostage`); `mayenne`, `saint_lo`,
  Hostage `Offx` excluded — no profile added this stage
- NOT VERIFIED items are disclosed in `docs/RELEASE-BRUTAL-0.1.2-NOTES.md`
  and are **not** upgraded by this manifest.
