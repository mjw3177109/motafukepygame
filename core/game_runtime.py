"""Small stateful adapter over the source-pinned floor loader and verified move subset.

This is deliberately NOT a complete game runtime: unsupported tiles raise
UnsupportedTileError and no combat, stairs, modal navigation, animation, or
ending is inferred.
"""
from __future__ import annotations

from copy import deepcopy

from core.initial_floor_loader import plan_committed_floor_00_spawn
from core.input_gate import allows_normal_move
from core.movement_probe import step_move_arrow


class InputBlockedError(RuntimeError):
    """The original Button 856 normal-move modal gate did not permit movement."""


class GameRuntime:
    """Stateful reset/step shell for the currently verified Floor 00 movement subset."""

    def __init__(self) -> None:
        self._state: dict | None = None

    @property
    def state(self) -> dict:
        if self._state is None:
            raise RuntimeError("reset must be called before reading state")
        return deepcopy(self._state)

    def reset(self, original_floor_json: str, hero_stats: dict) -> dict:
        """Load source-pinned Floor 00; stats are explicit inputs, never guessed here."""
        spawn = plan_committed_floor_00_spawn(original_floor_json)
        if type(hero_stats) is not dict or set(hero_stats) != {"hp", "attack", "defense"}:
            raise ValueError("hero_stats must explicitly provide hp, attack, defense")
        for name, value in hero_stats.items():
            if type(value) is not int or abs(value) > (1 << 53) - 1:
                raise ValueError("hero stats must be safe integers")
        from core.original_floor_json import load_original_floor_json
        payload = load_original_floor_json(original_floor_json)
        grid = deepcopy(payload["floors"]["00"])
        hero = spawn["hero"]
        self._state = {
            "floor_id": "00",
            "grid": grid,
            "row": hero["row"],
            "col": hero["col"],
            "hp": hero_stats["hp"],
            "attack": hero_stats["attack"],
            "defense": hero_stats["defense"],
            "keys": {"yellow": 0, "blue": 0, "red": 0},
        }
        return self.state

    def step(self, arrow_id: int, input_flags: dict) -> dict:
        """Apply an arrow only when the original normal-move modal gate allows it.

        Modal list/jump/text navigation is intentionally not implemented here;
        blocked input raises without changing any world state.
        """
        if self._state is None:
            raise RuntimeError("reset must be called before step")
        if not allows_normal_move(input_flags):
            raise InputBlockedError("normal movement blocked by original input modal gate")
        before = self.state
        result = step_move_arrow(before, arrow_id)
        after = result["state"]
        changed_cells = []
        for row in range(11):
            for col in range(11):
                if before["grid"][row][col] != after["grid"][row][col]:
                    changed_cells.append({
                        "row": row, "col": col,
                        "before": before["grid"][row][col],
                        "after": after["grid"][row][col],
                    })
        self._state = after
        return {
            "state": self.state,
            "event": result["event"],
            "changed_cells": changed_cells,
            "terminal": False,
        }
