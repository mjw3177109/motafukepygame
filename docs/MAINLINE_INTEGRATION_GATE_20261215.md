# Mota 1.12 mainline integration gate — 2026-12-15

## Purpose
This branch is based on unmodified main commit 96a03c994fa9275d9447804594cd1aa3d483388a. It is an integration-control checkpoint, not a claim that runtime code has been ported to main.

## Freshly verified facts
- game.swf Git blob: 4b9da847ca903a564ac007d5d9cb303123f8e548.
- FFDec/ffdec.jar Git blob: 1cdf7c93c0c008e55cd94cc3bce39d7be0a82424.
- PR #53 head compared with main: 762 commits ahead, 0 behind.
- PR #53 remains Draft; its Move_arrow fixture is a filtered excerpt, not the complete continuous function.
- PR #51 checks the real Floor 22 Tile 58 encounter gate through a standalone encounter entry, not GameRuntime.step().
- PR #52 checks explicit combat context flags, not the full battle lifecycle.
- PR #46 exposes a standalone combat adapter; it does not wire monster tiles into ordinary movement.
- Latest verified Actions for the Tile 58 fail-closed commit: Run #1498, ID 49560542760, SUCCESS. Its unit job passed Python tests, JavaScript regression, SWF probe and structural Action Inventory. This is feature-branch evidence, not a main-branch test result.

## Integration rule
Do not merge the 762-commit feature branch wholesale. Do not selectively copy runtime files until imports, data contracts, fixtures and tests are mapped against this main baseline. Each promotion must be a small reviewable PR based on the then-current main HEAD.

## Evidence required before enabling Tile 58 in normal movement
1. Preserve the complete continuous original Move_arrow function source range and SWF/FFDec provenance; do not rely solely on a filtered excerpt.
2. Trace all input gates, including Now_key_flag, Display_kill, Display_buy, Display_text, Display_list and Display_jump, from actual button handlers.
3. Trace battle entry, frame progression, victory, defeat/death, map mutation, reward, Sprite cleanup and input restoration.
4. Run source-derived vectors through Python and browser-native JavaScript on the real Floor 22 Tile 58; assert intermediate states and events, including rejected encounters.
5. Keep unsupported cases fail-closed. Do not guess flags, random sequences, frame durations or map mutations.
6. Require CI on the clean integration branch and human comparison against original Flash behavior before promotion.

## Not accepted as completion
- Static Tile-to-monster arithmetic alone.
- Standalone resolve_encounter tests alone.
- Python/JavaScript agreement without an original Flash reference.
- Node.js success presented as browser-native success.
- Feature-branch CI presented as a main-branch release.
- Gameplay parity percentages or autonomous-clear claims without source-addressable coverage and independently verified playthrough.

## Current status
Tile 58 remains unsupported by normal step() intentionally. This checkpoint changes no runtime behavior. Gymnasium/Kaggle stays gated until original mechanics, maps, floor transitions and ending are accepted.
