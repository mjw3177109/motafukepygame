# Static asset review index (source-derived; not approval)

Generated from the completed SWF Original Audit artifact for PR #6.

- Original `game.swf` SHA256: `04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9`
- FFDec tag dump SHA256: `2d3dd729964ab003a81309ae1613f629cb8d10949eb18c61d502c3d3d99d4d9d`
- Actions run: [48249819631](https://github.com/mjw3177109/motafukepygame/actions/runs/48249819631)
- Artifact: [original-flash-audit / 16257603919](https://github.com/mjw3177109/motafukepygame/actions/runs/48249819631/artifacts/16257603919)
- Artifact ZIP SHA256: `3def86c604abfc46fd91f512bda3e86f5b5611912cbb7a516e61ad4dfbe3741b`

`data/asset_review_candidates_v1.json` pins the 29 one-frame, one-shape, identity-placement candidates. Each row carries the alias, Sprite/Shape IDs, exported SVG path and SHA256, and timeline SHA256. The source export is in the Actions artifact, not duplicated into this index.

## Important interpretation

These 29 rows are **review candidates**, not approved aliases or runtime assets. The source audit still reports:

- required floor aliases: 84
- structurally mapped runtime bindings: 0
- missing runtime bindings: 84
- static screenshot review candidates: 29
- animated timelines needing composition/rendering: 55

No candidate is approved because the artifact has no matching original Flash reference screenshot. The index deliberately sets every `runtime_binding_approved` to false and the document does not assign visual meaning to `mt_XX` names.

## Review workflow

For each candidate, obtain an original Flash-compatible player screenshot at the same stage/scale, compare against the extracted SVG rendered by both Pygame and Chromium, record registration/origin and pixel-difference evidence, then create a separate manually reviewed binding. Never promote a candidate based only on symbol IDs or matching hashes.

Gymnasium/Kaggle remain blocked until the original gameplay, map events, and endings are validated.
