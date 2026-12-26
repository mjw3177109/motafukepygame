"""Controlled Hero 491 SVG pattern-matrix precision experiment.

Renders the same pinned FFDec SVG twice with CairoSVG 2.8.2:
(1) unchanged FFDec-exported decimal matrix; (2) matrix reconstructed from
the original SWF FIXED16/twips values. No crop, resize, color conversion,
or alpha normalization is applied to the FFDec reference PNG.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path

from scripts.compare_png_rgba import compare_rgba_pngs
from scripts.swf_svg_asset_renderer import render_svg_png

ROOT = Path(__file__).resolve().parents[1]
SVG_PATH = ROOT / "tests/fixtures/swf_shapes/468.svg"
REFERENCE_PATH = ROOT / "tests/fixtures/hero491-frame0/ffdec-frame-1.png.b64"
BASELINE_PATH = ROOT / "tests/fixtures/hero491-frame0/renderer-frame-0.png.b64"
EXPECTED_BASELINE_PNG_SHA256 = "5eb1dd4343e2c02e25289870badbef77e349299fe7939b78516097e401b60595"
EXPECTED_REFERENCE_PNG_SHA256 = "a0e93deffed5b708bb828da52212fde5c9fb0e695d5e01617c78f72e8cf9cf55"
SWF_SCALE_FIXED16 = 1398100
SWF_TRANSLATE_X_TWIPS = -341
SWF_TRANSLATE_Y_TWIPS = -341


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def exact_matrix_svg(svg: bytes) -> bytes:
    """Replace only the PatternTransform numeric precision, preserving all else."""
    scale = SWF_SCALE_FIXED16 / 65536 / 20
    tx = SWF_TRANSLATE_X_TWIPS / 20
    ty = SWF_TRANSLATE_Y_TWIPS / 20
    replacement = (
        f'patternTransform="matrix({scale:.16f}, 0.0, 0.0, '
        f'{scale:.16f}, {tx:.16f}, {ty:.16f})"'
    ).encode("ascii")
    updated, count = re.subn(
        rb'patternTransform="matrix\([^"]+\)"',
        replacement,
        svg,
        count=1,
    )
    if count != 1:
        raise ValueError(f"expected exactly one patternTransform, found {count}")
    return updated


def run_experiment() -> dict:
    svg = SVG_PATH.read_bytes()
    reference = base64.b64decode(REFERENCE_PATH.read_text(encoding="ascii").strip())
    pinned_baseline = base64.b64decode(BASELINE_PATH.read_text(encoding="ascii").strip())
    baseline_render = render_svg_png(svg, 32, 32)
    precise_render = render_svg_png(exact_matrix_svg(svg), 32, 32)

    if sha256(reference) != EXPECTED_REFERENCE_PNG_SHA256:
        raise ValueError("pinned FFDec reference PNG SHA-256 mismatch")
    if sha256(pinned_baseline) != EXPECTED_BASELINE_PNG_SHA256:
        raise ValueError("pinned baseline renderer PNG SHA-256 mismatch")
    if sha256(baseline_render) != EXPECTED_BASELINE_PNG_SHA256:
        raise ValueError("unchanged SVG render does not reproduce pinned baseline")

    baseline_report = compare_rgba_pngs(reference, baseline_render)
    precise_report = compare_rgba_pngs(reference, precise_render)
    between_report = compare_rgba_pngs(baseline_render, precise_render)
    return {
        "experiment": "hero491-fixed16-pattern-matrix",
        "swf_source_values": {
            "scale_fixed16": SWF_SCALE_FIXED16,
            "translate_x_twips": SWF_TRANSLATE_X_TWIPS,
            "translate_y_twips": SWF_TRANSLATE_Y_TWIPS,
        },
        "render_sha256": {
            "ffdec_reference": sha256(reference),
            "baseline_svg": sha256(baseline_render),
            "fixed16_svg": sha256(precise_render),
        },
        "baseline_vs_ffdec": baseline_report,
        "fixed16_vs_ffdec": precise_report,
        "baseline_vs_fixed16": between_report,
        "interpretation": (
            "measurement_only_no_root_cause_claim; exact parity is true only "
            "when fixed16_vs_ffdec.exact_equal is true"
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), indent=2, sort_keys=True))
