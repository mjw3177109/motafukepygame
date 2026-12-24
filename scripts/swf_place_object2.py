"""Bounded decoder for SWF PlaceObject2 optional fields (Tag 26).

MATRIX, CXFORMWITHALPHA, Ratio, Name, ClipDepth and the ClipActions
container are decoded in SWF field order. AVM1 action bytes remain opaque.
"""
from __future__ import annotations

from typing import Any

from scripts.swf_clip_actions import parse_clip_actions
from scripts.swf_definesprite import (
    SwfFormatError,
    _read_u16,
    decode_place_object2,
    decode_place_object2_matrix,
)


def decode_place_object2_fields(payload: bytes, *, swf_version: int = 10) -> dict[str, Any]:
    """Decode PlaceObject2 fields in SWF order without silently dropping bytes."""
    if swf_version < 1:
        raise SwfFormatError("invalid SWF version for PlaceObject2 string decoding")

    header = decode_place_object2(payload)
    depth = header["depth"]
    if depth == 0:
        raise SwfFormatError("PlaceObject2 Depth must be non-zero")
    if header["has_character"] and (header["character_id"] is None or header["character_id"] == 0):
        raise SwfFormatError("PlaceObject2 CharacterID must be non-zero")

    decoded = decode_place_object2_matrix(payload)
    cursor = 3 + (2 if header["has_character"] else 0)
    matrix = decoded.get("matrix")
    if matrix is not None:
        cursor += matrix["bytes_consumed"]
    color_transform = decoded.get("color_transform")
    if color_transform is not None:
        cursor += color_transform["bytes_consumed"]

    ratio = None
    if header["has_ratio"]:
        ratio = _read_u16(payload, cursor)
        cursor += 2

    name = None
    if header["has_name"]:
        terminator = payload.find(b"\\x00", cursor)
        if terminator < 0:
            raise SwfFormatError("PlaceObject2 Name is missing its null terminator")
        raw_name = payload[cursor:terminator]
        try:
            name = raw_name.decode("utf-8" if swf_version >= 6 else "latin-1")
        except UnicodeDecodeError as exc:
            raise SwfFormatError("PlaceObject2 Name is not valid UTF-8") from exc
        cursor = terminator + 1

    clip_depth = None
    if header["has_clip_depth"]:
        clip_depth = _read_u16(payload, cursor)
        cursor += 2
        if clip_depth == 0:
            raise SwfFormatError("PlaceObject2 ClipDepth must be non-zero")

    clip_actions_raw = None
    clip_actions = None
    if header["has_clip_actions"]:
        if swf_version < 5:
            raise SwfFormatError("PlaceObject2 ClipActions requires SWF version 5 or later")
        if cursor >= len(payload):
            raise SwfFormatError("PlaceObject2 ClipActions flag has no payload")
        clip_actions_raw = payload[cursor:]
        try:
            clip_actions = parse_clip_actions(clip_actions_raw, swf_version=swf_version)
        except ValueError as exc:
            raise SwfFormatError(f"invalid PlaceObject2 ClipActions: {exc}") from exc
        cursor += clip_actions["bytes_consumed"]

    if cursor != len(payload):
        raise SwfFormatError("PlaceObject2 payload has unexplained trailing bytes")

    return {
        **header,
        "matrix": matrix,
        "color_transform": color_transform,
        "ratio": ratio,
        "name": name,
        "clip_depth": clip_depth,
        "clip_actions_raw_hex": clip_actions_raw.hex() if clip_actions_raw is not None else None,
        "clip_actions": clip_actions,
        "clip_actions_decoded": clip_actions is not None,
        "bytes_consumed": cursor,
    }
