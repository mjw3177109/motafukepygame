"""Emit reproducible JSON topology statistics for a native SWF DefineShape.

The report preserves exact TWIPS endpoints and record identities. It does not
close paths, flatten curves, or rasterize fills.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zlib

from scripts.swf_native_shape_parser import parse_shape_definitions
from scripts.swf_shape_records import decode_shape_records
from scripts.swf_shape_geometry import build_shape_path
from scripts.swf_fill_edge_orientation import build_fill_edge_sets
from scripts.swf_shape_contours import audit_fill_contours
from scripts.swf_shape_contour_area import audit_closed_contour_areas


def build_report(raw_swf: bytes, character_id: int) -> dict:
    definitions = parse_shape_definitions(raw_swf, character_id=character_id)
    if len(definitions) != 1:
        raise ValueError(
            f"expected exactly one DefineShape for CharacterID {character_id}; "
            f"found {len(definitions)}"
        )
    shape = definitions[0]
    if raw_swf[:3] == b"CWS":
        body = zlib.decompress(raw_swf[8:])
    elif raw_swf[:3] == b"FWS":
        body = raw_swf[8:]
    else:
        raise ValueError("expected FWS or CWS SWF")
    start = shape["shape_records_decompressed_offset"] - 8
    end = shape["shape_records_decompressed_end_offset"] - 8
    decoded = decode_shape_records(
        body[start:end], shape["initial_fill_bits"], shape["initial_line_bits"]
    )
    path = build_shape_path(decoded["records"])
    oriented = build_fill_edge_sets(path)
    topology = audit_fill_contours(oriented)
    geometry = audit_closed_contour_areas(oriented, topology)
    return {
        "schema": "mota112.shape-contour-topology.v1",
        "source": {
            "swf_sha256": hashlib.sha256(raw_swf).hexdigest(),
            "compression": raw_swf[:3].decode("ascii"),
            "character_id": character_id,
            "tag_type": shape["tag_type"],
            "shape_records_decompressed_offset": shape["shape_records_decompressed_offset"],
            "shape_records_decompressed_end_offset": shape["shape_records_decompressed_end_offset"],
        },
        "decoded": {
            "record_count": len(decoded["records"]),
            "segment_count": path["segment_count"],
            "terminated": path["terminated"],
            "fill_edge_count": oriented["edge_count"],
        },
        "topology": topology,
        "geometry": geometry,
        "limitations": [
            "endpoint connectivity uses exact integer TWIPS coordinates",
            "quadratic control points are not flattened",
            "open chains are not auto-closed",
            "branched or ambiguous components are not repaired",
            "closed-component signed area is integrated analytically in exact fractions",
            "self-intersection and contour nesting are not yet classified",
            "no fill-rule rasterization or bitmap sampling is performed",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--swf", type=Path, default=Path("game.swf"))
    parser.add_argument("--character-id", type=int, default=468)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build_report(args.swf.read_bytes(), args.character_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "character_id": args.character_id,
        "swf_sha256": report["source"]["swf_sha256"],
        "fill_count": report["topology"]["fill_count"],
        "edge_count": report["topology"]["edge_count"],
        "component_totals": report["topology"]["component_totals"],
        "closed_component_areas": [
            component["signed_area_twips2"]
            for fill in report["geometry"]["fills"].values()
            for component in fill["components"]
            if component["classification"] == "closed"
        ],
        "output": str(args.output),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
