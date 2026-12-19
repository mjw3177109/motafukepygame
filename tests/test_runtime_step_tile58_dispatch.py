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
CONTEXT = {"life": 1, "line": 22, "mp": 0, "critical_rolls": [], "display_kill": 0, "key_flag": 1}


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
        with self.assertRaisesRegex(ValueError, "explicit life, line, mp, critical_rolls, display_kill, key_flag"):
            game.step(2, OPEN_GATE)
        self.assertEqual(game.state, before)

    def test_floor19_boss19_pre_gate_flag_survives_blocked_encounter_on_both_runtimes(self):
        payload = json.loads(FLOORS)
        # Original Floor 19: [6][4] is a replay stand-in and [6][5] is Tile 59.
        self.assertEqual(payload["floors"]["19"][6][4], 20)
        self.assertEqual(payload["floors"]["19"][6][5], 59)

        context = {"life": 1, "line": 21, "mp": 0, "critical_rolls": [], "display_kill": 0, "key_flag": 1}
        game = GameRuntime()
        game.load_floor_for_replay(FLOORS, "19", 6, 4, STATS)
        before = game.state
        result = game.step(2, OPEN_GATE, encounter_context=context)

        self.assertEqual(result["event"], "encounter_blocked")
        self.assertEqual(result["encounter_preview"]["enemy_id"], 19)
        self.assertEqual(result["encounter_preview"]["reason"], "insufficient_attack")
        self.assertEqual(game.state["boss_kills"], 1)
        self.assertEqual(result["state"], game.state)
        self.assertEqual(game.state["row"], before["row"])
        self.assertEqual(game.state["col"], before["col"])
        self.assertEqual(game.state["grid"], before["grid"])
        self.assertEqual(game.state["hp"], before["hp"])
        self.assertEqual(game.state["money"], before["money"])
        for temporary in ("life", "line", "mp", "display_kill", "key_flag"):
            self.assertNotIn(temporary, game.state)

        script = """
import {GameRuntime} from './web/game_runtime.mjs';
let raw=''; for await (const chunk of process.stdin) raw+=chunk;
const x=JSON.parse(raw), game=new GameRuntime();
game.loadFloorForReplay(x.payload,'19',6,4,x.stats);
const before=game.state;
const result=game.step(2,x.gate,{encounterContext:x.context});
process.stdout.write(JSON.stringify({result,state:game.state,before}));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script], cwd=ROOT,
            input=json.dumps({
                "payload": payload, "stats": STATS,
                "gate": OPEN_GATE, "context": context,
            }),
            text=True, capture_output=True, check=True, timeout=30,
        )
        js_result = json.loads(completed.stdout)
        self.assertEqual(js_result["result"]["event"], "encounter_blocked")
        self.assertEqual(js_result["result"]["encounter_preview"]["enemy_id"], 19)
        self.assertEqual(js_result["result"]["encounter_preview"]["reason"], "insufficient_attack")
        self.assertEqual(js_result["state"]["boss_kills"], 1)
        self.assertEqual(js_result["state"]["grid"], js_result["before"]["grid"])
        self.assertEqual(js_result["state"]["hp"], js_result["before"]["hp"])
        self.assertEqual(js_result["state"]["money"], js_result["before"]["money"])
        for temporary in ("life", "line", "mp", "display_kill", "key_flag"):
            self.assertNotIn(temporary, js_result["state"])
        self.assertEqual(js_result["result"]["state"], js_result["state"])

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
