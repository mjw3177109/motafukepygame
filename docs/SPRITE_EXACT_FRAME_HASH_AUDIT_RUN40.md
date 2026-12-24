# Sprite exact-image frame audit — FFDec Run 40

## Provenance

- Workflow run: [50767056637](https://github.com/mjw3177109/motafukepygame/actions/runs/50767056637)
- Workflow commit: `66debbd7f24823de9cd00874d5360d221bdbd6f1`
- Artifact ID: `17424847549`
- Artifact size: `276372793` bytes
- Artifact ZIP SHA-256: `a0ad9b5dc38b69784fa0b8d4b45e04e08badd8dd4dae8ad731cbab264808889f`
- Source SWF SHA-256: `04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9`
- FFDec JAR SHA-256: `8ff00390b440e996ed61d2102c465b214a71a9a975012537096cd9369ac13d61`

The Run 40 job completed successfully. Its log records 17 tests passing, 13,967 exported resource files, 164 ActionScript files, 116 Sprite directories, 100 numeric `mt_*` aliases, 16 non-numeric aliases, and nine Floor 00 candidate records.

## Exact PNG byte-hash observations

The downloaded Run 40 artifact was inspected directly. PNG files were grouped only by exact file-byte SHA-256; this is not a claim about SWF timeline timing or perceptual visual equivalence.

| Alias | Character ID | Exported frames | Exact distinct PNG byte hashes | Dimensions |
|---|---:|---:|---:|---|
| mt_01 | 220 | 1 | 1 | 32×32 |
| mt_02 | 217 | 10 | 10 | 64×32 |
| mt_13 | 177 | 1 | 1 | 32×32 |
| mt_19 | 155 | 37 | 2 | 32×32 |
| mt_20 | 151 | 38 | 2 | 32×32 |
| mt_24 | 464 | 38 | 2 | 32×32 |
| mt_99 | 491 | 74 | 12 | 32×32 |

This exposed a metadata gap: `frame_count` alone can overstate the number of distinct exported images. For example, mt_19 has 37 exported frame PNG entries but only two exact byte-distinct PNG payloads. The original per-frame records must remain intact because repeated images can still occupy different timeline frames and durations.

## Change in this PR

The Sprite inventory now additionally emits, per Sprite:

- `unique_frame_image_count`
- `frame_image_groups`: exact PNG SHA-256 with the list of frame numbers carrying those exact bytes

No frame records are removed or coalesced. No playback rate, frame duration, registration point, runtime binding, or visual approval is inferred. The schema version remains backward-compatible at 1 because this is additive metadata.

## Local regression evidence

`python -m unittest tests.test_ffdec_sprite_inventory -v`

Result: 4 tests passed, including the new regression proving that repeated image bytes are grouped while all timeline frame numbers remain present.

## Acceptance boundary

This improves asset/timeline evidence only. It does not implement or validate SWF frame timing, Pygame/Canvas rendering, Flash runtime parity, or full-game completion. `runtime_binding_approved` and `visual_parity_verified` remain false.
