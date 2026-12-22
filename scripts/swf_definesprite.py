"""Bounded SWF/DefineSprite tag reader.

This module preserves raw tag payloads; it does not execute AVM1 or infer
renderer timing. Offsets refer to the uncompressed SWF byte stream.
"""
from __future__ import annotations

import struct
import zlib
from typing import Any


class SwfFormatError(ValueError):
    """Malformed or unsupported SWF input."""


def _read_u16(data: bytes, offset: int) -> int:
    if offset + 2 > len(data):
        raise SwfFormatError("truncated UI16")
    return struct.unpack_from("<H", data, offset)[0]


def decode_place_object2(payload: bytes) -> dict[str, Any]:
    """Decode the fixed PlaceObject2 header; preserve variable fields verbatim.

    Variable fields remain opaque here; use decode_place_object2_matrix() to
    consume supported MATRIX and CXFORMWITHALPHA fields in field order.
    """
    if len(payload) < 3:
        raise SwfFormatError("PlaceObject2 payload is shorter than flags and depth")
    flags = payload[0]
    depth = _read_u16(payload, 1)
    cursor = 3
    character_id = None
    if flags & 0x02:  # HasCharacter
        character_id = _read_u16(payload, cursor)
        cursor += 2
    return {
        "move": bool(flags & 0x01),
        "has_character": bool(flags & 0x02),
        "has_matrix": bool(flags & 0x04),
        "has_color_transform": bool(flags & 0x08),
        "has_ratio": bool(flags & 0x10),
        "has_name": bool(flags & 0x20),
        "has_clip_depth": bool(flags & 0x40),
        "has_clip_actions": bool(flags & 0x80),
        "depth": depth,
        "character_id": character_id,
        "remaining_payload_hex": payload[cursor:].hex(),
    }


def _read_tag(data: bytes, offset: int, limit: int) -> tuple[dict[str, Any], int]:
    if offset + 2 > limit:
        raise SwfFormatError("truncated tag header")
    start = offset
    header = _read_u16(data, offset)
    offset += 2
    code, length = header >> 6, header & 0x3F
    if length == 0x3F:
        if offset + 4 > limit:
            raise SwfFormatError("truncated long tag length")
        length = struct.unpack_from("<I", data, offset)[0]
        offset += 4
    end = offset + length
    if end > limit:
        raise SwfFormatError(f"tag {code} payload exceeds containing stream")
    return {
        "code": code,
        "offset": start,
        "payload_offset": offset,
        "length": length,
        "payload_hex": data[offset:end].hex(),
    }, end


def _parse_tag_stream(data: bytes, start: int, limit: int, *, nested: bool) -> tuple[list[dict[str, Any]], int]:
    records: list[dict[str, Any]] = []
    offset = start
    frame_index = 0
    ended = False
    while offset < limit:
        record, next_offset = _read_tag(data, offset, limit)
        record["frame_index"] = frame_index
        records.append(record)
        if record["code"] == 1:  # ShowFrame
            if record["length"] != 0:
                raise SwfFormatError("ShowFrame must have an empty payload")
            frame_index += 1
        if record["code"] == 0:  # End
            if record["length"] != 0:
                raise SwfFormatError("End must have an empty payload")
            ended = True
            offset = next_offset
            break
        offset = next_offset
    if not ended:
        stream_name = "DefineSprite" if nested else "SWF"
        raise SwfFormatError(f"{stream_name} tag stream has no End tag")
    return records, offset


def _rect_end(data: bytes, offset: int) -> int:
    if offset >= len(data):
        raise SwfFormatError("missing SWF frame RECT")
    nbits = data[offset] >> 3
    total_bits = 5 + 4 * nbits
    return offset + (total_bits + 7) // 8


