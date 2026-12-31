# Floor 00 integrated session slice

## Purpose
Join the already source-pinned 27-floor map loader and the independently tested Move_arrow subset behind a small Python/JavaScript session API.

## Source-backed start state
- Floor: 00
- Spawn marker: Tile 99 at [9,5]
- Adjacent tiles: left 19, right 19, up 24, down 0.
- The source movement guard accepts ordinary movement targets 0, 97, 98, 99. Tile 19 is not a normal movement target. Tile 24 is handled by separate story-event guards and is not ordinary floor.

## Session behavior
- `reset()` returns a detached copy of the source map and the [9,5] spawn.
- `snapshot()` returns a detached state copy.
- `step(1|2|3|4)` delegates supported movement to the source-scoped movement slice.
- The three unsupported spawn-adjacent cases return explicit `unsupported_tile_19` or `unsupported_tile_24` events without mutating the session.
- Moving down onto Tile 0 uses the movement slice and clears the previous Tile 99 spawn marker.
- Invalid arrow values fail closed.

## Limits
This is the first integrated deterministic session seam, not a playable Pygame/HTML5 game. It does not implement Tile 24 dialogue/movieclip lifecycle, Tile 19 rendering, battle, stairs, save/load, audio, animation timing, ending, or hero-stat initialization. No unsupported tile is converted into a wall or floor. No Gymnasium/Kaggle environment is enabled.
