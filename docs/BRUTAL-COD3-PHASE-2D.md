# Phase 2D offline asset review

The selected Chambois Panzergrenadier has a closed left elbow and no visible left hand at LOD2, LOD3 or LOD4. The assembled review uses head 1, gear 2 and helmet 3, a combination recorded for the Kar98 actor in the earlier Chambois stock-body inventory. These are private local derivatives of the owned game archive.

Before and after (private output) · Front, side and rear (private output) · Three LODs (private output) · Weights, skeleton and posed inspection (private output)

## Source and stock reconstruction

The source is the playtest installation's game/sp/chambois/char.cod. The SHA-256 of both the installed file and the backup in original/char.cod is 857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706. The local tools/kapf tree had no diff against enhanced-v0.6.4. The extraction used kapf, apkf, xemesh and xetex. The original, damaged archive and full native metadata are local files.

Before the body edit, the exporter decoded every 60-byte vertex and triangle into a sidecar, serialized the CPU description as big-endian words, then read the saved data back and rebuilt the CPU and GPU payloads. The template zeroes all active vertex and index bytes. Each original MESH matched byte-for-byte, including packed normals, UVs, weights, palette slots and native padding. Reinserting it produced the exact original decompressed APKF block with its original relocation and import tables. Each stock GLB imported in Blender with 92 joints and exactly 3,368, 878 and 306 faces respectively. Each LOD has its own 13,264-byte SKEL file and distinct SHA-256. The head-and-hand reader also round-tripped the CPU words and every native vertex and index stream before changing index selection.

## Geometry

| LOD | Original body faces | Wholly inside / mixed | Kept original faces | Clipped source faces | Removed whole faces | New cap faces | Final faces | Active / allocated vertices | Separate hand faces removed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 3,368 | 195 / 131 | 3,091 | 28 | 249 | 28 | 3,162 | 1,944 / 2,044 | 421 |
| 3 | 878 | 40 / 33 | 818 | 12 | 48 | 12 | 848 | 598 / 612 | 98 |
| 4 | 306 | 15 / 11 | 288 | 0 | 18 | 4 | 292 | 315 / 324 | 54 |

The classifier maps native palette slots to skeleton indices, skips zero weights, and walks descendants of bone 10. Native hit location 9 is separate from this skeleton index. LOD2 and LOD3 clip the sleeve 0.5 native units beyond the bind elbow along the forearm axis. New sleeve intersections interpolate the original UVs and tangent frame and attach to the upper arm. LOD4 uses its existing four-corner sleeve ring. Its furthest corner lies 1.38 native units beyond the elbow. This preserves the stock low-detail silhouette and weights. Each cap has outward winding, a slightly recessed center and its own UVs and normals. The brown cut surface samples the stock body atlas. All three native material bindings survive.

Native buffer allocations and all untouched vertices stay in place. The writer reuses discarded vertex slots for the seam and cap, writes active index lists and updates native triangle counts, draw counts and index-buffer byte lengths. Unreferenced stock bytes remain in spare buffer space. The surviving original faces retain their original indices and exact vertex attributes. The source-face IDs, seam indices and reused slots are in geometry.json (private output).

## Changed native resources

| MAIN block | Body MESH | Head-and-hands MESH |
|---|---|---|
| 7 | c_pnzgren_ng_body1_lod2.c_p | c_wrmchttth_head1_lod2.c_pn |
| 8 | c_pnzgren_ng_body1_lod3.c_p | c_pnzgren_ng_lod3_head_1.c_ |
| 9 | c_pnzgren_ng_body1_lod4.c_p | c_pnzgren_ng_lod4_head_1.c_ |

The head-1 MLTI in each block resolves to the corresponding MESH. Nonzero bone influences isolate the left hand as a separate set of complete triangles. A second check based on position independently recovers the original face, eyes and right-hand triangle lists. Every head vertex byte survives. Gear and helmet resources are stock.

Of 431 APKF entries, six differ. Masking those six payloads restores exact decompressed source blocks. All SKEL, MAT, MLTI, texture and registry resources, bounds, pointers, name pools, relocation and import tables match. Blocks 7 and 8 were compressed in the source. Their replacement payloads are appended as aligned, raw KAPF blocks, with the original table's offset and stored-size fields updated. Block 9 uses its existing raw allocation. Old compressed bytes are inert. The original directories, bank limits and resource identities are retained. The candidate archive is at damaged/char.cod. Its SHA-256 is ae6dd7101164c6c3d77dbb5f1992a987d39fa8969354331d1b731a20c9a2e470.

## Visual and automated checks

Blender imported the body exports, skinned them to their original ordered hierarchies, and rendered both the isolated body and the assembled outfit. Inspection covered neutral front, side and rear views, the exposed elbow, native triangle edges, the forearm weight field, and two shoulder/elbow test poses per damaged LOD. The posed views exercise the joint chain with authored rotations. The isolated body intentionally ends at the neck and cuffs. In the complete outfit the head bundle supplies the head and hands. The two equipment items offset from the belt in the closer bind-pose views are also present in the stock assembly.

The body proportions, camouflage, helmet and silhouette are consistent with the stock resource assembly. Prior Chambois captures show the character at distance or behind smoke and overlays. They do not support a precise visual match to native lighting or equipment placement. Workbench uses the extracted diffuse atlas and its own lights. Cloth, native shader effects, animation-driven gear placement and the stock death clips have not been evaluated in-engine.

The read-only validator checks both archived versions, resource identities, original skeleton bytes and hierarchy, declared buffer lengths, skin weights, valid indices, exact original faces outside the cut, distal sleeve extent, and seam closure. It requires two oppositely wound edges with identical positions and skin weights along every cap edge. It independently checks the surviving companion triangles. Machine-readable validation results (private output) include per-LOD hashes and relocation/import counts.

## Review boundary

The validated combination covers the body and head-1 companion at LOD2–4. Other head variants can supply their own hands. The archive uses stock resource names and has no per-actor selection mechanism. The Blender poses and native byte comparisons establish offline geometry and rig preservation. Game archive loading, native death animation playback and live LOD switching remain unverified. The work stops at this private review checkpoint.

[Reusable tools and reproduction instructions](../tools/brutal_cod3/Usage.md)
