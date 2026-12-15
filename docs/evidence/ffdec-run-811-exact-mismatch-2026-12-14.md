# SWF Audit run 49416546359: exact FFDec mismatch classification

Date: 2026-12-14 (UTC)

## Primary evidence

- Original SWF SHA256: `04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9`.
- Workflow run: [49416546359 / SWF Original Audit #811](https://github.com/mjw3177109/motafukepygame/actions/runs/49416546359).
- Failed job: `extract`, job ID `152105490724`.
- Preserved artifact: [16821520772](https://github.com/mjw3177109/motafukepygame/actions/runs/49416546359/artifacts/16821520772).
- The comparison saw 911 files in each export, with no paths unique to either side.
- Exactly one path differed: `scripts/frame_4346/DoAction_2.as`.
- First export: 47,768 bytes, SHA256 `cc57eccae48b558044e706b30cbdab00d0e4fcbc0f0725f015a7d5654635e4ef`.
- Second export: 46,192 bytes, SHA256 `0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034`.

The latter digest is the already pinned ActionScript source digest used by the committed map/combat data. The first export therefore did not match the committed anchor, while the second did. This is the diagnostic classification `repeat_matches_anchor_first_does_not`; it is not a successful reproducibility result.

## Important correction: case-fold collisions are not the demonstrated cause

Both inventories reported the same eight case-fold collision groups (J/j on Buttons 715 and 718; A/a, J/j, L/l, Q/q, R/r and S/s on Button 856). The collision lists are identical between first and second exports. The inventory also reports no missing or added paths.

Those collisions remain a portability concern on case-insensitive filesystems, but this run does **not** show that they caused the byte mismatch. The changed file is the map ActionScript `DoAction_2.as`, not one of the colliding Button Action files. Do not attribute this failure to filename case collisions without additional evidence.

## Gate decision

- Keep byte-for-byte independent-export comparison fail-closed.
- Do not copy the matching second export over the first export.
- Do not update the pinned source hash to accept the first export.
- Do not infer that the original SWF changed: the SWF SHA256 is identical.
- Inspect both preserved `DoAction_2.as` files from artifact 16821520772, produce a bounded unified diff and classify whether differences are decompiler nondeterminism, omitted/expanded code, or changed control flow/constants.
- Re-run the exact same FFDec command in isolated clean directories and preserve command lines, process logs, stdout/stderr, environment and file hashes.

## Scope

This is a source-export reproducibility failure. It blocks a clean SWF Original Audit, but does not invalidate the separate successful Python/Chromium test run #1492. Neither result proves full Flash gameplay parity, Pygame completion, browser completion, or Gymnasium/Kaggle readiness.
