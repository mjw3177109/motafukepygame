#!/usr/bin/env python3
"""Compare a fresh FFDec floor extraction with an independently pinned map."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("extracted_json")
    parser.add_argument("expected_json")
    args = parser.parse_args()
    actual = json.loads(Path(args.extracted_json).read_text(encoding="utf-8"))
    expected = json.loads(Path(args.expected_json).read_text(encoding="utf-8"))
    if actual.get("floor") != expected.get("floor"):
        raise SystemExit("floor ID mismatch")
    if actual.get("index_order") != expected.get("index_order"):
        raise SystemExit("map index-order mismatch")
    if actual.get("grid") != expected.get("grid"):
        for row, (got, want) in enumerate(zip(actual.get("grid", []), expected["grid"])):
            if got != want:
                raise SystemExit(f"Floor 00 mismatch at row {row}: extracted={got}, pinned={want}")
        raise SystemExit("Floor 00 dimensions or grid mismatch")
    grid = actual["grid"]
    spawn = [(r, c) for r, line in enumerate(grid) for c, tile in enumerate(line) if tile == 99]
    if spawn != [(9, 5)]:
        raise SystemExit(f"unexpected Floor 00 spawn marker: {spawn}")
    if [grid[9][4], grid[9][6], grid[8][5], grid[10][5]] != [19, 19, 24, 0]:
        raise SystemExit("Floor 00 spawn-adjacent tile regression")
    print("Floor 00 FFDec extraction matches independently pinned 11x11 map")
    print("Verified spawn [9,5] and adjacent tiles [19,19,24,0]")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
