"""Fail-closed static audit of the Floor 00 spawn-adjacent Move_arrow source excerpt."""
from pathlib import Path
import re

FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/floor00_spawn_tile_semantics.as"
FULL_SOURCE_SHA256 = "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034"


def audit_floor00_spawn_tile_semantics(source: str) -> dict:
    if "function Move_arrow(arrow_id)" not in source:
        raise ValueError("missing Move_arrow source excerpt")
    walkable = re.findall(
        r"if\s*\(Number\(eval\(temp_lines\)\[temp_x\]\[temp_y\]\)\s*==\s*0\s*\|\|\s*"
        r"Number\(eval\(temp_lines\)\[temp_x\]\[temp_y\]\)\s*==\s*97\s*\|\|\s*"
        r"Number\(eval\(temp_lines\)\[temp_x\]\[temp_y\]\)\s*==\s*98\s*\|\|\s*"
        r"Number\(eval\(temp_lines\)\[temp_x\]\[temp_y\]\)\s*==\s*99\s*\)",
        source,
    )
    if len(walkable) != 1:
        raise ValueError("expected exact original walkable tile guard 0/97/98/99")
    for statement in ("_root.Now_xid = temp_x;", "_root.Now_yid = temp_y;"):
        if source.count(statement) != 1:
            raise ValueError("movement coordinate write missing or duplicated")
    if re.search(r"==\s*19\s*\|\|", walkable[0]) or re.search(r"==\s*24\s*\|\|", walkable[0]):
        raise ValueError("event/non-walkable tile leaked into movement guard")
    tile24 = re.findall(
        r"if\s*\(Number\(eval\(temp_lines\)\[temp_x\]\[temp_y\]\)\s*==\s*24\s*&&",
        source,
    )
    if len(tile24) != 4:
        raise ValueError(f"expected four independent Tile 24 event guards, found {len(tile24)}")
    if source.count('_root.Now_key_flag = 0;') < 4:
        raise ValueError("Tile 24 event input lock writes missing")
    if '_root.CopyMovie("mt_say_01","mtsay_001",1350,380,207);' not in source:
        raise ValueError("Tile 24 dialogue MovieClip creation missing")
    return {
        "walkable_tile_ids": [0, 97, 98, 99],
        "tile19_in_walkable_guard": False,
        "tile24_in_walkable_guard": False,
        "tile24_independent_event_guards": 4,
        "tile24_locks_input": True,
        "source_sha256": FULL_SOURCE_SHA256,
        "scope": "static source excerpt; not Flash runtime capture",
    }


def audit_fixture() -> dict:
    return audit_floor00_spawn_tile_semantics(FIXTURE.read_text(encoding="utf-8"))
