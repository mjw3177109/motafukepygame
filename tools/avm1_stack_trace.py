"""Fail-closed AVM1 trace core for a deliberately small verified opcode subset.

This is an analysis aid, not a complete Flash Player/AVM1 implementation.
Unsupported opcodes stop execution with their ActionRecord offset.
"""
from __future__ import annotations

from copy import deepcopy
from enum import Enum
from math import isnan


class UnsupportedAVM1Opcode(RuntimeError):
    pass


class AVM1StackError(RuntimeError):
    pass


class _AVM1Undefined(Enum):
    VALUE = "undefined"


AVM1_UNDEFINED = _AVM1Undefined.VALUE


def _truthy(value):
    # Avoid Python equality on arbitrary objects: AVM1 object ToBoolean is
    # truthy and must not invoke user-defined valueOf/equals-like behavior.
    if value is AVM1_UNDEFINED or value is None:
        return False
    if type(value) is bool:
        return value
    if type(value) is int:
        return value != 0
    if type(value) is float:
        return not isnan(value) and value != 0
    if type(value) is str:
        return len(value) != 0
    # Arrays and objects are truthy regardless of Python __eq__ overloads.
    return True


def _strict_equal(left, right):
    """AVM1 StrictEquals for the verified primitive subset.

    AVM1 has one Number type: integral and floating Python representations
    therefore compare as numbers. Booleans remain a distinct type.
    """
    if left is AVM1_UNDEFINED or right is AVM1_UNDEFINED:
        return left is AVM1_UNDEFINED and right is AVM1_UNDEFINED
    left_number = type(left) in (int, float)
    right_number = type(right) in (int, float)
    if left_number or right_number:
        return left_number and right_number and left == right
    if type(left) is not type(right):
        return False
    return left == right


def trace_actions(actions, *, variables=None, max_steps=10000):
    """Execute a bounded subset of decoded ActionRecords and return trace rows.

    Supported: Push, Pop, GetVariable, SetVariable, Add2, Subtract,
    Less2 (numeric subset), Not (primitive ToBoolean subset), StrictEquals,
    GetMember (plain dictionaries only), Jump and If. All other records fail closed.
    """
    env = deepcopy(variables or {})
    stack = []
    trace = []
    pc = 0
    steps = 0

    def pop(action):
        if not stack:
            raise AVM1StackError(
                f"stack underflow at action offset {action['offset']}"
            )
        return stack.pop()

    while 0 <= pc < len(actions):
        if steps >= max_steps:
            raise AVM1StackError("AVM1 trace step limit exceeded")
        action = actions[pc]
        name = action["name"]
        before = deepcopy(stack)
        next_pc = pc + 1

        if name == "Push":
            for item in action.get("push_values", []):
                kind = item["type"]
                if kind in (8, 9):
                    stack.append(item["constant_value"])
                elif kind == 2:
                    stack.append(None)
                elif kind == 3:
                    stack.append(AVM1_UNDEFINED)
                elif kind in (0, 1, 5, 6, 7):
                    stack.append(item.get("value"))
                else:
                    raise UnsupportedAVM1Opcode(
                        f"Push type {kind} at action offset {action['offset']}"
                    )
        elif name == "Pop":
            pop(action)
        elif name == "GetVariable":
            key = pop(action)
            if not isinstance(key, str):
                raise AVM1StackError(
                    f"GetVariable name is not a string at offset {action['offset']}"
                )
            if key not in env:
                raise AVM1StackError(
                    f"unbound AVM1 variable {key!r} at offset {action['offset']}"
                )
            stack.append(env[key])
        elif name == "SetVariable":
            value = pop(action)
            key = pop(action)
            if not isinstance(key, str):
                raise AVM1StackError(
                    f"SetVariable name is not a string at offset {action['offset']}"
                )
            env[key] = value
        elif name == "GetMember":
            member = pop(action)
            target = pop(action)
            if not isinstance(member, str):
                raise AVM1StackError(
                    f"GetMember name is not a string at offset {action['offset']}"
                )
            if type(target) is not dict:
                raise AVM1StackError(
                    f"GetMember target is not a verified plain object at offset {action['offset']}"
                )
            if member not in target:
                raise AVM1StackError(
                    f"unbound AVM1 member {member!r} at offset {action['offset']}"
                )
            stack.append(target[member])
        elif name == "Not":
            # ActionNot is logical negation over the verified primitive
            # ToBoolean subset; object coercion remains outside this core.
            stack.append(not _truthy(pop(action)))
        elif name in ("Add2", "Subtract", "Less2", "StrictEquals"):
            right = pop(action)
            left = pop(action)
            if name == "Less2":
                # Deliberately verified numeric subset only. AVM1 coercion of
                # strings, objects, null and undefined is not inferred here.
                if type(left) not in (int, float) or type(right) not in (int, float):
                    raise AVM1StackError(
                        f"non-numeric Less2 operands at offset {action['offset']}"
                    )
                stack.append(left < right)
            elif name == "Add2":
                if type(left) not in (int, float, str) or type(right) not in (int, float, str):
                    raise AVM1StackError(f"unsupported Add2 operands at offset {action['offset']}")
                stack.append(left + right)
            elif name == "Subtract":
                if type(left) not in (int, float) or type(right) not in (int, float):
                    raise AVM1StackError(f"non-numeric Subtract operands at offset {action['offset']}")
                stack.append(left - right)
            else:
                stack.append(_strict_equal(left, right))
        elif name in ("Jump", "If"):
            target = action.get("branch_target_record_index")
            if type(target) is not int or not 0 <= target <= len(actions):
                raise AVM1StackError(f"invalid branch target at offset {action['offset']}")
            take = name == "Jump" or _truthy(pop(action))
            if take:
                next_pc = target
        else:
            raise UnsupportedAVM1Opcode(
                f"unsupported AVM1 action {name} (0x{action['opcode']:02x}) "
                f"at offset {action['offset']}"
            )

        trace.append({
            "record_index": pc,
            "offset": action["offset"],
            "action": name,
            "stack_before": before,
            "stack_after": deepcopy(stack),
            "variables_after": deepcopy(env),
            "next_record_index": next_pc,
        })
        pc = next_pc
        steps += 1

    return {"trace": trace, "stack": stack, "variables": env, "steps": steps}
