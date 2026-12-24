"""Bounded decoder for legacy SWF PlaceObject (Tag 4)."""
from __future__ import annotations

from typing import Any

from scripts.swf_definesprite import (
    SwfFormatError, _BitReader, decode_matrix, _read_u16,
)


def decode_cxform(data: bytes) -> dict[str, Any]:
    """Decode a non-alpha SWF CXFORM record.

    Multipliers are signed FIXED8 channel coefficients (256 means 1.0).
    Additive terms are signed RGB offsets. The return value includes the
    number of bytes consumed so callers can enforce the enclosing tag bound.
    """
    bits = _BitReader(data)
    has_add_terms = bits.read(1)
    has_mult_terms = bits.read(1)
    width = bits.read(4)
    multipliers = [256, 256, 256]
    additive_terms = [0, 0, 0]
    if has_mult_terms:
        multipliers = [bits.read_signed(width) for _ in range(3)]
    if has_add_terms:
        additive_terms = [bits.read_signed(width) for _ in range(3)]
    return {
        "has_add_terms": bool(has_add_terms),
        "has_mult_terms": bool(has_mult_terms),
        "multipliers_fixed8": multipliers,
        "additive_terms": additive_terms,
        "bytes_consumed": bits.bytes_consumed,
    }


def decode_place_object(payload: bytes) -> dict[str, Any]:
    """Decode CharacterID, Depth, MATRIX and optional CXFORM.

    MATRIX translations remain in twips and scale coefficients remain
    signed FIXED16 integers. CXFORM is present only when bytes remain after
    MATRIX; malformed or unexplained trailing bytes are rejected.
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
    color_transform = None
    if cursor < len(payload):
        color_transform = decode_cxform(payload[cursor:])
        cursor += color_transform["bytes_consumed"]
    if cursor != len(payload):
        raise SwfFormatError("PlaceObject payload has unexplained trailing bytes")
    return {
        "character_id": character_id,
        "depth": depth,
        "matrix": matrix,
        "color_transform": color_transform,
        "remaining_payload_hex": "",
    }
