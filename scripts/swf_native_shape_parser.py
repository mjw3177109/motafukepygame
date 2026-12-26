"""Bounded native SWF DefineShape FillStyle/MATRIX reader.

Accepts FWS/CWS input and reports source byte offsets plus unscaled raw values.
It deliberately stops after FillStyleArray; it does not interpret ShapeRecords,
render geometry, or infer SWF matrices from FFDec SVG transforms.
"""
from __future__ import annotations

import struct
import zlib


class BitReader:
    def __init__(self, data: bytes, bit_offset: int = 0):
        self.data = data
        self.bit_offset = bit_offset

    def read(self, width: int) -> int:
        if width < 0 or self.bit_offset + width > len(self.data) * 8:
            raise ValueError("truncated SWF bit field")
        value = 0
        for _ in range(width):
            p = self.bit_offset
            value = (value << 1) | ((self.data[p // 8] >> (7 - p % 8)) & 1)
            self.bit_offset += 1
        return value

    def signed(self, width: int) -> int:
        value = self.read(width)
        if width and value & (1 << (width - 1)):
            value -= 1 << width
        return value

    def align(self) -> None:
        self.bit_offset = (self.bit_offset + 7) & ~7

    @property
    def byte_offset(self) -> int:
        return (self.bit_offset + 7) // 8


def _rect(data: bytes, offset: int) -> tuple[dict, int]:
    bits = BitReader(data, offset * 8)
    n = bits.read(5)
    if not 1 <= n <= 31:
        raise ValueError("invalid RECT bit width")
    values = [bits.signed(n) for _ in range(4)]
    end = bits.byte_offset
    return dict(zip(("xmin", "xmax", "ymin", "ymax"), values)), end


def _matrix(data: bytes, offset: int) -> tuple[dict, int]:
    bits = BitReader(data, offset * 8)
    has_scale = bits.read(1)
    scale = None
    if has_scale:
        n = bits.read(5)
        scale = {"nbits": n, "raw": [bits.signed(n), bits.signed(n)]}
    has_rotate = bits.read(1)
    rotate = None
    if has_rotate:
        n = bits.read(5)
        rotate = {"nbits": n, "raw": [bits.signed(n), bits.signed(n)]}
    n = bits.read(5)
    translate = {"nbits": n, "raw_twips": [bits.signed(n), bits.signed(n)]}
    end = bits.byte_offset
    return {
        "byte_offset": offset,
        "has_scale": bool(has_scale),
        "scale_fixed16_raw": scale,
        "has_rotate": bool(has_rotate),
        "rotate_fixed16_raw": rotate,
        "translate": translate,
        "end_byte_offset": end,
    }, end


def _skip_gradient(data: bytes, offset: int, with_alpha: bool, focal: bool) -> int:
    bits = BitReader(data, offset * 8)
    bits.read(2)  # spread mode
    bits.read(2)  # interpolation mode
    count = bits.read(4)
    pos = bits.byte_offset
    color_bytes = 4 if with_alpha else 3
    required = count * (1 + color_bytes) + (2 if focal else 0)
    if pos + required > len(data):
        raise ValueError("truncated SWF gradient records")
    return pos + required


def _parse_shape_tag(tag_type: int, body: bytes, body_file_offset: int) -> dict:
    if tag_type not in (2, 22, 32, 83):
        raise ValueError("not a DefineShape tag")
    if len(body) < 3:
        raise ValueError("truncated DefineShape body")
    character_id = struct.unpack_from("<H", body, 0)[0]
    bounds, pos = _rect(body, 2)
    if tag_type == 83:
        edge_bounds, pos = _rect(body, pos)
        if pos >= len(body):
            raise ValueError("truncated DefineShape4 flags")
        pos += 1  # reserved + UsesFillWindingRule/UsesNonScalingStrokes/UsesScalingStrokes
    else:
        edge_bounds = None

    if pos >= len(body):
        raise ValueError("missing FillStyleArray")
    count = body[pos]
    pos += 1
    if count == 0xFF and tag_type in (22, 32, 83):
        if pos + 2 > len(body):
            raise ValueError("truncated extended FillStyle count")
        count = struct.unpack_from("<H", body, pos)[0]
        pos += 2
    fills = []
    with_alpha = tag_type in (32, 83)
    for index in range(count):
        if pos >= len(body):
            raise ValueError("truncated FillStyle type")
        fill_offset = pos
        kind = body[pos]
        pos += 1
        item = {"index": index, "type": kind, "byte_offset": body_file_offset + fill_offset}
        if kind == 0x00:
            size = 4 if with_alpha else 3
            if pos + size > len(body):
                raise ValueError("truncated solid FillStyle color")
            item["color_bytes"] = body[pos:pos + size].hex()
            pos += size
        elif kind in (0x10, 0x12, 0x13):
            matrix, pos = _matrix(body, pos)
            matrix["byte_offset"] += body_file_offset
            matrix["end_byte_offset"] += body_file_offset
            item["matrix"] = matrix
            pos = _skip_gradient(body, pos, with_alpha, kind == 0x13)
        elif kind in (0x40, 0x41, 0x42, 0x43):
            if pos + 2 > len(body):
                raise ValueError("truncated bitmap FillStyle CharacterID")
            bitmap_id = struct.unpack_from("<H", body, pos)[0]
            bitmap_id_offset = body_file_offset + pos
            pos += 2
            matrix, pos = _matrix(body, pos)
            matrix["byte_offset"] += body_file_offset
            matrix["end_byte_offset"] += body_file_offset
            item.update({
                "bitmap_character_id": bitmap_id,
                "bitmap_id_byte_offset": bitmap_id_offset,
                "matrix": matrix,
            })
        else:
            raise ValueError(f"unsupported FillStyle type 0x{kind:02x}")
        fills.append(item)

    # DefineShape stores LineStyleArray immediately after FillStyleArray.
    # The previous parser skipped this field and interpreted its count byte
    # as NumFillBits/NumLineBits. CharacterID 468 has an empty LineStyleArray,
    # which shifted ShapeRecords one byte early and made 0x00 look like End.
    if pos >= len(body):
        raise ValueError("missing LineStyleArray")
    line_style_count = body[pos]
    pos += 1
    if line_style_count == 0xFF and tag_type in (22, 32, 83):
        if pos + 2 > len(body):
            raise ValueError("truncated extended LineStyle count")
        line_style_count = struct.unpack_from("<H", body, pos)[0]
        pos += 2
    line_styles = []
    for index in range(line_style_count):
        if pos + 2 > len(body):
            raise ValueError("truncated LineStyle width")
        width = struct.unpack_from("<H", body, pos)[0]
        pos += 2
        if tag_type == 83:
            # DefineShape4 uses the larger LineStyle2 structure; keep this
            # unsupported rather than silently treating its flags as RGBA.
            raise ValueError("non-empty DefineShape4 LineStyle2 is not supported")
        color_size = 4 if with_alpha else 3
        if pos + color_size > len(body):
            raise ValueError("truncated LineStyle color")
        color = body[pos:pos + color_size].hex()
        pos += color_size
        line_styles.append({"index": index, "width_twips": width, "color_bytes": color})

    if pos >= len(body):
        raise ValueError("missing ShapeRecords style bit widths")
    style_widths = body[pos]
    initial_fill_bits = style_widths >> 4
    initial_line_bits = style_widths & 0x0F
    pos += 1
    return {
        "character_id": character_id,
        "tag_type": tag_type,
        "tag_name": {2: "DefineShape", 22: "DefineShape2", 32: "DefineShape3", 83: "DefineShape4"}[tag_type],
        "tag_body_file_offset": body_file_offset,
        "shape_bounds_twips": bounds,
        "edge_bounds_twips": edge_bounds,
        "fill_styles": fills,
        "fill_styles_end_body_offset": pos - 2,
        "line_styles": line_styles,
        "line_styles_count": line_style_count,
        "line_styles_end_body_offset": pos - 1,
        "initial_fill_bits": initial_fill_bits,
        "initial_line_bits": initial_line_bits,
        "shape_records_body_offset": pos,
        # Absolute offset in the decompressed SWF stream (not the physical CWS file).
        "shape_records_decompressed_offset": body_file_offset + pos,
        "shape_records_decompressed_end_offset": body_file_offset + len(body),
    }


def parse_shape_definitions(raw_swf: bytes, character_id: int | None = None) -> list[dict]:
    """Return bounded DefineShape records, optionally filtered by CharacterID."""
    if len(raw_swf) < 9 or raw_swf[:3] not in (b"FWS", b"CWS"):
        raise ValueError("expected FWS or CWS SWF")
    declared = struct.unpack_from("<I", raw_swf, 4)[0]
    if declared < 12 or declared > 200_000_000:
        raise ValueError("implausible SWF declared length")
    body = raw_swf[8:] if raw_swf[:3] == b"FWS" else zlib.decompress(raw_swf[8:])
    if len(body) + 8 != declared:
        raise ValueError("SWF uncompressed size does not match header")
    _, pos = _rect(body, 0)
    pos += 4  # FrameRate + FrameCount
    records = []
    saw_end_tag = False
    while pos + 2 <= len(body):
        header_offset = pos
        info = struct.unpack_from("<H", body, pos)[0]
        pos += 2
        tag_type, length = info >> 6, info & 0x3F
        if length == 0x3F:
            if pos + 4 > len(body):
                raise ValueError("truncated long SWF tag header")
            length = struct.unpack_from("<I", body, pos)[0]
            pos += 4
        end = pos + length
        if end > len(body):
            raise ValueError("SWF tag exceeds decompressed stream")
        if tag_type == 0:
            if length != 0:
                raise ValueError("SWF End tag must have an empty body")
            if end != len(body):
                raise ValueError("unexpected bytes after SWF End tag")
            saw_end_tag = True
            pos = end
            break
        if tag_type in (2, 22, 32, 83):
            record = _parse_shape_tag(tag_type, body[pos:end], pos + 8)
            record["tag_header_file_offset"] = header_offset + 8
            if character_id is None or record["character_id"] == character_id:
                records.append(record)
        pos = end
    if not saw_end_tag:
        raise ValueError("missing top-level SWF End tag")
    return records
