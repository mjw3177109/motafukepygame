"""Structural AVM1 action-record decoder.

This module deliberately does not execute AVM1 or infer game semantics.
"""
from __future__ import annotations

import json
import struct
from typing import Any

NAMES = {
    0x00: "End", 0x04: "NextFrame", 0x06: "Play", 0x07: "Stop",
    0x0A: "Add", 0x0B: "Subtract", 0x0C: "Multiply", 0x0D: "Divide",
    0x0E: "Equals", 0x0F: "Less", 0x10: "And", 0x11: "Or",
    0x12: "Not", 0x13: "StringEquals", 0x17: "Pop",
    0x18: "ToInteger", 0x1C: "GetVariable", 0x1D: "SetVariable",
    0x21: "StringAdd", 0x22: "GetProperty", 0x23: "SetProperty",
    0x2B: "SetTarget", 0x3A: "Delete", 0x3C: "DefineLocal",
    0x41: "DefineLocal2", 0x42: "InitArray", 0x43: "InitObject",
    0x44: "TypeOf", 0x45: "TargetPath", 0x46: "Enumerate",
    0x47: "Add2", 0x48: "Less2", 0x49: "Equals2",
    0x4A: "ToNumber", 0x4B: "ToString", 0x4C: "PushDuplicate",
    0x4D: "StackSwap", 0x4E: "GetMember", 0x4F: "SetMember",
    0x52: "CallMethod", 0x53: "NewMethod", 0x66: "StrictEquals",
    0x83: "GetURL", 0x87: "StoreRegister", 0x88: "ConstantPool",
    0x8E: "DefineFunction2", 0x96: "Push", 0x99: "Jump",
    0x9B: "DefineFunction", 0x9D: "If",
}


def _push_values(data: bytes) -> list[dict[str, Any]]:
    values, pos = [], 0
    while pos < len(data):
        kind = data[pos]
        pos += 1
        item: dict[str, Any] = {"type": kind}
        if kind == 0:
            end = data.find(b"\0", pos)
            if end < 0:
                raise ValueError("unterminated ActionPush string")
            raw_string = data[pos:end]
            try:
                item["value"] = raw_string.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                raise ValueError(f"invalid UTF-8 in ActionPush string at byte {pos + exc.start}") from exc
            item["raw_hex"] = raw_string.hex()
            pos = end + 1
        elif kind in (1, 6):
            size = 4 if kind == 1 else 8
            if pos + size > len(data):
                raise ValueError("truncated ActionPush floating-point value")
            raw = data[pos:pos + size]
            item["raw_hex"] = raw.hex()
            item["value"] = struct.unpack("<f", raw)[0] if kind == 1 else struct.unpack("<d", raw[4:8] + raw[0:4])[0]
            pos += size
        elif kind in (2, 3):
            item["value"] = None
        elif kind == 4:
            if pos >= len(data):
                raise ValueError("truncated ActionPush register")
            item["value"] = data[pos]; pos += 1
        elif kind == 5:
            if pos >= len(data):
                raise ValueError("truncated ActionPush boolean")
            item["value"] = bool(data[pos]); pos += 1
        elif kind == 7:
            if pos + 4 > len(data):
                raise ValueError("truncated ActionPush integer")
            item["value"] = struct.unpack_from("<i", data, pos)[0]; pos += 4
        elif kind == 8:
            if pos >= len(data):
                raise ValueError("truncated ActionPush constant8")
            item["constant_index"] = data[pos]; pos += 1
        elif kind == 9:
            if pos + 2 > len(data):
                raise ValueError("truncated ActionPush constant16")
            item["constant_index"] = struct.unpack_from("<H", data, pos)[0]; pos += 2
        else:
            raise ValueError(f"unsupported ActionPush value type {kind}")
        values.append(item)
    return values


