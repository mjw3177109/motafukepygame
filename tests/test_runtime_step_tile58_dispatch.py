"""End-to-end step dispatch for the original Floor 22 Tile 58 -> Monster 18.

The replay position (5,7) is an explicit harness coordinate on the source map;
it is not asserted to be a reachable player position or stair-derived route.
The base hero is expected to fail the original attack gate, so this validates
normal-input dispatch and observational rejection, not successful combat.
"""
import json
import subprocess
import unittest
from pathlib import Path

from core.game_runtime import GameRuntime

ROOT = Path(__file__).resolve().parents[1]
FLOORS = (ROOT / "data/original_floors.json").read_text(encoding="utf-8")
STATS = {"hp": 1000, "attack": 10, "defense": 10}
OPEN_GATE = {"Now_key_flag": 1, "Display_list": 0, "Display_jump": 0, "Display_text": 0}
CONTEXT = {"life": 1, "line": 22, "mp": 0, "critical_rolls": []}


class RuntimeStepTile58DispatchTests(unittest.TestCase):
    def test_real_floor22_tile58_dispatches_from_step_and_rejects_without_mutation(self):
        payload = json.loads(FLOORS)
        self.assertEqual(payload["floors"]["22"][5][7], 4)
        self.assertEqual(payload["floors"]["22"][5][8], 58)

        game = GameRuntime()
        game.load_floor_for_replay(FLOORS, "22", 5, 7, STATS)
        before = game.state
        result = game.step(2, OPEN_GATE, encounter_context=CONTEXT)

        self.assertEqual(result["event"], "encounter_blocked")
        self.assertEqual(result["encounter_preview"]["enemy_id"], 18)
        self.assertEqual(result["encounter_preview"]["reason"], "insufficient_attack")
        self.assertEqual(result["state"], before)
        self.assertEqual(game.state, before)
        self.assertEqual(result["changed_cells"], [])

    def test_monster_tile_without_explicit_context_remains_fail_closed(self):
        game = GameRuntime()
        game.load_floor_for_replay(FLOORS, "22", 5, 7, STATS)
        before = game.state
        with self.assertRaisesRegex(ValueError, "explicit life, line, mp, critical_rolls"):
            game.step(2, OPEN_GATE)
        self.assertEqual(game.state, before)

    def test_each_unsafe_integer_encounter_field_is_rejected_on_both_runtimes(self):
        script = """
import {GameRuntime} from './web/game_runtime.mjs';
let raw=''; for await (const chunk of process.stdin) raw+=chunk;
const x=JSON.parse(raw), game=new GameRuntime();
game.loadFloorForReplay(x.payload,'22',5,7,x.stats);
const before=game.state;
let rejected=false;
try { game.step(2,x.gate,{encounterContext:x.context}); } catch (error) { rejected=true; }
process.stdout.write(JSON.stringify({rejected,state:game.state,before}));
"""
        for field in ("life", "line", "mp"):
            with self.subTest(field=field):
                game = GameRuntime()
                game.load_floor_for_replay(FLOORS, "22", 5, 7, STATS)
                before = game.state
                unsafe_context = {**CONTEXT, field: (1 << 53)}
                with self.assertRaisesRegex(ValueError, "safe integers"):
                    game.step(2, OPEN_GATE, encounter_context=unsafe_context)
                self.assertEqual(game.state, before)

                completed = subprocess.run(
                    ["node", "--input-type=module", "-e", script], cwd=ROOT,
                    input=json.dumps({
                        "payload": json.loads(FLOORS), "stats": STATS,
                        "gate": OPEN_GATE, "context": unsafe_context,
                    }),
                    text=True, capture_output=True, check=True, timeout=30,
                )
                js_result = json.loads(completed.stdout)
                self.assertTrue(js_result["rejected"], field)
                self.assertEqual(js_result["state"], js_result["before"], field)

    def test_python_and_javascript_step_dispatch_match(self):
        payload = json.loads(FLOORS)
        game = GameRuntime()
        game.load_floor_for_replay(FLOORS, "22", 5, 7, STATS)
        py_result = game.step(2, OPEN_GATE, encounter_context=CONTEXT)
        script = """
import {GameRuntime} from './web/game_runtime.mjs';
let raw=''; for await (const chunk of process.stdin) raw+=chunk;
const x=JSON.parse(raw), game=new GameRuntime();
game.loadFloorForReplay(x.payload,'22',5,7,x.stats);
const result=game.step(2,x.gate,{encounterContext:x.context});
process.stdout.write(JSON.stringify(result));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script], cwd=ROOT,
            input=json.dumps({"payload": payload, "stats": STATS, "gate": OPEN_GATE, "context": CONTEXT}),
            text=True, capture_output=True, check=True, timeout=30,
        )
        self.assertEqual(json.loads(completed.stdout), py_result)


if __name__ == "__main__":
    unittest.main()
