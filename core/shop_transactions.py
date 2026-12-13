"""Deterministic transaction slices transcribed from pinned FFDec shop exports.

Frames 2, 3 and 5 are modeled independently. This is not an AVM1 interpreter
and does not claim Flash runtime parity.
"""
from __future__ import annotations

from copy import deepcopy

MAX_SAFE_INTEGER = (1 << 53) - 1


def _integer(value: object, name: str) -> int:
    if type(value) is not int or abs(value) > MAX_SAFE_INTEGER:
        raise ValueError(f"{name} must be a safe integer")
    return value


def _validate_state(state: dict) -> dict:
    if type(state) is not dict or set(state) != {"money", "hp", "attack", "defense", "keys"}:
        raise ValueError("state must contain money, hp, attack, defense, keys")
    result = deepcopy(state)
    for name in ("money", "hp", "attack", "defense"):
        _integer(result[name], name)
    if type(result["keys"]) is not dict or set(result["keys"]) != {"yellow", "blue", "red"}:
        raise ValueError("keys must contain yellow, blue, red")
    for name in ("yellow", "blue", "red"):
        _integer(result["keys"][name], f"keys.{name}")
    return result


def apply_shop_transaction(state: dict, frame: int, case_id: int) -> dict:
    """Apply one source-text option and return a new state plus event."""
    current = _validate_state(state)
    if type(frame) is not int or frame not in (2, 3, 5):
        raise ValueError("only audited shop frames 2, 3 and 5 are supported")
    if type(case_id) is not int or case_id not in (1, 2, 3, 4):
        raise ValueError("case_id must be 1, 2, 3, or 4")

    def result(kind: str, sound: str, transition: str = "none") -> dict:
        return {
            "state": deepcopy(current),
            "event": {"kind": kind, "sound_id": sound, "case_id": case_id},
            "transition": transition,
        }

    if case_id == 4:
        mode = "gotoAndPlay:end" if frame in (2, 3) else "gotoAndStop:end"
        return result("shop_closed", "music_07", mode)

    if frame == 2:
        if current["money"] < 25:
            return result("insufficient_funds", "music_09")
        current["money"] -= 25
        if case_id == 1:
            current["hp"] += 800
        elif case_id == 2:
            current["attack"] += 4
        else:
            current["defense"] += 4
        _validate_state(current)
        return result("purchased", "music_11")

    if frame == 3:
        if current["money"] < 100:
            return result("insufficient_funds", "music_09")
        current["money"] -= 100
        if case_id == 1:
            current["hp"] += 4000
        elif case_id == 2:
            current["attack"] += 20
        else:
            current["defense"] += 20
        _validate_state(current)
        return result("purchased", "music_11")

    key_name, reward = (("yellow", 7), ("blue", 35), ("red", 70))[case_id - 1]
    if current["keys"][key_name] < 1:
        return result("insufficient_key", "music_09")
    current["keys"][key_name] -= 1
    current["money"] += reward
    _validate_state(current)
    return result("exchanged", "music_11")
