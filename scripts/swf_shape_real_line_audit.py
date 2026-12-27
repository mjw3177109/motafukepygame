"""Audit exact line/line intersections in a real SWF DefineShape fill.

Quadratic edges are counted but deliberately excluded from this line-only
narrow phase. Endpoint contacts are further classified by directed endpoint
incidence; the relation is not treated as proof of a self-intersection.
"""
from __future__ import annotations

import hashlib
import zlib

from scripts.swf_native_shape_parser import parse_shape_definitions
from scripts.swf_shape_records import decode_shape_records
from scripts.swf_shape_geometry import build_shape_path
from scripts.swf_fill_edge_orientation import build_fill_edge_sets
from scripts.swf_shape_line_intersections import intersect_line_segments_twips
from scripts.swf_shape_endpoint_contacts import classify_endpoint_contact


_RELATIONS = ("directed_join", "same_start", "same_end", "endpoint_on_interior")


def build_real_line_intersection_report(raw_swf: bytes, character_id: int = 468) -> dict:
    if not isinstance(raw_swf, bytes):
        raise ValueError("raw_swf must be bytes")
    if raw_swf[:3] == b"CWS":
        body = zlib.decompress(raw_swf[8:])
    elif raw_swf[:3] == b"FWS":
        body = raw_swf[8:]
    else:
        raise ValueError("expected FWS or CWS SWF")

    definitions = parse_shape_definitions(raw_swf, character_id=character_id)
    if len(definitions) != 1:
        raise ValueError(f"expected exactly one DefineShape {character_id}")
    shape = definitions[0]
    start = shape["shape_records_decompressed_offset"] - 8
    end = shape["shape_records_decompressed_end_offset"] - 8
    decoded = decode_shape_records(
        body[start:end], shape["initial_fill_bits"], shape["initial_line_bits"]
    )
    if not decoded["records"] or decoded["records"][-1].get("type") != "end":
        raise ValueError("ShapeRecords missing EndShapeRecord")
    if decoded["consumed_bytes"] != end - start:
        raise ValueError("ShapeRecords byte range not consumed exactly")

    path = build_shape_path(decoded["records"])
    oriented = build_fill_edge_sets(path)
    fills = {}
    totals = {
        "line_edges": 0,
        "quadratic_edges_excluded": 0,
        "tested_line_pairs": 0,
        "proper_crossings": 0,
        "endpoint_contacts": 0,
        "collinear_overlaps": 0,
        "disjoint_pairs": 0,
        "endpoint_contact_relations": {key: 0 for key in _RELATIONS},
    }
    for fill_index, edges in oriented["fills"].items():
        lines = [edge for edge in edges if edge["type"] == "line"]
        curves = [edge for edge in edges if edge["type"] == "quadratic"]
        counts = {
            "line_edges": len(lines),
            "quadratic_edges_excluded": len(curves),
            "tested_line_pairs": 0,
            "proper_crossings": 0,
            "endpoint_contacts": 0,
            "collinear_overlaps": 0,
            "disjoint_pairs": 0,
            "endpoint_contact_relations": {key: 0 for key in _RELATIONS},
        }
        samples = []
        for i, first in enumerate(lines):
            for second in lines[i + 1:]:
                result = intersect_line_segments_twips(
                    first["start_twips"], first["end_twips"],
                    second["start_twips"], second["end_twips"],
                )
                counts["tested_line_pairs"] += 1
                kind = result["kind"]
                if kind == "none":
                    counts["disjoint_pairs"] += 1
                elif kind == "overlap":
                    counts["collinear_overlaps"] += 1
                elif result["contact"] == "proper":
                    counts["proper_crossings"] += 1
                else:
                    counts["endpoint_contacts"] += 1
                    relation = classify_endpoint_contact(first, second, result["point_twips"])
                    counts["endpoint_contact_relations"][relation] += 1
                if kind != "none" and len(samples) < 100:
                    samples.append({
                        "record_indices": [first["record_index"], second["record_index"]],
                        "classification": kind,
                        "contact": result.get("contact"),
                        "endpoint_relation": (
                            relation if kind == "point" and result.get("contact") == "endpoint"
                            else None
                        ),
                        "point_twips": result.get("point_twips"),
                        "overlap_twips": result.get("overlap_twips"),
                    })
        for key, value in counts.items():
            if key == "endpoint_contact_relations":
                for relation, number in value.items():
                    totals[key][relation] += number
            else:
                totals[key] += value
        fills[fill_index] = {**counts, "samples": samples}

    return {
        "schema": "mota112.real-shape-line-intersections.v2",
        "source": {
            "swf_sha256": hashlib.sha256(raw_swf).hexdigest(),
            "character_id": character_id,
            "tag_type": shape["tag_type"],
        },
        "decoded": {
            "record_count": len(decoded["records"]),
            "segment_count": path["segment_count"],
            "fill_edge_count": oriented["edge_count"],
        },
        "totals": totals,
        "fills": fills,
        "limitations": [
            "only line/line pairs are intersected exactly",
            "quadratic edges are counted but excluded, never flattened",
            "endpoint relations describe directed endpoint incidence only",
            "no self-intersection, contour closure, nesting, fill-rule, rasterization, or pixel parity is inferred",
        ],
    }
