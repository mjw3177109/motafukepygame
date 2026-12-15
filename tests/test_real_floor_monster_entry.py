"""Exercise the encounter gate on an unmodified original Floor 22 monster cell.

This is intentionally an entry-gate conformance test, not a victory/combat-frame
claim: the original hero stats cannot enter monster 18's fight yet.
"""
import json
import subprocess
import unittest
from pathlib import Path

from core.game_runtime import GameRuntime
from core.encounter_start_probe import start_encounter

ROOT = Path(__file__).resolve().parents[1]
FLOORS_TEXT = (ROOT / "data/original_floors.json").read_text(encoding="utf-8")
FLOORS = json.loads(FLOORS_TEXT)
TABLES = json.loads((ROOT / "data/original_combat_tables.json").read_text(encoding="utf-8"))
STATS = {"hp": 1000, "attack": 10, "defense": 10}


class RealFloorMonsterEntryTests(unittest.TestCase):
    def test_original_floor22_tile58_maps_to_monster18_and_respects_entry_gate(self):
        # No synthetic tile overlay: row 5, col 8 is tile 58 in the pinned SWF map.
        self.assertEqual(FLOORS["floors"]["22"][5][8], 58)
        game = GameRuntime()
        game.load_floor_for_replay(FLOORS_TEXT, "22", 5, 7, STATS)
        world = {
            **game.state,
            "life": 1,
            "line": 1,
            "mp": 0,
            "display_kill": 0,
            "key_flag": 1,
        }
        before = json.loads(json.dumps(world))
        result = start_encounter(world, 2, TABLES["monsters"])
        self.assertEqual(result["preview"]["enemy_id"], 18)
        self.assertFalse(result["preview"]["can_start"])
        self.assertEqual(result["preview"]["reason"], "insufficient_attack")
        self.assertEqual(result["event"], "encounter_blocked")
        self.assertIsNone(result["battle"])
        self.assertEqual(world, before)
        self.assertEqual(result["state"]["grid"][5][8], 58)

    def test_javascript_entry_gate_matches_original_floor22_fixture(self):
        script = """
import fs from 'node:fs';
import {startEncounter} from './web/encounter_start_probe.mjs';
const floors=JSON.parse(fs.readFileSync('./data/original_floors.json','utf8'));
const tables=JSON.parse(fs.readFileSync('./data/original_combat_tables.json','utf8'));
const state={floor_id:'22',grid:structuredClone(floors.floors['22']),row:5,col:7,
  hp:1000,attack:10,defense:10,money:0,keys:{yellow:0,blue:0,red:0},
  life:1,line:1,mp:0,display_kill:0,key_flag:1};
const before=structuredClone(state);
const result=startEncounter(state,2,tables.monsters);
process.stdout.write(JSON.stringify({
  tile:floors.floors['22'][5][8], enemy_id:result.preview.enemy_id,
  can_start:result.preview.can_start, reason:result.preview.reason,
  event:result.event, battle:result.battle,
  input_unchanged:JSON.stringify(state)===JSON.stringify(before),
  target_tile_after:result.state.grid[5][8]
}));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=ROOT, text=True, capture_output=True, check=True, timeout=30,
        )
        self.assertEqual(json.loads(completed.stdout), {
            "tile": 58,
            "enemy_id": 18,
            "can_start": False,
            "reason": "insufficient_attack",
            "event": "encounter_blocked",
            "battle": None,
            "input_unchanged": True,
            "target_tile_after": 58,
        })


if __name__ == "__main__":
    unittest.main()
