"""Bounded decoder for legacy SWF PlaceObject (Tag 4)."""
from __future__ import annotations

from typing import Any

from scripts.swf_definesprite import SwfFormatError, decode_matrix, _read_u16


def decode_place_object(payload: bytes) -> dict[str, Any]:
    """Decode CharacterID, Depth and MATRIX; leave optional CXFORM opaque.

    PlaceObject's trailing CXFORM is intentionally not interpreted here.
    The returned MATRIX is decoded in source units (FIXED16 and twips).
    """
    if len(payload) < 5:
        raise SwfFormatError("PlaceObject payload is shorter than CharacterID, Depth and MATRIX")
    character_id = _read_u16(payload, 0)
    depth = _read_u16(payload, 2)
    if character_id == 0:
        raise SwfFormatError("PlaceObject CharacterID must be non-zero")
    if depth == 0:
        raise SwfFormatError("PlaceObject Depth must be non-zero")
    matrix = decode_matrix(payload[4:])
    cursor = 4 + matrix["bytes_consumed"]
    return {
        "character_id": character_id,
        "depth": depth,
        "matrix": matrix,
        "remaining_payload_hex": payload[cursor:].hex(),
    }
