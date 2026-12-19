"""Small stateful adapter over the source-pinned floor loader and verified move subset.

This is deliberately NOT a complete game runtime: unsupported tiles raise
UnsupportedTileError and no combat, stairs, modal input, animation, or ending is inferred.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

from core.initial_floor_loader import plan_committed_floor_00_spawn
from core.movement_probe import step_move_arrow
from core.input_gate import allows_normal_move
from core.shop_runtime_adapter import apply_shop_to_runtime_state
from core.encounter_pipeline_probe import resolve_encounter as resolve_encounter_pipeline


_COMBAT_TABLE_SOURCE = {
    "swf_sha256": "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9",
    "actionscript_sha256": "2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c",
}


def _canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _load_trusted_monsters() -> dict:
    """Load the repository roster only when its SWF/ActionScript provenance matches."""
    path = Path(__file__).resolve().parents[1] / "data" / "original_combat_tables.json"
    raw = path.read_bytes()
    git_blob_sha = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    if git_blob_sha != "f9d717a0cb45da9215e0ba352c89a7528e6a2a26":
        raise RuntimeError("original combat table Git blob pin mismatch")
    payload = json.loads(raw.decode("utf-8"))
    source = payload.get("source", {})
    if any(source.get(key) != value for key, value in _COMBAT_TABLE_SOURCE.items()):
        raise RuntimeError("original combat table source pin mismatch")
    monsters = payload.get("monsters")
    if type(monsters) is not dict or not monsters:
        raise RuntimeError("original combat table has no trusted monster roster")
    return monsters


class InputBlockedError(RuntimeError):
    """The original Button 856 normal-move gate did not permit movement."""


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
        if any(type(v) is not int or v < 0 or v > (1 << 53) - 1 for v in (life, line, mp, display_kill, key_flag)):
            raise ValueError("life, line, mp and encounter flags must be explicit nonnegative safe integers")
        if display_kill != 0:
            raise ValueError("display_kill must be explicitly idle (0) before encounter")
        trusted_monsters = _load_trusted_monsters()
        if type(monsters) is not dict or _canonical_json(monsters) != _canonical_json(trusted_monsters):
            raise ValueError("monsters must exactly match the source-pinned original combat roster")
        world = {**self._state, "life": life, "line": line, "mp": mp,
                 "display_kill": display_kill, "key_flag": key_flag}
        result = resolve_encounter_pipeline(world, arrow_id, monsters, critical_rolls)
        # The original boss-19 branch sets boss_kills before the encounter gate.
        # Preserve that documented early side effect on rejection, but do not leak
        # temporary context (life/line/mp/display_kill/key_flag) into live state.
        if result["events"] and result["events"][0].get("event") == "encounter_blocked":
            if "boss_kills" in result["state"]:
                self._state["boss_kills"] = result["state"]["boss_kills"]
        else:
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

    def step(self, arrow_id: int, input_flags: dict, *, encounter_context: dict | None = None) -> dict:
        """Dispatch a normal move, or a source-pinned monster tile with explicit context.

        Encounter context is never inferred: callers must supply life/line/mp and
        the deterministic Flash random(200) observations. This adapter still uses
        the deterministic encounter replay pipeline, not a Flash frame clock.
        """
        if self._state is None:
            raise RuntimeError("reset must be called before step")
        if not allows_normal_move(input_flags):
            raise InputBlockedError("normal movement blocked by original Button 856 gate")
        before = self.state
        directions = {1: (0, -1), 2: (0, 1), 3: (-1, 0), 4: (1, 0)}
        if type(arrow_id) is not int or arrow_id not in directions:
            return step_move_arrow(before, arrow_id)  # preserve the probe's exact validation error
        dr, dc = directions[arrow_id]
        nr, nc = before["row"] + dr, before["col"] + dc
        if 0 <= nr < 11 and 0 <= nc < 11:
            tile = before["grid"][nr][nc]
            if 40 <= tile <= 70 or tile in (188, 198):
                if type(encounter_context) is not dict or set(encounter_context) != {
                    "life", "line", "mp", "critical_rolls", "display_kill", "key_flag"
                }:
                    raise ValueError("monster step requires explicit life, line, mp, critical_rolls, display_kill, key_flag")
                result = self.resolve_encounter(
                    arrow_id, _load_trusted_monsters(), encounter_context["critical_rolls"],
                    life=encounter_context["life"], line=encounter_context["line"],
                    mp=encounter_context["mp"], display_kill=encounter_context["display_kill"],
                    key_flag=encounter_context["key_flag"],
                )
                after = self.state
                changed_cells = []
                for row in range(11):
                    for col in range(11):
                        if before["grid"][row][col] != after["grid"][row][col]:
                            changed_cells.append({
                                "row": row, "col": col,
                                "before": before["grid"][row][col],
                                "after": after["grid"][row][col],
                            })
                return {
                    "state": after,
                    "event": result["events"][0]["event"],
                    "changed_cells": changed_cells,
                    "terminal": False,
                    "encounter_preview": result["preview"],
                    "encounter_events": result["events"],
                }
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
