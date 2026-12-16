# Clean-main Floor 22 replay slice

This PR ports one already-audited, deliberately narrow behavior slice from the long-running experiment branch onto a branch created directly from the current main commit.

## Included
- The source-attributed 27-floor map JSON.
- A small Python and JavaScript deterministic replay harness.
- The real Floor 22 Tile 39 trace from explicit position (5,5), arrow IDs [3,1,2,4].
- Four 300-money pickups, position remains (5,5), and each original Tile 39 is cleared.
- Unsupported Tile 58 remains fail-closed and leaves the grid unchanged.
- CI runs the same expected trace in Python and Node.

## Provenance
SWF SHA256: `04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9`
ActionScript SHA256: `2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c`
Renderer ActionScript SHA256: `0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034`
Map JSON Git blob SHA from audited branch: `3ee4dccadc5060e0f5317774bb66b9ce982399e2`.

## Explicit limitations
This is a replay/audit slice, not the full GameRuntime or a playable desktop/browser game. It does not implement the Flash input/modal gates, combat, stairs, animation clock, assets, save/load, or ending. Tile 58 combat is intentionally not approximated. Gymnasium/Kaggle remain gated.
