"""Exact line-segment intersection predicates in integer SWF TWIPS.

This is a narrow-phase primitive for line/line pairs only. Coordinates are
validated as integers and all non-integral intersection coordinates use
fractions.Fraction. Quadratic Beziers are deliberately not approximated.
"""
from __future__ import annotations

from fractions import Fraction


def _point(value, label: str) -> tuple[int, int]:
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError(f"invalid {label}")
    if any(type(v) is not int for v in value):
        raise ValueError(f"{label} must contain integer TWIPS")
    return value[0], value[1]


def _cross(a: tuple[int, int], b: tuple[int, int]) -> int:
    return a[0] * b[1] - a[1] * b[0]


def _sub(a: tuple[int, int], b: tuple[int, int]) -> tuple[int, int]:
    return a[0] - b[0], a[1] - b[1]


def _at_axis(a, b, axis: int, value: int) -> tuple[Fraction, Fraction]:
    delta = b[axis] - a[axis]
    if delta == 0:
        return Fraction(a[0]), Fraction(a[1])
    t = Fraction(value - a[axis], delta)
    return (Fraction(a[0]) + t * (b[0] - a[0]),
            Fraction(a[1]) + t * (b[1] - a[1]))


def intersect_line_segments_twips(a_start, a_end, b_start, b_end) -> dict:
    """Classify two closed line segments as none, point, or collinear overlap.

    Point intersections are labelled 'proper' when both parameters are
    strictly interior, otherwise 'endpoint'. Collinear positive-length
    intersections return their two exact overlap endpoints. Zero-length
    segments are rejected rather than silently assigned ambiguous semantics.
    """
    p = _point(a_start, "a_start")
    p2 = _point(a_end, "a_end")
    q = _point(b_start, "b_start")
    q2 = _point(b_end, "b_end")
    r = _sub(p2, p)
    s = _sub(q2, q)
    if r == (0, 0) or s == (0, 0):
        raise ValueError("zero-length line segment is unsupported")

    qmp = _sub(q, p)
    denominator = _cross(r, s)
    if denominator == 0:
        if _cross(qmp, r) != 0:
            return {"kind": "none"}
        axis = 0 if r[0] != 0 else 1
        low = max(min(p[axis], p2[axis]), min(q[axis], q2[axis]))
        high = min(max(p[axis], p2[axis]), max(q[axis], q2[axis]))
        if low > high:
            return {"kind": "none"}
        first = _at_axis(p, p2, axis, low)
        if low == high:
            return {"kind": "point", "contact": "endpoint",
                    "point_twips": first}
        last = _at_axis(p, p2, axis, high)
        return {"kind": "overlap", "overlap_twips": [first, last]}

    t = Fraction(_cross(qmp, s), denominator)
    u = Fraction(_cross(qmp, r), denominator)
    if not (0 <= t <= 1 and 0 <= u <= 1):
        return {"kind": "none"}
    point = (Fraction(p[0]) + t * r[0], Fraction(p[1]) + t * r[1])
    contact = "proper" if 0 < t < 1 and 0 < u < 1 else "endpoint"
    return {"kind": "point", "contact": contact, "point_twips": point}
