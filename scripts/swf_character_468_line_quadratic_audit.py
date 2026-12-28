"""Run a conservative real-source line/quadratic audit for SWF CharacterID 468."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
import zlib

from scripts.swf_native_shape_parser import parse_shape_definitions
from scripts.swf_shape_records import decode_shape_records
from scripts.swf_shape_geometry import build_shape_path
from scripts.swf_line_quadratic_intersections import (
    intersect_line_quadratic_bezier_twips,
    line_quadratic_bounds_disjoint,
    line_quadratic_implicit_polynomial_twips,
)

EXPECTED_SWF_SHA256 = "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9"


def build_character_468_line_quadratic_audit(raw_swf: bytes) -> dict:
    digest = hashlib.sha256(raw_swf).hexdigest()
    if digest != EXPECTED_SWF_SHA256:
        raise ValueError("source game.swf SHA-256 does not match the pinned original")
    definitions = parse_shape_definitions(raw_swf, character_id=468)
    if len(definitions) != 1:
        raise ValueError(f"expected one CharacterID 468 definition, found {len(definitions)}")
    shape = definitions[0]
    body = zlib.decompress(raw_swf[8:]) if raw_swf[:3] == b"CWS" else raw_swf[8:]
    start = shape["shape_records_decompressed_offset"] - 8
    end = shape["shape_records_decompressed_end_offset"] - 8
    source = body[start:end]
    decoded = decode_shape_records(source, shape["initial_fill_bits"], shape["initial_line_bits"])
    if decoded["consumed_bytes"] != len(source):
        raise ValueError("ShapeRecords decoder did not consume the exact source range")
    path = build_shape_path(decoded["records"])
    lines = [edge for edge in path["segments"] if edge["type"] == "line"]
    curves = [edge for edge in path["segments"] if edge["type"] == "quadratic"]
    if len(lines) != 171 or len(curves) != 28:
        raise ValueError(
            f"unexpected CharacterID 468 geometry census: {len(lines)} lines, {len(curves)} quadratics"
        )

    unsupported_reasons: Counter[str] = Counter()
    broadphase_disjoint_pairs = 0
    supported_pairs = 0
    intersecting_pairs = 0
    point_count = 0
    unresolved_examples = []
    for line in lines:
        for curve in curves:
            args = (
                line["start_twips"], line["end_twips"],
                curve["start_twips"], curve["control_twips"], curve["end_twips"],
            )
            if line_quadratic_bounds_disjoint(*args):
                broadphase_disjoint_pairs += 1
                continue
            try:
                result = intersect_line_quadratic_bezier_twips(*args)
            except NotImplementedError as exc:
                reason = str(exc)
                unsupported_reasons[reason] += 1
                if len(unresolved_examples) < 100:
                    unresolved_examples.append({
                        "line_record_index": line["record_index"],
                        "quadratic_record_index": curve["record_index"],
                        "reason": reason,
                        "line_start_twips": list(line["start_twips"]),
                        "line_end_twips": list(line["end_twips"]),
                        "curve_start_twips": list(curve["start_twips"]),
                        "curve_control_twips": list(curve["control_twips"]),
                        "curve_end_twips": list(curve["end_twips"]),
                        "implicit_polynomial_abc": list(
                            line_quadratic_implicit_polynomial_twips(*args)
                        ),
                    })
                continue
            supported_pairs += 1
            count = len(result["intersections"])
            if count:
                intersecting_pairs += 1
                point_count += count

    pair_count = len(lines) * len(curves)
    unresolved_count = sum(unsupported_reasons.values())
    if broadphase_disjoint_pairs + supported_pairs + unresolved_count != pair_count:
        raise AssertionError("line/quadratic pair accounting is not exhaustive")
    return {
        "schema": "mota112.character-468.line-quadratic-audit.v3",
        "source": {
            "swf_sha256": digest,
            "character_id": 468,
            "tag_type": shape["tag_type"],
            "shape_records_bytes": len(source),
        },
        "geometry": {
            "shape_record_count": len(decoded["records"]),
            "segment_count": path["segment_count"],
            "line_count": len(lines),
            "quadratic_count": len(curves),
        },
        "pair_audit": {
            "candidate_pairs": pair_count,
            "broadphase_proven_disjoint_pairs": broadphase_disjoint_pairs,
            "supported_pairs": supported_pairs,
            "unsupported_pairs": unresolved_count,
            "supported_intersecting_pairs": intersecting_pairs,
            "supported_intersection_points": point_count,
            "unsupported_reasons": dict(sorted(unsupported_reasons.items())),
            "unresolved_examples_first_100": unresolved_examples,
            "accounting_complete": True,
            "unsupported_means_unresolved_not_no_intersection": True,
            "broadphase_disjoint_is_proven_no_intersection": True,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--swf", type=Path, default=Path("game.swf"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build_character_468_line_quadratic_audit(args.swf.read_bytes())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["pair_audit"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
