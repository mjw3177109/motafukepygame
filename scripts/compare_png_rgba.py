"""Strict, dependency-free RGBA PNG comparison for SWF renderer evidence.

Supports non-interlaced 8-bit RGBA PNGs only. No resizing, color conversion,
alpha stripping, or tolerance is applied. Unsupported PNG variants fail closed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path
from typing import Any

_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_rgba_png(data: bytes) -> tuple[int, int, bytes]:
    """Decode a strict 8-bit RGBA PNG, validating chunk CRCs and scanline filters."""
    if not isinstance(data, bytes) or not data.startswith(_SIGNATURE):
        raise ValueError("input is not a PNG")
    offset = len(_SIGNATURE)
    width = height = None
    compressed = bytearray()
    saw_ihdr = saw_iend = False
    while offset < len(data):
        if offset + 12 > len(data):
            raise ValueError("truncated PNG chunk")
        length = struct.unpack_from(">I", data, offset)[0]
        kind = data[offset + 4:offset + 8]
        end = offset + 12 + length
        if end > len(data):
            raise ValueError("truncated PNG chunk payload")
        payload = data[offset + 8:offset + 8 + length]
        expected_crc = struct.unpack_from(">I", data, offset + 8 + length)[0]
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != expected_crc:
            raise ValueError("PNG chunk CRC mismatch")
        offset = end
        if kind == b"IHDR":
            if saw_ihdr or length != 13:
                raise ValueError("invalid PNG IHDR")
            width, height, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", payload)
            if not width or not height:
                raise ValueError("PNG dimensions must be positive")
            if (depth, color, compression, filtering, interlace) != (8, 6, 0, 0, 0):
                raise ValueError("only non-interlaced 8-bit RGBA PNG is supported")
            saw_ihdr = True
        elif kind == b"IDAT":
            if not saw_ihdr or saw_iend:
                raise ValueError("PNG IDAT is out of order")
            compressed.extend(payload)
        elif kind == b"IEND":
            if length != 0:
                raise ValueError("invalid PNG IEND")
            saw_iend = True
            break
    if not saw_ihdr or not saw_iend or offset != len(data):
        raise ValueError("PNG is missing IHDR/IEND or has trailing data")
    try:
        raw = zlib.decompress(bytes(compressed))
    except zlib.error as exc:
        raise ValueError("invalid PNG compressed image data") from exc
    stride = width * 4
    expected_size = height * (stride + 1)
    if len(raw) != expected_size:
        raise ValueError("PNG decompressed scanline length mismatch")
    pixels = bytearray(height * stride)
    prior = bytearray(stride)
    cursor = 0
    for y in range(height):
        filter_type = raw[cursor]
        cursor += 1
        scan = raw[cursor:cursor + stride]
        cursor += stride
        row = bytearray(stride)
        for i, value in enumerate(scan):
            left = row[i - 4] if i >= 4 else 0
            up = prior[i]
            upper_left = prior[i - 4] if i >= 4 else 0
            if filter_type == 0:
                predictor = 0
            elif filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = up
            elif filter_type == 3:
                predictor = (left + up) // 2
            elif filter_type == 4:
                predictor = _paeth(left, up, upper_left)
            else:
                raise ValueError(f"unsupported PNG filter type: {filter_type}")
            row[i] = (value + predictor) & 0xFF
        pixels[y * stride:(y + 1) * stride] = row
        prior = row
    return width, height, bytes(pixels)


def compare_rgba_pngs(reference: bytes, actual: bytes) -> dict[str, Any]:
    """Return exact per-channel and alpha-coverage metrics; dimension mismatch fails."""
    rw, rh, rp = decode_rgba_png(reference)
    aw, ah, ap = decode_rgba_png(actual)
    if (rw, rh) != (aw, ah):
        raise ValueError(f"image dimensions differ: reference={rw}x{rh}, actual={aw}x{ah}")
    channel_names = ("r", "g", "b", "a")
    stats = {
        name: {"different_samples": 0, "max_abs_delta": 0, "sum_abs_delta": 0}
        for name in channel_names
    }
    different_pixels = 0
    reference_opaque = actual_opaque = 0
    reference_partial = actual_partial = 0
    pixel_classes = {
        "equal": 0,
        "opaque_to_opaque_rgb": 0,
        "opaque_to_partial": 0,
        "opaque_to_transparent": 0,
        "partial_to_opaque": 0,
        "partial_to_partial": 0,
        "partial_to_transparent": 0,
        "transparent_to_opaque": 0,
        "transparent_to_partial": 0,
    }
    for i in range(0, len(rp), 4):
        pixel_differs = False
        for channel, name in enumerate(channel_names):
            delta = abs(rp[i + channel] - ap[i + channel])
            item = stats[name]
            if delta:
                pixel_differs = True
                item["different_samples"] += 1
                item["max_abs_delta"] = max(item["max_abs_delta"], delta)
                item["sum_abs_delta"] += delta
        ra, aa = rp[i + 3], ap[i + 3]
        if pixel_differs:
            different_pixels += 1
            reference_state = "transparent" if ra == 0 else "opaque" if ra == 255 else "partial"
            actual_state = "transparent" if aa == 0 else "opaque" if aa == 255 else "partial"
            if reference_state == actual_state == "opaque":
                pixel_classes["opaque_to_opaque_rgb"] += 1
            else:
                pixel_classes[f"{reference_state}_to_{actual_state}"] += 1
        else:
            pixel_classes["equal"] += 1
        reference_opaque += ra == 255
        actual_opaque += aa == 255
        reference_partial += 0 < ra < 255
        actual_partial += 0 < aa < 255
    return {
        "schema_version": 1,
        "comparison": "decoded_rgba_exact_no_normalization",
        "width": rw,
        "height": rh,
        "total_pixels": rw * rh,
        "exact_equal": rp == ap,
        "different_pixels": different_pixels,
        "pixel_classes": pixel_classes,
        "channel_deltas": stats,
        "alpha": {
            "reference_opaque_pixels": reference_opaque,
            "actual_opaque_pixels": actual_opaque,
            "reference_partial_pixels": reference_partial,
            "actual_partial_pixels": actual_partial,
        },
        "sources": {
            "reference_sha256": hashlib.sha256(reference).hexdigest(),
            "actual_sha256": hashlib.sha256(actual).hexdigest(),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("actual", type=Path)
    parser.add_argument("--json", dest="json_path", type=Path, required=True)
    args = parser.parse_args()
    report = compare_rgba_pngs(args.reference.read_bytes(), args.actual.read_bytes())
    args.json_path.parent.mkdir(parents=True, exist_ok=True)
    args.json_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
