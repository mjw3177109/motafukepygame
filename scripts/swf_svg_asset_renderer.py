"""Rasterize FFDec-exported SWF vector assets for the Pygame runtime.

This is an asset adapter, not a native SWF DefineShape parser. The SVG must
come from a provenance-tracked FFDec export. Browser clients can load the same
SVG directly; desktop clients can load the returned PNG bytes into Pygame.
"""
from __future__ import annotations

import struct


def render_svg_png(svg_bytes: bytes, width: int, height: int) -> bytes:
    """Rasterize an extracted SVG asset to a PNG with an explicit pixel size."""
    if not isinstance(svg_bytes, bytes) or not svg_bytes:
        raise ValueError("svg_bytes must be non-empty bytes")
    for name, value in (("width", width), ("height", height)):
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 4096:
            raise ValueError(f"{name} must be an integer in [1, 4096]")

    try:
        import cairosvg
    except ImportError as exc:  # pragma: no cover - exercised in packaging
        raise RuntimeError(
            "CairoSVG is required; install requirements-renderer.txt"
        ) from exc

    png = cairosvg.svg2png(
        bytestring=svg_bytes,
        output_width=width,
        output_height=height,
    )
    if len(png) < 24 or png[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("SVG rasterizer returned an invalid PNG")
    actual_width, actual_height = struct.unpack(">II", png[16:24])
    if (actual_width, actual_height) != (width, height):
        raise ValueError("SVG rasterizer returned unexpected dimensions")
    return png
