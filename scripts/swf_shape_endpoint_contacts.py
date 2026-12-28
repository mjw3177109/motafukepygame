"""Classify exact endpoint contacts between directed SWF fill edges.

This is a local incidence classifier, not a self-intersection verdict. It
preserves the fill-side direction established by build_fill_edge_sets().
"""
from __future__ import annotations

from collections import Counter
from fractions import Fraction


def _point(value, label):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"invalid {label}")
    if any(type(part) is not int for part in value):
        raise ValueError(f"{label} must contain integer TWIPS")
    return tuple(value)


def _fraction_point(value):
    return tuple(Fraction(part) for part in value)


def _lies_on_segment(point, start, end) -> bool:
    """Return whether an exact rational point lies on a closed segment."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    px, py = point[0] - start[0], point[1] - start[1]
    if dx == 0 and dy == 0:
        raise ValueError("zero-length edge is not a valid contact segment")
    if dx * py - dy * px != 0:
        return False
    dot = px * dx + py * dy
    return 0 <= dot <= dx * dx + dy * dy


def classify_endpoint_contact(first: dict, second: dict, point) -> str:
    """Classify which endpoint incidence explains an exact point contact.

    Categories:
      directed_join: end->start continuity in the normalized fill direction.
      same_start: both directed edges start at the contact.
      same_end: both directed edges end at the contact.
      endpoint_on_interior: only one edge has an endpoint at the contact.

    None of these categories alone proves a contour self-intersection.
    """
    a0 = _fraction_point(_point(first.get("start_twips"), "first.start_twips"))
    a1 = _fraction_point(_point(first.get("end_twips"), "first.end_twips"))
    b0 = _fraction_point(_point(second.get("start_twips"), "second.start_twips"))
    b1 = _fraction_point(_point(second.get("end_twips"), "second.end_twips"))
    if not isinstance(point, (list, tuple)) or len(point) != 2:
        raise ValueError("contact point must contain two coordinates")
    p = tuple(Fraction(value) for value in point)
    if not _lies_on_segment(p, a0, a1) or not _lies_on_segment(p, b0, b1):
        raise ValueError("contact point must lie on both edge segments")
    if p not in (a0, a1, b0, b1):
        raise ValueError("contact point is not an endpoint of either edge")
    if (a1 == p and b0 == p) or (b1 == p and a0 == p):
        return "directed_join"
    if a0 == p and b0 == p:
        return "same_start"
    if a1 == p and b1 == p:
        return "same_end"
    return "endpoint_on_interior"


def summarize_endpoint_contacts(contacts: list[dict]) -> dict:
    """Count contact relations without converting them into topology claims."""
    counts = Counter()
    pairs = []
    for contact in contacts:
        if not isinstance(contact, dict):
            raise ValueError("contact must be a mapping")
        first = contact.get("first")
        second = contact.get("second")
        point = contact.get("point_twips")
        if not isinstance(first, dict) or not isinstance(second, dict):
            raise ValueError("contact must contain first and second edges")
        relation = classify_endpoint_contact(first, second, point)
        counts[relation] += 1
        pairs.append({
            "record_indices": [first.get("record_index"), second.get("record_index")],
            "relation": relation,
            "point_twips": [str(Fraction(value)) for value in point],
        })
    return {
        "contact_count": len(contacts),
        "relation_counts": {
            key: counts.get(key, 0)
            for key in ("directed_join", "same_start", "same_end", "endpoint_on_interior")
        },
        "contacts": pairs,
        "self_intersection_inferred": False,
    }
