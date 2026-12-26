"""Normalize ShapeRecords edges by SWF fill side without inventing contour closure.

FillStyle1 is on the right side of the directed edge; FillStyle0 is on
the left. This module converts both to a consistent per-fill edge direction
and deliberately leaves connectivity/closure to a later topology stage.
"""
from __future__ import annotations


def _point(value, label: str) -> tuple[int, int]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"invalid {label}")
    if any(type(part) is not int for part in value):
        raise ValueError(f"{label} must contain integer TWIPS")
    return value[0], value[1]


def _style(value, label: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a non-negative integer")
    return value


def _reverse(segment: dict) -> dict:
    result = dict(segment)
    result["start_twips"] = list(segment["end_twips"])
    result["end_twips"] = list(segment["start_twips"])
    if segment["type"] == "quadratic":
        result["control_twips"] = list(segment["control_twips"])
    return result


def build_fill_edge_sets(shape_path: dict) -> dict:
    """Return directed edge lists keyed by nonzero fill index.

    FillStyle1 edges retain their ShapeRecords direction. FillStyle0 edges
    are reversed so each fill's boundary is represented with fill on its
    right. An edge carrying the same nonzero style on both sides is internal
    to that fill and is omitted. No edges are connected or auto-closed.
    """
    if not isinstance(shape_path, dict) or not isinstance(shape_path.get("segments"), list):
        raise ValueError("shape_path must contain a segments list")

    fills: dict[int, list[dict]] = {}
    for ordinal, segment in enumerate(shape_path["segments"]):
        if not isinstance(segment, dict):
            raise ValueError(f"invalid segment at index {ordinal}")
        kind = segment.get("type")
        if kind not in ("line", "quadratic"):
            raise ValueError(f"unsupported segment type at index {ordinal}: {kind!r}")
        start = _point(segment.get("start_twips"), "start_twips")
        end = _point(segment.get("end_twips"), "end_twips")
        if kind == "quadratic":
            control = _point(segment.get("control_twips"), "control_twips")
        fill0 = _style(segment.get("fill_style_0", 0), "FillStyle0")
        fill1 = _style(segment.get("fill_style_1", 0), "FillStyle1")
        record_index = segment.get("record_index", ordinal)
        if type(record_index) is not int or record_index < 0:
            raise ValueError("record_index must be a non-negative integer")

        if fill0 == fill1:
            continue
        if fill0:
            edge = {
                "type": kind,
                "record_index": record_index,
                "start_twips": list(end),
                "end_twips": list(start),
                "source_side": "fill_style_0",
                "reversed": True,
            }
            if kind == "quadratic":
                edge["control_twips"] = list(control)
            fills.setdefault(fill0, []).append(edge)
        if fill1:
            edge = {
                "type": kind,
                "record_index": record_index,
                "start_twips": list(start),
                "end_twips": list(end),
                "source_side": "fill_style_1",
                "reversed": False,
            }
            if kind == "quadratic":
                edge["control_twips"] = list(control)
            fills.setdefault(fill1, []).append(edge)

    return {
        "fills": {str(index): edges for index, edges in sorted(fills.items())},
        "fill_count": len(fills),
        "edge_count": sum(len(edges) for edges in fills.values()),
        "closed_contours_inferred": False,
    }
