"""Render the FFDec-exported Hero 491 vector path without its Bitmap pattern.

This is an intermediate path-only coverage diagnostic, NOT a native SWF
ShapeRecords rasterizer. It isolates the exported vector path from Bitmap
sampling while retaining the exported SVG transform and path geometry.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.compare_png_rgba import decode_rgba_png
from scripts.hero491_fixed16_matrix_experiment import (
    REFERENCE_PATH,
    ROOT,
    SVG_PATH,
    exact_matrix_svg,
)
from scripts.swf_svg_asset_renderer import render_svg_png

EXPECTED_REFERENCE_SHA256 = "a0e93deffed5b708bb828da52212fde5c9fb0e695d5e01617c78f72e8cf9cf55"


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def build_path_only_svg(svg: bytes) -> bytes:
    """Remove pattern/image paint and paint the sole exported vector path white."""
    if not isinstance(svg, bytes) or not svg:
        raise ValueError("svg must be non-empty bytes")
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as exc:
        raise ValueError("invalid SVG XML") from exc
    if _local_name(root.tag) != "svg":
        raise ValueError("document root must be svg")

    paths = [node for node in root.iter() if _local_name(node.tag) == "path"]
    if len(paths) != 1:
        raise ValueError(f"expected exactly one vector path, found {len(paths)}")

    # Delete pattern definitions so the Bitmap cannot contribute pixels.
    for parent in root.iter():
        for child in list(parent):
            if _local_name(child.tag) == "pattern":
                parent.remove(child)

    path = paths[0]
    if not path.attrib.get("d"):
        raise ValueError("vector path has no geometry")
    path.set("fill", "#ffffff")
    path.attrib.pop("style", None)
    path.attrib.pop("stroke", None)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def build_report(svg: bytes, reference_png: bytes) -> tuple[dict, bytes]:
    reference_sha = hashlib.sha256(reference_png).hexdigest()
    if reference_sha != EXPECTED_REFERENCE_SHA256:
        raise ValueError("pinned FFDec reference PNG SHA-256 mismatch")

    width, height, reference = decode_rgba_png(reference_png)
    if (width, height) != (32, 32):
        raise ValueError(f"expected pinned 32x32 reference, got {width}x{height}")

    path_svg = build_path_only_svg(exact_matrix_svg(svg))
    mask_png = render_svg_png(path_svg, width, height)
    mw, mh, mask_rgba = decode_rgba_png(mask_png)
    if (mw, mh) != (width, height):
        raise ValueError("path-only mask dimensions changed")

    reference_covered = []
    mask_covered = []
    missing = []
    extra = []
    for y in range(height):
        for x in range(width):
            offset = (y * width + x) * 4 + 3
            expected = reference[offset] > 0
            actual = mask_rgba[offset] > 0
            if expected:
                reference_covered.append((x, y))
            if actual:
                mask_covered.append((x, y))
            if expected and not actual:
                missing.append([x, y])
            elif actual and not expected:
                extra.append([x, y])

    report = {
        "schema_version": 1,
        "experiment": "hero491_ffdec_vector_path_only_coverage",
        "classification": "ffdec_svg_path_only_not_native_swf_shape_records",
        "width": width,
        "height": height,
        "reference_covered_pixels_alpha_gt_zero": len(reference_covered),
        "path_only_covered_pixels_alpha_gt_zero": len(mask_covered),
        "missing_coverage_pixels": len(missing),
        "extra_coverage_pixels": len(extra),
        "missing_coverage_coordinates": missing,
        "extra_coverage_coordinates": extra,
        "reference_png_sha256": reference_sha,
        "path_only_png_sha256": hashlib.sha256(mask_png).hexdigest(),
        "source_svg_sha256": hashlib.sha256(svg).hexdigest(),
        "interpretation": (
            "Bitmap pattern paint removed; exported path geometry and SVG transforms "
            "retained. This isolates FFDec-exported vector coverage, not native SWF "
            "ShapeRecords parsing or Flash player rasterization."
        ),
    }
    return report, mask_png


def run() -> dict:
    svg = SVG_PATH.read_bytes()
    reference = base64.b64decode(REFERENCE_PATH.read_text(encoding="ascii").strip(), validate=True)
    report, _ = build_report(svg, reference)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, required=True)
    parser.add_argument("--mask", type=Path, required=True)
    args = parser.parse_args()
    svg = SVG_PATH.read_bytes()
    reference = base64.b64decode(REFERENCE_PATH.read_text(encoding="ascii").strip(), validate=True)
    report, mask_png = build_report(svg, reference)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.mask.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    args.mask.write_bytes(mask_png)
    print(json.dumps({k: report[k] for k in (
        "experiment", "classification", "reference_covered_pixels_alpha_gt_zero",
        "path_only_covered_pixels_alpha_gt_zero", "missing_coverage_pixels",
        "extra_coverage_pixels", "path_only_png_sha256"
    )}, sort_keys=True))


if __name__ == "__main__":
    main()
