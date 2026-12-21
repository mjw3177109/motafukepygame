"""Strict decoder for SWF RemoveObject (Tag 5)."""
from __future__ import annotations

import struct


class RemoveObjectFormatError(ValueError):
    """Malformed RemoveObject payload."""


def decode_remove_object(payload: bytes) -> dict[str, int]:
    """Decode Tag 5's exact UI16 CharacterID + UI16 Depth payload."""
    if len(payload) != 4:
        raise RemoveObjectFormatError(
            "RemoveObject payload must contain exactly CharacterID and Depth (4 bytes)"
        )
    character_id, depth = struct.unpack("<HH", payload)
    if character_id == 0:
        raise RemoveObjectFormatError("RemoveObject CharacterID must be non-zero")
    if depth == 0:
        raise RemoveObjectFormatError("RemoveObject Depth must be non-zero")
    return {"character_id": character_id, "depth": depth}
