"""Exercise Floor 22 Tile 58 through the stateful GameRuntime encounter adapter.

This verifies the normal runtime adapter's explicit modal gate and automatic
map-cell -> monster dispatch. It is not a frame-clock or victory-parity claim.
"""
import json
import subprocess
import unittest
from pathlib import Path

from core.game_runtime import GameRuntime

ROOT = Path(__file__).resolve().parents[1]
FLOORS_TEXT = (ROOT / "data/original_floors.json").read_text(encoding="utf-8")
FLOORS = json.loads(FLOORS_TEXT)
TABLES = json.loads((ROOT / "data/original_combat_tables.json").read_text(encoding="utf-8"))
STATS = {"hp": 1000, "attack": 10, "defense": 10}
INPUT_FLAGS = {
    "Now_key_flag": 1,
    "Display_list": 0,
    "Display_jump": 0,
    "Display_text": 0,
    "Display_kill": 0,
}


class RuntimeEncounterDispatchTests(unittest.TestCase):
    def test_python_runtime_dispatches_real_tile58_through_original_input_gate(self):
        self.assertEqual(FLOORS["floors"]["22"][5][7], 4)
        self.assertEqual(FLOORS["floors"]["22"][5][8], 58)
        game = GameRuntime()
        game.load_floor_for_replay(FLOORS_TEXT, "22", 5, 7, STATS)
        before = game.state
        result = game.resolve_encounter(
            2, TABLES["monsters"], [], life=1, line=1, mp=0,
            input_flags=INPUT_FLAGS,
        )
        self.assertEqual(result["preview"]["enemy_id"], 18)
        self.assertFalse(result["preview"]["can_start"])
        self.assertEqual(result["preview"]["reason"], "insufficient_attack")
        self.assertEqual(result["events"][0]["event"], "encounter_blocked")
        self.assertIsNone(result["battle"])
        self.assertEqual(result["state"]["grid"][5][8], 58)
        self.assertEqual((result["state"]["row"], result["state"]["col"]), (5, 7))
        self.assertEqual((result["state"]["hp"], result["state"]["money"]), (before["hp"], before["money"]))

    def test_modal_gate_rejects_before_runtime_state_changes(self):
        game = GameRuntime()
        game.load_floor_for_replay(FLOORS_TEXT, "22", 5, 7, STATS)
        before = game.state
        for key, value in (("Now_key_flag", 0), ("Display_list", 1),
                           ("Display_jump", 1), ("Display_text", 1),
                           ("Display_kill", 1)):
            flags = {**INPUT_FLAGS, key: value}
            with self.subTest(flag=key):
                with self.assertRaisesRegex(ValueError, "original input/modal gate"):
                    game.resolve_encounter(
                        2, TABLES["monsters"], [], life=1, line=1, mp=0,
                        input_flags=flags,
                    )
                self.assertEqual(game.state, before)

    def test_javascript_runtime_matches_python_tile58_dispatch(self):
        script = """
import fs from 'node:fs';
import {GameRuntime} from './web/game_runtime.mjs';
const floors=JSON.parse(fs.readFileSync('./data/original_floors.json','utf8'));
const tables=JSON.parse(fs.readFileSync('./data/original_combat_tables.json','utf8'));
const game=new GameRuntime();
game.loadFloorForReplay(floors,'22',5,7,{hp:1000,attack:10,defense:10});
const result=game.resolveEncounter(2,tables.monsters,[],{
  life:1,line:1,mp:0,inputFlags:{
    Now_key_flag:1,Display_list:0,Display_jump:0,Display_text:0,Display_kill:0
  }
});
process.stdout.write(JSON.stringify({
  tile:floors.floors['22'][5][8],enemy_id:result.preview.enemy_id,
  can_start:result.preview.can_start,reason:result.preview.reason,
  event:result.events[0].event,battle:result.battle,
  row:result.state.row,col:result.state.col,hp:result.state.hp,
  target_tile_after:result.state.grid[5][8]
}));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=ROOT, text=True, capture_output=True, check=True, timeout=30,
        )
        self.assertEqual(json.loads(completed.stdout), {
            "tile": 58, "enemy_id": 18, "can_start": False,
            "reason": "insufficient_attack", "event": "encounter_blocked",
            "battle": None, "row": 5, "col": 7, "hp": 1000,
            "target_tile_after": 58,
        })


if __name__ == "__main__":
    unittest.main()
