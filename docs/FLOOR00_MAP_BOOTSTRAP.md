# Floor 00 source-pinned map bootstrap

This slice ports the audited 27-floor JSON map into a small, validated loader on a branch created directly from the current main baseline.

## Verified data
- Floors: 00–26 (27 floors).
- Matrix dimensions: 11×11 each; 3,267 integer tile cells.
- Index order: [row][column], untransposed.
- Floor 00 spawn marker: exactly one Tile 99 at [9,5].
- Source fingerprints: original SWF, frame 4346 DoAction.as, and DoAction_2.as are pinned in the JSON and loaders.

## Scope
Python and JavaScript loaders validate the entire map payload and return a detached Floor 00 matrix plus the source-reported spawn marker. Hero stats, initial money, movement, tile side effects, rendering, stairs, and terminal state are intentionally not inferred here.

## Tests
Both runtimes reject provenance drift, malformed 11×11 matrices, boolean/non-safe-integer tile values, and a missing/duplicate Floor 00 spawn marker.

This is a map-data bootstrap slice, not a playable Pygame/HTML5 game or full Flash parity claim.
