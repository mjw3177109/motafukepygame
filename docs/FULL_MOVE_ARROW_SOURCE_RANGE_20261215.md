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