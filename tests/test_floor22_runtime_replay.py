"""Replay the four source-map Floor 22 gold blocks through both stateful runtimes.

The explicit start coordinate is a test/replay fixture, not a claimed stair route.
"""
import json
import subprocess
import unittest
from pathlib import Path

from core.game_runtime import GameRuntime

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "data" / "original_floors.json"
STATS = {"hp": 1000, "attack": 10, "defense": 10}
ARROWS = [3, 1, 2, 4]  # up, left, right, down from Floor 22 center (5,5)
OPEN_GATE = {"Now_key_flag": 1, "Display_list": 0, "Display_jump": 0, "Display_text": 0}


class Floor22RuntimeReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = MAP_PATH.read_text(encoding="utf-8")
        cls.payload = json.loads(cls.raw)

    def test_floor22_four_gold_blocks_match_python_and_javascript_runtime(self):
        python_game = GameRuntime()
        python_reset = python_game.load_floor_for_replay(
            self.raw, "22", 5, 5, STATS
        )
        python_steps = [python_game.step(arrow, OPEN_GATE) for arrow in ARROWS]
        expected = {"reset": python_reset, "steps": python_steps}

        script = """
import { GameRuntime } from './web/game_runtime.mjs';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const { payload, stats, arrows } = JSON.parse(input);
const game = new GameRuntime();
const reset = game.loadFloorForReplay(payload, '22', 5, 5, stats);
const steps = arrows.map(arrow => game.step(arrow, {Now_key_flag: 1, Display_list: 0, Display_jump: 0, Display_text: 0}));
process.stdout.write(JSON.stringify({reset, steps}));
"""
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=ROOT,
            input=json.dumps({
                "payload": self.payload, "stats": STATS, "arrows": ARROWS
            }),
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
        actual = json.loads(completed.stdout)
        self.assertEqual(actual, expected)

        self.assertEqual(python_reset["floor_id"], "22")
        self.assertEqual((python_reset["row"], python_reset["col"]), (5, 5))
        self.assertEqual([step["event"] for step in python_steps], [
            "pickup_money_300", "pickup_money_300",
            "pickup_money_300", "pickup_money_300",
        ])
        self.assertEqual([step["state"]["money"] for step in python_steps],
                         [300, 600, 900, 1200])
        self.assertEqual(
            [step["changed_cells"] for step in python_steps],
            [[{"row": r, "col": c, "before": 39, "after": 0}]
             for r, c in [(4, 5), (5, 4), (5, 6), (6, 5)]],
        )
        self.assertTrue(all(
            (step["state"]["row"], step["state"]["col"]) == (5, 5)
            for step in python_steps
        ))

    def test_replay_loader_rejects_unknown_floor_and_out_of_bounds_position(self):
        game = GameRuntime()
        for floor_id, row, col in (("99", 5, 5), ("22", -1, 5), ("22", 5, 11)):
            with self.subTest(floor_id=floor_id, row=row, col=col):
                with self.assertRaises(ValueError):
                    game.load_floor_for_replay(self.raw, floor_id, row, col, STATS)


if __name__ == "__main__":
    unittest.main()
