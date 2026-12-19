# Floor 00 movement slice — integration boundary

This branch is a clean-main migration of the existing source-pinned movement subset.

## Included
- Python and JavaScript implementations of the same deliberately incomplete Move_arrow subset.
- Shared deterministic movement fixture vectors.
- Python unittest and Node test-runner coverage.
- A dedicated Actions workflow that runs both suites on this slice.

## Contract
The supported subset covers directional movement, boundaries, walls, keys, key doors, stat pickups, and the source-pinned Tile 39 gold-block value (300). Unsupported tile interactions raise/reject rather than being guessed. The input snapshot is not mutated.

## Explicitly not included
No floor loader, Pygame window, HTML page, battle clock, monster combat, stairs, modal/animation lifecycle, save system, or ending. This is a rules-engine slice, not a playable 1:1 game.

## Provenance
The implementation and fixture files were copied byte-for-byte from `integration/mota112-runtime-button856-gate-20261218`:
- `core/movement_probe.py`
- `web/movement_probe.mjs`
- `tests/fixtures/movement_probe_cases.json`
- `tests/test_movement_probe.py`
- `tests/test_movement_probe.mjs`

Source SWF identity is recorded by the existing audit chain; this slice does not independently claim a fresh FFDec export.
