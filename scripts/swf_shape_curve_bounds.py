"""Exact axis-aligned bounds for SWF line and quadratic Bezier edges.

All coordinates and extrema are represented as Fraction values in TWIPS.
This is a geometric broad-phase primitive only; it does not detect crossings,
infer contour nesting, or rasterize SWF fills.
"""
from __future__ import annotations

from fractions import Fraction


def _point(value, label: str) -> tuple[int, int]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"invalid {label}")
    if any(type(v) is not int for v in value):
        raise ValueError(f"{label} must contain integer TWIPS")
    return value[0], value[1]


def _quadratic_value(p0: int, p1: int, p2: int, t: Fraction) -> Fraction:
    u = 1 - t
    return u * u * p0 + 2 * u * t * p1 + t * t * p2


def edge_bounds_twips(edge: dict) -> dict:
    """Return exact min/max x/y for one line or quadratic Bezier edge."""
    if not isinstance(edge, dict):
        raise ValueError("edge must be a mapping")
    kind = edge.get("type", "line")
    x0, y0 = _point(edge.get("start_twips"), "start_twips")
    x2, y2 = _point(edge.get("end_twips"), "end_twips")
    xs = [Fraction(x0), Fraction(x2)]
    ys = [Fraction(y0), Fraction(y2)]

    if kind == "line":
        pass
    elif kind == "quadratic":
        cx, cy = _point(edge.get("control_twips"), "control_twips")
        for p0, p1, p2, values in ((x0, cx, x2, xs), (y0, cy, y2, ys)):
            denominator = p0 - 2 * p1 + p2
            if denominator:
                t = Fraction(p0 - p1, denominator)
                if 0 < t < 1:
                    values.append(_quadratic_value(p0, p1, p2, t))
    else:
        raise ValueError(f"unsupported edge type: {kind!r}")

    return {
        "min_x": min(xs), "max_x": max(xs),
        "min_y": min(ys), "max_y": max(ys),
    }
