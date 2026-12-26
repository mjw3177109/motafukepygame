"""Convert decoded SWF ShapeRecords into an auditable TWIPS path stream.

This module performs geometry bookkeeping only. It does not close/fill contours,
apply FillStyle winding rules, rasterize curves, or apply a bitmap MATRIX.
"""
from __future__ import annotations


def _integer(value, label: str) -> int:
    # bool is an int subclass in Python, but never a valid SWF coordinate/index.
    if type(value) is not int:
        raise ValueError(f"{label} must be an integer")
    return value


def _pair(value, label: str) -> tuple[int, int]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"invalid {label}")
    return (_integer(value[0], f"{label} x"), _integer(value[1], f"{label} y"))


def _style_index(value, label: str) -> int:
    index = _integer(value, label)
    if index < 0:
        raise ValueError(f"{label} must be non-negative")
    return index


def build_shape_path(records: list[dict]) -> dict:
    """Accumulate edge deltas into absolute TWIPS coordinates.

    MoveTo coordinates in a StyleChangeRecord are absolute. Straight-edge
    deltas are relative to the current pen. Curved-edge control and anchor
    deltas are relative in sequence: control = pen + control_delta,
    endpoint = control + anchor_delta.
    """
    pen = (0, 0)
    fill_style_0 = 0
    fill_style_1 = 0
    line_style = 0
    segments = []
    saw_end = False

    for index, record in enumerate(records):
        kind = record.get("type")
        if kind == "end":
            saw_end = True
            break
        if kind == "style_change":
            if "move_to_twips" in record:
                pen = _pair(record["move_to_twips"], "MoveTo coordinates")
            if "fill_style_0" in record:
                fill_style_0 = _style_index(record["fill_style_0"], "FillStyle0")
            if "fill_style_1" in record:
                fill_style_1 = _style_index(record["fill_style_1"], "FillStyle1")
            if "line_style" in record:
                line_style = _style_index(record["line_style"], "LineStyle")
            continue
        if kind == "straight_edge":
            dx, dy = _pair(record.get("delta"), "straight-edge delta")
            start = pen
            pen = (pen[0] + dx, pen[1] + dy)
            segments.append({
                "type": "line",
                "record_index": index,
                "start_twips": list(start),
                "end_twips": list(pen),
                "fill_style_0": fill_style_0,
                "fill_style_1": fill_style_1,
                "line_style": line_style,
            })
            continue
        if kind == "curved_edge":
            control_dx, control_dy = _pair(record.get("control_delta"), "curved-edge control delta")
            anchor_dx, anchor_dy = _pair(record.get("anchor_delta"), "curved-edge anchor delta")
            start = pen
            control = (pen[0] + control_dx, pen[1] + control_dy)
            pen = (control[0] + anchor_dx, control[1] + anchor_dy)
            segments.append({
                "type": "quadratic",
                "record_index": index,
                "start_twips": list(start),
                "control_twips": list(control),
                "end_twips": list(pen),
                "fill_style_0": fill_style_0,
                "fill_style_1": fill_style_1,
                "line_style": line_style,
            })
            continue
        raise ValueError(f"unsupported ShapeRecords item at index {index}: {kind!r}")

    if not saw_end:
        raise ValueError("ShapeRecords path is missing EndShapeRecord")
    return {
        "segments": segments,
        "final_position_twips": list(pen),
        "segment_count": len(segments),
        "terminated": True,
    }