def parse_swf(data: bytes) -> dict[str, Any]:
    """Parse SWF header and top-level tags, extracting raw DefineSprite timelines."""
    if len(data) < 12:
        raise SwfFormatError("SWF header is truncated")
    signature = data[:3]
    version = data[3]
    declared_length = struct.unpack_from("<I", data, 4)[0]
    if signature == b"FWS":
        uncompressed = data
    elif signature == b"CWS":
        try:
            decompressor = zlib.decompressobj()
            body = decompressor.decompress(data[8:])
            body += decompressor.flush()
        except zlib.error as exc:
            raise SwfFormatError("invalid CWS zlib stream") from exc
        if not decompressor.eof:
            raise SwfFormatError("incomplete CWS zlib stream")
        if decompressor.unused_data or decompressor.unconsumed_tail:
            raise SwfFormatError("bytes remain after CWS zlib stream")
        uncompressed = data[:8] + body
    elif signature == b"ZWS":
        raise SwfFormatError("LZMA-compressed ZWS is not supported by this parser")
    else:
        raise SwfFormatError("unknown SWF signature")
    if len(uncompressed) != declared_length:
        raise SwfFormatError(
            f"declared SWF length {declared_length} does not match {len(uncompressed)}"
        )

    rect_end = _rect_end(uncompressed, 8)
    # Frame rate (FIXED8) and frame count follow the bit-packed RECT.
    if rect_end + 4 > len(uncompressed):
        raise SwfFormatError("truncated SWF movie header")
    frame_rate_raw = _read_u16(uncompressed, rect_end)
    frame_count = _read_u16(uncompressed, rect_end + 2)
    top_tags, top_end = _parse_tag_stream(uncompressed, rect_end + 4, len(uncompressed), nested=False)
    if top_end != len(uncompressed):
        raise SwfFormatError("bytes remain after top-level End tag")
    observed_top_level_frames = sum(tag["code"] == 1 for tag in top_tags)
    if observed_top_level_frames != frame_count:
        raise SwfFormatError(
            f"declared SWF frame count {frame_count} does not match "
            f"{observed_top_level_frames} top-level ShowFrame tags"
        )

    sprites = []
    seen_character_ids: set[int] = set()

    def collect_sprites(tags: list[dict[str, Any]], *, parent_id: int | None,
                        parent_path: tuple[int, ...], depth: int) -> None:
        if depth > 64:
            raise SwfFormatError("DefineSprite nesting exceeds maximum depth 64")
        for tag in tags:
            if tag["code"] != 39:
                continue
            payload_start = tag["payload_offset"]
            payload_end = payload_start + tag["length"]
            if tag["length"] < 4:
                raise SwfFormatError("DefineSprite payload is shorter than its header")
            character_id = _read_u16(uncompressed, payload_start)
            if character_id == 0 or character_id in seen_character_ids:
                raise SwfFormatError(f"invalid or duplicate DefineSprite CharacterID {character_id}")
            seen_character_ids.add(character_id)
            declared_frames = _read_u16(uncompressed, payload_start + 2)
            nested_tags, nested_end = _parse_tag_stream(
                uncompressed, payload_start + 4, payload_end, nested=True
            )
            if nested_end != payload_end:
                raise SwfFormatError("bytes remain after DefineSprite End tag")
            observed_frames = sum(item["code"] == 1 for item in nested_tags)
            if observed_frames != declared_frames:
                raise SwfFormatError(
                    f"DefineSprite CharacterID {character_id} declares "
                    f"{declared_frames} frames but contains {observed_frames} ShowFrame tags"
                )
            path = parent_path + (character_id,)
            sprites.append({
                "character_id": character_id,
                "parent_character_id": parent_id,
                "nesting_depth": depth,
                "path": list(path),
                "declared_frame_count": declared_frames,
                "observed_showframe_count": sum(t["code"] == 1 for t in nested_tags),
                "tag_offset": tag["offset"],
                "tags": nested_tags,
            })
            collect_sprites(nested_tags, parent_id=character_id,
                            parent_path=path, depth=depth + 1)

    collect_sprites(top_tags, parent_id=None, parent_path=(), depth=0)

    return {
        "signature": signature.decode("ascii"),
        "version": version,
        "file_length": len(uncompressed),
        "frame_rate_raw": frame_rate_raw,
        "frame_rate": frame_rate_raw / 256,
        "frame_count": frame_count,
        "top_level_tags": top_tags,
        "sprites": sprites,
    }


