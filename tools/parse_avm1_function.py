"""Bounded structural parser for AVM1 ActionDefineFunction payloads.

This parses only the function header and isolates its bytecode body. It does
not execute AVM1 or claim that the body has been semantically decoded.
"""
from __future__ import annotations

import struct
from typing import Any


def _read_c_string(data: bytes, pos: int, field: str) -> tuple[str, int]:
    end = data.find(b"\\0", pos)
    if end < 0:
        raise ValueError(f"unterminated DefineFunction {field}")
    return data[pos:end].decode("utf-8", errors="replace"), end + 1


def parse_define_function(payload: bytes) -> dict[str, Any]:
    """Parse SWF AVM1 ActionDefineFunction payload with exact bounds checks."""
    pos = 0
    name, pos = _read_c_string(payload, pos, "name")
    if pos + 2 > len(payload):
        raise ValueError("truncated DefineFunction parameter count")
    count = struct.unpack_from("<H", payload, pos)[0]
    pos += 2
    params: list[str] = []
    for index in range(count):
        param, pos = _read_c_string(payload, pos, f"parameter {index}")
        params.append(param)
    if pos + 2 > len(payload):
        raise ValueError("truncated DefineFunction code size")
    code_size = struct.unpack_from("<H", payload, pos)[0]
    pos += 2
    end = pos + code_size
    if end > len(payload):
        raise ValueError("DefineFunction code exceeds declared payload")
    if end != len(payload):
        raise ValueError("trailing bytes after DefineFunction code")
    return {
        "name": name,
        "parameters": params,
        "code_size": code_size,
        "code_offset": pos,
        "code_hex": payload[pos:end].hex(),
    }
