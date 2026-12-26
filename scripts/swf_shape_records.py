"""Bounded SWF ShapeRecords decoder (first incremental slice).

Decodes style-change records, straight edges, curved edges and EndShapeRecord.
NewStyles is deliberately rejected until version-aware style-array parsing lands.
Coordinates remain signed TWIPS; this module does not render geometry.
"""
from __future__ import annotations


class BitReader:
    def __init__(self, data: bytes, bit_offset: int = 0):
        self.data = data
        self.bit_offset = bit_offset

    def read(self, width: int) -> int:
        if width < 0 or self.bit_offset + width > len(self.data) * 8:
            raise ValueError("truncated ShapeRecords bit field")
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


def decode_shape_records(data: bytes, fill_bits: int, line_bits: int) -> dict:
    """Decode one ShapeRecords stream from byte zero.

    Returns decoded records and consumed length. NewStyles is rejected rather
    than silently desynchronizing subsequent records.
    """
    if not 0 <= fill_bits <= 15 or not 0 <= line_bits <= 15:
        raise ValueError("invalid initial style bit width")
    bits = BitReader(data)
    records = []
    while True:
        start = bits.bit_offset
        edge = bits.read(1)
        if edge:
            straight = bits.read(1)
            width = bits.read(4) + 2
            if straight:
                general = bits.read(1)
                if general:
                    dx, dy = bits.signed(width), bits.signed(width)
                    record = {"type": "straight_edge", "general": True, "delta": [dx, dy]}
                else:
                    vertical = bits.read(1)
                    if vertical:
                        dy, dx = bits.signed(width), 0
                    else:
                        dx, dy = bits.signed(width), 0
                    record = {"type": "straight_edge", "general": False,
                              "vertical": bool(vertical), "delta": [dx, dy]}
            else:
                control = [bits.signed(width), bits.signed(width)]
                anchor = [bits.signed(width), bits.signed(width)]
                record = {"type": "curved_edge", "control_delta": control,
                          "anchor_delta": anchor}
            record["bit_offset"] = start
            records.append(record)
            continue

        flags = bits.read(5)
        if flags == 0:
            records.append({"type": "end", "bit_offset": start})
            bits.align()
            return {"records": records, "consumed_bytes": bits.byte_offset,
                    "end_bit_offset": bits.bit_offset}

        if flags & 0x10:
            raise ValueError("NewStyles record is not supported in this decoder slice")
        record = {"type": "style_change", "flags": flags, "bit_offset": start}
        if flags & 0x01:
            n = bits.read(5)
            record["move_to_twips"] = [bits.signed(n), bits.signed(n)]
        if flags & 0x02:
            record["fill_style_0"] = bits.read(fill_bits) if fill_bits else 0
        if flags & 0x04:
            record["fill_style_1"] = bits.read(fill_bits) if fill_bits else 0
        if flags & 0x08:
            record["line_style"] = bits.read(line_bits) if line_bits else 0
        records.append(record)
