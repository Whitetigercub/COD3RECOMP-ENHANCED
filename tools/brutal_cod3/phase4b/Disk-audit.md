# COD3RECOMP workspace disk audit

Read-only inventory taken before staging Phase 4B. The D: session workspace contained 160,713 files across 611.257 GiB of logical length. The six linked COD3 worktrees on C: added 0.121 GiB, for 611.378 GiB total. Deduplicating NTFS file identities reduced the measured file-length total to about 140.058 GiB. This second number still includes the uncompressed length of compressed files. Five legacy private save directories denied enumeration. The inventory excluded their contents and skipped reparse points. It was limited to this session workspace and the six linked COD3 worktrees.

| Largest trees by logical length | GiB |
|---|---:|
| work/phase3a | 162.816 |
| work/phase2f | 158.615 |
| work/test-lab | 136.519 |
| work/campaign-validation | 45.828 |
| work/phase3g1-manual | 12.227 |
| work/phase3h | 12.149 |
| SP-V4-67aca45 | 7.300 |
| work/phase3g6 | 7.253 |
| work/phase2b-alias | 6.553 |
| work/phase2e-runtime | 6.020 |

The scan found 92 game roots. The 162.371 GiB Phase 3A private game collection and the 64.120 GiB and 63.789 GiB Phase 2F integrity and dynamic collections account for much of the apparent duplication. Most game data is hardlinked. Their directory sizes cannot be used as reclaim estimates. The Phase 3I.3 alias install also shares immutable files with Phase 3H compatibility and retains its separate Laison character archive.

| Cleanup candidate | Reclaim estimate | Evidence and preservation constraint |
|---|---:|---|
| Phase 3H pose and lifetime game directories | 7.425 GiB | Both trees contain 424 independently allocated single-link files each. Relative file names and sizes match the compatibility copy. The title image and two mission character archives match by SHA-256. Keep their tests, reports and session evidence. Additional full-copy checks may be useful before deletion. |
| One Phase 3I.3 active QA executable copy | 0.218 GiB | The laison-close and laison-validated executables match by SHA-256. Keep the validated executable referenced by the replay runner and preserve both sessions' evidence. |
| Six prior worktrees | 0.121 GiB logical total | Phase 2E, 2F, the older Phase 3A checkout and the three Phase 3H audit checkouts. Preserve their refs and inspect status before any checkout removal. The small space saving makes these low priority. |
| Earlier diagnostic builds and frame captures | Unquantified | campaign-validation/phase2e-frames is 5.062 GiB logical. PDBs total 6.340 GiB logical and logs 3.465 GiB. Preserve named runtime evidence and rebuild inputs before considering cleanup. |
| Temporary files and private saves | Unquantified | The scan found no meaningful accessible .tmp subtotal. Legacy sandbox-private save folders and other nonstandard scratch names still need case-by-case review. |

The two measured high-confidence candidates total about 7.64 GiB. No cleanup was performed. Phase 4B reuses the Laison alias installation instead of creating another copy.
