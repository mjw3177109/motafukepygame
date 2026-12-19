"""Exercise one source-roster encounter through both stateful runtime adapters.

The floor cell is an explicit synthetic encounter fixture; it is not claimed
to be a recorded Flash route or a real floor progression trace.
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


class RuntimeCombatAdapterTests(unittest.TestCase):
    def test_one_monster_pipeline_matches_python_and_javascript_runtime(self):
        payload = json.loads(FLOORS)
        # Explicitly overlay a known original monster tile for a deterministic
        # adapter test; source roster row 0 is loaded from the pinned SWF table.
        payload["floors"]["22"][5][6] = 40
        game = GameRuntime()
        game.load_floor_for_replay(json.dumps(payload), "22", 5, 5, STATS)
        py_result = game.resolve_encounter(
            2, TABLES["monsters"], [0, 0, 0], life=1, line=1, mp=0, display_kill=0, key_flag=1
        )
        script = """
import {GameRuntime} from './web/game_runtime.mjs';
let raw=''; for await (const chunk of process.stdin) raw+=chunk;
const x=JSON.parse(raw), game=new GameRuntime();
game.loadFloorForReplay(x.floors,'22',5,5,x.stats);
const result=game.resolveEncounter(2,x.tables.monsters,[0,0,0],{life:1,line:1,mp:0,display_kill:0,key_flag:1});
process.stdout.write(JSON.stringify(result));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script], cwd=ROOT,
            input=json.dumps({"floors": payload, "tables": TABLES, "stats": STATS}),
            text=True, capture_output=True, check=True, timeout=30,
        )
        js_result = json.loads(completed.stdout)
        self.assertEqual(js_result, py_result)
        self.assertEqual([e["event"] for e in py_result["events"]], [
            "encounter_started", "frame35_reached", "frame54_handoff", "battle_reward"
        ])
        self.assertEqual(py_result["state"]["hp"], 980)
        self.assertEqual(py_result["state"]["money"], 1)
        self.assertEqual(py_result["state"]["mp"], 1)
        self.assertEqual(py_result["state"]["grid"][5][6], 0)
        self.assertEqual(py_result["state"]["display_kill"], 0)
        self.assertEqual(py_result["battle"]["left_hp"], 0)

    def test_runtime_requires_explicit_combat_context(self):
        game = GameRuntime()
        game.load_floor_for_replay(FLOORS, "22", 5, 5, STATS)
        with self.assertRaises(ValueError):
            game.resolve_encounter(2, TABLES["monsters"], [0], life=1, line=-1, mp=0, display_kill=0, key_flag=1)


    def test_missing_or_non_idle_encounter_flags_fail_closed(self):
        game = GameRuntime()
        game.load_floor_for_replay(FLOORS, "22", 5, 5, STATS)
        before = game.state
        with self.assertRaisesRegex(TypeError if False else ValueError, "encounter flags"):
            game.resolve_encounter(2, TABLES["monsters"], [0], life=1, line=1, mp=0)
        with self.assertRaisesRegex(ValueError, "display_kill"):
            game.resolve_encounter(2, TABLES["monsters"], [0], life=1, line=1, mp=0, display_kill=1, key_flag=1)
        self.assertEqual(game.state, before)

        script = """
import {GameRuntime} from './web/game_runtime.mjs';
let raw=''; for await (const chunk of process.stdin) raw+=chunk;
const x=JSON.parse(raw), game=new GameRuntime();
game.loadFloorForReplay(x.floors,'22',5,5,x.stats);
const before=game.state; let missing=false, nonIdle=false;
try { game.resolveEncounter(2,x.tables.monsters,[0],{life:1,line:1,mp:0}); } catch (e) { missing=true; }
try { game.resolveEncounter(2,x.tables.monsters,[0],{life:1,line:1,mp:0,display_kill:1,key_flag:1}); } catch (e) { nonIdle=true; }
process.stdout.write(JSON.stringify({missing,nonIdle,unchanged:JSON.stringify(game.state)===JSON.stringify(before)}));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script], cwd=ROOT,
            input=json.dumps({"floors": json.loads(FLOORS), "tables": TABLES, "stats": STATS}),
            text=True, capture_output=True, check=True, timeout=30,
        )
        self.assertEqual(json.loads(completed.stdout), {"missing": True, "nonIdle": True, "unchanged": True})

    def test_modified_monster_roster_is_rejected_without_mutating_python_state(self):
        game = GameRuntime()
        game.load_floor_for_replay(FLOORS, "22", 5, 5, STATS)
        before = game.state
        tampered = json.loads(json.dumps(TABLES["monsters"]))
        tampered["0"][0] = 1
        with self.assertRaisesRegex(ValueError, "source-pinned original combat roster"):
            game.resolve_encounter(2, tampered, [0, 0, 0], life=1, line=1, mp=0)
        self.assertEqual(game.state, before)

    def test_modified_monster_roster_is_rejected_without_mutating_javascript_state(self):
        script = """
import {GameRuntime} from './web/game_runtime.mjs';
let raw=''; for await (const chunk of process.stdin) raw+=chunk;
const x=JSON.parse(raw), game=new GameRuntime();
game.loadFloorForReplay(x.floors,'22',5,5,x.stats);
const before=game.state, tampered=structuredClone(x.tables.monsters);
tampered['0'][0]=1;
let rejected=false;
try { game.resolveEncounter(2,tampered,[0,0,0],{life:1,line:1,mp:0,display_kill:0,key_flag:1}); }
catch (error) { rejected=error.message.includes('source-pinned original combat roster'); }
process.stdout.write(JSON.stringify({rejected,unchanged:JSON.stringify(game.state)===JSON.stringify(before)}));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script], cwd=ROOT,
            input=json.dumps({"floors": json.loads(FLOORS), "tables": TABLES, "stats": STATS}),
            text=True, capture_output=True, check=True, timeout=30,
        )
        self.assertEqual(json.loads(completed.stdout), {"rejected": True, "unchanged": True})


if __name__ == "__main__":
    unittest.main()