def _constant_pool(data: bytes) -> list[str]:
    if len(data) < 2:
        raise ValueError("truncated ConstantPool count")
    count = struct.unpack_from("<H", data, 0)[0]
    values, pos = [], 2
    for _ in range(count):
        end = data.find(b"\0", pos)
        if end < 0:
            raise ValueError("unterminated ConstantPool string")
        raw_string = data[pos:end]
        try:
            values.append(raw_string.decode("utf-8", errors="strict"))
        except UnicodeDecodeError as exc:
            raise ValueError(f"invalid UTF-8 in ConstantPool string at byte {pos + exc.start}") from exc
        pos = end + 1
    if pos != len(data):
        raise ValueError("trailing bytes in ConstantPool payload")
    return values


def decode_actions(raw: bytes, *, require_end: bool = True, decode_operands: bool = True, initial_constant_pool: list[str] | None = None, _depth: int = 0, max_function_depth: int = 32) -> list[dict[str, Any]]:
    """Decode one action list; optionally decode operands beyond record framing."""
    if _depth > max_function_depth:
        raise ValueError("AVM1 function nesting limit exceeded")
    records, pos, ended = [], 0, False
    constant_pool: list[str] = list(initial_constant_pool or [])
    while pos < len(raw):
        start = pos
        opcode = raw[pos]; pos += 1
        length = 0
        if opcode >= 0x80:
            if pos + 2 > len(raw):
                raise ValueError("truncated long action length")
            length = struct.unpack_from("<H", raw, pos)[0]; pos += 2
        end = pos + length
        if end > len(raw):
            raise ValueError("action payload exceeds action-list boundary")
        payload = raw[pos:end]
        record: dict[str, Any] = {
            "offset": start, "opcode": opcode, "name": NAMES.get(opcode, f"Unknown_0x{opcode:02x}"),
            "length": length, "payload_hex": payload.hex(),
        }
        if opcode == 0x96 and decode_operands:
            values = _push_values(payload)
            for value in values:
                if value["type"] in (8, 9):
                    index = value["constant_index"]
                    if index >= len(constant_pool):
                        raise ValueError(f"ActionPush constant index {index} out of range for pool size {len(constant_pool)}")
                    value["constant_value"] = constant_pool[index]
            record["push_values"] = values
        elif opcode == 0x88 and decode_operands:
            constant_pool = _constant_pool(payload)
            record["constant_pool"] = constant_pool
        elif opcode in (0x9B, 0x8E) and decode_operands:
            from tools.parse_avm1_function import parse_define_function, parse_define_function2
            function = parse_define_function(payload) if opcode == 0x9B else parse_define_function2(payload)
            body = bytes.fromhex(function["code_hex"])
            function["actions"] = decode_actions(body, require_end=False, initial_constant_pool=constant_pool, _depth=_depth + 1, max_function_depth=max_function_depth)
            record["function"] = function
        elif opcode in (0x99, 0x9D):
            if len(payload) != 2:
                raise ValueError("ActionJump/ActionIf payload must be exactly 2 bytes")
            displacement = struct.unpack("<h", payload)[0]
            record["branch_displacement"] = displacement
            record["branch_target_offset"] = end + displacement
        elif opcode == 0x00:
            if length:
                raise ValueError("End action must not carry a payload")
            ended = True
            if end != len(raw):
                raise ValueError("bytes remain after AVM1 End action")
        records.append(record)
        pos = end
        if ended:
            break
    if require_end and not ended:
        raise ValueError("DoAction stream has no AVM1 End action")
    # AVM1 branch displacements are relative to the byte after the branch
    # record. Resolve only after every instruction boundary is known.
    boundaries = {record["offset"]: index for index, record in enumerate(records)}
    for record in records:
        if "branch_target_offset" in record:
            target = record["branch_target_offset"]
            if target == len(raw) and not require_end:
                # A bounded function body may branch to its exclusive end
                # sentinel; there is intentionally no ActionRecord there.
                record["branch_target_record_index"] = len(records)
                record["branch_target_is_function_end"] = True
                continue
            if target not in boundaries:
                raise ValueError(
                    f"AVM1 branch target {target} is not an ActionRecord boundary"
                )
            record["branch_target_record_index"] = boundaries[target]
    return records


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hex_bytes", help="DoAction payload as hexadecimal")
    args = parser.parse_args()
    print(json.dumps(decode_actions(bytes.fromhex(args.hex_bytes)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
