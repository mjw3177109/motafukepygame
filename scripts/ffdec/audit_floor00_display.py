#!/usr/bin/env python3
"""Audit original Floor 00 display rules without executing ActionScript."""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path

EXPECTED_RAW_SOURCE_SHA256 = "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034"
EXPECTED_NORMALIZED_SOURCE_SHA256 = "fe9cd2226de5c3b51cd4d9573ec58d5f7ae2e68b98a46caa9d71a796b64aee5d"

def source_fingerprints(raw: bytes) -> tuple[str, str]:
    """Return the byte-exact hash and LF-normalized UTF-8 text hash."""
    raw_hash = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized_hash = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return raw_hash, normalized_hash

def extract_function(source: str, name: str) -> str:
    match = re.search(r"\\bfunction\\s+" + re.escape(name) + r"\\s*\\([^)]*\\)\\s*\\{", source)
    if not match:
        raise ValueError(f"missing function: {name}")
    start = match.start()
    brace = source.find("{", match.start())
    depth, quote, escaped = 0, None, False
    for index in range(brace, len(source)):
        char = source[index]
        if quote:
            if escaped: escaped = False
            elif char == "\\\\": escaped = True
            elif char == quote: quote = None
            continue
        if char in ("'", '"'): quote = char
        elif char == "{": depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0: return source[start:index + 1]
    raise ValueError(f"unterminated function: {name}")

def compact(text: str) -> str:
    return re.sub(r"\\s+", "", text)

def hero_selection_rules(display: str) -> dict:
    """Require and describe the direction-dependent marker/hero branches."""
    required = [
        "if(arrow_id==0&&Number(eval(temp_num)[i][j])==99)",
        "else if(arrow_id==1&&Number(eval(temp_num)[i][j])==97)",
        "else if(arrow_id==2&&Number(eval(temp_num)[i][j])==98)",
        "else if(arrow_id==3&&Number(eval(temp_num)[i][j])==97)",
        "if(!(arrow_id==1&&Number(eval(temp_num)[i][j])==98))",
        "if(!(arrow_id==2&&Number(eval(temp_num)[i][j])==97))",
        "if(!(arrow_id==0&&Number(eval(temp_num)[i][j])==98))",
        "if(!(arrow_id==3&&Number(eval(temp_num)[i][j])==98))",
        "if(arrow_id==3){_root.mt_man._x=207+_root.Now_yid*32;_root.mt_man._y=47+_root.Now_xid*32;}",
    ]
    missing = [token for token in required if token not in display]
    if missing:
        raise ValueError("hero selection evidence missing: " + "; ".join(missing))
    return {
        "hero_symbol": "mt_99",
        "hero_instance": "mt_man",
        "hero_depth": 1000,
        "marker_to_hero": [
            {"arrow_id": 0, "tile_id": 99, "stores_cell": True},
            {"arrow_id": 1, "tile_id": 97, "stores_cell": True},
            {"arrow_id": 2, "tile_id": 98, "stores_cell": True},
            {"arrow_id": 3, "tile_id": 97, "stores_cell": False, "uses_previous_stored_cell_after_loop": True},
        ],
        "suppressed_marker_cells": [
            {"arrow_id": 0, "tile_id": 98},
            {"arrow_id": 1, "tile_id": 98},
            {"arrow_id": 2, "tile_id": 97},
            {"arrow_id": 3, "tile_id": 98},
        ],
        "arrow_3_reposition": {
            "x": "207 + Now_yid * 32",
            "y": "47 + Now_xid * 32",
            "uses_stored_cell": True,
        },
        "scope": "static source branch mapping; not Flash runtime confirmation",
    }

