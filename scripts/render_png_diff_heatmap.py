"""Render a strict per-pixel RGBA difference heatmap for two PNGs.

Changed pixels are opaque red with intensity proportional to the largest
absolute RGBA channel delta; exact pixels are transparent. No normalization.
"""
from __future__ import annotations

import argparse
import struct
import zlib
from pathlib import Path

from scripts.compare_png_rgba import decode_rgba_png


def _chunk(kind: bytes, payload: bytes) -> bytes:
    return (struct.pack(">I", len(payload)) + kind + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))


def encode_rgba_png(width: int, height: int, pixels: bytes) -> bytes:
    if width <= 0 or height <= 0 or len(pixels) != width * height * 4:
        raise ValueError("invalid RGBA image dimensions or byte length")
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    scanlines = b"".join(b"\\x00" + pixels[y * width * 4:(y + 1) * width * 4]
                         for y in range(height))
    return (b"\\x89PNG\\r\\n\\x1a\\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(scanlines, level=9))
            + _chunk(b"IEND", b""))


def build_diff_heatmap(reference: bytes, actual: bytes) -> tuple[int, int, bytes]:
    rw, rh, ref_pixels = decode_rgba_png(reference)
    aw, ah, actual_pixels = decode_rgba_png(actual)
    if (rw, rh) != (aw, ah):
        raise ValueError(f"image dimensions differ: reference={rw}x{rh}, actual={aw}x{ah}")
    output = bytearray(rw * rh * 4)
    for offset in range(0, len(ref_pixels), 4):
        delta = max(abs(ref_pixels[offset + c] - actual_pixels[offset + c])
                    for c in range(4))
        if delta:
            output[offset:offset + 4] = bytes((delta, 0, 0, 255))
    return rw, rh, bytes(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("actual", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    width, height, pixels = build_diff_heatmap(
        args.reference.read_bytes(), args.actual.read_bytes()
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(encode_rgba_png(width, height, pixels))
    print(f"wrote {width}x{height} RGBA diff heatmap: {args.output}")


if __name__ == "__main__":
    main()
