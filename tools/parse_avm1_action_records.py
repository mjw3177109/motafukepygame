"""Bounded, lossless structural decoder for AVM1 ActionRecords.

This module does not execute actions or assign game semantics. Offsets are
relative to the supplied action byte stream (not the containing SWF file).
"""
from __future__ import annotations

import hashlib
import struct


def parse_action_records(data: bytes) -> list[dict]:
    """Decode AVM1 record boundaries and preserve each raw payload.

    AVM1 opcodes below 0x80 are short actions with no length field. Opcodes
    at or above 0x80 carry a little-endian uint16 payload length. ActionEnd
    (0x00) is mandatory and must be the final byte in this bounded stream.
    """
    if not isinstance(data, bytes):
        raise TypeError("AVM1 action stream must be bytes")

    records = []
    pos = 0
    ended = False
    while pos < len(data):
        start = pos
        opcode = data[pos]
        pos += 1

        if opcode == 0:
            records.append({
                "action_offset": start,
                "opcode": opcode,
                "name": "ActionEnd",
                "payload_offset": pos,
                "payload_length": 0,
                "payload_sha256": hashlib.sha256(b"").hexdigest(),
                "payload_hex": "",
            })
            ended = True
            if pos != len(data):
                raise ValueError(f"bytes after ActionEnd at byte {pos}")
            break

        if opcode < 0x80:
            payload = b""
            payload_offset = pos
        else:
            if pos + 2 > len(data):
                raise ValueError(f"truncated action length at byte {pos}")
            length = struct.unpack_from("<H", data, pos)[0]
            pos += 2
            payload_offset = pos
            end = pos + length
            if end > len(data):
                raise ValueError(f"action payload exceeds stream at byte {start}")
            payload = data[pos:end]
            pos = end

        records.append({
            "action_offset": start,
            "opcode": opcode,
            "name": "UnknownAction",
            "payload_offset": payload_offset,
            "payload_length": len(payload),
            "payload_sha256": hashlib.sha256(payload).hexdigest(),
            "payload_hex": payload.hex(),
        })

    if not ended:
        raise ValueError("missing ActionEnd terminator")
    return records
