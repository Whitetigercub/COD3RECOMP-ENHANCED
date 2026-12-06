# Using the private COD3 mesh tools

Use Python with NumPy and Pillow. Use Blender in background mode for the review renders. The native readers come from tools/kapf in the enhanced-v0.6.4 checkout. Set COD3_KAPF to the absolute path of that directory for a different installation. Run Python normally with assertions enabled.

## Export another body

From the repository root, pass an owned archive, its MAIN block number, unique native MESH and SKEL name prefixes, and a fresh output directory. The optional texture name selects a diffuse TEX from the same archive.

~~~powershell
python tools/brutal_cod3/export_body.py "D:/private/phase2d-output/original/char.cod" 7 "c_pnzgren_ng_body1_lod2." "skeleton_c_pnzgren_ng_body1" "D:/private/phase2d-output/example" --texture of_c_pnzgren_body1_c
~~~

body.glb contains the original coordinates transformed from native Z-up to glTF Y-up as (x,z,-y). The preview assumes one native unit equals 0.0254 metres. Native coordinates retain their original units in native.json. The GLB includes triangle order, normalized DEC3N normals, three UV sets, the material label, palette-resolved joint IDs, normalized weights and the converted inverse bind matrices. The native skeleton stores additional transform data. skeleton.bin preserves its complete original bytes, including names encoded as archive references. The accompanying JSON records resolved names and parent indices. The native reader resolves the skeleton through the MESH pointer.

The supported body layout is a single triangle-list surface, big-endian 16-bit indices, 48 palette entries and a 60-byte skinned declaration. Offsets 0, 12, 16, 20, 24/32/40, 48 and 52/56 hold position, packed slots, packed weights, packed normal, three UV sets, color, tangent and binormal respectively. Packed integer attributes survive exactly in the sidecar. The weights on these stock models sum to 254–256 before normalization. The glTF viewer uses floats. Its normalized weights, material approximation and coordinate conversion are inspection conveniences.

The native codec reads native.json and gpu-layout.bin and returns exact CPU and GPU byte strings via native.reconstruct(Path(folder)). A matched archive supplies the original layout, name pool, material references and relocation bases. Arbitrary Blender edits and glTF reimports are outside this writer's supported reconstruction path. The guarded variant writer handles in-allocation edits for the three reviewed native bodies and index-only edits for the selected companion hand. Other layouts or characters require inspection of their declarations, skeletons and seams.

## Reproduce the review

Place a private copy of the stock archive in original/char.cod under a private output root, beside stock/, damaged/ and renders/. Set COD3_BRUTAL_ASSETS to its absolute path and run the following from the repository root. The build writes to the named stock, damaged, work and render directories, so use a separate output tree for a new run.

~~~powershell
$env:COD3_BRUTAL_ASSETS = 'D:/private/phase2d-output'
python tools/brutal_cod3/stock_roundtrip.py
python tools/brutal_cod3/build_variant.py
python tools/brutal_cod3/validate.py
python tools/brutal_cod3/outfit.py
blender -b --factory-startup --python-exit-code 1 --python tools/brutal_cod3/render_body.py -- stock
blender -b --factory-startup --python-exit-code 1 --python tools/brutal_cod3/render_body.py -- damaged
python tools/brutal_cod3/review_sheets.py
~~~

stock_roundtrip.py independently reopens each stock sidecar, rebuilds its native streams and checks its block for exact equality. build_variant.py repeats the stock check before generating the local archive. validate.py only reads the results and prints JSON. The Blender stage imports the exported GLBs, renders each view and saves an outfit.glb for each LOD. The assembled GLBs retain separate component rigs for visual inspection. Use body.glb for the individual 92-bone body rig. Companion staging files are generated under the private work directory.
