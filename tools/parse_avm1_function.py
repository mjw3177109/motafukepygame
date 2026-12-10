"""Bounded structural parsers for AVM1 function payloads."""
from __future__ import annotations

import struct
from typing import Any


def _read_c_string(data: bytes, pos: int, field: str) -> tuple[str, int]:
    end = data.find(b"\0", pos)
    if end < 0:
        raise ValueError(f"unterminated DefineFunction {field}")
    try:
        value = data[pos:end].decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"invalid UTF-8 in DefineFunction {field} at byte {pos + exc.start}") from exc
    return value, end + 1


def _read_code_tail(payload: bytes, pos: int, label: str) -> dict[str, Any]:
    if pos + 2 > len(payload):
        raise ValueError(f"truncated {label} code size")
    code_size = struct.unpack_from("<H", payload, pos)[0]
    pos += 2
    end = pos + code_size
    if end > len(payload):
        raise ValueError(f"{label} code exceeds declared payload")
    if end != len(payload):
        raise ValueError(f"trailing bytes after {label} code")
    return {"code_size": code_size, "code_offset": pos, "code_hex": payload[pos:end].hex()}


def parse_define_function(payload: bytes) -> dict[str, Any]:
    """Parse AVM1 ActionDefineFunction (0x9B)."""
    pos = 0
    name, pos = _read_c_string(payload, pos, "name")
    if pos + 2 > len(payload):
        raise ValueError("truncated DefineFunction parameter count")
    count = struct.unpack_from("<H", payload, pos)[0]
    pos += 2
    params = []
    for index in range(count):
        param, pos = _read_c_string(payload, pos, f"parameter {index}")
        params.append(param)
    result = _read_code_tail(payload, pos, "DefineFunction")
    return {"name": name, "parameters": params, **result}


# ActionDefineFunction2 flag bits (SWF specification, least-significant bit first).
_FUNCTION2_FLAGS = {
    "preload_parent": 0x0001,
    "preload_root": 0x0002,
    "suppress_super": 0x0004,
    "preload_super": 0x0008,
    "suppress_arguments": 0x0010,
    "preload_arguments": 0x0020,
    "suppress_this": 0x0040,
    "preload_this": 0x0080,
    "preload_global": 0x0100,
}


def parse_define_function2(payload: bytes) -> dict[str, Any]:
    """Parse AVM1 ActionDefineFunction2 (0x8E), preserving register metadata."""
    pos = 0
    name, pos = _read_c_string(payload, pos, "name")
    if pos + 5 > len(payload):
        raise ValueError("truncated DefineFunction2 fixed header")
    count = struct.unpack_from("<H", payload, pos)[0]
    pos += 2
    register_count = payload[pos]
    pos += 1
    flags = struct.unpack_from("<H", payload, pos)[0]
    pos += 2
    if flags & ~0x01FF:
        raise ValueError("reserved DefineFunction2 flag bits must be zero")
    decoded_flags = {key: bool(flags & mask) for key, mask in _FUNCTION2_FLAGS.items()}
    for preload, suppress in (
        ("preload_super", "suppress_super"),
        ("preload_arguments", "suppress_arguments"),
        ("preload_this", "suppress_this"),
    ):
        if decoded_flags[preload] and decoded_flags[suppress]:
            raise ValueError(f"conflicting DefineFunction2 flags: {preload}/{suppress}")
    params = []
    for index in range(count):
        if pos >= len(payload):
            raise ValueError(f"truncated DefineFunction2 parameter {index} register")
        register = payload[pos]
        pos += 1
        if register > register_count:
            raise ValueError(
                f"DefineFunction2 parameter {index} register {register} "
                f"exceeds RegisterCount {register_count}"
            )
        param, pos = _read_c_string(payload, pos, f"parameter {index}")
        params.append({"register": register, "name": param})
    result = _read_code_tail(payload, pos, "DefineFunction2")
    return {
        "name": name,
        "parameters": params,
        "register_count": register_count,
        "flags_raw": flags,
        "flags": decoded_flags,
        **result,
    }
