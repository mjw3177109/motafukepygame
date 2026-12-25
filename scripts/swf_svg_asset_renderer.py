"""Rasterize provenance-tracked FFDec SVG assets for the Pygame runtime.

This is an asset adapter, not a native SWF DefineShape parser. Only self-contained
SVG is accepted: fragment references and embedded raster data URIs are allowed;
filesystem/network references are rejected before CairoSVG is invoked.
"""
from __future__ import annotations

import re
import struct
import xml.etree.ElementTree as ET


_DATA_IMAGE = re.compile(
    r"data:image/(?:png|jpeg|gif|webp);base64,[A-Za-z0-9+/]+={0,2}",
    re.IGNORECASE,
)
_CSS_URL = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.IGNORECASE)


def _validate_self_contained_svg(svg_bytes: bytes) -> None:
    """Reject non-SVG XML and external resource references."""
    upper = svg_bytes.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ValueError("SVG DTD/entity declarations are not allowed")
    try:
        root = ET.fromstring(svg_bytes)
    except ET.ParseError as exc:
        raise ValueError("invalid SVG XML") from exc
    if root.tag.rsplit("}", 1)[-1] != "svg":
        raise ValueError("document root must be svg")

    for element in root.iter():
        for key, value in element.attrib.items():
            local_key = key.rsplit("}", 1)[-1].lower()
            if local_key == "href" and not (
                value.startswith("#") or _DATA_IMAGE.fullmatch(value)
            ):
                raise ValueError("external SVG href references are not allowed")
            if local_key == "style":
                _validate_css_references(value)
        if element.tag.rsplit("}", 1)[-1].lower() == "style":
            _validate_css_references(element.text or "")


def _validate_css_references(css: str) -> None:
    if re.search(r"@import", css, re.IGNORECASE):
        raise ValueError("external CSS imports are not allowed")
    for match in _CSS_URL.finditer(css):
        target = match.group(2).strip()
        if not target.startswith("#"):
            raise ValueError("external CSS url() references are not allowed")


def render_svg_png(svg_bytes: bytes, width: int, height: int) -> bytes:
    """Rasterize a self-contained extracted SVG asset to a PNG."""
    if not isinstance(svg_bytes, bytes) or not svg_bytes:
        raise ValueError("svg_bytes must be non-empty bytes")
    for name, value in (("width", width), ("height", height)):
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 4096:
            raise ValueError(f"{name} must be an integer in [1, 4096]")
    _validate_self_contained_svg(svg_bytes)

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
