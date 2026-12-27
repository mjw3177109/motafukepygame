"""Inspect intrinsic Bitmap alpha separately from final SWF shape coverage.

The FFDec SVG embeds a valid PNG that is not necessarily RGBA color type 6.
Pillow is used only to decode the embedded source into canonical RGBA bytes;
the strict comparison decoder remains unchanged for pinned RGBA references.
This is diagnostic only: the embedded bitmap is not pixel-aligned with the
final frame after its SWF MATRIX and shape clipping are applied.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SVG_PATH = ROOT / "tests/fixtures/swf_shapes/468.svg"
REFERENCE_PATH = ROOT / "tests/fixtures/hero491-frame0/ffdec-frame-1.png.b64"
EXPECTED_REFERENCE_SHA256 = "a0e93deffed5b708bb828da52212fde5c9fb0e695d5e01617c78f72e8cf9cf55"


def decode_source_png_rgba(png: bytes) -> tuple[int, int, bytes]:
    """Decode a bounded PNG of any supported color type into RGBA."""
    if not isinstance(png, bytes) or not png.startswith(bytes((137, 80, 78, 71, 13, 10, 26, 10))):
        raise ValueError("embedded Bitmap payload is not a PNG")
    try:
        with Image.open(io.BytesIO(png)) as image:
            if image.format != "PNG":
                raise ValueError("embedded Bitmap payload is not a PNG")
            if image.width <= 0 or image.height <= 0 or image.width * image.height > 1_000_000:
                raise ValueError("embedded Bitmap dimensions are outside the diagnostic limit")
            rgba = image.convert("RGBA")
            return rgba.width, rgba.height, rgba.tobytes()
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("embedded Bitmap PNG could not be decoded safely") from exc


def alpha_summary(png: bytes, *, strict_rgba: bool = False) -> dict:
    if strict_rgba:
        from scripts.compare_png_rgba import decode_rgba_png
        width, height, rgba = decode_rgba_png(png)
    else:
        width, height, rgba = decode_source_png_rgba(png)
    alpha = rgba[3::4]
    histogram = Counter(alpha)
    return {
        "width": width,
        "height": height,
        "pixels": width * height,
        "transparent": sum(value == 0 for value in alpha),
        "partial": sum(0 < value < 255 for value in alpha),
        "opaque": sum(value == 255 for value in alpha),
        "distinct_alpha_values": len(histogram),
        "alpha_histogram": {str(k): histogram[k] for k in sorted(histogram)},
    }


def inspect_bitmap_alpha() -> dict:
    svg = SVG_PATH.read_bytes()
    matches = re.findall(rb'xlink:href="data:image/PNG;base64,([^"]+)"', svg)
    if len(matches) != 1:
        raise ValueError(f"expected exactly one embedded PNG, found {len(matches)}")
    bitmap = base64.b64decode(matches[0], validate=True)
    reference = base64.b64decode(
        REFERENCE_PATH.read_text(encoding="ascii").strip(), validate=True
    )
    reference_sha = hashlib.sha256(reference).hexdigest()
    if reference_sha != EXPECTED_REFERENCE_SHA256:
        raise ValueError("pinned FFDec reference PNG SHA-256 mismatch")
    bitmap_summary = alpha_summary(bitmap)
    frame_summary = alpha_summary(reference, strict_rgba=True)
    if (bitmap_summary["width"], bitmap_summary["height"]) != (32, 32):
        raise ValueError("embedded CharacterID 468 bitmap dimensions changed")
    if (frame_summary["width"], frame_summary["height"]) != (32, 32):
        raise ValueError("pinned FFDec frame dimensions changed")
    return {
        "experiment": "hero491-intrinsic-bitmap-alpha",
        "bitmap_png_sha256": hashlib.sha256(bitmap).hexdigest(),
        "ffdec_frame_png_sha256": reference_sha,
        "embedded_bitmap_alpha": bitmap_summary,
        "final_ffdec_frame_alpha": frame_summary,
        "interpretation": (
            "aggregate_alpha_histograms_only; not a pixel-aligned comparison; "
            "final alpha also depends on SWF shape coverage, transforms, and compositing"
        ),
    }


if __name__ == "__main__":
    print(json.dumps(inspect_bitmap_alpha(), indent=2, sort_keys=True))
