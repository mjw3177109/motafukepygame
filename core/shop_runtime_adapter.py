"""Bridge the audited shop transaction slice to the existing GameRuntime state shape.

This is a pure state transition adapter; the caller owns committing the returned state.
"""
from __future__ import annotations

from copy import deepcopy
from core.shop_transactions import apply_shop_transaction


def apply_shop_to_runtime_state(runtime_state: dict, frame: int, case_id: int) -> dict:
    required = {"floor_id", "grid", "row", "col", "money", "hp", "attack", "defense", "keys"}
    if type(runtime_state) is not dict or not required.issubset(runtime_state):
        raise ValueError("runtime_state is missing GameRuntime fields")
    shop_state = {
        "money": runtime_state.get("money"),
        "hp": runtime_state["hp"],
        "attack": runtime_state["attack"],
        "defense": runtime_state["defense"],
        "keys": deepcopy(runtime_state["keys"]),
    }
    result = apply_shop_transaction(shop_state, frame, case_id)
    updated = deepcopy(runtime_state)
    updated.update({
        "hp": result["state"]["hp"],
        "attack": result["state"]["attack"],
        "defense": result["state"]["defense"],
        "keys": result["state"]["keys"],
        "money": result["state"]["money"],
    })
    return {
        "state": updated,
        "event": result["event"],
        "transition": result["transition"],
    }
