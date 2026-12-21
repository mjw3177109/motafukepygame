#!/usr/bin/env python3
"""Build evidence-only Floor 00 tile -> exported Sprite candidates from FFDec outputs."""
from __future__ import annotations
import argparse, hashlib, json, re
from collections import Counter, defaultdict
from pathlib import Path

EXPORT_HEX_RE = re.compile(r"ExportAssets\\s+tagId=\\s*56\\s+len=\\s*\\d+\\s+((?:[0-9a-fA-F]{2}\\s*)+)")

def read_export_assets(path: Path) -> dict[str, int]:
    found: dict[str, set[int]] = defaultdict(set)
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = EXPORT_HEX_RE.search(line)
        if not match:
            continue
        raw = bytes.fromhex(match.group(1))
        if len(raw) < 4 or int.from_bytes(raw[:2], "little") != 1:
            continue
        character_id = int.from_bytes(raw[2:4], "little")
        alias = raw[4:].split(b"\\0", 1)[0].decode("latin1")
        if alias.startswith("mt_"):
            found[alias].add(character_id)
    ambiguous = {name: sorted(ids) for name, ids in found.items() if len(ids) != 1}
    if ambiguous:
        raise ValueError(f"ambiguous ExportAssets aliases: {ambiguous}")
    return {name: next(iter(ids)) for name, ids in found.items()}

def alias_for_tile(tile: int) -> str | None:
    if tile == 0:
        return None
    if 1 <= tile <= 9:
        return f"mt_{tile:02d}"
    if tile == 115:
        return "mt_15"
    if tile == 120:
        return "mt_20"
    if tile in {119, 129, 139, 149, 159, 169, 179}:
        return "mt_00"
    return f"mt_{tile}"

def build_candidates(root: Path) -> dict:
    display_path, map_path = root / "floor00-display-rules.json", root / "floor00-map.json"
    tags_path, inventory_path = root / "swf-tags.txt", root / "sprite-inventory.json"
    display = json.loads(display_path.read_text(encoding="utf-8"))
    floor = json.loads(map_path.read_text(encoding="utf-8"))
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    grid = floor["grid"]
    if len(grid) != 11 or any(len(row) != 11 for row in grid):
        raise ValueError("Floor 00 must be exactly 11x11")
    tags = read_export_assets(tags_path)
    sprites = {}
    for sprite in inventory["sprites"]:
        alias = sprite["alias"]
        if alias in sprites and sprites[alias]["character_id"] != sprite["character_id"]:
            raise ValueError(f"ambiguous inventory alias: {alias}")
        sprites[alias] = sprite
    counts = Counter(tile for row in grid for tile in row)
    cells = defaultdict(list)
    for row_index, row in enumerate(grid):
        for column_index, tile in enumerate(row):
            cells[tile].append([row_index, column_index])
    candidates = []
    for tile in sorted(counts):
        common = {"tile_id": tile, "cell_count": counts[tile], "cells": cells[tile]}
        if tile == 0:
            candidates.append({**common, "status": "skip_zero_tile", "alias": None, "character_id": None, "sprite_directory": None, "runtime_binding_approved": False, "visual_parity_verified": False})
            continue
        if tile == 98:
            candidates.append({**common, "status": "directional_hero_marker_control_only", "alias": None, "character_id": None, "sprite_directory": None, "marker_rules": display["display_rules"]["hero_selection"], "runtime_binding_approved": False, "visual_parity_verified": False})
            continue
        alias = alias_for_tile(tile)
        character_id, sprite = tags.get(alias), sprites.get(alias)
        if character_id is None or sprite is None:
            status = "missing_export_or_inventory_evidence"
        elif sprite["character_id"] != character_id:
            status = "character_id_mismatch"
        else:
            status = "source_alias_and_character_id_correlated_candidate"
        candidates.append({
            **common, "status": status, "alias": alias, "character_id": character_id,
            "sprite_directory": f"resources/sprites/DefineSprite_{character_id}_{alias}" if character_id is not None else None,
            "frame_count": sprite["frame_count"] if sprite else None,
            "display_instance": "mt_sister" if tile == 24 else ("mt_man" if tile == 99 else "mt_m_<row>_<column>"),
            "runtime_binding_approved": False, "visual_parity_verified": False,
        })
    return {
        "schema_version": 1,
        "scope": "Floor 00 source-derived display alias candidates correlated to SWF ExportAssets Character IDs and FFDec Sprite inventory; not a runtime renderer binding.",
        "source": {
            "swf_sha256": inventory["source"]["swf_sha256"], "ffdec_sha256": inventory["source"]["ffdec_sha256"],
            "display_rules_sha256": hashlib.sha256(display_path.read_bytes()).hexdigest(),
            "floor00_map_sha256": hashlib.sha256(map_path.read_bytes()).hexdigest(),
            "swf_tag_dump_sha256": hashlib.sha256(tags_path.read_bytes()).hexdigest(),
            "sprite_inventory_sha256": hashlib.sha256(inventory_path.read_bytes()).hexdigest(),
        },
        "display_rules_source": display["source"],
        "tile_alias_rule_evidence": {
            "source": "floor00-display-rules.json / SetLineDisplay",
            "rules": display["display_rules"]["tile_alias_rules"],
            "screen_x": display["display_rules"]["screen_x"], "screen_y": display["display_rules"]["screen_y"],
            "depth": display["display_rules"]["depth"],
        },
        "candidates": candidates,
        "approval": {"runtime_binding_approved": False, "visual_parity_verified": False, "flash_runtime_verified": False},
    }

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("artifact_dir")
    parser.add_argument("output_json")
    args = parser.parse_args()
    result = build_candidates(Path(args.artifact_dir))
    Path(args.output_json).write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    print(f"Built {len(result['candidates'])} Floor 00 tile candidate records")
    for item in result["candidates"]:
        print(item["tile_id"], item["status"], item.get("alias"), item.get("character_id"))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
