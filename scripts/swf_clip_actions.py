"""Bounded structural parser for SWF PlaceObject2 ClipActions (SWF 5+).

This module preserves AVM1 action bytes; it does not execute them.
"""
from __future__ import annotations

from typing import Any


class ClipActionsFormatError(ValueError):
    """Malformed or unsupported ClipActions payload."""


KEY_PRESS_FLAG = 1 << 17


def _read_uint(data: bytes, offset: int, width: int, label: str) -> int:
    end = offset + width
    if end > len(data):
        raise ClipActionsFormatError(f"truncated {label}")
    return int.from_bytes(data[offset:end], "little")


def _validate_event_flags(flags: int, *, swf_version: int, label: str) -> None:
    # SWF 5 defines bits 0..8. SWF 6 extends the defined set through
    # KeyPress (bit 17); Construct (bit 18) is accepted by v6+ players.
    defined_mask = 0x1FF if swf_version <= 5 else 0x7FFFF
    if flags & ~defined_mask:
        raise ClipActionsFormatError(f"{label} contains reserved event-flag bits")


def parse_clip_actions(data: bytes, *, swf_version: int) -> dict[str, Any]:
    """Parse a complete CLIPACTIONS structure inside its enclosing tag bound.

    CLIPEVENTFLAGS and ClipActionEndFlag are UI16 through SWF 5 and UI32
    from SWF 6 onward. ActionRecordSize counts bytes after its own UI32 field,
    including the optional KeyCode byte.
    """
    if not isinstance(data, bytes):
        raise ClipActionsFormatError("ClipActions payload must be bytes")
    if swf_version < 5:
        raise ClipActionsFormatError("ClipActions requires SWF version 5 or later")
    flag_width = 2 if swf_version <= 5 else 4

    reserved = _read_uint(data, 0, 2, "ClipActions Reserved")
    if reserved != 0:
        raise ClipActionsFormatError("ClipActions Reserved must be zero")
    cursor = 2
    all_flags = _read_uint(data, cursor, flag_width, "AllEventFlags")
    _validate_event_flags(all_flags, swf_version=swf_version, label="AllEventFlags")
    cursor += flag_width

    records: list[dict[str, Any]] = []
    observed_flags = 0
    while True:
        flags = _read_uint(data, cursor, flag_width, "ClipActionRecord EventFlags / ClipActionEndFlag")
        cursor += flag_width
        if flags == 0:
            break
        _validate_event_flags(flags, swf_version=swf_version, label="ClipActionRecord EventFlags")

        size = _read_uint(data, cursor, 4, "ClipActionRecord ActionRecordSize")
        cursor += 4
        action_start = cursor
        action_end = action_start + size
        if action_end > len(data):
            raise ClipActionsFormatError("ClipActionRecord exceeds ClipActions boundary")

        key_code = None
        if swf_version >= 6 and flags & KEY_PRESS_FLAG:
            if size < 2:
                raise ClipActionsFormatError("KeyPress ClipActionRecord requires KeyCode and Actions")
            key_code = data[cursor]
            cursor += 1

        actions = data[cursor:action_end]
        if not actions:
            raise ClipActionsFormatError("ClipActionRecord Actions must not be empty")

        records.append({
            "event_flags": flags,
            "action_record_size": size,
            "key_code": key_code,
            "actions_hex": actions.hex(),
            "actions_offset": cursor,
            "actions_length": len(actions),
        })
        observed_flags |= flags
        cursor = action_end

    if all_flags != observed_flags:
        raise ClipActionsFormatError("AllEventFlags does not match ClipActionRecord flags")

    if cursor != len(data):
        raise ClipActionsFormatError("trailing bytes after ClipActionEndFlag")

    return {
        "reserved": reserved,
        "all_event_flags": all_flags,
        "records": records,
        "bytes_consumed": cursor,
        "actions_executed": False,
    }
