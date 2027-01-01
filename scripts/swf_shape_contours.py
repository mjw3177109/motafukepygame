"""Topology audit for already-oriented SWF fill boundary edges.

This module classifies endpoint-connected edge components only. It does not
invent closure, reverse edges, flatten curves, or rasterize fills.
"""
from __future__ import annotations

from collections import defaultdict, deque


def _point(value, label: str) -> tuple[int, int]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"invalid {label}")
    if any(type(v) is not int for v in value):
        raise ValueError(f"{label} must contain integer TWIPS")
    return value[0], value[1]


def audit_fill_contours(fill_edge_sets: dict) -> dict:
    """Classify each fill's edges as closed loops, open chains, or branches.

    Input is the output of build_fill_edge_sets(). Vertices are exact integer
    TWIPS endpoints. Components are undirected-connected for grouping, while
    in/out degree determines whether a component is a simple directed cycle
    or a simple directed open chain. Ambiguous components are never repaired.
    """
    if not isinstance(fill_edge_sets, dict) or not isinstance(fill_edge_sets.get("fills"), dict):
        raise ValueError("fill_edge_sets must contain a fills mapping")

    result = {}
    total_edges = 0
    totals = {"closed": 0, "open": 0, "branched": 0}
    for fill_key, edges in sorted(fill_edge_sets["fills"].items(), key=lambda item: int(item[0])):
        if not isinstance(edges, list):
            raise ValueError(f"fill {fill_key} edges must be a list")
        normalized = []
        outgoing = defaultdict(list)
        incoming = defaultdict(list)
        incident = defaultdict(list)
        seen_records = set()
        for ordinal, edge in enumerate(edges):
            if not isinstance(edge, dict):
                raise ValueError(f"invalid edge in fill {fill_key} at {ordinal}")
            start = _point(edge.get("start_twips"), "start_twips")
            end = _point(edge.get("end_twips"), "end_twips")
            record = edge.get("record_index", ordinal)
            if type(record) is not int or record < 0:
                raise ValueError("record_index must be a non-negative integer")
            if record in seen_records:
                raise ValueError(f"duplicate record_index {record} in fill {fill_key}")
            seen_records.add(record)
            normalized.append((record, start, end))
            outgoing[start].append(ordinal)
            incoming[end].append(ordinal)
            incident[start].append(ordinal)
            incident[end].append(ordinal)

        unseen = set(range(len(normalized)))
        components = []
        while unseen:
            seed = min(unseen)
            queue = deque([seed])
            component = set()
            while queue:
                edge_id = queue.popleft()
                if edge_id in component:
                    continue
                component.add(edge_id)
                _, a, b = normalized[edge_id]
                for node in (a, b):
                    for neighbor in incident[node]:
                        if neighbor not in component:
                            queue.append(neighbor)
            unseen.difference_update(component)

            nodes = {p for i in component for p in normalized[i][1:]}
            simple_degrees = all(
                len(outgoing[node]) <= 1 and len(incoming[node]) <= 1
                for node in nodes
            )
            starts = [n for n in nodes if len(outgoing[n]) - len(incoming[n]) == 1]
            ends = [n for n in nodes if len(incoming[n]) - len(outgoing[n]) == 1]
            balanced = all(len(outgoing[n]) == len(incoming[n]) for n in nodes)

            if simple_degrees and balanced and all(len(outgoing[n]) == 1 for n in nodes):
                kind = "closed"
            elif (simple_degrees and len(starts) == 1 and len(ends) == 1
                  and all(len(outgoing[n]) == len(incoming[n]) for n in nodes - set(starts) - set(ends))):
                kind = "open"
            else:
                kind = "branched"

            ordered = sorted((normalized[i][0] for i in component))
            components.append({
                "classification": kind,
                "record_indices": ordered,
                "vertex_count": len(nodes),
            })
            totals[kind] += 1
            total_edges += len(component)

        result[str(fill_key)] = {
            "edge_count": len(edges),
            "component_count": len(components),
            "closed_component_count": sum(c["classification"] == "closed" for c in components),
            "open_component_count": sum(c["classification"] == "open" for c in components),
            "branched_component_count": sum(c["classification"] == "branched" for c in components),
            "components": components,
        }

    declared = fill_edge_sets.get("edge_count")
    if declared is not None and (
        type(declared) is not int or declared < 0 or declared != total_edges
    ):
        raise ValueError(
            "declared edge_count must be a non-negative integer matching fill edge data"
        )
    return {
        "fill_count": len(result),
        "edge_count": total_edges,
        "component_totals": totals,
        "fills": result,
        "closure_invented": False,
        "coordinate_unit": "TWIPS",
    }
