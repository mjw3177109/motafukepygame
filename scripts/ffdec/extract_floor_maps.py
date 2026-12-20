#!/usr/bin/env python3
"""Extract a single mt_line_NN 11x11 map from FFDec-decompiled ActionScript."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def extract_floor(source: str, floor_id: str) -> list[list[int]]:
    if not re.fullmatch(r"\d{2}", floor_id):
        raise ValueError("floor_id must be exactly two digits")
    declaration = re.compile(
        rf"\bmt_line_{floor_id}\s*=\s*new\s+Array\(\s*11\s*\)\s*;"
    )
    if len(declaration.findall(source)) != 1:
        raise ValueError(f"expected exactly one declaration for mt_line_{floor_id}")
    start = declaration.search(source).end()
    next_floor = re.search(r"\bmt_line_\d{2}\s*=", source[start:])
    body = source[start:start + next_floor.start()] if next_floor else source[start:]
    row_pattern = re.compile(
        rf"\bmt_line_{floor_id}\s*\[\s*(\d+)\s*\]\s*=\s*new\s+Array\(([^)]*)\)\s*;"
    )
    rows: dict[int, list[int]] = {}
    for match in row_pattern.finditer(body):
        row_index = int(match.group(1))
        if row_index in rows or not 0 <= row_index < 11:
            raise ValueError(f"duplicate or out-of-range row index: {row_index}")
        tokens = [token.strip() for token in match.group(2).split(",")]
        if len(tokens) != 11 or any(not re.fullmatch(r"-?\d+", token) for token in tokens):
            raise ValueError(f"row {row_index} must contain exactly 11 integer tile IDs")
        rows[row_index] = [int(token) for token in tokens]
    if set(rows) != set(range(11)):
        raise ValueError(f"expected rows 0..10; found {sorted(rows)}")
    return [rows[i] for i in range(11)]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("actionscript_file")
    parser.add_argument("floor_id", help="two-digit floor id, e.g. 00")
    parser.add_argument("output_json")
    args = parser.parse_args()
    source = Path(args.actionscript_file).read_text(encoding="utf-8")
    grid = extract_floor(source, args.floor_id)
    Path(args.output_json).write_text(
        json.dumps({"floor": args.floor_id, "index_order": "[row][column]", "grid": grid},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Extracted mt_line_{args.floor_id}: 11 rows x 11 columns")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
