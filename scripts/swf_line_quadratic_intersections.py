"""Exact rational-root line/quadratic Bezier intersections in integer SWF TWIPS.

The primitive never flattens curves or uses floating-point tolerances. It
currently supports intersections whose curve parameter is rational; cases
with irrational roots and collinear overlap fail closed as unsupported.
"""
from __future__ import annotations

from fractions import Fraction
from math import isqrt


def _point(value, label: str) -> tuple[int, int]:
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError(f"invalid {label}")
    if any(type(part) is not int for part in value):
        raise ValueError(f"{label} must contain integer TWIPS")
    return value[0], value[1]


def _cross(a: tuple[int, int], b: tuple[int, int]) -> int:
    return a[0] * b[1] - a[1] * b[0]


def _sub(a: tuple[int, int], b: tuple[int, int]) -> tuple[int, int]:
    return a[0] - b[0], a[1] - b[1]


def line_quadratic_implicit_polynomial_twips(
    line_start, line_end, curve_start, control, curve_end
) -> tuple[int, int, int]:
    """Return integer (A, B, C) for cross(Q(t)-line_start, line_direction).

    The returned polynomial A*t**2 + B*t + C is zero exactly when the
    infinite quadratic Bezier lies on the infinite line. It does not apply
    either finite-geometry parameter bound.
    """
    a = _point(line_start, "line_start")
    b = _point(line_end, "line_end")
    p0 = _point(curve_start, "curve_start")
    p1 = _point(control, "control")
    p2 = _point(curve_end, "curve_end")
    direction = _sub(b, a)
    if direction == (0, 0):
        raise ValueError("zero-length line segment is unsupported")
    q2 = (p0[0] - 2 * p1[0] + p2[0], p0[1] - 2 * p1[1] + p2[1])
    q1 = (2 * (p1[0] - p0[0]), 2 * (p1[1] - p0[1]))
    return (
        _cross(q2, direction),
        _cross(q1, direction),
        _cross(_sub(p0, a), direction),
    )


def quadratic_polynomial_strict_sign_on_unit_interval(
    coefficient_a: int, coefficient_b: int, coefficient_c: int
) -> int:
    """Return -1/+1 when an integer quadratic has strict sign on [0,1].

    The degree-2 Bernstein coefficients, multiplied by two to stay integral,
    are (2*C, 2*C+B, 2*(A+B+C)). If all are strictly positive or all
    strictly negative, their Bernstein basis combination has that strict
    sign everywhere on the closed unit interval. Return 0 otherwise.
    """
    if any(type(value) is not int for value in (coefficient_a, coefficient_b, coefficient_c)):
        raise ValueError("quadratic coefficients must be integers")
    bernstein_twice = (
        2 * coefficient_c,
        2 * coefficient_c + coefficient_b,
        2 * (coefficient_a + coefficient_b + coefficient_c),
    )
    if all(value > 0 for value in bernstein_twice):
        return 1
    if all(value < 0 for value in bernstein_twice):
        return -1
    return 0


def line_quadratic_bounds_disjoint(
    line_start, line_end, curve_start, control, curve_end
) -> bool:
    """Return True only when conservative integer AABBs prove no contact.

    A quadratic Bezier lies inside the convex hull of its three control
    points. The line segment lies inside the endpoint AABB. Disjoint AABBs
    therefore prove disjoint geometry; touching boxes are retained.
    """
    a = _point(line_start, "line_start")
    b = _point(line_end, "line_end")
    p0 = _point(curve_start, "curve_start")
    p1 = _point(control, "control")
    p2 = _point(curve_end, "curve_end")
    line_min_x, line_max_x = sorted((a[0], b[0]))
    line_min_y, line_max_y = sorted((a[1], b[1]))
    curve_min_x = min(p0[0], p1[0], p2[0])
    curve_max_x = max(p0[0], p1[0], p2[0])
    curve_min_y = min(p0[1], p1[1], p2[1])
    curve_max_y = max(p0[1], p1[1], p2[1])
    return (
        line_max_x < curve_min_x
        or curve_max_x < line_min_x
        or line_max_y < curve_min_y
        or curve_max_y < line_min_y
    )


def intersect_line_quadratic_bezier_twips(
    line_start, line_end, curve_start, control, curve_end
) -> dict:
    """Intersect a closed integer-TWIPS line segment with a quadratic Bezier.

    Returns exact Fraction parameters/coordinates for supported rational
    roots. Contacts are 'proper', 'endpoint', or 'tangent'. Irrational roots
    and a curve collinear with the line are rejected explicitly rather than
    approximated.
    """
    a = _point(line_start, "line_start")
    b = _point(line_end, "line_end")
    p0 = _point(curve_start, "curve_start")
    p1 = _point(control, "control")
    p2 = _point(curve_end, "curve_end")
    direction = _sub(b, a)
    if direction == (0, 0):
        raise ValueError("zero-length line segment is unsupported")

    coefficient_a, coefficient_b, coefficient_c = (
        line_quadratic_implicit_polynomial_twips(a, b, p0, p1, p2)
    )
    if coefficient_a == coefficient_b == coefficient_c == 0:
        raise NotImplementedError("collinear quadratic/line overlap is unsupported")
    if quadratic_polynomial_strict_sign_on_unit_interval(
        coefficient_a, coefficient_b, coefficient_c
    ):
        return {"kind": "none", "intersections": []}

    tangent = False
    if coefficient_a == 0:
        roots = [] if coefficient_b == 0 else [Fraction(-coefficient_c, coefficient_b)]
    else:
        discriminant = coefficient_b * coefficient_b - 4 * coefficient_a * coefficient_c
        if discriminant < 0:
            return {"kind": "none", "intersections": []}
        square_root = isqrt(discriminant)
        if square_root * square_root != discriminant:
            raise NotImplementedError(
                "irrational quadratic intersection parameters are unsupported"
            )
        roots = [Fraction(-coefficient_b - square_root, 2 * coefficient_a)]
        if square_root:
            roots.append(Fraction(-coefficient_b + square_root, 2 * coefficient_a))
        tangent = discriminant == 0

    line_length_squared = direction[0] ** 2 + direction[1] ** 2
    intersections = []
    for t in sorted(set(roots)):
        if not 0 <= t <= 1:
            continue
        one_minus_t = 1 - t
        x = (one_minus_t ** 2 * p0[0] + 2 * one_minus_t * t * p1[0]
             + t ** 2 * p2[0])
        y = (one_minus_t ** 2 * p0[1] + 2 * one_minus_t * t * p1[1]
             + t ** 2 * p2[1])
        line_parameter = Fraction(
            (x - a[0]) * direction[0] + (y - a[1]) * direction[1],
            line_length_squared,
        )
        if not 0 <= line_parameter <= 1:
            continue
        endpoint = t in (0, 1) or line_parameter in (0, 1)
        contact = "endpoint" if endpoint else ("tangent" if tangent else "proper")
        intersections.append({
            "parameter_t": t,
            "parameter_u": line_parameter,
            "point_twips": (x, y),
            "contact": contact,
        })

    return {
        "kind": "points" if intersections else "none",
        "intersections": intersections,
    }
