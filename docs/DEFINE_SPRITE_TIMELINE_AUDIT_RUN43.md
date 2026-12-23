# DefineSprite timeline audit — Run 43

Date: 2026-12-21

## Provenance

- Repository: `mjw3177109/motafukepygame`
- Workflow run: [50788670594](https://github.com/mjw3177109/motafukepygame/actions/runs/50788670594)
- Source commit: `94509cb39cc19d0a888e91fc4cb3209c84bddf1b`
- Artifact: `17434565708` (`mota112-original-swf-ffdec-export`)
- Artifact size: 276,378,286 bytes
- Artifact SHA-256: `8c8174a2071aea2d9470fe92bb5eac10f4e4f7d7dc5feb69b272d865b2ee47f3`
- Original SWF SHA-256: `04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9`
- FFDec JAR SHA-256: `8ff00390b440e996ed61d2102c465b214a71a9a975012537096cd9369ac13d61`
- Evidence file: `swf-tags.txt` from the downloaded Run 43 artifact.

The artifact ZIP was downloaded and locally checked. Its byte length and SHA-256 match the GitHub artifact metadata. The archive contains 13,975 entries including `swf-tags.txt`, `sprite-inventory.json`, and `floor00-asset-candidates.json`.

## Run 43 acceptance

Run #43 completed successfully. The single `export-original-swf` job passed all workflow steps, including real FFDec resource/script export, Floor 00 extraction and fixture comparison, SWF tag dump, regression tests, Sprite inventory generation, Floor 00 candidate generation, and artifact upload.

This specifically closes the escaped-literal regression that caused Run #42 to fail. It validates the export/inventory pipeline on the original SWF; it does not validate a renderer.

## DefineSprite observations from the actual FFDec tag dump

The FFDec dump contains nested tag records for the following source Sprite Character IDs. Counting nested `ShowFrame` records gives the declared frame counts already seen in the PNG inventory. The observations below are from the SWF tag dump, not inferred from PNG hashes.

| Character ID | Floor 00 alias | Nested ShowFrame records | PlaceObject2 records | Additional nested records |
|---:|---|---:|---:|---|
| 155 | `mt_19` | 37 | 2 | — |
| 151 | `mt_20` | 38 | 2 | — |
| 464 | `mt_24` | 38 | 2 | — |
| 491 | `mt_99` | 74 | 12 | 4 FrameLabel, 4 DoAction |

For Character IDs 155, 151, and 464, the dump shows an initial `PlaceObject2` at depth 1 before the first ShowFrame, followed by a second `PlaceObject2` after 19 ShowFrame records. This is a concrete display-list change in the SWF timeline. It is consistent with (but does not alone prove the visual interpretation of) the earlier exact-PNG hash observation that these sprites contain two distinct exported images.

Character ID 491 is materially more complex: its 74-frame timeline includes multiple `PlaceObject2` changes, four frame labels, and four `DoAction` tags. It must not be modeled as a simple static two-image flipbook. Frame labels and actions are evidence of timeline control that needs separate decoding and runtime interpretation.

## Acceptance boundary

- Verified: Run 43 succeeded; actual FFDec artifact was downloaded and its SHA-256 checked; the tag dump exposes the nested frame counts and listed tag categories for these four Character IDs.
- Not verified: full binary-level decoding of every nested tag payload; precise display-list state after every frame; transform matrices and registration points; exact playback timing; ActionScript semantics of Character ID 491's DoAction tags; visual parity against Flash Player.
- Not approved: Tile-to-runtime renderer binding, Pygame rendering parity, HTML5 rendering parity, complete game parity.

Next technical step: implement a bounded parser for DefineSprite nested SWF tags (not a parser over FFDec's human-readable dump), pin byte offsets and tag payloads for the four Character IDs, then derive per-frame display-list snapshots and matrix/transform data. Keep the PNG inventory as an image index only; do not compress repeated frames or infer timing from image hashes.
