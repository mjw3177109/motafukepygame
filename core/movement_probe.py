"""Verified, deliberately incomplete subset of Flash Move_arrow.

Input is a JSON-compatible snapshot; no input mutation. This does NOT implement
input-modal gates, sprites, audio, fights, stairs, scripts, or game completion.
"""
from __future__ import annotations

from copy import deepcopy

# Flash arrow IDs, not keyboard key codes. [row, column] is mt_line[x][y].
DELTAS = {1: (0, -1), 2: (0, 1), 3: (-1, 0), 4: (1, 0)}
KEY_PICKUPS = {6: "yellow", 7: "blue", 8: "red"}
KEY_DOORS = {2: "yellow", 3: "blue", 4: "red"}
STAT_PICKUPS = {9: ("defense", 3), 10: ("attack", 3), 11: ("hp", 200), 12: ("hp", 500)}
# Source-pinned from frame_4346/DoAction_2.as: Tile 39 is a gold block worth 300.
MONEY_PICKUPS = {39: 300}

# JSON/HTML5 Number.isSafeInteger domain; applies to every grid cell.
MAX_SAFE_INTEGER = (1 << 53) - 1


class UnsupportedTileError(ValueError):
    """A tile has original side effects not yet implemented or verified."""


def step_move_arrow(snapshot: dict, arrow_id: int) -> dict:
    """Return {state, event} for a known tile interaction only.

    Only invoke this after the original keyboard/UI gating has accepted input.
    The caller is responsible for all animation and modal completion.
    """
    if type(arrow_id) is not int or arrow_id not in DELTAS:
        raise ValueError("arrow_id must be one of Flash 1,2,3,4")
    state = deepcopy(snapshot)
    grid = state["grid"]
    if (type(grid) is not list or len(grid) != 11 or any(
            type(line) is not list or len(line) != 11 or any(
                type(value) is not int or abs(value) > MAX_SAFE_INTEGER
                for value in line) for line in grid)):
        raise ValueError("expected 11x11 original floor")
    # Reject malformed JSON inventory before pickup/door arithmetic. Negative
    # counts remain legal inputs here: the original locked-door fixture uses -1.
    keys = state.get("keys")
    if type(keys) is not dict or any(
            type(keys.get(color)) is not int or abs(keys[color]) > MAX_SAFE_INTEGER
            for color in ("yellow", "blue", "red")):
        raise ValueError("expected safe-integer key inventory")
    row, col = state["row"], state["col"]
    if not (type(row) is int and type(col) is int and 0 <= row < 11 and 0 <= col < 11):
        raise ValueError("invalid original row/column")
    dr, dc = DELTAS[arrow_id]
    nr, nc = row + dr, col + dc
    if not (0 <= nr < 11 and 0 <= nc < 11):
        return {"state": state, "event": "boundary"}
    tile = grid[nr][nc]
    if type(tile) is not int:
        raise ValueError("tile must be an integer")
    if tile in (0, 97, 98, 99):
        # Flash Move_arrow permits all four tiles; only an old 99 is erased.
        if grid[row][col] in (0, 99):
            grid[row][col] = 0
        state["row"], state["col"] = nr, nc
        return {"state": state, "event": "move"}
    if tile == 1:
        return {"state": state, "event": "wall"}
    if tile in KEY_PICKUPS:
        key = KEY_PICKUPS[tile]
        if state["keys"][key] == MAX_SAFE_INTEGER:
            raise ValueError("key inventory overflow")
        state["keys"][key] += 1
        grid[nr][nc] = 0
        return {"state": state, "event": "pickup_" + key + "_key"}
    if tile in KEY_DOORS:
        key = KEY_DOORS[tile]
        if state["keys"][key] <= 0:
            return {"state": state, "event": "locked_" + key + "_door"}
        state["keys"][key] -= 1
        grid[nr][nc] = 0
        return {"state": state, "event": "open_" + key + "_door"}
    if tile in MONEY_PICKUPS:
        amount = MONEY_PICKUPS[tile]
        if type(state.get("money")) is not int or state["money"] < 0 or state["money"] > MAX_SAFE_INTEGER:
            raise ValueError("expected safe-integer money balance")
        if state["money"] > MAX_SAFE_INTEGER - amount:
            raise ValueError("money balance overflow")
        state["money"] += amount
        grid[nr][nc] = 0
        return {"state": state, "event": "pickup_money_" + str(amount)}
    if tile in STAT_PICKUPS:
        stat, amount = STAT_PICKUPS[tile]
        # Reject coerced/missing stats and precision loss before modifying a tile.
        if type(state.get(stat)) is not int or abs(state[stat]) > MAX_SAFE_INTEGER:
            raise ValueError("expected safe-integer hero stat")
        if state[stat] > MAX_SAFE_INTEGER - amount:
            raise ValueError("hero stat overflow")
        state[stat] += amount
        grid[nr][nc] = 0
        return {"state": state, "event": "pickup_" + stat + "_" + str(amount)}
    raise UnsupportedTileError(f"tile {tile} needs original event/animation verification")
