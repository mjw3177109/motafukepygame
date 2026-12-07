# FFDec Button Action repeat-export drift — 2026-12-06

## Provenance

- Repository: `mjw3177109/motafukepygame`
- PR: #1, head `b0bd9c65b5d3b7c833dec719bde70afe978fa17a`
- Main: `96a03c994fa9275d9447804594cd1aa3d483388a`
- PR merge commit used by Actions: `8c61d0c73f918f56ce45129671dc5ae162445b3a`
- Original SWF SHA-256: `04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9`
- FFDec JAR SHA-256: `8ff00390b440e996ed61d2102c465b214a71a9a975012537096cd9369ac13d61`
- Failed PR audit: [run 47612051507](https://github.com/mjw3177109/motafukepygame/actions/runs/47612051507)
- Passing push audit on the same head: [run 47612047793](https://github.com/mjw3177109/motafukepygame/actions/runs/47612047793)
- Failed-run artifact: [artifact 15971353977](https://github.com/mjw3177109/motafukepygame/actions/runs/47612051507/artifacts/15971353977)

## Observed result

Both independent FFDec invocations exited 0 and emitted 911 files with the same path inventory. The strict comparator correctly failed because two exported ButtonCondAction scripts differed:

| Export path | First size | Second size | First SHA-256 | Second SHA-256 |
|---|---:|---:|---|---|
| `scripts/DefineButton2_718/BUTTONCONDACTION on(keyPress 2).as` | 568 | 500 | `5036ddbde8c332f9c26076964dab807a7a39e46ec199a59566371efaa57d7ce1` | `cb85104e29eff6acd39b56230aebe3156e0a757427edcc64ac4f84c32409e99a` |
| `scripts/DefineButton2_718/BUTTONCONDACTION on(keyPress 8).as` | 603 | 500 | `c179b3ba3fad3f1db711bfefe4a0e8034a6e9376e9341136daf374558e03d18e` | `36313058f480c1d75c642dd380e6ccef3b468b1f541cea6f206e8b432223ae41` |

The preserved byte-level diff shows control-flow decompilation differences, not merely whitespace:
- keyPress 2: one export places `PlaySound("music_11")` under a shared goto label; the other places it after the conditional chain and emits a different final `else` body.
- keyPress 8: one export nests the `now_move_id == 14` branch inside the final `else`; the other emits it as an explicit `else if` branch.

The diagnostic byte summary reports first-difference offsets 185 and 308. It explicitly records `actionrecord_semantics_verified: false`. Therefore this evidence does **not** establish whether FFDec's decompiler output is semantically equivalent or whether the raw ActionRecords differ.

The same report lists eight case-fold filename collision pairs (upper/lower key names). Both exports contain the same collisions. This is a portability hazard, separate from the two content mismatches.

## Interpretation and gate

The Push audit passed while the PR merge-ref audit failed for the same PR head. This proves the export comparison is not stable across these two executions; it does not justify weakening the comparator.

Keep the fail-closed comparison. Do not normalize, discard, or bless these ActionScript outputs until raw SWF ButtonCondAction / ActionRecord boundaries and branch targets are independently decoded and compared. Preserve both exports as evidence.

## Next investigation

1. Decode the raw `DefineButton2_718` button records for key codes 2 and 8 directly from SWF tag bytes, including CondActionSize, CondKeyPress, action opcodes, branch offsets, and EndAction boundaries.
2. Compare those raw records with both FFDec decompilations to determine whether the divergence is decompiler control-flow reconstruction or a genuine extraction discrepancy.
3. Add a focused raw-record parser and golden fixture only after byte offsets and tag boundaries are independently validated.
4. Keep the SWF audit blocked on unexplained export drift. Do not update original source anchors from either disputed decompilation.

## Scope

This is a forensic finding and regression target, not a gameplay fix. Pygame/HTML5 remain incomplete; original dynamic movement, complete combat, floor events, save/load, ending, and manual three-way parity remain unverified. Gymnasium/Kaggle remain blocked.


## Follow-up verification on PR head 3188ac1 (2026-12-06 06:16–06:18 UTC)

The latest PR-head audit was rerun against commit `3188ac1384bb734792580b278fca07edf9a263c5`:

- [SWF Original Audit run 47617127546](https://github.com/mjw3177109/motafukepygame/actions/runs/47617127546): completed successfully; all 81 job steps completed successfully or were conditionally skipped as expected.
- [Python tooling run 47617127542](https://github.com/mjw3177109/motafukepygame/actions/runs/47617127542): completed successfully; unittest discovery, JavaScript regression tests, and SWF header probe all passed.
- In the latest SWF run, step 6, “Repeat FFDec export independently and compare every exported file (fail closed),” passed. The failure-only preservation/diagnostic steps were skipped, and the archive step retained 911 exact exports.
- Latest artifact: [15973208747](https://github.com/mjw3177109/motafukepygame/actions/runs/47617127546/artifacts/15973208747).

Interpretation update: the keyPress 2/8 mismatch observed in run 47612051507 was **not reproduced** by the later independent-export comparison on PR head 3188ac1. This makes the earlier mismatch an intermittent observation, not a currently reproducible failure. It does not identify its root cause, prove ActionRecord semantic equivalence, or establish that all other historical FFDec drift cases are resolved. Keep the original failure evidence and strict byte comparison; do not rewrite the old hashes or call the disputed button actions verified.

The current run still reports `Flash parity NOT VERIFIED` for the mt_06 visual baseline because no approved Flash baseline is present. Pygame/HTML5 full gameplay parity, save/load, and ending remain unverified. This follow-up is evidence bookkeeping only; it does not alter source anchors or unlock Gymnasium/Kaggle.
