"""Small stateful adapter over the source-pinned floor loader and verified move subset.

This is deliberately NOT a complete game runtime: unsupported tiles raise
UnsupportedTileError and no combat, stairs, modal input, animation, or ending is inferred.
"""
from __future__ import annotations

from copy import deepcopy
import math

from core.initial_floor_loader import plan_committed_floor_00_spawn
from core.movement_probe import step_move_arrow
from core.shop_runtime_adapter import apply_shop_to_runtime_state
from core.encounter_pipeline_probe import resolve_encounter as resolve_encounter_pipeline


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
        expected_stats = {"hp": 1000, "attack": 10, "defense": 10}
        for name, value in hero_stats.items():
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError("hero stats must be safe integers")
            if type(value) is float and not value.is_integer():
                raise ValueError("hero stats must be safe integers")
            if abs(value) > (1 << 53) - 1:
                raise ValueError("hero stats must be safe integers")
            if int(value) != expected_stats[name]:
                raise ValueError("hero stats must match original Now_hp/Now_gong/Now_fang initialization")
        from core.original_floor_json import load_original_floor_json
        payload = load_original_floor_json(original_floor_json)
        grid = deepcopy(payload["floors"]["00"])
        hero = spawn["hero"]
        self._state = {
            "floor_id": "00",
            "grid": grid,
            "row": hero["row"],
            "col": hero["col"],
            "hp": int(hero_stats["hp"]),
            "attack": int(hero_stats["attack"]),
            "defense": int(hero_stats["defense"]),
            "money": 0,
            "keys": {"yellow": 0, "blue": 0, "red": 0},
        }
        return self.state

    def load_floor_for_replay(self, original_floor_json: str, floor_id: str, row: int, col: int, hero_stats: dict) -> dict:
        """Load a source-pinned non-start floor at an explicit replay position.

        This is a deterministic audit/replay hook, not an inferred stair transition.
        The normal reset path still validates source pins and original hero stats.
        """
        self.reset(original_floor_json, hero_stats)
        from core.original_floor_json import load_original_floor_json
        payload = load_original_floor_json(original_floor_json)
        if type(floor_id) is not str or floor_id not in payload["floors"]:
            raise ValueError("unknown original floor_id")
        grid = deepcopy(payload["floors"][floor_id])
        if (type(grid) is not list or len(grid) != 11 or any(
                type(line) is not list or len(line) != 11 or any(
                    type(tile) is not int or abs(tile) > (1 << 53) - 1
                    for tile in line) for line in grid)):
            raise ValueError("expected source-pinned 11x11 floor")
        if type(row) is not int or type(col) is not int or not (0 <= row < 11 and 0 <= col < 11):
            raise ValueError("replay position must be an in-bounds integer coordinate")
        self._state.update({"floor_id": floor_id, "grid": grid, "row": row, "col": col})
        return self.state

    def resolve_encounter(self, arrow_id: int, monsters: dict, critical_rolls: list, *, life: int, line: int, mp: int, display_kill: int, key_flag: int) -> dict:
        """Run the audited deterministic encounter pipeline against this runtime state.

        life/line/mp are explicit original-game context inputs: this adapter does
        not infer their progression. critical_rolls are supplied Flash random(200)
        observations. This remains a deterministic harness, not a frame-clock UI.
        """
        if self._state is None:
            raise RuntimeError("reset must be called before resolve_encounter")
        if any(type(v) is not int for v in (life, line, mp, display_kill, key_flag)) or life < 0 or line < 0 or mp < 0:
            raise ValueError("life, line, mp and encounter flags must be explicit integers; life/line/mp must be nonnegative")
        if display_kill != 0:
            raise ValueError("encounter pipeline requires an explicitly idle display_kill=0 state")
        world = {**self._state, "life": life, "line": line, "mp": mp,
                 "display_kill": display_kill, "key_flag": key_flag}
        result = resolve_encounter_pipeline(world, arrow_id, monsters, critical_rolls)
        self._state = result["state"]
        return result

    def apply_shop(self, frame: int, case_id: int, *, money: int | None = None) -> dict:
        """Apply the audited shop slice using the source-initialized live balance.

        An optional caller snapshot is accepted only when it equals the committed
        balance; callers cannot seed or roll back Now_money through this method.
        """
        if self._state is None:
            raise RuntimeError("reset must be called before apply_shop")
        balance = self._state.get("money")
        if type(balance) is not int or balance < 0 or balance > (1 << 53) - 1:
            raise RuntimeError("runtime money state is missing or invalid")
        if money is not None:
            if type(money) is not int or money < 0 or money > (1 << 53) - 1:
                raise ValueError("money snapshot must be a non-negative safe integer")
            if money != balance:
                raise ValueError("money must match the current runtime balance")
        result = apply_shop_to_runtime_state({**self._state, "money": balance}, frame, case_id)
        self._state = result["state"]
        return {"state": self.state, "event": result["event"], "transition": result["transition"]}

    def step(self, arrow_id: int) -> dict:
        """Apply one already-accepted Flash arrow ID; unsupported effects fail closed."""
        if self._state is None:
            raise RuntimeError("reset must be called before step")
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
