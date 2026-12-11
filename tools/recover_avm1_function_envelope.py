"""Forensic recovery of an AVM1 DefineFunction body split from its action record.

This handles the observed Sprite 671 / Frame 3 framing anomaly only as a
bounded byte-layout problem. It does not execute AVM1 or infer shop semantics.
"""
from __future__ import annotations

import struct
from typing import Any


def _scan_records(data: bytes) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    pos = 0
    while pos < len(data):
        start = pos
        opcode = data[pos]
        pos += 1
        length = 0
        if opcode >= 0x80:
            if pos + 2 > len(data):
                raise ValueError(f"truncated action length at {start}")
            length = struct.unpack_from("<H", data, pos)[0]
            pos += 2
        end = pos + length
        if end > len(data):
            raise ValueError(f"action payload exceeds bounded stream at {start}")
        records.append({"offset": start, "opcode": opcode, "length": length, "end": end})
        pos = end
        if opcode == 0:
            if length:
                raise ValueError("End action must have zero payload")
            if pos != len(data):
                raise ValueError("bytes remain after End action")
            break
    return records


def recover_define_function_envelope(
    action_stream: bytes, action_offset: int
) -> dict[str, Any]:
    """Recover a DefineFunction body whose CodeSize extends beyond ActionLength.

    The action header and its declared payload remain separately reported.
    CodeSize is applied to the enclosing DoAction stream, never unbounded file
    data. The body is structurally scanned; Jump/If targets must be instruction
    boundaries or the function-end sentinel.
    """
    if not isinstance(action_offset, int) or isinstance(action_offset, bool):
        raise ValueError("action_offset must be an integer")
    if action_offset < 0 or action_offset + 3 > len(action_stream):
        raise ValueError("truncated DefineFunction action header")
    if action_stream[action_offset] != 0x9B:
        raise ValueError("expected ActionDefineFunction (0x9B)")
    action_length = struct.unpack_from("<H", action_stream, action_offset + 1)[0]
    payload_start = action_offset + 3
    payload_end = payload_start + action_length
    if payload_end > len(action_stream):
        raise ValueError("declared ActionRecord payload exceeds enclosing DoAction")
    payload = action_stream[payload_start:payload_end]

    name_end = payload.find(b"\0")
    if name_end < 0:
        raise ValueError("unterminated DefineFunction name")
    try:
        name = payload[:name_end].decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError("invalid UTF-8 in DefineFunction name") from exc
    pos = name_end + 1
    if pos + 2 > len(payload):
        raise ValueError("truncated DefineFunction parameter count")
    parameter_count = struct.unpack_from("<H", payload, pos)[0]
    pos += 2
    parameters = []
    for index in range(parameter_count):
        end = payload.find(b"\0", pos)
        if end < 0:
            raise ValueError(f"unterminated DefineFunction parameter {index}")
        try:
            parameters.append(payload[pos:end].decode("utf-8", errors="strict"))
        except UnicodeDecodeError as exc:
            raise ValueError(f"invalid UTF-8 in DefineFunction parameter {index}") from exc
        pos = end + 1
    if pos + 2 != len(payload):
        raise ValueError("expected CodeSize as the final two bytes of ActionRecord payload")
    code_size = struct.unpack_from("<H", payload, pos)[0]
    code_start = payload_end
    code_end = code_start + code_size
    if code_end > len(action_stream):
        raise ValueError("DefineFunction CodeSize exceeds enclosing DoAction stream")

    code = action_stream[code_start:code_end]
    records = _scan_records(code)
    boundaries = {row["offset"] for row in records}
    branches = []
    for row in records:
        if row["opcode"] not in (0x99, 0x9D):
            continue
        if row["length"] != 2:
            raise ValueError(f"branch action at {row['offset']} must have 2-byte displacement")
        displacement = struct.unpack_from("<h", code, row["offset"] + 3)[0]
        target = row["end"] + displacement
        if target not in boundaries and target != code_size:
            raise ValueError(f"branch at {row['offset']} targets non-boundary {target}")
        branches.append({
            "offset": row["offset"],
            "opcode": row["opcode"],
            "displacement": displacement,
            "target": target,
            "targets_function_end": target == code_size,
        })

    trailing = action_stream[code_end:]
    trailing_records = _scan_records(trailing) if trailing else []
    return {
        "name": name,
        "parameters": parameters,
        "action_offset": action_offset,
        "action_length": action_length,
        "payload_start": payload_start,
        "payload_end": payload_end,
        "code_size": code_size,
        "code_start": code_start,
        "code_end": code_end,
        "code_hex": code.hex(),
        "code_records": len(records),
        "branch_count": len(branches),
        "branches": branches,
        "trailing_length": len(trailing),
        "trailing_hex": trailing.hex(),
        "trailing_records": len(trailing_records),
        "trailing_ends_with_end": bool(trailing_records and trailing_records[-1]["opcode"] == 0),
        "semantic_interpretation": False,
        "avm1_execution": False,
    }
