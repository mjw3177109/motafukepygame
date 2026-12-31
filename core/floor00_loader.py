"""Load source-pinned original Floor 00 without guessing hero stats or tile effects."""
from __future__ import annotations
import json
from pathlib import Path

SWF_SHA256 = "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9"
ACTION_SHA256 = "2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c"
RENDERER_SHA256 = "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034"
EXPECTED_FLOORS = {f"{n:02d}" for n in range(27)}

def validate_floor_payload(payload):
    if type(payload) is not dict or payload.get("schema_version") != 1:
        raise ValueError("unsupported original floor payload schema")
    floors = payload.get("floors")
    if type(floors) is not dict or set(floors) != EXPECTED_FLOORS:
        raise ValueError("expected original floors 00 through 26 exactly")
    for floor_id, grid in floors.items():
        if type(grid) is not list or len(grid) != 11:
            raise ValueError(f"floor {floor_id} must contain 11 rows")
        for row in grid:
            if type(row) is not list or len(row) != 11:
                raise ValueError(f"floor {floor_id} must be 11x11")
            if any(type(tile) is not int or abs(tile) > (1 << 53) - 1 for tile in row):
                raise ValueError(f"floor {floor_id} contains invalid tile value")
    source = payload.get("source")
    expected = {
        "swf_sha256": SWF_SHA256,
        "actionscript_sha256": ACTION_SHA256,
        "renderer_actionscript_sha256": RENDERER_SHA256,
    }
    if type(source) is not dict or any(source.get(key) != value for key, value in expected.items()):
        raise ValueError("original SWF/ActionScript provenance mismatch")
    if payload.get("index_order") != "[row][column] (untransposed)":
        raise ValueError("unexpected floor matrix index order")
    spawn = [(r, c) for r, row in enumerate(floors["00"]) for c, tile in enumerate(row) if tile == 99]
    if spawn != [(9, 5)]:
        raise ValueError(f"expected one Floor 00 spawn marker at [9,5], got {spawn}")
    return payload

def load_floor00(path=None):
    source_path = Path(path) if path else Path(__file__).resolve().parents[1] / "data/original_floors.json"
    payload = validate_floor_payload(json.loads(source_path.read_text(encoding="utf-8")))
    return {
        "floor_id": "00",
        "grid": [row[:] for row in payload["floors"]["00"]],
        "spawn": {"row": 9, "col": 5, "tile": 99},
        "source": dict(payload["source"]),
    }
