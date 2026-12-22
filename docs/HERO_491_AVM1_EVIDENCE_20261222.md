# Hero 491 AVM1 evidence note (2026-12-22)

## Source identity

- Repository source: `game.swf` on `main`
- Git blob: `4b9da847ca903a564ac007d5d9cb303123f8e548`
- FFDec export workflow run: `50635446401`
- FFDec export artifact: `17370811174` (`mota112-original-swf-ffdec-export.zip`)
- Export ZIP SHA-256 recorded in the run: `fdaac79c40171c57007cbb07004ae63b9fb9a72cc1ef9769140dff9e34ad6632`

## Directly inspected FFDec files

The ZIP contains these four files:

| Sprite frame | FFDec source |
|---:|---|
| 17 | `resources/scripts/DefineSprite_491_mt_99/frame_17/DoAction.as` |
| 36 | `resources/scripts/DefineSprite_491_mt_99/frame_36/DoAction.as` |
| 55 | `resources/scripts/DefineSprite_491_mt_99/frame_55/DoAction.as` |
| 74 | `resources/scripts/DefineSprite_491_mt_99/frame_74/DoAction.as` |

Their exact decompiled contents are respectively:

- `gotoAndStop(1);`
- `gotoAndStop(18);`
- `gotoAndStop(37);`
- `gotoAndStop(56);`

## Raw DoAction payloads in the structural audit

The Hero 491 report records:

| Source frame (1-based) | Raw payload | Bounded AVM1 records | GotoFrame operand (0-based) |
|---:|---|---|---:|
| 17 | `810200000000` | `ActionGotoFrame(len=2, operand=0000), ActionEnd` | 0 |
| 36 | `810200110000` | `ActionGotoFrame(len=2, operand=1100), ActionEnd` | 17 |
| 55 | `810200240000` | `ActionGotoFrame(len=2, operand=2400), ActionEnd` | 36 |
| 74 | `810200370000` | `ActionGotoFrame(len=2, operand=3700), ActionEnd` | 55 |

The operand is a little-endian UI16 frame index. The corresponding FFDec labels above are one-based frame numbers, so the numeric values differ by one.

## What is verified

- The original SWF's Hero CharacterID 491 is parsed as a 74-frame DefineSprite.
- The reducer produces 74 structural DisplayList snapshots.
- The four DoAction payloads are bounded-decoded as ActionGotoFrame plus ActionEnd.
- Their zero-based UI16 operands correspond numerically to the four one-based FFDec targets.
- The FFDec export contains the four named DoAction.as files above.

## What is not verified

This evidence does **not** implement or prove AVM1 execution, MovieClip play/stop state transitions, nested-sprite playback, frame-rate scheduling, or pixel-level rendering equivalence. The exporter currently decodes the ActionRecord structure and operands only. Do not describe this as a working Hero animation runtime.

Before implementing runtime semantics, compare the exact AVM1 behavior in a Flash-compatible execution/reference environment and record the observed currentFrame / playing state at each control point. Keep unsupported actions fail-closed.

## CI evidence

For PR #89 head `d7927422cc228162c138991f784bcc62e3865839`:

- Push run: https://github.com/mjw3177109/motafukepygame/actions/runs/51042848143
- Pull request run: https://github.com/mjw3177109/motafukepygame/actions/runs/51042857105
- PR job reports `Ran 8 tests ... OK`.
- Artifact `hero-491-timeline-structural-audit` (ID `17541020554`) contains 74 snapshots.

PR #89 remains Draft and is not merged.