# Sprite Inventory Review — FFDec Run 37

## Provenance

- Repository: `mjw3177109/motafukepygame`
- Source branch: `automation/mota112-ffdec-source-export-20261220`
- Source commit used by the export: `8d602074eb83afc669cf9c26c407b829965b3871`
- GitHub Actions run: [50749972786](https://github.com/mjw3177109/motafukepygame/actions/runs/50749972786)
- Artifact ID: `17416689583`
- Artifact SHA-256: `bfa4e44a2f7ecfe159daabd0ab5ad9c0bf3570f5e0017a3ff4a0d0448c3338dd`
- Artifact size: 276,368,384 bytes
- Source SWF SHA-256: `04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9`
- FFDec JAR SHA-256: `8ff00390b440e996ed61d2102c465b214a71a9a975012537096cd9369ac13d61`

## Verified inventory facts

The completed workflow exported 13,967 resource files and 164 ActionScript files. Floor 00 was extracted as an 11×11 grid and independently matched the pinned fixture; the spawn is `[9,5]`, with adjacent tile IDs `[19,19,24,0]`.

The staged Sprite inventory reports:

- 116 Sprite directories carrying an `mt_*` alias.
- 100 numeric aliases and 16 non-numeric aliases.
- 2,645 Sprite-frame PNG records across all aliases.
- The 100 numeric aliases account for 2,346 frame records.
- Those numeric aliases have 208 distinct per-Sprite frame-image hashes when repeated identical frames within each Sprite are collapsed.
- The workflow's Sprite inventory tests: 3/3 passed.
- The full FFDec export job completed successfully.

## Interpretation boundary

The inventory establishes exported Character ID / alias / frame / PNG provenance only. It does **not** prove that an alias number is a map Tile ID, nor does it establish a runtime Tile-to-Sprite binding, registration point, depth ordering, or Flash visual parity. No Tile-to-Sprite mapping is approved by this report.

Next evidence step: correlate each candidate Sprite's Character ID and linkage/export name with the original SWF tags and ActionScript references, then capture and compare the original Flash display list before approving any runtime binding.
