# Mota 1.12 — complete Move_arrow source-range audit

Date: 2026-12-15

## Provenance

- Repository: `mjw3177109/motafukepygame`
- Baseline: `main` at `96a03c994fa9275d9447804594cd1aa3d483388a`
- Original file: `game.swf`
- FFDec: `FFDec/ffdec.jar`
- Source artifact: Actions run #812, run ID `49436953598`
- Artifact: `original-flash-audit`, artifact ID `16831387128`
- Artifact digest: `sha256:1e10ca8c14bb1a39f2b252611ca685f5b0dbf057f3521dbfef1b6e2d7c0a2df0`
- Export path: `.swf_audit_repeat/export/scripts/frame_4346/DoAction_2.as`
- Export SHA256: `0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034`
- Independent repeat export: same path under `.swf_audit/export/scripts/frame_4346/DoAction_2.as`, same 1,329-line file and same SHA256.

## Complete function boundary

A fresh download of artifact 16831387128 was opened and inspected in this run. In both independent export trees, the complete continuous function is:

- Declaration: line 279, `function Move_arrow(arrow_id)`
- Opening brace: line 280
- Closing brace: line 1119
- Inclusive range: lines 279–1119 (841 lines)

This supersedes the filtered 153–260 / 87-line-style excerpt used by the earlier PR #53 evidence note. The earlier excerpt remains valid for its narrow monster-dispatch claims, but it is not a complete function representation.

## Newly confirmed ordering and scope

The complete function shows that `Move_arrow` is not merely a directional tile dispatcher:

1. Direction IDs 1–4 calculate a candidate cell; ID 0 is a no-op direction.
2. Walkable tiles 0, 97, 98 and 99 update the hero display/coordinates and may clear the previous cell.
3. Key pickup and door opening mutate key counts, tile data, display flags and input lock.
4. Monster tiles 40–70 and special tiles 188/198 calculate the monster ID and run the encounter gate.
5. Successful encounter setup writes the boss ID, input lock, `Display_kill`, special entry HP deductions, battle display objects and target coordinates.
6. `arrow_id == 100` is a separate post-battle reward/cleanup path inside the same function. It removes the defeated monster tile (or a 3×3 region for boss IDs 31/32), adds gold/MP, and updates displayed hero stats.
7. Later branches process potions, stat gems, stairs, special floor transitions, story triggers and other map events.

## Important limitation

This audit records the complete function boundary and the verified event ordering; it does not claim that all 841 lines have been translated into Python/JavaScript, nor that the full Flash frame lifecycle has been reconstructed. The actual button handlers and the battle MovieClip's frame scripts still require separate source tracing. In particular, do not infer that `arrow_id == 100` alone proves the complete battle victory/death animation lifecycle or input restoration.

## Next implementation gate

Before enabling monster tiles in normal `GameRuntime.step()`:

- trace the callers that invoke `Move_arrow` and their input/modal checks;
- trace every call site of `Move_arrow(100)` and the battle MovieClip frame labels/actions that lead to it;
- map the full function's relevant writes to source-addressable Python/HTML5 state transitions;
- add paired vectors for rejected encounter, successful entry, post-battle cleanup, and special boss area cleanup;
- keep unknown branches fail-closed until source-derived behavior and a Flash reference are available.

No runtime behavior is changed by this evidence-only PR.

## Caller and completion-path follow-up from the same artifact

The same artifact was searched across all exported ActionScript files (both repeat and first export trees).

### Keyboard callers

- `DefineButton2_856/BUTTONCONDACTION on(keyPress Up).as`, 40 lines, SHA256 `9c583c7f5a72caf1a2be23a4c3a41bc095c4e51905c1873ff529f0676ed23dd5`.
- `DefineButton2_856/BUTTONCONDACTION on(keyPress Down).as`, 40 lines, SHA256 `806d8eb01893d30709533d291254619ba66d272bca55ee2777c1db3bfbe4a3fb`.
- Both begin normal movement with the compound gate: `Now_key_flag == 1 && Display_list == 0 && Display_jump == 0 && Display_text == 0`, then call `Move_arrow(3)` for Up or `Move_arrow(4)` for Down.
- If normal movement is unavailable, the same handlers route input to buy-list navigation (`Display_buy == 1`) or jump-list navigation (`Display_jump == 1`). Thus these controls are modal dispatchers, not just direction mappings. The left/right handlers still need equivalent independent extraction before claiming all four directions covered.

### Sprite 855 completion dispatcher

- `DefineSprite_855/frame_1/DoAction.as`, 506 lines, SHA256 `3c6de7a67bd0e02e57438ec13cbcd081f1a5487a981e1bb960f2e0872bdddb38`.
- At lines 29–36, when `Display_kill == 2`, it deletes `mt_kills`, `mt_kills_left`, and `mt_kills_right`, sets `Display_kill = 0`, then calls `Move_arrow(100)`.
- This confirms the actual hand-off from a completed battle display state to the function's post-battle reward/map-cleanup branch.
- The same sprite dispatcher restores `Now_key_flag = 1` after `Open_room == 2` door animation cleanup (lines 22–28); that is a separate path and must not be reused as the battle completion mechanism.

### Remaining battle-lifecycle gap