def audit_source(source: str, *, raw_source_sha256: str | None = None, require_pinned_hash: bool = True) -> dict:
    normalized_hash = hashlib.sha256(source.encode("utf-8")).hexdigest()
    if require_pinned_hash and normalized_hash != EXPECTED_NORMALIZED_SOURCE_SHA256:
        raise ValueError(f"DoAction_2.as normalized-text fingerprint mismatch: {normalized_hash}")
    if require_pinned_hash and raw_source_sha256 != EXPECTED_RAW_SOURCE_SHA256:
        raise ValueError(f"DoAction_2.as raw-byte fingerprint mismatch: {raw_source_sha256}")
    display = compact(extract_function(source, "SetLineDisplay"))
    copier = compact(extract_function(source, "CopyMovie"))
    required_display = [
        '_root.CopyMovie("mt_other_00","mt_lines",1001,367,207)',
        'temp_name1="mt_m_"addiadd"_"addj',
        'Number(eval(temp_num)[i][j])<10',
        'Number(eval(temp_num)[i][j])==115',
        'Number(eval(temp_num)[i][j])==120',
        'Number(eval(temp_num)[i][j])==119',
        'Number(eval(temp_num)[i][j])==179',
        'base_name="mt_00"',
        'else{base_name="mt_"addeval(temp_num)[i][j];}',
        '_root.CopyMovie("mt_24","mt_sister",500+(i+1)*11+j+1,207+j*32,47+i*32)',
        '_root.CopyMovie(base_name,temp_name1,500+(i+1)*11+j+1,207+j*32,47+i*32)',
        '_root.CopyMovie("mt_99","mt_man",1000,207+j*32,47+i*32)',
        'if(Number(eval(temp_num)[i][j]))',
    ]
    missing = [token for token in required_display if token not in display]
    if missing: raise ValueError("SetLineDisplay evidence missing: " + "; ".join(missing))
    hero_rules = hero_selection_rules(display)
    required_copier = ['_root.attachMovie(mc_base,mc_name,mc_lable)', 'setProperty(eval("_root."addmc_name),_X,mc_x)', 'setProperty(eval("_root."addmc_name),_Y,mc_y)']
    missing = [token for token in required_copier if token not in copier]
    if missing: raise ValueError("CopyMovie evidence missing: " + "; ".join(missing))
    return {
        "schema_version": 2,
        "source": {
            "path": "resources/scripts/frame_4346/DoAction_2.as",
            "sha256": raw_source_sha256,
            "normalized_text_sha256": normalized_hash,
            "newline_policy": "raw bytes pinned separately; decoded text normalized to LF for stable parsing",
        },
        "scope": "static ActionScript source audit; not AVM1 execution or visual approval",
        "display_rules": {
            "grid_variable": "mt_line_<Now_line>",
            "cell_name": "mt_m_<row>_<column>",
            "screen_x": "207 + column * 32",
            "screen_y": "47 + row * 32",
            "depth": "500 + (row + 1) * 11 + column + 1",
            "skip_zero_tile": True,
            "tile_alias_rules": ["1..9 -> mt_01..mt_09", "115 -> mt_15", "120 -> mt_20", "119,129,139,149,159,169,179 -> mt_00", "otherwise -> mt_<tile_id>"],
            "tile_24": "mt_24 attached as mt_sister at the cell depth",
            "hero": "direction-dependent marker replacement; see hero_selection",
            "hero_selection": hero_rules,
            "line_label": {"symbol": "mt_other_00", "instance": "mt_lines", "depth": 1001, "x": 367, "y": 207},
        },
        "copy_movie": {"operation": "attachMovie(symbol, instance, depth)", "position": ["_X = x", "_Y = y"]},
        "not_approved": ["tile-to-art visual parity", "Flash runtime execution", "Pygame rendering", "HTML5 rendering"],
    }

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("output")
    args = parser.parse_args()
    raw = Path(args.source).read_bytes()
    raw_hash, normalized_hash = source_fingerprints(raw)
    source = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    result = audit_source(source, raw_source_sha256=raw_hash)
    if normalized_hash != result["source"]["normalized_text_sha256"]:
        raise ValueError("internal normalized source fingerprint disagreement")
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Floor 00 SetLineDisplay/CopyMovie and direction-dependent hero audit passed (static evidence only)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
