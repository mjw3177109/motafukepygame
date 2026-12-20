# Floor 00 spawn-adjacent tile semantics — static FFDec evidence

## Provenance
- Original binary: `game.swf`
- SWF SHA-256: `04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9`
- FFDec export: `export/scripts/frame_4346/DoAction_2.as`
- Full export SHA-256: `0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034`
- Full function: `Move_arrow(arrow_id)`, lines 279–1119 (841 lines)
- Source archive: Actions run `49436953598`, artifact `16831387128`, nested FFDec archive; both repeat export trees contain the same 46,192-byte source file and SHA-256.

## Findings for the original Floor 00 spawn [9,5]
The source-pinned map in PR #79 places:
- Left [9,4] = Tile 19
- Right [9,6] = Tile 19
- Up [8,5] = Tile 24
- Down [10,5] = Tile 0

The complete `Move_arrow` source has one ordinary movement guard for target tiles exactly `0, 97, 98, 99` (source lines 324–352). Only inside that guard does it update `mt_man` screen coordinates and `Now_xid/Now_yid`. Therefore:
- Tile 19 is **not accepted by the ordinary movement guard**. This evidence does not label it as a wall, nor infer its rendering/collision class beyond the observed no-coordinate-update path.
- Tile 24 is **not accepted by the ordinary movement guard**. It is instead handled by four independent story-event guards at source lines 710–775. These set `Now_key_flag=0`, set dialogue state and create/play the `mt_say_01` MovieClip. They do not move the hero coordinates in the cited event block.
- Tile 0 below the spawn is accepted by the ordinary movement guard.

This corrects the earlier shorthand that called all three unsupported directions simply “blocked”: the up direction is a source-backed Tile 24 story handoff, while left/right hit the non-walkable fallback for Tile 19. Neither should be silently coerced into floor tile 0.

## Engineering consequence
Keep the current movement probe fail-closed for Tile 19 and Tile 24. The next runtime increment should implement a typed Tile 24 event handoff (including input lock/dialogue lifecycle) only after the Flash MovieClip state and real before/after capture are mapped. Tile 19 should remain non-walkable; its visual asset mapping is a separate renderer task.

## Regression
`python -m unittest discover -s tests -p 'test_floor00_spawn_tile_semantics.py' -v`

The fixture is a bounded source excerpt and pins the full export hash. Tests prove only static source shape and branch counts; they do not execute AVM1, Flash, dialogue MovieClips, or establish Pygame/HTML5 parity.
