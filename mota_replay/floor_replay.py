"""Clean-main Floor 22 replay slice. Not a complete Flash game runtime."""
from __future__ import annotations
from copy import deepcopy
import json
import hashlib
from pathlib import Path

SWF = "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9"
ACTIONSCRIPT = "2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c"
RENDERER = "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034"
DELTAS = {1:(0,-1), 2:(0,1), 3:(-1,0), 4:(1,0)}
EXPECTED_FLOORS = {f"{n:02d}" for n in range(27)}
MAX_SAFE_TILE_INTEGER = (1 << 53) - 1
EXPECTED_FLOORS_SHA256 = "65e96e33517863dcef7d210b24a3216c6c0981738fa7623d4a37e65d76e1d29d"

def floors_sha256(floors):
    canonical = json.dumps(floors, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()

def validate_payload(data):
    """Validate the complete extracted map set, not only the selected floor."""
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("unsupported original floor payload schema")
    floors = data.get("floors")
    if not isinstance(floors, dict) or set(floors) != EXPECTED_FLOORS:
        raise ValueError("expected original floors 00 through 26 exactly")
    for floor_id, grid in floors.items():
        if not isinstance(grid, list) or len(grid) != 11:
            raise ValueError(f"floor {floor_id} must contain 11 rows")
        if any(not isinstance(line, list) or len(line) != 11 for line in grid):
            raise ValueError(f"floor {floor_id} must be an 11x11 grid")
        if any(type(tile) is not int or tile < 0 or tile > MAX_SAFE_TILE_INTEGER for line in grid for tile in line):
            raise ValueError(f"floor {floor_id} contains an invalid tile integer")
    if floors_sha256(floors) != EXPECTED_FLOORS_SHA256:
        raise ValueError("original floor content digest mismatch")
    src = data.get("source", {})
    expected = {"swf_sha256":SWF,"actionscript_sha256":ACTIONSCRIPT,"renderer_actionscript_sha256":RENDERER}
    if not isinstance(src, dict) or any(src.get(k) != v for k,v in expected.items()):
        raise ValueError("original SWF/ActionScript provenance mismatch")
    return data

def load_payload(path=None):
    path = Path(path) if path else Path(__file__).resolve().parents[1] / "data/original_floors.json"
    raw = path.read_text(encoding="utf-8")
    data = validate_payload(json.loads(raw))
    src = data.get("source", {})
    expected = {"swf_sha256":SWF,"actionscript_sha256":ACTIONSCRIPT,"renderer_actionscript_sha256":RENDERER}
    if any(src.get(k) != v for k,v in expected.items()):
        raise ValueError("original SWF/ActionScript provenance mismatch")
    return data

class FloorReplay:
    """Explicit-position deterministic audit harness; no stairs, combat or modal gates."""
    def __init__(self, payload, floor_id, row, col):
        validate_payload(payload)
        if not isinstance(floor_id,str) or floor_id not in payload["floors"]:
            raise ValueError("unknown original floor")
        grid = deepcopy(payload["floors"][floor_id])
        if type(row) is not int or type(col) is not int or not (0 <= row < 11 and 0 <= col < 11):
            raise ValueError("invalid replay coordinate")
        self.floor_id, self.grid, self.row, self.col = floor_id, grid, row, col
        self.money = 0

    def step(self, arrow_id):
        if type(arrow_id) is not int or arrow_id not in DELTAS:
            raise ValueError("Flash arrow ID must be 1..4")
        dr,dc = DELTAS[arrow_id]; nr,nc = self.row+dr,self.col+dc
        if not (0 <= nr < 11 and 0 <= nc < 11):
            return {"event":"boundary","row":self.row,"col":self.col,"money":self.money}
        tile = self.grid[nr][nc]
        if tile == 39:
            if self.money > (1<<53)-1-300: raise ValueError("money overflow")
            self.money += 300; self.grid[nr][nc] = 0; event = "pickup_money_300"
        elif tile == 0:
            if self.grid[self.row][self.col] in (0,99): self.grid[self.row][self.col] = 0
            self.row,self.col = nr,nc; event = "move"
        elif tile == 1:
            event = "wall"
        else:
            raise ValueError(f"unsupported tile {tile}; refusing to infer its Flash side effects")
        return {"event":event,"row":self.row,"col":self.col,"money":self.money}
