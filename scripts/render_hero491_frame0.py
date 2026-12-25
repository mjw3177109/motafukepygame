"""Render the narrowly audited first frame of original SWF Hero CharacterID 491.

This integration intentionally supports only the verified frame-0 case:
one depth-1 CharacterID 468 placement with an identity MATRIX. Any additional
placement, transform, color transform, clip depth, or symbol is rejected.
It is a first-frame provenance/render smoke path, not a general SWF renderer.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from scripts.swf_character_asset_lookup import load_character_svg
from scripts.swf_definesprite import DisplayListError, parse_swf
from scripts.swf_display_list import DisplayList
from scripts.swf_svg_asset_renderer import render_svg_png

EXPECTED_SWF_SHA256 = "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9"
EXPECTED_SVG_SHA256 = "9437daac0e33e1a98c8fdea600c9271e7dde66755dc19555a41bfbf310271f41"
EXPECTED_PNG_SHA256 = "5eb1dd4343e2c02e25289870badbef77e349299fe7939b78516097e401b60595"
IDENTITY_MATRIX = {
    "scale_x_fixed": 65536,
    "scale_y_fixed": 65536,
    "rotate_skew_0_fixed": 0,
    "rotate_skew_1_fixed": 0,
    "translate_x_twips": 0,
    "translate_y_twips": 0,
}


def render_hero491_frame0(
    swf_bytes: bytes, asset_root: str | Path
) -> tuple[bytes, dict[str, Any]]:
    """Parse original SWF → reduce Hero 491 frame 0 → resolve 468 SVG → PNG."""
    if not isinstance(swf_bytes, bytes) or not swf_bytes:
        raise ValueError("swf_bytes must be non-empty bytes")
    swf_sha256 = hashlib.sha256(swf_bytes).hexdigest()
    if swf_sha256 != EXPECTED_SWF_SHA256:
        raise ValueError("game.swf SHA-256 does not match pinned original source")

    parsed = parse_swf(swf_bytes)
    heroes = [
        sprite for sprite in parsed["sprites"]
        if sprite["character_id"] == 491
    ]
    if len(heroes) != 1:
        raise ValueError(f"expected exactly one Hero CharacterID 491, found {len(heroes)}")
    hero = heroes[0]
    if hero["declared_frame_count"] != 74:
        raise ValueError("Hero 491 declared frame count differs from audited 74")
    if hero["observed_showframe_count"] != 74:
        raise ValueError("Hero 491 ShowFrame count differs from audited 74")

    snapshots = DisplayList(swf_version=parsed["version"]).apply_tags(hero["tags"])
    if len(snapshots) != 74:
        raise ValueError("Hero 491 reducer did not produce 74 frame snapshots")

    frame = snapshots[0]
    if set(frame) != {1}:
        raise ValueError("Hero 491 frame 0 must contain only audited Depth 1")
    placement = frame[1]
    if set(placement) != {"character_id", "matrix"}:
        raise ValueError("Hero 491 frame 0 contains unsupported placement fields")
    if placement["character_id"] != 468:
        raise ValueError("Hero 491 frame 0 Depth 1 is not CharacterID 468")
    matrix = placement["matrix"]
    if any(matrix.get(key) != value for key, value in IDENTITY_MATRIX.items()):
        raise ValueError("Hero 491 frame 0 MATRIX is not the audited identity transform")

    svg_bytes = load_character_svg(
        asset_root, 468, expected_sha256=EXPECTED_SVG_SHA256
    )
    png = render_svg_png(svg_bytes, 32, 32)
    png_sha256 = hashlib.sha256(png).hexdigest()
    if png_sha256 != EXPECTED_PNG_SHA256:
        raise ValueError("Hero 491 frame-0 PNG differs from the pinned SVG raster output")

    manifest = {
        "schema_version": 1,
        "render_kind": "hero_491_frame_0_single_symbol_raster",
        "source": {
            "path": "game.swf",
            "sha256": swf_sha256,
            "swf_version": parsed["version"],
        },
        "sprite": {
            "character_id": 491,
            "frame_index_zero_based": 0,
            "declared_frames": hero["declared_frame_count"],
            "observed_showframes": hero["observed_showframe_count"],
        },
        "placements": [{
            "depth": 1,
            "character_id": 468,
            "matrix": {key: matrix[key] for key in IDENTITY_MATRIX},
            "matrix_semantics": "identity",
            "asset_sha256": EXPECTED_SVG_SHA256,
        }],
        "output": {
            "width": 32,
            "height": 32,
            "format": "PNG RGBA",
            "sha256": png_sha256,
        },
        "acceptance_boundary": (
            "Verified single-symbol Hero 491 frame-0 raster path only. "
            "No general depth compositing, non-identity transform, CXFORM, "
            "clip masks, nested MovieClip playback, AVM1 execution, or "
            "Pygame/HTML5 pixel parity is asserted."
        ),
    }
    return png, manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--swf", type=Path, default=Path("game.swf"))
    parser.add_argument(
        "--asset-root", type=Path,
        default=Path("tests/fixtures/swf_shapes"),
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    png, manifest = render_hero491_frame0(args.swf.read_bytes(), args.asset_root)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "hero491-frame0.png").write_bytes(png)
    (args.output_dir / "hero491-frame0.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
