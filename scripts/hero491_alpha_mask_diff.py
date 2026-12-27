"""Emit a pixel-coordinate alpha-mask diff for the pinned Hero 491 frame.

This maps where the fixed16 CairoSVG render's alpha differs from the FFDec
reference. It is a diagnostic overlay/data product, not a Shape coverage
attribution: the comparison still includes transform, clipping and compositing.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

from scripts.compare_png_rgba import decode_rgba_png
from scripts.hero491_fixed16_matrix_experiment import (
    ROOT,
    REFERENCE_PATH,
    SVG_PATH,
    exact_matrix_svg,
)
from scripts.swf_svg_asset_renderer import render_svg_png


def alpha_mask_diff(reference_png: bytes, actual_png: bytes) -> dict:
    rw, rh, reference = decode_rgba_png(reference_png)
    aw, ah, actual = decode_rgba_png(actual_png)
    if (rw, rh) != (aw, ah):
        raise ValueError(f"image dimensions differ: reference={rw}x{rh}, actual={aw}x{ah}")

    differences = []
    transition_counts = {
        "spurious_coverage": 0,
        "missing_coverage": 0,
        "coverage_magnitude": 0,
    }
    for y in range(rh):
        for x in range(rw):
            offset = (y * rw + x) * 4 + 3
            expected_alpha = reference[offset]
            actual_alpha = actual[offset]
            if expected_alpha != actual_alpha:
                if expected_alpha == 0 and actual_alpha > 0:
                    transition_counts["spurious_coverage"] += 1
                elif expected_alpha > 0 and actual_alpha == 0:
                    transition_counts["missing_coverage"] += 1
                elif expected_alpha > 0 and actual_alpha > 0:
                    transition_counts["coverage_magnitude"] += 1
                differences.append({
                    "x": x,
                    "y": y,
                    "reference_alpha": expected_alpha,
                    "actual_alpha": actual_alpha,
                    "absolute_delta": abs(expected_alpha - actual_alpha),
                })

    if differences:
        xs = [item["x"] for item in differences]
        ys = [item["y"] for item in differences]
        bounds = {"min_x": min(xs), "min_y": min(ys), "max_x": max(xs), "max_y": max(ys)}
    else:
        bounds = None

    return {
        "schema_version": 1,
        "comparison": "alpha_channel_pixel_coordinates_exact",
        "width": rw,
        "height": rh,
        "different_alpha_pixels": len(differences),
        "alpha_transition_counts": transition_counts,
        "alpha_difference_bounds": bounds,
        "coordinates": differences,
        "sources": {
            "reference_sha256": hashlib.sha256(reference_png).hexdigest(),
            "actual_sha256": hashlib.sha256(actual_png).hexdigest(),
        },
        "interpretation": (
            "spatial_alpha_difference_only; does not attribute differences to "
            "Shape coverage versus transform, clipping, rasterization or compositing"
        ),
    }


def run_alpha_mask_diff() -> dict:
    reference = base64.b64decode(REFERENCE_PATH.read_text(encoding="ascii").strip(), validate=True)
    svg = SVG_PATH.read_bytes()
    actual = render_svg_png(exact_matrix_svg(svg), 32, 32)
    report = alpha_mask_diff(reference, actual)
    if report["different_alpha_pixels"] != 165:
        raise ValueError(
            "pinned FIXED16 alpha mismatch count changed: "
            f"expected 165, got {report['different_alpha_pixels']}"
        )
    return report


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    report = run_alpha_mask_diff()
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "different_alpha_pixels": report["different_alpha_pixels"],
        "alpha_transition_counts": report["alpha_transition_counts"],
        "alpha_difference_bounds": report["alpha_difference_bounds"],
        "reference_sha256": report["sources"]["reference_sha256"],
        "actual_sha256": report["sources"]["actual_sha256"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
