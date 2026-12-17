"""Exercise the deterministic encounter harness with explicit original caller gates.

The floor cell is a synthetic encounter fixture, not a recorded Flash route.
"""
import json
import subprocess
import unittest
from pathlib import Path

from core.game_runtime import GameRuntime

ROOT = Path(__file__).resolve().parents[1]
FLOORS = (ROOT / "data/original_floors.json").read_text(encoding="utf-8")
TABLES = json.loads((ROOT / "data/original_combat_tables.json").read_text(encoding="utf-8"))
STATS = {"hp": 1000, "attack": 10, "defense": 10}
OPEN_FLAGS = {
    "Now_key_flag": 1,
    "Display_list": 0,
    "Display_jump": 0,
    "Display_text": 0,
    "Display_kill": 0,
}


class RuntimeCombatAdapterTests(unittest.TestCase):
    def _game(self):
        payload = json.loads(FLOORS)
        payload["floors"]["22"][5][6] = 40
        game = GameRuntime()
        game.load_floor_for_replay(json.dumps(payload), "22", 5, 5, STATS)
        return payload, game

    def test_one_monster_pipeline_matches_python_and_javascript_runtime(self):
        payload, game = self._game()
        py_result = game.resolve_encounter(
            2, TABLES["monsters"], [0, 0, 0],
            life=1, line=1, mp=0, input_flags=OPEN_FLAGS,
        )
        script = """
import {GameRuntime} from './web/game_runtime.mjs';
let raw=''; for await (const chunk of process.stdin) raw+=chunk;
const x=JSON.parse(raw), game=new GameRuntime();
game.loadFloorForReplay(x.floors,'22',5,5,x.stats);
const flags={Now_key_flag:1,Display_list:0,Display_jump:0,Display_text:0,Display_kill:0};
const result=game.resolveEncounter(2,x.tables.monsters,[0,0,0],{life:1,line:1,mp:0,inputFlags:flags});
const before=game.state;
const blocked={...flags,Display_list:1};
let blockedRejected=false;
try { game.resolveEncounter(2,x.tables.monsters,[0,0,0],{life:1,line:1,mp:0,inputFlags:blocked}); }
catch { blockedRejected=true; }
process.stdout.write(JSON.stringify({result,blockedRejected,unchanged:JSON.stringify(before)===JSON.stringify(game.state)}));
"""
        completed = subprocess.run(
            [ "node", "--input-type=module", "-e", script ], cwd=ROOT,
            input=json.dumps({"floors": payload, "tables": TABLES, "stats": STATS}),
            text=True, capture_output=True, check=True, timeout=30,
        )
        js = json.loads(completed.stdout)
        self.assertEqual(js["result"], py_result)
        self.assertTrue(js["blockedRejected"])
        self.assertTrue(js["unchanged"])
        self.assertEqual([e["event"] for e in py_result["events"]], [
            "encounter_started", "frame35_reached", "frame54_handoff", "battle_reward"
        ])
        self.assertEqual(py_result["state"]["hp"], 980)
        self.assertEqual(py_result["state"]["money"], 1)
        self.assertEqual(py_result["state"]["mp"], 1)
        self.assertEqual(py_result["state"]["grid"][5][6], 0)
        self.assertEqual(py_result["state"]["display_kill"], 0)
        self.assertEqual(py_result["battle"]["left_hp"], 0)

    def test_each_original_input_modal_flag_blocks_without_mutation(self):
        for name, blocked_value in (
            ("Now_key_flag", 0), ("Display_list", 1),
            ("Display_jump", 1), ("Display_text", 1), ("Display_kill", 1),
        ):
            with self.subTest(flag=name):
                _, game = self._game()
                before = game.state
                flags = {**OPEN_FLAGS, name: blocked_value}
                with self.assertRaises(ValueError):
                    game.resolve_encounter(
                        2, TABLES["monsters"], [0, 0, 0],
                        life=1, line=1, mp=0, input_flags=flags,
                    )
                self.assertEqual(game.state, before)

    def test_runtime_requires_explicit_combat_context_and_gate(self):
        _, game = self._game()
        with self.assertRaises(ValueError):
            game.resolve_encounter(
                2, TABLES["monsters"], [0],
                life=1, line=-1, mp=0, input_flags=OPEN_FLAGS,
            )
        with self.assertRaises(TypeError):
            game.resolve_encounter(2, TABLES["monsters"], [0], life=1, line=1, mp=0)


if __name__ == "__main__":
    unittest.main()