A repository-wide scan of both exported trees found the shown `Display_kill = 1` write in `Move_arrow`, the `Display_kill == 2` consumer in Sprite 855, and the `Move_arrow(100)` call at Sprite 855 line 35. It did not find a literal `Display_kill = 2` assignment in the extracted `.as` files. Therefore the precise battle MovieClip/frame transition that raises the state from 1 to 2 is still unresolved; likely frame/tag behavior must be inspected at the SWF timeline level rather than guessed from this script subset.

### Updated implementation boundary

We now have source evidence for the input gate on Up/Down and the post-battle cleanup dispatcher, but not all four keyboard callers, the producer of `Display_kill == 2`, or the full battle animation/frame sequence. Normal Tile 58 movement remains fail-closed until those are recovered and replayed against Flash.

## Artifact completeness correction (verified 2026-12-15)

A direct download of artifact 16831387128 was inspected as a ZIP, rather than relying only on its manifest or the FFDec text files already discussed.

The repeat manifest reports `exported_file_count: 911` and `parity_verified: false`. The ZIP has 76 total archive entries; only 14 entries are under the repeat export root, while the manifest lists 911 export paths. A direct set comparison finds 897 manifest-listed export paths absent from that repeat export tree. For Sprite 855 specifically, the manifest lists frame 1–6 ActionScript exports, but the ZIP contains only frame 1, frame 4, and frame 5 scripts in each of the two export trees. The listed frame 2, frame 3, and frame 6 script files are absent from the ZIP. The downloaded ZIP SHA256 matches the artifact digest recorded above.

Consequences:

- The byte-identical `DoAction_2.as` and Sprite 855 frame-1 script are valid evidence for those specific files.
- The prior phrase “repository-wide scan of both exported trees” is too broad for this artifact. It must be read as a scan of the scripts actually present in the ZIP, not a complete scan of all 911 manifest entries.
- Absence of a literal `Display_kill = 2` assignment in this partial ZIP is not proof that no exported ActionScript or timeline action sets it.
- No claim is made that Sprite 855's full timeline is represented by the downloaded artifact.

## Corrected next evidence gate

Before concluding where `Display_kill` changes from 1 to 2, produce a complete, parity-verified FFDec export artifact whose ZIP file set matches its manifest, including Sprite 855 frames 2, 3, and 6. Then inspect the complete DefineSprite timeline tags and frame actions, not only the ActionScript subset. Keep the state transition unresolved and normal monster movement fail-closed until that evidence exists.


## Corrected archive inspection and resolved Display_kill producer (2026-12-15)

The earlier “897 files missing” conclusion was incorrect. The Actions artifact is a ZIP containing a nested lossless FFDec archive at `.swf_audit/ffdec_export.tar.gz`. Comparing the outer ZIP's selected convenience files directly with the 911-entry FFDec manifest compared the wrong archive layer.

A fresh download of artifact 16831387128 was inspected at both levels:

- Outer Actions ZIP: 76 entries.
- Nested `.swf_audit/ffdec_export.tar.gz`: 3,148,233 bytes.
- Nested tar members: 911 regular files.
- `.swf_audit/export_archive_report.json`: `file_count: 911`, `archive_verified_against_manifest: true`.
- Nested archive SHA256: `178fe4d4f969897f94e8e25d39530032431185d662d79817ec2c729225a2358b`, matching the archive report.
- The nested tar contains Sprite 855 ActionScript for frames 1–6, including frames 2, 3, and 6.

Therefore, retract the previous claim that 897 manifest paths were missing from the FFDec evidence archive. The outer ZIP's selected-file layout is not the complete export; the nested tar is the complete export and is the correct object to compare against the manifest.

### Exact producer of Display_kill = 2

A search across all 911 ActionScript members in the nested tar found the previously missing producer:

- File: `export/scripts/DefineSprite_453_mt_other_04/frame_54/DoAction.as`
- Manifest size: 60 bytes.
- Manifest SHA256: `112c9ad7454ad425124e1ccb6481ed71ddba58ad36ebc5dba6639a07f367893c`.
- Exact source:

```actionscript
stop();
_root.Display_kill = 2;
_root.Now_hp = right_hp;
```

This resolves the literal ActionScript producer that was previously reported as unknown. The proven hand-off is now:

1. `Move_arrow(direction)` passes the encounter gate and sets `Display_kill = 1`.
2. The battle MovieClip `DefineSprite_453_mt_other_04` reaches frame 54.
3. Frame 54 stops its timeline, sets `Display_kill = 2`, and writes `Now_hp = right_hp`.
4. Sprite 855 frame 1 observes `Display_kill == 2`, removes the three battle display objects, resets `Display_kill = 0`, and calls `Move_arrow(100)`.
5. `Move_arrow(100)` applies the source-defined reward and map cleanup branch.

This is source-level event-chain evidence, not yet a claim of frame-time parity or a verified Python/HTML5 implementation. The precise path by which the battle MovieClip reaches frame 54 (including earlier frames, conditional jumps, and loss/death alternatives) still requires timeline/control-flow analysis.

### Evidence boundary

- Full ActionScript archive completeness: verified against the manifest by the nested archive report.
- `Display_kill = 2` producer: located and source-hashed.
- Exact frame-54 three-statement action: verified.
- Battle frame timing, alternate terminal paths, and live Flash parity: not yet verified.
- No runtime behavior changed by this evidence-only update.