class _BitReader:
    def __init__(self, data: bytes):
        self.data = data
        self.bit_offset = 0

    def read(self, count: int) -> int:
        if count < 0 or self.bit_offset + count > len(self.data) * 8:
            raise SwfFormatError("truncated bit-packed field")
        value = 0
        for _ in range(count):
            byte = self.data[self.bit_offset // 8]
            shift = 7 - (self.bit_offset % 8)
            value = (value << 1) | ((byte >> shift) & 1)
            self.bit_offset += 1
        return value

    def read_signed(self, count: int) -> int:
        if count == 0:
            return 0
        value = self.read(count)
        sign = 1 << (count - 1)
        return value - (1 << count) if value & sign else value

    @property
    def bytes_consumed(self) -> int:
        return (self.bit_offset + 7) // 8


def decode_matrix(data: bytes) -> dict[str, Any]:
    """Decode one SWF MATRIX record; translation values are returned in twips.

    Scale and rotate/skew components are returned as signed FIXED values
    (divide by 65536 for renderer scale/rotation coefficients).
    """
    bits = _BitReader(data)
    has_scale = bits.read(1)
    scale_x = scale_y = 65536
    if has_scale:
        width = bits.read(5)
        scale_x = bits.read_signed(width)
        scale_y = bits.read_signed(width)
    has_rotate = bits.read(1)
    rotate_skew_0 = rotate_skew_1 = 0
    if has_rotate:
        width = bits.read(5)
        rotate_skew_0 = bits.read_signed(width)
        rotate_skew_1 = bits.read_signed(width)
    translate_width = bits.read(5)
    translate_x = bits.read_signed(translate_width)
    translate_y = bits.read_signed(translate_width)
    return {
        "scale_x_fixed": scale_x,
        "scale_y_fixed": scale_y,
        "rotate_skew_0_fixed": rotate_skew_0,
        "rotate_skew_1_fixed": rotate_skew_1,
        "translate_x_twips": translate_x,
        "translate_y_twips": translate_y,
        "bytes_consumed": bits.bytes_consumed,
    }


def decode_remove_object2(payload: bytes) -> dict[str, int]:
    """Decode SWF RemoveObject2 (Tag 28): its payload is exactly UI16 Depth."""
    if len(payload) != 2:
        raise SwfFormatError("RemoveObject2 payload must contain exactly one UI16 depth")
    depth = _read_u16(payload, 0)
    if depth == 0:
        raise SwfFormatError("RemoveObject2 Depth must be non-zero")
    return {"depth": depth}


def decode_place_object2_matrix(payload: bytes) -> dict[str, Any]:
    """Decode PlaceObject2's fixed header and optional MATRIX in field order.

    Supported MATRIX and CXFORMWITHALPHA fields are consumed in SWF field
    order. Ratio, name, clip depth and clip actions remain in remaining_payload_hex.
    This is not full PlaceObject2 support.
    """
    decoded = decode_place_object2(payload)
    cursor = 3 + (2 if decoded["has_character"] else 0)
    matrix = None
    if decoded["has_matrix"]:
        matrix = decode_matrix(payload[cursor:])
        cursor += matrix["bytes_consumed"]
    color_transform = None
    if decoded["has_color_transform"]:
        color_transform = decode_cxformwithalpha(payload[cursor:])
        cursor += color_transform["bytes_consumed"]
    decoded["matrix"] = matrix
    decoded["color_transform"] = color_transform
    decoded["remaining_payload_hex"] = payload[cursor:].hex()
    return decoded


def decode_cxformwithalpha(data: bytes) -> dict[str, Any]:
    """Decode SWF CXFORMWITHALPHA using signed N-bit channel coefficients.

    Multipliers are returned as signed FIXED8 integers (256 means 1.0);
    additive terms are signed channel offsets. The caller advances by
    bytes_consumed and remains responsible for subsequent PlaceObject2 fields.
    """
    bits = _BitReader(data)
    has_add_terms = bits.read(1)
    has_mult_terms = bits.read(1)
    width = bits.read(4)
    multipliers = [256, 256, 256, 256]
    additive_terms = [0, 0, 0, 0]
    if has_mult_terms:
        multipliers = [bits.read_signed(width) for _ in range(4)]
    if has_add_terms:
        additive_terms = [bits.read_signed(width) for _ in range(4)]
    return {
        "has_add_terms": bool(has_add_terms),
        "has_mult_terms": bool(has_mult_terms),
        "multipliers_fixed8": multipliers,
        "additive_terms": additive_terms,
        "bytes_consumed": bits.bytes_consumed,
    }
