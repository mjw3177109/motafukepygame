"""Small integrated Floor 00 session over the source-pinned map and movement slice.

Unsupported tiles stay fail-closed; this is not a complete game runtime.
"""
from __future__ import annotations
from copy import deepcopy

from core.floor00_loader import load_floor00, validate_floor_payload
from core.movement_probe import UnsupportedTileError, step_move_arrow


class Floor00Session:
    def __init__(self, payload=None):
        # Match the browser session's payload-based construction while retaining
        # the convenient repository-file default for desktop/test callers.
        if payload is None:
            floor = load_floor00()
        else:
            source = validate_floor_payload(payload)
            floor = {
                "grid": [row[:] for row in source["floors"]["00"]],
                "spawn": {"row": 9, "col": 5, "tile": 99},
            }
        self._start = {
            "grid": floor["grid"],
            "row": floor["spawn"]["row"],
            "col": floor["spawn"]["col"],
            "keys": {"yellow": 0, "blue": 0, "red": 0},
        }
        self._state = deepcopy(self._start)

    def reset(self):
        self._state = deepcopy(self._start)
        return self.snapshot()

    def snapshot(self):
        return deepcopy(self._state)

    def step(self, arrow_id):
        row, col = self._state["row"], self._state["col"]
        deltas = {1: (0, -1), 2: (0, 1), 3: (-1, 0), 4: (1, 0)}
        if type(arrow_id) is not int or arrow_id not in deltas:
            raise ValueError("arrow_id must be one of Flash 1,2,3,4")
        dr, dc = deltas[arrow_id]
        nr, nc = row + dr, col + dc
        if not (0 <= nr < 11 and 0 <= nc < 11):
            result = {"state": self.snapshot(), "event": "boundary"}
        else:
            try:
                result = step_move_arrow(self._state, arrow_id)
            except UnsupportedTileError:
                tile = self._state["grid"][nr][nc]
                result = {"state": self.snapshot(), "event": f"unsupported_tile_{tile}"}
        self._state = deepcopy(result["state"])
        return {"state": self.snapshot(), "event": result["event"]}
