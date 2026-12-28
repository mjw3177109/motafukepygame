"""Exact signed-area audit for closed SWF fill components.

Coordinates stay in integer TWIPS. Line and quadratic Bezier contributions are
integrated analytically with fractions; no curve flattening or rasterization.
"""
from __future__ import annotations

from fractions import Fraction


def _point_twips(value, label: str) -> tuple[int, int]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"{label} must be a two-coordinate TWIPS point")
    if any(type(coordinate) is not int for coordinate in value):
        raise ValueError(f"{label} must contain integer TWIPS coordinates")
    return value[0], value[1]


def _poly_mul(a: list[int], b: list[int]) -> list[int]:
    out = [0] * (len(a) + len(b) - 1)
    for i, av in enumerate(a):
        for j, bv in enumerate(b):
            out[i + j] += av * bv
    return out


def _segment_area2(edge: dict) -> Fraction:
    """Return integral(x dy - y dx), i.e. twice signed area."""
    if not isinstance(edge, dict):
        raise ValueError("contour edge must be a mapping")
    kind = edge.get("type", "line")
    start = _point_twips(edge.get("start_twips"), "start_twips")
    end = _point_twips(edge.get("end_twips"), "end_twips")
    x0, y0 = start
    x2, y2 = end
    if kind == "line":
        return Fraction(x0 * y2 - y0 * x2)
    if kind != "quadratic":
        raise ValueError(f"unsupported contour edge type: {kind!r}")
    cx, cy = _point_twips(edge.get("control_twips"), "control_twips")
    # Power-basis coefficients for P(t) = c0 + c1*t + c2*t^2.
    x = [x0, 2 * (cx - x0), x0 - 2 * cx + x2]
    y = [y0, 2 * (cy - y0), y0 - 2 * cy + y2]
    dx = [x[1], 2 * x[2]]
    dy = [y[1], 2 * y[2]]
    xy = _poly_mul(x, dy)
    yx = _poly_mul(y, dx)
    total = Fraction(0)
    for power in range(max(len(xy), len(yx))):
        coefficient = (xy[power] if power < len(xy) else 0) - (
            yx[power] if power < len(yx) else 0
        )
        total += Fraction(coefficient, power + 1)
    return total


def audit_closed_contour_areas(fill_edge_sets: dict, topology: dict) -> dict:
    """Compute exact signed area for closed components; leave open/ambiguous null."""
    if not isinstance(fill_edge_sets, dict) or not isinstance(topology, dict):
        raise ValueError("fill edge sets and topology must be mappings")
    fill_edges = fill_edge_sets.get("fills")
    topo_fills = topology.get("fills")
    if not isinstance(fill_edges, dict) or not isinstance(topo_fills, dict):
        raise ValueError("both inputs must contain fills mappings")
    if set(fill_edges) != set(topo_fills):
        raise ValueError("fill keys differ between edge sets and topology")

    result = {}
    for fill_key in sorted(fill_edges, key=lambda value: int(value)):
        edges = fill_edges[fill_key]
        if not isinstance(edges, list):
            raise ValueError(f"fill {fill_key} edges must be a list")
        by_record = {}
        for ordinal, edge in enumerate(edges):
            if not isinstance(edge, dict):
                raise ValueError(f"invalid edge in fill {fill_key} at {ordinal}")
            record = edge.get("record_index", ordinal)
            if type(record) is not int or record in by_record:
                raise ValueError(f"invalid or duplicate record identity in fill {fill_key}")
            # Validate every edge, including edges in open/ambiguous components,
            # before any exact-area claim is emitted.
            _segment_area2(edge)
            by_record[record] = edge
        components = []
        for component in topo_fills[fill_key].get("components", []):
            if component.get("classification") != "closed":
                components.append({
                    "classification": component.get("classification"),
                    "record_indices": component.get("record_indices", []),
                    "signed_area_twips2": None,
                    "reason": "component is not a proven directed closed cycle",
                })
                continue
            records = component.get("record_indices")
            if not isinstance(records, list) or not records or len(set(records)) != len(records):
                raise ValueError("closed component must have unique record identities")
            try:
                selected = [by_record[record] for record in records]
            except KeyError as exc:
                raise ValueError(f"topology references missing edge record {exc.args[0]}") from exc
            area2 = sum((_segment_area2(edge) for edge in selected), Fraction(0))
            area = area2 / 2
            components.append({
                "classification": "closed",
                "record_indices": records,
                "signed_area_twips2": {
                    "numerator": area.numerator,
                    "denominator": area.denominator,
                },
                "orientation": "positive" if area > 0 else "negative" if area < 0 else "zero",
            })
        result[fill_key] = {"components": components}
    return {
        "coordinate_unit": "TWIPS",
        "area_unit": "square_TWIPS",
        "analytic_quadratic_integral": True,
        "curve_flattening": False,
        "fills": result,
    }
