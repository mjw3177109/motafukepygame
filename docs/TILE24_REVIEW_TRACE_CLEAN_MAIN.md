# Tile 24 source-gated review trace — clean-main port

This PR ports an existing, independently tested review-only Tile 24 branch tracer from the long-running evidence branch onto a branch created directly from `main`.

## Included
- Static ActionScript branch-order audit for the four independent Tile 24 guards.
- Python branch-local trace that checks the supplied ActionScript against the audit before producing review output.
- Independent JavaScript synthetic-state trace.
- Shared nine-case JSON fixtures, including overlapping guards and ordered `CopyMovie` command records.
- Python and Node regression suites with a dedicated workflow.

## Exact boundary
The probes record hypothetical branch-local state changes and dialogue commands. They do not instantiate MovieClips, execute AVM1, dismiss dialogue, or run Pygame/HTML5 game screens. Python source audit and JavaScript trace are cross-checked against shared synthetic fixtures, not against a captured Flash session.

The review output must continue to report:
- `flash_runtime_verified = false`
- `dual_client_parity_verified = false`
- `gymnasium_ready = false`

## Why port this slice
PR #80 pins the source-side Tile 19/24 movement/event boundary. This PR makes the already audited four-guard ordering reviewable and regression-tested from clean main without importing the historical feature branch's accumulated integration history.

## Next acceptance gate
Capture actual Flash state before/after entering Tile 24 and movie frame/timing transitions, then compare those traces with real Pygame and browser event handlers. Do not promote this review-only trace into an executable gameplay event until those captures exist.
