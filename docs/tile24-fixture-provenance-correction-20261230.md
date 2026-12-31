# Tile 24 fixture provenance correction (2026-12-30)

## Scope

This note corrects a source-label ambiguity found while reviewing the Tile 24 static audit. It does not change game logic, claim Flash runtime parity, or authorize a Tile 24 event implementation.

## Verified repository facts

- The default branch is `main`, at commit `96a03c994fa9275d9447804594cd1aa3d483388a`.
- The checked-in original asset is `game.swf`. Its Git blob SHA reported by the GitHub Contents API is `4b9da847ca903a564ac007d5d9cb303123f8e548`.
- The checked-in FFDec JAR is `FFDec/ffdec.jar`, Git blob SHA `1cdf7c93c0c008e55cd94cc3bce39d7be0a82424`.
- The Tile 24 synthetic branch-order test and crosswalk reviewed in this audit are on `feature/mota112-cross-runtime-movement-conformance`, commit `25b124dc23c3816e1c1726a61c60783cb34f6581`; they are not present at those paths on `main`.
- `tests/fixtures/original_mt_other_04_frame24.as` on that feature branch contains battle-turn logic (`left_hp`, `right_hp`, `kill_number`, `random(200)`, `PlaySound`). It is not a Tile 24 dialogue fixture despite the `frame24` suffix.
- The test file `tests/test_audit_tile24_branch_order.py` defines a Python `SOURCE` string with four Tile 24 guards. Its module docstring calls these synthetic, fail-closed tests. It must not be described as a test that parses the original `Move_arrow` export.
- `docs/tile24-source-state-crosswalk.md` explicitly labels its mapping as static evidence only and states that its synthetic trace does not execute `CopyMovie` or `gotoAndPlay`.

## Original-source provenance recorded by the project

The feature-branch document `docs/original-say08-handoff-audit.md` records the FFDec source anchor:

- SWF source: `game.swf`
- FFDec export path: `frame_4346/DoAction_2.as`
- Exported ActionScript SHA256: `0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034`
- Textual write candidate `_root.mt_LastGame_ID = 1;` at line 742, adjacent to the Tile 24 / `mt_changes == 1` / `my_love == 0` guard.

This is a recorded static-source anchor, not a fresh FFDec re-export in this change, not a parsed syntax tree, and not proof that the branch executed in Flash Player.

## Required next evidence

Before replacing the synthetic test or implementing Tile 24 behavior:

1. Re-run FFDec from the pinned original SWF and verify the exported file SHA256.
2. Preserve the exact original `Move_arrow` source as a fixture, with provenance metadata and line offsets.
3. Parse/inspect the four guard regions from that fixture, rather than from an embedded hand-authored source string.
4. Keep Flash runtime capture separate: capture pre/post state, input, floor, hero position, and dialogue clip frame.
5. Replay only captured input/state vectors in Python and JavaScript; retain fail-closed behavior for unknown cases.

## Acceptance boundary

This note is a provenance correction only. No runtime test was run by this documentation-only change. No Tile 24 behavior, complete Floor 00 movement, Pygame/HTML5 playability, visual parity, combat/save/endings, Gymnasium readiness, or Kaggle training is claimed.
