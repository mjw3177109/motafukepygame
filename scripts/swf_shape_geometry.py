"""Convert decoded SWF ShapeRecords into an auditable TWIPS path stream.

This module performs geometry bookkeeping only. It does not close/fill contours,
apply FillStyle winding rules, rasterize curves, or apply a bitmap MATRIX.
"""
from __future__ import annotations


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
                move = record["move_to_twips"]
                if not isinstance(move, (list, tuple)) or len(move) != 2:
                    raise ValueError("invalid MoveTo coordinates")
                pen = (int(move[0]), int(move[1]))
            if "fill_style_0" in record:
                fill_style_0 = int(record["fill_style_0"])
            if "fill_style_1" in record:
                fill_style_1 = int(record["fill_style_1"])
            if "line_style" in record:
                line_style = int(record["line_style"])
            continue
        if kind == "straight_edge":
            delta = record.get("delta")
            if not isinstance(delta, (list, tuple)) or len(delta) != 2:
                raise ValueError("invalid straight-edge delta")
            start = pen
            pen = (pen[0] + int(delta[0]), pen[1] + int(delta[1]))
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
            control_delta = record.get("control_delta")
            anchor_delta = record.get("anchor_delta")
            if (not isinstance(control_delta, (list, tuple)) or len(control_delta) != 2
                    or not isinstance(anchor_delta, (list, tuple)) or len(anchor_delta) != 2):
                raise ValueError("invalid curved-edge deltas")
            start = pen
            control = (pen[0] + int(control_delta[0]), pen[1] + int(control_delta[1]))
            pen = (control[0] + int(anchor_delta[0]), control[1] + int(anchor_delta[1]))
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
